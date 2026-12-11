"""Tracking numbers per test (10.12) - the work-plan tracking requirement: 60 s tracking, LOSSES and RECOVERY TIME.
    python track_metrics.py                 -> today's session CSVs (3_EVIDENCE/m06_tracking/session_<today>_*.csv)
    python track_metrics.py <csv> [<csv>..] -> those files
Per test (rows with running = 1), time-weighted (frame gaps capped at 0.5 s):
  following %      share of the time in FOLLOWING (YOLO box + tracker + identity)
  +turban %        share of the time following OR steering on the turban patch from above (steer = turban)
  losses           FOLLOWING -> not FOLLOWING, lasting >= 0.5 s (shorter blips are not counted)
  recovery s       median / max time from a loss back to FOLLOWING (open loss at the end = 'not back')
  longest s        longest continuous FOLLOWING stretch
  id changes       the followed track number changed (a re-lock on a NEW number; may be the same person - check the video)
  auto / helped    11.12 (original requirement "automatic return"): a recovered loss is HELPED if a 'come back' voice prompt was
                   said during it (the user was asked to move), else AUTO (the drone found the user by itself). auto<=5s = AUTO and
                   back within 5 s. Limit: a user who walks back without a prompt still counts as AUTO - the side video settles it.
Measured from the log = what the code believed. Wrong person needs the video (or hand labels).
"""
import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "3_EVIDENCE" / "m06_tracking"
MIN_LOSS_S = 0.5
AUTO_FAST_S = 5.0
GAP_CAP = 0.5


def rows_of(path):
    with open(path, newline="", encoding="utf-8", errors="ignore") as f:
        r = list(csv.reader(f))
    if not r or r[0][:2] != ["time_s", "step"]:
        return []
    h = r[0]
    out = []
    for x in r[1:]:
        if len(x) < 5:
            continue
        try:
            t = float(x[0])
        except ValueError:
            continue
        if x[1] in ("", "READY", "END") or (len(x) > 2 and x[2] != "1"):
            continue
        if len(x) < len(h) - 1 and "," in "".join(x):        # event lines at the end of the file
            continue
        d = dict(zip(h, x))
        if d.get("state") not in ("FOLLOWING", "UNSURE", "LOST"):
            continue
        out.append((t, d["step"], d["state"], d.get("user_id", ""), d.get("steer", "")))
    return out


def prompts_of(path):
    """times (s) of 'come back' voice prompts from the EVENTS part of a session CSV"""
    out = []
    with open(path, newline="", encoding="utf-8", errors="ignore") as f:
        ev = False
        for x in csv.reader(f):
            if x and x[0] == "EVENTS":
                ev = True
                continue
            if ev and len(x) >= 2 and "come back" in ",".join(x[1:]).lower():
                try:
                    out.append(float(x[0]))
                except ValueError:
                    pass
    return out


def metrics(rows, prompts=()):
    tot = fol = tur = 0.0
    losses, rec, longest = [], [], 0.0
    run_start = loss_start = None
    last_id, id_changes = None, 0
    auto = helped = auto_fast = 0
    for i, (t, _, st, uid, steer) in enumerate(rows):
        dt = min(GAP_CAP, rows[i + 1][0] - t) if i + 1 < len(rows) else 0.0
        tot += dt
        if st == "FOLLOWING":
            fol += dt
            tur += dt
            if uid:
                if last_id is not None and uid != last_id:
                    id_changes += 1
                last_id = uid
            if run_start is None:
                run_start = t
            if loss_start is not None:
                if t - loss_start >= MIN_LOSS_S:
                    losses.append(loss_start)
                    rec.append(t - loss_start)
                    if any(loss_start <= p <= t for p in prompts):
                        helped += 1
                    else:
                        auto += 1
                        auto_fast += (t - loss_start) <= AUTO_FAST_S
                loss_start = None
        else:
            if steer == "turban":
                tur += dt
            if run_start is not None:
                longest = max(longest, t - run_start)
                run_start = None
            if loss_start is None and i > 0:
                loss_start = t
    end_t = rows[-1][0] if rows else 0.0
    if run_start is not None:
        longest = max(longest, end_t - run_start)
    open_loss = loss_start is not None and end_t - loss_start >= MIN_LOSS_S
    return dict(dur=tot, fol=100 * fol / tot if tot else 0, tur=100 * tur / tot if tot else 0,
                losses=len(losses) + (1 if open_loss else 0), rec=sorted(rec), open_loss=open_loss,
                longest=longest, id_changes=id_changes, auto=auto, helped=helped, auto_fast=auto_fast)


def main():
    files = [Path(p) for p in sys.argv[1:]] or sorted(q for q in ROOT.glob(f"session_{time.strftime('%Y%m%d')}_*.csv") if "_SIM" not in q.name)
    files = [f for f in files if f.exists()]
    if not files:
        print("no session CSV found")
        return
    print(f"{'file':34s} {'test':14s} {'s':>5s} {'follow%':>8s} {'+turban%':>9s} {'losses':>6s} {'recov med/max s':>16s} {'longest s':>9s} {'id chg':>6s} {'auto/helped':>11s} {'auto<=5s':>8s}")
    for f in files:
        rows = rows_of(f)
        pr = prompts_of(f)
        for step in dict.fromkeys(r[1] for r in rows):
            m = metrics([r for r in rows if r[1] == step], pr)
            if m["dur"] < 5:
                continue
            rc = m["rec"]
            rtxt = (f"{rc[len(rc) // 2]:.1f}/{rc[-1]:.1f}" if rc else "-") + (" +open" if m["open_loss"] else "")
            print(f"{f.name[:34]:34s} {step[:14]:14s} {m['dur']:5.0f} {m['fol']:8.1f} {m['tur']:9.1f} {m['losses']:6d} "
                  f"{rtxt:>16s} {m['longest']:9.1f} {m['id_changes']:6d} {str(m['auto']) + '/' + str(m['helped']):>11s} {m['auto_fast']:8d}")


if __name__ == "__main__":
    main()
