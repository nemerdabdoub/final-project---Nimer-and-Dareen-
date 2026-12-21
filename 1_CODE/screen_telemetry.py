"""screen_telemetry.py - read MORE of DJI Fly's flight data from the FULL-SCREEN phone picture (Nimer 21.12).

Builds on Dareen's h_reader.py (same Windows OCR process, same picture clean-up); h_reader.py itself is not changed.
DJI Fly prints at the bottom left, in full screen only:
    line 1 (H_BOX, measured 11.12 by Dareen):  H  and the VERTICAL speed      e.g. '0.5m 0.0m/s'
    line 2 (D_BOX, ESTIMATED: the line above): D  and the HORIZONTAL speed    e.g. '3.2m 1.1m/s'
Where the numbers come from (inside the drone): barometer + downward infrared + downward camera (H), IMU + downward
camera + satellites (speeds), satellites (D, outdoors only). We cannot read those sensors; we read what the app prints.

    from screen_telemetry import Telemetry
    tm = Telemetry();  d = tm.read(phone_screen)   # {'H': 2.3, 'VS': 0.0, 'D': 3.2, 'HS': 1.1}, None where unreadable
CHECK THE BOXES FIRST on one recording / screenshot (prints the raw OCR text of both lines once per second):
    python screen_telemetry.py <full_screen_recording.mp4 or .png>
If line 2 shows the wrong text, change D_BOX below (top, bottom, left, right on the 2280 x 1080 screen).
"""
import os
import re
import sys
import time

import cv2

from h_reader import HReader, H_BOX, parse_h

D_BOX = (850, 925, 300, 700)        # ESTIMATED 21.12: one line (75 px) above H_BOX - check with the self-test
_NUM = r"(-?\d+\.\d)"


def parse_line(text):
    """'3.2m 1.1m/s' -> (3.2, 1.1). First number + 'm' (not m/s) = distance; first number + 'm/s' = speed."""
    t = text.replace("O", "0").replace("o", "0").replace(",", ".")
    dist = parse_h(text)
    sp = re.search(_NUM + r"\s*m\s*/\s*s", t)
    return dist, (float(sp.group(1)) if sp else None)


class Telemetry(HReader):
    """One OCR process for all numbers. Each read() = 2 OCR calls (~20 ms each on Dareen's laptop for H)."""

    def __init__(self):
        super().__init__()
        self.last = {"H": None, "VS": None, "D": None, "HS": None}
        self.raw = {"line1": "", "line2": ""}

    def _ocr_box(self, screen, box, tag):
        t, b, l, r = box
        crop = cv2.resize(255 - cv2.cvtColor(screen[t:b, l:r], cv2.COLOR_BGR2GRAY), None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        with self._lock:
            self._n = getattr(self, "_n", 0) + 1
            path = os.path.join(self._dir, f"{tag}{self._n % 50}.png")
            cv2.imwrite(path, crop)
            try:
                self._p.stdin.write(path + "\n")
                self._p.stdin.flush()
                line = self._p.stdout.readline().strip()
            except (OSError, ValueError):
                self.ok = False
                return ""
        return line[4:] if line.startswith("TXT ") else ""

    def read(self, screen):
        """screen = whole FULL-SCREEN phone picture (BGR). Returns a dict; values in m and m/s, None if unreadable."""
        out = {"H": None, "VS": None, "D": None, "HS": None}
        if not self.ok or screen is None or screen.shape[1] < screen.shape[0]:
            return out
        self.raw["line1"] = self._ocr_box(screen, H_BOX, "h")
        self.raw["line2"] = self._ocr_box(screen, D_BOX, "d")
        out["H"], out["VS"] = parse_line(self.raw["line1"])
        out["D"], out["HS"] = parse_line(self.raw["line2"])
        # sanity (OCR misreads): the Neo cannot fly faster than ~16 m/s or climb faster than ~5 m/s; H as in h_reader
        if out["HS"] is not None and not (0 <= out["HS"] <= 16):
            out["HS"] = None
        if out["VS"] is not None and abs(out["VS"]) > 5:
            out["VS"] = None
        if out["D"] is not None and not (0 <= out["D"] <= 500):
            out["D"] = None
        if out["H"] is not None and abs(out["H"]) > 30:
            out["H"] = None
        for k, v in out.items():
            if v is not None:
                self.last[k] = v
        return out


if __name__ == "__main__":
    tm = Telemetry()
    print("OCR ready:", tm.ok)
    for src in sys.argv[1:]:
        if src.lower().endswith((".png", ".jpg")):
            frames = [(0.0, cv2.imread(src))]
        else:
            c = cv2.VideoCapture(src)
            fps, n = c.get(cv2.CAP_PROP_FPS) or 30, int(c.get(cv2.CAP_PROP_FRAME_COUNT))
            frames = []
            for i in range(0, n, int(fps)):
                c.set(cv2.CAP_PROP_POS_FRAMES, i)
                ok, f = c.read()
                if ok:
                    frames.append((i / fps, f))
        for ts, f in frames:
            t0 = time.perf_counter()
            d = tm.read(f)
            print(f"{ts:6.1f} s  {d}   line1='{tm.raw['line1']}'  line2='{tm.raw['line2']}'  ({1000 * (time.perf_counter() - t0):.0f} ms)")
        if frames:                                     # save the two boxes drawn on the first frame, to check by eye
            f = frames[0][1].copy()
            for (t, b, l, r), col in ((H_BOX, (0, 255, 0)), (D_BOX, (0, 165, 255))):
                cv2.rectangle(f, (l, t), (r, b), col, 3)
            out = os.path.splitext(src)[0] + "_telemetry_boxes.png"
            cv2.imwrite(out, f)
            print("boxes drawn:", out, "(green = H line, orange = D / speed line)")
    tm.close()
