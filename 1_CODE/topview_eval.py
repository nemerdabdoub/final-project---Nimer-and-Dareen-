"""
topview_eval.py - 11.12: OUR OUTPUT vs DAREEN'S HAND LABELS on the top-view frames (3_EVIDENCE/topview_train).
For every labelled frame and every model: YOLO finds people, the turban (flight range, top-view head rule) picks the user.
  right       = picked box overlaps her user box (IoU >= 0.3)
  wrong       = picked a box that is NOT her user (wrong person / a thing)
  missed      = she is in the picture (labelled) but nothing was picked
     - of which YOLO blind  = no YOLO box on her at all (detector problem)
     - of which turban miss = YOLO had her box but the turban check did not pick it (colour problem)
  false pick  = nobody labelled in the frame, but something was picked
Also saves a picture sheet of the failures (green = her label, red = our pick) for looking.
Use (GPU env, ~3 min):  python topview_eval.py [--models yolo11m.pt,yolo26m.pt,yolo11n.pt,yolo26n.pt]
"""
import argparse
from pathlib import Path

import cv2
import numpy as np

import m05

ROOT = Path(__file__).resolve().parent.parent
TV = ROOT / "3_EVIDENCE" / "topview_train"
OUT = ROOT / "M05_data" / "results" / "ladder"


def read_gt(p, W, H):
    out = []
    for l in open(p):
        s = l.split()
        if len(s) == 5 and s[0] == "0":
            cx, cy, w, h = (float(v) for v in s[1:])
            out.append([(cx - w / 2) * W, (cy - h / 2) * H, (cx + w / 2) * W, (cy + h / 2) * H])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="yolo11m.pt,yolo26m.pt,yolo11n.pt,yolo26n.pt")
    a = ap.parse_args()
    m05.TURBAN_HSV, m05.TOP_VIEW = m05.TURBAN_HSV_FLIGHT, True
    items = sorted((TV / "labels").glob("*.txt"))
    imgs = [(p, cv2.imread(str(TV / "images" / (p.stem + ".jpg")))) for p in items]
    imgs = [(p, im) for p, im in imgs if im is not None]
    lines = ["# Our output vs Dareen's hand labels - top view (9.12 frames)", "",
             f"{len(imgs)} labelled frames ({sum(1 for p, im in imgs if read_gt(p, 1, 1))} with the user in the picture). "
             "Flight turban range, top-view head rule.", "",
             "| model | right | wrong | missed (YOLO blind / turban miss) | false pick | right when she is in the picture |",
             "|---|---|---|---|---|---|"]
    for name in a.models.split(","):
        model = m05.load_model(name)
        r = dict(right=0, wrong=0, blind=0, turban=0, false=0, n_user=0)
        fails = []
        for p, im in imgs:
            H, W = im.shape[:2]
            gt = read_gt(p, W, H)
            people = m05.people_of(model, im)
            pick = m05.hybrid_user(m05.turban_mask(im), people) if people else None
            if gt:
                r["n_user"] += 1
                g = gt[0]
                if pick is not None and m05.iou(pick, g) >= 0.3:
                    r["right"] += 1
                    continue
                if pick is not None:
                    r["wrong"] += 1
                    kind = "WRONG"
                elif any(m05.iou(b, g) >= 0.3 for b in people):
                    r["turban"] += 1
                    kind = "TURBAN MISS"
                else:
                    r["blind"] += 1
                    kind = "YOLO BLIND"
            elif pick is not None:
                r["false"] += 1
                kind = "FALSE PICK"
            else:
                continue
            if name == a.models.split(",")[0] and len(fails) < 24:
                v = im.copy()
                for b in gt:
                    cv2.rectangle(v, tuple(int(x) for x in b[:2]), tuple(int(x) for x in b[2:]), (0, 220, 0), 4)
                for b in people:
                    cv2.rectangle(v, tuple(int(x) for x in b[:2]), tuple(int(x) for x in b[2:]), (255, 160, 0), 2)
                if pick is not None:
                    cv2.rectangle(v, tuple(int(x) for x in pick[:2]), tuple(int(x) for x in pick[2:]), (0, 0, 255), 4)
                v = cv2.resize(v, (384, 216))
                cv2.putText(v, kind, (6, 26), 0, 0.8, (0, 0, 255), 2)
                cv2.putText(v, p.stem[4:], (6, 208), 0, 0.5, (255, 255, 255), 1)
                fails.append(v)
        nu = max(1, r["n_user"])
        miss = r["blind"] + r["turban"]
        lines.append(f"| {name} | {r['right']} | {r['wrong']} | {miss} ({r['blind']} / {r['turban']}) | {r['false']} | "
                     f"**{100 * r['right'] / nu:.1f} %** |")
        print(lines[-1], flush=True)
        if fails:
            while len(fails) % 4:
                fails.append(np.zeros_like(fails[0]))
            cv2.imwrite(str(OUT / "topview_failures.jpg"), np.vstack([np.hstack(fails[k:k + 4]) for k in range(0, len(fails), 4)]))
    lines += ["", "Sheet of failures (first model): `topview_failures.jpg` - green = her label, blue = YOLO boxes, red = our pick."]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "topview_eval.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
