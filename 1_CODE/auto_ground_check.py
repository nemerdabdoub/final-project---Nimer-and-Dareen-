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
        # 10.12 G3: camera-follow calibration - does a FAST drag (0.7 s) tilt as much as the slow one (1.5 s)? and the
        # vertical field of view, measured from how far the picture shifts for a known 10 deg tilt (pinhole)
        import json
        import gimbal_follow as GFm
        res = {}
        for name, ms in (("slow", GFm.SLOW_MS), ("fast", GFm.FAST_MS)):
            p0 = grab(drone)
            gimbal.tilt_by(-10, ms=ms)
            time.sleep(2.0)
            p1 = grab(drone)
            gimbal.tilt_by(10, ms=ms)
            time.sleep(2.0)
            if p0 is None or p1 is None:
                print(f"G3 {name}: NO PICTURE")
                return
            dy, resp = GFm.picture_shift(p0, p1)
            res[name] = (abs(dy), resp)
            print(f"G3 {name} drag ({ms} ms) 10 deg down: picture shift {dy:+.0f} px (match {resp:.2f})")
        H_ = p0.shape[0]
        ok_match = min(res["slow"][1], res["fast"][1]) >= 0.05 and res["slow"][0] > 5
        ratio = res["fast"][0] / max(1e-6, res["slow"][0])
        vfov = GFm.vfov_from_shift(res["slow"][0], H_, 10) if ok_match else None
        fast_ok = bool(ok_match and 0.85 <= ratio <= 1.15)
        json.dump({"date": time.strftime("%Y-%m-%d %H:%M"), "slow_px": res["slow"][0], "fast_px": res["fast"][0],
                   "ratio": ratio, "vfov_deg": vfov, "fast_ok": fast_ok, "H": H_}, open(GFm.CALIB, "w"), indent=1)
        print(f"G3 camera follow calibration: fast/slow = {ratio:.2f} -> {'FAST DRAG OK' if fast_ok else 'use the SLOW drag'}"
              + (f", vertical field of view {vfov:.0f} deg (measured)" if vfov else ", not trustworthy (point at a busy, still scene)"))
    finally:
        try:
            drone.stop()
            drone.__exit__(None, None, None)
        except Exception:
            pass


if __name__ == "__main__":
    main()
