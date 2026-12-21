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
from pathlib import Path
import argparse
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

# CURRENT BEST configuration for every test from above (menu 4 of FIELD_TODAY.bat, 10.12). Changes only after an A/B (D1-D4).
CLIMB = "--stand --climb-confirm --climb-stick 0.5 --climb-first 0.5 --climb-target 300 --climb-stop-cm 340 --climb-max 14"
# 16.12 flight day (Dareen + Claude): camera -60 (YOLO saw the user 82-99 % vs 0-44 % at -90 in most runs) and the new
# slide = minimum push 0.18 + cap 0.25 + brake kd 0.5 (A/B 3 vs 3D at -60: user centred fwd 14 -> 93 %, following 95 -> 99 %).
NEWPUSH = "--ovh-min 0.18 --ovh-max 0.25 --ovh-kd 0.5"
OLDPUSH = "--ovh-min 0 --ovh-max 0.15 --ovh-kd 0"      # the slide flown until 16.12 = test 3 (baseline for every A/B)
BEST = (f"--auto --model yolo11m.pt {CLIMB} --above-tilt -60 --simple --lock-under --no-enrol "
        f"--overhead --turban-steer --turban-send {NEWPUSH}")
OPEN_DECISIONS = {"D1 turban first": "--turban-first 60", "D2 camera steep": "--above-tilt -60"}   # add with --extra for the B run

