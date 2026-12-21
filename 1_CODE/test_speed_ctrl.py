import math
"""Checks for speed_ctrl.py and land_fallback.py (no drone needed).   python test_speed_ctrl.py"""
from speed_ctrl import SpeedCtrl, speed_of, stick_for, SIDE_MAP, FWD_MAP
from land_fallback import stick_land

ok = bad = 0


def check(name, cond):
    global ok, bad
    ok, bad = ok + bool(cond), bad + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


# measured table is reproduced, inverse is the inverse
check("0.25 sideways = 0.62 m/s", abs(speed_of(0.25, SIDE_MAP) - 0.62) < 1e-9)
check("0.40 forward = 1.14 m/s", abs(speed_of(0.40, FWD_MAP) - 1.14) < 1e-9)
check("negative stick = negative speed", speed_of(-0.25, SIDE_MAP) < 0)
check("inverse of 1.0 m/s round trip", abs(speed_of(stick_for(1.0, SIDE_MAP), SIDE_MAP) - 1.0) < 1e-6)


def run(c, cx, cy, n=60, dt=1 / 15):
    out = []
    for i in range(n):
        out.append(c.step(i * dt, cx, cy))
    return out

# signs (camera -90): user right of centre -> slide right; user low in the picture (behind) -> back
r = run(SpeedCtrl(), 0.75, 0.5)
check("user right -> side > 0", max(s for s, f, _ in r) > 0 and min(s for s, f, _ in r) >= 0)
check("user right -> no forward", all(f == 0 for s, f, _ in r))
r = run(SpeedCtrl(), 0.5, 0.8)
check("user low in picture -> fwd < 0", min(f for s, f, _ in r) < 0 and max(f for s, f, _ in r) <= 0)
r = run(SpeedCtrl(), 0.5, 0.5)
check("user in the middle -> no sticks", all(s == 0 and f == 0 for s, f, _ in r))
r = run(SpeedCtrl(), None, None, n=5)
check("user not seen -> hover", all(s == 0 and f == 0 for s, f, _ in r))

# never above v_max, never a stick between 0 and the pulse stick (the Neo ignores those)
c = SpeedCtrl(v_max=0.5)
r = run(c, 0.95, 0.5, n=200)
check("v_max 0.5 -> stick <= 0.25", max(abs(s) for s, f, _ in r) <= 0.25 + 1e-9)
c = SpeedCtrl(v_max=1.2)
r = run(c, 0.95, 0.5, n=30)
check("far + v_max 1.2 -> stick above 0.25 allowed", max(abs(s) for s, f, _ in r) > 0.25)
sticks = [abs(s) for s, f, _ in run(SpeedCtrl(v_max=0.3), 0.7, 0.5, n=150)]
check("slow speed = pulses of 0.25 or 0 only", all(s == 0 or abs(s - 0.25) < 1e-9 for s in sticks))
check("pulses switch on and off", 0 < sum(s > 0 for s in sticks) < len(sticks))

# brakes early: drone already moving fast toward a near user -> no push
c = SpeedCtrl()
c.v_est = [1.0, 0.0]
c.hist = [(-1.0, 1.0, 0.0)]
s, f, _ = c.step(0.0, 0.62, 0.5)
check("moving 1 m/s toward a user 0.28 m away -> no push toward him (brakes or pushes back)", s <= 0)

# steps mode never adds the user's speed; walk mode does
c1, c2 = SpeedCtrl(), SpeedCtrl(match_walk=True)
for i in range(40):
    x = 0.5 + 0.01 * i
    c1.step(i / 15, x, 0.5); c2.step(i / 15, x, 0.5)
check("walk mode: walker speed seen (> 0.2 m/s)", c2.v_user[0] > 0.2)


