"""turban_colour_ab.py - 9.12 night: FIXED turban colour range vs ADAPTIVE (learned per user + room) in HSV vs in Lab.
Why: Nimer's turban in the classroom (16:51) read hue ~9 / saturation ~130 -> outside the fixed flight range -> no re-lock.
One fixed range does not travel between rooms. Adaptive = (1) a WIDE "red family" gate, (2) a colour histogram of THIS
user's turban learned from the first frames (= "Got you"), (3) a pixel counts only if its colour matches what was learned.
HSV vs Lab: the same gate and the same learning; only the space where colours are compared differs (H-S vs a-b).

Data (identification only - the person boxes are given):
  A = M05 test frames 20.11 (hand labels user/person; clip 154124 left out: no turban there)
  B = 22.11 Med Faculty session 1+2 (hand labels; includes the man in the RED shirt = hard negative)
  C = 9.12 flights (4 rooms, Dareen + Nimer): frames with exactly ONE YOLO person = the user (no stranger labels -> recall only)
Score per box = share of head-area pixels accepted. The threshold of each method is set on the hand-labelled
NEGATIVES of A+B (at most 2 % of non-users accepted), then applied to C unchanged (no tuning on C).
  python turban_colour_ab.py          (GPU env; ~5 min)
"""
import csv
import sys
from pathlib import Path

import cv2
import numpy as np

import m05

REPO = Path(__file__).resolve().parent.parent
FIXED = m05.TURBAN_HSV_FLIGHT
WIDE_GATE = [((0, 70, 35), (15, 255, 255)), ((155, 70, 35), (179, 255, 255))]   # any red/dark-red/orange-red
HEAD = 0.20                     # side view: top 20 % of the box (as in flight); top view: whole box
ENROL_N = 5                     # frames used to learn the user's turban colour (the "Got you" moment)
BP_MIN = 40                     # back-projection value (0-255) for a pixel to count as "the learned colour"


def head_roi(img, b, top):
    x1, y1, x2, y2 = (int(v) for v in b)
    y2h = y2 if top else y1 + max(2, int((y2 - y1) * HEAD))
    return img[max(0, y1):y2h, max(0, x1):x2]


def gain_v(hsv):
    v = hsv[:, :, 2].astype(np.float32)
    g = min(4.0, 110.0 / max(1.0, float(v.mean())))
    hsv[:, :, 2] = np.clip(v * g, 0, 255).astype(np.uint8)
    return hsv


def masks(roi_bgr, frame_hsv_gain):
    """returns hsv (gain applied like the flight code), lab, fixed mask, wide gate mask for the head area"""
    hsv = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2HSV)
    v = hsv[:, :, 2].astype(np.float32)
    hsv[:, :, 2] = np.clip(v * frame_hsv_gain, 0, 255).astype(np.uint8)
    lab = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2LAB)
    fx = np.zeros(hsv.shape[:2], np.uint8)
    for lo, hi in FIXED:
        fx |= cv2.inRange(hsv, np.array(lo), np.array(hi))
    gw = np.zeros(hsv.shape[:2], np.uint8)
    for lo, hi in WIDE_GATE:
        gw |= cv2.inRange(hsv, np.array(lo), np.array(hi))
    return hsv, lab, fx, gw


class Learned:
    def __init__(self):
        self.h_hsv = None
        self.h_lab = None
        self.px_hsv, self.px_lab = [], []

    def add(self, hsv, lab, gate):
        sel = gate > 0
        if sel.sum() >= 10:
            self.px_hsv.append(hsv[sel][:, :2])
            self.px_lab.append(lab[sel][:, 1:])

    def ready(self):
        if not self.px_hsv:
            return False
        ph, pl = np.concatenate(self.px_hsv), np.concatenate(self.px_lab)
        self.h_hsv = cv2.calcHist([ph.reshape(-1, 1, 2)], [0, 1], None, [30, 32], [0, 180, 0, 256])
        self.h_lab = cv2.calcHist([pl.reshape(-1, 1, 2)], [0, 1], None, [32, 32], [0, 256, 0, 256])
        cv2.normalize(self.h_hsv, self.h_hsv, 0, 255, cv2.NORM_MINMAX)
        cv2.normalize(self.h_lab, self.h_lab, 0, 255, cv2.NORM_MINMAX)
        return True

    def score(self, hsv, lab, gate):
        if gate.size == 0:
            return 0.0, 0.0
        bh = cv2.calcBackProject([hsv], [0, 1], self.h_hsv, [0, 180, 0, 256], 1)
        bl = cv2.calcBackProject([lab], [1, 2], self.h_lab, [0, 256, 0, 256], 1)
        g = gate > 0
        return float((g & (bh >= BP_MIN)).mean()), float((g & (bl >= BP_MIN)).mean())


