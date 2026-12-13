"""test_twoview.py - 13.12: checks of the two-view switch rules (twoview.py), no drone.  python test_twoview.py"""
import twoview as T

H = 608
ok_n, bad = 0, []


def check(name, cond, info=""):
    global ok_n
    if cond:
        ok_n += 1
    else:
        bad.append(f"{name} {info}")


def box(cy, h=0.4):
    """a person box with centre at cy (share of the height), height h"""
    return [400, (cy - h / 2) * H, 600, (cy + h / 2) * H]


def run(tv, frames, t0=0.0, dt=0.1):
    """frames = list of (state, cy or None); returns list of (t, request)"""
    out, t = [], t0
    for st, cy in frames:
        r = tv.update(t, st, box(cy) if cy is not None else None, H)
        if r:
            out.append((round(t, 2), r))
        t += dt
    return out


# 1 starts in FRONT at -60, DOWN at -90
check("start front", T.TwoView(-60).view == "FRONT" and T.TwoView(-60).deg == -60)
check("start down", T.TwoView(-90).view == "DOWN" and T.TwoView(-90).deg == -90)

# 2 drag amounts: DOWN = past the stop (-35), FRONT = +30 from the stop
tv = T.TwoView(-60)
check("drag down past the stop", tv.drag_deg("DOWN") == -35.0, tv.drag_deg("DOWN"))
check("drag up 30 from the stop", tv.drag_deg("FRONT") == 30.0, tv.drag_deg("FRONT"))

# 3 user in the middle for 10 s -> no switch
check("middle: no switch", run(T.TwoView(-60), [("FOLLOWING", 0.5)] * 100) == [])

# 4 user comes close (bottom, box touching the bottom edge) -> DOWN, but only after PERSIST_S
r = run(T.TwoView(-60), [("FOLLOWING", 0.5)] * 20 + [("FOLLOWING", 0.8)] * 20)
check("close -> DOWN", len(r) >= 1 and r[0][1] == "DOWN", r)
check("close -> DOWN after persist", r and r[0][0] >= 2.0 + T.PERSIST_S - 0.11, r)

# 5 one bad frame at the bottom -> no switch
check("one jump: no switch", run(T.TwoView(-60), [("FOLLOWING", 0.5)] * 20 + [("FOLLOWING", 0.8)] + [("FOLLOWING", 0.5)] * 20) == [])

# 6 a STRANGER (not FOLLOWING) at the bottom never moves the camera
check("stranger: no switch", run(T.TwoView(-60), [("UNSURE", 0.8)] * 50) == [])

# 7 user vanished at the bottom after being followed (went under) -> DOWN
r = run(T.TwoView(-60), [("FOLLOWING", 0.6)] * 10 + [("FOLLOWING", 0.72)] * 2 + [("LOST", None)] * 5)
check("vanished at the bottom -> DOWN", r and r[0][1] == "DOWN", r)

# 8 vanished in the MIDDLE (YOLO miss) -> no switch
check("vanished in the middle: no switch", run(T.TwoView(-60), [("FOLLOWING", 0.5)] * 20 + [("LOST", None)] * 30) == [])

# 9 lost too long ago -> no switch
tv = T.TwoView(-60)
run(tv, [("FOLLOWING", 0.75)] * 15)
check("lost long ago: no switch", tv.update(100.0, "LOST", None, H) is None)

# 10 DOWN: user walks ahead (top) -> FRONT
tv = T.TwoView(-90)
r = run(tv, [("FOLLOWING", 0.5)] * 10 + [("FOLLOWING", 0.15)] * 10)
check("ahead -> FRONT", r and r[0][1] == "FRONT", r)

# 11 cooldown: after a switch, nothing for COOLDOWN_S even if the condition holds
tv = T.TwoView(-60)
tv.done(10.0, "DOWN")
r = run(tv, [("FOLLOWING", 0.1)] * 50, t0=10.1)
check("cooldown respected", r and r[0][0] >= 10.0 + T.COOLDOWN_S, r)

# 12 busy (drag running) -> no new request
tv = T.TwoView(-60)
tv.busy = True
check("busy: no request", run(tv, [("FOLLOWING", 0.8)] * 20) == [])

# 13 max switches
tv = T.TwoView(-60)
tv.switches = T.MAX_SWITCH
check("max switches", run(tv, [("FOLLOWING", 0.8)] * 20) == [])

# 14 failed drag -> off, never asks again
tv = T.TwoView(-60)
tv.failed()
check("failed -> off", run(tv, [("FOLLOWING", 0.8)] * 20) == [] and tv.off)

# 15 backing: forbidden at FRONT, allowed at DOWN
check("no backing at -60", T.TwoView(-60).may_back() is False)
check("backing ok at -90", T.TwoView(-90).may_back() is True)

# 16 hysteresis: DOWN view, user low in the picture (behind) -> stays DOWN
check("DOWN + low: stays", run(T.TwoView(-90), [("FOLLOWING", 0.8)] * 50) == [])

# 17 done() switches the view and the angle
tv = T.TwoView(-60)
tv.done(1.0, "DOWN")
check("done -> DOWN -90", tv.view == "DOWN" and tv.deg == -90 and tv.switches == 1)
tv.done(5.0, "FRONT")
check("done -> FRONT -60", tv.view == "FRONT" and tv.deg == -60 and tv.switches == 2)

