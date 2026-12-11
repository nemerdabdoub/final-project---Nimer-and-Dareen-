"""
fullscreen_ground_test.py - 11.12 (Dareen): can our code drive DJI Fly in FULL SCREEN (landscape)?  GROUND ONLY, MOTORS OFF.
Step 1 of the portrait-vs-full-screen decision:
  - does a stick press land on the full-screen sticks? (left stick -> ROTATE RIGHT, right stick -> MOVE RIGHT; both do
    nothing on the ground with motors off)
  - saves full-screen pictures for step 2 (can the code read H / battery from the picture?)
SETUP: drone ON, on the floor, MOTORS OFF, phone connected, DJI Fly in Manual Control, press FULL SCREEN (phone sideways).
RUN:   python fullscreen_ground_test.py        (~20 s)
       python fullscreen_ground_test.py --air  IN FLIGHT (11.12: on the ground DJI Fly HIDES the sticks in full screen):
              run it, then take off by hand within 10 s (full screen); then ONLY small turns: left stick 0.3 for 0.8 s right, then left. Nothing else.
       python fullscreen_ground_test.py --gimbal  ON THE GROUND (motors off): drag the camera-tilt handle down, then back up
       python fullscreen_ground_test.py --both    IN FLIGHT: BOTH sticks at once (turn right + slide right 0.2, 0.6 s), then
              both back (turn left + slide left) -> two fingers at the same time work in full screen?
OUT:   3_EVIDENCE/<date>/fullscreen_test/  (before / left_pressed / right_pressed / after + 20 frames for reading H)
Never pushes up/down (no throttle) and never both sticks at once.
"""
import os
import time

os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.environ["PATH"] = os.getcwd() + os.pathsep + os.environ.get("PATH", "")

import cv2  # noqa: E402

from drone_interface import Drone  # noqa: E402

HANDLE_X, HANDLE_Y = 186, 540   # landscape camera-tilt handle ( ^ = v ) left of the picture. 11.12 MEASURED: 150 px drag = 15 deg (~10 px/deg; portrait 11.4)

# landscape stick spots read from the 11.12 full-screen screenshot (2280 x 1080): knob centres + ring radius (ESTIMATED by eye)
L_X, L_Y, R_X, R_Y, RAD = 600, 798, 1790, 798, 205
try:                                                     # 11.12: read the spots from settings_fullscreen.txt if present
    _S = {k.strip(): int(v.split("#")[0]) for k, v in (l.split("=", 1) for l in open("settings_fullscreen.txt", encoding="utf-8")
          if "=" in l and not l.lstrip().startswith("#")) if v.split("#")[0].strip().lstrip("-").isdigit()}
    L_X, L_Y, R_X, R_Y, RAD = (_S["JOYSTICK_LEFT_X"], _S["JOYSTICK_LEFT_Y"], _S["JOYSTICK_RIGHT_X"], _S["JOYSTICK_RIGHT_Y"],
                               _S["JOYSTICK_RADIUS"])
except (OSError, KeyError, ValueError):
    pass
PUSH = 0.5                      # half way to the edge -> clearly visible knob move


