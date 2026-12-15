"""
test_set.py - 11.12 (Dareen): THE LOCKED TEST SET in ONE place (2_MILESTONES/TEST_SET_LOCKED_11.12.md).
Per test: menu line, pilot screen line, user line, timed voice cues, seconds, which session step it uses, extra flags.
TEST_SET.bat, the laptop screen and the voice ALL read this file -> they can never say different things again.

    python test_set.py --check        T0 part: are the words consistent? (cues inside the test, counts match the menu line)
    python test_set.py --list         the menu lines
    python test_set.py --run A3       fly test A3 (builds the session.py command from here; flags = CURRENT BEST below)
    python test_set.py --run A3 --dry print the command only

Tests are LOCKED (words, seconds, PASS numbers); the CODE is not. A fix is tested by flying the same test with the fix
ON and OFF (--extra "...") and comparing. Change a test only through the change log in the .md file.
"""
import argparse
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

# CURRENT BEST configuration for every test from above (menu 4 of FIELD_TODAY.bat, 10.12). Changes only after an A/B (D1-D4).
CLIMB = "--stand --climb-confirm --climb-stick 0.5 --climb-first 0.5 --climb-target 300 --climb-stop-cm 340 --climb-max 14"
BEST = (f"--auto --model yolo11m.pt {CLIMB} --above-tilt -90 --voice --simple --lock-under --no-enrol "
        "--overhead --turban-steer --turban-send")
OPEN_DECISIONS = {"D1 turban first": "--turban-first 60", "D2 camera steep": "--above-tilt -60"}   # add with --extra for the B run

# id: (menu line, session step used, seconds, pilot screen, user line, cues [(s, words)], extra flags)
TESTS = {
    "A1": ("A1 ABOVE STAND 60 s", "STAND ABOVE", 60,
           "A1 STAND: drone ~3 m above the user, camera down. Phone in hand. Esc = stop.",
           "Stand still under the drone, one minute.",
           [(0, "Stand still under the drone, one minute."), (30, "Half way. Keep still."), (55, "Done in five.")],
           "--hover-only"),
    "A2": ("A2 ABOVE STEPS: 3 away, 3 right, 3 left", "STEP ABOVE", 98,
           "A2 STEPS: drone follows each step and stops. Phone in hand. Esc = stop.",
           "On each voice: ONE step (away x3, right x3, left x3), then stand still.",
           [(0, "Stand still."),
            (8, "One step AWAY. Stand still."), (18, "One more step AWAY."), (28, "One more step AWAY."),
            (38, "One step RIGHT. Stand still."), (48, "One more step RIGHT."), (58, "One more step RIGHT."),
            (68, "One step LEFT. Stand still."), (78, "One more step LEFT."), (88, "One more step LEFT."), (96, "Done.")],
           ""),
    "A3": ("A3 ABOVE WALK 60 s: slow, then normal", "STEP ABOVE", 60,
           "A3 WALK: 30 s slow, then 30 s normal speed. Drone follows by sliding. Esc = stop.",
           "Walk when the voice says: first SLOW, then NORMAL speed.",
           [(0, "SLOW walk away."), (8, "Stop."), (11, "SLOW walk back."), (17, "Stop."),
            (20, "SLOW curve to your left."), (28, "Stop."), (30, "Now NORMAL speed. Walk away."), (37, "Stop."),
            (40, "Normal speed, walk back."), (47, "Stop."), (50, "Normal curve to your right."), (58, "Stop.")],
           ""),
    "A4": ("A4 ABOVE OUT AND BACK: left, then right", "STEP ABOVE", 60,
           "A4 OUT AND BACK: drone must find the user again BY ITSELF. Esc = stop.",
           "Walk out of the picture when asked, WAIT (do not come back until the voice says so).",
           [(0, "Stand still."), (5, "Walk out of the picture to your LEFT."), (12, "Stop and wait."),
            (20, "Come back under the drone."), (30, "Walk out to your RIGHT."), (37, "Stop and wait."),
            (45, "Come back."), (58, "Done.")],
           ""),
    "A5": ("A5 ABOVE CROSSING x3 (helper needed)", "STEP ABOVE", 60,
           "A5 CROSSING: helper ready at the side. 0 wrong person. Esc = stop.",
           "User: stand still. Helper: walk past when the voice says.",
           [(0, "User, stand still."), (8, "Helper, walk past the user, BESIDE."),
            (24, "Helper, walk past IN FRONT of the user."), (40, "Helper, walk past again. Red top if you have one."),
            (56, "Done.")],
           ""),
    "A6": ("A6 ABOVE FREE WALK 60 s", "STEP ABOVE", 60,
           "A6 FREE WALK: user walks freely in the open area. Esc = stop.",
           "Walk however you like: turns, stops, speed changes. Stay in the open area.",
           [(0, "Walk however you like."), (30, "Half way."), (55, "Done in five."), (59, "Stop.")],
           ""),
}

