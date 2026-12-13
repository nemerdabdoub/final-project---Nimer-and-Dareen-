"""
video_delay_test.py - 13.12 (Dareen: "you make the timer and do everything"): how late is the drone's PICTURE on the laptop?
GROUND ONLY, MOTORS OFF - never takes off, never moves a stick.

The 11.12 delay test measured the WHOLE loop (stick command -> movement seen in the picture) = 0.55 s +- 0.03. This test
measures only the VIDEO part (camera -> drone -> phone -> scrcpy -> laptop), so the 0.55 s can be split (delay budget):
    whole loop 0.55 s = video delay (this test) + command delay + drone reaction   (the last two = 0.55 - video, estimated)

How (automatic, nothing to read by hand): the laptop shows an ArUco marker whose NUMBER changes every STEP_S (25 per s).
The program remembers when it showed each number. When the drone's picture shows number N, delay = now - time N was shown.
Includes the laptop screen's own delay (~1 refresh, ~16 ms) - small, stated in the result.

SETUP: drone ON, motors OFF, on the table ~0.5-1 m in front of the laptop screen, camera LEVEL (0 deg) looking at the
       screen; phone connected, DJI Fly camera view. Laptop brightness high.
RUN:   C:\\Users\\LOREN\\venvs\\gpu\\Scripts\\python.exe video_delay_test.py      (30 s; Esc = stop)
       Run it once in PORTRAIT and once in FULL SCREEN (the phone decides; the result says which).
OUT:   M05_data/results/ladder/video_delay_<time>.md  (median, spread, number of samples, layout)
"""
import os
import statistics
import sys
import time
from datetime import datetime

os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.environ["PATH"] = os.getcwd() + os.pathsep + os.environ.get("PATH", "")

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from drone_interface import Drone  # noqa: E402

DICT = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_250)
DET = cv2.aruco.ArucoDetector(DICT, cv2.aruco.DetectorParameters())
STEP_S = 0.04          # a new number every 40 ms (25 per s); 250 numbers = 10 s before a number repeats
RUN_S = 30.0
SIDE = 700             # marker size on the laptop screen (px)
WALL_CLOCK_LOOK = 3.0  # a number seen later than this after it was shown = from the previous round -> ignored


def marker_img(k):
    m = cv2.aruco.generateImageMarker(DICT, k, SIDE)
    pad = cv2.copyMakeBorder(m, 60, 60, 60, 60, cv2.BORDER_CONSTANT, value=255)
    return cv2.cvtColor(pad, cv2.COLOR_GRAY2BGR)


def main():
    imgs = [marker_img(k) for k in range(250)]
    shown = {}                          # number -> time it was FIRST put on the screen (this round)
    counted = {}                        # number -> the showing already counted
    delays, seen_total, frames = [], 0, 0
    win = "VIDEO DELAY TEST - point the drone camera here (Esc = stop)"
    cv2.namedWindow(win, cv2.WINDOW_NORMAL)
    cv2.setWindowProperty(win, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
    with Drone() as d:
        d.stop()
        t0 = time.perf_counter()
        fr = None
        while fr is None and time.perf_counter() - t0 < 60:
            fr = d.get_frame()
            cv2.imshow(win, imgs[0])
            cv2.waitKey(30)
        if fr is None:
            print("NO PICTURE from the phone in 60 s - unlock the phone, open DJI Fly's camera view.")
            return 1
        layout = (os.environ.get("DJI_LAYOUT") or "portrait").upper()
        print(f"layout: {layout}; picture {fr.shape[1]}x{fr.shape[0]}; running {RUN_S:.0f} s ...", flush=True)
        t0 = time.perf_counter()
        cur = -1
        while time.perf_counter() - t0 < RUN_S:
            now = time.perf_counter()
            k = int((now - t0) / STEP_S) % 250
            if k != cur:                                  # new number on the laptop screen
                cur = k
                cv2.imshow(win, imgs[k])
                shown[k] = time.perf_counter()
            if cv2.waitKey(1) == 27:
                break
            fr = d.get_frame()
            if fr is None:
                continue
            frames += 1
            gray = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
            _c, ids, _r = DET.detectMarkers(gray)
            t_seen = time.perf_counter()
            if ids is None:
                continue
            for i in ids.ravel():
                i = int(i)
                if i in shown and 0 <= t_seen - shown[i] <= WALL_CLOCK_LOOK and counted.get(i) != shown[i]:
                    counted[i] = shown[i]                 # FIRST sighting of this showing only (later ones add up to 40 ms)
                    seen_total += 1
                    delays.append(t_seen - shown[i])
    cv2.destroyAllWindows()
    if not delays:
        print("the marker was never seen - is the camera pointed at the laptop screen (level, 0.5-1 m)?")
        return 1
    ms = sorted(1000 * x for x in delays)
    med = statistics.median(ms)
    q1, q3 = np.percentile(ms, 25), np.percentile(ms, 75)
    lines = [f"# Video delay test {datetime.now():%d.%m.%Y %H:%M} ({layout})", "",
             "Laptop shows a marker number every 40 ms; delay = time the drone picture shows number N - time N was shown.",
             "Includes the laptop screen's own delay (~16 ms) and up to one marker step (40 ms) of rounding.", "",
             f"- samples: {len(ms)} sightings in {frames} drone frames",
             f"- video delay median **{med:.0f} ms** (middle half {q1:.0f}-{q3:.0f} ms; min {ms[0]:.0f}, max {ms[-1]:.0f})",
             f"- whole loop (11.12, stick -> movement seen) 550 ms +- 30 -> command + drone reaction = about {550 - med:.0f} ms (estimated, by subtraction)"]
    print("\n".join(lines))
    out = os.path.join("..", "M05_data", "results", "ladder")
    os.makedirs(out, exist_ok=True)
    f = os.path.join(out, f"video_delay_{datetime.now():%Y%m%d_%H%M}_{layout.lower()}.md")
    open(f, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("->", f)


if __name__ == "__main__":
    sys.exit(main())
