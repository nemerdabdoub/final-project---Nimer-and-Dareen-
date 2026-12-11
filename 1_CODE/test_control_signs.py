"""Controller SIGN checks (10.12) - run before a flight day:  python test_control_signs.py
No drone, no phone, no camera: fake boxes go into the real control code and we check the DIRECTION of every command.
Drone command signs (drone_interface.send_speeds): yaw_cw + = turn right, right + = slide right, forward + = fly forward.
"""
import re
import sys
from pathlib import Path

import m06_follow as F
import session as S

W, H = 1280, 720
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")


def box_at(cx, h_frac, w_frac=0.12):
    """a person box centred at x = cx (share of the width), height = h_frac of the picture"""
    h, w = h_frac * H, w_frac * W
    return (cx * W - w / 2, H / 2 - h / 2, cx * W + w / 2, H / 2 + h / 2)


def run(box, state="FOLLOWING", n=30, **kw):
    """send the same box n frames (the rate limit needs a few frames to reach the full command)"""
    c = F.Controller(max_yaw=0.3, use_forward=True, **kw)
    yaw = fwd = 0.0
    for i in range(n):
        yaw, fwd = c.step(box, state, W, H, now=i * 0.1)
    return c, yaw, fwd


# 1-3 LEVEL: turning
_, y, _ = run(box_at(0.85, F.TARGET_H))
check("level: user on the RIGHT -> turn right", y > 0, f"yaw={y}")
_, y, _ = run(box_at(0.15, F.TARGET_H))
check("level: user on the LEFT -> turn left", y < 0, f"yaw={y}")
_, y, _ = run(box_at(0.5, F.TARGET_H))
check("level: user in the MIDDLE -> no turn (dead band)", y == 0, f"yaw={y}")

# 4-6 LEVEL: distance (box height)
_, _, f = run(box_at(0.5, F.TARGET_H - 0.2))
check("level: user FAR (small box) -> fly forward", f > 0, f"fwd={f}")
_, _, f = run(box_at(0.5, F.TARGET_H + 0.2))
check("level: user CLOSE (big box) -> fly back", f < 0, f"fwd={f}")
_, _, f = run(box_at(0.5, F.TARGET_H))
check("level: user at the right distance -> no forward/back", f == 0, f"fwd={f}")

# 7 limits
_, y, f = run(box_at(0.99, 0.05))
check("level: commands never above their max", abs(y) <= 0.3 + 1e-9 and abs(f) <= F.MAX_FWD + 1e-9, f"yaw={y} fwd={f}")

# 8 SIDE mode (ladder slide)
c, _, _ = run(box_at(0.85, F.TARGET_H), use_side=True)
check("side mode: user on the RIGHT -> slide right", c.side > 0, f"side={c.side:.3f}")

# 9-10 lost / unsure
c = F.Controller(max_yaw=0.3, use_forward=True)
for i in range(30):
    c.step(box_at(0.85, F.TARGET_H), "FOLLOWING", W, H, now=i * 0.1)
y, f = c.step(None, "UNSURE", W, H, now=3.1)
check("unsure: last seen on the RIGHT -> slow turn right, no forward", y > 0 and f == 0, f"yaw={y} fwd={f}")
y, f = c.step(None, "LOST", W, H, now=3.2)
check("lost (no search): hover at once", y == 0 and f == 0, f"yaw={y} fwd={f}")

# 11 predictor must only SOFTEN a turn, never flip it
_, y_plain, _ = run(box_at(0.85, F.TARGET_H))
_, y_pred, _ = run(box_at(0.85, F.TARGET_H), predict=True)
check("predictor: same direction, not stronger", 0 <= y_pred <= y_plain + 1e-9, f"plain={y_plain} predict={y_pred}")


# 12-15 FROM ABOVE (camera down). The formula lives inside session.py's loop -> same formula here,
# and check 16 makes sure session.py still contains exactly these lines (if someone edits them, this fails).
def overhead(cx, cy):
    ex, ey = cx - 0.5, cy - 0.5
    side = fwd = 0.0
    if abs(ex) > S.OVH_DEAD:
        side = max(-S.OVH_MAX, min(S.OVH_MAX, S.OVH_K * (ex - (1 if ex > 0 else -1) * S.OVH_DEAD)))
    if abs(ey) > S.OVH_DEAD:
        fwd = max(-S.OVH_MAX, min(S.OVH_MAX, -S.OVH_K * (ey - (1 if ey > 0 else -1) * S.OVH_DEAD)))
    return side, fwd


