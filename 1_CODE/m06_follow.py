"""
m06_follow.py - Project 3760, M06: follow THE user - tracker + sticky ID + safety states + controller.

What it adds to m06_track.py:
  * STICKY ID: once the turban has chosen a track ID, we keep that ID. We switch to another ID only if the turban is
    seen on the NEW one for SWITCH_FRAMES processed frames in a row AND not on the current one (stops a red-shirt
    passer-by from stealing the user for one frame - the failure Nimer found on session 1).
  * SAFETY STATES:  FOLLOWING (user box this frame) -> controller output
                    UNSURE    (user not seen < LOST_AFTER s, or tracked > MAX_NO_TURBAN s without a turban) -> HOVER
                    LOST      (user not seen >= LOST_AFTER s) -> HOVER, pilot lands by hand
  * CONTROLLER (proportional): box centre -> yaw, box height -> forward/back (only with --forward).
    Dead band (no tiny moves), max stick, rate limit (no jerks). Values are stick deflection 0..1, not m/s.

Three ways to run (from 1_CODE; GPU env recommended):
  python m06_follow.py --video CLIP.mp4             OFFLINE on a recorded clip: shows what the drone WOULD do
  python m06_follow.py --live --dry                 LIVE camera from the drone, commands only shown, NOTHING sent
  python m06_follow.py --live                       LIVE, sends YAW only (drone turns to keep the user centred)
  python m06_follow.py --live --forward             LIVE, yaw + forward/back (only after yaw-only worked)
  options: --model yolo11m.pt (default yolo11n.pt)  --tracker botsort  --max-yaw 0.25  --seconds 60
  --colour   add the clothes colour to the user score (Nimer's idea; AUC 0.928 -> 0.978 on our frames).
             LIVE: the user stands ALONE, close, facing the drone -> press E (a few times) = "this is me" (enrolment).
             OFFLINE: enrols by itself on the first 5 frames with a clear turban (>= 0.8) and only one person.
             Until enrolled it works like without --colour (turban only).

SAFETY (live): drone already hovering at 1.5-2 m (take off by hand / T in record_video.py), phone in hand, DJI Fly in
Manual Control, open space. Esc in the window or Ctrl+C = sticks released (hover). Take over with the phone any time.
Output: 3_EVIDENCE/m06_tracking/<name>_follow.mp4 (+ _follow.csv: time, state, user id, box, yaw, forward, fps).
"""
import argparse
import csv
import os
import sys
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m05                                    # turban colour, head check, hand filter, CONF
from user_score import user_scores, body_crop, colour_feat, colour_similarity   # identity score per box (0..1)

OUT = Path(__file__).resolve().parent.parent / "3_EVIDENCE" / "m06_tracking"
SWITCH_FRAMES = 3       # (old rule, --old-switch) turban on another ID this many frames in a row -> switch
# GUARDED SWITCH (default, 25.11 - Nimer's eye check: the red shirt held the lock 4-7 s while she was visible with 0.85-0.98):
SWITCH_SECONDS = 1.0    # the other person must look like the user for 1 s in a row ...
KEEP_MIN = 0.30         # ... AND our current user must look unlike the user (smoothed score < 0.30) or be out of view ...
SWITCH_MARGIN = 0.30    # ... AND the other must score clearly higher (by 0.30). Never switch while she is visible and scoring.
LOW_BATTERY = 15        # drone battery % (DJI Fly ring): at or below -> test ends, auto landing. 11.12 measured: landing <= 16 s, drain 5.9 %/min (max 6.9) = ~2 % to land; reading steps 1-2 %; DJI critical landing ~10 % (LED, est.) stays underneath
HEAD_DEFAULT = 0.20     # head area = top 20% of the box (anatomy: head ~1/8 of the body + turban); M05 used 35%
START_FRAMES = 2        # turban on the same ID this many frames in a row -> first lock
LOST_AFTER = 2.0        # s without the user -> LOST
MAX_NO_TURBAN = 10.0    # s of tracking without seeing the turban -> UNSURE (needs a re-confirm)
# RE-LOCK BY POSITION (fix A, 7.12): the tracker sometimes gives the SAME person a NEW ID (turn, half hidden, drone turn).
# Before, only the turban could hand the lock to the new ID -> indoors (turban 0.00 under lamps) the user stood centred and was
# never taken back (23 s loss, 25.11 auto run). Now: our ID vanished < RELOCK_S ago AND a NEW ID (first seen < RELOCK_S ago)
# appears where she was (centre within RELOCK_DIST of her last box width, similar height) -> it is her, take the new ID.
# A stranger who was already tracked nearby is never taken this way (not a new ID).
RELOCK_S = 1.0
ALIAS_S = 3.0           # 19.12 review: an old number of hers is trusted only within 3 s of last seeing her (then turban re-confirm)
VETO_SCORE = 0.25      # 11.12 SCORE VETO: locked box looks unlike her (smoothed turban+clothes score < 0.25) ...
VETO_S = 1.0           # ... for 1 s with no turban seen -> drop the lock (10.12 135835: tracker number moved to a bystander, 5 s)
RELOCK_DIST = 0.75
RELOCK_H = 0.5          # new box height within +-50% of her last box height
# controller
X_DEAD = 0.15           # |x error| below this -> no yaw
K_YAW = 0.6             # yaw stick per unit x error (x error -1..1)
TARGET_H = 0.45         # wanted user height / frame height (~3-4 m away)
H_DEAD = 0.08
CUT_EDGE = 0.01        # 11.12: box within 1 % of the top/bottom edge = cut off -> no forward push (see step())
K_FWD = 1.0
MAX_FWD = 0.15
K_SIDE = 0.4            # SIDE mode: sideways stick per unit x error
MAX_SIDE = 0.25         # SIDE mode: max sideways stick (slow)
RATE = 0.05             # max change of a stick value per processed frame
EDGE_START = 0.5         # |x error| above this the yaw cap rises (edge_extra, off by default; 7.12)
SEARCH_YAW = 0.15       # UNSURE (user lost < 2 s): keep turning slowly toward the side she was last seen (25.11 evening:
                        # the user was in view only 33-55% because the drone stopped when she left the side of the picture)
