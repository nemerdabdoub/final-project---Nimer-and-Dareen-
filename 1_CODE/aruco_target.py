"""
aruco_target.py - 12.12 (Dareen): TARGET detection with a printed ArUco marker (work plan: target found in 8 of 10 tries
by 21.12) + the drone's HEIGHT and CAMERA TILT measured from the marker (instead of the stickers / DJI's gimbal number).

The marker: 3_EVIDENCE/aruco/target_aruco_id0_18cm_A4.pdf (DICT_4X4_50, id 0). Print at 100 %, measure the black square,
put the real size in MARKER_CM. Lay it FLAT on the floor = the target.

How it works
  1. find_target(): OpenCV finds the 4 corners of the black square (sub-pixel corner refinement).
  2. pose(): solvePnP. We know the marker's real size and our camera (focal length from the measured HFOV 76.1 deg),
     so the 4 corners tell where the camera is compared with the marker:
       height = how high the camera is above the floor (the marker lies on the floor)
       tilt   = how far the camera looks down below the horizon (90 = straight down)
       ground distance from the point under the drone to the marker.
     You need to understand this: a square of known size looks smaller when far away (-> distance) and squashed when
     seen from the side (-> angle). 4 corners = 8 numbers, enough for position + angle (the same pinhole maths as the
     camera calibration).
  3. The 8/10 test: every try = one short clip; FOUND if the marker is seen within the first FOUND_WITHIN s.

Use
  python aruco_target.py --selftest                  synthetic floor pictures: does it find the marker and get height/tilt right?
  python aruco_target.py --camera 0                  live, laptop camera (dorm test, no drone): Esc to stop
  python aruco_target.py --camera 0 --camera-tries 10   the 10 counted tries with the laptop camera (SPACE starts each try)
  python aruco_target.py --video clip.mp4            one video: found %, height, tilt over time (+ annotated copy)
  python aruco_target.py --tries a.mp4 b.mp4 ...     the 8/10 test -> M05_data/results/target/aruco_tries_<date>.md
Distortion: assumed zero (the 11.12 calibration measured a small lens bend); a known limit of the height number.
"""
import argparse
import math
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "M05_data" / "results" / "target"
MARKER_CM = 18.0          # real side of the black square - CHANGE to the measured size after printing
MARKER_ID = 0
HFOV_DEG = 76.1           # measured 11.12 (chessboard), holds in portrait and full screen
FOUND_WITHIN = 3.0        # s: a try counts as found if the marker is seen within this time
DICT = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
_params = cv2.aruco.DetectorParameters()
_params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
DETECTOR = cv2.aruco.ArucoDetector(DICT, _params)


def camera_matrix(w, h):
    f = (w / 2) / math.tan(math.radians(HFOV_DEG / 2))
    return np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]], float)


def find_target(bgr):
    """-> dict(corners (4, 2) px, centre (x, y) px, side_px) for our marker id, or None"""
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY) if bgr.ndim == 3 else bgr
    corners, ids, _ = DETECTOR.detectMarkers(gray)
    if ids is None:
        return None
    for c, i in zip(corners, ids.ravel()):
        if i == MARKER_ID:
            c = c.reshape(4, 2)
            side = float(np.mean([np.linalg.norm(c[k] - c[(k + 1) % 4]) for k in range(4)]))
            return dict(corners=c, centre=c.mean(axis=0), side_px=side)
    return None


def pose(t, w, h):
    """camera height above the floor (m), tilt below the horizon (deg), ground distance to the marker (m)"""
    s = MARKER_CM / 100 / 2
    obj = np.array([[-s, s, 0], [s, s, 0], [s, -s, 0], [-s, -s, 0]], float)   # marker corners, marker frame, z up
    ok, rvec, tvec = cv2.solvePnP(obj, t["corners"].astype(float), camera_matrix(w, h), None,
                                  flags=cv2.SOLVEPNP_IPPE_SQUARE)
    if not ok:
        return None
    Rm, _ = cv2.Rodrigues(rvec)
    cam = (-Rm.T @ tvec).ravel()                    # camera position in the marker frame (z = height above the floor)
    look = Rm.T @ np.array([0, 0, 1.0])             # camera's looking direction in the marker frame
    tilt = math.degrees(math.asin(max(-1, min(1, -look[2]))))
    return dict(height=float(cam[2]), tilt=tilt, ground=float(math.hypot(cam[0], cam[1])))


def draw(bgr, t, p):
    v = bgr.copy()
    if t is None:
        cv2.putText(v, "no target", (20, 40), 0, 1.0, (0, 0, 255), 2)
        return v
    cv2.polylines(v, [np.int32(t["corners"])], True, (0, 255, 255), 3)
    cv2.drawMarker(v, tuple(int(x) for x in t["centre"]), (0, 0, 255), cv2.MARKER_CROSS, 30, 3)
    if p:
        cv2.putText(v, f"TARGET  height {p['height']:.2f} m  tilt {p['tilt']:.0f} deg  ground {p['ground']:.2f} m",
                    (20, 40), 0, 0.8, (0, 0, 255), 2)
    return v