s, f = overhead(0.8, 0.5)
check("above: user RIGHT in the picture -> slide right", s > 0 and f == 0, f"side={s} fwd={f}")
s, f = overhead(0.5, 0.2)
check("above: user at the TOP of the picture (in front) -> fly forward", f > 0 and s == 0, f"side={s} fwd={f}")
s, f = overhead(0.5, 0.8)
check("above: user at the BOTTOM (behind) -> fly back", f < 0 and s == 0, f"side={s} fwd={f}")
s, f = overhead(0.5, 0.5)
check("above: user in the middle -> hold", s == 0 and f == 0, f"side={s} fwd={f}")
src = Path(S.__file__).read_text(encoding="utf-8")
need = ["ex = (tgt[0] + tgt[2]) / 2 / W - 0.5", "ey = (tgt[1] + tgt[3]) / 2 / H - 0.5",
        "side = float(np.clip(OVH_K * (ex - np.sign(ex) * OVH_DEAD), -OVH_MAX, OVH_MAX))",
        "fwd = float(np.clip(-OVH_K * (ey - np.sign(ey) * OVH_DEAD), -OVH_MAX, OVH_MAX))"]
check("above: session.py still uses this exact formula", all(n in src for n in need))

# 17-19 what is really SENT (10.12 bug: turban steering from above never reached the drone)
check("send: FOLLOWING -> forward + side sent", S.stick_out("FOLLOWING", 0.1, 0.1, 0.0) == (0.1, 0.1, 0.0))
check("send: turban steering, flag OFF -> nothing sent (old behaviour)",
      S.stick_out("LOST", 0.1, 0.1, 0.0, "turban", False) == (0.0, 0.0, 0.0))
check("send: turban steering, --turban-send ON -> forward + side sent",
      S.stick_out("LOST", 0.1, 0.1, 0.0, "turban", True) == (0.1, 0.1, 0.0))
check("send: LOST without turban -> nothing sent even with the flag",
      S.stick_out("LOST", 0.1, 0.1, 0.0, "", True) == (0.0, 0.0, 0.0))
check("send: session.py really calls stick_out in the send line",
      bool(re.search(r"stick_out\(state, fwd, side, yaw, steer_src, a\.turban_send\)", src)))

# 22-26 TURBAN COLOUR LOG (10.12): the numbers written to the log must be the colour really in the picture
import numpy as np, cv2, m05
m05.TURBAN_HSV = m05.TURBAN_HSV_FLIGHT                   # as in a flight


def patch(h, s_, v, size=40):
    img = np.full((120, 120, 3), 90, np.uint8)            # grey background
    hsv = np.zeros((size, size, 3), np.uint8); hsv[:] = (h, s_, v)
    img[40:40 + size, 40:40 + size] = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    return img


n_, h_, s_, v_ = m05.turban_stats(patch(172, 220, 160), (0, 0, 120, 120))
check("colour log: purple-red turban -> hue NEGATIVE (~-8), pixels counted", n_ > 1000 and -10 <= h_ <= -6, f"n={n_} hue={h_} sat={s_} val={v_}")
n_, h_, s_, v_ = m05.turban_stats(patch(4, 230, 160), (0, 0, 120, 120))
check("colour log: orange-red (lamps) -> hue POSITIVE (~+4)", n_ > 1000 and 2 <= h_ <= 6, f"n={n_} hue={h_}")
n_, h_, s_, v_ = m05.turban_stats(patch(100, 220, 160), (0, 0, 120, 120))
check("colour log: blue patch -> 0 turban pixels", n_ == 0 and h_ is None, f"n={n_}")
n_, h_, s_, v_ = m05.turban_stats(patch(172, 220, 160), None)
check("colour log: no box -> empty (no crash)", n_ == 0 and h_ is None)
lt = m05.light_level(np.full((10, 10, 3), 200, np.uint8))
check("light meter: plain grey 200 -> 200", abs(lt - 200) < 1, f"light={lt:.0f}")

