"""LIVE simulator: YOU are the user, move with the mouse; two drones follow from above (Nimer 21.12).
  LEFT  = OLD rule with the 17.12 settings (ovh_push)        RIGHT = NEW speed_ctrl.SpeedCtrl
Same drone model as speed_ctrl_sim.py: Dareen's measured stick -> speed table (16.12), delay 0.55 s, lag 0.6 s.

    python speed_ctrl_live.py

Mouse: move = walk (the user follows the mouse at most WALK m/s).  Keys:
  1 = steps mode (stand/steps settings)   2 = walk mode (4P settings / NEW walk, v_max 0.6)   3 = fast walk (NEW v_max 1.2)
  h = NEW gets the on-screen height H on/off      + / - = fly higher / lower (true height above the head)
  s = slow / normal walking speed (0.6 / 1.0 m/s)  r = reset      Esc / q = quit
Grey box = what the camera sees. Red = the user. Blue = the drone. Simulation only: nothing is sent to a drone.
"""
import math, time, collections
import cv2
import numpy as np
from ovh_control import ovh_push
from speed_ctrl import SpeedCtrl, speed_of, SIDE_MAP, FWD_MAP, F_PX_1080

PX_PER_M = 90                 # drawing scale
ROOM = (8.0, 7.0)             # metres shown per panel
PW, PH = int(ROOM[0] * PX_PER_M), int(ROOM[1] * PX_PER_M)
W, H = 1080, 908              # camera picture (pixels) of the real setup
OLD = {1: dict(k=0.5, dead=0.08, mx=0.25, mn=0.18), 2: dict(k=1.0, dead=0.08, mx=0.35, mn=0.18), 3: dict(k=1.0, dead=0.08, mx=0.35, mn=0.18)}
NEW = {1: dict(v_max=0.5), 2: dict(v_max=0.6, match_walk=True), 3: dict(v_max=1.2, match_walk=True)}
MODE_NAME = {1: "STEPS", 2: "WALK (v_max 0.6)", 3: "FAST WALK (v_max 1.2)"}
DELAY, LAG = 0.55, 0.6


class SimDrone:
    def __init__(self, x, y, new_cfg=None, old_cfg=None, guess_h=1.5):
        self.x, self.y, self.vx, self.vy = x, y, 0.0, 0.0
        self.sent = collections.deque()
        self.ctrl = SpeedCtrl(height_m=guess_h, **new_cfg) if new_cfg else None
        self.old = old_cfg
        self.trail = collections.deque(maxlen=400)
        self.stick = (0.0, 0.0)
        self.seen = True
        self.max_over = 0.0

    def update(self, t, dt, ux, uy, h, use_H, head=1.65):
        ex, ey = ux - self.x, uy - self.y                     # user relative to the drone (+y = forward = up on screen)
        hx, hy = h * (W / 2) / F_PX_1080, h * (H / 2) / F_PX_1080
        self.seen = abs(ex) < hx and abs(ey) < hy
        cx, cy = 0.5 + ex * F_PX_1080 / h / W, 0.5 - ey * F_PX_1080 / h / W
        if self.ctrl is not None:
            if use_H and int(t * 10) % 20 == 0:
                self.ctrl.set_drone_height(round(h + head, 1), t)
            elif not use_H:
                self.ctrl.h, self.ctrl.h_src = self.ctrl.h_default, "default"
            side, fwd, _ = self.ctrl.step(t, cx, cy, W) if self.seen else self.ctrl.step(t, None, None, W)
        elif self.seen:
            p = self.old
            side = ovh_push(cx - 0.5, p["k"], p["dead"], p["mx"], p["mn"]) if abs(cx - 0.5) > p["dead"] else 0.0
            fwd = -ovh_push(cy - 0.5, p["k"], p["dead"], p["mx"], p["mn"]) if abs(cy - 0.5) > p["dead"] else 0.0
        else:
            side = fwd = 0.0
        self.stick = (side, fwd)
        self.sent.append((t, side, fwd))
        while len(self.sent) > 1 and self.sent[1][0] <= t - DELAY:
            self.sent.popleft()
        s_side, s_fwd = (self.sent[0][1], self.sent[0][2]) if self.sent[0][0] <= t - DELAY else (0.0, 0.0)
        k = 1 - math.exp(-dt / LAG)
        self.vx += (speed_of(s_side, SIDE_MAP) - self.vx) * k
        self.vy += (speed_of(s_fwd, FWD_MAP) - self.vy) * k
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.x, self.y = min(max(self.x, 0.2), ROOM[0] - 0.2), min(max(self.y, 0.2), ROOM[1] - 0.2)
        self.trail.append((self.x, self.y))
        return math.hypot(ex, ey)


def to_px(x, y):
    return int(x * PX_PER_M), int(PH - y * PX_PER_M)