SEARCH_STICK = 0.20     # 13.12: the search stick that really turns (measured curve 10.12: 0.20 = ~22 deg/s, 0.15 = ~3 deg/s)
SEARCH_FULL_S = 360.0 / (SEARCH_YAW * 90.0)   # ~27 s = one full slow turn (yaw rate ~90 deg/s at full stick, 25.11)
# SEARCH WHEN LOST (7.12, off by default, --search-lost): after LOST keep turning SLOWLY ON THE SPOT toward the side she left,
# at most one full turn, then hover. Only yaw: no climb, no forward/side move (no obstacle sensors on the Neo) -> it cannot
# fly into anyone; stops at once on low battery / frozen video / Esc / when she is found.
# PD (7.12, off by default, --kd): the D part reacts to how FAST she moves off-centre (damps the overshoot of the 0.5 s delay;
# Team C used PD). SMOOTH (--smooth a): position = a * old + (1 - a) * new, removes box jitter before the controller.
# --colour (Nimer's idea): user score = (turban + clothes colour similarity) / 2
COMBO_MIN = 0.55        # combined score needed to (re)confirm a person as the user (first value; tune on crossing clips)
ENROL_N = 5             # template = mean of up to 5 enrolment views
ENROL_AUTO_MIN = 0.8    # offline auto-enrolment: turban score >= 0.8 AND the only person in the picture


def clip(v, m):
    return max(-m, min(m, v))


# FROZEN-PICTURE STOP (7.12): the lab library returns the LAST frame again when the video stream stalls
# (scrcpy getLastFrame), and a virtual stick stays HELD until the next move() -> a frozen picture would keep the drone
# turning on an old image. Standard in every follow-me drone: no fresh video -> hover. Here: the centre of the picture
# (DJI Fly overlays at the edges keep changing) has not changed for FREEZE_S, or no frame at all for FREEZE_S -> stop.
FREEZE_S = 0.6          # s without a new picture -> hover (loop delay ~0.5 s; at yaw 0.2 this is <= ~11 degrees extra)
FREEZE_DIFF = 0.05      # mean grey change (0-255) of the 96x54 centre thumbnail below this = the same picture


class FrozenWatch:
    def __init__(self, freeze_s=FREEZE_S, diff=FREEZE_DIFF):
        self.freeze_s, self.diff = freeze_s, diff
        self.prev = None
        self.t_new = None                       # time the picture last changed (or the last frame arrived)
        self.events = 0                         # how many times a freeze started
        self.was = False

    def update(self, frame, now):
        """frame = None (no frame) or a BGR image; returns True while the picture is frozen"""
        if frame is not None:
            H, W = frame.shape[:2]
            c = frame[int(0.2 * H):int(0.8 * H), int(0.2 * W):int(0.8 * W)]
            g = cv2.resize(cv2.cvtColor(c, cv2.COLOR_BGR2GRAY), (96, 54), interpolation=cv2.INTER_AREA).astype(np.float32)
            if self.prev is None or float(np.abs(g - self.prev).mean()) >= self.diff:
                self.t_new = now
            self.prev = g
        elif self.t_new is None:
            self.t_new = now
        f = self.frozen(now)
        if f and not self.was:
            self.events += 1
        self.was = f
        return f

    def frozen(self, now):
        return self.t_new is not None and now - self.t_new > self.freeze_s


