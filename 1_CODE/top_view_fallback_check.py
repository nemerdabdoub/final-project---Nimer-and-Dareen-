"""9.12: from straight above YOLO often finds NO person, so the turban search has nothing to look in.
Offline test of two fixes on the real top-view flight videos (camera at -90):
  A  now:           YOLO11m conf 0.25 -> turban in the whole person box (m05.TOP_VIEW)
  B  lower conf:    the same with YOLO conf 0.10
  C  colour backup: A, and if A finds nobody -> the biggest head-sized turban blob in the WHOLE picture becomes the user
  D  B + C
Truth (9.12 clip): Dareen stood still under the drone the whole stand, so a pick is right if it is near her spot
(median of the A picks); a far pick = wrong person/thing. False-pick test: the same frames with her spot painted grey
(nobody there any more) -> every pick is false. 8.12 clip (Nimer moving, turban off part of the time, strangers):
picks are counted and a contact sheet is saved for checking by eye.
Run: python top_view_fallback_check.py   (GPU env; ~3-5 min)"""
import sys
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO

import m05

EV = Path(__file__).resolve().parent.parent / "3_EVIDENCE"
OUT = EV / "m06_tracking" / "top_view_fallback_09.12"
CLIPS = [("9.12 stand (Dareen still)", EV / "m06_tracking/session_20261209_102721_raw.mp4", 71.4, 123.9, 123.9),
         ("8.12 above (Nimer moving)", EV / "m06_tracking/session_20261208_134704_raw.mp4", 52.2, 112.2, None)]
STEP = 3                                        # every 3rd frame
BLOB_MIN, BLOB_MAX = 150, 6000                  # head-sized turban blob from ~3 m in a 1080x608 picture (pixels)
FILL_MIN = 0.30                                 # blob fills >= 30 % of its own box (a head, not a long red stripe)
NEAR = 120                                      # a pick within 120 px of her spot = her


def blob_user(mask, W, H):
    """the biggest head-sized, compact turban blob -> a box around it (head + shoulders), or None"""
    n, _, st, cent = cv2.connectedComponentsWithStats(mask)
    best, area = None, 0
    for i in range(1, n):
        a, w, h = st[i, cv2.CC_STAT_AREA], st[i, cv2.CC_STAT_WIDTH], st[i, cv2.CC_STAT_HEIGHT]
        if BLOB_MIN <= a <= BLOB_MAX and a / float(w * h) >= FILL_MIN and 0.4 <= w / float(h) <= 2.5 and a > area:
            cx, cy = cent[i]
            r = 1.5 * max(w, h)
            best, area = [int(max(0, cx - r)), int(max(0, cy - r)), int(min(W, cx + r)), int(min(H, cy + r))], a
    return best


def centre(b):
    return ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)


def run_clip(model, label, path, t0, t1, dur, grey_spot=None):
    v = cv2.VideoCapture(str(path))
    n = int(v.get(cv2.CAP_PROP_FRAME_COUNT))
    dur = dur or n / v.get(cv2.CAP_PROP_FPS)
    f0, f1 = int(n * t0 / dur), int(n * t1 / dur)
    rows, sheet = [], []
    v.set(cv2.CAP_PROP_POS_FRAMES, f0)
    for k in range(f0, f1):
        ok, fr = v.read()
        if not ok:
            break
        if (k - f0) % STEP:
            continue
        H, W = fr.shape[:2]
        if grey_spot is not None:
            x, y = grey_spot
            cv2.rectangle(fr, (int(x - 170), int(y - 170)), (int(x + 170), int(y + 170)), (128, 128, 128), -1)
        mask = m05.turban_mask(fr)
        res = {}
        for name, conf in (("A", 0.25), ("B", 0.10)):
            r = model(fr, classes=[0], conf=conf, verbose=False)[0]
            res[name] = m05.hybrid_user(mask, r.boxes.xyxy.cpu().numpy().tolist())
            res[name + "_people"] = len(r.boxes)
        bl = blob_user(mask, W, H)
        res["C"] = res["A"] or bl
        res["D"] = res["B"] or bl
        res["C_from_blob"] = res["A"] is None and bl is not None
        rows.append(res)
        if res["C_from_blob"] and len(sheet) < 16 and len(rows) % 4 == 0:
            s = fr.copy()
            cv2.rectangle(s, tuple(bl[:2]), tuple(bl[2:]), (0, 255, 255), 3)
            sheet.append(cv2.resize(s, (360, 203)))
    return rows, sheet


def summary(rows, spot=None):
    out = {}
    for m in "ABCD":
        picks = [r[m] for r in rows if r[m] is not None]
        line = {"found %": round(100 * len(picks) / len(rows), 1)}
        if spot is not None:
            far = [p for p in picks if np.hypot(centre(p)[0] - spot[0], centre(p)[1] - spot[1]) > NEAR]
            line["wrong picks"] = len(far)
        out[m] = line
    out["frames"] = len(rows)
    out["person seen (conf .25 / .10) %"] = (round(100 * np.mean([r["A_people"] > 0 for r in rows]), 1),
                                            round(100 * np.mean([r["B_people"] > 0 for r in rows]), 1))
    return out


def main():
    m05.TURBAN_HSV = m05.TURBAN_HSV_FLIGHT
    m05.TOP_VIEW = True
    OUT.mkdir(parents=True, exist_ok=True)
    model = YOLO("yolo11m.pt")
    lines = ["# Top-view fallback check (9.12)", "",
             "A = now (YOLO .25 + turban in box) · B = YOLO .10 · C = A + turban blob in the whole picture · D = B + blob", ""]
    label, path, t0, t1, dur = CLIPS[0]
    rows, sheet = run_clip(model, label, path, t0, t1, dur)
    a_picks = [centre(r["A"]) for r in rows if r["A"] is not None]
    spot = tuple(np.median(np.array(a_picks), axis=0)) if a_picks else (540, 304)
    lines += [f"## {label}: her spot (median of A picks) = ({spot[0]:.0f}, {spot[1]:.0f})", "", str(summary(rows, spot)), ""]
    rows_g, _ = run_clip(model, label, path, t0, t1, dur, grey_spot=spot)
    lines += ["## same frames, her spot painted grey (nobody there): every pick is FALSE", "", str(summary(rows_g)), ""]
    label, path, t0, t1, dur = CLIPS[1]
    rows8, sheet8 = run_clip(model, label, path, t0, t1, dur)
    lines += [f"## {label} (no truth: check the sheet by eye)", "", str(summary(rows8)), ""]
    for name, sh in (("sheet_9.12_blob_picks.jpg", sheet), ("sheet_8.12_blob_picks.jpg", sheet8)):
        if sh:
            while len(sh) % 4:
                sh.append(np.zeros_like(sh[0]))
            cv2.imwrite(str(OUT / name), np.vstack([np.hstack(sh[i:i + 4]) for i in range(0, len(sh), 4)]))
    (OUT / "result.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
