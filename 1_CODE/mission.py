"""20.12 (Dareen) TRACK B, step B0: the MISSION STATE MACHINE (logic only - never sends sticks).

One owner of mission decisions. Every tick it gets what the drone knows NOW (Obs) and returns what to do (Decision):
which state, whether FOLLOW may run, what to SAY to the user, and why. The follow controller (session.py / ovh_control.py)
stays separate: the mission only says "follow allowed: yes / no". Guidance never moves the drone.

States:  IDLE -> ACQUIRE -> FOLLOW -> PLAN -> GUIDE -> ARRIVED
         any of them -> PAUSED (stale picture, user not confirmed / lost, target lost, no path) -> back after 1 s of good data
         PAUSED too long, or manual abort -> ABORT (stays; no automatic resume)
Coordinates: metres on the floor, ONE frame per tick (sim: world; real: drone-relative from guide.to_ground). User and target
come from the SAME picture (guide.py rule), so no odometry is needed for the vector user -> target.
Path: rrt_star_sim RRT* on the known obstacle map (walking path for the USER, 0.4 m from obstacles); open floor -> straight.
    python mission.py          self-test (scripted state sequences)"""
import math
from dataclasses import dataclass, field

FRESH_S = 0.6          # a fact older than this is not used for an instruction (guide.py FRESH_S)
CONFIRM_TICKS = 3      # user confirmed this many ticks in a row -> acquired (like START_FRAMES)
RESUME_S = 1.0         # PAUSED -> continue only after this long of good data
PAUSE_MAX_S = 30.0     # PAUSED longer -> ABORT (pilot lands)
TARGET_MISS_S = 2.0    # target not seen this long during GUIDE -> pause (one dropped frame is normal)
ARRIVE_M = 0.5         # GOAL: user within this of the target ...
ARRIVE_IN = 0.40       # ... DECLARED only when the measured median is within this (margin for ~0.1 m position noise;
                       #     20.12 sim: 0.50 gave 1 false arrival at 0.52 m true)
ARRIVE_HOLD_S = 1.5    # ... for this long -> ARRIVED
FOLLOW_SETTLE_S = 2.0  # follow this long with a fresh target in view before planning
OFF_PATH_M = 1.0       # user this far from the path -> replan
LOOKAHEAD_M = 0.8      # next waypoint = first path point farther than this from the user
EXPLORE_AFTER_S = 4.0   # followed this long and still no target in view -> EXPLORE (ask her to walk forward)
EXPLORE_MAX_S = 45.0   # no target after this long of EXPLORE -> ABORT (battery; pilot lands). TUNE after a flight
SAY_GAP_S = 3.0        # instructions at most every 3 s (Stop / pause lines may come sooner: 1.5 s)

IDLE, ACQUIRE, FOLLOW, EXPLORE, PLAN, GUIDE, PAUSED, ARRIVED, ABORT = "IDLE ACQUIRE FOLLOW EXPLORE PLAN GUIDE PAUSED ARRIVED ABORT".split()


@dataclass
class Obs:
    t: float
    frame_age: float = 0.0               # s since the newest NEW camera picture (freeze -> grows)
    user_xy: tuple = None                # floor position of the user's feet (m) or None
    user_ok: bool = False                # identity confirmed THIS tick (turban + lock), not just "a person"
    others: int = 0                      # other people in view (ambiguity)
    target_xy: tuple = None              # floor position of the target marker (m) or None
    authorized: bool = True              # operator OK to run the mission
    abort: bool = False                  # manual abort (Esc / FORCE_LAND / pilot)
    frame: str = "world"                 # coordinate frame of user_xy: 'world'/'marker' = same as the target; 'drone' =
                                         # drone-relative (marker not in the picture) -> presence only, never for a path


@dataclass
class Decision:
    state: str
    follow: bool = False                 # may the follow controller send sticks this tick?
    say: str = None                      # voice line (None = silent)
    waypoint: tuple = None
    reason: str = ""


def words(dx, dy):
    """same voice lines as guide.py (imported lazily so this file has no camera dependencies)"""
    import guide
    return guide.words(dx, dy)