def draw(panel, d, ux, uy, utrail, h, title, lines):
    panel[:] = (245, 245, 245)
    for gx in range(int(ROOM[0]) + 1):
        cv2.line(panel, to_px(gx, 0), to_px(gx, ROOM[1]), (225, 225, 225), 1)
    for gy in range(int(ROOM[1]) + 1):
        cv2.line(panel, to_px(0, gy), to_px(ROOM[0], gy), (225, 225, 225), 1)
    hx, hy = h * (W / 2) / F_PX_1080, h * (H / 2) / F_PX_1080
    cv2.rectangle(panel, to_px(d.x - hx, d.y + hy), to_px(d.x + hx, d.y - hy), (190, 190, 190) if d.seen else (120, 120, 230), 2)
    for a, b in zip(list(utrail)[:-1], list(utrail)[1:]):
        cv2.line(panel, to_px(*a), to_px(*b), (170, 170, 240), 1)
    for a, b in zip(list(d.trail)[:-1], list(d.trail)[1:]):
        cv2.line(panel, to_px(*a), to_px(*b), (230, 180, 120), 1)
    cv2.circle(panel, to_px(ux, uy), 12, (40, 40, 210), -1)
    cv2.circle(panel, to_px(d.x, d.y), 9, (200, 110, 30), -1)
    cv2.putText(panel, title, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (40, 30, 20), 2)
    for i, ln in enumerate(lines):
        cv2.putText(panel, ln, (12, 56 + 24 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (60, 60, 60), 1)
    if not d.seen:
        cv2.putText(panel, "USER OUT OF PICTURE", (12, PH - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 40, 210), 2)


def main():
    st = dict(mode=1, use_H=True, h=1.5, walk=0.6)
    mouse = {"x": ROOM[0] / 2, "y": ROOM[1] / 2}

    def on_mouse(ev, x, y, flags, _):
        mouse["x"] = min(max((x % PW) / PX_PER_M, 0.2), ROOM[0] - 0.2)
        mouse["y"] = min(max((PH - y) / PX_PER_M, 0.2), ROOM[1] - 0.2)

    def reset():
        st["ux"], st["uy"] = ROOM[0] / 2, ROOM[1] / 2
        mouse["x"], mouse["y"] = st["ux"], st["uy"]
        st["old"] = SimDrone(st["ux"], st["uy"], old_cfg=OLD[st["mode"]])
        st["new"] = SimDrone(st["ux"], st["uy"], new_cfg=NEW[st["mode"]])
        st["trail"] = collections.deque(maxlen=400)
        st["t0"] = time.perf_counter()
        st["far"] = {"old": 0, "new": 0, "n": 0}

    win = "Live drone simulator - OLD (left) vs NEW (right) - move the mouse"
    cv2.namedWindow(win)
    cv2.setMouseCallback(win, on_mouse)
    reset()
    img = np.zeros((PH, 2 * PW + 6, 3), np.uint8)
    last = time.perf_counter()
    while True:
        now = time.perf_counter()
        dt = min(0.1, now - last); last = now
        t = now - st["t0"]
        dx, dy = mouse["x"] - st["ux"], mouse["y"] - st["uy"]
        dist = math.hypot(dx, dy)
        step = min(dist, st["walk"] * dt)
        if dist > 1e-6:
            st["ux"] += dx / dist * step; st["uy"] += dy / dist * step
        st["trail"].append((st["ux"], st["uy"]))
        e_old = st["old"].update(t, dt, st["ux"], st["uy"], st["h"], False)
        e_new = st["new"].update(t, dt, st["ux"], st["uy"], st["h"], st["use_H"])
        st["far"]["n"] += 1
        st["far"]["old"] += e_old < 0.5
        st["far"]["new"] += e_new < 0.5
        n = st["far"]["n"]
        common = [f"mode {MODE_NAME[st['mode']]}   height above head {st['h']:.1f} m   walk {st['walk']:.1f} m/s"]
        o, w = st["old"], st["new"]
        draw(img[:, :PW], o, st["ux"], st["uy"], st["trail"], st["h"], "OLD rule (17.12 settings)",
             common + [f"gap {e_old:.2f} m   drone {math.hypot(o.vx, o.vy):.2f} m/s",
                       f"stick side {o.stick[0]:+.2f} fwd {o.stick[1]:+.2f}",
                       f"within 0.5 m: {100 * st['far']['old'] / n:.0f} % of the time"])
        draw(img[:, PW + 6:], w, st["ux"], st["uy"], st["trail"], st["h"], "NEW speed controller",
             common + [f"gap {e_new:.2f} m   drone {math.hypot(w.vx, w.vy):.2f} m/s",
                       f"stick side {w.stick[0]:+.2f} fwd {w.stick[1]:+.2f}",
                       f"within 0.5 m: {100 * st['far']['new'] / n:.0f} % of the time",
                       f"height used {w.ctrl.h:.2f} m ({w.ctrl.h_src})  [h = H on/off]"])
        img[:, PW:PW + 6] = (60, 60, 60)
        cv2.putText(img, "keys: 1 steps  2 walk  3 fast walk  h H-reading  +/- height  s walk speed  r reset  Esc quit",
                    (12, PH - 44), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (90, 90, 90), 1)
        cv2.imshow(win, img)
        k = cv2.waitKey(15) & 0xFF
        if k in (27, ord("q")) or cv2.getWindowProperty(win, cv2.WND_PROP_VISIBLE) < 1:
            break
        if k in (ord("1"), ord("2"), ord("3")):
            st["mode"] = k - ord("0"); reset()
        elif k == ord("h"):
            st["use_H"] = not st["use_H"]
        elif k in (ord("+"), ord("=")):
            st["h"] = min(2.5, st["h"] + 0.25)
        elif k == ord("-"):
            st["h"] = max(0.75, st["h"] - 0.25)
        elif k == ord("s"):
            st["walk"] = 1.0 if st["walk"] < 0.9 else 0.6
        elif k == ord("r"):
            reset()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
