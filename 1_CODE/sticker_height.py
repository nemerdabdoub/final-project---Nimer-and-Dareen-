"""sticker_height.py (8.12): the drone's height from two yellow stickers on the wall (150 cm and 190 cm), with the camera LEVEL.
Optics: with a level camera, a point at the camera's own height appears on the picture's middle row. So
    height = 150 + 40 * (y150 - y_mid) / (y150 - y190)      (y = picture row, grows downwards)
The two stickers must be on the same wall and both in view. Returns cm or None.
  python sticker_height.py <image>      test on a photo
"""
import sys

import cv2
import numpy as np

LOW_CM, HIGH_CM = 150.0, 190.0


def stickers(bgr):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    m = cv2.inRange(hsv, (22, 90, 140), (38, 255, 255))           # sticky-note yellow
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, _lab, st, cen = cv2.connectedComponentsWithStats(m)
    H, W = m.shape
    out = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a > H * W * 0.0003 and 0.5 < w / max(h, 1) < 2.0 and a > 0.55 * w * h:   # square-ish solid patch
            out.append((float(cen[i][0]), float(cen[i][1]), int(a)))
    return out


def height_cm(bgr):
    s = stickers(bgr)
    if len(s) < 2:
        return None, s
    best = None                                                    # the pair most vertically apart, roughly one above the other
    for i in range(len(s)):
        for j in range(len(s)):
            if s[i][1] < s[j][1]:                                  # i above j
                hi, lo = s[i], s[j]
                dy = lo[1] - hi[1]
                if abs(hi[0] - lo[0]) < 0.4 * dy and (best is None or dy > best[0]):
                    best = (dy, hi, lo)
    if best is None:
        return None, s
    dy, hi, lo = best
    ymid = bgr.shape[0] / 2
    return LOW_CM + (HIGH_CM - LOW_CM) * (lo[1] - ymid) / dy, s


if __name__ == "__main__":
    img = cv2.imread(sys.argv[1])
    h, s = height_cm(img)
    print("stickers:", [(round(x), round(y)) for x, y, _ in s], "height:", None if h is None else f"{h:.0f} cm")