def straight_or_rrt(start, goal, obstacles, seed=0):
    """walking path start -> goal. No obstacles -> straight line. Else RRT* (rrt_star_sim) on a map around both points.
    Returns a list of (x, y) or None (no path)."""
    if not obstacles:
        return [tuple(start), tuple(goal)]
    import numpy as np
    import rrt_star_sim as R
    pad = 3.0
    x0, y0 = min(start[0], goal[0]) - pad, min(start[1], goal[1]) - pad
    w = R.World.__new__(R.World)
    w.W, w.H = max(start[0], goal[0]) + pad - x0, max(start[1], goal[1]) + pad - y0
    w.start, w.goal, w.name = (start[0] - x0, start[1] - y0), (goal[0] - x0, goal[1] - y0), "mission"
    w.rects = np.array([(a - x0, b - y0, c - x0, d - y0) for a, b, c, d in obstacles], float)
    w.big = w.rects + np.array([-R.SAFETY, -R.SAFETY, R.SAFETY, R.SAFETY])
    if not (w.free_pts(np.array([w.start])).all() and w.free_pts(np.array([w.goal])).all()):
        return None                      # start or goal inside an obstacle (+ safety) -> no valid path
    if w.free_seg(w.start, w.goal):
        return [tuple(start), tuple(goal)]
    rng = np.random.default_rng(seed)
    path, _ = R.plan(w, rng, star=True)
    if not path:
        return None
    path = R.smooth(w, path, rng)
    return [(p[0] + x0, p[1] + y0) for p in path]


