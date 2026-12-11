"""
yolo_compare_above.py - 11.12 (Dareen: "test YOLO26 on all"): YOLO11 vs YOLO26 on the REAL from-above flights (9.12 + 10.12).
No hand labels exist for the top views yet, so this measures what can be measured without them:
  person found  = % of frames with >= 1 person box (in every ABOVE test the user is under the drone -> a miss = blind)
  user found    = % of frames where the hybrid (person box + turban on it, flight colour range, top-view head rule) picks someone
  people/frame  = mean number of person boxes (2+ when only the user stood there = false alarms; check the sheet by eye)
Frames: every 0.5 s while an ABOVE test was running (CSV time x video FPS = frame of the clean _raw.mp4).
Use (GPU env, ~10-15 min):  python yolo_compare_above.py [--models yolo11n.pt,yolo11m.pt,yolo26n.pt,yolo26m.pt]
Writes M05_data/results/ladder/yolo_above_compare.md
"""
import argparse
import csv
from pathlib import Path

import cv2
import numpy as np

import m05

ROOT = Path(__file__).resolve().parent.parent
TRK = ROOT / "3_EVIDENCE" / "m06_tracking"
OUT = ROOT / "M05_data" / "results" / "ladder"


def above_times(csv_path, every=0.5):
    ts, last = [], -9
    with open(csv_path, newline="") as f:
        for r in csv.reader(f):
            if len(r) < 3 or r[2] != "1" or "ABOVE" not in r[1].upper():
                continue
            try:
                t = float(r[0])
            except ValueError:
                continue
            if t - last >= every:
                ts.append(t)
                last = t
    return ts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="yolo11n.pt,yolo11m.pt,yolo26n.pt,yolo26m.pt")
    a = ap.parse_args()
    m05.TURBAN_HSV = m05.TURBAN_HSV_FLIGHT
    sessions = []
    for c in sorted(TRK.glob("session_2026120[9]_*.csv")) + sorted(TRK.glob("session_20261210_*.csv")):
        if "SIM" in c.name or not (TRK / f"{c.stem}_raw.mp4").exists():
            continue
        ts = above_times(c)
        if len(ts) >= 20:
            sessions.append((c.stem, ts))
    frames = []                                            # (session, t, image)
    for stem, ts in sessions:
        cap = cv2.VideoCapture(str(TRK / f"{stem}_raw.mp4"))
        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        for t in ts:
            k = int(t * fps)
            if k >= n:
                break
            cap.set(cv2.CAP_PROP_POS_FRAMES, k)
            ok, fr = cap.read()
            if ok:
                frames.append((stem, t, fr))
    print(f"{len(sessions)} flights, {len(frames)} from-above frames")
    res = {}
    for name in a.models.split(","):
        model = m05.load_model(name)
        found = user = boxes_n = 0
        per = {}
        m05.TOP_VIEW = True
        for stem, t, fr in frames:
            people = m05.people_of(model, fr)
            mask = m05.turban_mask(fr)
            u = m05.hybrid_user(mask, people) if people else None
            found += bool(people)
            user += u is not None
            boxes_n += len(people)
            d = per.setdefault(stem[8:], [0, 0, 0])
            d[0] += 1
            d[1] += bool(people)
            d[2] += u is not None
        N = max(1, len(frames))
        res[name] = (100 * found / N, 100 * user / N, boxes_n / N, per)
        print(f"{name}: person found {100 * found / N:.1f} %  user found {100 * user / N:.1f} %  people/frame {boxes_n / N:.2f}")
    names = list(res)
    lines = ["# YOLO11 vs YOLO26 on the real from-above flights (9.12 + 10.12)", "",
             f"{len(sessions)} flights, {len(frames)} frames (every 0.5 s while an ABOVE test ran). No hand labels: the user was "
             "under the drone in every test, so 'person found' = not blind. Flight turban range, top-view head rule.", "",
             "| model | person found | user found (turban) | people per frame |", "|---|---|---|---|"]
    lines += [f"| {m} | {res[m][0]:.1f} % | {res[m][1]:.1f} % | {res[m][2]:.2f} |" for m in names]
    lines += ["", "Per flight - person found % (user found %):", "",
              "| flight | frames | " + " | ".join(names) + " |", "|---|---|" + "---|" * len(names)]
    for stem in res[names[0]][3]:
        n = res[names[0]][3][stem][0]
        lines.append(f"| {stem} | {n} | " + " | ".join(
            f"{100 * res[m][3][stem][1] / n:.0f} ({100 * res[m][3][stem][2] / n:.0f})" for m in names) + " |")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "yolo_above_compare.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("saved", OUT / "yolo_above_compare.md")


if __name__ == "__main__":
    main()
