"""
review_tool.py - 11.12 (Dareen): check every frame where "turban first" steered while YOLO was blind.
Shows one frame at a time (red box = where the drone steered). Keys:
   SPACE / Enter / ->   OK (red box is on the user's head)  -> next
   F                    WRONG (red box on someone else / a thing) -> next
   U                    UNSURE -> next
   B / <-               back one
   Q / Esc              save + quit (start again later: it continues where you stopped)
Saves after EVERY key to 3_EVIDENCE/turban_first_check/review.csv. At the end prints: OK / wrong / unsure + 95 % range.
Use:  python review_tool.py
"""
import csv
import math
from pathlib import Path

import cv2
import numpy as np

D = Path(__file__).resolve().parent.parent / "3_EVIDENCE" / "turban_first_check"
OUT = D / "review.csv"


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 1.0
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, c - h), min(1.0, c + h)


def main():
    frames = sorted((D / "frames").glob("*.jpg"))
    if not frames:
        raise SystemExit(f"No frames in {D / 'frames'}")
    info = {}
    if (D / "index.csv").exists():
        for r in csv.DictReader(open(D / "index.csv")):
            info[int(r["num"])] = r
    marks = {}
    if OUT.exists():
        for r in csv.DictReader(open(OUT)):
            marks[int(r["num"])] = r["mark"]
    i = next((k for k, f in enumerate(frames) if int(f.stem) not in marks), len(frames) - 1)

    def save():
        with open(OUT, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["num", "flight", "time_s", "mark"])
            for n in sorted(marks):
                r = info.get(n, {})
                w.writerow([n, r.get("flight", ""), r.get("time_s", ""), marks[n]])

    cv2.namedWindow("review", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("review", 1280, 800)
    while True:
        n = int(frames[i].stem)
        im = cv2.imread(str(frames[i]))
        H, W = im.shape[:2]
        bar = np.zeros((90, W, 3), np.uint8)
        done = len(marks)
        bad = sum(1 for m in marks.values() if m == "wrong")
        m = marks.get(n, "-")
        col = {"ok": (0, 200, 0), "wrong": (0, 0, 255), "unsure": (0, 200, 255)}.get(m, (200, 200, 200))
        r = info.get(n, {})
        cv2.putText(bar, f"#{n} / {len(frames)}   flight {r.get('flight', '?')}  t={r.get('time_s', '?')} s   this: {m.upper()}",
                    (10, 35), 0, 1.0, col, 2)
        cv2.putText(bar, f"done {done}/{len(frames)}  wrong {bad}     SPACE=OK  F=WRONG  U=unsure  B=back  Q=save+quit",
                    (10, 75), 0, 0.8, (255, 255, 255), 2)
        cv2.imshow("review", np.vstack([bar, im]))
        k = cv2.waitKeyEx(0)
        if k in (ord("q"), ord("Q"), 27) or cv2.getWindowProperty("review", cv2.WND_PROP_VISIBLE) < 1:
            break
        if k in (ord("b"), ord("B"), 2424832):
            i = max(0, i - 1)
            continue
        mark = {ord(" "): "ok", 13: "ok", 2555904: "ok", ord("f"): "wrong", ord("F"): "wrong",
                ord("u"): "unsure", ord("U"): "unsure"}.get(k)
        if mark is None:
            continue
        marks[n] = mark
        save()
        if i == len(frames) - 1 and len(marks) == len(frames):
            break
        i = min(len(frames) - 1, i + 1)
    save()
    cv2.destroyAllWindows()
    ok = sum(1 for v in marks.values() if v == "ok")
    bad = sum(1 for v in marks.values() if v == "wrong")
    uns = sum(1 for v in marks.values() if v == "unsure")
    n = ok + bad
    lo, hi = wilson(bad, n)
    print(f"reviewed {len(marks)}/{len(frames)}: OK {ok}, WRONG {bad}, unsure {uns}")
    if n:
        print(f"wrong rate {100 * bad / n:.1f} %  (95 % range {100 * lo:.1f}-{100 * hi:.1f} %)")
    if bad:
        print("wrong numbers:", ", ".join(str(k) for k, v in sorted(marks.items()) if v == "wrong"))


if __name__ == "__main__":
    main()
