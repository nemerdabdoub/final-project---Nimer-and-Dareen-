"""Overhead follow controller that works in METRES and M/S instead of raw stick values (Nimer 21.12).

Why (flights 16-17.12, Judaism & Archaeology building): the Neo's stick -> speed curve is far from a straight line.
Measured by Dareen on 16.12 (test S, ~1.5 m high, from the picture):

    stick      0.15   0.25   0.40
    sideways   0.07   0.62   1.42  m/s
    forward    0.07   0.58   1.14  m/s

The old rule (ovh_control.ovh_push) makes the stick grow in a straight line with the picture offset. So small pushes
(< ~0.2) barely move the drone (steps stop short, walking falls behind), and anything above ~0.25 is already
faster than a walking person (0.35 = about 1.1 m/s: the 4P overshoot onto a table on 17.12).

This controller:
  1. turns the user's offset in the picture into METRES on the ground (calibrated camera, f = 690 px at 1080 px wide);
  2. asks for a SPEED in m/s (gain x distance, capped at v_max);
  3. turns that speed into a stick with the INVERSE of the measured curve;
     speeds the Neo cannot do smoothly (below ~0.6 m/s) are made with short pulses at stick 0.25 (pulse width
     modulation): the drone's own speed-up lag (~1.7 s to full speed) smooths the pulses into a slower average speed;
  4. BRAKES EARLY: it keeps a model of how fast the drone is probably moving now (our own past commands through the
     measured delay and lag) and stops pushing when the drone would coast past the user anyway.

Nothing here talks to the drone: session.py calls step() once per frame and sends the two sticks it returns.
Not flown yet. Checked in speed_ctrl_sim.py (model built from the measured numbers above) and test_speed_ctrl.py.
"""
import math

# measured 16.12 (Dareen, test S): stick -> m/s. 0 -> 0 added (released stick = hover).
SIDE_MAP = ((0.0, 0.0), (0.15, 0.07), (0.25, 0.62), (0.40, 1.42))
FWD_MAP = ((0.0, 0.0), (0.15, 0.07), (0.25, 0.58), (0.40, 1.14))
F_PX_1080 = 690.0          # calibrated focal length (11.12, chessboard), for a picture 1080 px wide
DELAY_S = 0.55             # measured loop delay (11.12, 30 pulses, GPU)
LAG_S = 0.6                # speed-up time constant (estimate: ~1.7 s to full speed = about 3 time constants)


def speed_of(stick, table):
    """m/s for a stick value (sign kept), straight lines between the measured points."""
    s, a = (1.0 if stick >= 0 else -1.0), abs(stick)
    for (s0, v0), (s1, v1) in zip(table, table[1:]):
        if a <= s1:
            return s * (v0 + (v1 - v0) * (a - s0) / (s1 - s0))
    (s0, v0), (s1, v1) = table[-2], table[-1]
    return s * (v1 + (v1 - v0) / (s1 - s0) * (a - s1))


def stick_for(speed, table):
    """Inverse of speed_of: the stick that gives this m/s (only used above the pulse range)."""
    s, v = (1.0 if speed >= 0 else -1.0), abs(speed)
    for (s0, v0), (s1, v1) in zip(table, table[1:]):
        if v <= v1:
            return s * (s0 + (s1 - s0) * (v - v0) / (v1 - v0))
    return s * table[-1][0]


