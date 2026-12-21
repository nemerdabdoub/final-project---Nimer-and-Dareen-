"""
session.py - Project 3760: ALL tracking-milestone (7.12) flight tests in ONE go, one video, one log, guided on screen.

Nimer only presses SPACE = next step (each step WAITS for SPACE before anything moves = our permission rule), Esc = end.
T = take off, L = land (DJI Fly buttons, like record_video.py). FORCE_LAND.bat and the battery stop (<= 15 %, Dareen 11.12) work all the time.
The screen shows for every step: what the PILOT does, what the USER does, and a timer.

Steps:  READY -> STOP TEST -> TURN TEST -> FOLLOW TEST -> SIDE TEST -> FROM ABOVE -> DELAY TEST -> TURN SPEED TEST -> END
  python run_with_adb.py session.py                (GPU python; model yolo11n; max yaw 0.2)
  python run_with_adb.py session.py --model yolo11m.pt
  Simulator check (no drone): set DRONE_SIM=<video>, add --auto-advance (presses SPACE by itself)
Output: 3_EVIDENCE/m06_tracking/session_<time>.mp4 (everything, 25 fps real time) + session_<time>.csv (step column).
"""
import argparse
import csv
import os
import sys
import threading
import time
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m05
import m06_follow as F
from user_score import user_scores, body_crop, colour_feat, colour_similarity, Gallery
import numpy as np
from command_delay_test import small_grey, shift_px
from ovh_control import ovh_push, OvhPD, OvhFF, OvhMW                  # 15.12: overhead push with optional minimum (dead-zone compensation)

OUT = Path(__file__).resolve().parent.parent / "3_EVIDENCE" / "m06_tracking"
VIDEO_FPS = 25
# real-time COMMANDS for the user: spoken by the laptop (Windows voice) + shown big. (seconds into the step, text)
LADDER = ("STAND TEST", "STEP TEST", "STAND ABOVE", "STEP ABOVE", "SLIDE ABOVE")   # Gabi's ladder (meeting 7.12)
HOLD_S = 2.0            # ladder: first 2 s measure the user's size, then the drone keeps THAT distance (works level and from above)
CLIMB_STICK = 0.3       # from-above ladder: the drone climbs by itself with this up stick ...
CLIMB_MAX_S = 12.0      # ... until SPACE (pilot reads H ~3 m on the phone) or this limit; the climb time is logged = climb rate
MIN_TAKEOFF_BATT = 30   # Dareen 11.12: no take-off below 30 % (landing now at 15 %: ~1.8 min of margin at 8.5 %/min measured). Was 55.
def _simple_test(tid):
    """12.12: say/show the SIMPLE test name (test 2, STEPS) - files keep the internal id"""
    try:
        import test_set as _TS
        return _TS.simple_name(tid)
    except Exception:
        return f"test {tid}"


LOCK_UNDER_S = 10.0     # 9.12: from above, lock on the person under the drone during the first 10 s of a test
                        # (max wait ~1.5 % battery: measured 8.5 %/min on 8.12; after 10 s the normal turban pick takes over)
TURBAN_STEER_S = 10.0   # 9.12 FIX 2: steer on the turban patch at most 10 s after YOLO last had the user
OVH_K, OVH_DEAD, OVH_MAX = 0.5, 0.08, 0.15   # OVERHEAD follow (8.12): gain, dead band (share of picture), max stick (slow)
AH_SETTLE, AH_TOL, AH_CREEP = 1.2, 10.0, 50.0   # 16.12 auto height (Gemini check): wait 1.2 s after each burst = brake 0.4 + video 0.55 + 0.25 window (0.55 s video delay + coasting),
HEAD_MIN_A = 0.0003   # 19.12: head patch is 0.05-0.2 % of the frame in flight (measured 4H/9H/TH7); the 0.3 % default never fired
                                               # then measure; done within 10 cm below the target; short bursts in the last 50 cm
TAKEOFF_COUNT, GAP_S, LAND_WARN_S = 3.0, 1.0, 3.0   # 16.12 (Dareen): were 10 / 5 / 10 s - less hovering, more tests per battery
OVH_KD = 0.0                                 # 16.12: D term (brake) for the overhead slide; 0 = off (old rule)
_OVH_PD = {}                                 # one OvhPD per axis, made on first use


OVH_HYST = 0.0               # 18.12 hysteresis (--ovh-hyst)
OVH_PRED = 0.0               # 19.12 predictive braking horizon in s (--ovh-pred; 0 = off)
OVH_MW = False               # 18.12 night: MOVE-AND-WAIT controller (--ovh-mw; ovh_control.OvhMW, mw_sim.py)
# 19.12 late REQUIREMENT -> DESIGN: the user must end within 0.30 m of the spot under/before the drone (step test band).
# The old dead band 0.08 picture units = 0.51 m sideways / 0.33 m forward was WIDER than that, so the drone stopped 0.2-0.5 m
# off and never corrected (13 flights 19.12). Now the dead band is set in GROUND METRES from the requirement, same both axes.
ACC_M = 0.30                 # requirement (step test settles within +-0.30 m)
OVH_DEAD_M = 0.21            # dead band per axis in metres = ACC_M / sqrt(2): the dead SQUARE fits inside the 0.30 m CIRCLE
                             # (review: 0.27 per axis allowed 0.38 m on the diagonal). Sim: calm 6.6 -> 8.4/9, windy 2.5 -> 6.0/9, flips 0.06/s
OVH_METRES = True            # False with --ovh-pixels (old picture-unit error)
OVH_DEAD_SET = False         # True when --ovh-dead (picture units) is given -> old behaviour
OVH_FF, OVH_H_M = 0.0, 2.5   # 16.12: feed-forward (prediction) gain, 0 = off; flight height in m (sets the picture width)


def ovh_pd(axis):
    if axis not in _OVH_PD:
        if OVH_MW:              # metres per error unit at the reference 3.5 m / -60 (ground_err.py): side 6.33, fwd 4.11
            import ground_err
            _OVH_PD[axis] = OvhMW(0.30, ground_err.R_SIDE if axis == "side" else ground_err.R_FWD)
        elif OVH_FF > 0:          # picture width on the floor: side = 2 h tan(76.1/2) = 1.57 h; forward ~0.88 h (47.5 deg)
            w = (1.57 if axis == "side" else 0.88) * OVH_H_M
            _OVH_PD[axis] = OvhFF(OVH_K, OVH_DEAD, OVH_MAX, OVH_MIN, OVH_KD, kff=OVH_FF, width_m=w)
        else:
            dead = OVH_DEAD
            if OVH_METRES and not OVH_DEAD_SET:      # error is in reference units (ground_err) -> metres / R per axis
                import ground_err
                dead = OVH_DEAD_M / (ground_err.R_SIDE if axis == "side" else ground_err.R_FWD)
            _OVH_PD[axis] = OvhPD(OVH_K, dead, OVH_MAX, OVH_MIN, OVH_KD, hyst=OVH_HYST, pred=OVH_PRED)
    return _OVH_PD[axis]


OVH_MIN = 0.0                                # 15.12: minimum push outside the dead band (0 = old rule; test 3M = 0.10)
ABOVE_TILT = -30        # camera tilt for the from-above steps (deg; tilt_to has no read-back, measured 11.4 px/deg)
CUES = {
    # GABI'S LADDER (meeting 7.12): stability first, then single steps, slowly, indoors without wind; filmed from the side too
    "STAND TEST": [(0, "Stand test. Stand still, face the drone. Do not move for one minute."), (30, "Half way. Keep still."),
                   (52, "Almost done. Keep still.")],
    "STEP TEST": [(0, "Step test. Stand still."),
                  (8, "Step 1: ONE step AWAY from the drone. Stand still."), (18, "Step 2: one more step AWAY. Stand still."),
                  (28, "Step 3: one more step AWAY. Stand still."), (38, "Step 4: ONE step to your RIGHT. Stand still."),
                  (48, "Step 5: one more step RIGHT. Stand still."), (58, "Step 6: one more step RIGHT. Stand still."),
                  (68, "Step 7: ONE step to your LEFT. Stand still."), (78, "Step 8: one more step LEFT. Stand still."),
                  (88, "Step 9: one more step LEFT. Stand still.")],
    "STAND ABOVE": [(0, "Stand still for one minute."), (30, "Half way. Keep still."),
                    (52, "Almost done. Keep still.")],
    "STEP ABOVE": [(0, "Stand still."),
                   (8, "Step 1: ONE step AWAY. Stand still."), (18, "Step 2: one more step AWAY."),
                   (28, "Step 3: one more step AWAY."), (38, "Step 4: ONE step RIGHT. Stand still."),
                   (48, "Step 5: one more step RIGHT."), (58, "Step 6: one more step RIGHT."),
                   (68, "Step 7: ONE step LEFT. Stand still."), (78, "Step 8: one more step LEFT."),
                   (88, "Step 9: one more step LEFT.")],
    "SLIDE ABOVE": [(0, "Slide test from above. Sit still."),          # 8.12 dorm: chair slides under the drone (--overhead)
                    (10, "Slide your chair half a meter to your RIGHT. Sit still."), (25, "Slide back to the middle. Sit still."),
                    (40, "Slide your chair half a meter to your LEFT. Sit still."), (55, "Slide back to the middle. Sit still.")],
    "TURN TEST": [(0, "Turn test. Stand still, face the drone."), (3, "Walk slowly to your left, in a curve."), (13, "Stop."),
                  (16, "Walk slowly to your right, in a curve."), (26, "Stop."), (29, "Walk left again."), (36, "Stop.")],
    "FOLLOW TEST": [(0, "Follow test. Walk slowly away from the drone."), (8, "Stop."), (11, "Walk slowly toward the drone."),
                    (17, "Stop."), (20, "Walk diagonally to your left."), (28, "Stop."), (31, "Walk diagonally to your right."),
                    (39, "Stop."), (42, "Walk anywhere, slowly."), (56, "Stop.")],
    "SIDE TEST": [(0, "Side test. Step sideways to your left, slowly."), (8, "Stop."), (11, "Step sideways to your right."),
                  (19, "Stop."), (22, "Left again."), (30, "Stop."), (33, "Right."), (38, "Stop.")],
    "ORBIT TEST": [(0, "Orbit test. Stand still in the middle. Turn slowly to keep facing the drone."), (25, "Almost done.")],
}


def beep(n=1):
    """BEEP instead of voice (7.12, Dareen: the voice was a bad feature). 1 beep = next move on the walking card, 2 = new test,
    3 fast beeps = alert (someone close / video frozen / lost / landing) - the pilot reads the big text on the laptop."""
    def run():
        try:
            import winsound
            for _ in range(n):
                winsound.Beep(1200 if n == 1 else 1800, 250 if n == 1 else 120)
                time.sleep(0.08)
        except Exception:
            print("" * n, end="", flush=True)
    threading.Thread(target=run, daemon=True).start()


def speak(text):
    """say it out loud with the Windows voice, without blocking the program"""
    try:
        import subprocess
        safe = text.replace("'", "")
        subprocess.Popen(["powershell", "-NoProfile", "-Command",
                          "Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer)"
                          f".Speak('{safe}')"], creationflags=0x08000000)
    except Exception:
        pass


CLOSE_OTHER = 0.55       # SAFETY: another person taller than 55% of the picture = close -> no forward / sideways moves
CLOSE_AREA = 0.55        # 9.12 (Dareen: people may come close): box covers > 55 % of the picture (~1 m, the closest the camera can still judge) -> hold
CLOSE_USER = 0.80        # SAFETY: the user taller than 80% of the picture = too close -> no forward / sideways moves
COLOUR_MIN = 0.45        # with an enrolled user: (turban + clothes colour)/2 >= this = the user (clothes alone can pass when
                         # the turban colour is not seen, e.g. under yellow indoor lamps - the 25.11 evening problem)
ORBIT_SIDE = 0.15        # ORBIT TEST: steady sideways stick (circles around the user)

# (name, mode, seconds, PILOT text, USER text)   mode: HOVER / TURN / FOLLOW / SIDE / ABOVE / DELAY / SPEED
STEPS = [
    ("READY", "HOVER", 0, "Take off (T or by hand), hover 1.5 m facing the user 4 m away. Then SPACE.",
     "Turban on, stand 4 m in front of the drone, face it."),
    ("STOP TEST", "HOVER", 0, "Hover ~1 m. Double-click FORCE_LAND.bat -> drone must land. Take off again, hover, SPACE.",
     "Stay back 3 m."),
    ("STAND TEST", "FOLLOW", 60, "Phone in hand. User stands still: drone must hover STILL 1 min. Esc = stop.",
     "Stand still 1 minute, face the drone."),
    ("STEP TEST", "FOLLOW", 98, "Phone in hand. One step, stop - drone FOLLOWS (forward/back + slides sideways) and stops. Esc = stop.",
     "On each beep: ONE step (away x3, right x3, left x3), then stand still."),
    ("STAND ABOVE", "ABOVE", 60, "Camera down. User stands still UNDER the drone: it must hover STILL 1 min. Esc = stop.",
     "Stand still 1 minute UNDER the drone."),
    ("STEP ABOVE", "ABOVE", 98, "Drone HIGH, camera down. One step, stop - drone FOLLOWS (forward/back + sideways) and stops. Esc = stop.",
     "On each beep: ONE step (away x3, right x3, left x3), then stand still."),
    ("SLIDE ABOVE", "ABOVE", 70, "Drone above you, camera down. Chair slides right / back / left / back: drone moves over you. Esc = stop.",
     "On each voice cue: slide the chair ~50 cm, then sit still."),
    ("TURN TEST", "TURN", 40, "Phone in hand. Drone only TURNS. Esc = stop.",
     "Walk slowly in an ARC around the drone (same distance), stop sometimes."),
    ("FOLLOW TEST", "FOLLOW", 60, "Phone in hand. Drone turns + moves forward/back. Esc = stop.",
     "Walk slowly anywhere: away, closer, diagonal. 60 s."),
    ("SIDE TEST", "SIDE", 40, "Phone in hand. Drone also slides sideways. Esc = stop.",
     "Step slowly sideways left, stop, right, stop."),
    ("ORBIT TEST", "ORBIT", 30, "Phone in hand. Drone circles around the user (slides + turns). Esc = stop.",
     "Stand still in the middle, turn slowly to keep facing the drone."),
    ("FROM ABOVE", "ABOVE", 40, "First climb by hand to 3.5-4 m, THEN SPACE. Camera tilts down by itself.",
     "Walk slowly, turn your back 3 times."),
    ("DELAY TEST", "DELAY", 0, "Hover 1.5 m, point at a still scene. Drone turns by itself 10 times.",
     "Step OUT of the picture, stay still."),
    ("TURN SPEED TEST", "SPEED", 0, "Hover. Drone turns by itself at 3 speeds.",
     "Stay out of the picture."),
    ("STICK LADDER", "STICK", 0, "Hover 1.5 m, camera LEVEL at a still wall with texture. Drone moves by itself at small sticks.",
     "Stay out of the picture."),
    ("END", "HOVER", 0, "Land (L or by hand). Then Esc to save.", "Done - thank you!"),
]