class Mission:
    def __init__(self, obstacles=(), planner=straight_or_rrt):
        self.state, self.obstacles, self.planner = IDLE, list(obstacles), planner
        self.log = []                    # (t, from, to, reason)
        self.n_ok = 0
        self.paused_from = self.pause_t0 = self.good_since = None
        self.t_user = self.t_target = -1e9
        self.t_seen = -1e9                # user confirmed in ANY frame (presence); t_user = position usable with the target
        self.user = self.target = None
        self.path = None
        self.plan_target = None
        self.nopath_since = None         # first 'no path' of this run (kept across retries -> abort after PAUSE_MAX_S)
        self.follow_since = self.explore_since = None
        self.arrive_since = None
        self.dists = []                  # (t, user-target distance) of the last second -> median (noise-proof arrival)
        self.t_said, self.last_said = -1e9, None
        self.unsafe = 0                  # instructions given while data was not valid (must stay 0; checked by tests)

    # ---------- helpers
    def _go(self, t, new, why):
        if new != self.state:
            self.log.append((round(t, 2), self.state, new, why))
            self.state = new

    def _say(self, t, line, urgent=False):
        if line is None:
            return None
        if line == self.last_said and t - self.t_said < (SAY_GAP_S + 0.5):
            return None
        if t - self.t_said < (1.5 if urgent else SAY_GAP_S):
            return None
        self.t_said, self.last_said = t, line
        return line

    def _problem(self, o):
        """why the data is NOT good enough to act on (None = all good)"""
        if o.frame_age > FRESH_S:
            return "stale picture"
        if o.t - self.t_seen > FRESH_S:
            return "user not seen"
        if self.state in (PLAN, GUIDE) or (self.state == PAUSED and self.paused_from in (PLAN, GUIDE)):
            if self.user is None or o.t - self.t_user > FRESH_S:
                return "user and target not in one picture"
            if self.target is None or o.t - self.t_target > TARGET_MISS_S:
                return "target not seen"
        return None

    def _waypoint(self):
        """next path point IN ORDER: skip points she has reached (within LOOKAHEAD_M); never go back to a passed one.
        20.12 BUG (mission_sim S3): 'first point farther than 0.8 m' picked the corner BEHIND her -> back/forward loop."""
        while self.wp_i < len(self.path) - 1 and math.dist(self.path[self.wp_i], self.user) <= LOOKAHEAD_M:
            self.wp_i += 1
        if self.wp_i == len(self.path) - 1:
            return self.target              # last leg: the NEWEST target position, not the one planned on
        return self.path[self.wp_i]

    def _off_path(self):
        best = math.inf
        for a, b in zip(self.path, self.path[1:]):
            ax, ay, bx, by = *a, *b
            L2 = (bx - ax) ** 2 + (by - ay) ** 2
            u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((self.user[0] - ax) * (bx - ax) + (self.user[1] - ay) * (by - ay)) / L2))
            best = min(best, math.dist(self.user, (ax + u * (bx - ax), ay + u * (by - ay))))
        return best

    # ---------- one tick
    def step(self, o: Obs) -> Decision:
        t = o.t
        # facts: only CONFIRMED user positions are kept (an unconfirmed person never becomes "the user")
        same = o.frame != "drone"                          # 20.12 REPLAY BUG: drone-frame user + marker-frame target = nonsense
        if o.user_xy is not None and o.user_ok and o.others == 0:
            self.t_seen = t
            if same:
                self.user, self.t_user = tuple(o.user_xy), t
        elif (o.user_xy is not None and o.user_ok and o.others > 0 and same and self.user is not None
              and math.dist(o.user_xy, self.user) < 0.8):
            self.user, self.t_user, self.t_seen = tuple(o.user_xy), t, t   # others in view: accept only where she just was
        if o.target_xy is not None and o.frame_age <= FRESH_S:
            self.target, self.t_target = tuple(o.target_xy), t

        if self.state == ABORT:
            return Decision(ABORT, reason="aborted - pilot has control")
        if o.abort:
            self._go(t, ABORT, "manual abort")
            return Decision(ABORT, say=self._say(t, "Stop. Mission aborted.", urgent=True), reason="manual abort")
        if not o.authorized:
            if self.state != IDLE:
                self._go(t, PAUSED if self.state not in (IDLE, ARRIVED) else self.state, "not authorized")
            return Decision(self.state, reason="not authorized")
        if self.state == ARRIVED:
            return Decision(ARRIVED, follow=self._problem(o) is None, reason="arrived")

        if self.state == IDLE:
            self._go(t, ACQUIRE, "start")

        if self.state == ACQUIRE:
            self.n_ok = self.n_ok + 1 if (o.user_xy is not None and o.user_ok and o.others == 0 and o.frame_age <= FRESH_S) else 0
            if self.n_ok >= CONFIRM_TICKS:
                self._go(t, FOLLOW, "user confirmed")
                self.follow_since = t
            else:
                why = "two people - waiting" if o.others else "looking for the user"
                return Decision(ACQUIRE, say=self._say(t, "Stand alone under me, please." if o.others else None), reason=why)

        bad = self._problem(o)
        if self.state == PAUSED:
            if bad:
                self.good_since = None
                if t - self.pause_t0 > PAUSE_MAX_S:
                    self._go(t, ABORT, f"paused > {PAUSE_MAX_S:.0f} s ({bad})")
                    return Decision(ABORT, say=self._say(t, "I lost you. Stay where you are. Landing.", urgent=True), reason="pause timeout")
                line = {"user not seen": "Stop. I can't see you. Come back under me.",
                        "target not seen": "Stop. I can't see the target.",
                        "user and target not in one picture": "Stop. Please wait.",
                        "stale picture": "Stop. Please wait."}.get(bad, "Stop. Please wait.")
                return Decision(PAUSED, say=self._say(t, line, urgent=True), reason=bad)
            self.good_since = self.good_since if self.good_since is not None else t
            if t - self.good_since < RESUME_S:
                return Decision(PAUSED, follow=True, reason="good data again - checking")
            back = FOLLOW if self.paused_from in (ACQUIRE, FOLLOW, EXPLORE) else PLAN    # after a pause: plan again (she moved)
            self._go(t, back, "data good again")
            self.follow_since = t
        elif bad:
            self.paused_from, self.pause_t0, self.good_since = self.state, t, None
            self._go(t, PAUSED, bad)
            return Decision(PAUSED, say=self._say(t, "Stop. Please wait.", urgent=True), reason=bad)

        if self.state == FOLLOW:
            if (self.target is not None and t - self.t_target <= FRESH_S and t - self.t_user <= FRESH_S
                    and t - self.follow_since >= FOLLOW_SETTLE_S):
                self._go(t, PLAN, "target in view")
            elif t - self.follow_since >= EXPLORE_AFTER_S:
                self._go(t, EXPLORE, f"no target after {EXPLORE_AFTER_S:.0f} s of following")
                self.explore_since = t
            else:
                return Decision(FOLLOW, follow=True, reason="following, waiting for the target")

        if self.state == EXPLORE:                # target not in the picture: she walks forward SLOWLY, the drone follows her
            if self.target is not None and t - self.t_target <= FRESH_S and t - self.t_user <= FRESH_S:
                self._go(t, PLAN, "target found while exploring")
            elif t - self.explore_since > EXPLORE_MAX_S:
                self._go(t, ABORT, f"target not found in {EXPLORE_MAX_S:.0f} s of exploring")
                return Decision(ABORT, say=self._say(t, "I can't find the target. Stay where you are. Landing.", urgent=True), reason="explore timeout")
            else:
                first = t - self.explore_since < SAY_GAP_S     # first line also fixes the direction frame (STATE.md point 2)
                line = "Face away from me, then walk forward slowly." if first else "Keep walking forward slowly."
                return Decision(EXPLORE, follow=True, say=self._say(t, line), reason="exploring for the target")

        if self.state == PLAN:
            self.path = self.planner(self.user, self.target, self.obstacles)
            self.plan_target = self.target
            if self.path is None:
                self.nopath_since = t if self.nopath_since is None else self.nopath_since
                if t - self.nopath_since > PAUSE_MAX_S:
                    self._go(t, ABORT, f"no path for {PAUSE_MAX_S:.0f} s")
                    return Decision(ABORT, say=self._say(t, "I can't find a way. Stay where you are. Landing.", urgent=True), reason="no path timeout")
                self.paused_from, self.pause_t0, self.good_since = PLAN, t, None
                self._go(t, PAUSED, "no path")
                return Decision(PAUSED, follow=True, say=self._say(t, "Stop. I can't find a way. Please wait.", urgent=True), reason="no path")
            self.arrive_since, self.nopath_since = None, None
            self.path = [(float(x), float(y)) for x, y in self.path]
            self.wp_i = 1
            self._go(t, GUIDE, f"path {len(self.path)} points")

        if self.state == GUIDE:
            d_now = math.dist(self.user, self.target)
            self.dists = [x for x in self.dists if t - x[0] <= 1.0] + [(t, d_now)]
            d = sorted(x[1] for x in self.dists)[len(self.dists) // 2]     # 20.12 sim S5: noise around 0.5 m restarted the hold forever
            if d <= ARRIVE_IN:
                self.arrive_since = self.arrive_since if self.arrive_since is not None else t
                if t - self.arrive_since >= ARRIVE_HOLD_S:
                    self._go(t, ARRIVED, f"user {d:.2f} m from the target for {ARRIVE_HOLD_S} s")
                    return Decision(ARRIVED, follow=True, say=self._say(t, "You have arrived.", urgent=True), reason="arrived")
                return Decision(GUIDE, follow=True, say=self._say(t, "Stop. You are at the target.", urgent=True), reason="at target - holding")
            self.arrive_since = None
            if math.dist(self.target, self.plan_target) > 0.5 or self._off_path() > OFF_PATH_M:
                self._go(t, PLAN, "target moved" if math.dist(self.target, self.plan_target) > 0.5 else "user off the path")
                return self.step(o)
            wp = self._waypoint()
            if self._problem(o):                 # defensive: never instruct on bad data (counted, must stay 0)
                self.unsafe += 1
            dx, dy = wp[0] - self.user[0], wp[1] - self.user[1]
            line = words(dx, dy)
            if line.startswith("Stop"):          # 0.40-0.50 m: not declared yet -> a small step, never a dead stop
                line = ("One small step " + ("forward." if dy > 0 else "back.")) if abs(dy) >= abs(dx) else \
                       ("One small step " + ("right." if dx > 0 else "left."))
            return Decision(GUIDE, follow=True, waypoint=wp, say=self._say(t, line), reason=f"to waypoint, {d:.1f} m left")
        return Decision(self.state, reason="?")


def _selftest():
    ok = True
    def run(seq, obstacles=()):
        m = Mission(obstacles)
        out = [m.step(o) for o in seq]
        return m, out
    T = lambda i: i * 0.1
    good = lambda i, u=(0, 0), tg=(0, 4): Obs(T(i), user_xy=u, user_ok=True, target_xy=tg)
    # 1 nominal: acquire -> follow -> plan -> guide
    m, out = run([good(i) for i in range(40)])
    ok &= [s for _, _, s, _ in m.log][:4] == [ACQUIRE, FOLLOW, PLAN, GUIDE]; print("1 nominal:", [x[2] for x in m.log], out[-1].say or out[-1].reason)
    # 2 two people at start -> never acquires, asks to stand alone
    m, out = run([Obs(T(i), user_xy=(0, 0), user_ok=True, others=1) for i in range(30)])
    ok &= m.state == ACQUIRE and any(d.say for d in out); print("2 two people:", m.state, [d.say for d in out if d.say])
    # 3 user lost during guide -> PAUSED, no instruction while lost, then back
    seq = [good(i) for i in range(40)] + [Obs(T(i), target_xy=(0, 4)) for i in range(40, 60)] + [good(i) for i in range(60, 100)]
    m, out = run(seq)
    lost = out[47:60]
    ok &= all(d.state == PAUSED and not d.follow for d in lost) and m.state == GUIDE and m.unsafe == 0
    print("3 lost+back:", [x[2] + ':' + x[3] for x in m.log])
    # 4 frozen picture -> pause
    m, out = run([good(i) for i in range(40)] + [Obs(T(i), frame_age=1.0 + T(i - 40), user_xy=(0, 0), user_ok=True, target_xy=(0, 4)) for i in range(40, 50)])
    ok &= m.state == PAUSED and m.log[-1][3] == "stale picture"; print("4 freeze:", m.log[-1])
    # 5 manual abort is final
    m, out = run([good(i) for i in range(30)] + [Obs(3.0, abort=True)] + [good(i) for i in range(31, 60)])
    ok &= m.state == ABORT and all(d.state == ABORT and not d.follow for d in out[30:]); print("5 abort:", m.state)
    # 6 arrival only after holding 1.5 s within 0.5 m
    seq = [good(i, u=(0, 0)) for i in range(30)] + [good(i, u=(0, 3.8)) for i in range(30, 60)]
    m, out = run(seq)
    ok &= m.state == ARRIVED; print("6 arrive:", m.log[-1])
    # 7 blocked target (inside an obstacle) -> no path -> PAUSED, then ABORT after 30 s
    m, out = run([good(i) for i in range(30)] + [good(i) for i in range(30, 360)], obstacles=[(-1, 3.5, 1, 4.5)])
    ok &= m.state == ABORT and any("no path" in x[3] for x in m.log); print("7 no path:", [x[3] for x in m.log][-3:])
    # 8 obstacle between -> RRT* path around it
    m, out = run([good(i) for i in range(40)], obstacles=[(-0.6, 1.5, 0.6, 2.5)])
    ok &= m.path is not None and len(m.path) > 2; print("8 rrt path:", [tuple(round(c, 1) for c in p) for p in m.path])
    # 9 stranger appears while guiding far from her -> her position is not replaced by his
    seq = [good(i) for i in range(40)] + [Obs(T(i), user_xy=(2.5, 1), user_ok=True, others=1, target_xy=(0, 4)) for i in range(40, 46)]
    m, out = run(seq)
    ok &= m.user == (0, 0); print("9 stranger:", m.user, m.state)
    # 10 target NOT in view at first (EXPLORE: asks her to walk), appears at 12 s -> PLAN -> GUIDE, never instructs on bad data
    nt = lambda i: Obs(T(i), user_xy=(0, 0), user_ok=True)
    m, out = run([nt(i) for i in range(120)] + [good(i, u=(0, 1.0)) for i in range(120, 180)])
    said = [d.say for d in out if d.say]
    ok &= [x[2] for x in m.log][:5] == [ACQUIRE, FOLLOW, EXPLORE, PLAN, GUIDE] and m.unsafe == 0 and \
        said[0] == "Face away from me, then walk forward slowly." and "Keep walking forward slowly." in said
    print("10 explore -> found:", [x[2] + ':' + x[3] for x in m.log][2:5], said[:3])
    # 11 target never appears -> ABORT after EXPLORE_MAX_S (+ the 4 s of FOLLOW), says it
    m, out = run([nt(i) for i in range(700)])
    ok &= m.state == ABORT and "not found" in m.log[-1][3] and any(d.say and "Landing" in d.say for d in out); print("11 explore timeout:", m.log[-1])
    # 12 user lost while exploring -> PAUSED (follow only), then back to FOLLOW/EXPLORE (not PLAN: there is no target)
    seq = [nt(i) for i in range(80)] + [Obs(T(i)) for i in range(80, 100)] + [nt(i) for i in range(100, 160)]
    m, out = run(seq)
    ok &= PAUSED in [x[2] for x in m.log] and m.state in (FOLLOW, EXPLORE) and m.unsafe == 0; print("12 lost while exploring:", [x[2] for x in m.log][-3:], m.state)
    print("mission self-test:", "OK" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    import sys
    sys.exit(0 if _selftest() else 1)