# ------------------------------------------------------------------ self-test on synthetic floor pictures
def render(height, tilt_deg, ground_y, ground_x=0.0, w=1080, h=608, noise=3.0, seed=0):
    """draw the printed marker on a grey floor as our camera would see it from (height, tilt); marker centre at
    (ground_x, ground_y) m from the point under the drone"""
    K = camera_matrix(w, h)
    t = math.radians(tilt_deg)
    xc = np.array([1.0, 0, 0])
    yc = np.array([0, -math.sin(t), -math.cos(t)])
    zc = np.array([0, math.cos(t), -math.sin(t)])
    s = MARKER_CM / 100 / 2
    pts = []
    for X, Y in ((-s, s), (s, s), (s, -s), (-s, -s)):            # same corner order as pose()
        P = np.array([ground_x + X, ground_y + Y, -height])
        z = P @ zc
        pts.append((K[0, 2] + K[0, 0] * (P @ xc) / z, K[1, 2] + K[1, 1] * (P @ yc) / z))
    side = 600
    m = cv2.aruco.generateImageMarker(DICT, MARKER_ID, side)
    floor = np.full((h, w), 140, np.uint8)
    pad = cv2.copyMakeBorder(m, 60, 60, 60, 60, cv2.BORDER_CONSTANT, value=255)   # white paper around the square
    srcp = np.float32([[60, 60], [60 + side, 60], [60 + side, 60 + side], [60, 60 + side]])
    Hp = cv2.getPerspectiveTransform(srcp, np.float32(pts))
    paper = cv2.warpPerspective(pad, Hp, (w, h), borderValue=0)
    mask = cv2.warpPerspective(np.full_like(pad, 255), Hp, (w, h), borderValue=0)
    floor[mask > 0] = paper[mask > 0]
    rng = np.random.default_rng(seed)
    floor = np.clip(floor + rng.normal(0, noise, floor.shape), 0, 255).astype(np.uint8)
    return cv2.cvtColor(cv2.GaussianBlur(floor, (3, 3), 0), cv2.COLOR_GRAY2BGR)


def selftest():
    rows, ok_n, n = [], 0, 0
    for height in (2.0, 3.0, 4.0):
        for tilt in (90, 60, 30):
            for gy in ((0.0,) if tilt == 90 else (height / math.tan(math.radians(tilt)),)):
                n += 1
                im = render(height, tilt, gy, seed=n)
                t = find_target(im)
                p = pose(t, im.shape[1], im.shape[0]) if t else None
                ok_n += t is not None
                rows.append(f"| {height} | {tilt} | {gy:.2f} | {'yes' if t else 'NO'} | "
                            f"{t['side_px']:.0f} | " if t else f"| {height} | {tilt} | {gy:.2f} | NO | - | ")
                rows[-1] += (f"{p['height']:.3f} | {p['tilt']:.1f} | {p['ground']:.2f} |" if p else "- | - | - |")
    lines = ["# ArUco self-test (synthetic floor pictures, 1080x608, HFOV 76.1, marker 18 cm)", "",
             "| true height (m) | true tilt (deg) | true ground dist (m) | found | side (px) | height | tilt | ground |",
             "|---|---|---|---|---|---|---|---|"] + rows + ["", f"found {ok_n}/{n}"]
    print("\n".join(lines))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "aruco_selftest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ real video / camera / tries
def run_video(path, every=0.2, save=True):
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    step = max(1, int(round(every * fps)))
    k, seen, first, rows, writer = 0, 0, None, [], None
    while True:
        ok, im = cap.read()
        if not ok:
            break
        if k % step == 0:
            t = find_target(im)
            p = pose(t, im.shape[1], im.shape[0]) if t else None
            ts = k / fps
            if t:
                seen += 1
                first = ts if first is None else first
                rows.append((ts, p))
            if save:
                v = draw(im, t, p)
                if writer is None:
                    (ROOT / "3_EVIDENCE" / "aruco").mkdir(parents=True, exist_ok=True)
                    writer = cv2.VideoWriter(str(ROOT / "3_EVIDENCE" / "aruco" / f"{Path(path).stem}_aruco.mp4"),
                                             cv2.VideoWriter_fourcc(*"mp4v"), 1 / every, (v.shape[1], v.shape[0]))
                writer.write(v)
        k += 1
    if writer:
        writer.release()
    n = (k + step - 1) // step
    hs = [p["height"] for _, p in rows if p]
    tl = [p["tilt"] for _, p in rows if p]
    return dict(frames=n, seen=seen, first=first,
                height=float(np.median(hs)) if hs else None, tilt=float(np.median(tl)) if tl else None)


