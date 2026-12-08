"""freeze_check.py (8.12) - live frozen-picture stop check (R7), NO questions. Drone ON THE GROUND, propellers off.
After ~8 s it prints and says NOW: pull the S10 cable for 3 s, plug it back. It reports how fast the freeze was caught.
  python run_with_adb.py log_run.py freeze_check.py
"""
import time

import m06_follow as F


def main():
    from drone_interface import Drone
    drone = Drone().__enter__()
    try:
        t0 = time.perf_counter()
        while drone.get_frame() is None and time.perf_counter() - t0 < 20:
            time.sleep(0.2)
        w = F.FrozenWatch()
        t0 = time.perf_counter()
        said, frozen_at, pulled_at, back_at = False, None, None, None
        print("Picture running. Wait for NOW ...", flush=True)
        while time.perf_counter() - t0 < 45:
            now = time.perf_counter()
            f = w.update(drone.get_frame(), now)
            if not said and now - t0 > 8:
                print("\n>>>>>>>>>>  NOW: PULL THE S10 CABLE (3 s), THEN PLUG IT BACK  <<<<<<<<<<\n", flush=True)
                try:
                    import winsound
                    winsound.Beep(1200, 600)
                except Exception:
                    pass
                said, pulled_at = True, now
            if said and f and frozen_at is None:
                frozen_at = now
                print(f"VIDEO FROZEN detected {frozen_at - pulled_at:.1f} s after NOW -> in flight the drone would hover", flush=True)
            if frozen_at is not None and not f and back_at is None:
                back_at = now
                print(f"picture back {back_at - frozen_at:.1f} s after the freeze", flush=True)
            time.sleep(0.02)
        if frozen_at is None:
            print("G1 frozen-picture stop: NO FREEZE SEEN - was the cable pulled? If yes: FAIL")
        else:
            print(f"G1 frozen-picture stop: PASS - caught {frozen_at - pulled_at:.1f} s after NOW "
                  "(includes the time to pull the cable)")
    finally:
        try:
            drone.stop()
            drone.__exit__(None, None, None)
        except Exception:
            pass


if __name__ == "__main__":
    main()
