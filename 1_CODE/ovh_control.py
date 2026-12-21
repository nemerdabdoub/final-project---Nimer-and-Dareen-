"""15.12: overhead (camera -90) slide push from the user's offset in the picture. One place, so it can be tested alone.
e    = offset from the picture centre, share of the picture (-0.5 .. 0.5)
dead = no push inside +-dead (stops jitter around the centre)
k    = gain, mx = max stick (cap)
mn   = MINIMUM push (dead-zone compensation, 15.12): the Neo ignores sticks below ~0.10, so with mn > 0 any offset
       outside the dead band starts at mn and grows with k. mn = 0 = the old rule (push = k * (|e| - dead))."""


def ovh_push(e, k, dead, mx, mn=0.0):
    if abs(e) <= dead:
        return 0.0
    s = 1.0 if e > 0 else -1.0
    p = mn + k * (abs(e) - dead)
    return s * min(p, mx)


class OvhPD:
    """16.12 (after test S): D term = brake. Test S measured 0.5-0.7 m/s at sticks 0.20-0.25; with the 0.55 s loop delay the
    drone keeps going ~0.3 m after the user is already centred -> overshoot. The D term looks at how FAST the offset shrinks
    (rate = de/dt, smoothed) and takes push away while the drone is closing in:  push = P(e) - kd * rate  (same sign as P only).
    - closing in fast (e shrinking)  -> push smaller, down to 0 = coast/stop early (sticks below ~0.15 do nothing anyway)
    - user walking away (e growing)  -> push bigger (capped at mx) = catches up sooner
    - never flips the sign: a reverse push from noise would shake; braking = stop pushing early.
    kd = 0 -> exactly ovh_push (old behaviour). One object per axis (side, fwd). Picture gaps > 0.5 s reset the rate."""

    def __init__(self, k, dead, mx, mn=0.0, kd=0.0, smooth=0.5, hyst=0.0, pred=0.0, ki=0.0):
        self.ki, self.out_since, self.t_now = ki, None, None   # 19.12 late: STUCK RAMP (I term), 0 = off
        self.k, self.dead, self.mx, self.mn, self.kd, self.smooth = k, dead, mx, mn, kd, smooth
        self.pred, self.hist = pred, []   # 19.12 PREDICTIVE BRAKING (review): push on where the offset WILL be in pred s
        self.hyst, self.resting = hyst, True   # 18.12 HYSTERESIS (review: min 0.18 vs cap 0.25 = almost on/off + 0.55 s delay
        #   = swinging): once stopped inside the dead band, start pushing again only beyond dead + hyst. hyst 0 = old behaviour
        self.prev = None        # (t, e)
        self.rate = 0.0

    def reset(self):
        self.prev, self.rate, self.hist = None, 0.0, []
        self.out_since = None

    def _slope(self, e, t):
        """19.12: rate of the offset = least-squares slope over the last 5 pictures (real timestamps), not 2 noisy ones.
        A picture gap > 0.5 s (lost / re-found) starts again -> no false speed spike after re-lock."""
        if self.hist and not 0 < t - self.hist[-1][0] <= 0.5:
            self.hist = []
        self.hist = [h for h in (self.hist + [(t, e)])[-5:] if t - h[0] <= 0.6]   # review: 5 pictures AND at most 0.6 s
        if len(self.hist) < 3:
            return 0.0
        n = len(self.hist)
        mt = sum(h[0] for h in self.hist) / n
        me = sum(h[1] for h in self.hist) / n
        den = sum((h[0] - mt) ** 2 for h in self.hist)
        return 0.0 if den <= 0 else sum((h[0] - mt) * (h[1] - me) for h in self.hist) / den

    def update(self, e, t):
        self.t_now = t
        if self.pred > 0:              # 19.12 PREDICTIVE BRAKING: e_pred = e + pred * slope; never a reverse push (only coast)
            ep = e + self.pred * self._slope(e, t)
            if ep * e <= 0:
                self.resting = True       # coasting counts as resting for the hysteresis
                return 0.0
            return self._out(ep)          # review: same hysteresis / caps as before (kd uses self.rate = 0 here)
        if self.prev is not None and 0 < t - self.prev[0] <= 0.5:
            r = (e - self.prev[1]) / (t - self.prev[0])
            self.rate = self.smooth * self.rate + (1 - self.smooth) * r
        else:
            self.rate = 0.0
        self.prev = (t, e)
        return self._out(e)

    def _out(self, e):
        """P + brake for offset e with the current rate (split out 17.12 so OvhFF can feed a predicted offset)"""
        p = ovh_push(e, self.k, self.dead, self.mx, self.mn)
        if self.hyst > 0:
            if p == 0.0:
                self.resting = True
            elif self.resting and abs(e) < self.dead + self.hyst:
                p = 0.0                              # still resting: small jitter just outside the dead band -> no push
            else:
                self.resting = False
        if self.ki > 0:   # 19.12 late STUCK RAMP: outdoors a 0.18 push (Neo dead edge 0.16) closed the gap at only 0-0.3 m/s,
            # about the same as the wind drift (0.04-0.20 m/s) -> she rested 0.5-0.8 m off. While the offset stays OUTSIDE the
            # dead band on the same side, add ki per second (= an integral term with anti-windup: reset inside the band / side change)
            side = 1 if e > 0 else -1
            if p == 0.0 or self.t_now is None:
                self.out_since = None
            else:
                if self.out_since is None or self.out_since[1] != side:
                    self.out_since = (self.t_now, side)
                p = side * min(self.mx, abs(p) + self.ki * (self.t_now - self.out_since[0]))
        if p == 0.0 or self.kd <= 0:
            return p
        s = 1.0 if p > 0 else -1.0
        mag = abs(p) + self.kd * self.rate * s      # closing in: rate has the opposite sign of e -> mag shrinks (brake)
        return s * max(0.0, min(mag, self.mx))