# 21.12: H from the screen -> camera height above the head
c = SpeedCtrl(height_m=1.5)
check("H 3.2 m -> 1.55 m above a 1.65 m head", c.set_drone_height(3.2, 0.0) and abs(c.h - 1.55) < 1e-9 and c.h_src == "H screen")
check("no H reading -> ignored", c.set_drone_height(None) is False and abs(c.h - 1.55) < 1e-9)
check("H below head height -> ignored", c.set_drone_height(1.7) is False and abs(c.h - 1.55) < 1e-9)
check("OCR nonsense 25 m -> ignored", c.set_drone_height(25.0) is False)
c.set_drone_height(3.4, 2.0)
check("next good H is smoothed (half way)", abs(c.h - 1.65) < 1e-9)
a, b = SpeedCtrl(height_m=1.0), SpeedCtrl(height_m=2.0)
check("same picture offset, higher drone -> more metres", b.metres(0.7, 0.5)[0] > a.metres(0.7, 0.5)[0] * 1.99)
check("height is logged", "h_m" in SpeedCtrl().step(0.0, 0.7, 0.5)[2])
# 21.12: on-screen telemetry text + measured speed into the controller
from screen_telemetry import parse_line
check("line 'H 0.5m 0.0m/s' -> (0.5, 0.0)", parse_line("0.5m 0.0m/s") == (0.5, 0.0))
check("OCR O for 0: '3.2m O.9m/s' -> (3.2, 0.9)", parse_line("3.2m O.9m/s") == (3.2, 0.9))
check("speed only '1.1 m/s' -> no distance", parse_line("1.1 m/s") == (None, 1.1))
check("unreadable text -> (None, None)", parse_line("--") == (None, None))
c = SpeedCtrl(); c.v_est = [0.6, 0.8]
check("screen speed 0.5 vs model 1.0 -> model pulled toward 0.5, direction kept",
      c.set_drone_speed(0.5) and abs(math.hypot(*c.v_est) - 0.65) < 1e-6 and abs(c.v_est[0] / c.v_est[1] - 0.75) < 1e-9)
check("no speed reading -> ignored", SpeedCtrl().set_drone_speed(None) is False)
c = SpeedCtrl(); c.hist = [(0.0, 0.62, 0.0)]
c.set_drone_speed(0.4)
check("model still but screen says 0.4 m/s -> direction of the last command", abs(c.v_est[0] - 0.4) < 1e-9 and c.v_est[1] == 0)
class FakeDrone:
    def __init__(self, land_after=None):
        self.sent, self.n, self.land_after, self.stopped = [], 0, land_after, 0

    def send_speeds(self, **k):
        self.sent.append(k); self.n += 1

    def stop(self):
        self.stopped += 1

    def landed_screen(self):
        return self.land_after is not None and self.n >= self.land_after


tick = {"t": 0.0}
clk = lambda: tick["t"]
slp = lambda s: tick.__setitem__("t", tick["t"] + s)
d = FakeDrone(land_after=20)
r = stick_land(d, sleep=slp, clock=clk, log=lambda m: None)
check("stick landing: lands when the ground screen shows", r.startswith("LANDED"))
check("stick landing: only DOWN is sent", all(set(k) == {"up"} and k["up"] < 0 for k in d.sent))
check("stick landing: sticks released at the end", d.stopped >= 1)
tick["t"] = 0.0
d = FakeDrone(land_after=None)
r = stick_land(d, max_s=3, sleep=slp, clock=clk, log=lambda m: None)
check("stick landing: gives up -> LAND BY HAND", "LAND BY HAND" in r)
tick["t"] = 0.0
d = FakeDrone(land_after=1)
r = stick_land(d, clear_below=lambda: False, max_s=2, sleep=slp, clock=clk, log=lambda m: None)
check("stick landing: someone under -> never goes down", d.sent == [] and "LAND BY HAND" in r)
tick["t"] = 0.0
d = FakeDrone(land_after=1)
r = stick_land(d, stop_flag=lambda: True, sleep=slp, clock=clk, log=lambda m: None)
check("stick landing: Esc stops it", "stopped" in r and d.sent == [])

print(f"\n{ok}/{ok + bad} checks passed")
raise SystemExit(1 if bad else 0)