class Follower:
    """Sticky-ID user choice + safety state. Feed it boxes, ids and the turban pick of one frame."""

    def __init__(self, guarded=True, relock=True, veto=None):
        self.veto, self.low_since, self.vetoes = veto, None, 0   # 11.12 score veto (None = off, as before)
        self.user_id, self.cand, self.cand_n, self.cand_since = None, None, 0, None
        self.last_seen = self.last_turban = None
        self.switches = self.blocked = self.relocks = 0
        self.guarded, self.relock = guarded, relock
        self.ema = {}                                   # smoothed user score per track ID
        self.first_seen = {}                            # track ID -> time it first appeared
        self.last_box = None                            # user's last box (for re-lock by position)
        self.aliases = set()                            # all tracker numbers she has had since the last real switch
        self.alone_relock = True                        # 19.12: LOST + alone -> new number needs only START_FRAMES

    def _near(self, b):
        """19.12: is box b where the user just was? (centre within RELOCK_DIST of her last box width)"""
        if self.last_box is None:
            return True
        lx, ly = (self.last_box[0] + self.last_box[2]) / 2, (self.last_box[1] + self.last_box[3]) / 2
        lw = max(1, self.last_box[2] - self.last_box[0], self.last_box[3] - self.last_box[1])   # review: max(w, h)
        return np.hypot((b[0] + b[2]) / 2 - lx, (b[1] + b[3]) / 2 - ly) / lw <= RELOCK_DIST

    def _relock(self, t, boxes, ids):
        """fix A: our ID is gone; a NEW ID where she just was = the same person with a new tracker number"""
        if not self.relock or self.last_box is None or self.last_seen is None or t - self.last_seen > RELOCK_S:
            return None
        lx, ly = (self.last_box[0] + self.last_box[2]) / 2, (self.last_box[1] + self.last_box[3]) / 2
        lw, lh = max(1, self.last_box[2] - self.last_box[0]), max(1, self.last_box[3] - self.last_box[1])
        best, bd = None, None
        for b, tid in zip(boxes, ids):
            if tid is None or tid == self.user_id or t - self.first_seen.get(tid, t) > RELOCK_S:
                continue                                # only NEW IDs (a stranger tracked for a while is never taken)
            d = np.hypot((b[0] + b[2]) / 2 - lx, (b[1] + b[3]) / 2 - ly) / lw
            if d <= RELOCK_DIST and abs((b[3] - b[1]) / lh - 1) <= RELOCK_H and (bd is None or d < bd):
                best, bd = tid, d
        return best

    def update(self, t, boxes, ids, colour_box, scores=None, mixed=False):
        """mixed=True: scores are turban+clothes (only then the score veto may act; turban-only is 0 from behind)"""
        if scores is not None:
            for tid, sc in zip(ids, scores):
                if tid is not None:
                    self.ema[tid] = 0.7 * self.ema.get(tid, sc) + 0.3 * sc
        for tid in ids:
            if tid is not None:
                self.first_seen.setdefault(tid, t)
        turban_id = None
        if colour_box is not None and boxes:
            k = max(range(len(boxes)), key=lambda j: m05.iou(boxes[j], colour_box))
            turban_id = ids[k]
        if turban_id is not None and turban_id == self.user_id:
            self.cand, self.cand_n, self.cand_since, self.last_turban = None, 0, None, t   # our user re-confirmed
        elif turban_id is not None:
            if turban_id == self.cand:
                self.cand_n += 1
            else:
                self.cand, self.cand_n, self.cand_since = turban_id, 1, t
            if self.user_id is None:
                ok = self.cand_n >= START_FRAMES
            elif not self.guarded:
                ok = self.cand_n >= SWITCH_FRAMES
            elif (self.alone_relock and self.user_id not in ids and all(i == turban_id for i in ids if i is not None)
                  and self.last_seen is not None and t - self.last_seen >= LOST_AFTER):
                # 19.12 FIX (H7 162817: numbers 17 -> 21 -> 29 while the code waited for her vanished number 1): when she is
                # LOST and the turban box is the ONLY person in view, use the first-lock rule (2 frames), not the 1 s switch.
                ok = self.cand_n >= START_FRAMES
            else:
                mine_visible = self.user_id in ids
                mine, theirs = self.ema.get(self.user_id, 0.0), self.ema.get(turban_id, 0.0)
                long_enough = t - self.cand_since >= SWITCH_SECONDS
                ok = long_enough and (not mine_visible or (mine < KEEP_MIN and theirs > mine + SWITCH_MARGIN))
                if long_enough and not ok:
                    self.blocked += 1                   # a switch the guard refused (she was visible and scoring)
            if ok:
                if self.user_id is not None:
                    self.switches += 1
                self.aliases = set()                    # a real switch to another person: forget the old numbers
                self.user_id,self.cand, self.cand_n, self.cand_since, self.last_turban = turban_id, None, 0, None, t
        else:
            self.cand, self.cand_n, self.cand_since = None, 0, None
        if self.user_id is not None and self.user_id not in ids:
            # 19.12 FIX (outdoor video, ~7 m): a passer-by had once got one of her numbers -> every time her own track
            # blinked, the code jumped to the passer (USER 0.00) and back, 5 times in 2 s. An old number now counts
            # only if that box is where she just was (same distance rule as the re-lock).
            fresh = self.last_seen is not None and self.last_box is not None and 0 <= t - self.last_seen <= ALIAS_S    # review: old alias only shortly after
            back = [(tid, b) for tid, b in zip(ids, boxes) if tid in self.aliases and fresh and self._near(b)]
            if self.relock and back:
                lx, ly = (self.last_box[0] + self.last_box[2]) / 2, (self.last_box[1] + self.last_box[3]) / 2
                self.user_id = min(back, key=lambda c: np.hypot((c[1][0] + c[1][2]) / 2 - lx, (c[1][1] + c[1][3]) / 2 - ly))[0]
            else:
                new = self._relock(t, boxes, ids)
                if new is not None:
                    self.user_id = new
                    self.relocks += 1
        if self.user_id is not None:
            self.aliases.add(self.user_id)
        box = boxes[ids.index(self.user_id)] if self.user_id is not None and self.user_id in ids else None
        if box is not None and self.veto is not None and mixed:        # 11.12 SCORE VETO: the tracker keeps a NUMBER by
            low = self.ema.get(self.user_id, 1.0) < self.veto          # position; when that box stops looking like her
            fresh = self.last_turban is not None and t - self.last_turban < VETO_S   # (no turban, unlike clothes) -> drop it
            if low and not fresh:
                self.low_since = t if self.low_since is None else self.low_since
                if t - self.low_since >= VETO_S:
                    self.vetoes += 1
                    self.user_id, self.aliases, self.low_since = None, set(), None
                    return None, "UNSURE"                          # last_seen stays -> LOST after LOST_AFTER -> search
            else:
                self.low_since = None
        if box is not None:
            self.last_seen, self.last_box = t, box
            others = sum(1 for tid in ids if tid != self.user_id)
            # fix C (7.12): the re-confirm rule only matters when someone else is in view (a tracker ID swap needs a second
            # person). Alone + same track = still her -> keep following (25.11 auto run: 27 s hover with her alone, score 0.42).
            if self.last_turban is not None and t - self.last_turban > MAX_NO_TURBAN and (others or not self.relock):
                return box, "UNSURE"
            return box, "FOLLOWING"
        if self.last_seen is None or t - self.last_seen >= LOST_AFTER:
            return None, "LOST"
        return None, "UNSURE"