# 16.12 evening (Dareen): FEED-FORWARD = prediction for a WALKING user. The PD only reacts to the offset it sees (0.55 s old),
# so a walker always stays ahead. Here we estimate the user's REAL speed on the floor and send the stick that gives that speed
# (from test S 16.12), plus the PD correction on top:
#   v_user (m/s) = how fast the offset changes x picture width in metres  +  how fast the drone itself moves (model of test S)
#   push = stick_for(v_user)  +  PD(e)          (capped at mx)
# S curve 16.12 (hall + low room): stick 0.16 -> 0, 0.20 -> 0.5, 0.25 -> 0.65, 0.40 -> 0.8-1.4 m/s (we use the low values = safe).
S_STICK = [0.0, 0.16, 0.20, 0.25, 0.40]
S_SPEED = [0.0, 0.0, 0.50, 0.65, 0.80]


def s_speed(stick):
    a = abs(stick)
    for i in range(1, len(S_STICK)):
        if a <= S_STICK[i]:
            f = (a - S_STICK[i - 1]) / (S_STICK[i] - S_STICK[i - 1])
            v = S_SPEED[i - 1] + f * (S_SPEED[i] - S_SPEED[i - 1])
            return v if stick >= 0 else -v
    return S_SPEED[-1] if stick >= 0 else -S_SPEED[-1]


def s_stick(v):
    """inverse of the S curve: stick needed for v m/s (0 below 0.25 m/s = stand still, no tiny pushes)"""
    a = abs(v)
    if a < 0.25:
        return 0.0
    for i in range(2, len(S_SPEED)):
        if a <= S_SPEED[i]:
            f = (a - S_SPEED[i - 1]) / (S_SPEED[i] - S_SPEED[i - 1])
            st = S_STICK[i - 1] + f * (S_STICK[i] - S_STICK[i - 1])
            return st if v >= 0 else -st
    return S_STICK[-1] if v >= 0 else -S_STICK[-1]