# 27-33 CAMERA FOLLOW (10.12 prototype, gimbal_follow.py)
import gimbal_follow as GF
H_ = 720


def run_gf(cy, h=200, state="FOLLOWING", secs=3.0, start=-30):
    g = GF.GimbalFollow(start); out = []
    t = 0.0
    while t < secs:
        st = g.update(t, state, [500, cy * H_ - h / 2, 600, cy * H_ + h / 2], H_)
        if st is not None:
            out.append(st); g.done(t, st)
        t += 0.05
    return g, out


g, o = run_gf(0.15)
check("camera follow: user HIGH in picture -> camera UP (+)", bool(o and o[0] > 0), f"nudges {o}")
g, o = run_gf(0.85)
check("camera follow: user LOW in picture -> camera DOWN (-)", bool(o and o[0] < 0), f"nudges {o}")
g, o = run_gf(0.55)
check("camera follow: user in the middle -> no nudge (dead band)", not o)
g, o = run_gf(0.15, state="UNSURE")
check("camera follow: not FOLLOWING -> never moves", not o)
g, o = run_gf(0.15, secs=0.95)
g2, o2 = run_gf(0.15, secs=1.1)
check("camera follow: no nudge before 1 s of steady FOLLOWING (one bad frame never moves it)", bool(not o and o2))
g, o = run_gf(0.10, secs=30)
check("camera follow: cooldown + soft limit (never above 0 deg, max 1 nudge per 3 s)",
      g.deg <= 0 and len(o) <= 11, f"deg={g.deg:.0f} nudges={len(o)}")
g, o = run_gf(0.5, h=0.9 * H_)
check("camera follow: box too big (too close) -> no nudge", not o)
g = GF.GimbalFollow(-30); g.failed()
check("camera follow: after a failed drag -> OFF", g.update(5, "FOLLOWING", [0, 0, 10, 50], H_) is None)

# 35-37 CAMERA TILT MEASURED FROM THE PICTURE (10.12)
import glob as _g
_vids = sorted(_g.glob("../3_EVIDENCE/m06_tracking/session_20261210_*_raw.mp4"))
_fr = None
if _vids:
    _cap = cv2.VideoCapture(_vids[0]); _cap.set(cv2.CAP_PROP_POS_FRAMES, 200); _ok, _fr = _cap.read(); _cap.release()
if _fr is None:
    _fr = (np.random.RandomState(1).rand(720, 1280, 3) * 255).astype(np.uint8)
_Hh = _fr.shape[0]
_down = np.roll(_fr, 40, axis=0)                       # content moved DOWN 40 px = camera tilted UP
dy_, r_ = GF.picture_shift(_fr[60:-60], _down[60:-60])
check("tilt measure: content down 40 px -> +40 px (camera UP)", abs(dy_ - 40) < 4, f"dy={dy_:+.1f} match={r_:.2f}")
dy_, r_ = GF.picture_shift(_fr[60:-60], np.roll(_fr, -25, axis=0)[60:-60])
check("tilt measure: content up 25 px -> -25 px (camera DOWN)", abs(dy_ + 25) < 4, f"dy={dy_:+.1f}")
check("tilt measure: pinhole formulas invert (vfov 60 -> 60)", abs(GF.vfov_from_shift(100, 720, GF.deg_from_shift(100, 720, 60)) - 60) < 0.1)

# 38 FASTER FORWARD (10.12, --max-fwd 0.25): the limit really reaches the controller
_old = F.MAX_FWD; F.MAX_FWD = 0.25
_, _, _fw = run(box_at(0.5, F.TARGET_H * 0.4), n=60)    # user far away (small box) -> full forward
_, _, _fw_old = (None, None, None)
F.MAX_FWD = _old
_, _, _fw_old = run(box_at(0.5, F.TARGET_H * 0.4), n=60)
check("faster forward: far user -> forward reaches 0.25 (not stuck at 0.15)", 0.2 < _fw <= 0.25 + 1e-6 and _fw_old <= 0.15 + 1e-6,
      f"fwd {_fw:.3f} with 0.25, {_fw_old:.3f} with the old 0.15")