# 10.12 MEASURED yaw stick -> turn rate of the real Neo through the DJI Fly virtual joystick (turn speed test 131340 + 1,900
# frames of flight 151217): DEAD ZONE |stick| <= 0.10 -> 0 deg/s; 0.15 ~3; 0.2 ~22; 0.3 ~30; 0.4 ~38; above 0.4 ESTIMATED.
# Replace with the STICK LADDER result (stick_ladder.py) when flown.
STICK_CURVE = ((0.0, 0.10, 0.15, 0.20, 0.30, 0.40, 1.00), (0.0, 0.0, 3.0, 22.0, 30.0, 38.0, 86.0))


def stick_dps(y):
    """deg/s the drone really turns for yaw stick y (measured curve, sign kept)"""
    return float(np.sign(y) * np.interp(abs(y), *STICK_CURVE))


def parse_zone(txt):
    """'enter,exit,stick' -> (0.30, 0.12, 0.20); '' -> None (= P control as before)"""
    if not txt:
        return None
    e, x, st = (float(v) for v in txt.split(","))
    if not (0 < x < e < 1 and 0 < st <= 0.5):
        raise ValueError(f"--zone {txt}: need 0 < exit < enter < 1 and 0 < stick <= 0.5")
    return e, x, st


class Controller:
    """P controller with dead band, max and rate limit. --predict adds a SMITH PREDICTOR for the loop delay (25.11):
    the picture we steer on is ~0.5 s old, so turns already commanded are not visible yet -> without it the drone keeps
    turning and overshoots. The predictor subtracts the turn still 'in the pipe' (commands of the last DELAY s x yaw rate)
    from the seen error: x_pred = x_seen - (degrees turned in the last DELAY s) / (HFOV/2)."""

    def __init__(self, max_yaw, use_forward, predict=False, delay=0.5, yaw_rate=90.0, hfov=76.1, use_side=False, edge_extra=0.0,
                 kd=0.0, smooth=0.0, search_s=0.0, kd_fwd=0.0, zone=None):
        self.max_yaw, self.use_forward, self.use_side = max_yaw, use_forward, use_side
        self.kd, self.smooth, self.search_s = kd, smooth, search_s     # all 0 = the 25.11 behaviour
        self.kd_fwd = kd_fwd                            # PD on DISTANCE (7.12, off): D on how fast her size changes
        self.target_h = TARGET_H                        # wanted box height; Gabi's ladder sets it from the first 2 s (hold start distance)
        self.h_f = self.h_prev = None                   # smoothed box height (steps make the height jump) and the previous one
        self.dh = 0.0
        self.cut, self.cut_blocked = False, 0           # 11.12 cut-off guard state (for logs / tests)
        self.th_prev = None
        self.x_f = self.x_prev = self.t_prev = None     # smoothed position, previous one (for D), its time
        self.dx = 0.0                                   # smoothed speed of the off-centre error (per s)
        self.lost_t = None                              # when the LOST state started (search timer)
        self.search_ended = False                       # one full search turn done without finding her
        self.seen = False                               # search only after she was followed once (not before the first lock)
        self.edge_extra = edge_extra                    # extra yaw cap added linearly from EDGE_START to the image edge (catches a fast walker)
        self.yaw = self.fwd = self.side = 0.0       # side: + = slide right (SIDE mode, 25.11)
        self.predict, self.delay, self.yaw_rate, self.hfov = predict, delay, yaw_rate, hfov
        self.hist = []                                  # (time, yaw sent)
        self.t_last = None
        self.last_x = 0.0                               # last seen off-centre error (for the search turn)
        # 10.12 ZONE control (idea from Team A, Technion; sizes ours): turn at ONE stick that is above the measured dead zone
        # while she is outside the middle zone, keep turning until she is well inside (exit < enter = hysteresis, no flicker),
        # else 0. Why: a P controller sends small sticks for small errors and the Neo ignores sticks below ~0.15 -> it never
        # finishes the turn. Size: margin to the edge > turn rate x delay (22 deg/s x 0.46 s = 10 deg = ~12 % of the picture).
        self.zone, self.zone_on = zone, 0
        self.search_yaw = zone[2] if zone else SEARCH_YAW   # zone: search at a stick that really turns (0.15 ~ 3 deg/s only)
        if search_s > 0 and not zone:                   # 13.12: the 10.12 fix was only active with --zone -> test 8 (--search-lost,
            self.search_yaw = SEARCH_STICK              # no --zone) would have searched at 0.15 = ~3 deg/s (barely turns).
        if search_s > 0:                                # 10.12: ONE full turn at the REAL speed (0.20 ~ 22 deg/s -> ~16 s), not
            self.search_s = min(search_s, 360.0 / max(1.0, stick_dps(self.search_yaw)))   # 27 s (= ~1.7 turns: the spinning seen 10.12)

    def _in_pipe(self, now):
        """degrees the drone has been commanded to turn in the last `delay` seconds (not yet seen in the picture)"""
        self.hist = [(t, y) for t, y in self.hist if now - t <= self.delay + 0.2]
        deg, prev = 0.0, None
        for t, y in self.hist:
            if prev is not None and now - t <= self.delay:
                deg += self._dps(prev[1]) * (t - prev[0])
            prev = (t, y)
        if prev is not None:
            deg += self._dps(prev[1]) * max(0.0, now - prev[0])
        return deg

    def _dps(self, y):
        """turn rate for the predictor: zone mode = measured curve (dead zone); else the old linear guess (unchanged)"""
        return stick_dps(y) if self.zone else y * self.yaw_rate

    def step(self, box, state, W, H, now=None):
        now = time.perf_counter() if now is None else now     # the twin passes its video time (it runs slower/faster than real time)
        want_yaw = want_fwd = want_side = 0.0
        if state == "FOLLOWING" and box is not None:
            x1, y1, x2, y2 = box
            x_err = ((x1 + x2) / 2 - W / 2) / (W / 2)
            if self.smooth > 0 and self.x_f is not None:
                x_err = self.smooth * self.x_f + (1 - self.smooth) * x_err
            if self.x_prev is not None and now - self.t_prev > 1e-3:
                self.dx = 0.6 * self.dx + 0.4 * (x_err - self.x_prev) / (now - self.t_prev)
            self.x_f = self.x_prev = x_err
            self.t_prev = now
            self.last_x = x_err
            self.lost_t, self.search_ended, self.seen = None, False, True
            if self.predict:
                x_err -= self._in_pipe(now) / (self.hfov / 2)
            if self.zone:                               # 10.12 ZONE control (turning only; side/forward unchanged)
                enter, exit_, stick = self.zone
                if self.zone_on == 0 and abs(x_err) > enter:
                    self.zone_on = 1 if x_err > 0 else -1
                elif self.zone_on != 0 and (abs(x_err) < exit_ or np.sign(x_err) != self.zone_on):
                    self.zone_on = 0
                want_yaw = self.zone_on * stick
                if self.use_side and abs(x_err) > X_DEAD:
                    want_side = clip(K_SIDE * x_err, MAX_SIDE)
            elif abs(x_err) > X_DEAD:
                if self.use_side:                   # SIDE mode: slide with her, turn only half as much
                    want_side = clip(K_SIDE * x_err, MAX_SIDE)
                    want_yaw = clip(0.5 * K_YAW * x_err, self.max_yaw)
                else:
                    cap = self.max_yaw + self.edge_extra * max(0.0, abs(x_err) - EDGE_START) / (1.0 - EDGE_START)
                    want_yaw = clip(K_YAW * x_err + self.kd * self.dx, cap)
            h = (y2 - y1) / H
            if self.kd_fwd > 0:                         # distance PD: smooth the height first (legs/steps), then D
                self.h_f = h if self.h_f is None else 0.6 * self.h_f + 0.4 * h
                h = self.h_f
            h_err = self.target_h - h
            if self.kd_fwd > 0:
                if self.h_prev is not None and self.th_prev is not None and now - self.th_prev > 1e-3:
                    self.dh = 0.6 * self.dh + 0.4 * (h_err - self.h_prev) / (now - self.th_prev)
                self.h_prev, self.th_prev = h_err, now
            if self.use_forward and abs(h_err) > H_DEAD:
                want_fwd = clip(K_FWD * h_err + self.kd_fwd * self.dh, MAX_FWD)
            # 11.12 CUT-OFF GUARD (measured): box touching the top/bottom edge = legs or head outside the picture, so the
            # box looks SHORTER than the person -> 'she is far' -> forward toward a user who is already close (8.12 hall:
            # 190 frames, fwd +0.05..+0.16). Then never push forward; backing off stays as computed (a cut box is at
            # least that tall, so 'too close' is still true). 17 % of level FOLLOWING frames were cut.
            self.cut = y1 <= CUT_EDGE * H or y2 >= (1 - CUT_EDGE) * H
            if self.cut and want_fwd > 0:
                want_fwd = 0.0
                self.cut_blocked += 1
        if state != "FOLLOWING":
            self.zone_on = 0
            self.x_f = self.x_prev = None
            self.dx = 0.0
            self.h_f = self.h_prev = None
            self.dh = 0.0
        if state == "LOST" and self.lost_t is None:
            self.lost_t = now
        searching = (self.search_s > 0 and self.seen and state == "LOST" and self.lost_t is not None
                     and now - self.lost_t <= self.search_s and not self.search_ended)
        if state == "LOST" and self.search_s > 0 and self.lost_t is not None and now - self.lost_t > self.search_s:
            self.search_ended = True                # one full turn, not found -> hover
        if (state == "UNSURE" and abs(self.last_x) > X_DEAD) or searching:   # search: turn slowly toward where she left
            self.fwd = self.side = 0.0
            self.yaw = self.search_yaw * (1 if self.last_x >= 0 else -1)
        elif state != "FOLLOWING":                  # LOST / low battery: hover at once, no rate limit
            self.yaw = self.fwd = self.side = 0.0
        else:
            self.side += clip(want_side - self.side, RATE)
            if self.zone:                               # zone: jump straight to the stick (ramping through the dead zone = lost time)
                self.yaw = want_yaw
            else:
                self.yaw += clip(want_yaw - self.yaw, RATE)
            self.fwd += clip(want_fwd - self.fwd, RATE)
        self.hist.append((now, self.yaw))
        return round(self.yaw, 3), round(self.fwd, 3)


