"""Ground checks before flying (7.12) - drone ON THE GROUND, propellers NOT spinning, DJI Fly on the camera view. ~3 min.

  G2 camera tilt on the FLIGHT screen: the camera tilts 16 deg down, waits, then 16 deg up again.
     Watch the angle scale in DJI Fly: it must go to about -16 and back to about 0. (gimbal.py was measured in portrait on
     25.11; this checks it works on the screen you fly with.) Remove the gimbal guard first.
  G1 frozen-picture stop: the live picture runs; when asked, PULL THE PHONE CABLE for 3 s and plug it back.
     Pass = "VIDEO FROZEN" printed within about 1 s. Afterwards close this window and start the flight program again
     (the phone link restarts).
Run: FLIGHT_DAY.bat -> 2   (or: python run_with_adb.py ground_checks.py)
"""
import time

import m06_follow as F


def main():
    from drone_interface import Drone
    drone = Drone().__enter__()
    try:
        print("\nG2 CAMERA TILT - watch the angle scale on the phone.")
        import gimbal
        input("   Gimbal guard removed, drone on the ground? Press Enter to tilt 16 deg DOWN ...")
        gimbal.tilt_by(-16)
        ok1 = input("   Did the scale show about -16 deg? (y/n) ").strip().lower().startswith("y")
        gimbal.tilt_by(16)
        ok2 = input("   Back to about 0 deg? (y/n) ").strip().lower().startswith("y")
        print(f"   G2 camera tilt: {'PASS' if ok1 and ok2 else 'FAIL - do not use --auto-tilt today'}")

        print("\nG1 FROZEN PICTURE - pull the phone cable for 3 s when you see 'NOW', then plug it back.")
        w = F.FrozenWatch()
        t0 = time.perf_counter()
        said, frozen_at, pulled_at = False, None, None
        while time.perf_counter() - t0 < 40:
            now = time.perf_counter()
            fr = drone.get_frame()
            f = w.update(fr, now)
            if not said and now - t0 > 5:
                print("   NOW: pull the cable (3 s), then plug it back")
                said, pulled_at = True, now
            if f and frozen_at is None and said:
                frozen_at = now
                print(f"   VIDEO FROZEN detected {frozen_at - pulled_at:.1f} s after 'NOW'  -> drone would hover")
            time.sleep(0.02)
        if frozen_at is None:
            print("   G1: no freeze seen - was the cable pulled? If yes: FAIL, tell Claude.")
        else:
            print("   G1 frozen-picture stop: PASS (write the seconds in the field note)")
        print("\nDone. Close this window and start the flight program again (FLIGHT_DAY.bat).")
    finally:
        try:
            drone.stop()
            drone.__exit__(None, None, None)
        except Exception:
            pass


if __name__ == "__main__":
    main()
