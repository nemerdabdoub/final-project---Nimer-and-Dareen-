"""
gimbal_follow.py - Project 3760 (10.12 prototype): the camera TILT follows the user (up/down), so the user stays in the
middle of the picture when the drone flies high (menu 12: ~1.9 m, camera starts at -30 deg).

WHY NOT A NORMAL (CONTINUOUS) GIMBAL CONTROLLER: the only way to tilt the DJI Neo camera from the laptop is a drag on the
DJI Fly screen (gimbal.py, ~11.4 px per degree, open loop - the angle is never read back) and one drag takes ~1 s. A
continuous controller would drag all the time, fight the stick touches and drift. So this is an EVENT controller
("nudges"), like a photographer who re-frames only when the subject is near the edge:
  * dead band: nothing happens while the user's box centre is in the middle 30-70 % of the picture height
  * persistence: the user must stay outside the band for PERSIST_S (one bad frame / a jump of the box never moves the camera)
  * one nudge = a small proportional step (4..10 deg), then a COOLDOWN (the picture comes ~0.5 s late + the tracker settles)
  * only while FOLLOWING the locked user for some time (never chase UNSURE / LOST / another person)
  * soft limits for the estimated angle (indoors -60 .. 0 deg), max nudges per test (runaway guard)
  * a box taller than 75 % of the picture = too close: tilting cannot fix that (it is the distance controller's job)

Typical bugs handled in advance (and tested in test_control_signs.py):
  - sign error (box high in the picture must tilt UP = positive degrees)
  - oscillation / hunting (dead band + persistence + cooldown + proportional step capped at 10 deg)
  - acting on a wrong or lost track (FOLLOWING for >= STABLE_S only)
  - open-loop drift (estimated angle kept, clamped, used again to level the camera at the end)
  - touch conflict with the sticks (session.py holds the sticks at zero while a drag runs and shares the touch lock with Land)
  - a failed drag (adb error) -> follow switched OFF for the rest of the flight (fail safe, logged)
"""
VFOV_DEG = 60.0         # ESTIMATED vertical field of view of the picture (deg); smaller value = smaller, safer steps
DEAD = float(__import__("os").environ.get("GF_DEAD_TEST", 0.20))   # dead band (env only for the simulator wiring test): |centre - 0.5| < DEAD (of the picture height) -> no nudge
PERSIST_S = 0.8         # outside the dead band this long before a nudge
COOLDOWN_S = 3.0        # after a nudge: wait this long (delay 0.5 s + tracker settles)
STABLE_S = 1.0          # FOLLOWING the same lock this long before the first nudge
STEP_MIN, STEP_MAX = 4.0, 10.0
LIM_LO, LIM_HI = -60.0, 0.0
MAX_NUDGES = 20
TOO_BIG = 0.75          # box taller than this share of the picture -> too close, leave it to the distance controller


import json
import math
import os

CALIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "3_EVIDENCE", "gimbal_calib.json")
FAST_MS, SLOW_MS = 700, 1500


def picture_shift(a_bgr, b_bgr):
    """10.12: vertical shift of the picture from a to b in pixels (+ = content moved DOWN = camera tilted UP), and the
    phase-correlation response (0..1, < 0.05 = not trustworthy). Uses the whole picture (the background dominates)."""
    import cv2
    import numpy as np
    H, W = a_bgr.shape[:2]
    sc = 320.0 / W
    g = [cv2.cvtColor(cv2.resize(x, (320, max(8, int(H * sc)))), cv2.COLOR_BGR2GRAY).astype(np.float32) for x in (a_bgr, b_bgr)]
    win = cv2.createHanningWindow((g[0].shape[1], g[0].shape[0]), cv2.CV_32F)
    (dx, dy), resp = cv2.phaseCorrelate(g[0], g[1], win)
    return dy / sc, float(resp)


def deg_from_shift(dy_px, H, vfov_deg):
    """pinhole: shift = f * tan(angle), f = (H/2) / tan(vfov/2)"""
    f = (H / 2) / math.tan(math.radians(vfov_deg) / 2)
    return math.degrees(math.atan(dy_px / f))


def vfov_from_shift(dy_px, H, deg):
    """the inverse: a known tilt (deg) moved the picture dy_px -> vertical field of view"""
    return math.degrees(2 * math.atan((H / 2) * math.tan(math.radians(abs(deg))) / max(1e-6, abs(dy_px))))