class SpeedCtrl:
    """One instance per test. step() once per frame with the user's box centre (share of the picture, 0..1)."""

    def __init__(self, height_m=1.5, v_max=0.5, gain=1.0, dead_m=0.15, pulse_stick=0.25, period_s=0.6,
                 delay_s=DELAY_S, lag_s=LAG_S, brake=True, match_walk=False):
        self.h = height_m              # camera height ABOVE THE USER'S HEAD (drone height minus ~1.6 m), metres
        self.v_max = v_max             # never ask for more than this (0.5 m/s = slow walk; walking tests: 0.8)
        self.gain = gain               # m/s per metre of distance
        self.dead = dead_m             # closer than this = do nothing (stops hunting around the centre)
        self.pulse = pulse_stick       # the smallest stick that really moves the Neo (16.12: 0.25 -> ~0.6 m/s)
        self.period = period_s         # pulse period; shorter than the lag so the pulses blur into one speed
        self.delay, self.lag, self.brake = delay_s, lag_s, brake
        self.match_walk = match_walk   # True = also move at the user's own speed (walking tests); False = single steps
        self.v_est = [0.0, 0.0]        # model: drone speed now (sideways, forward), m/s
        self.hist = []                 # (t, target speed side, target speed fwd) of what we sent
        self.phase = [0.0, 0.0]        # pulse clocks
        self.t_last = None
        self.d_prev = [None, None]     # last offsets (m), for the user's own speed
        self.v_user = [0.0, 0.0]       # user's ground speed estimate (m/s), smoothed
        self.alpha = 0.15              # smoothing per frame (3 cm box noise at 15 FPS -> ~0.2 m/s left)
        self.v_user_min = 0.2          # below this the user counts as standing (no feed-forward)
        self.h_default = height_m      # used until a good H reading arrives
        self.head_m = 1.65             # user's head (turban) height above the floor; set per user
        self.h_src, self.h_time = "default", None

    def set_drone_height(self, H, t=None):
        """21.12: feed the DJI Fly 'H' reading (metres above the TAKE-OFF point, full screen only, h_reader.py) here
        every time session.py reads it (~every 2 s). The controller turns it into the camera height above the user's
        head. Bad readings are ignored and the last good value is kept. Assumes the user stands on the take-off floor.
        Returns True if the reading was used."""
        if H is None:
            return False
        above = H - self.head_m
        if not (0.3 <= above <= 8.0):          # drone below / at head height, or an OCR misread -> do not trust it
            return False
        self.h = above if self.h_src == "default" else self.h + 0.5 * (above - self.h)   # smooth the 0.1 m OCR steps
        self.h_src, self.h_time = "H screen", t
        return True

    def set_drone_speed(self, hs, t=None):
        """21.12: feed the HORIZONTAL speed DJI Fly prints (m/s, full screen, screen_telemetry.py) here whenever it is
        read. The screen gives the size of the speed, not its direction, so the direction stays the model's (our own
        commands); only the size is corrected. This fixes a wrong guess of the speed-up lag or of the speed table.
        Returns True if the reading was used."""
        if hs is None or not (0.0 <= hs <= 16.0):
            return False
        m = math.hypot(*self.v_est)
        if m >= 0.05:
            k = (m + 0.7 * (hs - m)) / m                      # move 70 % toward the reading (it is 0.1 m/s steps)
            self.v_est = [v * k for v in self.v_est]
        elif hs >= 0.2 and self.hist:                        # model says 'still' but it moves: take the last command's direction
            tx, ty = self.hist[-1][1], self.hist[-1][2]
            n = math.hypot(tx, ty)
            if n > 0:
                self.v_est = [hs * tx / n, hs * ty / n]
        self.hs_time = t
        return True

    def metres(self, cx, cy, width_px=1080):
        """user offset from the point under the camera, metres on the head plane (+x right, +y behind = low in picture)."""
        f = F_PX_1080 * width_px / 1080.0
        return (cx - 0.5) * width_px / f * self.h, (cy - 0.5) * width_px / f * self.h  # same focal length both ways

    def _model(self, t):
        """drone speed now from our own past commands: delay, then a first-order lag."""
        dt = 0.0 if self.t_last is None else max(0.0, t - self.t_last)
        old = [x for x in self.hist if x[0] <= t - self.delay]
        tgt = old[-1][1:] if old else (0.0, 0.0)
        k = 1.0 - math.exp(-dt / self.lag) if dt > 0 else 0.0
        self.v_est = [v + (g - v) * k for v, g in zip(self.v_est, tgt)]
        self.hist = [x for x in self.hist if x[0] > t - self.delay - 1.0] + []
        return self.v_est

    def _axis(self, i, d, v_now, dt, table, dead=None):
        """distance d (m, signed, as seen in the picture = DELAY_S old) -> (stick, asked m/s).
        dead = this axis' share of the ROUND dead zone (21.12 fix, see step()); None = the old square one."""
        dead = self.dead if dead is None else dead
        # user's own ground speed = how fast the offset changes + how fast the drone moves (smoothed, small = 0)
        if self.d_prev[i] is not None and dt > 0:
            raw = (d - self.d_prev[i]) / dt + v_now
            self.v_user[i] += self.alpha * (raw - self.v_user[i])
        self.d_prev[i] = d
        vu = self.v_user[i] if (self.match_walk and abs(self.v_user[i]) >= self.v_user_min) else 0.0
        d = d + (vu - v_now) * self.delay                        # where the user is NOW (the picture is 0.55 s old)
        if abs(d) <= dead:
            want = vu                                            # on top of him: just move with him
        else:
            want = vu + math.copysign(self.gain * (abs(d) - dead), d)
        if self.brake and abs(d) > dead:
            closing = (v_now - vu) * math.copysign(1.0, d)       # how fast the gap shrinks
            if closing > 0 and closing * (self.delay + self.lag) >= abs(d) - dead:
                want = vu                                        # brake early: the gap closes by itself
        want = max(-self.v_max, min(self.v_max, want))
        if abs(want) < 0.05:
            self.phase[i] = 0.0
            return 0.0, 0.0
        v_pulse = speed_of(self.pulse, table)
        if abs(want) >= v_pulse:
            return stick_for(want, table), want
        duty = abs(want) / v_pulse                               # slow speed = short pulses at the pulse stick
        self.phase[i] = (self.phase[i] + dt) % self.period
        on = self.phase[i] < duty * self.period
        return (math.copysign(self.pulse, want) if on else 0.0), want

    def step(self, t, cx, cy, width_px=1080):
        """t = seconds, (cx, cy) = user box centre as share of the picture, or None when the user is not seen.
        Returns (side_stick, fwd_stick, info). fwd > 0 = forward = toward the TOP of the picture (camera -90)."""
        dt = 0.0 if self.t_last is None else max(0.0, t - self.t_last)
        v = self._model(t)
        self.t_last = t
        if cx is None:
            self.hist.append((t, 0.0, 0.0))
            return 0.0, 0.0, {"why": "not seen - hover"}
        dx, dy = self.metres(cx, cy, width_px)
        # 21.12 fix (found in the simulator video): a SQUARE dead zone (0.15 m per axis, + the 0.05 m/s cut = ~0.2 m)
        # left the drone parked up to ~0.28 m off the user on the diagonal. ROUND dead zone: nothing only when the
        # total distance r <= dead; outside it each axis gets its share, so the drone flies straight at the user.
        r = math.hypot(dx, dy)
        sx, sy = (self.dead * abs(dx) / r, self.dead * abs(dy) / r) if r > 1e-6 else (self.dead, self.dead)
        side, vs = self._axis(0, dx, v[0], dt, SIDE_MAP, sx)
        fwd, vf = self._axis(1, -dy, v[1], dt, FWD_MAP, sy)          # user low in the picture = behind -> fly back
        self.hist.append((t, speed_of(side, SIDE_MAP), speed_of(fwd, FWD_MAP)))
        return side, fwd, {"dx_m": round(dx, 2), "dy_m": round(dy, 2), "want": (round(vs, 2), round(vf, 2)),
                           "v_est": (round(v[0], 2), round(v[1], 2)), "h_m": round(self.h, 2), "h_src": self.h_src}
