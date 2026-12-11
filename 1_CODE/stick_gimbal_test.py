"""
stick_gimbal_test.py - 11.12: does a CAMERA DRAG cancel a STICK command? (GROUND test, motors OFF, no flying)

Why: the sticks are moved by scrcpy (lab DJIneo, separate touch "fingers" for left stick / right stick / taps), but the camera
tilt is an ADB swipe on DJI Fly's tilt handle (gimbal.py) - a second input source. Android can cancel one source's touch when
another starts -> during a camera tilt the drone might drop the stick command (= stops turning / sliding).

Setup: drone ON, ON THE GROUND (motors OFF, do NOT take off), DJI Fly camera view, mirrored as for flights, gimbal guard off.
Watch the PHONE screen (or record it): the LEFT virtual stick knob.
  0-3 s   left stick pushed right (yaw 0.3)        -> knob moves right and stays
  3 s     camera drag starts (tilt down 20 deg)      -> WATCH: does the knob jump back to the middle?
  ~5 s    camera drag ends, stick still sent         -> does the knob come back by itself?
  8 s     stick released
Then the same with the RIGHT stick (forward 0.3).
Write down for each: knob stayed / jumped to middle / came back after the drag.   Use:  python stick_gimbal_test.py
"""
import threading
import time

import gimbal
from drone_interface import Drone


def run(d, label, **stick):
    print(f"\n--- {label}: stick {stick} for 8 s, camera drag at 3 s ---", flush=True)
    t0 = time.time()
    th = None
    while time.time() - t0 < 8.0:
        el = time.time() - t0
        d.send_speeds(**stick)
        if th is None and el >= 3.0:
            print("   3 s: CAMERA DRAG NOW - watch the knob", flush=True)
            th = threading.Thread(target=lambda: gimbal.tilt_by(-20, ms=1500), daemon=True)
            th.start()
        time.sleep(0.05)
    d.stop()
    if th is not None:
        th.join(timeout=5)
    print("   released. What did the knob do? (stayed / jumped to middle / came back)", flush=True)
    time.sleep(2.0)


def main():
    input("Drone ON THE GROUND, motors OFF, DJI Fly camera view, gimbal guard off? Press Enter to start (Ctrl+C = stop) ")
    with Drone() as d:
        run(d, "LEFT stick (yaw)", yaw_cw=0.3)
        gimbal.tilt_by(20, ms=1500)                    # camera back up
        run(d, "RIGHT stick (forward)", forward=0.3)
        gimbal.tilt_by(20, ms=1500)
    print("\nDone. Tell Claude what the knob did in both runs.")


if __name__ == "__main__":
    main()