def feet_angle(y_feet, H, cam_deg, vfov):
    """10.12 GROUND-PLANE DISTANCE: angle (deg) below horizontal from the camera to the user's feet.
    cam_deg = camera tilt (negative = down), y_feet = bottom of the box in pixels."""
    f = (H / 2) / math.tan(math.radians(vfov) / 2)
    return -cam_deg + math.degrees(math.atan((y_feet - H / 2) / f))


def ground_ratio(alpha_target, alpha_now):
    """distance at the start / distance now = tan(alpha_now) / tan(alpha_target)  (camera height cancels).
    > 1 = user closer than at the start. None if an angle is not usable (feet above the horizon / straight below)."""
    if not (2.0 < alpha_target < 85.0 and 2.0 < alpha_now < 85.0):
        return None
    return math.tan(math.radians(alpha_now)) / math.tan(math.radians(alpha_target))


def load_calib():
    """measured by auto_ground_check.py (menu 1). Returns (vfov_deg, drag_ms, source text)."""
    try:
        c = json.load(open(CALIB))
        v = float(c["vfov_deg"]) if c.get("vfov_deg") and 30 <= float(c["vfov_deg"]) <= 100 else VFOV_DEG
        ms = FAST_MS if c.get("fast_ok") else SLOW_MS
        return v, ms, f"calib {c.get('date', '?')}: vfov {v:.0f} deg, fast drag {'OK' if c.get('fast_ok') else 'NOT OK -> slow'}"
    except Exception:
        return VFOV_DEG, FAST_MS, "no calibration (estimated vfov 60 deg, fast drag not measured)"


class GimbalFollow:
    def __init__(self, start_deg, lo=LIM_LO, hi=LIM_HI, vfov=VFOV_DEG):
        self.vfov = vfov
        self.deg = float(start_deg)                    # ESTIMATED camera angle (open loop)
        self.lo, self.hi = lo, hi
        self.out_since = None
        self.next_ok = 0.0
        self.follow_since = None
        self.nudges = 0
        self.bad = 0
        self.off = False                               # set True after a failed drag

    def update(self, t, state, box, H):
        """Returns a nudge in degrees (+ = camera up) or None. Call once per frame."""
        if self.off or self.nudges >= MAX_NUDGES:
            return None
        if state != "FOLLOWING" or box is None or H <= 0:
            self.follow_since, self.out_since = None, None
            return None
        if self.follow_since is None:
            self.follow_since = t
        x1, y1, x2, y2 = box
        h = (y2 - y1) / H
        cy = (y1 + y2) / 2 / H
        err = cy - 0.5                                 # < 0: user high in the picture -> camera up
        cut_top = y1 <= 0.02 * H and cy < 0.45         # head cut at the top edge
        cut_bot = y2 >= 0.98 * H and cy > 0.55         # feet cut at the bottom edge
        outside = (abs(err) > DEAD or cut_top or cut_bot) and h < TOO_BIG
        if not outside:
            self.out_since = None
            return None
        if self.out_since is None:
            self.out_since = t
        if t - self.follow_since < STABLE_S or t - self.out_since < PERSIST_S or t < self.next_ok:
            return None
        step = -err * self.vfov
        step = max(STEP_MIN, min(STEP_MAX, abs(step))) * (1 if step > 0 else -1)
        target = max(self.lo, min(self.hi, self.deg + step))
        step = target - self.deg
        if abs(step) < 2.0:                            # at a soft limit: nothing useful to do
            return None
        return step

    def done(self, t, step):
        """Call after the drag really finished."""
        self.deg += step
        self.nudges += 1
        self.next_ok = t + COOLDOWN_S
        self.out_since = None

    def measured(self, asked, meas, resp, good=0.3):
        """10.12 CLOSED LOOP: the picture shift says how far the camera REALLY moved. With a trustworthy match, correct the
        estimated angle; if the camera did not respond (< 25 % of the asked move) 3 times in a row -> follow OFF (the drag
        is not reaching the handle). Returns a short text for the log."""
        if resp < good:
            return "not used (match too low)"
        self.deg += meas - asked
        self.bad = self.bad + 1 if abs(meas) < 0.25 * abs(asked) else 0
        if self.bad >= 3:
            self.off = True
            return f"camera did NOT move 3 times -> follow OFF (estimate {self.deg:.0f} deg)"
        return f"estimate corrected to {self.deg:.0f} deg"

    def failed(self):
        self.off = True