def main():
    import sys
    air = "--air" in sys.argv
    gim = "--gimbal" in sys.argv
    both = "--both" in sys.argv
    print(__doc__)
    out = os.path.join("..", "3_EVIDENCE", time.strftime("%Y-%m-%d"), "fullscreen_test")
    os.makedirs(out, exist_ok=True)
    with Drone() as d:
        fr, t0 = None, time.time()
        while fr is None and time.time() - t0 < 15:
            fr = d.screen()
            time.sleep(0.1)
        if fr is None:
            print("no picture from the phone - is DJI Fly open?")
            return
        h, w = fr.shape[:2]
        print(f"phone screen {w} x {h}")
        if w < h:
            print("the phone is in PORTRAIT - press FULL SCREEN in DJI Fly (phone sideways) and run again")
            return
        dev, neo = d._neo._device, d._neo
        cv2.imwrite(os.path.join(out, "1_before.png"), d.screen())
        if gim:                                      # ground: tilt handle down 150 px, then back up 150 px
            pid = neo._pointerID_general
            for name, dy in (("G1_tilt_down", 150), ("G2_tilt_back_up", -150)):
                print(f"dragging the tilt handle {name} ...")
                y0 = HANDLE_Y                        # 11.12: ALWAYS start ON the handle (starting below it kept tilting DOWN: -15 -> -24)
                dev.touchDown(pid, HANDLE_X, y0)
                try:
                    for k in range(1, 31):
                        dev.touchMove(pid, HANDLE_X, int(y0 + dy * k / 30))
                        if k == 25:
                            cv2.imwrite(os.path.join(out, name + "_mid.png"), d.screen())
                        time.sleep(0.05)
                finally:
                    dev.touchUp(pid, HANDLE_X, int(y0 + dy))
                time.sleep(1.5)
                cv2.imwrite(os.path.join(out, name + "_after.png"), d.screen())
            print("done ->", os.path.abspath(out))
            return
        if both:                                     # flight: two fingers at once, small, then the opposite
            print("TAKE OFF NOW by hand (full screen). BOTH sticks start in 10 s (Ctrl+C = stop, land by hand)")
            for k in range(10, 0, -1):
                print(f"  {k}", flush=True)
                time.sleep(1)
            pl, pr = neo._pointerID_joystick_L, neo._pointerID_joystick_R
            for name, v in (("B1_turn_right_AND_slide_right", 0.2), ("B2_turn_left_AND_slide_left", -0.2)):
                print(f"pressing {name} ...")
                dev.touchDown(pl, L_X, L_Y)
                dev.touchDown(pr, R_X, R_Y)
                end, shot = time.time() + 0.6, False
                try:
                    while time.time() < end:
                        dev.touchMove(pl, int(L_X + v * RAD), L_Y)
                        dev.touchMove(pr, int(R_X + v * RAD), R_Y)
                        if not shot and time.time() > end - 0.3:
                            cv2.imwrite(os.path.join(out, name + ".png"), d.screen())
                            shot = True
                        time.sleep(0.05)
                finally:
                    dev.touchUp(pl, L_X, L_Y)
                    dev.touchUp(pr, R_X, R_Y)
                time.sleep(2.0)
            cv2.imwrite(os.path.join(out, "B3_after.png"), d.screen())
            print("done ->", os.path.abspath(out))
            return
        presses = (("2_left_pressed_rotate_right", neo._pointerID_joystick_L, L_X, L_Y, PUSH),
                   ("3_right_pressed_move_right", neo._pointerID_joystick_R, R_X, R_Y, PUSH))
        if air:                                      # in flight: ONLY small yaw, right then left (ends where it started)
            presses = (("2_AIR_rotate_right", neo._pointerID_joystick_L, L_X, L_Y, 0.3),
                       ("3_AIR_rotate_left", neo._pointerID_joystick_L, L_X, L_Y, -0.3))
            print("TAKE OFF NOW by hand (full screen). 2 small turns start in 10 s (Ctrl+C = stop, land by hand)")
            for k in range(10, 0, -1):
                print(f"  {k}", flush=True)
                time.sleep(1)
        for name, pid, x, y, push in presses:
            print(f"pressing {name} ...")
            dev.touchDown(pid, x, y)
            end = time.time() + (0.8 if air else 1.5)
            shot = False
            try:
                while time.time() < end:
                    dev.touchMove(pid, int(x + push * RAD), y)
                    if not shot and time.time() > end - 0.5:
                        cv2.imwrite(os.path.join(out, name + ".png"), d.screen())
                        shot = True
                    time.sleep(0.05)
            finally:
                dev.touchUp(pid, x, y)                    # the finger ALWAYS lifts (also on Ctrl+C) -> stick back to centre
            time.sleep(2.0 if air else 1.0)
        cv2.imwrite(os.path.join(out, "4_after.png"), d.screen())
        print("saving 20 frames for the H-reading test ...")
        for i in range(20):
            cv2.imwrite(os.path.join(out, f"h_{i:02d}.png"), d.screen())
            time.sleep(0.25)
    print("done ->", os.path.abspath(out))


if __name__ == "__main__":
    main()
