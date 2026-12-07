"""
turban_light_test.py - Project 3760 (7.12): lamps make the turban look orange-red. Is "image processing" better than
a wider colour range?

Same 403 hand-labelled frames as the final M05 table. YOLO finds people, every box gets the user score (turban on the
head, user_score.py), computed with 6 different ways of finding the turban colour:
  old        fixed range from M05 (hue 165-179)
  indoor8    the flight range since 7.12 (+ hue 0-8, S >= 190)                       = "wider hue"
  wb_old     gray-world white balance on the picture first, then the old range       = "remove the lamp colour"
  wb_indoor8 white balance, then indoor8
  clahe8     local contrast boost (CLAHE on brightness), then indoor8                = "contrast"
  learned    turban colour learned from the user's head in the first 5 frames of each clip (like pressing E at
             take-off), narrow range around it; those 5 frames are not scored
Score: AUC user boxes vs other boxes (1 = perfect, 0.5 = coin), share of user boxes >= 0.5, share of others >= 0.5.

  python turban_light_test.py [yolo11m.pt]
Output: M05_data/results/turban_light_07.12/summary.md
"""
import sys
from pathlib import Path

import cv2
import numpy as np

import m05
from m05 import iou
from m05_userpick_allvideos import framesets, user_box, load_detector
from m05_user_score_hist import auc
from user_score import user_score

OUT = Path(__file__).resolve().parent.parent / "M05_data" / "results" / "turban_light_07.12"
LEARN_N = 5


def gray_world(bgr):
    m = bgr.reshape(-1, 3).mean(0) + 1e-6
    return np.clip(bgr * (m.mean() / m), 0, 255).astype(np.uint8)


def clahe_v(bgr):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    hsv[:, :, 2] = cv2.createCLAHE(2.0, (8, 8)).apply(hsv[:, :, 2])
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def mask_with(bgr, ranges):
    old = m05.TURBAN_HSV
    m05.TURBAN_HSV = ranges
    try:
        return m05.turban_mask(bgr)
    finally:
        m05.TURBAN_HSV = old


def learn_range(samples):
    """samples: list of (img, user box) -> HSV ranges around the turban pixels on the head (or None)"""
    px = []
    for img, b in samples:
        x1, y1, x2, y2 = [int(v) for v in b]
        hy = y1 + max(1, int((y2 - y1) * m05.HEAD_PART))
        head = img[max(0, y1):hy, max(0, x1):x2]
        if not head.size:
            continue
        m = mask_with(head, m05.TURBAN_HSV_FLIGHT) > 0           # seed: pixels the wide range already calls turban
        if m.sum() < 10:
            continue
        hsv = cv2.cvtColor(head, cv2.COLOR_BGR2HSV)[m]
        px.append(hsv)
    if not px:
        return None
    hsv = np.concatenate(px).astype(np.float32)
    h = np.where(hsv[:, 0] < 90, hsv[:, 0] + 180, hsv[:, 0])    # red wraps around 0/180
    hlo, hhi = np.percentile(h, 5) - 4, np.percentile(h, 95) + 4
    slo = max(60, np.percentile(hsv[:, 1], 5) - 30)
    vlo = max(30, np.percentile(hsv[:, 2], 5) - 30)
    out = []
    for a, b in ((hlo, min(hhi, 179)), (max(hlo, 180) - 180, hhi - 180)):
        if b >= a and b >= 0 and a <= 179:
            out.append(((int(max(a, 0)), int(slo), int(vlo)), (int(min(b, 179)), 255, 255)))
    return out or None


def main():
    det = sys.argv[1] if len(sys.argv) > 1 else "yolo11m.pt"
    model = load_detector(det)
    ways = ["old", "indoor8", "wb_old", "wb_indoor8", "clahe8", "learned"]
    res = {w: ([], []) for w in ways}
    learned_ranges = {}
    for s, items in framesets().items():
        by_clip = {}
        for it in items:
            by_clip.setdefault(Path(it[0]).name[:6], []).append(it)
        for clip, its in by_clip.items():
            seen, rng = [], None
            for it in its:
                img = cv2.imread(str(it[0]))
                u = user_box(it, img)
                if rng is None and len(seen) < LEARN_N:          # learning phase (like E at take-off)
                    if u is not None:
                        seen.append((img, u))
                        if len(seen) == LEARN_N:
                            rng = learn_range(seen) or m05.TURBAN_HSV_FLIGHT
                            learned_ranges[clip] = rng
                    continue
                people = m05.people_of(model, img)
                if not people:
                    continue
                wb = gray_world(img)
                masks = {"old": mask_with(img, m05.TURBAN_HSV), "indoor8": mask_with(img, m05.TURBAN_HSV_FLIGHT),
                         "wb_old": mask_with(wb, m05.TURBAN_HSV), "wb_indoor8": mask_with(wb, m05.TURBAN_HSV_FLIGHT),
                         "clahe8": mask_with(clahe_v(img), m05.TURBAN_HSV_FLIGHT),
                         "learned": mask_with(img, rng or m05.TURBAN_HSV_FLIGHT)}
                for b in people:
                    is_user = u is not None and iou(b, u) >= m05.IOU_MATCH
                    for w in ways:
                        res[w][0 if is_user else 1].append(user_score(masks[w], b))
            print(f"{s} {clip}: {len(its)} frames, learned {learned_ranges.get(clip)}", flush=True)

    OUT.mkdir(parents=True, exist_ok=True)
    nu, no = len(res["old"][0]), len(res["old"][1])
    lines = ["# Turban colour under lamps: image processing vs wider hue (7.12)", "",
             f"Measured on the 403 hand-labelled frames (M05 + 22.11 sessions 1-2), detector {det}; "
             f"{nu} user boxes, {no} other-person boxes (first {LEARN_N} user frames of each clip used only for "
             "'learned' and not scored, for every way, so all rows use the same boxes).", "",
             "| way | AUC user vs others | users with score >= 0.5 | others with score >= 0.5 (danger) |",
             "|---|---|---|---|"]
    for w in ways:
        pu, po = np.array(res[w][0]), np.array(res[w][1])
        lines.append(f"| {w} | {auc(pu, po):.3f} | {100 * (pu >= 0.5).mean():.1f}% | "
                     f"{100 * (po >= 0.5).mean():.1f}% ({int((po >= 0.5).sum())}) |")
    lines += ["", "Learned ranges per clip (H, S, V low/high):", ""]
    lines += [f"- {c}: {r}" for c, r in learned_ranges.items()]
    (OUT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