def frame_gain(img):
    b, g, r = cv2.split(img)
    return min(4.0, 110.0 / max(1.0, float(cv2.mean(cv2.max(cv2.max(b, g), r))[0])))


def score_boxes(img, boxes, top, learned):
    """per box: (fixed, adaptive HSV, adaptive Lab, head data). Same rule as the flight hybrid for all three methods:
    share of head pixels accepted, set to 0 unless it is >= CONTRAST x the share in the strips beside the head."""
    gn = frame_gain(img)
    H, W = img.shape[:2]
    out = []
    for b in boxes:
        x1, y1, x2, y2 = (int(v) for v in b)
        y2h = y2 if top else y1 + max(2, int((y2 - y1) * HEAD))
        sw = max(4, (x2 - x1) // 2)
        X1, X2 = max(0, x1 - sw), min(W, x2 + sw)
        ext = img[max(0, y1):y2h, X1:X2]
        if ext.size == 0 or x2 <= x1:
            out.append((0.0, 0.0, 0.0, None))
            continue
        hsv, lab, fx, gw = masks(ext, gn)
        a, bcol = max(0, x1) - X1, max(0, x1) - X1 + (min(W, x2) - max(0, x1))
        inside = np.zeros(fx.shape, bool)
        inside[:, a:bcol] = True
        accepted = [fx > 0]
        if learned.h_hsv is not None:
            bh = cv2.calcBackProject([hsv], [0, 1], learned.h_hsv, [0, 180, 0, 256], 1)
            bl = cv2.calcBackProject([lab], [1, 2], learned.h_lab, [0, 256, 0, 256], 1)
            accepted += [(gw > 0) & (bh >= BP_MIN), (gw > 0) & (bl >= BP_MIN)]
        else:
            accepted += [np.zeros(fx.shape, bool)] * 2
        sc = []
        for acc in accepted:
            f_in = float(acc[inside].mean()) if inside.any() else 0.0
            f_side = float(acc[~inside].mean()) if (~inside).any() else 0.0
            sc.append(f_in if f_in >= m05.CONTRAST * f_side else 0.0)
        head_only = (hsv[:, a:bcol], lab[:, a:bcol], gw[:, a:bcol])
        out.append((sc[0], sc[1], sc[2], head_only))
    return out


def yolo_labels(path, W, H):
    res = []
    if path.exists():
        for line in path.read_text().split("\n"):
            p = line.split()
            if len(p) == 5:
                c, x, y, w, h = int(p[0]), *map(float, p[1:])
                res.append((c, [(x - w / 2) * W, (y - h / 2) * H, (x + w / 2) * W, (y + h / 2) * H]))
    return res


def labelled_sets():
    """yields (set, clip, image path, label path) in clip/time order"""
    a_img, a_lab = REPO / "M05_data" / "frames", REPO / "M05_data" / "labels"
    for p in sorted(a_img.glob("*.jpg")):
        if not p.name.startswith("154124"):
            yield "A", p.name.split("_")[0], p, a_lab / (p.stem + ".txt")
    t = REPO / "M05_data" / "test_22.11"
    imgs = sorted(list((t / "to_label_Dareen" / "1_images").glob("*.jpg")) + list((t / "to_label_Nimer" / "1_images").glob("*.jpg")))
    for p in imgs:
        yield "B", p.name.split("_")[0], p, t / "labels" / (p.stem + ".txt")


def auc(pos, neg):
    if not pos or not neg:
        return float("nan")
    pos, neg = np.array(pos), np.array(neg)
    return float(((pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()) / (len(pos) * len(neg)))


def main():
    names = ["fixed range", "adaptive HSV", "adaptive Lab"]
    # ---------- A + B: hand labels
    pos, neg = [[], [], []], [[], [], []]
    learned, clip_now, enrol_left = None, None, 0
    for st, clip, ip, lp in labelled_sets():
        img = cv2.imread(str(ip))
        H, W = img.shape[:2]
        labs = yolo_labels(lp, W, H)
        if clip != clip_now:
            clip_now, learned, enrol_left = clip, Learned(), ENROL_N
        boxes = [b for _, b in labs]
        sc = score_boxes(img, boxes, False, learned)
        users = [k for k, (c, _) in enumerate(labs) if c == 0]
        if enrol_left > 0 and len(users) == 1:           # "Got you": learn the user's turban from his head area
            _, _, _, (hsv, lab, gw) = sc[users[0]]
            learned.add(hsv, lab, gw)
            enrol_left -= 1
            if enrol_left == 0:
                learned.ready()
            continue                                    # enrol frames are not scored
        if learned.h_hsv is None:
            continue
        for k, (c, _) in enumerate(labs):
            for m in range(3):
                (pos if c == 0 else neg)[m].append(sc[k][m])
    print(f"A+B hand labels: users {len(pos[0])}, non-users {len(neg[0])}")
    thr = [m05.MIN_HEAD_FRACTION] * 3                   # the flight rule (3 % of the head), the same for all three
    for m in range(3):
        rec = 100 * np.mean(np.array(pos[m]) >= thr[m])
        fpr = 100 * np.mean(np.array(neg[m]) >= thr[m])
        print(f"  {names[m]:13s} AUC {auc(pos[m], neg[m]):.3f} | rule >= 3 % of head + contrast -> users recognised {rec:5.1f} %, non-users accepted {fpr:4.1f} %")
    # ---------- C: 9.12 flights, single-person frames
    from ultralytics import YOLO
    model = YOLO(str(Path(__file__).resolve().parent / "yolo11m.pt"))
    ev = REPO / "3_EVIDENCE" / "m06_tracking"
    flights = {"121651": "Dareen above, hall 1", "135640": "Dareen above, hall 1", "152231": "Dareen above, hall 1 low",
               "140930": "Dareen level, backlit", "145307": "Dareen level, window behind", "150734": "Dareen level, 3 m",
               "163105": "Nimer above, classroom", "164524": "Nimer above, classroom high", "165129": "Nimer level, classroom"}
    print("\n9.12 flights (one person in the picture = the user), share of frames where he/she is recognised:")
    print(f"  {'flight':8s} {'room':28s} {'n':>4s} " + " ".join(f"{n:>13s}" for n in names))
    tot = [[], [], []]
    for s, room in flights.items():
        rows = [x for x in csv.DictReader(open(ev / f"session_20261209_{s}.csv")) if x["state"]]
        v = cv2.VideoCapture(str(ev / f"session_20261209_{s}_raw.mp4"))
        top = "above" in room
        learned, enrol_left, res = Learned(), ENROL_N, [[], [], []]
        t, t_end = float(rows[0]["time_s"]), float(rows[-1]["time_s"])
        while t <= t_end:
            v.set(cv2.CAP_PROP_POS_FRAMES, int(t * 25))
            ok, img = v.read()
            if not ok:
                break
            r = model.predict(img, classes=[0], conf=0.10 if top else 0.25, verbose=False)[0]
            boxes = [list(map(float, b)) for b in r.boxes.xyxy.cpu().numpy()]
            row = min(rows, key=lambda q: abs(float(q["time_s"]) - t))
            if len(boxes) == 1:
                sc = score_boxes(img, boxes, top and row["step"].endswith("ABOVE"), learned)
                if enrol_left > 0:
                    _, _, _, (hsv, lab, gw) = sc[0]
                    learned.add(hsv, lab, gw)
                    enrol_left -= 1
                    if enrol_left == 0:
                        learned.ready()
                elif learned.h_hsv is not None and row["running"] == "1":
                    for m in range(3):
                        res[m].append(sc[0][m] >= thr[m])
            t += 1.0
        line = " ".join(f"{100 * np.mean(res[m]) if res[m] else float('nan'):12.1f}%" for m in range(3))
        print(f"  {s:8s} {room:28s} {len(res[0]):4d} {line}", flush=True)
        for m in range(3):
            tot[m] += res[m]
    print(f"  {'ALL':8s} {'':28s} {len(tot[0]):4d} " + " ".join(f"{100 * np.mean(tot[m]):12.1f}%" for m in range(3)))


if __name__ == "__main__":
    sys.exit(main())