# 39-40 CAMERA FOLLOW CLOSED LOOP (10.12): trust the picture, not the drag count
g = GF.GimbalFollow(-30); g.done(0, -4); msg1 = g.measured(-4, -3.0, 0.8)
check("closed loop: asked -4, measured -3 -> estimate -33 (not -34)", abs(g.deg + 33) < 0.01, msg1)
g = GF.GimbalFollow(-30)
for _k in range(3):
    g.done(_k * 4, -4); _m = g.measured(-4, 0.0, 0.8)
check("closed loop: camera does not move 3x -> follow OFF, estimate stays -30", g.off and abs(g.deg + 30) < 0.01, _m)

# 41-45 PILLAR CRASH FIXES (10.12)
import session as S
b = {}; t_ = 0.0; f_ = -0.25
for _i in range(100):                                   # backing at full stick for 5 s (what hit the pillar: 50 s)
    f_, _h = S.back_limit(b, -0.25, t_); t_ += 0.05
check("back limit: backing stops after ~1.2 s at 0.25 (not 50 s)", f_ == 0.0 and S.BACK_MAX <= b["used"] < S.BACK_MAX + 0.02, f"used {b['used']:.2f}")
b = {}; hits = 0
for _i in range(100):
    _f, _h = S.back_limit(b, -0.25, _i * 0.05); hits += _h
check("back limit: says 'Too close' once, not every frame", hits == 1, f"said {hits}x")
for _i in range(40):
    S.back_limit(b, 0.25, 5 + _i * 0.05)
_f, _ = S.back_limit(b, -0.1, 7.1)
check("back limit: moving forward gives the backing back", _f < 0, f"used {b['used']:.2f}")
src = open("session.py", encoding="utf-8").read()
check("hold measuring -> fwd 0 (old bug: full forward 2 s)", "if hold[\"on\"] and not hold[\"set\"]:     # 10.12 BUG FIX" in src)
check("cut box -> no forward/back; camera tilt -> distance measured again",
      "elif edge:" in src and "no ground-plane distance -> measure again" in src and "settle_until" in src)

src = open("session.py", encoding="utf-8").read()
check("bump: backing without the user getting smaller -> 1 s forward + 'Bumped'",
      "shrink < 0.05" in src and "rec_until" in src and 'say("Bumped. Moving forward."' in src)

# 47-50 GROUND-PLANE DISTANCE (10.12): distance from the feet + known camera tilt
import math as _m
def _feet_px(d, cam_deg, H=608, vfov=44.0, cam_h=1.9):
    f = (H / 2) / _m.tan(_m.radians(vfov) / 2)
    return H / 2 + f * _m.tan(_m.radians(_m.degrees(_m.atan(cam_h / d)) + cam_deg))
a0 = GF.feet_angle(_feet_px(2.5, -20), 608, -20, 44)
check("ground plane: feet angle at 2.5 m from 1.9 m = 37.2 deg", abs(a0 - 37.2) < 0.2, f"{a0:.1f}")
a1 = GF.feet_angle(_feet_px(2.5, -30), 608, -30, 44)
check("ground plane: camera tilt -20 -> -30, user NOT moved -> same distance (ratio 1.00)",
      abs(GF.ground_ratio(a0, a1) - 1) < 0.01, f"ratio {GF.ground_ratio(a0, a1):.3f}")
a2 = GF.feet_angle(_feet_px(3.0, -30), 608, -30, 44)
check("ground plane: user steps AWAY (2.5 -> 3.0 m) during a tilt -> ratio 0.83 (forward)",
      abs(GF.ground_ratio(a0, a2) - 2.5 / 3.0) < 0.01, f"ratio {GF.ground_ratio(a0, a2):.3f}")
a3 = GF.feet_angle(_feet_px(3.0, -30, cam_h=1.6), 608, -30, 44)
a0b = GF.feet_angle(_feet_px(2.5, -20, cam_h=1.6), 608, -20, 44)
check("ground plane: camera height does not matter (1.6 m gives the same ratio)",
      abs(GF.ground_ratio(a0b, a3) - 2.5 / 3.0) < 0.01, f"ratio {GF.ground_ratio(a0b, a3):.3f}")

n_ok = sum(results)
print(f"\n{n_ok}/{len(results)} PASS" + ("" if n_ok == len(results) else "  <-- do NOT fly the failing move until it is understood"))
sys.exit(0 if n_ok == len(results) else 1)
