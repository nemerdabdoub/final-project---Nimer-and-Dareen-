"""
calibrate_camera.py - 11.12 (Dareen): MEASURE our camera's focal length f (pixels) through OUR whole chain
(drone camera -> DJI Fly -> scrcpy -> laptop), and check if the picture is squeezed (fx vs fy).
Method: Zhang (2000) chessboard calibration (OpenCV calibrateCamera). Our own code.

Why: we turn pixels into metres / degrees with f. Today f is ESTIMATED twice and the two disagree:
  from HFOV 82 deg -> fx ~ 621 px;  from Dareen's height at 3 m -> fy ~ 708 px  (ratio 0.88: squeezed? or estimate error?)

YOU NEED: a chessboard printed on A4 (9 x 6 INNER corners = 10 x 7 squares), taped FLAT on cardboard; measure one square (mm).
SETUP: drone ON THE TABLE, motors OFF, DJI Fly camera view (same screen as in flight), camera tilt 0 deg.
RUN:   python calibrate_camera.py --square 25          (square size in mm; only matters for the distance check)
       Hold the board 0.5-1.5 m from the drone. Move it: centre, all 4 corners of the picture, near, far, tilted.
       A view is taken automatically when the board is found and the view is NEW (green dots = views taken).
       C = calibrate now (>= 12 views), Q = quit. 20 views -> calibrates by itself.
OUT:   M05_data/results/ladder/camera_calibration.md  (fx, fy, fx/fy, cx, cy, lens bending, error, HFOV)
"""
import argparse
import os
import time

os.chdir(os.path.dirname(os.path.abspath(__file__)))  # lab code opens settings.txt from here
os.environ["PATH"] = os.getcwd() + os.pathsep + os.environ.get("PATH", "")  # lab scrcpy.py calls plain "adb"

import cv2
import numpy as np

from drone_interface import Drone

HERE = os.path.dirname(os.path.abspath(__file__))


def find(gray, pattern, fast):
    fl = cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE | (cv2.CALIB_CB_FAST_CHECK if fast else 0)
    ok, c = cv2.findChessboardCorners(gray, pattern, fl)
    if not ok:
        return None
    return cv2.cornerSubPix(gray, c, (5, 5), (-1, -1), (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 1e-3))


def where(c, w, h):
    """position (x, y), size and angle of the board in the picture, to keep only DIFFERENT views"""
    p = c.reshape(-1, 2)
    hull = cv2.convexHull(p.astype(np.float32))
    return np.array([p[:, 0].mean() / w, p[:, 1].mean() / h, np.sqrt(cv2.contourArea(hull) / (w * h)),
                     cv2.minAreaRect(p.astype(np.float32))[2] / 90.0])


def calibrate(views, pattern, size, square_m):
    obj = np.zeros((pattern[0] * pattern[1], 3), np.float32)
    obj[:, :2] = np.mgrid[0:pattern[0], 0:pattern[1]].T.reshape(-1, 2) * square_m
    rms, K, dist, rv, tv = cv2.calibrateCamera([obj] * len(views), views, size, None, None)   # fx, fy free on purpose
    dists = [float(np.linalg.norm(t)) for t in tv]
    return rms, K, dist.ravel(), dists


def report(rms, K, dist, size, n, dists):
    w, h = size
    fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
    L = [f"# Camera calibration {time.strftime('%Y-%m-%d %H:%M')} (MEASURED, chessboard, {n} views)", "",
         f"- picture {w} x {h} (what our code gets from scrcpy)",
         f"- reprojection error {rms:.2f} px (good < 0.5, OK < 1.0)",
         f"- **fx = {fx:.0f} px, fy = {fy:.0f} px, fx/fy = {fx / fy:.3f}** "
         f"({'NOT squeezed (within 3 %)' if abs(fx / fy - 1) <= 0.03 else 'SQUEEZED: use fx for turning, fy for distance'})",
         f"- centre cx, cy = {cx:.0f}, {cy:.0f} (picture centre {w / 2:.0f}, {h / 2:.0f})",
         f"- lens bending k1 k2 p1 p2 k3 = {' '.join(f'{v:.3f}' for v in dist[:5])} (|k1| < 0.1 = small, can be ignored)",
         f"- horizontal FOV = {np.degrees(2 * np.arctan(w / (2 * fx))):.1f} deg (our estimate was 82), "
         f"vertical FOV = {np.degrees(2 * np.arctan(h / (2 * fy))):.1f} deg",
         f"- board distances in the views: {min(dists):.2f}-{max(dists):.2f} m",
         "", "Compare: ESTIMATED before: fx ~ 621 px (HFOV 82), fy ~ 708 px (height at 3 m).",
         "Source: Zhang Z., 'A flexible new technique for camera calibration', IEEE TPAMI 22(11), 2000."]
    out = os.path.join(HERE, "..", "M05_data", "results", "ladder", "camera_calibration.md")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))
    print("saved", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cols", type=int, default=9, help="INNER corners across")
    ap.add_argument("--rows", type=int, default=6, help="INNER corners down")
    ap.add_argument("--square", type=float, default=25.0, help="one square, mm (measure your print)")
    ap.add_argument("--target", type=int, default=20)
    a = ap.parse_args()
    pattern = (a.cols, a.rows)
    print(__doc__)
    views, sigs, last = [], [], 0.0
    said_ok, last_wait = False, time.time()
    with Drone() as d:
        while True:
            fr = d.get_frame()
            if fr is None:
                if time.time() - last_wait > 3:
                    print("  waiting for the phone video... (phone screen ON, DJI Fly camera view open?)")
                    last_wait = time.time()
                cv2.waitKey(10)
                continue
            g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
            h, w = g.shape
            c = find(g, pattern, fast=True)
            show = fr.copy()
            if c is not None:
                cv2.drawChessboardCorners(show, pattern, c, True)
                s = where(c, w, h)
                if all(np.linalg.norm(s - p) > 0.12 for p in sigs) and time.time() - last > 0.7:
                    c2 = find(g, pattern, fast=False)
                    if c2 is not None:
                        views.append(c2)
                        sigs.append(s)
                        last = time.time()
                        print(f"  view {len(views)}/{a.target}")
            for s in sigs:
                cv2.circle(show, (int(s[0] * w), int(s[1] * h)), 7, (0, 220, 0), -1)
            cv2.putText(show, f"views {len(views)}/{a.target}  move the board: corners, near, far, tilted   C = calibrate  Q = quit",
                        (10, 30), 0, 0.6, (0, 255, 255), 2)
            cv2.imshow("calibrate", show)
            if not said_ok:
                print("  VIDEO OK - window 'calibrate' is open (check the taskbar if you can't see it)")
                said_ok = True
            k = cv2.waitKey(1) & 0xFF
            if k in (ord("q"), 27):
                break
            if k == ord("c") or len(views) >= a.target:
                if len(views) < 12:
                    print("need at least 12 views, spread over the whole picture")
                    continue
                rms, K, dist, dists = calibrate(views, pattern, (w, h), a.square / 1000.0)
                report(rms, K, dist, (w, h), len(views), dists)
                break
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
