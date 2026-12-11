"""
stick_ladder.py - Project 3760 (10.12): read a STICK LADDER flight (session.py step "STICK LADDER") and measure, for every
stick value, how fast the drone REALLY moved -> the dead zone and the curve stick -> deg/s.

How: the clean video (<session>_raw.mp4) is compared frame to frame with phase correlation (OpenCV): how many pixels the
whole picture shifted. Camera level at a still wall: turning shifts the picture sideways; for yaw, pixels/s / focal length
in pixels = rad/s (small angles near the centre). The steady part = 2nd half of each pulse (the first half has the delay
and the speed-up). Forward/side pulses: only "moved / did not move" (pixels/s; no metres without a known distance).

Use:  python stick_ladder.py ..\\3_EVIDENCE\\m06_tracking\\session_20261212_101500
      [--hfov 82]  (ESTIMATED horizontal field of view of the picture, degrees; 10.12 analysis used 82)
Writes M05_data/results/ladder/stick_<session>.md and prints the table, the dead-zone edge and a suggested --zone stick.
"""
import argparse
import csv
from pathlib import Path

import cv2
import numpy as np

OUT = Path(__file__).resolve().parent.parent / "M05_data" / "results" / "ladder"
COL_T, COL_NAME, COL_YAW, COL_FWD, COL_SIDE = 0, 1, 9, 10, 11
MOVE_DPS = 3.0          # below this the drone counts as "not turning" (picture noise is ~1 deg/s at a still wall)


