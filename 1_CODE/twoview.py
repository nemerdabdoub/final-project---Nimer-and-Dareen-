"""
twoview.py - 13.12 (Dareen's idea + review): TWO CAMERA VIEWS from above, switched by events (not a continuous gimbal loop).

Why not a gimbal that follows the user all the time: our gimbal is moved by a finger drag on the DJI Fly screen
(~1.5 s per drag, angle never read back) -> ~2.5 deg/s, while a walking user 1.7 m in front of a drone 3 m up changes
angle by ~15 deg/s. A continuous loop on a 6x slower actuator only lags and hunts. So the camera is a 2-position SWITCH:

  FRONT (-60 deg, start): the camera sees the floor ~0.4-3.8 m IN FRONT (estimated, HFOV 76.1 measured, VFOV ~44,
         height 3 m). YOLO sees a body, not only a hat. The drone follows sideways and FORWARD only - never backs
         (it cannot see behind it; 10.12 pillar crash). If the user comes close he moves to the BOTTOM of the picture:
  -> DOWN (-90 deg): ONE drag down into the hard stop (exactly -90, no guessing). The drone is now above him and
         keeps him centred (the normal from-above follow, which may back up a little: it sees under itself).
         If he walks ahead faster than the drone he leaves at the TOP of the picture:
  -> FRONT: ONE drag up by 30 deg from the stop (the angle is known because it starts from the stop).

Rules against flapping (hysteresis): the two thresholds are far apart (bottom 0.70 / top 0.20 of the picture), the
condition must hold PERSIST_S, then COOLDOWN_S with no switch (picture ~0.5 s late + tracker settles), max MAX_SWITCH per test.
A switch is also asked for when the user was LOST within LOST_WINDOW_S after being seen at that edge (he went under /
ran ahead). Only the locked user (FOLLOWING) counts - a stranger never moves the camera.
During the drag the drone holds still (sticks at zero; one finger on the phone at a time).
"""

FRONT, DOWN = "FRONT", "DOWN"
FRONT_DEG, DOWN_DEG = -60.0, -90.0
LOW_EDGE = 0.62        # FRONT: user centre below this share of the picture height (and box at the bottom edge) = close
BOTTOM_TOUCH = 0.90    # FRONT: box bottom at/below this = feet at the edge
HIGH_EDGE = 0.20       # DOWN: user centre above this = walking ahead out of the top
LOST_LOW, LOST_HIGH = 0.62, 0.30   # last seen centre for the "lost at the edge" rule
PERSIST_S = 0.4
COOLDOWN_S = 3.0
LOST_WINDOW_S = 2.0
STABLE_S = 1.0         # FOLLOWING this long before a 'lost at the edge' switch is believed
MAX_SWITCH = 12
FIND_S = 3.0           # after a switch: this long to find him again (picture late + tracker re-lock)
CREEP_S = 1.5          # then creep this long the way he went (FRONT: forward; DOWN: back - the camera sees under/behind)
CREEP_STICK = 0.10     # slow (max follow stick is 0.15)
DOWN_EMPTY_S = 4.0     # 13.12 shelf test: DOWN and NOBODY seen this long since the switch -> back to FRONT (wider view).
                       # Before: it stayed DOWN, blind, until the end (portrait run 2: 17 s LOST in DOWN).
# LOST PLAN (13.12, "a real tracker", in order): 1 guess where he went from WHERE he vanished (bottom = under/behind,
# top = ahead, middle = YOLO miss -> no switch) -> 2 look there (one drag) -> 3 FIND_S to re-find him -> 4 creep CREEP_S
# slowly the way he went (only where the camera can see) -> 5 hover + voice 'come back' (session) -> 6 give up after
# 20 s and land (session --give-up). Every step stops at once when he is FOLLOWING again.