def text_lines(img, lines, y0, colour, scale=0.75):
    y = y0
    for t in lines:
        cv2.putText(img, t, (12, y), cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), 5)
        cv2.putText(img, t, (12, y), cv2.FONT_HERSHEY_SIMPLEX, scale, colour, 2)
        y += int(34 * scale / 0.75)


def wrap(t, n=70):
    words, out, cur = t.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n:
            out.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return out + ([cur] if cur else [])


BACK_MAX = 0.0      # 20.12 (Dareen): OFF by default (0 = no cap) - outdoors it only hurt following. Indoors near walls: --back-max 1.2. 16.12: was 0.3 -> 4F lost the user twice for 7-8 s (backing blocked after 1.2 s while he walked under the drone). 1.2 = ~5 s at 0.25 = ~2-3 m. 10.12 (pillar crash): max "backing" per test in stick x seconds (0.25 stick ~1.2 s); ESTIMATED distance


def back_limit(b, fwd, now, back_max=BACK_MAX):
    """10.12: the drone cannot see behind itself. Count how much it backed (stick x s); moving forward gives it back.
    Over back_max -> no more backing (returns fwd >= 0) and hit=True once (say "Too close. Please step back.")."""
    if back_max <= 0:                                  # 20.12: cap switched off (default)
        return fwd, False
    dt = min(0.2, max(0.0, now - b.get("t", now)))
    b["t"] = now
    hit = False
    if fwd < 0 and b.get("used", 0.0) >= back_max:    # budget used up -> block (only SENT backing is counted)
        fwd = 0.0
        if not b.get("said"):
            b["said"], hit = True, True
    if fwd < 0:
        b["used"] = b.get("used", 0.0) + (-fwd) * dt
    elif fwd > 0:
        b["used"] = max(0.0, b.get("used", 0.0) - fwd * dt)
    if b.get("used", 0.0) < 0.5 * back_max:
        b["said"] = False
    return fwd, hit