class OvhFF(OvhPD):
    """PD + feed-forward. width_m = picture width (this axis) on the floor in metres (side: ~1.57 x height; fwd: ~0.88 x height).
    kff = how much of the predicted stick to use (1.0 = all, 0 = plain OvhPD). TAU = speed lag of the drone (test S ~0.4 s)."""
    TAU = 0.4

    def __init__(self, k, dead, mx, mn=0.0, kd=0.0, smooth=0.5, kff=1.0, width_m=4.0, lead=0.0, hyst=False):
        super().__init__(k, dead, mx, mn, kd, smooth)
        self.kff, self.width_m = kff, width_m
        # 17.12 (test 4L, after the Gemini review): lead = seconds to look AHEAD (loop delay 0.55 s): the PD acts on where the
        # offset WILL be, e + rate * lead. hyst = smart stop B only once the drone is clearly past him (|e| > dead), so noise
        # around the centre cannot switch the prediction on/off every frame. lead 0 + hyst False = exactly 4P.
        self.lead, self.hyst = lead, hyst
        self.v_drone, self.v_user, self.last_cmd, self.t_last = 0.0, 0.0, 0.0, None

    def reset(self):
        super().reset()
        self.v_drone = self.v_user = self.last_cmd = 0.0
        self.t_last = None

    def update(self, e, t):
        dt = 0.0 if self.t_last is None else t - self.t_last
        if 0 < dt <= 0.5:                                   # drone speed model: lag toward the speed of the last stick
            self.v_drone += (s_speed(self.last_cmd) - self.v_drone) * min(1.0, dt / self.TAU)
        elif dt > 0.5:
            self.v_drone, self.v_user = 0.0, 0.0
        self.t_last = t
        pd = super().update(e, t)                           # also updates self.rate (offset change per s, smoothed)
        if self.lead > 0:                                   # 17.12 look-ahead: PD on the predicted offset
            pd = self._out(e + self.rate * self.lead)
        v_u = self.rate * self.width_m + self.v_drone       # user's speed on the floor (m/s)
        a = 0.4 if abs(v_u) > abs(self.v_user) else 0.8     # 16.12 smart stop A: speed estimate rises slowly, DROPS FAST
        self.v_user = (1 - a) * self.v_user + a * v_u
        ff = self.kff * s_stick(self.v_user)
        if e * ff < 0 and (not self.hyst or abs(e) > self.dead):   # smart stop B: the drone is already PAST him -> no prediction
            ff = 0.0                                        # (sim 0.7 m/s walk+stop: centred 58 -> 83 %, overshoot 19 -> 15 cm)
        cmd = ff + pd
        cmd = max(-self.mx, min(self.mx, cmd))
        self.last_cmd = cmd
        return cmd


class OvhMW:
    """18.12 night (Gemini + ChatGPT deliberation, candidate B = pure MOVE-AND-WAIT). The Neo cannot fly slowly (stick 0.15 -> 0,
    0.20 -> 0.5 m/s, test S) and sees 0.55 s late, so a continuous push keeps going ~0.3 m after the user is centred = swing.
    Instead: ONE sized push, then sticks 0 and WAIT until the picture has caught up (delay 0.55 + braking ~0.2 = settle 0.75 s),
    then look again. Distance of one push = speed x time  ->  time = k * error_m / v   (k < 1 = aim short on purpose).
      WAIT  : |e| inside dead -> 0.   outside -> start a PULSE
      PULSE : stick +-stick for dur s (dur = clamp(k * |e_m| / v, tmin, tmax)); nothing can interrupt it
      SETTLE: stick 0 for settle s; nothing can interrupt it (that is the whole point)
    Picture gap > GAP_S (user lost) -> stick 0 and SETTLE; on re-find it may push again at once after the settle
    (ChatGPT round 3: never require 'already centred' before it is allowed to correct). e in the session's units;
    m_per_unit converts to ground metres (side R_SIDE 6.33, fwd R_FWD 4.11 at 3.5 m / -60)."""
    GAP_S = 0.5

    def __init__(self, dead_m, m_per_unit, stick=0.20, v=0.50, k=0.65, settle=0.75, tmin=0.12, tmax=0.60):
        self.dead_m, self.mpu, self.stick, self.v, self.k = dead_m, m_per_unit, stick, v, k
        self.settle, self.tmin, self.tmax = settle, tmin, tmax
        self.state, self.t_state, self.dur, self.cmd, self.t_last = "WAIT", 0.0, 0.0, 0.0, None
        self.pulses = 0

    def reset(self):
        self.state, self.t_last = "WAIT", None

    def update(self, e, t):
        if self.t_last is not None and t - self.t_last > self.GAP_S:
            self.state, self.t_state = "SETTLE", t                  # lost for a while: stop, wait, then re-measure
        self.t_last = t
        if self.state == "PULSE":
            if t - self.t_state < self.dur:
                return self.cmd
            self.state, self.t_state = "SETTLE", t
        if self.state == "SETTLE":
            if t - self.t_state < self.settle:
                return 0.0
            self.state = "WAIT"
        if abs(e) * self.mpu <= self.dead_m:              # dead band in GROUND METRES (0.30 m = same at every height)
            return 0.0
        s = 1.0 if e > 0 else -1.0
        self.dur = max(self.tmin, min(self.tmax, self.k * abs(e) * self.mpu / self.v))
        self.cmd, self.state, self.t_state = s * self.stick, "PULSE", t
        self.pulses += 1
        return self.cmd