def read_csv(base):
    rows = []
    with open(str(base) + ".csv", newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        next(r)
        for x in r:
            if not x or not x[0].replace(".", "", 1).replace("-", "", 1).isdigit():
                break                                       # events are saved after the frame rows
            rows.append((float(x[0]), x[1], float(x[COL_YAW] or 0), float(x[COL_FWD] or 0), float(x[COL_SIDE] or 0)))
    return rows


def shifts(base, t_end, t_from):
    """(time, dx px, dy px, response) for every frame pair of the raw video, at the video's full width"""
    cap = cv2.VideoCapture(str(base) + "_raw.mp4")
    n, W = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    small = (320, 180)
    win = cv2.createHanningWindow(small, cv2.CV_32F)
    out, prev = [], None
    for i in range(n):
        ok, fr = cap.read()
        if not ok:
            break
        t = i * t_end / max(1, n)                           # video frames are spread evenly over the session time
        if t < t_from:
            continue
        g = cv2.cvtColor(cv2.resize(fr, small), cv2.COLOR_BGR2GRAY).astype(np.float32)
        if prev is not None:
            (dx, dy), resp = cv2.phaseCorrelate(prev, g, win)
            out.append((t, dx * W / small[0], dy * W / small[0], resp))
        prev = g
    return np.array(out), W


STEP = "STICK LADDER"


def pulses(rows, k):
    """[(start, end, value)] where stick column k is held at one non-zero value, inside the STICK LADDER step"""
    res, cur = [], None
    for t, name, *v in rows:
        val = v[k] if name == STEP else 0.0
        if cur is not None and val != cur[1]:
            res.append((cur[0], t, cur[1]))
            cur = None
        if cur is None and val != 0.0:
            cur = (t, val)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("session", nargs="?", help="path without extension, e.g. ..\\3_EVIDENCE\\m06_tracking\\session_20261212_101500")
    ap.add_argument("--hfov", type=float, default=76.1, help="horizontal field of view of the picture (deg), MEASURED 11.12 chessboard (was 82 estimated)")
    ap.add_argument("--height", type=float, default=0.0, help="forward/side ladder (camera straight down): height above the floor in m -> m/s (0 = px/s only)")
    ap.add_argument("--latest", action="store_true", help="read the newest real session in 3_EVIDENCE/m06_tracking")
    ap.add_argument("--step", default="STICK LADDER", help='step name to read (check: "TURN SPEED TEST" of 10.12 131340)')
    a = ap.parse_args()
    global STEP
    STEP = a.step
    if a.latest or not a.session:
        ss = sorted(p for p in (OUT.parent.parent.parent / "3_EVIDENCE" / "m06_tracking").glob("session_*.csv") if "_SIM" not in p.name)
        if not ss:
            raise SystemExit("no session found")
        a.session = str(ss[-1].with_suffix(""))
    base = Path(a.session)
    rows = read_csv(base)
    lad = [r[0] for r in rows if r[1] == STEP]
    if not lad:
        raise SystemExit(f"no {STEP} rows in this session")
    sh, W = shifts(base, rows[-1][0], lad[0] - 1)
    f_px = (W / 2) / np.tan(np.radians(a.hfov / 2))
    lines = [f"# Stick ladder {base.name} (HFOV {a.hfov:.0f} deg, 76 = MEASURED 11.12, steady = 2nd half of each pulse)", "",
             "| axis | stick | pulse s | steady px/s | deg/s (yaw) / m/s (fwd, side) | moved? | picture match |", "|---|---|---|---|---|---|---|"]
    yaw_pts, lin_pts = [], {}
    for k, ax in enumerate(("yaw", "fwd", "side")):
        for t0, t1, v in pulses(rows, k):
            m = (sh[:, 0] >= t0 + (t1 - t0) / 2) & (sh[:, 0] < t1)
            if m.sum() < 3:
                continue
            dur = sh[m, 0][-1] - sh[m, 0][0] + 1e-3
            rate = sh[m, 1].sum() / dur if ax != "fwd" else np.hypot(sh[m, 1].sum(), sh[m, 2].sum()) / dur
            dps = np.degrees(rate / f_px) if ax == "yaw" else (rate / f_px * a.height if a.height > 0 else None)
            moved = (abs(dps) >= MOVE_DPS) if ax == "yaw" else (abs(rate) >= 20)
            if ax == "yaw":
                yaw_pts.append((abs(v), abs(dps)))
            elif dps is not None:
                lin_pts.setdefault(ax, []).append((abs(v), abs(dps)))
            lines.append(f"| {ax} | {v:+.2f} | {t1 - t0:.1f} | {rate:+.0f} | {'' if dps is None else f'{dps:+.1f}'} | "
                         f"{'YES' if moved else 'no'} | {np.median(sh[m, 3]):.2f} |")
    if yaw_pts:
        by = {}
        for v, d in yaw_pts:
            by.setdefault(round(v, 3), []).append(d)
        curve = sorted((v, float(np.mean(d)), float(np.min(d))) for v, d in by.items())
        edge = next((v for v, mean, lo in curve if lo >= MOVE_DPS), None)
        zone = next((v for v, mean, lo in curve if lo >= 15.0), None)
        lines += ["", "Yaw, both directions together:", "| stick | mean deg/s | slower direction deg/s |", "|---|---|---|"]
        lines += [f"| {v:.2f} | {mean:.1f} | {lo:.1f} |" for v, mean, lo in curve]
        lines += ["", f"Dead-zone edge (first stick where BOTH directions turn >= {MOVE_DPS:.0f} deg/s): "
                  f"{'not reached' if edge is None else f'{edge:.2f}'}",
                  f"Suggested --zone stick (first stick >= 15 deg/s both ways): {'not reached' if zone is None else f'{zone:.2f}'}",
                  "Then put the curve into m06_follow.STICK_CURVE (and twin.STICK_CURVE) and size the zone: "
                  "exit margin to the edge > turn rate x delay."]
    import json                                        # 10.12: the measured curves for envelope.py
    cj = {"session": base.name, "hfov": a.hfov}
    if yaw_pts:
        cj["yaw_dps"] = [[v, mean] for v, mean, lo in curve]
    for ax, pts in lin_pts.items():
        by2 = {}
        for v, d in pts:
            by2.setdefault(round(v, 3), []).append(d)
        cj[f"{ax}_mps"] = sorted([v, float(np.mean(d))] for v, d in by2.items())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"curve_{base.name}.json").write_text(json.dumps(cj, indent=1), encoding="utf-8")
    (OUT / f"stick_{base.name}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
