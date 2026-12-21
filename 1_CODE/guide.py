"""18.12 (Dareen) T GUIDE - first step of the next milestone: the drone hovers, sees the TARGET (floor marker) and the USER,
and guides the user to the target by voice in metres.

How (all from one picture, no new sensors):
  1. marker -> aruco_target.pose() = camera HEIGHT and TILT (measured, 4-6 % vs tiles on 17.12)
  2. flat-ground ray cast (same maths as ground_err.py) -> user's FEET (box bottom centre) and the marker on the floor, metres
  3. vector feet -> marker = what the user must walk. The user stands with the BACK to the drone, so
     forward = away from the drone, right = right in the picture.
  4. speak the biggest part first, rounded to 0.5 m, every GUIDE_EVERY s; "Stop. You are at the target." within ARRIVE_M.
    python guide.py      (self-test: synthetic pictures, round trip + voice lines)"""
import math

HFOV_DEG = 76.1
ARRIVE_M = 0.5
GUIDE_EVERY = 3.5          # same line again after 3.5 s
GAP_S = 3.0                # 18.12 replay of 17.12: lines every ~2 s were too chatty -> at least 3 s apart (Stop: 1.5 s)
FRESH_S = 0.6              # 18.12 review: a walking instruction only from user + marker seen in the last 0.6 s
MISS_S = 2.0               # marker / user missing this long before saying so (one dropped frame is normal)
_TH = math.tan(math.radians(HFOV_DEG / 2))


def to_ground(px, py, W, H, h, pitch_deg):
    """pixel -> floor (X right, Y forward from the point under the drone) in metres; pitch = degrees BELOW the horizon"""
    p = math.radians(max(10.0, min(90.0, pitch_deg)))
    tv = _TH * H / W
    u, v = (px / W - 0.5) * 2 * _TH, (py / H - 0.5) * 2 * tv
    den = math.sin(p) + v * math.cos(p)
    if den < 0.05:
        return None                                  # above the horizon: not on the floor
    s = h / den
    return s * u, s * (math.cos(p) - v * math.sin(p))


def to_pixel(X, Y, W, H, h, pitch_deg):
    """floor point -> pixel (inverse of to_ground; used by the self-test)"""
    p = math.radians(pitch_deg)
    tv = _TH * H / W
    xc, yc, zc = X, -Y * math.sin(p) + h * math.cos(p), Y * math.cos(p) + h * math.sin(p)
    return (xc / zc / (2 * _TH) + 0.5) * W, (yc / zc / (2 * tv) + 0.5) * H


def words(dx, dy):
    """walk vector (right, forward) in metres -> one short voice line"""
    if math.hypot(dx, dy) < ARRIVE_M:
        return "Stop. You are at the target."
    r = lambda m: f"{max(0.5, round(abs(m) * 2) / 2):g} metre" + ("" if max(0.5, round(abs(m) * 2) / 2) == 1 else "s")
    fw = (f"forward {r(dy)}" if dy > 0 else f"back {r(dy)}") if abs(dy) >= 0.4 else None
    sd = (f"right {r(dx)}" if dx > 0 else f"left {r(dx)}") if abs(dx) >= 0.4 else None
    if fw is None and sd is None:                    # 18.12 review P0: (0.36, 0.36) -> 0.51 m but both < 0.4 -> crashed
        if abs(dy) >= abs(dx):
            fw = f"forward {r(dy)}" if dy > 0 else f"back {r(dy)}"
        else:
            sd = f"right {r(dx)}" if dx > 0 else f"left {r(dx)}"
    parts = sorted([x for x in ((abs(dy), fw), (abs(dx), sd)) if x[1]], reverse=True)
    line = ", then ".join(p[1] for p in parts)
    return line[0].upper() + line[1:] + "."