COUNT_WORDS = ("away", "right", "left", "out")


def check():
    """returns a list of problems (empty = OK)"""
    bad = []
    steps = set(re.findall(r'^\s+\("([A-Z ]+)", "[A-Z]+", \d+,', open(os.path.join(HERE, "session.py"), encoding="utf-8").read(), re.M))
    for tid, (menu, base, sec, pilot, user, cues, extra) in TESTS.items():
        if base not in steps:
            bad.append(f"{tid}: session step '{base}' does not exist in session.py")
        if not pilot.startswith(tid):
            bad.append(f"{tid}: pilot line must start with '{tid}'")
        if [c[0] for c in cues] != sorted(c[0] for c in cues):
            bad.append(f"{tid}: cues not in time order")
        late = [c for c in cues if not 0 <= c[0] < sec]
        if late:
            bad.append(f"{tid}: cue after the end of the {sec} s test: {late}")
        if not cues or cues[0][0] != 0:
            bad.append(f"{tid}: first cue must be at 0 s")
        m = re.search(r"(\d) away, (\d) right, (\d) left", menu)
        if m:                                       # e.g. A2: 3 away, 3 right, 3 left must match the cues
            text = " ".join(c[1].lower() for c in cues)
            for w, n in zip(("away", "right", "left"), map(int, m.groups())):
                k = len(re.findall(rf"\bstep {w}\b", text))
                if k != n:
                    bad.append(f"{tid}: menu says {n} x {w}, cues say {k}")
        if "left, then right" in menu:
            text = " ".join(c[1].lower() for c in cues)
            if not (text.index("left") < text.index("right")):
                bad.append(f"{tid}: menu says left then right, cues disagree")
        if "slow, then normal" in menu:
            text = " ".join(c[1].lower() for c in cues)
            if not ("slow" in text and "normal" in text and text.index("slow") < text.index("normal")):
                bad.append(f"{tid}: menu says slow then normal, cues disagree")
    return bad


# 13.12: test 5 LOOK STEEP has its OWN words: the drone hovers at ~3 m with the camera at -60, and the whole person (turban
# included) is in the picture only ~0.5-1.5 m in front of it (computed: VFOV ~44, height 3 m; farther = head cut off).
# So the user stays within 2 small steps of the start spot (1 m in front). Same 60 s as A3.
STEEP = ("5 LOOK STEEP: drone hovers, camera -60, user 1 m in front", 60,
         "Drone HOVERS (no following), camera -60. User 1 m in front, small steps only.",
         "Stand 1 m in front of the drone. Small steps when the voice says.",
         [(0, "Stand one metre in front of the drone, face it."), (8, "One small step closer."), (14, "Step back to your spot."),
          (20, "One small step to your left."), (27, "Back to your spot."), (33, "One small step to your right."),
          (40, "Back to your spot."), (46, "Turn around slowly, once."), (54, "Stand still."), (58, "Done.")])


def words_for(tid):
    """-> (seconds, pilot line, user line, cues) for a test id (13.12: 5 = A3S has its own words)"""
    if tid.upper().endswith("S") and base_id(tid) != tid.upper():
        return STEEP[1:]
    _m, _b, sec, pilot, user, cues, _f = TESTS[base_id(tid)]
    return sec, pilot, user, cues


