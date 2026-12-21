"""
m06_ladder.py - Project 3760 (7.12): numbers for GABI'S LADDER (meeting 7.12: "first stability, then one step at a time").

Reads a flight log session_*.csv (session.py) and measures the two ladder tests:

STAND TEST (user stands still 60 s, drone should hover still)
  following %      share of the test with the user held (FOLLOWING)
  sticks busy %    share of frames where our code sent ANY stick (yaw or forward != 0) - a still scene should give ~0
  drift x / y      how much the user's box centre wanders in the picture (std, in % of picture width / height)
                   = the drone's own wobble + drift seen from its camera (the side video shows it from outside)
  size drift       std of box height (% of picture height) = forward/back drift

STEP TEST (on each beep the user takes ONE step, then stands still)
  per step: settle time  seconds from the beep until the drone is quiet again (no stick for 1.0 s and user inside the
                         dead band) - includes the user's own step (~1 s) and the ~0.5 s loop delay
            overshoot    largest off-centre on the OTHER side after the turn (% of half width) - 0 = no overshoot
            settled      yes / no (quiet before the next beep)
Usage:  python m06_ladder.py [session_....csv]      (default: the newest session_*.csv in 3_EVIDENCE/m06_tracking)
Output: printed table + M05_data/results/ladder/<log name>.md
"""
import csv
import sys
from pathlib import Path

import numpy as np

import m06_follow as F

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "3_EVIDENCE" / "m06_tracking"
OUT = ROOT / "M05_data" / "results" / "ladder"
QUIET_S = 1.0


def frame_size(csv_path):
    try:
        import cv2
        csv_path = Path(csv_path)          # 18.12 FIX: the CLEAN video first - the annotated .mp4 has an info strip (1080x908 vs 608)
        for v in (csv_path.with_name(csv_path.stem + "_raw.mp4"), csv_path.with_suffix(".mp4")):
            if v.exists():
                cap = cv2.VideoCapture(str(v))
                w, h = int(cap.get(3)), int(cap.get(4))
                if w and h:
                    return w, h
    except Exception:
        pass
    return 1080, 608


def load(path):
    rows, events, in_ev = [], [], False
    i_turb = 14                                   # 11.12: column found by NAME (session.py added drone_H_m before it)
    with open(path, newline="") as f:
        for r in csv.reader(f):
            if not r:
                continue
            if r[0] == "EVENTS":
                in_ev = True
                continue
            if in_ev:
                if len(r) >= 2:
                    events.append((float(r[0]), r[1]))
                continue
            if r[0] == "time_s":
                i_turb = r.index("turban_score") if "turban_score" in r else 14
                continue
            try:
                rows.append(dict(t=float(r[0]), step=r[1], running=r[2] == "1", state=r[3],
                                 box=[float(v) for v in r[5:9]] if r[5] else None,
                                 yaw=float(r[9] or 0), fwd=float(r[10] or 0), side=float(r[11] or 0),
                                 fps=float(r[12]) if len(r) > 12 and r[12] else None,
                                 batt=float(r[13]) if len(r) > 13 and r[13] else None,
                                 turban=float(r[i_turb]) if len(r) > i_turb and r[i_turb] else None))
            except ValueError:
                break
    return rows, events


def stand(rows, W, H, name="STAND TEST"):
    run = [r for r in rows if r["step"] == name and r["running"]]
    if not run:
        return None
    held = [r for r in run if r["state"] == "FOLLOWING" and r["box"]]
    busy = sum(1 for r in run if abs(r["yaw"]) > 1e-6 or abs(r["fwd"]) > 1e-6 or abs(r.get("side", 0)) > 1e-6)
    out = dict(seconds=round(run[-1]["t"] - run[0]["t"], 1), frames=len(run),
               following=round(100 * len(held) / len(run), 1), busy=round(100 * busy / len(run), 1))
    if len(held) > 5:
        cx = np.array([(r["box"][0] + r["box"][2]) / 2 / W for r in held])
        cy = np.array([(r["box"][1] + r["box"][3]) / 2 / H for r in held])
        hh = np.array([(r["box"][3] - r["box"][1]) / H for r in held])
        out.update(drift_x=round(100 * cx.std(), 1), drift_y=round(100 * cy.std(), 1), size=round(100 * hh.std(), 1))
    tb = [r["turban"] for r in held if r.get("turban") is not None]
    if tb:                                     # flight test of the 7.12 turban colour fix (wider hue under lamps)
        out["turban_seen"] = round(100 * sum(v >= 0.5 for v in tb) / len(tb), 1)
    return out