def stick_out(state, fwd, side, yaw, steer_src="", turban_send=False):
    """10.12: what is SENT to the drone (forward, right, yaw_cw). Normally side/forward only while FOLLOWING.
    --turban-send: also while steering on the turban patch from above (state is UNSURE/LOST then)."""
    go = state == "FOLLOWING" or (turban_send and steer_src == "turban")
    return (fwd if go else 0.0, side if go else 0.0, yaw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="yolo11n.pt")
    ap.add_argument("--max-yaw", type=float, default=0.3)
    ap.add_argument("--climb-old", action="store_true", help="18.12: old automatic climb (0.5 s bursts) instead of the two-stage climb")
    ap.add_argument("--ovh-mw", action="store_true", help="18.12 night: MOVE-AND-WAIT from above (one sized push, then wait 0.75 s; dead band 0.30 m)")
    ap.add_argument("--steer-head", action="store_true", help="19.12: from above, steer on the turban inside the user box (shadow-proof) instead of the box centre")
    ap.add_argument("--marker-cm", type=float, default=0.0, help="19.12: real side of the floor marker in cm (0 = aruco_target default 18; 36 for the big print)")
    ap.add_argument("--ovh-pred", type=float, default=0.0, help="19.12: predictive braking - push on the offset predicted this many s ahead (slope of 5 pictures); 0 = off")
    ap.add_argument("--ovh-hyst", type=float, default=0.0, help="18.12: hysteresis for the from-above push (start again only beyond dead + hyst; 0 = off)")
    ap.add_argument("--no-nested", action="store_true", help="18.12: switch OFF the nested-box filter before the tracker")
    ap.add_argument("--guide-after", type=float, default=0.0, help="18.12 MISSION: follow for this many seconds of the step, then hover and GUIDE")
    ap.add_argument("--mission", default="off", choices=["off", "log", "live"],
                    help="20.12 M07: mission.py state machine (mission_glue.py). log = senses + writes session_..._mission.csv + events, says and "
                         "controls NOTHING; live = also speaks its lines and HOVERS whenever it says follow is not allowed. Replaces --guide/--guide-after. Default off.")
    ap.add_argument("--guide", action="store_true", help="18.12 T GUIDE: hover and guide the user to the floor marker by voice (guide.py)")
    ap.add_argument("--ovh-pixels", action="store_true", help="18.12: old from-above error in picture units (default now: metres on the ground, ground_err.py)")
    ap.add_argument("--auto-advance", action="store_true", help="simulator test only: SPACE pressed by itself")
    ap.add_argument("--auto", action="store_true",
                    help="AUTOMATIC: 10 s countdown -> take off -> climb to ~1.5 m -> TURN -> FOLLOW -> SIDE -> land")
    ap.add_argument("--no-raw", action="store_true", help="do NOT save the clean video session_<time>_raw.mp4 (saved by default since 7.12)")
    ap.add_argument("--predict", action="store_true", help="Smith predictor for the ~0.5 s loop delay (off by default)")
    ap.add_argument("--delay", type=float, default=0.5, help="loop delay for --predict (s)")
    ap.add_argument("--yaw-rate", type=float, default=90.0, help="deg/s at full yaw stick for --predict")
    ap.add_argument("--edge-extra", type=float, default=0.0, help="extra yaw cap near the picture edge (off by default; R5)")
    ap.add_argument("--voice", action="store_true", help="speak the moves out loud (old way); default = beep + walking card")
    ap.add_argument("--kd-fwd", type=float, default=0.0, help="PD on distance: D gain on how fast her size changes (0 = P only)")
    ap.add_argument("--auto-tilt", action="store_true", help="camera tilts in 8-deg steps to keep her in the picture (off; ground check G2 first)")
    ap.add_argument("--kd", type=float, default=0.0, help="PD: D gain on the off-centre speed (0 = P only, as flown 25.11)")
    ap.add_argument("--smooth", type=float, default=0.0, help="smooth the user position (0 = off)")
    ap.add_argument("--gallery", action="store_true", help="appearance gallery: up to 20 clothes views learned while the turban confirms her")
    ap.add_argument("--w-turban", type=float, default=0.5, help="weight of the turban in the user score, rest = clothes (7.12; 0.5 = until now)")
    ap.add_argument("--search-lost", action="store_true", help="when LOST: slow turn on the spot toward her side, max one full turn, then hover")
    ap.add_argument("--no-freeze-stop", action="store_true", help="switch OFF the frozen-picture hover (on by default since 7.12)")
    ap.add_argument("--low-battery", type=int, default=F.LOW_BATTERY, help="drone battery %% at which the test ends and the drone lands (default 15, Dareen 11.12)")
    ap.add_argument("--climb-max", type=float, default=CLIMB_MAX_S, help="from-above: max seconds of the climb by itself "
                    "(room: 3; SPACE stops it earlier) (8.12)")
    ap.add_argument("--climb-confirm", action="store_true", help="room from-above: climb a first burst, then the user "
                    "confirms the height (SPACE = +0.5 s higher, wait 5 s = start), never over --climb-max (8.12)")
    ap.add_argument("--climb-stick", type=float, default=CLIMB_STICK, help="up stick for the climb by itself (8.12: 0.3 measured "
                    "very slow, ~1.3 m after 4.5 s in the room)")
    ap.add_argument("--climb-target", type=float, default=190, help="first climb stops when the wall stickers say this many cm (8.12)")
    ap.add_argument("--climb-stop-cm", type=float, default=230, help="SAFETY: never climb further when the stickers say this (8.12)")
    ap.add_argument("--descend-s", type=float, default=4.0, help="overhead landing: seconds of slow descent before pressing Land (8.12)")
    ap.add_argument("--climb-first", type=float, default=1.5, help="--climb-confirm: seconds of the first climb burst")
    ap.add_argument("--climb-rate", type=float, default=0.2, help="ESTIMATED climb speed m/s at up stick 0.3 (only for "
                    "the height shown on the laptop; not measured yet - today's log measures it)")
    ap.add_argument("--above-tilt", type=float, default=ABOVE_TILT, help="camera tilt for the from-above steps (deg); "
                    "-90 = straight down = OVERHEAD (8.12)")
    ap.add_argument("--two-view", action="store_true", help="13.12: TWO CAMERA VIEWS from above (twoview.py): -60 normally, "
                    "one drag to -90 when the user comes under the drone, back to -60 when he walks ahead; never backs at -60")
    ap.add_argument("--gimbal-follow", action="store_true", help="10.12 prototype: camera tilt follows the user up/down "
                    "(small nudges, dead band, cooldown; only with a tilted camera, not straight down) - gimbal_follow.py")
    ap.add_argument("--max-fwd", type=float, default=None, help="10.12: forward/back stick limit (default 0.15 in m06_follow)")
    ap.add_argument("--lock-under", action="store_true", help="9.12: from above, lock on the person right under the drone at the test start (first 10 s; waits if 2 people are in the middle)")
    ap.add_argument("--turban-steer", action="store_true", help="9.12 FIX 2: from above, steer on the red turban patch when YOLO gives no box (max 10 s)")
    ap.add_argument("--no-enrol", action="store_true", help="10.12: skip the 6 s clothes learning after take-off (from above the turban decides; saves battery)")
    ap.add_argument("--layout", default="", choices=["", "portrait", "fullscreen"],
                    help="11.12: the test needs DJI Fly in this layout - the voice asks for it and take-off waits until the phone shows it")
    ap.add_argument("--test", default="", help="11.12 LOCKED TEST id (A1-A6): seconds, pilot/user words and voice cues come from test_set.py (one source)")
    ap.add_argument("--turban-first", type=float, default=0.0, help="11.12: from above, steer on the turban patch for up to N s after YOLO last had the user (instead of 10 s), ONLY if it is the one turban-sized patch, near the last position and the same size (m05.turban_first). 0 = off (old 10 s rule). Needs --turban-steer.")
    ap.add_argument("--turban-send", action="store_true", help="10.12 FIX: really SEND the from-above turban steering to the drone (before, the send line passed side/forward only when FOLLOWING, so turban steering never moved the drone) + keep the come-back prompt while it steers. OFF by default.")
    ap.add_argument("--reset-lock", action="store_true", help="OLD behaviour (before 9.12 fix 1): forget the user at every test start; for A/B only")
    ap.add_argument("--fast-tilt", action="store_true", help="19.12 late: quicker camera tilt on the ground (~5 s instead of ~14 s); table-test first")
    ap.add_argument("--top-imgsz", type=int, default=640, help="19.12: input size for the TOP-VIEW YOLO (960: recall 43 -> 66 %% on 138 hard outdoor frames, 23 -> 35 ms; default 640 = as flown)")
    ap.add_argument("--ovh-dead", type=float, default=None, help="19.12: OLD dead band in picture units for both axes (0.08 = as flown 19.12: 0.51 m side / 0.33 m fwd). Default now: 0.27 m on the ground (OVH_DEAD_M)")
    ap.add_argument("--ovh-k", type=float, default=None, help="9.12: overhead follow gain (default 0.5)")
    ap.add_argument("--ovh-min", type=float, default=None, help="15.12: overhead MINIMUM push outside the dead band (Neo ignores sticks < ~0.10); test 3M = 0.10, default 0 = old rule")
    ap.add_argument("--auto-height", type=float, default=0.0, help="16.12: climb stops BY ITSELF at this camera height (cm) measured from the 18 cm ArUco marker on the floor (camera tilted on the ground; marker ~0.6 m in front of the drone). 0 = off (keys). No marker 2 windows in a row -> back to the keys")
    ap.add_argument("--ovh-kd", type=float, default=None, help="16.12: overhead D term (brake while closing in; test S: 0.5-0.7 m/s at 0.20-0.25); 0 = off")
    ap.add_argument("--back-max", type=float, default=BACK_MAX, help="max backing per test (stick x seconds). 20.12 default 0 = OFF. Indoors near walls use 1.2 (~2-3 m). 10.12 pillar crash = why it exists")
    ap.add_argument("--ovh-max", type=float, default=None, help="9.12: overhead follow max stick (default 0.15; Nimer 9.12: user left the picture at the edge with the sticks at 0.15)")
    ap.add_argument("--overhead", action="store_true", help="from-above steps with the camera straight down: follow by flying "
                    "forward/back + sideways to keep the user in the middle (no turning) (8.12)")
    ap.add_argument("--stand", action="store_true", help="overhead in a HIGH hall: the user STANDS (texts say stand / step under, not chair) (8.12)")
    ap.add_argument("--simple", action="store_true", help="clean screen: only ONE big line = what to do now (saved video unchanged) (8.12)")
    ap.add_argument("--hover-only", action="store_true", help="ladder: send NO sticks, the drone holds its own position "
                    "(overhead stand test: the user sits under it; detection + scores still logged) (8.12)")
    ap.add_argument("--no-slide", action="store_true", help="Gabi's ladder: forward/back + turning only, no sideways slide "
                    "(solo rehearsal in a small space; 7.12)")
    ap.add_argument("--only", default="", help='auto steps to run, e.g. "FOLLOW TEST,ORBIT TEST" (default: TURN, FOLLOW, SIDE, ORBIT)')
    ap.add_argument("--ladder-axis", default="yaw", choices=["yaw", "fwd", "side"], help="10.12 STICK LADDER: which stick to step")
    ap.add_argument("--ladder-values", default="0.08,0.10,0.12,0.14,0.16,0.18,0.20,0.25", help="10.12 STICK LADDER: stick values (each +, then -)")
    ap.add_argument("--zone", default="", help='10.12 ZONE control instead of P for turning: "enter,exit,stick", e.g. "0.30,0.12,0.20" (idea: Team A, Technion; sized from our measured dead zone x delay)')
    ap.add_argument("--veto", type=float, default=0.0, help="11.12 score veto: drop the lock when the locked box scores < this for 1 s with no turban (0 = off; 0.25)")
    ap.add_argument("--give-up", type=float, default=0.0, help="10.12: with --search-lost and --auto: after ONE search turn without finding her, hover-wait N s, then end the test -> auto landing (0 = off, as before)")
    ap.add_argument("--fast", type=float, default=1.0, help="simulator test only: multiply step times (0.2 = 5x shorter)")
    ap.add_argument("--model-top", default="", help="16.12: top-view YOLO (.pt), used only when the camera is at -80..-90 (test 1N)")
    ap.add_argument("--ovh-ff", type=float, default=0.0, help="16.12: PREDICTION (feed-forward) for a walking user: 1.0 = on, 0 = off")
    a = ap.parse_args()
    global OVH_K, OVH_DEAD, OVH_DEAD_SET, OVH_METRES, OVH_MAX, OVH_MIN, OVH_KD, OVH_FF, OVH_H_M, OVH_HYST, OVH_MW, OVH_PRED
    OVH_FF = a.ovh_ff
    CLIMB_FAST_MS, TAKEOFF_H_M = 0.31, 1.2   # 17.12 (measured from the ArUco pose): timed climbs gave 0.16-0.31 m/s, take-off hover ~1.2 m
    if a.climb_confirm and not a.auto_height and a.climb_target:   # 17.12 SAFETY: without a height reading (portrait, no marker) the
        cap_s = max(1.0, (a.climb_target / 100.0 - TAKEOFF_H_M) / CLIMB_FAST_MS)   # timed climb overshot +0.45 m (low room) and +1.5 m (hall).
        if cap_s < a.climb_max:                 # Cap = the time to reach the target at the FASTEST measured rate -> it ends at or below it.
            print(f"[climb] no height reading: climb capped at {cap_s:.1f} s (was {a.climb_max:.0f} s) for target {a.climb_target:.0f} cm")
            a.climb_max = cap_s
    OVH_H_M = (a.auto_height or a.climb_target or 250) / 100.0     # flight height -> picture width for the prediction
    if a.ovh_kd is not None: OVH_KD = a.ovh_kd
    OVH_HYST = a.ovh_hyst
    OVH_PRED = a.ovh_pred
    if a.marker_cm > 0:                     # 19.12: big marker for high tests
        import aruco_target as _AT
        _AT.MARKER_CM = a.marker_cm
    OVH_MW = a.ovh_mw and not a.ovh_pixels
    if a.ovh_min is not None: OVH_MIN = a.ovh_min
    if a.ovh_k is not None: OVH_K = a.ovh_k
    if a.ovh_dead is not None: OVH_DEAD, OVH_DEAD_SET = a.ovh_dead, True
    OVH_METRES = not a.ovh_pixels
    if a.ovh_max is not None: OVH_MAX = a.ovh_max
    OVH_ROOM = a.hover_only or a.overhead                     # 8.12: drone goes over the user (camera down)
    if a.max_fwd is not None:
        F.MAX_FWD = a.max_fwd                                 # 10.12: faster forward/back (menu 12)
    if a.above_tilt > -80:                                    # 10.12 HIGH LEVEL (menu 12): drone ~1.9 m, camera tilted down,
        for i_s, st in enumerate(STEPS):                      # user stands IN FRONT (not under) -> texts say so
            if st[0] == "STAND ABOVE":
                STEPS[i_s] = (st[0], st[1], st[2], f"Drone HIGH, camera {a.above_tilt:.0f} deg. User stands still in front: "
                              "drone must hover STILL 1 min. Esc = stop.", "Stand still 1 minute, face the drone.")
            elif st[0] == "STEP ABOVE":
                STEPS[i_s] = (st[0], st[1], st[2], f"Drone HIGH, camera {a.above_tilt:.0f} deg. One step, stop - drone FOLLOWS "
                              "and stops. Esc = stop.", st[4])
    if a.test:                                                # 11.12 locked test set: ONE source for words + timing
        import test_set as TS
        _m, base, _s, _p, _u, _c, _f = TS.TESTS[TS.base_id(a.test)]
        sec, pilot, user, cues = TS.words_for(a.test)       # 13.12: test 5 (LOOK STEEP) has its own words
        for i_s, st in enumerate(STEPS):
            if st[0] == base:
                STEPS[i_s] = (base, st[1], sec, pilot, user)
        CUES[base] = list(cues)
    T_NEXT = "stand back" if a.stand else "sit on the chair NEXT to the drone"
    T_UNDER = ("STEP UNDER THE DRONE NOW, then stand still" if a.stand else "SLIDE YOUR CHAIR UNDER THE DRONE NOW, then sit still")
    T_UNDER_SAY = ("Camera going down. Step under the drone now, then stand still." if a.stand else
                   "Camera going down. Slide your chair under the drone now, then sit still.")
    import lap  # noqa: F401
    m05.HEAD_PART = F.HEAD_DEFAULT
    m05.TURBAN_HSV = m05.TURBAN_HSV_FLIGHT                    # 7.12: indoor turban colour too
    model = m05.load_model(a.model)
    model_top = None                                   # 16.12: second YOLO trained on TOP VIEWS, used ONLY at -80..-90 deg
    if a.model_top:                                    # (replay model: side extra boxes 25 vs 2 -> never at level)
        from ultralytics import YOLO
        model_top = YOLO(a.model_top)
    sim = os.environ.get("DRONE_SIM")
    if "DRONE_SIM" in os.environ and not (sim and os.path.isfile(sim)):   # 13.12 SAFETY: a simulator run whose video is missing
        print(f"STOP: DRONE_SIM is set but the video '{sim}' does not exist - refusing to fall back to the REAL drone.")
        sys.exit(2)                                     # (13.12: an empty DRONE_SIM ran test 8 on the real phone; DJI's own
    from drone_interface import Drone                   #  overheat lock blocked the take-off)
    drone = Drone().__enter__()
    real = not os.environ.get("DRONE_SIM")
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S") + ("" if real else "_SIM")   # 8.12: simulator files are marked, never mixed up
    vpath, cpath = OUT / f"session_{stamp}.mp4", OUT / f"session_{stamp}.csv"
    writer, written, t0 = None, 0, time.perf_counter()
    rpath, rwriter = OUT / f"session_{stamp}_raw.mp4", None   # CLEAN video (no boxes/text, same frames) for tracker re-runs + CVAT (R1)
    lap = {}
    rows, events, hcurve = [], [], []   # hcurve 16.12: climb height curve
    step, running, step_t0 = 0, False, None
    fol, ctl = F.Follower(veto=a.veto or None), None
    fps, t_prev, n = 0.0, time.perf_counter(), 0
    drone_batt, low_batt = "", False
    drone_h = ""                                       # 11.12: H (m) from the full-screen text, "" in portrait
    said_lost = {"on": False}
    # AUTO TILT (7.12, off by default, --auto-tilt): camera tilts in 8-degree STEPS when the user sits too low in the picture
    # (drone above her) or her head is cut at the top, for >= 1.5 s; one step at a time, 4 s apart, angle kept in -60..+10
    # (estimated: start = level). The sticks are RELEASED while the camera handle is dragged (no two touches at once).
    tilt = {"busy": False, "deg": 0.0, "since": None, "dir": 0, "last": -99.0, "n": 0}
    gal = Gallery() if a.gallery else None             # appearance gallery (7.12, off by default)
    watch, frozen = F.FrozenWatch(freeze_s=1e9 if a.no_freeze_stop else F.FREEZE_S), False   # frozen-picture stop (7.12)
    pulses, pend = [], None                    # automatic turns: [(t_start, yaw, seconds, label[, axis])], delay watch
    dl_done = set()
    tf = {"last": None, "why": "", "said": -9.0}   # 11.12 TURBAN FIRST (from above): last confirmed user position + why the patch was refused
    giveup = {"t": None, "go": False}          # 10.12 GIVE-UP: search turn done + not found -> hover-wait, then end the test (auto landing)                            # 10.12 fix: delay pulses already measured (before: watch started only if a frame came < 0.05 s after the pulse start -> 3/10 caught)
    busy = {"txt": ""}
    enrol, tmpl, want_enrol, last_e = [], {"t": None}, {"on": False}, [0.0]
    cue = {"said": set(), "text": "", "last_say": ""}

    def say(text, alert=False, beeps=1):
        """next move / message: big text on the laptop + beep (voice only with --voice).
        beeps: 1 = next move on the walking card, 2 = a new test / section starts, 0 = text only; alert = 3 fast beeps"""
        if text != cue["last_say"]:
            cue["last_say"] = text
            cue["text"] = text
            if a.voice:
                speak(text)
            elif alert or beeps:
                beep(3 if alert else beeps)
            events.append((round(time.perf_counter() - t0, 2), ("ALERT " if alert else "SAY ") + text))

    touch_lock = threading.Lock()                     # 9.12: one finger on the phone at a time (camera drag vs Land tap)

    def land_after_touch():
        """9.12: the Land tap failed twice after ABOVE tests because the camera-level drag (~16 s) was still on the
        screen when Land was tapped (14 s after the end). Wait until no drag is running, then land."""
        t_w = time.perf_counter()
        got = touch_lock.acquire(timeout=20)
        try:
            waited = time.perf_counter() - t_w
            if waited > 0.2:
                events.append((round(time.perf_counter() - t0, 2), f"LAND waited {waited:.1f} s for the camera drag to finish"))
            r = drone.land()
            if "LAND BY HAND" in r:                      # 11.12: DJI refused the landing 3 times -> the pilot must land
                say("Landing refused. Land by hand now.", alert=True, beeps=3)
            return r
        finally:
            if got:
                touch_lock.release()

    def bg(fn, label):
        def run():
            busy["txt"] = label + " ..."
            try:
                r = fn()
                busy["txt"] = f"{label}: {r}"[:60]
            except Exception as e:
                busy["txt"] = f"{label} failed: {e}"[:60]
        threading.Thread(target=run, daemon=True).start()

    def start_step(k):
        nonlocal running, step_t0, fol, ctl, pulses
        name, mode = STEPS[k][0], STEPS[k][1]
        running, step_t0 = True, time.perf_counter()
        old_fol, fol = fol, F.Follower(veto=a.veto or None)
        if not a.reset_lock and old_fol is not None and old_fol.user_id is not None:
            # 9.12 FIX 1: keep WHO the user is between tests. Before, every test start forgot her -> LOST for 0.1-33 s
            # (9-33 s in 4 of 16 starts when the turban was weak) and her own box counted as "someone close".
            for k_f in ("user_id", "aliases", "last_seen", "last_box", "last_turban", "ema", "first_seen"):
                setattr(fol, k_f, getattr(old_fol, k_f))
            events.append((round(time.perf_counter() - t0, 2), f"KEEP LOCK id {fol.user_id} into the new test"))
        ctl = F.Controller(a.max_yaw, mode in ("FOLLOW", "SIDE", "ORBIT") or name in LADDER, a.predict, a.delay, a.yaw_rate, use_side=(mode == "SIDE" or (name in LADDER and not a.no_slide)),
                           edge_extra=a.edge_extra, kd=a.kd, smooth=a.smooth, search_s=F.SEARCH_FULL_S if a.search_lost else 0.0,
                           kd_fwd=a.kd_fwd, zone=F.parse_zone(a.zone))
        pulses = []
        now = time.perf_counter()
        hold.update(on=name in LADDER, hs=[], t=now, set=False)
        back_b.clear()                                 # 10.12: back-up budget per test
        if name in LADDER:
            ctl.target_h = 9.0                         # no forward/back until the start distance is measured (2 s)
        if mode == "ABOVE" and not real:
            cam["down"] = True                         # 10.12: simulator = camera already down (lock under can be tested offline)
            m05.TOP_VIEW = True                        # 10.12: simulator = same top-view turban search as a real flight
        if mode == "ABOVE" and real and not cam["down"]:
            import gimbal
            cam["down"] = True
            bg(lambda: (gimbal.tilt_to(a.above_tilt), f"camera at {a.above_tilt} deg")[1], "tilt")
        if mode == "ABOVE" and a.two_view and cam["tv"] is None:
            import twoview
            cam["tv"] = twoview.TwoView(a.above_tilt)
            twoview_consts[:] = [twoview.FIND_S, twoview.CREEP_S]
            events.append((round(now - t0, 2), f"TWO VIEW on (start {cam['tv'].view}, {cam['tv'].deg:.0f} deg)"))
        if mode == "ABOVE" and a.gimbal_follow and a.above_tilt > -80 and cam["gf"] is None:
            import gimbal_follow
            g_vfov, g_ms, g_src = gimbal_follow.load_calib()
            cam["gf"] = gimbal_follow.GimbalFollow(a.above_tilt, vfov=g_vfov)
            cam["ms"] = g_ms
            events.append((round(now - t0, 2), f"GIMBAL FOLLOW on (camera {a.above_tilt:.0f} deg, estimated; {g_src})"))
        if mode == "DELAY":
            pulses = [(now + 2 + 3 * i, 0.3 if i % 2 == 0 else -0.3, 0.6, f"delay {i + 1}") for i in range(10)]
        if mode == "SPEED":
            pulses = [(now + 2 + 5 * i, s if i % 2 == 0 else -s, 2.0, f"speed {s}") for i, s in
                      enumerate([0.2, 0.2, 0.3, 0.3, 0.4, 0.4])]
        if mode == "STICK":                            # 10.12 STICK LADDER: where does the drone START to move? (dead zone)
            ax = a.ladder_axis                         # each value +, then - (comes back to the start heading/place)
            dur = 2.5 if ax == "yaw" else 3.0             # 13.12 review 3: fwd/side need ~3 s (lag ~0.4 s x 3 + 0.55 s delay, then >= 1.2 s steady)
            vals = [float(v.split("@")[0]) for v in a.ladder_values.split(",")]
            first = 2.0
            if ax != "yaw":                            # forward/side: camera STRAIGHT DOWN over a textured floor -> the floor
                first = 10.0                           # slides through the picture; m/s = px/s / f x height (stick_ladder.py --height)
                if real:
                    import gimbal
                    bg(lambda: (gimbal.tilt_to(-90), "camera down for the ladder")[1], "tilt")
            if "@" in a.ladder_values:                 # 19.12 test SP (AI sim review): SHORT pulses 'stick@seconds', each +, then -,
                pl = [tuple(float(q) for q in v.split("@")) for v in a.ladder_values.split(",")]   # 3.5 s apart: how far does
                pulses, tt = [], now + first                                                     # ONE short push move it?
                for i, (v, d_) in enumerate(x for p_ in pl for x in (p_, p_)):
                    pulses.append((tt, v if i % 2 == 0 else -v, d_, f"{ax} {v:.2f} for {d_:.1f} s", ax)); tt += d_ + 3.5
            else:
                pulses = [(now + first + (dur + 2.0) * i, v if i % 2 == 0 else -v, dur, f"{ax} {v:.2f}", ax)
                          for i, v in enumerate(x for v in vals for x in (v, v))]
        dl_done.clear()
        giveup.update(t=None, go=False)
        cue["said"] = set()
        events.append((round(now - t0, 2), f"START {name}"))
        print(f"\n=== {name} started ===")

    def end_step():
        nonlocal running, step
        name, mode = STEPS[step][0], STEPS[step][1]
        drone.stop()
        nxt_above = step + 1 < len(STEPS) and STEPS[step + 1][1] == "ABOVE" and (not a.auto or step + 1 in AUTO_STEPS)
        # 16.12 (Dareen): last test of an auto flight -> it LANDS next: do NOT level the camera in the air first (7-15 s of
        # hovering, "LAND waited 15.1 s for the camera drag"); camera down at landing also lets the "someone under?" check work.
        last_auto = a.auto and not any(k_s > step for k_s in AUTO_STEPS)
        if mode == "ABOVE" and real and not nxt_above and not last_auto:
            import gimbal
            cam["down"] = False
            def _level():                                   # 9.12: it is at above_tilt -> straight back up (4 drags, ~7 s,
                with touch_lock:                            # not 9 drags / 16 s), holding the touch lock so Land waits
                    gimbal.tilt_by(-(cam["gf"].deg if cam["gf"] is not None else
                                     (cam["tv"].deg if cam.get("tv") is not None else a.above_tilt)))   # 10.12/13.12: follow / two-view moved it
                return "camera level"
            bg(_level, "tilt")
        if mode == "STICK" and a.ladder_axis != "yaw" and real and not last_auto:
            import gimbal
            def _level_l():
                with touch_lock:
                    gimbal.tilt_to(0)
                return "camera level"
            bg(_level_l, "tilt")
        events.append((round(time.perf_counter() - t0, 2), f"END {name}"))
        print(f"=== {name} finished ===")
        running = False
        step = min(step + 1, len(STEPS) - 1)

    vsize = {"wh": None}                                       # 16.12: size the videos were opened with
    lock_wait = {"said": -99.0}                                # 9.12 check A: last "only the user under me" prompt
    screens = {"n": 0}                                         # 9.12: full phone screens saved (for the H reader)
    come_back = {"since": None, "said": -99.0}                 # 9.12: "come back under me" voice prompt from above
    close_snap = {"t": -99.0}                                  # 9.12: last time an alarm picture was saved
    back_b = {}
    hold, cam = {"on": False, "hs": [], "t": 0.0, "set": False}, {"down": False, "busy": False, "gf": None, "drag": False, "tv": None}

    twoview_consts = [3.0, 1.5]                        # 13.12: FIND_S, CREEP_S (filled from twoview.py when it is used)

    def looks_down():
        """13.12: is the camera straight down NOW? (two-view switches during a test; otherwise the fixed --above-tilt)"""
        return cam["tv"].view == "DOWN" if cam.get("tv") is not None else a.above_tilt <= -80

    def two_view_switch(to_view, t_ev, vanished=False):
        """13.12: ONE drag (drone holds still, one finger at a time). Runs in a thread; frees the touch lock at the end."""
        tv = cam["tv"]
        g_step = tv.drag_deg(to_view)
        try:
            if real:
                import gimbal
                gimbal.tilt_by(g_step, ms=1500, max_drag=420)   # ONE drag (fits: handle y ~536-540, +-420 px stays on screen)
            else:
                time.sleep(1.5)                            # simulator: same busy time, no phone
            done_t = time.perf_counter()
            tv.done(done_t, to_view, vanished)             # vanished -> the lost plan (find 3 s, then creep 1.5 s) runs
            m05.TOP_VIEW = (to_view == "DOWN")              # straight down: search the turban in the whole box
            cam["settle_until"] = done_t + 1.0              # picture ~0.5 s late after the drag
            if fol.last_box is not None:                    # picture jumped: move the remembered box the same way
                dy = g_step * H / 47.5               # VFOV 47.5 deg = from the measured HFOV 76.1 on 16:9 (13.12 review; was 44)
                lb = fol.last_box
                fol.last_box = [lb[0], lb[1] + dy, lb[2], lb[3] + dy]
            if to_view == "FRONT":
                cam["search_reset"] = True                 # 13.12: the search turn starts FRESH when the camera looks forward again
            events.append((round(t_ev, 2), f"TWO VIEW -> {to_view} ({tv.deg:.0f} deg, drag {g_step:+.0f} deg, switch {tv.switches}"
                                           f"{', he VANISHED there -> lost plan' if vanished else ''})"))
        except Exception as e:
            tv.failed()
            events.append((round(t_ev, 2), f"TWO VIEW drag FAILED ({e}) - switch OFF, camera stays"))
        finally:
            cam["drag"] = False
            touch_lock.release()
    wanted = [x.strip() for x in a.only.split(",") if x.strip()] or ["TURN TEST", "FOLLOW TEST", "SIDE TEST", "ORBIT TEST"]
    AUTO_STEPS = [i for i, st in enumerate(STEPS) if st[0] in wanted]
    key_space = {"hit": False}
    auto = {"phase": "countdown" if a.auto else None, "t": time.perf_counter(), "k": 0, "done": False}

    def auto_bg(fn, label):
        auto["done"] = False

        def run():
            busy["txt"] = label + " ..."
            try:
                r = fn()
                busy["txt"] = f"{label}: {r}"[:60]
            except Exception as e:
                busy["txt"] = f"{label} failed: {e}"[:60]
            auto["done"] = True
        threading.Thread(target=run, daemon=True).start()

    print("SESSION: SPACE = start / next step, Esc = end, T = take off, L = land.")
    wait_msg = {"t": time.perf_counter()}
    try:
        while True:
            fr = drone.get_frame()
            if fr is None:
                if real and watch.update(None, time.perf_counter()):
                    drone.stop()                               # no video at all -> hover (a held stick would keep moving)
                nowait = time.perf_counter()
                if nowait - wait_msg["t"] > 5:                 # 8.12: say WHY nothing happens
                    wait_msg["t"] = nowait
                    print("  WAITING for the drone picture: phone awake? DJI Fly on the CAMERA screen? drone ON?")
                time.sleep(0.01)
                continue
            fr = fr.copy()
            raw = None if a.no_raw else fr.copy()
            now = time.perf_counter()
            was_frozen, frozen = frozen, watch.update(fr, now)
            if frozen and not was_frozen:
                events.append((round(now - t0, 2), "VIDEO FROZEN - hover"))
                say("Video frozen. Hovering.", alert=True)
            t = now - t0
            H, W = fr.shape[:2]
            name, mode, secs, pilot, user = STEPS[step]
            top = cam.get("down", False)                          # 9.12: from straight above YOLO gives the user only 0.10-0.40
            if top != cam.get("trk_top", False) and getattr(model, "predictor", None) is not None:
                model.predictor.trackers = []                     # the tracker reads its yaml only once: rebuild on camera down/up
                cam["trk_top"] = top
                events.append((round(now - t0, 2), f"TRACKER {'TOP (conf 0.10)' if top else 'LEVEL (conf 0.25)'}"))
            use_top = model_top is not None and top and a.above_tilt <= -55   # 16.12 replay model passes -60 AND -90 (99 / 97 %); level = old
            if use_top and not cam.get("mt_said"):
                cam["mt_said"] = True
                events.append((round(now - t0, 2), "MODEL TOP-VIEW YOLO (camera straight down)"))
            if not a.no_nested and not cam.get("nf_on"):     # 18.12: drop a box nested inside a bigger one BEFORE the tracker
                import nested_filter                            # (17.12 4.5 m replay: ID changes 43 -> 0; 3.5 m: 0 -> 0)
                for mdl in (model, model_top):
                    if mdl is not None:
                        nested_filter.attach(mdl)
                cam["nf_on"] = True
                events.append((round(now - t0, 2), "NESTED FILTER on (box inside a bigger box dropped before the tracker)"))
            r = (model_top if use_top else model).track(fr, persist=True, classes=[0], conf=0.25 if use_top else (0.10 if top else m05.CONF),
                            tracker="botsort_top.yaml" if top else "botsort.yaml", verbose=False,
                            imgsz=a.top_imgsz if use_top else 640)[0]
            boxes = r.boxes.xyxy.cpu().numpy().astype(int).tolist()
            ids = r.boxes.id.cpu().numpy().astype(int).tolist() if r.boxes.id is not None else [None] * len(boxes)
            mask = m05.turban_mask_boxes(fr, boxes)              # 9.12 speed: colour only where the hybrid reads it (identical picks 240/240)
            scores = user_scores(mask, boxes)
            tsc = list(scores)                                 # turban-only score (gallery update rule)
            colour_box = m05.hybrid_user(mask, boxes)
            if want_enrol["on"] and boxes:                     # "this is me": the only person (or the clearest turban)
                k_e = 0 if len(boxes) == 1 else max(range(len(boxes)), key=lambda j: scores[j])
                if len(boxes) == 1 or scores[k_e] >= 0.5:
                    c = body_crop(fr, boxes[k_e])
                    if c is not None:
                        enrol.append(colour_feat(c))
                        if gal is not None:
                            gal.add_feat(enrol[-1])
                        del enrol[:-5]
                        tmpl["t"] = np.mean(enrol, 0).astype(np.float32)
                        if ids[k_e] is not None:
                            fol.user_id = ids[k_e]             # lock on this person right away
                        events.append((round(t, 2), f"ENROL view {len(enrol)} id {ids[k_e]}"))
                        print(f"  enrolled view {len(enrol)} (id {ids[k_e]})")
                want_enrol["on"] = False
            clothes_on = tmpl["t"] is not None and not (STEPS[step][1] == "ABOVE" and cam.get("down"))
            # 11.12 (measured, learn_level_vs_above.py): clothes learned at LEVEL tell her from strangers at level (AUC 0.99)
            # but NOT from above (AUC 0.10 - strangers score higher) -> camera down = turban only, clothes ignored
            if clothes_on and boxes:                           # combined score decides who the user is
                w = a.w_turban                                 # 7.12 weighted mix: w x turban + (1-w) x clothes
                scores = [w * ts + (1 - w) * (gal.similarity(fr, b) if gal is not None else colour_similarity(tmpl["t"], fr, b))
                          for ts, b in zip(scores, boxes)]
                k_b = max(range(len(boxes)), key=lambda j: scores[j])
                colour_box = boxes[k_b] if scores[k_b] >= COLOUR_MIN else None
            if (a.lock_under and running and STEPS[step][1] == "ABOVE" and cam.get("down") and boxes
                    and now - step_t0 < LOCK_UNDER_S and lock_wait.get("done") != step_t0
                    and (fol.user_id is None or fol.user_id not in ids)):   # 10.12: lock under ONCE per test (it re-locked onto the other person at 57 s)
                # 9.12 (Gabi: "you stand, we see the red hat, it stands above"): the user is told to stand UNDER the drone
                # -> at the test start lock on the person nearest the picture centre (= right below the drone), even if
                # YOLO is unsure (>= 0.10) and the turban is not confirmed. Nimer 16:18 was never locked from above.
                k_c = min(range(len(boxes)), key=lambda j: np.hypot((boxes[j][0] + boxes[j][2]) / 2 - W / 2,
                                                                     (boxes[j][1] + boxes[j][3]) / 2 - H / 2))
                c_x, c_y = (boxes[k_c][0] + boxes[k_c][2]) / 2, (boxes[k_c][1] + boxes[k_c][3]) / 2
                n_mid = sum(1 for b in boxes if abs((b[0] + b[2]) / 2 - W / 2) < 0.3 * W and abs((b[1] + b[3]) / 2 - H / 2) < 0.35 * H)
                if n_mid > 1:                                   # CHECK A: two people in the middle -> do not guess
                    if t - lock_wait["said"] >= 3.0:
                        lock_wait["said"] = t
                        say("Only the user under me, please.", alert=True)
                        events.append((round(t, 2), f"LOCK UNDER WAIT: {n_mid} people in the middle - not locking"))
                elif ids[k_c] is not None and abs(c_x - W / 2) < 0.3 * W and abs(c_y - H / 2) < 0.35 * H:
                    fol.user_id = ids[k_c]
                    lock_wait["done"] = step_t0
                    events.append((round(t, 2), f"LOCK UNDER: person below the drone = user (id {ids[k_c]})"))
            box, state = fol.update(t, boxes, ids, colour_box, scores, mixed=clothes_on)
            steer_src = ""                                     # 9.12: "turban" when fix 2 steered on the turban patch
            tgt_turban = {"box": None}
            if gal is not None and state == "FOLLOWING" and box is not None and box in boxes:
                k_u = boxes.index(box)
                gal.maybe_add(fr, box, tsc[k_u], t, others_close=any(m05.iou(b, box) > 0 for j, b in enumerate(boxes) if j != k_u))
            if real and n % 160 == 0 and screens["n"] < 20:   # 9.12: save the WHOLE phone screen every ~10 s (max 20)
                try:                                           # -> samples to build the H (height) reader from the
                    full = drone.screen()                      #    DJI Fly screen (H is outside the camera crop)
                    if full is not None:
                        cv2.imwrite(str(OUT / f"session_{stamp}_screen_{t:06.1f}s.png"), full)
                        screens["n"] += 1
                except Exception:
                    pass
            if real and n % 30 == 0:
                try:
                    pb = drone.battery_percent()
                    h_now = drone.height() if hasattr(drone, "height") else None    # 11.12: full screen only
                    if h_now is not None:
                        drone_h = h_now
                    if pb is not None:
                        drone_batt = pb
                        if pb <= a.low_battery and not low_batt:
                            low_batt = True
                            print(f"  !!! DRONE BATTERY {pb}% - LAND NOW !!!")
                except Exception:
                    pass
            yaw = fwd = side = 0.0
            if a.auto_tilt and real and running and mode != "ABOVE" and state == "FOLLOWING" and box is not None and not tilt["busy"]:
                top, cy = box[1] / H, (box[1] + box[3]) / 2 / H
                d = 1 if top < 0.03 else (-1 if cy > 0.70 else 0)          # +1 = tilt up, -1 = tilt down
                if d == 0 or d != tilt["dir"]:
                    tilt["dir"], tilt["since"] = d, now
                elif now - tilt["since"] >= 1.5 and now - tilt["last"] >= 4.0 and -60 <= tilt["deg"] + 8 * d <= 10:
                    tilt.update(busy=True, last=now, n=tilt["n"] + 1)
                    tilt["deg"] += 8 * d
                    events.append((round(t, 2), f"AUTO TILT {8 * d:+d} deg -> about {tilt['deg']:+.0f} deg"))
                    import gimbal

                    def _tilt(step=8 * d):
                        try:
                            gimbal.tilt_by(step)
                        finally:
                            tilt["busy"] = False
                    drone.stop()
                    threading.Thread(target=_tilt, daemon=True).start()
            if tilt["busy"]:
                drone.stop()                                   # camera handle is being dragged: no stick touch meanwhile
            elif running and not low_batt and not frozen:
                if mode in ("TURN", "FOLLOW", "SIDE", "ABOVE", "ORBIT"):
                    g_gf = cam["gf"] if mode == "ABOVE" else None
                    ground = g_gf is not None                 # 10.12 GROUND-PLANE distance (menu 12): from the FEET + known tilt
                    if ground:                                # -> only the feet must be visible (head may be cut)
                        edge = box is not None and box[3] >= 0.98 * H
                    else:
                        edge = box is not None and (box[1] <= 0.02 * H or box[3] >= 0.98 * H)   # 10.12: box cut by the picture edge
                    alpha = None
                    if ground and box is not None and not edge and state == "FOLLOWING" and not cam["drag"]:
                        import gimbal_follow
                        alpha = gimbal_follow.feet_angle(box[3], H, g_gf.deg, g_gf.vfov)
                    if hold["on"] and not hold["set"]:     # Gabi's ladder: HOLD THE DISTANCE YOU START AT
                        if state == "FOLLOWING" and box is not None and not edge:   # 10.12: a cut box is not a distance
                            hold["hs"].append((box[3] - box[1]) / H)
                            if alpha is not None:
                                hold.setdefault("alphas", []).append(alpha)
                        if now - hold["t"] >= HOLD_S and len(hold["hs"]) >= 5:
                            ctl.target_h = float(np.clip(np.median(hold["hs"]), 0.12, 0.80))
                            hold["set"] = True
                            al = hold.get("alphas") or []
                            hold["alpha_t"] = float(np.median(al)) if ground and len(al) >= 5 else None
                            events.append((round(t, 2), f"HOLD DISTANCE: target height {ctl.target_h:.2f} of the picture"
                                           + (f", feet {hold['alpha_t']:.1f} deg below horizontal (ground plane)"
                                              if hold.get("alpha_t") else "")))
                    box_ctl, h_eq = box, None
                    if ground and hold.get("set") and hold.get("alpha_t") and alpha is not None:
                        import gimbal_follow
                        g_r = gimbal_follow.ground_ratio(hold["alpha_t"], alpha)
                        if g_r is not None:                # same controller, but its "height" now comes from the feet distance
                            h_eq = ctl.target_h * g_r
                            ycm = (box[1] + box[3]) / 2
                            box_ctl = [box[0], ycm - h_eq * H / 2, box[2], ycm + h_eq * H / 2]
                    yaw, fwd = ctl.step(box_ctl, state, W, H)
                    side = ctl.side
                    if a.give_up > 0 and a.auto and state == "LOST" and ctl.search_ended:   # 10.12: hover does NOT save battery
                        if giveup["t"] is None:            # (hover ~ same power as slow flight) -> wait a short time, then land
                            giveup["t"] = now
                            events.append((round(t, 2), f"SEARCH TURN DONE, not found: hover-wait {a.give_up:.0f} s"))
                        elif now - giveup["t"] >= a.give_up and not giveup["go"]:
                            giveup["go"] = True
                            events.append((round(t, 2), f"GIVE UP: not found {a.give_up:.0f} s after the search turn - test ended, landing"))
                    elif state == "FOLLOWING":
                        giveup["t"] = None
                    if hold["on"] and not hold["set"]:     # 10.12 BUG FIX: target was 9.0 while measuring -> full forward 2 s
                        fwd = 0.0
                    elif edge:                             # 10.12 (pillar): legs/head cut -> height says nothing about distance
                        fwd = 0.0
                    elif ground and (h_eq is None or cam["drag"] or now < cam.get("settle_until", 0)):
                        fwd = 0.0                          # no feet distance / camera moving / picture still ~0.5 s late
                    h_now = h_eq if ground else ((box[3] - box[1]) / H if (box is not None and state == "FOLLOWING" and not edge) else None)
                    if now < back_b.get("rec_until", 0):   # 10.12 BUMP RECOVERY: slow forward away from what it hit
                        fwd = 0.15 if (h_now is None or h_now < 0.6) else 0.0
                    if fwd < 0 and back_b.get("h0") is None and h_now is not None:
                        back_b["h0"] = h_now               # user's size when this backing started
                    elif fwd >= 0 and now >= back_b.get("rec_until", 0):
                        back_b["h0"] = None
                    fwd, b_hit = back_limit(back_b, fwd, now, a.back_max)
                    if b_hit:
                        h0 = back_b.get("h0")
                        shrink = (h0 - h_now) / h0 if (h0 and h_now is not None) else None
                        above = a.overhead and mode == "ABOVE"   # 17.12: from above the user barely shrinks when backing -> false "Bumped"
                        if shrink is not None and shrink < 0.05 and not above:
                            # backed ~1 s but the user did NOT get smaller -> the drone did not move -> it is stuck behind
                            back_b["rec_until"] = now + 1.0
                            back_b["used"] = BACK_MAX + 0.15   # no more backing until it has moved forward again
                            events.append((round(t, 2), f"BUMP: backed but the user did not get smaller ({h0:.2f} -> {h_now:.2f}) "
                                                        "- stuck behind, 1 s forward"))
                            say("Bumped. Moving forward.", alert=True)
                        else:
                            events.append((round(t, 2), f"BACK LIMIT: backed {back_b['used']:.2f} stick-s - stop backing"
                                                        + (f" (user {shrink * 100:.0f} % smaller)" if shrink is not None else "")))
                            if not above:
                                say("Too close. Please step back.", alert=True)
                    if a.overhead and mode == "ABOVE":     # OVERHEAD (8.12): camera straight down -> keep the user in the
                        yaw = fwd = side = 0.0             # middle by flying forward/back + sideways, no turning
                        tgt = box if (state == "FOLLOWING" and box is not None) else None
                        if tgt is not None and a.turban_first > 0:      # 11.12: remember where (and how big) the user's turban is
                            tf["last"] = m05.tf_update(tf["last"], (tgt[0] + tgt[2]) / 2 / W, (tgt[1] + tgt[3]) / 2 / H, t,
                                                       next((ar for b, ar in m05.turban_blobs(fr)
                                                             if tgt[0] <= (b[0] + b[2]) / 2 <= tgt[2] and tgt[1] <= (b[1] + b[3]) / 2 <= tgt[3]), None))
                        if (tgt is None and a.turban_steer and a.turban_first > 0 and fol.last_seen is not None
                                and t - fol.last_seen <= a.turban_first):
                            tgt, tf["why"] = m05.turban_first(fr, tf["last"], t)   # 11.12: gated: near the PREDICTED spot, same size, nearest clearly wins
                            if tgt is not None:
                                steer_src = "turban"
                                tgt_turban["box"] = tgt
                                tf["last"] = m05.tf_update(tf["last"], (tgt[0] + tgt[2]) / 2 / W, (tgt[1] + tgt[3]) / 2 / H, t)
                            elif tf["why"] == "two patches" and t - tf["said"] >= 4.0:
                                tf["said"] = t                    # two red patches: cannot tell who is the user -> hover + ask
                                say("Only the user under me, please.", alert=True)
                                events.append((round(t, 2), "TURBAN FIRST: two turban patches - not steering"))
                        elif (tgt is None and a.turban_steer and a.turban_first <= 0 and fol.last_seen is not None   # 10.12 (old 10 s rule, ungated)
                                and t - fol.last_seen <= TURBAN_STEER_S):
                            tgt = m05.turban_blob(fr)          # 9.12 FIX 2: YOLO missed her -> steer on the red turban patch
                            if tgt is not None:                # (only up to TURBAN_STEER_S after she was last seen: a red
                                steer_src = "turban"           #  object alone can never pull the drone away for long)
                                tgt_turban["box"] = tgt
                        if tgt is not None and a.steer_head and steer_src != "turban":   # 19.12 SHADOW FIX (reviews): steer on the
                            hb = next((b for b, ar in m05.turban_blobs(fr, min_a=HEAD_MIN_A)   # turban INSIDE her box, not the box centre
                                       if tgt[0] <= (b[0] + b[2]) / 2 <= tgt[2] and tgt[1] <= (b[1] + b[3]) / 2 <= tgt[3]), None)
                            if hb is not None:                    # (low sun: the box can include her long shadow)
                                tgt = hb
                                steer_src = "head"
                        if tgt is not None:
                            ex = (tgt[0] + tgt[2]) / 2 / W - 0.5      # + = user right of centre -> fly right
                            ey = (tgt[1] + tgt[3]) / 2 / H - 0.5      # + = user low in the picture = behind -> fly back
                            if not a.ovh_pixels:                       # 18.12: error in METRES on the ground (ground_err.py),
                                import ground_err                      # scaled so 3.5 m / -60 = the old tuning; lower = gentler
                                h_c = (auto.get("cl") or {}).get("ah_last")
                                h_m = h_c / 100.0 if h_c else OVH_H_M
                                ex, ey = ground_err.to_ref(ex, ey, h_m, a.above_tilt)
                                if a.steer_head and steer_src in ("head", "turban"):   # review 2: no height gate (it made a 2.3x jump at 2.3 m); continuous clamp 0.3-1
                                    # 19.12 HEAD PLANE (review): the turban is ~1.7 m up, closer to the camera than the waist
                                    # (box centre ~0.9 m) the tuning was made on -> 1 m of drone motion = more pixels -> ~1.4x
                                    # stronger loop at 3.5 m. Scale back so TH has the same real gain as the box steering.
                                    hf = max(0.3, min(1.0, (h_m - 1.7) / max(0.5, h_m - 0.9)))
                                    ex, ey = ex * hf, ey * hf
                                if not auto.get("metres_said"):
                                    auto["metres_said"] = True
                                    events.append((round(t, 2), f"CONTROL IN METRES: height {h_m:.2f} m ({'marker' if h_c else 'target'}), camera {a.above_tilt:.0f}, dead band "
                                                    + (f"{OVH_DEAD:.3f} units (--ovh-dead)" if OVH_DEAD_SET else f"{OVH_DEAD_M:.2f} m (goal {ACC_M:.2f} m)")))
                            # 15.12 ovh_push (+ optional minimum push); 16.12 OvhPD adds the D term (kd 0 = identical to ovh_push)
                            if auto.get("src_prev") is not None and auto.get("src_prev") != steer_src:   # 19.12 review: box<->turban
                                ovh_pd("side").reset(); ovh_pd("fwd").reset()   # switch = a jump, not movement -> fresh history
                            auto["src_prev"] = steer_src
                            side = ovh_pd("side").update(ex, t)
                            fwd = -ovh_pd("fwd").update(ey, t)
                    if mode == "ORBIT" and state == "FOLLOWING":
                        side = ORBIT_SIDE                  # steady slide; yaw keeps her centred, fwd keeps the distance = circle
                    # 9.12 (Dareen): people around are fine - hold only when ANYONE (user or not) fills a big part of the
                    # picture = really close. Box area > CLOSE_AREA (55 %); measured 9.12: the user at 2.4-3 m fills 7-8 %
                    # (max 18 %), area grows ~1/distance^2 -> 55 % = about 1 m. Closer than ~1 m the box is the whole picture
                    # (it cannot grow any more), so 50 cm cannot be told apart from 1 m by the camera. Old rule (--reset-lock): another person
                    # taller than 55 % (= anyone at normal distance) or the user taller than 80 %.
                    if a.reset_lock:
                        near_other = any(b != box and (b[3] - b[1]) / H > CLOSE_OTHER for b in boxes)
                        near_user = (box is not None and (box[3] - box[1]) / H > CLOSE_USER)
                    else:
                        near_other = any((b[2] - b[0]) * (b[3] - b[1]) / (W * H) > CLOSE_AREA for b in boxes)
                        near_user = False
                    if a.overhead and mode == "ABOVE":     # from above the user under the drone always looks big
                        near_user = False
                        if not a.reset_lock:
                            near_other = False
                    if near_other or near_user:            # SAFETY: people close -> only turning on the spot is allowed
                        fwd = side = 0.0
                        say("Someone close. Holding position.", alert=True)
                        if not a.reset_lock and t - close_snap["t"] >= 3.0:   # 9.12: every alarm saves a picture + the box
                            close_snap["t"] = t                                    # size, so after the flight we check whether
                            big = max(((b[2] - b[0]) * (b[3] - b[1]) / (W * H) for b in boxes), default=0.0)  # someone really
                            cv2.imwrite(str(OUT / f"session_{stamp}_close_{t:06.1f}s_area{big:.2f}.jpg"), fr)   # was ~1 m
                            events.append((round(t, 2), f"CLOSE ALARM biggest box {big:.2f} of the picture"))
                    if a.overhead and mode == "ABOVE" and not (a.test or "").upper().endswith("R"):     # 9.12: from above the user leaves the picture fast and the drone
                        if state == "FOLLOWING" or (steer_src and a.turban_send):  # cannot search -> ASK her to come back (10.12: turban steering counts as "seen" only when it is really sent)
                            come_back["since"] = None
                        elif come_back["since"] is None:
                            come_back["since"] = t
                        elif t - come_back["since"] >= 2.0 and t - come_back["said"] >= 6.0:
                            come_back["said"] = t
                            say("I can't see you. Come back under me." if looks_down() else "I can't see you. Come back in front of me.", alert=True)   # 13.12: test 5 (camera -60) = user in front
                            events.append((round(t, 2), "COME BACK prompt (user not seen from above for 2 s)"))
                    if ctl.search_ended and not said_lost["on"]:
                        said_lost["on"] = True
                        events.append((round(t, 2), "SEARCH: one full turn, not found - hover"))
                        say("Lost you. Hovering.", alert=True)
                    if state == "FOLLOWING":
                        said_lost["on"] = False
                    gf = cam["gf"]
                    if gf is not None and cam.get("post_t") and now >= cam["post_t"] and not cam["drag"]:
                        cam["post_t"] = None
                        try:                               # 10.12: MEASURE each nudge from the picture (never crash the flight)
                            import gimbal_follow
                            g_dy, g_resp = gimbal_follow.picture_shift(cam["pre"], fr)
                            g_meas = gimbal_follow.deg_from_shift(g_dy, H, gf.vfov)
                            events.append((round(t, 2), f"GIMBAL measured {g_meas:+.1f} deg for {cam['post_step']:+.0f} asked "
                                                        f"(picture shift {g_dy:+.0f} px, match {g_resp:.2f}"
                                                        f"{'' if g_resp >= 0.05 else ' - unreliable, people moved'}); "
                                                        + gf.measured(cam["post_step"], g_meas, g_resp)))
                        except Exception as e:
                            events.append((round(t, 2), f"GIMBAL measure error ({e})"))
                    if gf is not None and mode == "ABOVE" and not cam["drag"] and not low_batt:
                        try:
                            g_step = gf.update(now, state, box, H)
                        except Exception as e:             # never crash the flight for the camera
                            gf.failed(); g_step = None
                            events.append((round(t, 2), f"GIMBAL error ({e}) - follow OFF"))
                        if g_step is not None and touch_lock.acquire(blocking=False):
                            cam["drag"] = True
                            cam["pre"] = fr.copy()         # picture before the nudge (measured afterwards)
                            drone.stop()                   # sticks at zero while the finger drags (no touch conflict)

                            def _nudge(g_step=g_step, g_t=t, g_cy=(box[1] + box[3]) / 2 / H):
                                try:
                                    if real:
                                        import gimbal
                                        gimbal.tilt_by(g_step, ms=cam.get("ms", 700))
                                    else:
                                        time.sleep(0.7)    # simulator: same busy time, no phone
                                    gf.done(time.perf_counter(), g_step)
                                    cam["settle_until"] = time.perf_counter() + 1.0   # picture ~0.5 s late after the drag
                                    if hold["on"] and not hold.get("alpha_t"):   # no ground-plane distance -> measure again
                                        hold.update(hs=[], t=time.perf_counter(), set=False)
                                    cam["post_step"], cam["post_t"] = g_step, time.perf_counter() + 0.8   # picture is ~0.5 s late
                                    if fol.last_box is not None:   # picture moved: move the remembered box too (re-lock)
                                        dy = g_step * H / gf.vfov
                                        lb = fol.last_box
                                        fol.last_box = [lb[0], lb[1] + dy, lb[2], lb[3] + dy]
                                    events.append((round(g_t, 2), f"GIMBAL nudge {g_step:+.0f} deg -> ~{gf.deg:.0f} deg "
                                                                  f"(user centre at {g_cy:.2f} of the height)"))
                                except Exception as e:
                                    gf.failed()
                                    events.append((round(g_t, 2), f"GIMBAL drag FAILED ({e}) - follow OFF"))
                                finally:
                                    cam["drag"] = False
                                    touch_lock.release()
                            threading.Thread(target=_nudge, daemon=True).start()
                    tv = cam.get("tv")
                    if tv is not None and mode == "ABOVE":     # 13.12 TWO VIEW
                        if not tv.may_back() and fwd < 0:
                            fwd = 0.0                          # -60: never back (cannot see behind) - switching DOWN handles "close"
                        if not cam["drag"] and not low_batt:
                            want = tv.update(now, state, box, H)
                            if want is not None and touch_lock.acquire(blocking=False):
                                tv.busy = True
                                cam["drag"] = True
                                drone.stop()                   # sticks at zero while the finger drags
                                threading.Thread(target=two_view_switch, args=(want, t, tv.why == "vanished"), daemon=True).start()
                    if cam.pop("search_reset", False) and ctl is not None:
                        ctl.lost_t, ctl.search_ended = None, False   # (the timer had run out while looking DOWN, where no turn is allowed)
                    tv_creep = 0.0
                    if tv is not None and mode == "ABOVE" and not cam["drag"]:   # 13.12 LOST PLAN step 4: creep the way he went
                        tv_creep = tv.creep(now, state)
                        if tv_creep < 0:
                            tv_creep, _ = back_limit(back_b, tv_creep, now, a.back_max)     # backing only inside the backing budget
                        if tv_creep and cam.get("creep_log") != tv.find_from:
                            cam["creep_log"] = tv.find_from
                            events.append((round(t, 2), f"LOST PLAN: not found {twoview_consts[0]:.0f} s after the switch - creep "
                                                        f"{'forward' if tv_creep > 0 else 'back'} {abs(tv_creep):.2f} for max {twoview_consts[1]:.1f} s"))
                    if tv is not None and mode == "ABOVE" and state != "FOLLOWING" and yaw and not tv.may_search(now):
                        yaw = 0.0                           # 13.12: no search turn while looking DOWN / right after a switch
                    mission_hold = False
                    if a.mission != "off" and mode == "ABOVE":     # 20.12 M07: mission.py (never sends sticks itself)
                        import mission_glue as MG
                        if "mr" not in cam:
                            cam["mr"] = MG.MissionRunner()
                        n_log = len(cam["mr"].m.log)
                        md, m_info = cam["mr"].update(fr, box, t, state == "FOLLOWING", authorized=not cam["drag"])
                        for lg in cam["mr"].m.log[n_log:]:
                            events.append((round(t, 2), f"MISSION {lg[1]} -> {lg[2]}: {lg[3]}"))
                        if md.say:
                            events.append((round(t, 2), f"MISSION SAY{'' if a.mission == 'live' else ' (log only, not spoken)'}: {md.say}"))
                            if a.mission == "live":
                                say(md.say)
                        mission_hold = a.mission == "live" and not md.follow       # not allowed to follow -> hover
                    guide_now = (a.guide or (a.guide_after > 0 and auto.get("phase") == "run" and now - auto["t"] >= a.guide_after)) and a.mission == "off"
                    if guide_now and not a.guide and not cam.get("gm_said"):   # 18.12 MISSION: follow first, then hover + guide
                        cam["gm_said"] = True
                        events.append((round(t, 2), f"MISSION: follow done -> GUIDE to the target (after {a.guide_after:.0f} s)"))
                    if guide_now and mode == "ABOVE":        # 18.12 T GUIDE: voice guides the user to the floor marker (guide.py)
                        import guide as GD
                        if "g" not in cam:
                            cam["g"] = GD.Guide()
                        ub = box if box is not None else (max(boxes, key=lambda b: (b[2] - b[0]) * (b[3] - b[1])) if boxes else None)
                        if real and getattr(drone, "fullscreen", False) and now - cam.get("g_ht", 0) > 1.0:   # 18.12 full screen: drone's H (OCR ~50-80 ms, once a second)
                            cam["g_ht"] = now
                            try:
                                cam["g_h"] = drone.height()
                            except Exception:
                                cam["g_h"] = None
                        g_line, g_info = cam["g"].update(fr, ub, t, h_screen=cam.get("g_h"))
                        if g_line:
                            say(g_line)
                            events.append((round(t, 2), f"GUIDE: {g_line} {g_info}"))
                    if a.hover_only or cam["drag"] or mission_hold or (guide_now and mode == "ABOVE"):     # 20.12 mission_hold; 18.12 guide = hover; 10.12: hover while the camera drag runs                       # OVERHEAD (8.12): the drone only holds its own position, no sticks
                        drone.stop()
                    elif tv_creep:                          # 13.12 lost plan: slow creep (forward at -60 / back at -90 only)
                        drone.send_speeds(forward=tv_creep, right=0.0, yaw_cw=0.0)
                    elif (state == "FOLLOWING" or (state in ("UNSURE", "LOST") and yaw)   # LOST yaw only with --search-lost
                          or (a.turban_send and steer_src == "turban")):              # 10.12: turban steering really sent
                        f_s, r_s, y_s = stick_out(state, fwd, side, yaw, steer_src, a.turban_send)
                        drone.send_speeds(forward=f_s, right=r_s, yaw_cw=y_s)
                    else:
                        drone.stop()
                elif mode in ("DELAY", "SPEED", "STICK"):
                    act = [p for p in pulses if p[0] <= now < p[0] + p[2]]
                    if act:
                        ax = act[0][4] if len(act[0]) > 4 else "yaw"
                        if ax == "fwd":
                            fwd = act[0][1]
                        elif ax == "side":
                            side = act[0][1]
                        else:
                            yaw = act[0][1]
                        drone.send_speeds(forward=fwd, right=side, yaw_cw=yaw)
                        if pend is None and mode == "DELAY" and act[0][3] not in dl_done:
                            dl_done.add(act[0][3])         # 10.12 fix: first frame inside the pulse (was: only if < 0.05 s)
                            pend = (act[0], small_grey(fr))
                    else:
                        drone.stop()
                    if pend is not None:
                        dx, resp = shift_px(pend[1], small_grey(fr))
                        if abs(dx) >= 3 and resp > 0.05:
                            ms = round((now - pend[0][0]) * 1000)
                            events.append((round(t, 2), f"{pend[0][3]}: shift {dx:+.1f}px after {ms} ms"))
                            print(f"  {pend[0][3]}: picture shifted {dx:+.1f} px after {ms} ms")
                            pend = None
                        elif now - pend[0][0] > 1.5:
                            pend = None
                    if pulses and now > pulses[-1][0] + pulses[-1][2] + 1.5:
                        end_step()
                if running and giveup["go"]:
                    end_step()
                if running and secs and now - step_t0 >= secs * a.fast:
                    end_step()
            elif low_batt or frozen:
                drone.stop()
                if low_batt and running and a.auto:      # 10.12: low battery ENDS the test -> the auto landing follows
                    events.append((round(t, 2), f"LOW BATTERY {drone_batt} %: test ended, landing"))
                    end_step()
            fps = 0.9 * fps + 0.1 / max(1e-3, now - t_prev) if n else 0.0
            t_prev = now
            k_box = boxes.index(box) if box is not None and box in boxes else None          # 7.12: log the scores of the user box
            light = m05.light_level(fr)                        # 10.12 (Dareen): light + the turban colour really seen, every frame
            c_box = box if box is not None else (tgt_turban["box"] if steer_src == "turban" else None)
            c_n, c_h, c_s, c_v = m05.turban_stats(fr, c_box, light)
            col_row = [c_n, "" if c_h is None else c_h, "" if c_s is None else c_s, "" if c_v is None else c_v, round(light)]
            if t - lap.get("t", -99) >= 20:                     # 16.12: laptop battery + charger + FPS every 20 s (full screen
                lap["t"] = t                                    # was 4 FPS in 2 flights, 16 FPS in 1 -> find out if the charger is why)
                try:
                    import psutil
                    bt = psutil.sensors_battery()
                    events.append((round(t, 2), f"LAPTOP battery {bt.percent:.0f} % {'CHARGER' if bt.power_plugged else 'ON BATTERY'}"
                                                f", {fps:.1f} FPS, picture {W}x{H}"))
                except Exception:
                    pass
            rows.append([round(t, 2), name, int(running), state, fol.user_id if box is not None else "",
                         *(box or ["", "", "", ""]), round(yaw, 3), round(fwd, 3), round(side, 3), round(fps, 1), drone_batt, drone_h,
                         round(tsc[k_box], 2) if k_box is not None else "", round(scores[k_box], 2) if k_box is not None else "",
                         steer_src, *col_row])
            # ---- picture: boxes + guidance
            disp = fr.copy() if a.simple else None              # 8.12: clean screen for the user (the saved video keeps all)
            tcv = np.zeros_like(fr)                             # 16.12 (Dareen): ALL text in a strip ABOVE the picture, not on it
            F.draw(fr, boxes, ids, box, "LOW_BATTERY" if low_batt else ("VIDEO_FROZEN" if frozen else state), fol.user_id, yaw, fwd, fps,
                   f"SESSION {step + 1}/{len(STEPS)}: {name}  {'RUNNING' if running else 'press SPACE to start'}"
                   + (f"  {max(0, secs - (now - step_t0)):.0f}s left" if running and secs else ""), scores, txt=tcv)
            text_lines(tcv, ["PILOT: " + l if i == 0 else "       " + l for i, l in enumerate(wrap(pilot))], 100, (0, 255, 255))
            text_lines(tcv, ["USER: " + l if i == 0 else "      " + l for i, l in enumerate(wrap(user))], 200, (255, 255, 255))
            if busy["txt"]:
                text_lines(tcv, [busy["txt"]], H - 60, (255, 200, 0), 0.6)
            text_lines(tcv, [f"turban: {c_n} px  hue {c_h if c_h is not None else '-'}  sat {c_s if c_s is not None else '-'}"
                            f"  val {c_v if c_v is not None else '-'}   light {light:.0f}"], H - 90, (0, 200, 255), 0.6)
            out_v = F.with_panel(fr, tcv)                       # 16.12: saved video = text strip + picture
            if writer is None:
                writer = cv2.VideoWriter(str(vpath), cv2.VideoWriter_fourcc(*"mp4v"), VIDEO_FPS, (out_v.shape[1], out_v.shape[0]))
                vsize["wh"] = (W, H)
                vsize["out"] = (out_v.shape[1], out_v.shape[0])
            if raw is not None and rwriter is None:
                rwriter = cv2.VideoWriter(str(rpath), cv2.VideoWriter_fourcc(*"mp4v"), VIDEO_FPS, vsize["wh"])
            # 16.12 BUG: the phone went to FULL SCREEN after the video started -> new frame size -> every later frame was dropped
            # (test 4F: 21 s saved of 150 s). Now frames of another size are resized to the video size instead of dropped.
            fr_v = out_v if out_v.shape[1::-1] == vsize["out"] else cv2.resize(out_v, vsize["out"])
            raw_v = raw if raw is None or raw.shape[1::-1] == vsize["wh"] else cv2.resize(raw, vsize["wh"])
            if (W, H) != vsize["wh"] and not vsize.get("said"):
                vsize["said"] = True
                events.append((round(t, 2), f"VIDEO: picture size changed to {W}x{H}, saved resized to {vsize['wh'][0]}x{vsize['wh'][1]}"))
            if True:
                while written < int(t * VIDEO_FPS) + 1:
                    writer.write(fr_v)
                    if rwriter is not None and raw_v is not None:
                        rwriter.write(raw_v)
                    written += 1
            if running and name in CUES:                       # ---- real-time commands for the user
                el_s = now - step_t0
                for k_c, (at, txt) in enumerate(CUES[name]):
                    if el_s >= at and k_c not in cue["said"]:
                        cue["said"].add(k_c)
                        cue["last_say"] = None             # 16.12 BUG: "One more step AWAY." twice in a row was swallowed as a repeat
                        say(txt)
            if cue["text"]:
                text_lines(tcv, ["NEXT: " + cue["text"]], 300, (0, 255, 0), 1.5)
            if auto["phase"]:                                  # ---- AUTOMATIC sequence
                el = now - auto["t"]
                ph = auto["phase"]
                if ph == "countdown":
                    # 16.12 (Dareen): camera tilt ON THE GROUND before take-off (was ~19.5 s of hovering after the climb).
                    # Only for from-above runs without clothes learning (enrol needs a level camera). Take-off waits for it.
                    if (real and a.no_enrol and not cam["down"] and AUTO_STEPS
                            and STEPS[AUTO_STEPS[0]][1] == "ABOVE"):
                        cam["down"], cam["busy"], cam["ground"] = True, True, True

                        def _tilt_ground():
                            import gimbal
                            try:
                                took = gimbal.tilt_to(a.above_tilt, fast=a.fast_tilt)
                                events.append((round(time.perf_counter() - t0, 2), f"CAMERA tilt done in {took:.1f} s ({'fast' if a.fast_tilt else 'normal'})"))
                            finally:
                                cam["busy"] = False
                        threading.Thread(target=_tilt_ground, daemon=True).start()
                        events.append((round(t, 2), f"CAMERA tilt on the ground to {a.above_tilt} deg (before take-off)"))
                        say("Camera tilting first. Hands off the phone.", beeps=0)
                    if cam.get("busy"):
                        auto["t"] = now                            # hold the countdown until the camera is set
                        el = 0.0
                    msg = (f"TAKE OFF IN {max(0, TAKEOFF_COUNT - el):.0f} s - {T_NEXT}" if OVH_ROOM
                           else f"AUTO: TAKE OFF IN {max(0, TAKEOFF_COUNT - el):.0f} s  (Esc = cancel)")
                    if cam.get("busy"):
                        msg = "CAMERA TILTING ON THE GROUND - hands off the phone"
                    elif not auto.get("cd_said"):
                        auto["cd_said"] = True
                        say(("Taking off in three seconds. Stand back." if a.stand else "Taking off in three seconds. Sit next to the drone.") if OVH_ROOM else
                            "Taking off in three seconds. Stand four meters in front of the drone.", beeps=2)
                    lay_bad = None
                    if real and a.layout:                      # 11.12: right DJI Fly layout before take-off (A?F = full screen)
                        try:
                            scr = drone.screen()
                            if scr is not None and (scr.shape[1] > scr.shape[0]) != (a.layout == "fullscreen"):
                                lay_bad = "FULL SCREEN" if a.layout == "fullscreen" else "NORMAL (portrait) view"
                        except Exception:
                            pass
                    if el >= TAKEOFF_COUNT - 1 and lay_bad:
                        if now - auto.get("lay_said", 0) > 6:
                            auto["lay_said"] = now
                            say(f"Put DJI Fly in {lay_bad} now. I wait.", alert=True)
                            events.append((round(t, 2), f"WAITING for DJI Fly layout {a.layout}"))
                        msg = f"PUT DJI FLY IN {lay_bad} - take-off waits"
                        auto["t"] = now - (TAKEOFF_COUNT - 1)       # hold the countdown at 1 s until the phone matches
                    elif el >= TAKEOFF_COUNT and real and isinstance(drone_batt, (int, float)) and drone_batt < MIN_TAKEOFF_BATT:
                        # 10.12: a flight started at 38 % hit the 30 % stop after 30 s -> no following, no slide, test wasted
                        say(f"Battery {drone_batt} percent. Too low to start a test. Change the battery.", alert=True)
                        events.append((round(t, 2), f"NO TAKE OFF: battery {drone_batt} % < {MIN_TAKEOFF_BATT} %"))
                        auto.update(phase="", t=now)
                    elif el >= TAKEOFF_COUNT and not cam.get("busy"):
                        events.append((round(t, 2), "AUTO take off"))
                        auto_bg(lambda: drone.takeoff(log=print), "take off")
                        auto.update(phase="takeoff", t=now)
                elif ph == "takeoff":
                    msg = "AUTO: taking off ..."
                    if auto["done"]:
                        auto.update(phase="climb", t=now)
                elif ph == "climb":
                    msg = "AUTO: climbing to ~1.5 m ..."
                    drone.send_speeds(up=0.3)
                    if el >= 1.5:
                        drone.stop()
                        if a.no_enrol:                         # 10.12: no clothes learning (turban only) -> straight on
                            events.append((round(t, 2), "NO ENROL (turban only)"))
                            auto.update(phase="gap", t=now)
                        else:
                            say("Stay still." if a.hover_only else "Stay there, face the drone. Learning you.")
                            auto.update(phase="enrol", t=now)
                elif ph == "enrol":
                    msg = ("Stay still. Climb starts in a moment." if a.hover_only else
                           f"AUTO: learning the user's clothes ... {max(0, 6 - el):.0f} s (user alone, facing the drone)")
                    if el >= 2 and int(el * 2) != int((el - 0.06) * 2):
                        want_enrol["on"] = True                # one view every ~0.5 s
                    if el >= 6:
                        say("Got you." if enrol else "Could not learn you. Using the turban only.", beeps=0)
                        auto.update(phase="gap", t=now)
                elif ph == "gap" and low_batt:             # 10.12: battery low between tests -> land, do not start the next one
                    say("Battery low. Move out from under the drone. Landing in three seconds.", alert=True)
                    events.append((round(t, 2), "LANDING WARNING 10 s (low battery)"))
                    auto.update(phase="prelanding", t=now)
                elif ph == "gap":
                    nxt = STEPS[AUTO_STEPS[auto["k"]]][0]
                    msg = f"AUTO: NEXT {_simple_test(a.test).upper() if a.test else nxt} in {max(0, 5 - el):.0f} s - user get ready"
                    if auto.get("next_said") != auto["k"]:       # 12.12: say it ONCE (was: only if checked within 1 s -> sometimes skipped)
                        auto["next_said"] = auto["k"]
                        say(f"Next: {_simple_test(a.test)}. Get ready." if a.test else f"Next: {nxt}. Get ready.", beeps=2)   # 11.12: say the LOCKED test name, not the internal step
                    if el >= GAP_S:
                        step = AUTO_STEPS[auto["k"]]
                        if STEPS[step][1] == "ABOVE" and not auto.get("climbed"):
                            auto.update(phase="handclimb", t=now)
                            say("Climbing by itself." if a.climb_confirm else
                                "Climbing by itself. Press SPACE when it is high enough.", beeps=2)
                        else:
                            start_step(step)
                            auto.update(phase="run", t=now)
                elif ph == "handclimb" and a.climb_confirm:   # ROOM (8.12): climb in bursts, the user confirms the height
                    c = auto.setdefault("cl", {"used": 0.0, "burst": min(a.climb_first, a.climb_max), "t0": now, "win": None})
                    if cam.get("down") or not real:            # 16.12: HEIGHT CURVE, every frame of every climb, saved by itself
                        import aruco_target as AT              # -> <session>_height_curve.csv + .png (height_curve.py)
                        tg_c = AT.find_target(fr)
                        p_c = AT.pose(tg_c, W, H) if tg_c else None
                        hcurve.append((round(t, 3), "burst" if c["win"] is None else "pause",
                                       round(p_c["height"] * 100, 1) if p_c and 0.2 < p_c["height"] < 8.0 else ""))
                    if c["win"] is None:                       # climbing a burst
                        run_s = now - c["t0"]
                        sth, up_dir = c.get("st_h"), c.get("dir", 1) > 0
                        reached = up_dir and sth is not None and (sth >= a.climb_stop_cm or
                                                                  (not c.get("asked") and sth >= a.climb_target))
                        if reached and run_s < c["burst"]:      # 8.12: stickers say target reached -> stop this burst early
                            c["burst"] = run_s
                            events.append((round(t, 2), f"CLIMB stopped by the stickers at ~{sth:.0f} cm"))
                        if run_s < c["burst"]:
                            drone.send_speeds(up=a.climb_stick * c.get("dir", 1))   # dir -1 = D key: a little lower
                        else:
                            drone.stop()
                            c["used"] = max(0.0, c["used"] + c["burst"] * c.get("dir", 1))
                            events.append((round(t, 2), f"CLIMB burst {'DOWN ' if c.get('dir', 1) < 0 else ''}{c['burst']:.1f} s (net up {c['used']:.1f} s)"))
                            c["win"], key_space["hit"], key_space["down"], key_space["ok"] = now, False, False, False
                            c["asked"] = True
                            say("Height? Space higher, D lower, K okay.", beeps=0 if (a.auto_height > 0 and not c.get("ah_off")) else 1)
                        used = c["used"] + min(run_s, c["burst"])
                    else:                                      # confirmation window
                        used = c["used"]
                        left = 5 - (now - c["win"])
                        # 16.12 AUTO HEIGHT (Dareen; reviewed with Gemini): climb - stop - wait - MEASURE - decide. The drone hovers
                        # while we measure, so the 0.55 s video delay cannot make it overshoot (no prediction needed).
                        if a.auto_height > 0 and (cam.get("down") or not real) and not c.get("ah_off"):   # sim: replay frames
                            import aruco_target as AT
                            tg = AT.find_target(fr)
                            p_m = AT.pose(tg, W, H) if tg else None
                            if p_m and 0.2 < p_m["height"] < 8.0:
                                c.setdefault("ah_hs", []).append((now, p_m["height"] * 100))
                            if now - c["win"] >= AH_SETTLE:
                                hs_w = [hh for tt, hh in c.get("ah_hs", []) if tt >= c["win"] + AH_SETTLE - 0.3]   # only frames taken after the drone stopped
                                c["ah_hs"] = []
                                if not hs_w and real and getattr(drone, "fullscreen", False):   # 16.12: FULL SCREEN shows H ->
                                    try:                                                        # read it (OCR) when no marker
                                        h_ocr = drone.height()
                                    except Exception:
                                        h_ocr = None
                                    if h_ocr is not None and 0.2 < h_ocr < 12.0:   # 19.12: screen H works high too (2X tests up to 10 m)
                                        hs_w = [h_ocr * 100]
                                        events.append((round(t, 2), f"AUTO HEIGHT from the screen H {h_ocr:.1f} m (no marker)"))
                                if not hs_w:
                                    c["ah_miss"] = c.get("ah_miss", 0) + 1
                                    if c["ah_miss"] >= 2:          # never climb blind: back to the keys
                                        c["ah_off"] = True
                                        events.append((round(t, 2), "AUTO HEIGHT off: no floor marker seen -> keys"))
                                        say("No floor marker. Use the keys. Space higher, K okay.", alert=True)
                                    else:
                                        c["win"] = now             # look once more (hovering)
                                else:
                                    c["ah_miss"] = 0
                                    hm = float(np.median(hs_w))
                                    c["ah_last"] = hm
                                    events.append((round(t, 2), f"AUTO HEIGHT marker {hm:.0f} cm (target {a.auto_height:.0f})"))
                                    c["ah_max"] = max(c.get("ah_max", 0.0), hm)
                                    c["ah_hist"] = (c.get("ah_hist", []) + [hm])[-5:]
                                    if hm < c["ah_max"] - 50:      # 19.12 2X5: pilot landing by hand while we pushed up -> stop fighting
                                        c["ah_off"] = True
                                        events.append((round(t, 2), f"AUTO HEIGHT off: height fell {c['ah_max'] - hm:.0f} cm (pilot?) -> no more climb"))
                                        say("Height dropping. Auto climb off.", alert=True)
                                        hm = None
                                    elif len(c["ah_hist"]) == 5 and c["ah_hist"][-1] - c["ah_hist"][0] < 10 and a.auto_height - hm >= AH_CREEP:   # tuned: no rise over 5 readings, and not in the slow creep zone
                                        c["ah_stuck"] = True
                                        c["done"] = True           # 19.12 2X5: 5 pushes, no rise (DJI H 4.2 m, 0.0 m/s) -> stop, fly at this height
                                        events.append((round(t, 2), f"AUTO HEIGHT stuck at {hm:.0f} cm (5 pushes, no rise) -> test at this height"))
                                        say("Not climbing. Starting at this height.", alert=True)
                                        hm = None
                                if hs_w and hm is None:
                                    pass
                                elif hs_w:
                                        if hm >= a.auto_height - AH_TOL and hm <= a.auto_height + 30:
                                            key_space["ok"] = True
                                        elif hm > a.auto_height + 30 or hm >= a.climb_stop_cm:
                                            key_space["down"] = True
                                        else:
                                            gap = a.auto_height - hm      # 18.12 TWO-STAGE (Gemini): far -> ONE long burst to
                                            if gap < AH_CREEP or a.climb_old:   # (--climb-old = the 17.12 small bursts, fallback)
                                                c["next_burst"] = 0.25 if gap < AH_CREEP else 0.5
                                            else:                         # then small pushes; was 0.5 s + 1.2 s pause each = 9-14 pauses (17.12)
                                                c["next_burst"] = max(0.5, min(3.0, (gap - 60.0) / 100.0 / 0.31))   # review 18.12: cap 3 s (~0.9 m), stop 60 cm short (outdoor climb rate unknown)
                                                events.append((round(t, 2), f"CLIMB two-stage: {gap:.0f} cm to go -> one burst {c['next_burst']:.1f} s"))
                                            key_space["hit"] = True
                        more = key_space["hit"] or (a.auto_advance and c["used"] < 1.0)
                        if key_space.get("down"):                  # 8.12: D = a little lower (too high)
                            key_space["down"] = key_space["hit"] = False
                            c.update(burst=0.25 if a.auto_height > 0 else 0.4, t0=now, win=None, dir=-1)
                        elif more and c["used"] + 0.1 < a.climb_max:
                            key_space["hit"] = False
                            c.update(burst=min(c.pop("next_burst", 0.5), a.climb_max - c["used"]), t0=now, win=None, dir=1)
                        elif key_space.get("ok") or more or (a.auto_advance and left <= 0):
                            key_space["ok"] = False
                            c["done"] = True                   # 8.12: K = height confirmed (or the cap is reached); no timeout
                    h_est = 1.5 + a.climb_rate * used
                    auto["h_est"] = h_est
                    if now - c.get("st_t", 0) > 0.4 and not cam.get("down"):   # 8.12 stickers need a LEVEL camera (16.12: false 169/207 cm when down)
                        import sticker_height
                        c["st_t"] = now
                        c["st_h"] = sticker_height.height_cm(fr)[0]
                    if c.get("st_h") is not None:
                        c["st_last"] = c["st_h"]
                    hs = f"(stickers: ~{c['st_h']:.0f} cm)" if c.get("st_h") is not None else ""
                    if c.get("ah_last") is not None:
                        hs = f"(marker: {c['ah_last']:.0f} cm, target {a.auto_height:.0f})"
                    msg = (f"CLIMBING... {hs}" if c["win"] is None else
                           f"Too low: SPACE (higher).  Too high: D (lower).  Good height: K  {hs}")
                    if c.get("done"):
                        drone.stop()
                        key_space["hit"] = False
                        auto["climbed"] = True
                        if c.get("ah_last") is not None:
                            why = ("auto climb was OFF, height set by keys; last marker reading" if c.get("ah_off") else
                                   "auto climb STUCK, flying at" if c.get("ah_stuck") else "reached")   # 19.12: old text said "done" even after keys
                            events.append((round(t, 2), f"AUTO HEIGHT done ({why}): {c['ah_last']:.0f} cm (target {a.auto_height:.0f})"))
                        events.append((round(t, 2), f"CLIMB confirmed: {used:.1f} s at up stick {a.climb_stick}, "
                                                    f"stickers {('%.0f cm' % c['st_last']) if c.get('st_last') is not None else 'not seen'}"))
                        if real and not cam["down"]:
                            cam["down"], cam["busy"] = True, True

                            def _tilt_down2():
                                import gimbal
                                try:
                                    gimbal.tilt_to(a.above_tilt)
                                finally:
                                    cam["busy"] = False
                            threading.Thread(target=_tilt_down2, daemon=True).start()
                            say(T_UNDER_SAY if a.above_tilt <= -80
                                else "Camera tilting down. Hands off the phone.", beeps=0)
                        if cam.get("ground") and not cam.get("ground_said"):   # 16.12: camera was set on the ground
                            cam["ground_said"] = True
                            if a.above_tilt <= -80:
                                say(T_UNDER_SAY.replace("Camera going down. ", ""), beeps=0)
                        auto.update(phase="tilting", t=now)
                elif ph == "handclimb":                    # nothing is sent: the pilot flies up with the phone
                    msg = (f"CLIMBING BY ITSELF {el:.0f} s - press SPACE when it is high enough "
                           f"(1 m below the ceiling). Esc = stop. Max {a.climb_max:.0f} s")
                    if not (key_space["hit"] or (a.auto_advance and el > 3) or el >= a.climb_max):
                        drone.send_speeds(up=a.climb_stick)      # the drone climbs; nobody touches the phone
                    else:
                        drone.stop()
                        key_space["hit"] = False
                        auto["climbed"] = True
                        events.append((round(t, 2), f"CLIMB by itself: {el:.1f} s at up stick {a.climb_stick} "
                                                    f"({'SPACE' if el < a.climb_max else 'time limit'})"))
                        if real and not cam["down"]:           # camera down AFTER the climb: nobody touches the phone meanwhile
                            cam["down"], cam["busy"] = True, True

                            def _tilt_down():
                                import gimbal
                                try:
                                    gimbal.tilt_to(a.above_tilt)
                                finally:
                                    cam["busy"] = False
                            threading.Thread(target=_tilt_down, daemon=True).start()
                            say(T_UNDER_SAY if a.above_tilt <= -80
                                else "Camera tilting down. Hands off the phone.", beeps=0)
                        if cam.get("ground") and not cam.get("ground_said"):   # 16.12: camera was set on the ground
                            cam["ground_said"] = True
                            if a.above_tilt <= -80:
                                say(T_UNDER_SAY.replace("Camera going down. ", ""), beeps=0)
                        auto.update(phase="tilting", t=now)
                elif ph == "tilting":                      # ~10 s: gimbal to the bottom stop, then up to a.above_tilt
                    msg = (T_UNDER if a.above_tilt <= -80
                           else f"camera tilting down to {a.above_tilt} deg ... hands off the phone")
                    if not cam["busy"]:
                        events.append((round(t, 2), f"CAMERA at {a.above_tilt} deg"))
                        if a.above_tilt <= -80:            # 8.12: from straight above the turban is mid-box -> search the whole box
                            m05.TOP_VIEW = True            # flight 2 video: user confirmed 0 % -> 100 % (280 frames)
                            events.append((round(t, 2), "TOP VIEW turban search: whole person box"))
                        start_step(step)
                        auto.update(phase="run", t=now)
                elif ph == "run":
                    msg = f"AUTO: {STEPS[step][0]} running"
                    if not running:
                        auto["k"] += 1
                        if auto["k"] < len(AUTO_STEPS) and not low_batt:   # 10.12: low battery -> no next test, land
                            auto.update(phase="gap", t=now)
                        else:
                            tv_end = cam.get("tv")
                            if tv_end is not None and tv_end.view == "FRONT" and not tv_end.off and touch_lock.acquire(blocking=False):
                                tv_end.busy = True         # 13.12: camera DOWN before landing -> the "someone under?" check works
                                cam["drag"] = True
                                drone.stop()
                                threading.Thread(target=two_view_switch, args=("DOWN", t), daemon=True).start()
                            say(("Battery low. " if low_batt else "Test done. ") + ("Move out from under the drone. " if (looks_down() or tv_end is not None)
                                else "Stay back. ") + "Landing in three seconds.", alert=True)
                            events.append((round(t, 2), f"LANDING WARNING {LAND_WARN_S:.0f} s"))
                            auto.update(phase="prelanding", t=now)
                elif ph == "prelanding":                   # 8.12: the user knows WHEN it lands (and gets out from under it)
                    under = looks_down() and any(b[0] < W / 2 < b[2] and b[1] < H / 2 < b[3] for b in boxes)
                    # 8.12: camera looks down -> the picture CENTRE is the spot right below the drone; only that must be clear
                    msg = (f"LANDING IN {max(0, LAND_WARN_S - el):.0f} s - MOVE OUT FROM UNDER THE DRONE" if el < LAND_WARN_S else
                           "SOMEONE IS STILL UNDER THE DRONE - MOVE OUT (it waits)")
                    drone.stop()
                    if el >= LAND_WARN_S and under and now - auto.get("under_said", 0) > 6:
                        auto["under_said"] = now
                        say("Someone is still under the drone. Move out.", alert=True)
                    if el >= LAND_WARN_S and not under and looks_down() and not auto.get("descended"):
                        events.append((round(t, 2), "DESCEND before landing (spot below clear)"))
                        say("Coming down.", beeps=0)
                        auto.update(phase="descend", t=now)
                    elif el >= LAND_WARN_S and not under:
                        events.append((round(t, 2), "AUTO land"))
                        auto_bg(land_after_touch, "land")
                        say("Landing now. Stay back.", alert=True)
                        auto.update(phase="landing", t=now)
                elif ph == "descend":                      # 8.12: come down slowly (~4 s) while the spot below stays clear, then Land
                    msg = "COMING DOWN - stay out from under it"
                    if any(b[0] < W / 2 < b[2] and b[1] < H / 2 < b[3] for b in boxes):
                        drone.stop()
                        events.append((round(t, 2), "DESCEND paused: someone under the drone"))
                        auto.update(phase="prelanding", t=now - 10)
                    elif el < a.descend_s:
                        drone.send_speeds(up=-0.4)
                    else:
                        drone.stop()
                        auto["descended"] = True
                        auto.update(phase="prelanding", t=now - 10)
                elif ph == "landing":
                    msg = "AUTO: landing ..." if not auto["done"] else "AUTO: done - press Esc to save"
                    if auto["done"] and not auto.get("land_logged"):
                        auto["land_logged"] = True
                        events.append((round(t, 2), "LAND result: " + busy["txt"]))
                text_lines(tcv, [msg], H // 2, (0, 255, 0), 1.0)
            if a.simple:                                       # ONE big line: what to do right now
                show = disp
                if box is not None:
                    cv2.rectangle(show, (int(box[0]), int(box[1])), (int(box[2]), int(box[3])), (0, 255, 0), 3)
                big = (cue["text"] if running and cue["text"] else
                       (msg if auto["phase"] else (cue["text"] or f"{name}: press SPACE to start")))
                lines = wrap(big, 34)[:3]
                big_p = np.zeros((40 + 52 * len(lines) + 40, W, 3), np.uint8)   # 16.12: the big line ABOVE the picture
                for i, l in enumerate(lines):
                    cv2.putText(big_p, l, (15, 46 + 52 * i), cv2.FONT_HERSHEY_SIMPLEX, 1.35, (0, 255, 255), 3)
                cv2.putText(big_p, "Esc = STOP (hover)", (15, big_p.shape[0] - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
                show = np.vstack([big_p, show])
            else:
                show = F.with_panel(fr, tcv)
            cv2.imshow("SESSION - SPACE = next step, Esc = end, T = take off, L = land", show)
            key = cv2.waitKey(1) & 0xFF
            if key == 255 and os.name == "nt":             # 10.12: keys typed in the BLACK console window work too
                import msvcrt                              # (before: only the video window listened -> Esc "did nothing")
                if msvcrt.kbhit():
                    ch = msvcrt.getch()
                    if ch in (bytes([0]), bytes([224])):          # arrow/function keys: 2 bytes, ignore
                        msvcrt.getch()
                    else:
                        key = ch[0]
            if a.auto_advance and not a.auto and not running and now - (step_t0 or t0) > 3 and step < len(STEPS) - 1:
                key = 32
            if a.auto_advance and auto["phase"] == "landing" and auto["done"]:
                key = 27                                   # simulator test only: save by itself after the landing
            if key == 27:
                break
            if key == 32 and auto["phase"] == "handclimb":     # AUTO: SPACE only ends the hand climb
                key_space["hit"] = True
            if key in (ord("d"), ord("D")) and auto["phase"] == "handclimb":
                key_space["down"] = True
            if key in (ord("k"), ord("K")) and auto["phase"] == "handclimb":
                key_space["ok"] = True
            if key == 32 and not auto["phase"]:            # in AUTO mode SPACE does nothing (the sequence runs itself)
                if running:
                    end_step()
                elif step < len(STEPS) - 1 or name != "END":
                    if mode == "HOVER":                 # READY / STOP TEST: nothing moves -> SPACE just moves on
                        events.append((round(t, 2), f"DONE {name}"))
                        step = min(step + 1, len(STEPS) - 1)
                        step_t0 = now
                    else:
                        start_step(step)
            if key in (ord("e"), ord("E")) and now - last_e[0] > 1.0:
                want_enrol["on"], last_e[0] = True, now
            if key in (ord("t"), ord("T")):
                bg(lambda: drone.takeoff(log=print), "take off")
            if key in (ord("l"), ord("L")):
                bg(land_after_touch, "land")
            n += 1
    except KeyboardInterrupt:
        print("\nStopped with Ctrl+C.")
    finally:
        drone.stop()
        drone.__exit__(None, None, None)
        cv2.destroyAllWindows()
        if writer is not None:
            writer.release()
        if rwriter is not None:
            rwriter.release()
        if hcurve:                                     # 16.12: height curve of the climb (marker height every frame)
            hpath = cpath.with_name(cpath.stem + "_height_curve.csv")
            with open(hpath, "w", newline="") as f:
                csv.writer(f).writerows([["time_s", "phase", "marker_height_cm"], *hcurve])
            try:
                import height_curve
                height_curve.analyse(hpath)
            except Exception as e:
                print("  height curve analysis failed:", e)
        if cam.get("mr") is not None and cam["mr"].rows:          # 20.12 M07: every mission tick -> replayable and scorable later
            mpath = cpath.with_name(cpath.stem + "_mission.csv")
            with open(mpath, "w", newline="") as f:
                csv.writer(f).writerows([cam["mr"].HEADER, *cam["mr"].rows])
            print(f"  mission log: {mpath} ({len(cam['mr'].rows)} ticks, marker seen in {cam['mr'].n_marker}/{cam['mr'].n_frames} pictures)")
        with open(cpath, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["time_s", "step", "running", "state", "user_id", "x1", "y1", "x2", "y2", "yaw", "forward", "side",
                        "fps", "drone_battery_pct", "drone_H_m", "turban_score", "user_score", "steer",
                        "turban_px", "turban_hue", "turban_sat", "turban_val", "light"])
            w.writerows(rows)
            w.writerow([])
            w.writerow(["EVENTS"])
            w.writerow([0.0, "ARGS " + " ".join(sys.argv[1:])])     # settings of this run (read by m06_ladder, 8.12)
            w.writerows(events)
        print(f"\nSaved: {vpath}\n       {cpath}")
        for e in events:
            print("  ", e)
        if real:                                           # 9.12: numbers for every real flight, automatically (no lost runs)
            try:
                import subprocess
                print("\nAUTOMATIC NUMBERS (m06_ladder) ...")
                subprocess.run([sys.executable, str(Path(__file__).with_name("m06_ladder.py")), str(cpath)], timeout=120)
            except Exception as e:
                print(f"  (automatic numbers failed: {e} - run: python m06_ladder.py {cpath})")


if __name__ == "__main__":
    try:
        main()
    except BaseException:                                   # 8.12: keep the error for Claude even if the window closes
        import traceback
        err = traceback.format_exc()
        (Path(__file__).resolve().parent.parent / "3_EVIDENCE" / "m06_tracking" / "last_error.txt").write_text(
            time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(sys.argv[1:]) + "\n" + err, encoding="utf-8")
        print(err)
        raise