def base_id(tid):
    """11.12: 'A2F' = test A2 flown with DJI Fly in FULL SCREEN (same words, seconds, PASS numbers) -> 'A2'.
    12.12: 'A3S' = test A3 with the camera STEEP (-60, open decision D2) -> 'A3'.
    13.12: 'A3V' = test A3 with TWO VIEWS (twoview.py: -60, one drag to -90 when he comes under) -> 'A3'"""
    tid = tid.upper()
    if tid.endswith("VF") and tid[:-2] in TESTS:          # 13.12: F8 = A3VF
        return tid[:-2]
    if tid.endswith("HF") and tid[:-2] in TESTS:          # (H is always full screen anyway)
        return tid[:-2]
    return tid[:-1] if tid[-1:] in ("F", "S", "V", "T", "H", "W", "M") and tid[:-1] in TESTS else tid   # 13.12: 'A1H' = STAND HIGH (~4 m)   # 13.12: 'A2T' = test 2 + TURBAN FIRST (A/B D1)


# 12.12 (Dareen): SIMPLE names for people (menu + voice). Number = the test; F + number = the same test in FULL SCREEN.
# Files / results keep the internal ids (A1 ... A6, A1F ..., A3S) so old and new results still match.
# 13.12 (Dareen): numbers = the ORDER on the flight day (1 first ... 8 last); 9 = later day (needs a 3rd person)
SIMPLE = {"A1": "1", "A1H": "2", "A2": "3", "A3": "4", "A4": "5", "A3S": "6", "A3V": "7", "A2T": "8", "A6": "9", "A5": "10",
          "A3W": "4W", "A2M": "3M"}
MINPUSH = "--ovh-min 0.10"   # 15.12 3M: Neo ignores sticks < ~0.10 -> push = 0.10 + 0.5 x (offset - 8 %), cap 0.15 (ovh_control.py)
FAST = "--ovh-k 1.0 --ovh-max 0.30"   # 13.12 4W WALK FAST: max slide stick 0.30 (gain scaled: full stick at the same offset). Sim v2:
                                      # at 0.09 m/s (stick 0.15) a walker is lost; ONLY if test S showed stick 0.25-0.40 moves smoothly
WORDS = {"1": "STAND", "2": "STAND HIGH", "3": "STEPS", "4": "WALK", "5": "OUT AND BACK", "6": "LOOK STEEP", "7": "TWO VIEWS",
         "8": "STEPS WITH TURBAN FIRST", "9": "FREE WALK", "10": "CROSSING", "4W": "WALK FAST", "3M": "STEPS WITH MINIMUM PUSH"}
HIGH = "--climb-target 400 --climb-stop-cm 440 --climb-max 20"   # 13.12 STAND HIGH: ~4 m (ceiling must be >= 5 m); full screen -> H logged


def from_simple(name):
    """'2' -> 'A2', 'F2' -> 'A2F', '5' -> 'A3S'; None if unknown"""
    n = name.strip().upper()
    full = n.startswith("F")
    num = n[1:] if full else n
    tid = {v: k for k, v in SIMPLE.items()}.get(num)
    if tid is None or (full and tid[-1] in ("S", "T", "H")):   # 13.12: F6 (two views in full screen) allowed (Dareen); no F5 / F7
        return None
    return tid + ("F" if full else "")


def simple_name(tid):
    """'A2F' -> 'test F2, STEPS, full screen'"""
    tid = tid.upper()
    full = tid.endswith("F") and base_id(tid) != tid
    num = SIMPLE.get(tid[:-1] if full else tid, tid)
    return f"test {'F' if full else ''}{num}, {WORDS.get(num, '')}" + (", full screen" if full else "")


