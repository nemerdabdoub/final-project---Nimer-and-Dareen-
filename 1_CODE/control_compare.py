"""
control_compare.py - 11.12 (Dareen): which way of pressing the DJI Fly stick gives MORE REPEATABLE turns?
  A = OURS : the lab's scrcpy control (finger held down, stick at 0.3 for 0.6 s, then released)  -> Drone.send_speeds
  B = SWIPE: one 'adb shell input swipe' per move (finger drags centre -> 0.3 of the radius in 0.6 s, then lifts)
         (the plain Android command; the way some other teams drive DJI Fly)
Each: 10 turns, alternating right / left (so the drone ends where it started), 3 s apart.
The turn angle is measured from the picture (how far the whole picture slides), the SAME way for A and B.
Winner = the smaller spread (CV = standard deviation / mean) of the turn angles. HFOV 76.1 deg is MEASURED (11.12 chessboard); anyway it is
the same for A and B, so the comparison (CV) does not depend on it.

SAFETY: drone HOVERING ~1 m, DJI Fly in MANUAL CONTROL (sticks visible), phone in hand, nobody near, a still textured
scene in front (wall with posters / shelves, not a plain wall). Ctrl+C = stop (sticks released) -> land by hand.
Use:  python control_compare.py            (about 70 s: 2 x 10 turns)
"""
import csv
import os
import statistics as st
import subprocess
import sys
import time

os.chdir(os.path.dirname(os.path.abspath(__file__)))  # lab code opens settings.txt from here
os.environ["PATH"] = os.getcwd() + os.pathsep + os.environ.get("PATH", "")  # lab scrcpy.py calls plain "adb"

import cv2
import numpy as np

from command_delay_test import shift_px
from drone_interface import Drone

HERE = os.path.dirname(os.path.abspath(__file__))
ADB = os.path.join(HERE, "adb.exe")
STICK, PULSE_S, GAP_S, N = 0.3, 0.6, 3.0, 10
HFOV = 76.1                                   # MEASURED 11.12 (calibrate_camera.py, chessboard, fx 690 px); was 82 estimated


def settings():
    s = {}
    for line in open(os.path.join(HERE, "settings.txt")):
        if "=" in line:
            k, v = line.split("=")
            s[k.strip()] = int(v)
    return s


VW = None                                     # 11.12: laptop video of the whole test (evidence)


VW_T = [0.0]


def rec(fr):
    global VW
    if time.perf_counter() - VW_T[0] < 1 / 30:      # write at real speed (30 fps), not every repeated frame
        return
    VW_T[0] = time.perf_counter()
    if VW is None:
        d = os.path.join(HERE, "..", "3_EVIDENCE", time.strftime("%Y-%m-%d"))
        os.makedirs(d, exist_ok=True)
        VW = cv2.VideoWriter(os.path.join(d, f"control_compare_{time.strftime('%H%M%S')}.mp4"),
                             cv2.VideoWriter_fourcc(*"mp4v"), 30, (fr.shape[1], fr.shape[0]))
    VW.write(fr)


def grey(fr):
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
    h, w = g.shape
    g = g[h // 6: h * 5 // 6, w // 6: w * 5 // 6]          # skip DJI Fly buttons at the edges
    return cv2.resize(g, (240, 135)).astype(np.float32), w


def one_turn(d, method, sign, S):
    """send one turn, follow the picture for GAP_S seconds, return the turn in degrees (+ = picture slid right)"""
    fr = None
    while fr is None:
        fr = d.get_frame()
    prev, w = grey(fr)
    small_to_full = (w * 2 / 3) / 240
    total, t0, released, last_id = 0.0, time.perf_counter(), False, id(fr)
    if method == "OURS":
        d.send_speeds(yaw_cw=sign * STICK)
    else:
        x0, y0, R = S["JOYSTICK_LEFT_X"], S["JOYSTICK_LEFT_Y"], S["JOYSTICK_RADIUS"]
        subprocess.Popen([ADB, "shell", "input", "swipe", str(x0), str(y0), str(int(x0 + sign * STICK * R)), str(y0),
                          str(int(PULSE_S * 1000))])
    while time.perf_counter() - t0 < GAP_S:
        if method == "OURS" and not released and time.perf_counter() - t0 >= PULSE_S:
            d.stop()
            released = True
        fr = d.get_frame()
        if fr is None or id(fr) == last_id:
            time.sleep(0.005)
            continue
        last_id = id(fr)
        rec(fr)
        cur, _ = grey(fr)
        dx, _r = shift_px(prev, cur)
        total += dx
        prev = cur
    if method == "OURS" and not released:
        d.stop()
    return total * small_to_full * HFOV / w


def main():
    S = settings()
    print(__doc__)
    print("Drone HOVERING, MANUAL CONTROL, phone in hand, textured scene ahead. Starting in 5 s (Ctrl+C = stop)...")
    for k in range(5, 0, -1):
        print(f"  {k}", flush=True)
        time.sleep(1)
    rows = []
    stamp = time.strftime("%Y%m%d_%H%M%S")
    with Drone() as d:
        try:
            time.sleep(1.0)
            for method in ("OURS", "SWIPE"):
                print(f"--- {method}: {N} turns ---")
                for i in range(N):
                    sign = 1 if i % 2 == 0 else -1
                    deg = one_turn(d, method, sign, S)
                    rows.append((method, i + 1, sign, round(deg, 2)))
                    print(f"  {method} turn {i + 1:2d} ({'right' if sign > 0 else 'left '}): {abs(deg):5.1f} deg")
        except KeyboardInterrupt:
            print("stopped - sticks released, land by hand")
        finally:
            d.stop()
            if VW is not None:
                VW.release()
                print("video saved in 3_EVIDENCE/" + time.strftime("%Y-%m-%d"))
    out_dir = os.path.join(HERE, "..", "M05_data", "results", "ladder")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, f"control_compare_{stamp}.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["method", "turn", "sign", "deg"])
        w.writerows(rows)
    lines = [f"# Control compare {stamp} (stick {STICK}, {PULSE_S} s, HFOV {HFOV} deg MEASURED)", "",
             "| method | turns | mean deg | SD deg | CV | min-max |", "|---|---|---|---|---|---|"]
    for m in ("OURS", "SWIPE"):
        a = [abs(r[3]) for r in rows if r[0] == m]
        if len(a) >= 2:
            mu, sd = st.mean(a), st.stdev(a)
            lines.append(f"| {m} | {len(a)} | {mu:.1f} | {sd:.1f} | {sd / mu:.2f} | {min(a):.1f}-{max(a):.1f} |")
    lines += ["", "Smaller CV = more repeatable. (A turn with ~0 deg = that press did nothing.)"]
    p = os.path.join(out_dir, f"control_compare_{stamp}.md")
    open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("saved", p)


if __name__ == "__main__":
    sys.exit(main())