PANEL_H = 300   # 16.12 (Dareen): all text goes in a black strip ABOVE the picture (it hid the picture before)


def with_panel(img, txt, ph=PANEL_H):
    """16.12: txt = black canvas (same size as img) with the text lines drawn at their usual places. The rows that hold
    text are packed one under the other into a strip of fixed height ph and put ABOVE the picture (nothing covers it)."""
    rows = np.where((txt.max(axis=2) > 0).any(axis=1))[0]
    panel = np.zeros((ph, img.shape[1], 3), np.uint8)
    if len(rows):
        bands, s0, pr = [], rows[0], rows[0]
        for r in rows[1:]:
            if r > pr + 1:
                bands.append((s0, pr))
                s0 = r
            pr = r
        bands.append((s0, pr))
        strip = np.vstack([np.vstack([txt[max(0, a0 - 3):b0 + 4], np.zeros((3, txt.shape[1], 3), np.uint8)]) for a0, b0 in bands])
        if strip.shape[0] > ph:                      # too many lines: shrink the strip to fit (still readable)
            k = ph / strip.shape[0]
            strip = cv2.resize(strip, (max(1, int(strip.shape[1] * k)), ph), interpolation=cv2.INTER_AREA)
        panel[:strip.shape[0], :strip.shape[1]] = strip
    return np.vstack([panel, img])


