"""How well did the drone keep the user centred? (7.12, Dareen) - from the flight logs (_follow.csv / session_*.csv).

Standard follow-me controller measures, only over the time the drone was FOLLOWING (user box held):
  centred %        user centre inside the dead band (|x error| <= X_DEAD = 0.15 of half the picture) = no turn needed
  mean |x| / RMS   how far off-centre on average (0 = middle, 1 = picture edge)
  edge %           user centre in the outer 30 % of each side (|x| > 0.7) = close to escaping
  yaw at max %     turn stick at the 25.11 cap (|yaw| >= 0.2) = turning as fast as allowed, cannot catch up faster
  flips / min      turn direction changes per minute of following (wobble); twin.py counts them the same way
  size error       only for runs with distance control: mean |box height / picture height - TARGET_H|
Usage:  python m06_control_quality.py            (the 25.11 real flights, table to M05_data/results/control_quality_07.12/)
        python m06_control_quality.py FILE.csv ... [--w 1080 --h 608]
"""
import argparse
import csv
from pathlib import Path

import m06_follow as F

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "3_EVIDENCE" / "m06_tracking"
# the 25.11 REAL flights (see M05_data/results/m06_loss_recovery_06.12/flight_table.md); simulator replays + table tests excluded
FLIGHTS = [("flight, yaw only, run 1 (16:24)", "live_20261125_162446_follow.csv", None),
           ("flight, yaw only, run 3 (16:33)", "live_20261125_163306_follow.csv", None),
           ("flight, distance + yaw (16:34)", "live_20261125_163435_follow.csv", None),
           ("flight, distance + yaw (16:40)", "live_20261125_164024_follow.csv", None),
           ("auto run, TURN test", "session_20261125_184201.csv", "TURN"),
           ("auto run, FOLLOW test", "session_20261125_184201.csv", "FOLLOW"),
           ("auto run, SIDE test", "session_20261125_184201.csv", "SIDE")]


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def quality(rows, W, H):
    t = [f(r["time_s"]) for r in rows]
    dur = (t[-1] - t[0]) if len(t) > 1 else 0.0
    xs, hs, ys, foll_t, flips, last = [], [], [], 0.0, 0, 0
    fwd_used = any(abs(f(r.get("forward")) or 0) > 0 for r in rows)
    for k, r in enumerate(rows):
        dt = (t[k + 1] - t[k]) if k + 1 < len(rows) else 0.0
        if r["state"] != "FOLLOWING" or f(r.get("x1")) is None:
            continue
        x1, y1, x2, y2 = (f(r[c]) for c in ("x1", "y1", "x2", "y2"))
        xs.append(((x1 + x2) / 2 - W / 2) / (W / 2))
        hs.append((y2 - y1) / H)
        foll_t += min(dt, 0.5)
        y = f(r.get("yaw")) or 0.0
        ys.append(abs(y))
        sg = (y > 0) - (y < 0)
        if sg and last and sg != last:
            flips += 1
        if sg:
            last = sg
    n = len(xs)
    if not n:
        return {"dur_s": round(dur, 1), "following_s": 0}
    ax = [abs(x) for x in xs]
    out = {"dur_s": round(dur, 1), "following_s": round(foll_t, 1),
           "centred_%": round(100 * sum(a <= F.X_DEAD for a in ax) / n, 1),
           "mean_abs_x": round(sum(ax) / n, 3), "rms_x": round((sum(a * a for a in ax) / n) ** 0.5, 3),
           "edge_%": round(100 * sum(a > 0.7 for a in ax) / n, 1),
           "yaw_at_max_%": round(100 * sum(v >= 0.199 for v in ys) / n, 1),
           "flips_per_min": round(flips / max(foll_t / 60, 1e-6), 1)}
    if fwd_used:
        out["size_err"] = round(sum(abs(h - F.TARGET_H) for h in hs) / n, 3)
    return out


def load(path, step=None):
    rows = []
    for r in csv.DictReader(open(path, newline="")):
        if f(r.get("time_s")) is None:                 # session CSVs end with an EVENTS block
            break
        rows.append(r)
    if step:
        rows = [r for r in rows if r.get("step", "").upper().startswith(step) and r.get("running") == "1"]
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--w", type=int, default=1080)
    ap.add_argument("--h", type=int, default=608)
    ap.add_argument("--today", action="store_true", help="all of today's logs in 3_EVIDENCE/m06_tracking (session logs split per test)")
    ap.add_argument("--out", default=str(ROOT / "M05_data" / "results" / "control_quality_07.12" / "flight_table.md"))
    a = ap.parse_args()
    runs = [(Path(p).name, p, None) for p in a.files] if a.files else [(n, EV / c, s) for n, c, s in FLIGHTS]
    if a.today:
        import time as _t
        day = _t.strftime("%Y%m%d")
        runs = []
        for p in sorted(EV.glob(f"*{day}*.csv")):
            if p.name.startswith("session_"):
                runs += [(f"{p.stem} {st}", p, st) for st in ("TURN", "FOLLOW", "SIDE", "ORBIT", "FROM ABOVE")]
            else:
                runs.append((p.stem, p, None))
        a.out = str(ROOT / "M05_data" / "results" / f"control_quality_{day}.md")
    cols = ["dur_s", "following_s", "centred_%", "mean_abs_x", "rms_x", "edge_%", "yaw_at_max_%", "flips_per_min", "size_err"]
    lines = ["| run | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for name, path, step in runs:
        q = quality(load(path, step), a.w, a.h)
        lines.append(f"| {name} | " + " | ".join(str(q.get(c, "-")) for c in cols) + " |")
    print("\n".join(lines))
    if not a.files or a.today:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("->", a.out)


if __name__ == "__main__":
    main()