class Guide:
    def __init__(self):
        self.t_said, self.last, self.arrived, self.h, self.tilt = -99.0, None, 0, None, None
        self.tg, self.t_tg, self.ub, self.t_ub = None, -99.0, None, -99.0
        self.h_marker = self.h_screen = None

    def update(self, fr, user_box, t, h_screen=None):
        """-> (voice line or None, info dict for the log). h_screen = drone's own height H (full screen, OCR, metres):
        18.12 LOGGED ONLY, not used: tested - true screen H + the marker's tilt gave 1.11 m instead of 1.00 m, because the
        marker's height and tilt errors cancel (a consistent pair). The log compares marker height vs screen H (validation)."""
        import aruco_target as AT
        H, W = fr.shape[:2]
        tg = AT.find_target(fr)
        if tg is not None:
            p = AT.pose(tg, W, H)
            if p and 0.3 < p["height"] < 10:
                # 18.12 MISSION sim found it: a small far marker FLIPS between two poses (tilt 13 -> 51 -> 22 deg, known
                # planar-marker ambiguity). Keep the last 5 (height, tilt) PAIRS and use the pair with the median tilt
                # (pairs stay together: their errors cancel on the floor).
                self.poses = (getattr(self, "poses", []) + [(p["height"], p["tilt"])])[-5:]
                h_m, t_m = sorted(self.poses, key=lambda q: q[1])[len(self.poses) // 2]
                self.h, self.tilt = h_m, t_m
                self.h_marker = h_m
        if h_screen is not None and 0.3 < h_screen < 15:
            self.h_screen = h_screen
        if tg is not None:
            self.tg, self.t_tg = tg, t
        if user_box is not None:
            self.ub, self.t_ub = user_box, t
        h_use = self.h                      # marker pair (height + tilt) - see the docstring
        info = dict(h=h_use, h_marker=self.h_marker, h_screen=self.h_screen, tilt=self.tilt,
                    target=tg is not None, user=user_box is not None)
        stale = (t - self.t_tg > FRESH_S) or (t - self.t_ub > FRESH_S)
        if stale and t - self.t_tg <= MISS_S and t - self.t_ub <= MISS_S:
            return None, info                        # short dropout: stay quiet (no instruction from old positions)
        tg = self.tg if t - self.t_tg <= FRESH_S else None
        user_box = self.ub if t - self.t_ub <= FRESH_S else None
        line = None
        if tg is None or h_use is None or self.tilt is None:
            line = "I cannot see the target."
        elif user_box is None:
            line = "I cannot see you."
        else:
            feet = to_ground((user_box[0] + user_box[2]) / 2, user_box[3], W, H, h_use, self.tilt)
            mk = to_ground(float(tg["centre"][0]), float(tg["centre"][1]), W, H, h_use, self.tilt)
            if feet and mk:
                dx, dy = mk[0] - feet[0], mk[1] - feet[1]
                info.update(dx=round(dx, 2), dy=round(dy, 2), dist=round(math.hypot(dx, dy), 2))
                line = words(dx, dy)
        if line is None or (t - self.t_said < GUIDE_EVERY and line == self.last):
            return None, info
        if t - self.t_said < (1.5 if line.startswith("Stop.") else GAP_S):   # never talk over itself / too often
            return None, info
        if line.startswith("Stop."):
            self.arrived += 1
        self.t_said, self.last = t, line
        return line, info


if __name__ == "__main__":
    import numpy as np
    ok, W, H = True, 1080, 608
    for h, pit in ((3.0, 45), (4.5, 45), (3.5, 60), (3.0, 90)):          # round trip pixel <-> floor
        for X, Y in ((0.0, 3.0), (1.2, 4.0), (-1.0, 2.5)):
            if pit == 90:
                Y -= 2.0
            px, py = to_pixel(X, Y, W, H, h, pit)
            g = to_ground(px, py, W, H, h, pit)
            ok &= g is not None and abs(g[0] - X) < 1e-6 and abs(g[1] - Y) < 1e-6
    tests = [((0.0, 0.2), "Stop. You are at the target."), ((0.0, 2.1), "Forward 2 metres."), ((-1.0, 0.1), "Left 1 metre."),
             ((1.1, -3.0), "Back 3 metres, then right 1 metre."), ((0.6, 0.3), "Right 0.5 metres.")]
    tests += [((0.36, 0.36), "Forward 0.5 metres."), ((-0.38, 0.33), "Left 0.5 metres."), ((0.2, -0.47), "Back 0.5 metres.")]
    for (dx, dy), want in tests:
        got = words(dx, dy); ok &= got == want
        print(f"  ({dx:+.1f}, {dy:+.1f}) -> {got}" + ("" if got == want else f"   WANTED {want}"))
    # full picture: marker drawn on a synthetic floor + a fake user box -> right voice line
    import aruco_target as AT
    img = AT.render(3.0, 45, 3.0, 0.0, w=W, h=H, noise=0)
    fx, fy = to_pixel(-1.0, 3.0, W, H, 3.0, 45)                    # user 1 m LEFT of the marker -> "Right 1 metre."
    g = Guide(); line, info = g.update(img, (fx - 30, fy - 200, fx + 30, fy), 10.0)
    print("  synthetic picture:", line, info); ok &= line == "Right 1 metre."
    g2 = Guide(); line2, info2 = g2.update(img, (fx - 30, fy - 200, fx + 30, fy), 10.0, h_screen=3.0)   # true height from the screen
    print("  + screen H 3.0:", line2, info2.get("dist")); ok &= line2 == "Right 1 metre." and info2["dist"] == info["dist"] and info2["h_screen"] == 3.0   # logged, not used
    g3 = Guide()                                                    # pose flips: one wild reading must not take over
    for k, tl in enumerate((45, 45, 12, 45, 45)):
        g3.poses = (getattr(g3, "poses", []) + [(3.0, tl)])[-5:]
    ok &= sorted(g3.poses, key=lambda q: q[1])[2][1] == 45
    print("guide self-test:", "OK" if ok else "FAIL")