def steps_above(rows, events, W, H, name="STEP ABOVE", dead=0.08):
    """18.12 FIX: from above the drone moves on TWO axes (forward/back + sideways). The old steps() looked only at the
    sideways offset x and called the drone 'quiet' without checking the SIDE stick -> 'away' steps (forward axis) were never
    scored for overshoot and could count as settled while the drone still slid sideways.
    Offsets here: ex = x_centre/W - 0.5, ey = y_centre/H - 0.5 (same units as the controller, dead band 0.08).
      settle    = beep -> first moment ALL sticks are 0 AND |ex|,|ey| <= dead, held for QUIET_S
      overshoot = on the axis that moved first: largest offset on the OTHER side, as % of the first offset seen
      centred   = % of frames with the user inside the dead band on both axes (= 'did it centre me')"""
    run = [r for r in rows if r["step"] == name and r["running"]]
    if not run:
        return None
    t0, t1 = run[0]["t"], run[-1]["t"]
    beeps = [t for t, e in events if t0 - 0.5 <= t <= t1 and e.startswith(("SAY ", "ALERT ")) and "step" in e.lower()
             and "Step test" not in e]
    out = []
    for i, tb in enumerate(beeps):
        tn = beeps[i + 1] if i + 1 < len(beeps) else t1
        seg = [r for r in run if tb <= r["t"] < tn]
        off = [(((r["box"][0] + r["box"][2]) / 2) / W - 0.5, ((r["box"][1] + r["box"][3]) / 2) / H - 0.5) if r["box"] else None
               for r in seg]
        over, axis, peak = 0.0, None, 0.0
        for o in off:                                  # the axis that leaves the dead band first = the step direction
            if o is not None and max(abs(o[0]), abs(o[1])) > dead:
                axis = 0 if abs(o[0]) >= abs(o[1]) else 1
                break
        if axis is not None:
            vals = [o[axis] for o in off if o is not None]
            k0 = next(k for k, v in enumerate(vals) if abs(v) > dead)
            sg = 1.0 if vals[k0] > 0 else -1.0
            peak = max(v * sg for v in vals[k0:])
            back = max([0.0] + [-v * sg for v in vals[k0:]])
            over = back / peak if peak > 0 else 0.0
        settle, quiet_since = None, None
        moved = False                                  # 18.12: count 'quiet' only AFTER the step pushed her out of the centre
        for r, o in zip(seg, off):                     # (else a beep before she moved scored as 'settled in 0.01 s')
            if o is not None and max(abs(o[0]), abs(o[1])) > dead:
                moved = True
            if not moved:
                continue
            quiet = (abs(r["yaw"]) < 1e-6 and abs(r["fwd"]) < 1e-6 and abs(r.get("side", 0)) < 1e-6
                     and o is not None and abs(o[0]) <= dead and abs(o[1]) <= dead)
            if quiet:
                quiet_since = r["t"] if quiet_since is None else quiet_since
                if r["t"] - quiet_since >= QUIET_S:
                    settle = round(quiet_since - tb, 2)
                    break
            else:
                quiet_since = None
        held = sum(1 for r in seg if r["state"] == "FOLLOWING")
        cen = sum(1 for o in off if o is not None and abs(o[0]) <= dead and abs(o[1]) <= dead)
        out.append(dict(n=i + 1, settle=settle, overshoot=round(100 * over, 1), following=round(100 * held / max(1, len(seg)), 1),
                        centred=round(100 * cen / max(1, len(seg)), 1), axis="-" if axis is None else "side" if axis == 0 else "fwd"))
    return out