# id: (menu line, session step used, seconds, pilot screen, user line, cues [(s, words)], extra flags)
TESTS = {
    "A1": ("A1 ABOVE STAND 60 s", "STAND ABOVE", 60,
           "A1 STAND: drone ~3 m up, camera -60, user in front. Phone in hand. Esc = stop.",   # 16.12: -60 -> user stands IN FRONT
           "Stand still in front of the drone, one minute.",
           [(0, "Stand still in front of the drone, one minute."), (30, "Half way. Keep still."), (55, "Done in five.")],
           "--hover-only"),
    "A2": ("A2 ABOVE STEPS: 3 away, 3 right, 3 left", "STEP ABOVE", 68,   # 16.12 (Dareen): 7 s per step (was 10 s, 98 s)
           "A2 STEPS: drone follows each step and stops. Phone in hand. Esc = stop.",
           "On each BEEP: ONE step (away x3, right x3, left x3), then stand still.",
           [(0, "Stand still."),
            (3, "Step 1 of 9: AWAY."), (10, "Step 2 of 9: AWAY."), (17, "Step 3 of 9: AWAY."),          # 16.12 (Dareen): numbered
            (24, "Step 4 of 9: RIGHT."), (31, "Step 5 of 9: RIGHT."), (38, "Step 6 of 9: RIGHT."),
            (45, "Step 7 of 9: LEFT."), (52, "Step 8 of 9: LEFT."), (59, "Step 9 of 9: LEFT."), (66, "Done.")],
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
    "A7": ("A7 MISSION: follow 40 s, then guide to the target", "STEP ABOVE", 100,     # 18.12: first integration test
           "A7 MISSION: drone follows the user, then hovers and guides him to the floor marker by voice. Esc = stop.",
           "Walk slowly, the drone follows. When the voice says, turn your back to the drone and walk where it tells you.",
           [(0, "Walk slowly. The drone follows you."), (20, "Keep walking slowly."), (38, "Stop. Now turn your back to the drone."),
            (44, "Find the target. Listen."), (97, "Done. Stand to the side for the landing.")],
           "--guide-after 45"),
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
                k = len(re.findall(rf"\bstep {w}\b|of \d+: {w}\b", text))   # 16.12: numbered cues "Step 1 of 9: AWAY."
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


TARGET = ("1R TARGET RANGE: drone hovers, camera -45, ONE small marker moved on the floor", 100,
          "Drone HOVERS (no following, no user needed), camera -45. Nobody under the drone. Move the marker when the voice says.",
          "Stand to the SIDE, not under the drone. Move the SMALL marker when the voice says (metres from the spot under the drone).",
          [(0, "Target test. Nobody under the drone. Stand to the side."), (5, "Put the small marker 2 metres in front of the drone."),
           (20, "Move the marker to 3 metres."), (35, "Move the marker to 4 metres."), (50, "Move the marker to 5 metres."),
           (65, "Move the marker to 6 metres."), (80, "Move the marker to 7 metres."),
           (97, "Done. Stand to the side for the landing.")])   # 17.12 evening: metres (hall tiles are 20 cm, low room 60 cm)

GUIDE = ("1G GUIDE TO TARGET: drone hovers, camera -45, voice guides the user to the marker", 90,
         "Drone HOVERS, camera -45. Marker on the floor 3-4 m in front. User walks where the voice says.",
         "Stand 2 m to the side of the marker, BACK to the drone. Walk where the voice says; stop at 'Stop'. Then step to a new spot.",
         [(0, "Guide test. Stand with your back to the drone."), (40, "Good. Now step to a new spot, two metres away."),
          (85, "Done. Stand to the side for the landing.")])   # 18.12: first step of the next milestone (guide.py)


def words_for(tid):
    """-> (seconds, pilot line, user line, cues) for a test id (13.12: 5 = A3S has its own words)"""
    if tid.upper().endswith("S") and base_id(tid) != tid.upper():
        return STEEP[1:]
    if tid.upper()[-2:] in ("GF", "RF", "NF"):
        tid = tid[:-1]
    if tid.upper().endswith("G") and base_id(tid) != tid.upper():   # 18.12: 1G guide to target
        return GUIDE[1:]
    if tid.upper().endswith("R") and base_id(tid) != tid.upper():   # 17.12: 1R has its own words (marker positions)
        return TARGET[1:]
    _m, _b, sec, pilot, user, cues, _f = TESTS[base_id(tid)]
    return sec, pilot, user, cues


def base_id(tid):
    """11.12: 'A2F' = test A2 flown with DJI Fly in FULL SCREEN (same words, seconds, PASS numbers) -> 'A2'.
    12.12: 'A3S' = test A3 with the camera STEEP (-60, open decision D2) -> 'A3'.
    13.12: 'A3V' = test A3 with TWO VIEWS (twoview.py: -60, one drag to -90 when he comes under) -> 'A3'"""
    tid = tid.upper()
    if tid[-2:] in ("GF", "RF", "NF") and tid[:-2] in TESTS:   # 18.12: F1G / F1R = guide / target range in FULL SCREEN (H read)
        return tid[:-2]
    if tid.endswith("VF") and tid[:-2] in TESTS:          # 13.12: F8 = A3VF
        return tid[:-2]
    if tid.endswith("HF") and tid[:-2] in TESTS:          # (H is always full screen anyway)
        return tid[:-2]
    return tid[:-1] if tid[-1:] in ("F", "S", "V", "T", "H", "W", "M", "D", "P", "N", "R", "G") and tid[:-1] in TESTS else tid   # 13.12: 'A1H' = STAND HIGH (~4 m)   # 13.12: 'A2T' = test 2 + TURBAN FIRST (A/B D1)


# 12.12 (Dareen): SIMPLE names for people (menu + voice). Number = the test; F + number = the same test in FULL SCREEN.
# Files / results keep the internal ids (A1 ... A6, A1F ..., A3S) so old and new results still match.
# 13.12 (Dareen): numbers = the ORDER on the flight day (1 first ... 8 last); 9 = later day (needs a 3rd person)
SIMPLE = {"A1": "1", "A1H": "2", "A2": "3", "A3": "4", "A4": "5", "A3S": "6", "A3V": "7", "A2T": "8", "A6": "9", "A5": "10",
          "A3W": "4W", "A2M": "3M", "A2D": "3D", "A3P": "4P", "A1N": "1N", "A1R": "1R", "A1G": "1G", "A7": "M"}
MINPUSH = "--ovh-min 0.18 --ovh-max 0.25 --ovh-kd 0"   # 3M = push WITHOUT the brake (kd 0) -> 3M vs 3D at -60 = fair brake A/B   # 16.12 after test S (deaf zone ends 0.15-0.20; 0.20 = 0.5 m/s, 0.25 = 0.6-0.7 m/s); was 0.10 / cap 0.15 (15.12)
BRAKE = "--ovh-kd 0.5"   # 16.12 3D (step sim: kd 0.5 = 0 cm overshoot, 6-9 cm final error; 1.0/2.0 slower): + D term (OvhPD, ovh_control.py): stop pushing early while closing in (0.55 s delay x 0.5 m/s = 0.3 m overshoot)
FAST = "--ovh-k 1.0 --ovh-max 0.35"   # 16.12: cap 0.35 (~1 m/s in test S = walking speed); min push + brake come from BEST   # 13.12 4W WALK FAST: max slide stick 0.30 (gain scaled: full stick at the same offset). Sim v2:
                                      # at 0.09 m/s (stick 0.15) a walker is lost; ONLY if test S showed stick 0.25-0.40 moves smoothly
WORDS = {"1": "STAND", "2": "STAND HIGH", "3": "STEPS", "4": "WALK", "5": "OUT AND BACK", "6": "LOOK STEEP", "7": "TWO VIEWS",
         "8": "STEPS WITH TURBAN FIRST", "9": "FREE WALK", "10": "CROSSING", "4W": "WALK FAST", "3M": "STEPS WITH MINIMUM PUSH", "3D": "STEPS WITH PUSH + BRAKE", "4P": "WALK WITH PREDICTION", "1N": "STAND STRAIGHT DOWN, NEW YOLO", "1G": "GUIDE TO TARGET", "M": "MISSION: FOLLOW THEN GUIDE", "1R": "TARGET RANGE: hover, camera -45, marker at 3 / 5 / 7 m"}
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
    if tid[-2:] in ("GF", "RF", "NF"):                    # 18.12: full screen -> the drone's own height H (OCR) for the metres
        return command(tid[:-1], extra).replace("--layout portrait", "--layout fullscreen").replace(f"--test {tid[:-1]}", f"--test {tid}")
    if tid.endswith("VF"):                                # 13.12: F8 = two views in FULL SCREEN
        return command(tid[:-1], extra).replace("--layout portrait", "--layout fullscreen").replace(f"--test {tid[:-1]}", f"--test {tid}")
    lay = "fullscreen" if tid.endswith("F") and tid != base_id(tid) else "portrait"
    if tid.endswith("V") and tid != base_id(tid):
        extra = (OPEN_DECISIONS["D2 camera steep"] + " --two-view --search-lost " + extra).strip()     # 13.12 test 8 TWO VIEWS (+ search: turn toward her side after the views found nobody)
    if tid.endswith("H") and tid != base_id(tid):        # 13.12 STAND HIGH: same stand, ~4 m, FULL SCREEN so the height H is read + logged
        return command(tid[:-1] + "F", (HIGH + " " + extra).strip()).replace(f"--test {tid[:-1]}F", f"--test {tid}")
    if tid.endswith("D") and tid != base_id(tid):        # 16.12 3D: 3M + D term (brake)
        return command(tid[:-1], (MINPUSH + " " + BRAKE + " " + extra).strip()).replace(f"--test {tid[:-1]} ", f"--test {tid} ")
    if tid.endswith("M") and tid != base_id(tid):        # 15.12 3M: test 3 with the MINIMUM push 0.10 (A/B vs 3; dead-zone compensation)
        return command(tid[:-1], (MINPUSH + " " + extra).strip()).replace(f"--test {tid[:-1]} ", f"--test {tid} ")
    if tid.endswith("G") and tid != base_id(tid):        # 18.12 1G GUIDE: hover at -45 like 1R + voice guidance to the marker
        cmd = command(tid[:-1], (extra + " --above-tilt -45 --hover-only --guide").strip()).replace(f"--test {tid[:-1]} ", f"--test {tid} ")
        for f in ("--lock-under ", "--turban-steer ", "--turban-send "):
            cmd = cmd.replace(f, "")
        return cmd
    if tid.endswith("R") and tid != base_id(tid):        # 16.12 1R: how far can we see the target? hover, camera -45 (analyse: target_range.py)
        cmd = command(tid[:-1], (extra + " --above-tilt -45 --hover-only").strip()).replace(f"--test {tid[:-1]} ", f"--test {tid} ")
        for f in ("--lock-under ", "--turban-steer ", "--turban-send "):   # 17.12: target test, no user to lock / steer to
            cmd = cmd.replace(f, "")
        return cmd
    if tid.endswith("N") and tid != base_id(tid):        # 16.12 1N: stand at -90 with the TOP-VIEW YOLO (today test 1 at -90: 0 %)
        mt = str(Path(__file__).resolve().parent.parent / "3_EVIDENCE/topview_yolo/runs/yolo11m_replay/weights/best.pt")
        return command(tid[:-1], (extra + f' --above-tilt -90 --model-top "{mt}"').strip()).replace(f"--test {tid[:-1]} ", f"--test {tid} ")
    if tid.endswith("P") and tid != base_id(tid):        # 16.12 4P: walk of 4 with PREDICTION (feed-forward, OvhFF) + cap 0.35
        return command(tid[:-1], (FAST + " --ovh-ff 1.0 " + extra).strip()).replace(f"--test {tid[:-1]} ", f"--test {tid} ")
    if tid.endswith("W") and tid != base_id(tid):        # 13.12 4W WALK FAST: test 4 with the faster slide
        return command(tid[:-1], (FAST + " " + extra).strip()).replace(f"--test {tid[:-1]} ", f"--test {tid} ")
    if base_id(tid) == "A2" and tid in ("A2", "A2F"):   # 16.12: test 3 / F3 = the OLD slide (baseline for 3M / 3D)
        extra = (OLDPUSH + " " + extra).strip()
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
        print("\n" + "=" * 70 + f"\n  {simple_name(tid).upper()}\n  USER: {_user}\n  ({_sec} s - one BEEP = next move, read the big text on the laptop)\n" + "=" * 70 + "\n")
        print(cmd)
        if not a.dry:
            os.chdir(HERE)
            rc = subprocess.call(cmd, shell=True)
            auto_results()
            sys.exit(rc)


if __name__ == "__main__":
    main()
