"""
learn_level_vs_above.py - 11.12 (Dareen: "learn first at level, then from above - or lock from above only?").
Offline test, no flight: learn the user's CLOTHES colours at level (flight 135835, 10.12, 5 views when the turban confirms her),
then score the user vs strangers with that template:
  - LEVEL (same flight 135835, frames with 2+ people)       -> baseline: does the clothes template work at level?
  - FROM ABOVE (flights 123521 + 125027, same day, same clothes) -> does a level-learned template still tell her from strangers?
Who is who: the turban (hybrid pick, flight range) = the user; other YOLO boxes in the same frame (not overlapping her) = strangers.
Result: AUC (1.0 = always higher for her, 0.5 = coin flip) + median scores. Use (GPU env, ~3 min): python learn_level_vs_above.py
Writes M05_data/results/ladder/learn_level_vs_above.md
"""
import csv
from pathlib import Path

import cv2
import numpy as np

import m05
from user_score import body_crop, colour_feat, colour_similarity
from yolo_compare_above import above_times

ROOT = Path(__file__).resolve().parent.parent
TRK = ROOT / "3_EVIDENCE" / "m06_tracking"
OUT = ROOT / "M05_data" / "results" / "ladder"


def auc(pos, neg):
    if not pos or not neg:
        return None
    return float(np.mean([(p > n) + 0.5 * (p == n) for p in pos for n in neg]))


def frames_of(stem, times):
    cap = cv2.VideoCapture(str(TRK / f"{stem}_raw.mp4"))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    for t in times:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps))
        ok, fr = cap.read()
        if ok:
            yield t, fr


def score_set(model, stem, times, tmpl, top):
    m05.TOP_VIEW = top
    her, others = [], []
    for t, fr in frames_of(stem, times):
        people = m05.people_of(model, fr)
        if len(people) < 2:
            continue
        u = m05.hybrid_user(m05.turban_mask(fr), people)
        if u is None:
            continue
        her.append(colour_similarity(tmpl, fr, u))
        others += [colour_similarity(tmpl, fr, b) for b in people if m05.iou(b, u) < 0.1]
    return her, others


def main():
    m05.TURBAN_HSV = m05.TURBAN_HSV_FLIGHT
    model = m05.load_model("yolo11m.pt")
    rows = [r for r in csv.DictReader(open(TRK / "session_20261210_135835.csv"))
            if r["running"] == "1" and r["state"] == "FOLLOWING" and r["x1"] and float(r["turban_score"] or 0) >= 0.5]
    picks = [rows[int(k)] for k in np.linspace(0, min(len(rows) - 1, 300), 5)]   # 5 views, early in the flight
    feats = []
    for r in picks:
        t = float(r["time_s"])
        for _, fr in frames_of("session_20261210_135835", [t]):
            c = body_crop(fr, [float(r[k]) for k in ("x1", "y1", "x2", "y2")])
            if c is not None:
                feats.append(colour_feat(c))
    tmpl = np.mean(feats, 0).astype(np.float32)
    lvl_times = [i * 0.5 for i in range(int(140 / 0.5))]
    res = {"LEVEL (135835, baseline)": score_set(model, "session_20261210_135835", lvl_times, tmpl, False)}
    h, o = [], []
    for s in ("123521", "125027"):
        hh, oo = score_set(model, f"session_20261210_{s}", above_times(TRK / f"session_20261210_{s}.csv"), tmpl, True)
        h += hh
        o += oo
    res["FROM ABOVE, template learned at LEVEL (123521 + 125027)"] = (h, o)
    # 11.12 (Dareen: "can't it learn clothes + shoulders FROM ABOVE?"): template from the first 5 frames of each above flight
    # where she is ALONE under the drone (1 person, turban pick) - like lock under at the test start - then score later frames
    m05.TOP_VIEW = True
    h2, o2, n_views = [], [], 0
    for s in ("123521", "125027"):
        ts = above_times(TRK / f"session_20261210_{s}.csv")
        tf, used = [], 0
        for t, fr in frames_of(f"session_20261210_{s}", ts):
            people = m05.people_of(model, fr)
            if len(people) != 1:
                continue
            u = m05.hybrid_user(m05.turban_mask(fr), people)
            c = body_crop(fr, u) if u is not None else None
            if c is not None:
                tf.append(colour_feat(c))
                used = t
            if len(tf) == 5:
                break
        if len(tf) < 3:
            continue
        n_views += len(tf)
        tm = np.mean(tf, 0).astype(np.float32)
        hh, oo = score_set(model, f"session_20261210_{s}", [t for t in ts if t > used], tm, True)
        h2 += hh
        o2 += oo
    res[f"FROM ABOVE, template learned FROM ABOVE ({n_views} views, alone at the start)"] = (h2, o2)
    lines = ["# Learn at level, use from above? (11.12, offline, no flight)", "",
             f"Clothes template learned at LEVEL from {len(feats)} views of the user (flight 135835, turban-confirmed).", "",
             "| where scored | frames (user / stranger boxes) | median score user | median score strangers | AUC user vs strangers |",
             "|---|---|---|---|---|"]
    for k, (hh, oo) in res.items():
        a = auc(hh, oo)
        lines.append(f"| {k} | {len(hh)} / {len(oo)} | {np.median(hh) if hh else float('nan'):.2f} | "
                     f"{np.median(oo) if oo else float('nan'):.2f} | **{'n/a' if a is None else f'{a:.2f}'}** |")
    lines += ["", "AUC 1.0 = the user always scores higher than any stranger; 0.5 = no better than a coin flip.",
              "User = the turban pick, strangers = other boxes in the same frame (so frames need 2+ people and a turban pick)."]
    print("\n".join(lines))
    (OUT / "learn_level_vs_above.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