def tries(paths):
    lines = [f"# Target tries {datetime.now():%d.%m.%Y %H:%M} (ArUco id {MARKER_ID}, {MARKER_CM} cm)", "",
             f"A try is FOUND if the marker is seen within the first {FOUND_WITHIN} s of the clip.", "",
             "| try | clip | found | first seen (s) | seen in % of frames | height median (m) | tilt median (deg) |",
             "|---|---|---|---|---|---|---|"]
    found = 0
    for i, p in enumerate(paths, 1):
        r = run_video(p)
        ok = r["first"] is not None and r["first"] <= FOUND_WITHIN
        found += ok
        first = "-" if r["first"] is None else f"{r['first']:.1f}"
        hgt = "-" if r["height"] is None else f"{r['height']:.2f}"
        tlt = "-" if r["tilt"] is None else f"{r['tilt']:.0f}"
        lines.append(f"| {i} | {Path(p).name} | {'YES' if ok else 'no'} | {first} | "
                     f"{100 * r['seen'] / max(1, r['frames']):.0f} % | {hgt} | {tlt} |")
        print(lines[-1], flush=True)
    lines += ["", f"**FOUND {found}/{len(paths)}** (work plan pass line: 8/10)"]
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / f"aruco_tries_{datetime.now():%Y%m%d_%H%M}.md"
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("->", f)


def live(cam_id):
    cap = cv2.VideoCapture(cam_id)
    while True:
        ok, im = cap.read()
        if not ok:
            break
        t = find_target(im)
        p = pose(t, im.shape[1], im.shape[0]) if t else None
        cv2.imshow("ArUco target (Esc = stop)  - laptop camera: HFOV is the DRONE's, so height is only rough", draw(im, t, p))
        if cv2.waitKey(1) == 27:
            break
    cap.release()
    cv2.destroyAllWindows()


def camera_tries(cam_id, n=10):
    """13.12: the 8/10 dry run with the LAPTOP camera (tests the printed marker + the finder, NOT the drone).
    Each try: SPACE = start, then the marker must be found within FOUND_WITHIN s. A different place / distance / angle each try.
    Result -> M05_data/results/target/aruco_laptop_tries_<time>.md (+ one picture per try)."""
    out = str(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    cap = cv2.VideoCapture(cam_id)
    rows, k = [], 0
    win = "ArUco 10 tries - SPACE = start a try, Esc = stop"
    while k < n:
        ok, im = cap.read()
        if not ok:
            print("no laptop camera picture")
            break
        t = find_target(im)
        v = draw(im, t, None)
        cv2.putText(v, f"try {k + 1}/{n}: move the marker to a NEW place/angle, then SPACE", (10, 30), 0, 0.7, (0, 255, 255), 2)
        cv2.imshow(win, v)
        key = cv2.waitKey(1)
        if key == 27:
            break
        if key != 32:
            continue
        t0, found_at, last = time.perf_counter(), None, im
        while time.perf_counter() - t0 < FOUND_WITHIN:
            ok, im = cap.read()
            if not ok:
                break
            last = im
            if find_target(im):
                found_at = time.perf_counter() - t0
                break
            cv2.imshow(win, draw(im, None, None))
            cv2.waitKey(1)
        k += 1
        res = "FOUND" if found_at is not None else "NOT FOUND"
        tt = find_target(last)
        side = float(tt["side_px"]) if tt else 0.0
        cv2.imwrite(str(OUT / f"laptop_try_{stamp}_{k:02d}.jpg"), cv2.resize(last, (480, int(last.shape[0] * 480 / last.shape[1]))))
        rows.append((k, res, found_at, side))
        print(f"try {k}: {res}" + (f" after {found_at:.2f} s, marker ~{side:.0f} px" if found_at is not None else ""), flush=True)
    cap.release()
    cv2.destroyAllWindows()
    if not rows:
        return
    nf = sum(r[1] == "FOUND" for r in rows)
    lines = [f"# ArUco target - {len(rows)} tries with the LAPTOP camera ({datetime.now():%d.%m.%Y %H:%M})", "",
             "Dry run of the 8/10 test: checks the printed marker + the finder. NOT the drone test (that is from the drone, 3 m).",
             f"Found within {FOUND_WITHIN:.0f} s: **{nf}/{len(rows)}**", "", "| try | result | found after s | marker size px |", "|---|---|---|---|"]
    lines += [f"| {r[0]} | {r[1]} | {'' if r[2] is None else f'{r[2]:.2f}'} | {r[3]:.0f} |" for r in rows]
    f = str(OUT / f"aruco_laptop_tries_{stamp}.md")
    open(f, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("->", f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--camera", type=int)
    ap.add_argument("--video")
    ap.add_argument("--tries", nargs="+")
    ap.add_argument("--marker-cm", type=float)
    ap.add_argument("--camera-tries", type=int, help="13.12: N counted tries with the laptop camera (SPACE starts each)")
    a = ap.parse_args()
    global MARKER_CM
    if a.marker_cm:
        MARKER_CM = a.marker_cm
    if a.selftest:
        selftest()
    elif a.camera is not None and a.camera_tries:
        camera_tries(a.camera, a.camera_tries)
    elif a.camera is not None:
        live(a.camera)
    elif a.video:
        print(run_video(a.video))
    elif a.tries:
        tries(a.tries)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
