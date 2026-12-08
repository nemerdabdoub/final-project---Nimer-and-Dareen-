"""FLIGHT DAY GUIDE (7.12) - the whole field day in ONE program, step by step. Start: double-click FLIGHT_DAY.bat.

For every step it shows a card: battery, what the PILOT / USER / HELPERS do, what is filmed (automatically), the pass line.
Enter = start the step, S = skip it, Q = end the day. After each step it asks 1-2 short questions and writes everything
(times, answers, the video/CSV files made) into the field note 2_MILESTONES/M06_field_day_<date>.md by itself.
The order is fixed (decided 7.12 after the 25.11 day got confusing). The user follows the printed WALKING CARD
(4_DOCUMENTS/WALKING_CARD.pdf): 2 beeps = new test, 1 beep = next move, 3 fast beeps = warning.
  python flight_day.py              the real day
  python flight_day.py --rehearse   print every card and the exact command, run nothing (practice at home)
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EV = ROOT / "3_EVIDENCE" / "m06_tracking"
PY = sys.executable
PROF = HERE / "flight_profile_B.txt"
PROFILE_B = PROF.read_text(encoding="utf-8").split() if PROF.exists() else []

SAFETY = "Phone in the pilot's hand, DJI Fly in Manual Control, Esc in the laptop window = hover, FORCE_LAND.bat any time."
CARD = "Hold the WALKING CARD: 2 beeps = new test, 1 beep = next move, 3 fast beeps = stop and stand still."

# key, title, battery, pilot, user, helpers, filmed, pass line, command, questions
STEPS = [
    ("check", "1. Pre-flight check", "-",
     "Phone connected by cable, DJI Fly open on the camera view, drone ON, propellers OFF.",
     "-", "-", "nothing", "all lines OK",
     ["preflight.py"], ["All OK? (y/n)"]),
    ("ground", "2. Ground checks (drone on the ground, propellers OFF, gimbal guard removed)", "-",
     "Answer the questions in the window: watch the camera angle scale, then pull the phone cable for 3 s when it says NOW.",
     "-", "-", "nothing", "tilt goes to -16 and back; VIDEO FROZEN within about 1 s",
     ["run_with_adb.py", "ground_checks.py"], ["Camera tilt PASS? (y/n)", "Seconds until VIDEO FROZEN (number or -)"]),
    ("ladder", "3. GABI'S LADDER - stand still 1 min, then single steps (INDOORS, no wind)", "battery 1",
     "Phone in hand. All BY ITSELF: take-off (10 s countdown), STAND TEST (60 s), STEP TEST (~100 s: the drone moves forward/back "
     "and SLIDES sideways with the user, not only turning), landing.",
     "Turban on, 4 m in front of the drone, facing it. STAND: do not move 1 min. STEP: on each beep ONE step "
     "(away x3, right x3, left x3), then stand still. " + CARD,
     "SIDE CAMERA: one helper films the WHOLE test with a phone from the side (tripod at mark C, 2.5 m off the line), drone + user both in the picture "
     "(phone on a tripod / chair if nobody is free). Start filming before the countdown ends.",
     "automatically: drone video + CLEAN video + CSV; side video by the helper's phone",
     "hover still (sticks busy <= 10 %, drift <= 5 %); every step settles <= 3 s, overshoot <= 15 %",
     ["run_with_adb.py", "session.py", "--auto", "--model", "yolo11m.pt", "--only", "STAND TEST,STEP TEST"],
     ["Did it run to the landing? (y/n)", "Side video filmed? (y/n)", "Did the drone wobble by eye? (no / a bit / a lot)"]),
    ("above_hand", "4. FROM ABOVE BY HAND - no flying (Gabi: hold it high and walk around the room)", "-",
     "Drone ON, propellers NOT spinning (do not take off). Laptop only WATCHES (--dry: sends nothing). Esc = end.",
     "Turban on. Walk slowly around the room for 1 min, turn your back twice, then stand under the drone.",
     "One helper holds the drone HIGH (standing on a chair or arm up, ~2.5 m), camera pointing down at the user; "
     "a second person walks past once.",
     "automatically: video + CLEAN video + CSV (how the user looks from above)", "user found and kept from above",
     ["run_with_adb.py", "m06_follow.py", "--live", "--dry", "--colour", "--model", "yolo11m.pt"],
     ["User kept from above? (mostly / sometimes / no)", "Anything odd? (short text or Enter)"]),
    ("ladder_above", "5. GABI'S LADDER FROM ABOVE - same two tests, drone high, camera down (INDOORS)", "battery 1 (change if < 60 %)",
     "Everything BY ITSELF: take-off, then it CLIMBS by itself - watch the DRONE by eye against a tape mark on the wall "
     "(DJI Fly shows NO height in Manual Control) and press SPACE at ~3 m (1 m below the ceiling; Esc if too close). Camera tilts down by itself, it keeps the distance it starts at, lands by itself.",
     "Turban on, about 3 m in front of the drone. Same as step 3: STAND still 1 min, then ONE step per beep "
     "(away x3, right x3, left x3). " + CARD,
     "SIDE CAMERA again: the same helper films the whole test from the side, drone + user in the picture.",
     "automatically: drone video + CLEAN video + CSV; side video by the helper's phone",
     "same pass lines as step 3 - and the user is still recognised from above",
     ["run_with_adb.py", "session.py", "--auto", "--model", "yolo11m.pt", "--only", "STAND ABOVE,STEP ABOVE"],
     ["Did it run to the landing? (y/n)", "Side video filmed? (y/n)", "Height reached (m, guess)", "Wobble by eye? (no / a bit / a lot)"]),
    ("runA", "6. RUN A - the flight version as it is today", "battery 2",
     "Stand behind the laptop, phone in hand. The drone takes off BY ITSELF after a 10 s countdown and lands by itself.",
     "Turban on, 4 m in front of the drone, facing it. " + CARD,
     "Stay 5 m behind the laptop, out of the picture.",
     "automatically: video with boxes + CLEAN video + CSV", "follows >= 80 % in FOLLOW, never the wrong person",
     ["run_with_adb.py", "session.py", "--auto", "--model", "yolo11m.pt"],
     ["Did it run to the landing? (y/n)", "Anything odd? (short text or Enter)"]),
    ("runB", "7. RUN B - the SAME walk with the improvements", "battery 3",
     "Exactly as RUN A. (Camera auto-tilt is added only if the ground tilt check passed.)",
     "Exactly as RUN A, same place, same card - so A and B can be compared.",
     "Stay 5 m behind the laptop, out of the picture.",
     "automatically: video + CLEAN video + CSV", "better than A, never the wrong person, no wobble",
     ["run_with_adb.py", "session.py", "--auto", "--model", "yolo11m.pt", *PROFILE_B],
     ["Did it run to the landing? (y/n)", "Better / same / worse than A by eye?"]),
    ("outframe", "8. Out of the picture - does it find the user again?", "battery 1 recharged (or a 4th)",
     "Take off BY HAND (phone), hover at about 1.5 m facing the user 4 m away. The laptop then turns the drone only. Esc = end.",
     "Walk slowly OUT of the picture to the LEFT, wait 5 s, come back. Then the same to the RIGHT. Then stand still.",
     "Stay behind the laptop.",
     "automatically: video + CLEAN video + CSV", "finds the user again (write the seconds)",
     ["run_with_adb.py", "m06_follow.py", "--live", "--colour", "--model", "yolo11m.pt", "--search-lost"],
     ["Found again after LEFT? seconds (or no)", "After RIGHT? seconds (or no)"]),
    ("manual", "9. Filming steps - SPACE goes to the next step", "any charged battery",
     "Take off by hand. In READY (hover 1.5 m) press SPACE only after the crossings are filmed. FROM ABOVE: climb BY HAND to "
     "3.5-4 m first, then SPACE (the camera tilts down by itself). DELAY TEST and TURN SPEED then run by themselves. Esc = end.",
     "READY: stand 4 m in front, still. FROM ABOVE (40 s): walk slowly in a circle, then turn your back once.",
     "READY (about 2 min): 2-3 people walk BETWEEN the drone and the user, 10 times: slowly, fast, two together, and one in "
     "a red or similar shirt walking next to the user. FROM ABOVE: one person crosses once.",
     "automatically: everything filmed (crossings = clips for counting ID swaps later)", "crossings filmed, delay x10 measured",
     ["run_with_adb.py", "session.py", "--model", "yolo11m.pt"], ["How many crossings filmed? (number)", "From above done? (y/n)"]),
    ("results", "10. Results table for today (no flying)", "-",
     "Nothing - the laptop makes the table.", "-", "-", "nothing", "-",
     ["m06_control_quality.py", "--today"], []),
]


# ---- NO-TANGENT RULES (Dareen 7.12: the 25.11 day lost time + battery on side discussions) ----
MUST = ("check", "ground", "ladder", "ladder_above")          # Gabi's ladder level + from above (ground = camera tilt check)
BUDGET = {"check": 3, "ground": 5, "ladder": 8, "above_hand": 4, "ladder_above": 10, "runA": 8, "runB": 8,
          "outframe": 5, "manual": 15, "results": 2}            # minutes per step, incl. take-off + landing
RULES = """RULES FOR TODAY (agreed before the day):
  1. Only the steps on this list, in this order. Skipping is allowed, adding is not.
  2. No code changes today. If something breaks: skip the step, write what happened (I), we fix it at home.
  3. New idea / 'let's also try...' -> press I: it is parked in the field note for AFTER the flight day.
  4. Every step has a time budget. Over budget -> the guide says so -> move on.
  5. MUST steps first (Gabi's ladder level + from above, with the side video). After them everything is a bonus.
  6. A failed MUST step may be repeated ONCE. Nothing else is repeated."""


def plan_table():
    print("\nTODAY'S PLAN")
    total = 0
    for st in STEPS:
        total += BUDGET.get(st[0], 5)
        print(f"  {'MUST' if st[0] in MUST else 'nice'}  {BUDGET.get(st[0], 5):>3} min  {st[1]}")
    print(f"  total about {total} min (+ battery changes)\n")
    print(RULES)


def show(s, cmd):
    _key, title, batt, pilot, user, helpers, filmed, pas, _cmd, _q = s
    print("\n" + "=" * 78 + f"\n{title}    [{batt}]\n" + "=" * 78)
    print(f"  PILOT  : {pilot}\n  USER   : {user}\n  HELPERS: {helpers}\n  FILMED : {filmed}\n  PASS   : {pas}")
    print(f"  SAFETY : {SAFETY}\n  COMMAND: python {' '.join(cmd)}")


def new_files(since):
    if not EV.exists():
        return []
    return sorted(p.name for p in EV.glob("*") if p.is_file() and p.stat().st_mtime >= since)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rehearse", action="store_true")
    a = ap.parse_args()
    note = ROOT / "2_MILESTONES" / f"M06_field_day_{time.strftime('%d.%m')}.md"
    lines = [f"# Field day {time.strftime('%d.%m.%Y')} - written by flight_day.py, then completed with Claude",
             f"Run B switches: `{' '.join(PROFILE_B) or '(none)'}`", "",
             "| step | started | minutes | answers | files made |", "|---|---|---|---|---|"]
    tilt_ok = False
    ladder_md = []
    print("\nFLIGHT DAY GUIDE - Enter = start the step, S = skip, I = park an idea, Q = end the day.")
    plan_table()
    ideas, over, day0 = [], [], time.time()
    must_left = [k for k in MUST]
    for s in STEPS:
        key, title, cmd, qs = s[0], s[1], list(s[8]), s[9]
        if key == "runB" and tilt_ok:
            cmd.append("--auto-tilt")
        show(s, cmd)
        if a.rehearse:
            continue
        print(f"  BUDGET : {BUDGET.get(key, 5)} min   ({'MUST' if key in MUST else 'nice to have'})   "
              f"day so far: {(time.time() - day0) / 60:.0f} min")
        while True:
            c = input("\n  Enter = start, S = skip, I = park an idea, Q = end the day: ").strip().lower()
            if c != "i":
                break
            idea = input("  Idea (one line, it waits for AFTER today): ").strip()
            if idea:
                ideas.append(f"{time.strftime('%H:%M')} (before {title.split(' - ')[0]}): {idea}")
                print("  Parked. Back to the plan.")
        if c == "q":
            break
        if c == "s":
            lines.append(f"| {title} | skipped | - | - | - |")
            continue
        tries = 0
        while True:
            t0 = time.time()
            subprocess.run([PY, *cmd], cwd=HERE)
            tries += 1
            if key in MUST and tries == 1 and key not in ("check", "results"):
                r = input("  Did this MUST step work? Enter = yes / R = it failed, repeat it ONCE: ").strip().lower()
                if r == "r":
                    print("  Repeating once (rule 6).")
                    continue
            break
        mins = (time.time() - t0) / 60
        if mins > BUDGET.get(key, 5):
            over.append(f"{title}: {mins:.0f} min (budget {BUDGET.get(key, 5)})")
            print(f"\n  !! OVER BUDGET: {mins:.0f} min for a {BUDGET.get(key, 5)}-min step. Move on to the next step (rule 4).")
        if key in must_left:
            must_left.remove(key)
            if not must_left:
                print("\n  *** ALL MUST STEPS DONE. Everything after this is a bonus. Short on battery or time -> Q. ***")
        ans = []
        for q in qs:
            r = input(f"  {q} ").strip()
            ans.append(f"{q.split('?')[0]}: {r or '-'}")
            if key == "ground" and q.startswith("Camera tilt"):
                tilt_ok = r.lower().startswith("y")
        files = ", ".join(f"`{f}`" for f in new_files(t0)) or "-"
        if key in ("ladder", "ladder_above"):          # Gabi's numbers right away (settle time, overshoot, hover drift)
            made = [f for f in new_files(t0) if f.startswith("session_") and f.endswith(".csv")]
            if made:
                r = subprocess.run([PY, "m06_ladder.py", str(EV / made[-1])], cwd=HERE, capture_output=True, text=True)
                print(r.stdout)
                ladder_md.extend(["", f"### Gabi's ladder ({made[-1]})", *r.stdout.splitlines()[2:]])
        lines.append(f"| {title} | {time.strftime('%H:%M', time.localtime(t0))} | {(time.time() - t0) / 60:.1f} | "
                     f"{'; '.join(ans) or '-'} | {files} |")
        extra = (["", "## Ideas parked during the day (for AFTER the flight day - not done today)", *[f"- {i}" for i in ideas]]
                 if ideas else []) + (["", "## Over budget", *[f"- {o}" for o in over]] if over else [])
        note.write_text("\n".join(lines + ladder_md + extra) + "\n", encoding="utf-8")      # saved after every step: nothing lost if it stops
    if not a.rehearse and len(lines) > 5:              # at least one step done or skipped
        lines += ladder_md
        if ideas:
            lines += ["", "## Ideas parked during the day (for AFTER the flight day - not done today)", *[f"- {i}" for i in ideas]]
        if over:
            lines += ["", "## Over budget", *[f"- {o}" for o in over]]
        lines += ["", f"Day length: {(time.time() - day0) / 60:.0f} min. MUST steps not done: {', '.join(must_left) or 'none'}."]
        lines += ["", "## Next (Claude, after 'flight day done')",
                  "A vs B table, FPS live on battery from the CSVs (R4), tracker re-runs on the CLEAN videos (R1), losses/recovery,",
                  "crossing clips for CVAT (R3/R6), delay x10 mean +- sd, control quality vs 25.11."]
        note.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"\nField note written: {note}\nTell Claude: 'flight day done'.")


if __name__ == "__main__":
    main()
