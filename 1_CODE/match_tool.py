"""
match_tool.py - 11.12 (Dareen): confirm which FLIGHT each side video (WhatsApp "Me 2") belongs to.
Top row  = 10 frames of the side video (phone).
Below    = the candidate flights (1-4): 4 frames each from the DRONE's own video, with start time and length.
Keys:  1 2 3 4 = this flight     0 = none of these     U = unsure     V = play the side video fast (any key stops)
       B = back     Q / Esc = save + quit (continues where you stopped next time)
Saves after every key to 3_EVIDENCE/2026-12-10/whatsapp_side/MATCH_confirmed.csv.   Use:  python match_tool.py
"""
import csv
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
WA = ROOT / "3_EVIDENCE" / "2026-12-10" / "whatsapp_side"
TRK = ROOT / "3_EVIDENCE" / "m06_tracking"
OUT = WA / "MATCH_confirmed.csv"

CAND = {  # side video -> candidate flights (my guesses, best first); "a+b" = two flights back to back
    "0051": ["20261209_133608", "20261209_140847", "20261209_140930"],
    "0009": ["20261209_145307", "20261209_150734", "20261209_151846"],
    "0015": ["20261209_150734", "20261209_145307", "20261209_151846"],
    "0022": ["20261209_151846", "20261209_152231", "20261209_150734"],
    "0023": ["20261209_152231", "20261209_151846"],
    "0049": ["20261209_145307", "20261209_150734"],
    "0050": ["20261209_145307", "20261209_150734", "20261209_151846", "20261209_152231"],
    "0052": ["20261209_161852", "20261209_162613", "20261209_162814"],
    "0053": ["20261209_164148", "20261209_162613", "20261209_162814"],
    "0054": ["20261209_162613", "20261209_162814", "20261209_163105"],
    "0055": ["20261210_122804", "20261210_122705", "20261210_131340"],
    "0056": ["20261209_163105", "20261209_164524", "20261209_165129"],
    "0057": ["20261210_132857", "20261210_125027", "20261210_135347"],
    "0058": ["20261210_135347", "20261210_153237", "20261210_151217"],
    "0059": ["20261210_123521", "20261210_125027"],
    "0060": ["20261210_122705", "20261210_135328", "20261210_122804"],
    "0061": ["20261210_122705", "20261210_135328", "20261210_122804"],
    "0063": ["20261210_125027", "20261210_131340", "20261210_132857"],
    "0064": ["20261210_135347", "20261210_135835", "20261210_153237"],
    "0047": ["20261210_144859", "20261210_145200", "20261210_151217"],
    "0048": ["20261210_151217", "20261210_145200"],
    "0065": ["20261210_144859", "20261210_145200", "20261210_151217"],
}
W = 1560


def strip_side(path):
    cap = cv2.VideoCapture(str(path))
    n, fps = int(cap.get(7)), cap.get(5) or 30
    tiles = []
    for k in np.linspace(0, max(0, n - 2), 10).astype(int):
        cap.set(1, int(k))
        ok, im = cap.read()
        im = cv2.resize(im, (128, 228)) if ok else np.zeros((228, 128, 3), np.uint8)
        cv2.putText(im, f"{k / fps:.0f}s", (3, 220), 0, 0.45, (0, 255, 255), 1)
        tiles.append(im)
    row = np.hstack(tiles)
    lab = np.zeros((228, W - row.shape[1], 3), np.uint8)
    cv2.putText(lab, f"SIDE {path.stem[-4:]}", (8, 60), 0, 0.9, (255, 255, 255), 2)
    cv2.putText(lab, f"{n / fps:.0f} s", (8, 100), 0, 0.8, (0, 255, 255), 2)
    return np.hstack([lab, row]), n / fps


def strip_flight(stem, k):
    v = TRK / f"session_{stem}_raw.mp4"
    cap = cv2.VideoCapture(str(v))
    n, fps = int(cap.get(7)), cap.get(5) or 25
    tiles = []
    for fr in (0.05, 0.35, 0.65, 0.95):
        cap.set(1, int(n * fr))
        ok, im = cap.read()
        tiles.append(cv2.resize(im, (300, 169)) if ok else np.zeros((169, 300, 3), np.uint8))
    row = np.hstack(tiles)
    lab = np.zeros((169, W - row.shape[1], 3), np.uint8)
    d, t = stem.split("_")
    cv2.putText(lab, f"{k}", (10, 70), 0, 2.0, (0, 255, 255), 3)
    cv2.putText(lab, f"{d[6:8]}.{d[4:6]} {t[:2]}:{t[2:4]}", (70, 60), 0, 0.8, (255, 255, 255), 2)
    cv2.putText(lab, f"{n / fps:.0f} s flight", (70, 100), 0, 0.7, (200, 200, 200), 2)
    return np.hstack([lab, row])


def play(path):
    cap = cv2.VideoCapture(str(path))
    while True:
        for _ in range(4):
            ok, im = cap.read()
        if not ok:
            break
        cv2.imshow("match", cv2.resize(im, (450, 800)))
        if cv2.waitKey(8) != -1:
            break


def main():
    vids = [v for v in CAND if (WA / f"VID-20261209-WA{v}.mp4").exists() or (WA / f"VID-20261210-WA{v}.mp4").exists()]
    marks = {}
    if OUT.exists():
        for r in csv.DictReader(open(OUT)):
            marks[r["video"]] = r["flight"]
    i = next((k for k, v in enumerate(vids) if v not in marks), 0)
    cache = {}

    def save():
        with open(OUT, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["video", "flight"])
            for v in vids:
                if v in marks:
                    w.writerow([v, marks[v]])

    cv2.namedWindow("match", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("match", 1560, 950)
    while True:
        v = vids[i]
        path = next(WA.glob(f"VID-*-WA{v}.mp4"))
        if v not in cache:
            top, _ = strip_side(path)
            rows = [top] + [strip_flight(s, k + 1) for k, s in enumerate(CAND[v])]
            cache[v] = np.vstack(rows)
        img = cache[v].copy()
        bar = np.zeros((70, W, 3), np.uint8)
        cv2.putText(bar, f"video {i + 1}/{len(vids)}   your answer: {marks.get(v, '-')}   done {len(marks)}/{len(vids)}",
                    (10, 28), 0, 0.8, (0, 255, 0), 2)
        cv2.putText(bar, "1-4 = this flight   0 = none   U = unsure   V = play side video   B = back   Q = save+quit",
                    (10, 60), 0, 0.65, (255, 255, 255), 1)
        cv2.imshow("match", np.vstack([bar, img]))
        k = cv2.waitKeyEx(0)
        if k in (ord("q"), ord("Q"), 27) or cv2.getWindowProperty("match", cv2.WND_PROP_VISIBLE) < 1:
            break
        if k in (ord("v"), ord("V")):
            play(path)
            continue
        if k in (ord("b"), ord("B")):
            i = max(0, i - 1)
            continue
        ans = None
        if ord("1") <= k <= ord(str(len(CAND[v]))):
            ans = CAND[v][k - ord("1")]
        elif k == ord("0"):
            ans = "none"
        elif k in (ord("u"), ord("U")):
            ans = "unsure"
        if ans is None:
            continue
        marks[v] = ans
        save()
        if len(marks) == len(vids) and i == len(vids) - 1:
            break
        i = min(len(vids) - 1, i + 1)
    save()
    cv2.destroyAllWindows()
    print(f"saved {len(marks)}/{len(vids)} answers to {OUT}")


if __name__ == "__main__":
    main()