def steps(rows, events, W, name="STEP TEST"):
    run = [r for r in rows if r["step"] == name and r["running"]]
    if not run:
        return None
    t0, t1 = run[0]["t"], run[-1]["t"]
    beeps = [t for t, e in events if t0 - 0.5 <= t <= t1 and e.startswith(("SAY ", "ALERT ")) and "step" in e.lower()
             and "Step test" not in e]
    out = []
    for i, tb in enumerate(beeps):
        tn = beeps[i + 1] if i + 1 < len(beeps) else t1
        seg = [r for r in run if tb <= r["t"] < tn]
        xs = [((r["box"][0] + r["box"][2]) / 2 - W / 2) / (W / 2) if r["box"] else None for r in seg]
        first = next((x for x in xs if x is not None and abs(x) > F.X_DEAD), None)
        over = 0.0
        if first is not None:
            k0 = xs.index(first)
            other = [-x * np.sign(first) for x in xs[k0:] if x is not None]
            over = max([0.0] + other)
        settle, quiet_since = None, None
        for r, x in zip(seg, xs):
            quiet = abs(r["yaw"]) < 1e-6 and abs(r["fwd"]) < 1e-6 and x is not None and abs(x) <= F.X_DEAD
            if quiet:
                quiet_since = r["t"] if quiet_since is None else quiet_since
                if r["t"] - quiet_since >= QUIET_S:
                    settle = round(quiet_since - tb, 2)
                    break
            else:
                quiet_since = None
        held = sum(1 for r in seg if r["state"] == "FOLLOWING")
        out.append(dict(n=i + 1, settle=settle, overshoot=round(100 * over, 1), following=round(100 * held / max(1, len(seg)), 1)))
    return out