def command(tid, extra=""):
    tid = tid.upper()
    menu, base, sec, pilot, user, cues, flags = TESTS[base_id(tid)]
    if tid.endswith("VF"):                                # 13.12: F8 = two views in FULL SCREEN
        return command(tid[:-1], extra).replace("--layout portrait", "--layout fullscreen").replace(f"--test {tid[:-1]}", f"--test {tid}")
    lay = "fullscreen" if tid.endswith("F") and tid != base_id(tid) else "portrait"
    if tid.endswith("V") and tid != base_id(tid):
        extra = (OPEN_DECISIONS["D2 camera steep"] + " --two-view --search-lost " + extra).strip()     # 13.12 test 8 TWO VIEWS (+ search: turn toward her side after the views found nobody)
    if tid.endswith("H") and tid != base_id(tid):        # 13.12 STAND HIGH: same stand, ~4 m, FULL SCREEN so the height H is read + logged
        return command(tid[:-1] + "F", (HIGH + " " + extra).strip()).replace(f"--test {tid[:-1]}F", f"--test {tid}")
    if tid.endswith("M") and tid != base_id(tid):        # 15.12 3M: test 3 with the MINIMUM push 0.10 (A/B vs 3; dead-zone compensation)
        return command(tid[:-1], (MINPUSH + " " + extra).strip()).replace(f"--test {tid[:-1]} ", f"--test {tid} ")
    if tid.endswith("W") and tid != base_id(tid):        # 13.12 4W WALK FAST: test 4 with the faster slide
        return command(tid[:-1], (FAST + " " + extra).strip()).replace(f"--test {tid[:-1]} ", f"--test {tid} ")
    if tid.endswith("T") and tid != base_id(tid):
        extra = (OPEN_DECISIONS["D1 turban first"] + " " + extra).strip()   # 13.12: T2/T3 = A/B of the turban-first backup (Nimer from above)
    if tid.endswith("S") and tid != base_id(tid):
        extra = (OPEN_DECISIONS["D2 camera steep"] + " --hover-only " + extra).strip()   # 13.12 test 5 LOOK STEEP: drone HOVERS still,
        # camera -60, user walks in front -> measures how well YOLO sees him at -60 (no following mixed in); also the twin's still-hover clip
    return f'"{PY}" run_with_adb.py session.py {BEST} {flags} --only "{base}" --test {tid} --layout {lay} {extra}'.replace("  ", " ")


def auto_results():
    """11.12 (Dareen: 'do it automatically'): after every test -> day table (m06_ladder) + losses/AUTO-HELPED (track_metrics)."""
    for script in ("m06_ladder.py", "track_metrics.py"):
        try:
            out = subprocess.run([PY, os.path.join(HERE, script)], capture_output=True, text=True, timeout=300, cwd=HERE).stdout
            print(f"\n===== {script} =====\n" + "\n".join(out.strip().splitlines()[-12:]))
        except Exception as e:
            print(f"{script} did not run: {e}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--run", help="internal id (A2, A2F, A3S) or simple name (2, F2, 5)")
    ap.add_argument("--extra", default="", help='extra flags for an A/B run, e.g. "--turban-first 60"')
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    if a.list:
        for tid, t in TESTS.items():
            print(f"  {tid}  {t[0]}")
    if a.check:
        bad = check()
        print("test_set check:", "OK" if not bad else "PROBLEMS")
        for b in bad:
            print("  -", b)
        if bad:
            sys.exit(1)
    if a.run:
        tid = from_simple(a.run) or a.run.upper()
        if base_id(tid) not in TESTS:
            sys.exit(f"unknown test {tid}; tests: {', '.join(TESTS)}")
        bad = check()
        if bad:
            sys.exit("test_set check failed - fix the words first:\n  " + "\n  ".join(bad))
        cmd = command(tid, a.extra)
        _sec, _pilot, _user, _cues = words_for(tid)            # 15.12: one big line for the user (Nimer) on the screen first
        print("\n" + "=" * 70 + f"\n  {simple_name(tid).upper()}\n  USER: {_user}\n  ({_sec} s - the laptop says each move aloud)\n" + "=" * 70 + "\n")
        print(cmd)
        if not a.dry:
            os.chdir(HERE)
            rc = subprocess.call(cmd, shell=True)
            auto_results()
            sys.exit(rc)


if __name__ == "__main__":
    main()
