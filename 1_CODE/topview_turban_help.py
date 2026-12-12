"""
topview_turban_help.py - 12.12 (Dareen: "can the turban colour make YOLO find the person?"). OFFLINE ONLY - the flight
code is not changed (the locked tests stay the same).

Same frames, labels and scoring as topview_turban_first.py (606 top-view frames of 9.12, 1.5 s apart, flight order).
Order in every variant: YOLO11m hybrid -> [idea 1] -> [idea 2] -> gated turban patch (today's backup).

  idea 1 WEAK BOX: YOLO also returns low-confidence boxes (conf >= WEAK_CONF instead of 0.25). A weak box is accepted
         only if the hybrid turban rule holds inside it (the turban is the proof) - same one YOLO pass, no extra time.
  idea 2 ZOOM:     around each turban-sized patch, cut a square of ZOOM_SIDE x picture height, run YOLO on that crop
         (YOLO resizes the crop to 640 px, so the person gets ~3x more pixels), map the boxes back, hybrid rule.

Scored: right / wrong / missed / false pick (empty frame), right %, and HOW the user was found
(strong box / weak box / zoom box / bare patch). A body box is better than a bare patch: it gives size and the feet.
Time: ms per frame for the base pass and for the zoom passes (GPU).
Use (GPU env, ~5-8 min):  python topview_turban_help.py      -> M05_data/results/ladder/turban_help.md
"""
import time
from pathlib import Path

import cv2

import m05
from topview_eval import read_gt
from topview_turban_first import TV, OUT, centre, turban_area_in, hit

WEAK_CONF = 0.05
ZOOM_SIDE = 0.5          # crop side = 0.5 x picture height (540 px of 1080) around the patch centre
VARIANTS = [("today: hybrid -> gated patch", False, False),
            ("+ idea 1 (weak box with turban)", True, False),
            ("+ idea 2 (zoom on the turban)", False, True),
            ("+ ideas 1 and 2", True, True)]
TIMES = dict(base=[], zoom=[])


def detect(model, im):
    """one YOLO pass at the low threshold -> (strong boxes, weak boxes)"""
    t0 = time.perf_counter()
    r = model(im, classes=[0], conf=WEAK_CONF, verbose=False)[0]
    TIMES["base"].append(time.perf_counter() - t0)
    xy, cf = r.boxes.xyxy.cpu().numpy().tolist(), r.boxes.conf.cpu().numpy().tolist()
    return [b for b, c in zip(xy, cf) if c >= m05.CONF], [b for b, c in zip(xy, cf) if c < m05.CONF]


def zoom_boxes(model, im):
    """YOLO on a square crop around each turban-sized patch (max 2), boxes mapped back to the full picture"""
    H, W = im.shape[:2]
    s = int(ZOOM_SIDE * H)
    out = []
    t0 = time.perf_counter()
    blobs = m05.merge_patches(m05.turban_blobs(im, min_a=0.0005))
    for b, a in sorted(blobs, key=lambda x: -x[1])[:2]:
        if not 0.0005 <= a <= 0.15:
            continue
        cx, cy = int((b[0] + b[2]) / 2), int((b[1] + b[3]) / 2)
        x0, y0 = min(max(0, cx - s // 2), max(0, W - s)), min(max(0, cy - s // 2), max(0, H - s))
        crop = im[y0:y0 + s, x0:x0 + s]
        r = model(crop, classes=[0], conf=m05.CONF, verbose=False)[0]
        out += [[x1 + x0, y1 + y0, x2 + x0, y2 + y0] for x1, y1, x2, y2 in r.boxes.xyxy.cpu().numpy().tolist()]
    if blobs:
        TIMES["zoom"].append(time.perf_counter() - t0)
    return out


def main():
    m05.TURBAN_HSV, m05.TOP_VIEW = m05.TURBAN_HSV_FLIGHT, True
    model = m05.load_model("yolo11m.pt")
    items = sorted((TV / "labels").glob("*.txt"))
    # one pass over the frames: detections cached, then every variant replayed with its own 'last position'
    frames = []
    for i, p in enumerate(items):
        im = cv2.imread(str(TV / "images" / (p.stem + ".jpg")))
        if im is None:
            continue
        _, fl, ts = p.stem.split("_")
        H, W = im.shape[:2]
        strong, weak = detect(model, im)
        frames.append(dict(im=im, fl=fl, t=int(ts) / 10, gt=read_gt(p, W, H), strong=strong, weak=weak,
                           zoom=zoom_boxes(model, im), mask=m05.turban_mask(im)))
        if i % 100 == 0:
            print(f"{i}/{len(items)}", flush=True)
    n_user = sum(1 for f in frames if f["gt"])
    lines = ["# Can the turban help YOLO find the person from above? (12.12, offline)", "",
             f"{len(frames)} top-view frames of 9.12 ({n_user} with a person), Dareen's labels, YOLO11m, flight colour "
             f"range. Weak box = conf {WEAK_CONF}-{m05.CONF}; zoom crop = {ZOOM_SIDE} x picture height around each patch.",
             "", "| variant | right | wrong | missed | false pick | right % | found by: strong / weak / zoom / patch |",
             "|---|---|---|---|---|---|---|"]
    for name, use_weak, use_zoom in VARIANTS:
        r = dict(right=0, wrong=0, miss=0, false=0)
        how = dict(strong=0, weak=0, zoom=0, patch=0)
        last, flight = None, None
        for f in frames:
            if f["fl"] != flight:
                flight, last = f["fl"], None
            im, t = f["im"], f["t"]
            H, W = im.shape[:2]
            pick, src = m05.hybrid_user(f["mask"], f["strong"]) if f["strong"] else None, "strong"
            if pick is None and use_weak and f["weak"]:
                pick, src = m05.hybrid_user(f["mask"], f["weak"]), "weak"
            if pick is None and use_zoom and f["zoom"]:
                pick, src = m05.hybrid_user(f["mask"], f["zoom"]), "zoom"
            if pick is not None:
                cx, cy = centre(pick, W, H)
                last = m05.tf_update(last, cx, cy, t, turban_area_in(im, pick))
            else:
                pick, _ = m05.turban_first(im, last, t)
                src = "patch"
                if pick is not None:
                    cx, cy = centre(pick, W, H)
                    last = m05.tf_update(last, cx, cy, t)
            if f["gt"]:
                if any(hit(pick, g) for g in f["gt"]):
                    r["right"] += 1
                    how[src] += 1
                elif pick is not None:
                    r["wrong"] += 1
                else:
                    r["miss"] += 1
            elif pick is not None:
                r["false"] += 1
        lines.append(f"| {name} | {r['right']} | {r['wrong']} | {r['miss']} | {r['false']} | "
                     f"**{100 * r['right'] / max(1, n_user):.1f} %** | "
                     f"{how['strong']} / {how['weak']} / {how['zoom']} / {how['patch']} |")
        print(lines[-1], flush=True)
    med = lambda v: 1000 * sorted(v)[len(v) // 2] if v else 0
    lines += ["", f"Time (GPU, median): base YOLO pass {med(TIMES['base']):.0f} ms/frame; zoom passes "
              f"{med(TIMES['zoom']):.0f} ms on frames with a turban patch ({len(TIMES['zoom'])} of {len(frames)}).",
              "", "Right = the pick overlaps her hand-labelled box (same rule as turban_first.md). "
              "A 'false pick' on an empty frame must be checked by eye (turban_first.md found one missed label)."]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "turban_help.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("->", OUT / "turban_help.md")


if __name__ == "__main__":
    main()