def main():
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else max((q for q in EV.glob("session_*.csv") if "_SIM" not in q.name), key=lambda q: q.stat().st_mtime)   # 10.12: never a simulator run
    W, H = frame_size(p)
    rows, events = load(p)
    lines = [f"# Gabi's ladder - {p.name}", "", f"Picture {W}x{H}. Measured from the drone log (the side video shows it from outside).", ""]
    found = False
    for label, sn, tn in (("level", "STAND TEST", "STEP TEST"), ("FROM ABOVE", "STAND ABOVE", "STEP ABOVE")):
        s = stand(rows, W, H, sn)
        if s:
            found = True
            lines += [f"## STAND - {label} (user still, drone should hover still)", "",
                      "| seconds | following % | sticks busy % | drift x % | drift y % | size drift % | turban seen % |", "|---|---|---|---|---|---|---|",
                      f"| {s['seconds']} | {s['following']} | {s['busy']} | {s.get('drift_x', '-')} | {s.get('drift_y', '-')} | {s.get('size', '-')} | {s.get('turban_seen', '-')} |",
                      "", "Pass (first targets): following >= 95 %, sticks busy <= 10 %, drift x <= 5 %. Turban seen % = share of "
                      "following frames with turban score >= 0.5 (flight test of the indoor colour fix).", ""]
        st = steps_above(rows, events, W, H, tn) if tn == "STEP ABOVE" else steps(rows, events, W, tn)
        if st:
            found = True
            ok = [x["settle"] for x in st if x["settle"] is not None]
            lines += [f"## STEP - {label} (one step, stand still)", "", "| step | axis | settle time s | overshoot % | following % | centred % |", "|---|---|---|---|---|---|"]
            lines += [f"| {x['n']} | {x.get('axis', 'side')} | {x['settle'] if x['settle'] is not None else 'not settled'} | {x['overshoot']} | {x['following']} | {x.get('centred', '-')} |" for x in st]
            lines += ["", f"Settled {len(ok)}/{len(st)} steps; median settle {np.median(ok):.2f} s." if ok else f"Settled 0/{len(st)} steps.",
                      "Pass (first targets): all steps settle, median <= 3 s, overshoot <= 15 %.", ""]
    hold = [e for _t, e in events if e.startswith("HOLD DISTANCE")]
    if hold:
        lines += ["Hold-the-start-distance targets: " + "; ".join(h.split(": ", 1)[1] for h in hold), ""]
    if not found:
        lines.append("No STAND TEST / STEP TEST in this log.")
    # ---- run summary, saved automatically (Dareen 8.12): battery, air time, climb, camera, settings ----
    ev = dict(events)
    args = next((e[5:] for _t, e in events if e.startswith("ARGS ")), "")
    bat = [r["batt"] for r in rows if r.get("batt")]
    fps = [r["fps"] for r in rows if r.get("fps")]
    t_up = next((t for t, e in events if e == "AUTO take off"), None)
    t_dn = next((t for t, e in events if e == "AUTO land"), rows[-1]["t"] if rows else None)
    air = round(t_dn - t_up) if t_up is not None and t_dn is not None else None
    climb = "; ".join(e for _t, e in events if e.startswith("CLIMB"))
    cam = "; ".join(e for _t, e in events if e.startswith("CAMERA"))
    alerts = sorted({e for _t, e in events if e.startswith("ALERT") or "FROZEN" in e or "SEARCH" in e})
    b0, b1 = (round(bat[0]), round(bat[-1])) if bat else ("-", "-")
    lines += ["## Run summary (saved automatically)", "",
              f"- test: {_test_name(args)}",
              f"- settings: `{args or '-'}`",
              f"- drone battery: {b0} % -> {b1} %" + (f" (used {b0 - b1} % in {air} s in the air)" if bat and air else ""),
              f"- air time: {air if air is not None else '-'} s; laptop FPS median {np.median(fps):.1f}" if fps else
              f"- air time: {air if air is not None else '-'} s",
              f"- climb: {climb or '-'}", f"- camera: {cam or '-'}", f"- alerts: {'; '.join(alerts) or 'none'}", ""]
    # one line per run in the day table (both ladder kinds)
    sa = stand(rows, W, H, "STAND ABOVE") or stand(rows, W, H, "STAND TEST") or {}
    sp = steps_above(rows, events, W, H, "STEP ABOVE") or steps(rows, events, W, "STEP TEST") or []
    ok = [x["settle"] for x in sp if x["settle"] is not None]
    OUT.mkdir(parents=True, exist_ok=True)
    day = OUT / f"day_{p.stem.split('_')[1]}.md"
    if not day.exists():
        day.write_text("# Test runs of the day (one line per run, written by m06_ladder.py)\n\n| log | settings | battery % | air s | "
                       "climb | stand following % | stand drift x/y % | turban seen % | steps settled | median settle s |\n"
                       "|---|---|---|---|---|---|---|---|---|---|\n", encoding="utf-8")
    old = day.read_text(encoding="utf-8")
    if p.stem not in old:
        short = args.replace("--model yolo11m.pt ", "").replace("--auto ", "")
        tname = ""                                   # 13.12: the test's simple name (number = order of the day) next to the log
        try:
            import re
            import test_set as _TS
            mt = re.search(r"--test (\S+)", args or "")
            tname = f" **{_TS.simple_name(mt.group(1))}**" if mt else ""
        except Exception:
            pass
        day.write_text(old + f"| {p.stem}{tname} | `{short}` | {b0}->{b1} | {air if air is not None else '-'} | {climb.split(':', 1)[-1].strip() if climb else '-'} | "
                       f"{sa.get('following', '-')} | {sa.get('drift_x', '-')}/{sa.get('drift_y', '-')} | {sa.get('turban_seen', '-')} | "
                       f"{len(ok)}/{len(sp) if sp else '-'} | {round(float(np.median(ok)), 2) if ok else '-'} |\n", encoding="utf-8")
    lines += [f"Day table: {day}", ""]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / (p.stem + ".md")).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def _test_name(args):
    """13.12: '--test A3V' -> 'test 6, TWO VIEWS' (numbers = the order of the flight day, test_set.SIMPLE)"""
    try:
        import re
        import test_set as _TS
        mt = re.search(r"--test (\S+)", args or "")
        return _TS.simple_name(mt.group(1)) if mt else "-"
    except Exception:
        return "-"


if __name__ == "__main__":
    main()