# 18 LOST PLAN: why the switch was asked
tv = T.TwoView(-60)
r = run(tv, [("FOLLOWING", 0.6)] * 12 + [("FOLLOWING", 0.72)] * 2 + [("LOST", None)] * 3)
check("vanished -> why = vanished", r and tv.why == "vanished", (r, tv.why))
tv = T.TwoView(-60)
r = run(tv, [("FOLLOWING", 0.5)] * 10 + [("FOLLOWING", 0.8)] * 10)
check("seen at the edge -> why = edge", r and tv.why == "edge", (r, tv.why))

# 19 LOST PLAN: after a 'vanished' switch DOWN: nothing for FIND_S, then creep BACK for CREEP_S, then stop
tv = T.TwoView(-60)
tv.done(100.0, "DOWN", vanished=True)
c = [tv.creep(100.0 + k * 0.1, "LOST") for k in range(60)]
first = next(k for k, v in enumerate(c) if v != 0) * 0.1
check("creep waits FIND_S", abs(first - T.FIND_S) < 0.11, first)
check("creep is BACK after DOWN", min(c) == -T.CREEP_STICK and max(c) == 0.0, (min(c), max(c)))
check("creep stops after CREEP_S", c[-1] == 0.0 and sum(1 for v in c if v) <= T.CREEP_S / 0.1 + 1, sum(1 for v in c if v))

# 20 after a 'vanished' switch FRONT: creep FORWARD
tv = T.TwoView(-90)
tv.done(0.0, "FRONT", vanished=True)
check("creep is FORWARD after FRONT", tv.creep(T.FIND_S + 0.5, "LOST") == T.CREEP_STICK)

# 21 found again -> creep stops at once and does not come back
tv = T.TwoView(-60)
tv.done(0.0, "DOWN", vanished=True)
tv.creep(T.FIND_S + 0.2, "FOLLOWING")
check("found -> no creep", tv.creep(T.FIND_S + 0.4, "LOST") == 0.0)

# 22 switch because SEEN at the edge (not vanished) -> no creep ever
tv = T.TwoView(-60)
tv.done(0.0, "DOWN", vanished=False)
check("edge switch -> no creep", all(tv.creep(k * 0.1, "LOST") == 0.0 for k in range(80)))

# 23 failed -> no creep
tv = T.TwoView(-60)
tv.done(0.0, "DOWN", vanished=True)
tv.failed()
check("failed -> no creep", tv.creep(T.FIND_S + 0.5, "LOST") == 0.0)


# 24 (13.12 shelf test) DOWN, nobody ever seen -> back to FRONT after DOWN_EMPTY_S, not before
tv = T.TwoView(-60)
tv.done(10.0, "DOWN")
check("empty DOWN: no switch before 4 s", tv.update(10.0 + T.DOWN_EMPTY_S - 0.5, "LOST", None, 1000) is None)
check("empty DOWN: back to FRONT after 4 s", tv.update(10.0 + T.DOWN_EMPTY_S + 0.1, "LOST", None, 1000) == "FRONT" and tv.why == "empty")

# 25 DOWN and seen (then lost in the middle) -> stays DOWN (the normal lost plan handles it)
tv = T.TwoView(-60)
tv.done(10.0, "DOWN")
tv.update(11.0, "FOLLOWING", (100, 400, 300, 600), 1000)
check("seen in DOWN recently -> no empty switch yet", tv.update(13.0, "LOST", None, 1000) is None)
# 13.12 review 2: one short sighting must NOT keep it DOWN forever (was: stayed DOWN, blind)
check("seen once, then 4 s empty -> back to FRONT", tv.update(20.0, "LOST", None, 1000) == "FRONT" and tv.why == "empty")

# 28 review 2: UNSURE (short gap) is not 'vanished' - only LOST is
tv = T.TwoView(-60)
for k in range(15):
    tv.update(10.0 + k * 0.1, "FOLLOWING", (100, 700, 300, 900), 1000)   # stable, low in the picture, not touching the edge
check("UNSURE at the bottom -> no switch", tv.update(11.6, "UNSURE", None, 1000) is None)
check("LOST at the bottom -> DOWN", tv.update(11.7, "LOST", None, 1000) == "DOWN" and tv.why == "vanished")

# 29 review 2: a gap during the cool-down restarts the stability count
tv = T.TwoView(-60)
tv.done(10.0, "FRONT")
tv.update(10.1, "FOLLOWING", (100, 700, 300, 900), 1000)
tv.update(11.0, "LOST", None, 1000)
tv.update(12.8, "FOLLOWING", (100, 700, 300, 900), 1000)
check("cool-down gap: one frame is not 'stable'", tv.last_seen[2] is False)

# 30 review 2: failed drag -> camera angle unknown -> no backing
tv = T.TwoView(-60)
tv.done(10.0, "DOWN")
tv.failed()
check("failed drag -> may_back False", tv.may_back() is False)

# 26 empty -> FRONT is not a 'vanished' switch -> no creep
tv = T.TwoView(-60)
tv.done(10.0, "DOWN"); tv.update(15.0, "LOST", None, 1000)
tv.done(15.0, "FRONT", vanished=(tv.why == "vanished"))
check("empty switch -> no creep", all(tv.creep(15.0 + k * 0.1, "LOST") == 0.0 for k in range(80)))


# 27 search turn: never at DOWN, not right after a switch, yes at FRONT later
tv = T.TwoView(-60)
check("search ok at FRONT from the start", tv.may_search(0.0))
tv.done(10.0, "DOWN")
check("no search at DOWN", not tv.may_search(30.0))
tv.done(40.0, "FRONT")
check("no search right after the switch", not tv.may_search(41.0))
check("search after find + creep", tv.may_search(40.0 + T.FIND_S + T.CREEP_S + 0.1))

print(f"{ok_n}/{ok_n + len(bad)} PASS")
for b in bad:
    print("  FAIL:", b)