def draw(fr, boxes, ids, box, state, uid, yaw, fwd, fps, head, scores, txt=None):
    """Box tags show the USER SCORE (is this our user? 0..1), not YOLO's detection confidence.
    16.12: txt = a black canvas -> the header/status text goes there (with_panel puts it above the picture)."""
    col = {"FOLLOWING": (0, 220, 0), "UNSURE": (0, 200, 255), "LOST": (0, 0, 255), "LOW_BATTERY": (0, 0, 255), "VIDEO_FROZEN": (0, 0, 255)}[state]
    for b, tid, sc in zip(boxes, ids, scores):
        if b != box:
            cv2.rectangle(fr, tuple(b[:2]), tuple(b[2:]), (255, 120, 0), 2)
            m05.label_box(fr, f"person {sc:.2f}", b[0], b[1], (255, 120, 0), 0.55)
    if box is not None:
        sc = scores[boxes.index(box)]
        cv2.rectangle(fr, tuple(box[:2]), tuple(box[2:]), col, 3)
        m05.label_box(fr, f"USER {sc:.2f} (id {uid})", box[0], box[1], col, 0.75)
    tt = fr if txt is None else txt
    cv2.putText(tt, "tag number = user score (0 = not the user, 1 = surely the user)", (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    H = fr.shape[0]
    cv2.putText(tt, head, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    if state == "VIDEO_FROZEN":
        cv2.putText(tt, "VIDEO FROZEN - HOVERING", (40, fr.shape[0] // 2), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 0, 255), 4)
    if state == "LOW_BATTERY":
        cv2.putText(tt, "DRONE BATTERY LOW - LAND NOW", (40, fr.shape[0] // 2), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 0, 255), 4)
    cv2.putText(tt, f"{state}   yaw {yaw:+.2f}  fwd {fwd:+.2f}   {fps:4.1f} FPS", (10, H - 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, col, 2)


def main():
    ap = argparse.ArgumentParser(description="M06: follow THE user (sticky ID + states + controller)")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--video", help="recorded clip (offline)")
    src.add_argument("--live", action="store_true", help="live drone camera")
    ap.add_argument("--dry", action="store_true", help="live: show commands, send nothing")
    ap.add_argument("--side", action="store_true", help="SIDE mode: also slide sideways with the user (test after FOLLOW TEST)")
    ap.add_argument("--forward", action="store_true", help="also send forward/back (distance)")
    ap.add_argument("--model", default="yolo11n.pt")
    ap.add_argument("--kd", type=float, default=0.0, help="PD: D gain on the off-centre speed (0 = P only, as flown 25.11)")
    ap.add_argument("--smooth", type=float, default=0.0, help="smooth the user position (0 = off, 0.5 = half old + half new)")
    ap.add_argument("--search-lost", action="store_true", help="when LOST: slow turn on the spot toward her side, max one full turn")
    ap.add_argument("--no-freeze-stop", action="store_true", help="switch OFF the frozen-picture hover (on by default since 7.12)")
    ap.add_argument("--no-raw", action="store_true", help="do NOT save the clean (no boxes) video <name>_raw.mp4 (saved by default since 7.12)")
    ap.add_argument("--tracker", default="botsort")
    ap.add_argument("--max-yaw", type=float, default=0.25)
    ap.add_argument("--edge-extra", type=float, default=0.0, help="extra yaw cap near the image edge (e.g. 0.2); 0 = off. Test in twin.py --sweep-edge first")
    ap.add_argument("--seconds", type=float, default=0, help="stop after N s (0 = until Esc / end)")
    ap.add_argument("--colour", action="store_true", help="user score = turban + clothes colour (enrol with E)")
    ap.add_argument("--w-turban", type=float, default=0.5, help="weight of the turban in the user score, rest = clothes (7.12; 0.5 = until now)")
    ap.add_argument("--zone", default="", help='10.12 ZONE control for turning: "enter,exit,stick", e.g. "0.30,0.12,0.20"')
    ap.add_argument("--predict", action="store_true", help="Smith predictor for the ~0.5 s loop delay (test in the simulator first)")
    ap.add_argument("--delay", type=float, default=0.5, help="loop delay for --predict (s; 25.11 field: ~0.5)")
    ap.add_argument("--yaw-rate", type=float, default=90.0, help="deg/s at full yaw stick for --predict (to be measured, B3b)")
    ap.add_argument("--veto", type=float, default=0.0, help="11.12 score veto: drop the lock when the locked box scores < this for 1 s (0 = off; try 0.25)")
    ap.add_argument("--old-switch", action="store_true", help="old sticky rule (3 turban frames) instead of the guarded switch")
    ap.add_argument("--head", type=float, default=HEAD_DEFAULT, help="head area for the turban (0.20 default; M05 used 0.35)")
    a = ap.parse_args()
    try:
        import lap  # noqa: F401
    except ImportError:
        sys.exit("The tracker needs one extra package. Run:  python -m pip install lap   then start again.")

    model = m05.load_model(a.model)
    m05.HEAD_PART = a.head                                     # used by the hybrid pick and the user score
    m05.TURBAN_HSV = m05.TURBAN_HSV_FLIGHT                     # 7.12: indoor turban colour too
    fol, ctl = Follower(guarded=not a.old_switch, veto=a.veto or None), Controller(a.max_yaw, a.forward, a.predict, a.delay, a.yaw_rate, use_side=a.side, edge_extra=a.edge_extra,
                                                              kd=a.kd, smooth=a.smooth, search_s=SEARCH_FULL_S if a.search_lost else 0.0, zone=parse_zone(a.zone))
    OUT.mkdir(parents=True, exist_ok=True)
    name = ((Path(a.video).stem if a.video else time.strftime("live_%Y%m%d_%H%M%S")) + ("_colour" if a.colour else "")
            + ("_old" if a.old_switch else "") + ("_pred" if a.predict else "") + (f"_head{int(a.head * 100)}" if a.head != HEAD_DEFAULT else ""))
    mode = "OFFLINE" if a.video else ("LIVE DRY (nothing sent)" if a.dry else "LIVE - SENDING " +
                                      ("yaw+forward" if a.forward else "yaw only"))
    head = (f"M06 follow  {a.model.replace('.pt', '')} + {a.tracker} + turban (head {a.head:.0%}"
            f"{', old switch' if a.old_switch else ', guarded switch'})   {mode}")
    print(head)
    drone = cap = None
    if a.video:
        cap = cv2.VideoCapture(a.video)
        if not cap.isOpened():
            sys.exit(f"Cannot open {a.video}")
        vfps = cap.get(cv2.CAP_PROP_FPS) or 25
    else:
        from drone_interface import Drone
        drone = Drone().__enter__()
    send = drone is not None and not a.dry
    part, wsize = 0, None
    writer, rwriter, rows, n, t_start = None, None, [], 0, time.perf_counter()
    counts = {"FOLLOWING": 0, "UNSURE": 0, "LOST": 0, "LOW_BATTERY": 0, "VIDEO_FROZEN": 0}
    real = drone is not None and hasattr(drone, "battery_percent") and not os.environ.get("DRONE_SIM")
    drone_batt, low_batt, was_airborne, landed_at = "", False, False, None
    fps, t_prev = 0.0, time.perf_counter()
    watch, frozen = FrozenWatch(freeze_s=1e9 if a.no_freeze_stop else FREEZE_S), False   # frozen-picture stop (live only)
    try:                                                       # laptop battery in the log = clean, comparable speed results
        import psutil
    except ImportError:
        psutil = None
    batt, plugged = "", ""
    enrol = []                                                 # clothes-colour views of the user ("this is me")
    template = None
    want_enrol = False
    last_e = 0.0

    def enrol_view(fr, boxes, tscores, need_alone):
        """add one view of the user's clothes: the only person, or the clearest turban (>= 0.5)"""
        nonlocal template
        if not boxes:
            return False
        k = max(range(len(boxes)), key=lambda j: tscores[j])
        if need_alone and (len(boxes) != 1 or tscores[k] < ENROL_AUTO_MIN):
            return False
        if not need_alone and len(boxes) > 1 and tscores[k] < 0.5:
            return False
        c = body_crop(fr, boxes[k])
        if c is None:
            return False
        enrol.append(colour_feat(c))
        del enrol[:-ENROL_N]
        template = np.mean(enrol, 0).astype(np.float32)
        print(f"  enrolled view {len(enrol)} (t = {t:.1f} s)")
        return True

    try:
        while True:
            if cap is not None:
                ok, fr = cap.read()
                if not ok:
                    break
                t = n / vfps                                   # video time
            else:
                fr = drone.get_frame()
                if fr is None:
                    if send and watch.update(None, time.perf_counter()):
                        drone.stop()                           # no video at all -> hover (stick would stay held)
                    time.sleep(0.01)
                    continue
                fr = fr.copy()
                t = time.perf_counter() - t_start
                frozen = watch.update(fr, time.perf_counter())
            if a.seconds and t >= a.seconds:
                break
            H, W = fr.shape[:2]
            r = model.track(fr, persist=True, classes=[0], conf=m05.CONF, tracker=f"{a.tracker}.yaml", verbose=False)[0]
            boxes = r.boxes.xyxy.cpu().numpy().astype(int).tolist()
            ids = r.boxes.id.cpu().numpy().astype(int).tolist() if r.boxes.id is not None else [None] * len(boxes)
            mask = m05.turban_mask_boxes(fr, boxes)              # 9.12 speed: colour only where the hybrid reads it (identical picks 240/240)
            colour_box = m05.hybrid_user(mask, boxes)
            scores = user_scores(mask, boxes)                  # turban score per box
            if a.colour:
                if want_enrol or (cap is not None and len(enrol) < ENROL_N):
                    enrol_view(fr, boxes, scores, need_alone=cap is not None)
                    want_enrol = False
                if template is not None:                       # combined score decides who the user is
                    scores = [a.w_turban * ts + (1 - a.w_turban) * colour_similarity(template, fr, b)
                              for ts, b in zip(scores, boxes)]               # 7.12 weighted mix (0.5 = until now)
                    k = max(range(len(boxes)), key=lambda j: scores[j]) if boxes else None
                    colour_box = boxes[k] if k is not None and scores[k] >= COMBO_MIN else None
            box, state = fol.update(t, boxes, ids, colour_box, scores, mixed=a.colour and template is not None)
            if real and n % 30 == 0:                          # ~once a second: drone battery + landed? (screen reads, ms)
                try:
                    pb = drone.battery_percent()
                    if pb is not None:
                        drone_batt = pb
                        if pb <= LOW_BATTERY and not low_batt:
                            low_batt = True
                            print(f"  !!! DRONE BATTERY {pb}% - following stopped, hovering. LAND NOW (by hand). !!!")
                    air = drone.in_flight_ui()
                    if air:
                        was_airborne = True
                    elif was_airborne and drone.on_ground_ready():
                        landed_at = t                             # landed -> stop (record "until landing")
                except Exception:
                    pass
            if low_batt:
                state = "LOW_BATTERY"                             # never follow on a low battery
            elif frozen:
                state = "VIDEO_FROZEN"                            # old picture -> never steer on it, hover
            yaw, fwd = ctl.step(box, state, W, H)
            if send:
                if state == "FOLLOWING":
                    drone.send_speeds(forward=fwd, right=ctl.side, yaw_cw=yaw)
                elif a.search_lost and state in ("UNSURE", "LOST") and yaw:
                    drone.send_speeds(yaw_cw=yaw)             # search turn on the spot only (no forward / side)
                else:
                    drone.stop()
            now = time.perf_counter()
            fps = 0.9 * fps + 0.1 / max(1e-3, now - t_prev) if n else 0.0
            t_prev = now
            counts[state] += 1
            if psutil is not None and n % 30 == 0:
                b = psutil.sensors_battery()
                if b is not None:
                    batt, plugged = b.percent, int(b.power_plugged)
            rows.append([round(t, 2), state, fol.user_id if box is not None else "", *(box or ["", "", "", ""]),
                         yaw, fwd, round(fps, 1), batt, plugged, drone_batt])
            tag = head + ("" if not a.colour else ("  + colour (enrolled)" if template is not None else
                                                   "  + colour: NOT enrolled - user alone in view, press E"))
            raw = None if a.no_raw else fr.copy()               # CLEAN frame (no boxes/text) saved next to the annotated video
            txt = np.zeros_like(fr)                             # 16.12: text strip above the picture
            draw(fr, boxes, ids, box, state, fol.user_id, yaw, fwd, fps, tag, scores, txt=txt)
            if a.seconds:                                       # big countdown so everyone sees when the test ends
                left = max(0, a.seconds - t)
                cv2.putText(txt, f"{left:4.0f} s left", (fr.shape[1] - 330, 110), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 255, 255), 3)
            fr = with_panel(fr, txt)
            if writer is not None and (W, H) != wsize:   # picture size changed (e.g. DJI Fly view switched): new file part
                writer.release()
                if rwriter is not None:
                    rwriter.release()
                writer, rwriter, part = None, None, part + 1
            if writer is None:
                wsize = (W, H)
                writer = cv2.VideoWriter(str(OUT / f"{name}_follow{'' if part == 0 else f'_part{part}'}.mp4"), cv2.VideoWriter_fourcc(*"mp4v"),
                                         vfps if cap is not None else 15, (fr.shape[1], fr.shape[0]))   # 16.12: picture + text strip
                if raw is not None:
                    rwriter = cv2.VideoWriter(str(OUT / f"{name}_raw{'' if part == 0 else f'_part{part}'}.mp4"), cv2.VideoWriter_fourcc(*"mp4v"),
                                              vfps if cap is not None else 15, (W, H))
            writer.write(fr)
            if rwriter is not None and raw is not None:
                rwriter.write(raw)
            n += 1
            if landed_at is not None:
                print(f"  landed (DJI Fly shows Take Off again) at {landed_at:.0f} s - recording stopped.")
                break
            if drone is not None:
                cv2.imshow("M06 follow (Esc = hover + stop)", fr)
                key = cv2.waitKey(1) & 0xFF
                if key == 27:
                    break
                if key in (ord("e"), ord("E")) and a.colour and time.perf_counter() - last_e > 1.0:
                    want_enrol, last_e = True, time.perf_counter()     # held E / auto-repeat = one view per second
            elif n % 200 == 0:
                print(f"  {t:5.0f} s done ...")
    except KeyboardInterrupt:
        print("\nStopped with Ctrl+C.")
    finally:
        if drone is not None:
            drone.stop()
            drone.__exit__(None, None, None)
            cv2.destroyAllWindows()
        if cap is not None:
            cap.release()
        if writer is not None:
            writer.release()
        if rwriter is not None:
            rwriter.release()
    with open(OUT / f"{name}_follow.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time_s", "state", "user_id", "x1", "y1", "x2", "y2", "yaw", "forward", "fps",
                    "laptop_battery_pct", "plugged_in", "drone_battery_pct"])
        w.writerows(rows)
    tot = max(1, n)
    print(f"\n{n} frames: FOLLOWING {100 * counts['FOLLOWING'] / tot:.0f}%  UNSURE {100 * counts['UNSURE'] / tot:.0f}%  "
          f"LOST {100 * counts['LOST'] / tot:.0f}%   ID switches by turban: {fol.switches}"
          f"   switches refused by the guard: {fol.blocked}")
    print(f"Saved: {OUT / (name + '_follow.mp4')}  (+ .csv)")


if __name__ == "__main__":
    main()
