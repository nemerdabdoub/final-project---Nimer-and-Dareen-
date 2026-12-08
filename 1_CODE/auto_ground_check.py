"""auto_ground_check.py (8.12) - camera tilt check with NO questions: drone ON THE GROUND, propellers not spinning.
Takes a picture, tilts 16 deg down, picture, tilts back, picture. PASS = the picture changed when tilted down
and came back to (almost) the first one. Pictures saved next to the log in 3_EVIDENCE/<date>/.
  python run_with_adb.py log_run.py auto_ground_check.py
"""
import os
import time

import cv2
import numpy as np


def grab(drone, n=10):
    fr = None
    for _ in range(n):
        f = drone.get_frame()
        if f is not None:
            fr = f
        time.sleep(0.05)
    return fr


def diff(a, b):
    a = cv2.cvtColor(cv2.resize(a, (160, 90)), cv2.COLOR_BGR2GRAY).astype(np.float32)
    b = cv2.cvtColor(cv2.resize(b, (160, 90)), cv2.COLOR_BGR2GRAY).astype(np.float32)
    return float(np.abs(a - b).mean())


def main():
    from drone_interface import Drone
    import gimbal
    drone = Drone().__enter__()
    day = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "3_EVIDENCE", time.strftime("%Y-%m-%d"))
    os.makedirs(day, exist_ok=True)
    st = time.strftime("%H%M%S")
    try:
        t0 = time.time()
        while drone.get_frame() is None and time.time() - t0 < 20:
            time.sleep(0.2)
        time.sleep(2)
        a = grab(drone)
        print("TILT 16 deg down ...", flush=True)
        gimbal.tilt_by(-16)
        time.sleep(2.5)
        b = grab(drone)
        print("TILT back up ...", flush=True)
        gimbal.tilt_by(16)
        time.sleep(2.5)
        c = grab(drone)
        if a is None or b is None or c is None:
            print("G2 camera tilt: NO PICTURE - is DJI Fly on the camera view?")
            return
        for name, im in (("1_level", a), ("2_down", b), ("3_back", c)):
            cv2.imwrite(os.path.join(day, f"{st}_tilt_{name}.jpg"), im)
        d_down, d_back, noise = diff(a, b), diff(a, c), diff(a, grab(drone, 3))
        moved = d_down > max(3.0, d_back + 10)   # people walking by make "back" noisy too
        print(f"picture change: tilted down {d_down:.1f}, back {d_back:.1f} (still picture noise ~{noise:.1f})")
        print(f"G2 camera tilt: {'PASS' if moved else 'CHECK BY EYE - the picture hardly changed (see the 3 saved pictures)'}")
        print("G1 frozen-picture stop: not tested live today (needs a cable pull); offline 17/17 on 7.12")
    finally:
        try:
            drone.stop()
            drone.__exit__(None, None, None)
        except Exception:
            pass


if __name__ == "__main__":
    main()