class TwoView:
    def __init__(self, start_deg=FRONT_DEG):
        self.view = DOWN if start_deg <= -80 else FRONT
        self.front_deg = start_deg if start_deg > -80 else FRONT_DEG
        self.switches = 0
        self.last_switch = -1e9
        self.cond_since = None
        self.last_seen = None          # (t, centre y share) of the last FOLLOWING frame
        self.follow_since = None
        self.off = False               # a failed drag switches the feature off (fail safe)
        self.why = None                # why the last request was made: "edge" (seen at the edge) / "vanished"
        self.busy = False
        self.find_from = None          # time of the last switch that was made because he VANISHED (lost plan)
        self.creep_dir = 0
        self.seen_in_view = True       # 13.12: seen at least once since the last switch?
        self.seen_t = None             # last FOLLOWING frame in this view (DOWN-empty rule)
        self.hold_until = -1e9         # 19.12: 'behind' creep running -> no 'empty' flip before this time

    @property
    def deg(self):
        return DOWN_DEG if self.view == DOWN else self.front_deg

    def drag_deg(self, to_view):
        """degrees to drag (+ up, - down). DOWN: past the stop (the stop makes it exact). FRONT: up from the stop."""
        return -(abs(DOWN_DEG - self.front_deg) + 5.0) if to_view == DOWN else abs(DOWN_DEG - self.front_deg)

    def may_back(self):
        """FRONT: never fly backwards (cannot see behind) - coming close is handled by switching to DOWN."""
        return self.view == DOWN and not self.off   # 13.12 review 2: after a failed drag the angle is unknown -> no backing

    def update(self, now, state, box, H):
        """-> DOWN / FRONT to ask for a switch, or None"""
        if self.off or self.busy or self.switches >= MAX_SWITCH or now - self.last_switch < COOLDOWN_S:
            self.cond_since = None
            if state == "FOLLOWING" and box is not None:
                self._seen(now, box, H)
            else:
                self.follow_since = None    # 13.12 review 2: a gap during the cool-down restarts the 1 s stability count
            return None
        want = None
        self.why = "edge"
        if state == "FOLLOWING" and box is not None:
            cy, bottom = (box[1] + box[3]) / 2 / H, box[3] / H
            self._seen(now, box, H)
            if self.view == FRONT and cy >= LOW_EDGE and bottom >= BOTTOM_TOUCH:
                want = DOWN
            elif self.view == DOWN and cy <= HIGH_EDGE:
                want = FRONT
            if want is None:
                self.cond_since = None
                return None
            if self.cond_since is None:
                self.cond_since = now
            return want if now - self.cond_since >= PERSIST_S else None
        self.follow_since = None
        self.cond_since = None
        self.why = None
        if state != "LOST":
            return None                     # 13.12 review 2: UNSURE (a short gap) is not 'vanished' - wait for LOST
        if self.last_seen is not None and now - self.last_seen[0] <= LOST_WINDOW_S and self.last_seen[2]:
            if self.view == FRONT and self.last_seen[1] >= LOST_LOW:
                self.why = "vanished"
                return DOWN                 # vanished at the bottom = went under the drone
            if self.view == DOWN and self.last_seen[1] <= LOST_HIGH:
                self.why = "vanished"
                return FRONT                # vanished at the top = walked ahead
            if self.view == DOWN and self.last_seen[1] >= LOST_LOW and self.find_from is None:
                self.find_from = now - FIND_S   # 19.12 test 7 run 2: she walked BACK out of the bottom of the DOWN view and
                self.creep_dir = -1             # FRONT (-60) cannot see behind -> stay DOWN, creep back now (no switch)
                self.hold_until = now + CREEP_S + 1.0   # and wait for the creep before the 'empty' rule may flip to FRONT
                self.why = "behind"
                return None
        if (self.view == DOWN and now - self.last_switch >= DOWN_EMPTY_S and now >= self.hold_until
                and (self.seen_t is None or now - self.seen_t >= DOWN_EMPTY_S)):
            self.why = "empty"
            return FRONT                    # nobody under me -> look forward again (no creep: we do not know where he went)
        return None

    def _seen(self, now, box, H):
        self.seen_in_view = True
        self.seen_t = now                   # 13.12 review 2: one short sighting no longer switches the 'empty' rule off for good
        if self.follow_since is None:
            self.follow_since = now
        self.last_seen = (now, (box[1] + box[3]) / 2 / H, now - self.follow_since >= STABLE_S)

    def may_search(self, now):
        """13.12: the slow search TURN (--search-lost) is allowed only at FRONT and after the switch + find + creep are over.
        Never at DOWN (10.12: the search turned while the user stood UNDER the drone = looked the wrong way)."""
        if self.off:
            return True
        return self.view == FRONT and not self.busy and now - self.last_switch >= FIND_S + CREEP_S

    def creep(self, now, state):
        """lost plan step 4: forward stick to send while he is still not found (0 = nothing). FRONT: +, DOWN: -."""
        if state == "FOLLOWING" or self.find_from is None or self.off:
            self.find_from = None if state == "FOLLOWING" else self.find_from
            return 0.0
        a = now - self.find_from
        if FIND_S <= a < FIND_S + CREEP_S:
            return CREEP_STICK * self.creep_dir
        return 0.0

    def done(self, now, to_view, vanished=False):
        """vanished=True: the switch was made because he was LOST at an edge -> the lost plan (find, then creep) runs"""
        self.find_from = now if vanished else None
        self.creep_dir = (1 if to_view == FRONT else -1) if vanished else 0
        self.view = to_view
        self.switches += 1
        self.last_switch = now
        self.cond_since = None
        self.last_seen = None           # the picture jumped: old positions mean nothing now
        self.follow_since = None
        self.seen_in_view = False
        self.seen_t = None
        self.busy = False

    def failed(self):
        self.off = True
        self.busy = False
