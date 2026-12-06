"""
m06_loss_recovery.py - Project 3760, M06: tracking LOSSES and RECOVERY TIME (work plan, M06 test line).

The approved work plan asks for: "continuous tracking, number of tracking losses and recovery time measured and
documented" and a comparison table of tracking methods (losses, recovery time).
This script reads the per-frame CSVs that our tools already write and counts them. Standard library only.

Two CSV formats are understood (detected from the header):
  A) m06_track.py frames CSV  (columns: frame,time_s,new_source,user_id,x1,...)   -> "user known" = new_source != none
  B) m06_follow.py follow CSV (columns: time_s,state,user_id,x1,...)               -> "user known" = a user box is present

Definitions (written into the output so nobody has to guess):
  * known      : the system holds a box it believes is THE user in that sample (it does NOT prove it is the right
                 person - wrong-person follows are counted by eye / against labels, separately).
  * first find : time until the user is known for the first time (acquisition, NOT counted as a loss).
  * loss       : a run of samples without a user AFTER the first find.
  * recovery   : length of that run = time until the user is known again. A run that lasts to the end of the clip is a
                 loss that was never recovered (reported as "not recovered", left out of the mean/median).
  * LOST (>= 2 s): losses at least as long as m06_follow.py's LOST_AFTER, where the drone hovers and the pilot lands.
  * longest continuous: longest period in which the user stays known (gaps shorter than --bridge s are bridged;
                 default 0 = no bridging).

Usage (run from 1_CODE, any python):
  python m06_loss_recovery.py path\\to\\a_follow.csv  [more files or folders ...]  [--out table.md] [--csv table.csv]
  python m06_loss_recovery.py ..\\M05_data\\results\\m06_all_trackers_24.11       (a folder = all *_frames.csv in it)
  python m06_loss_recovery.py ..\\3_EVIDENCE\\m06_tracking\\*_follow.csv
"""
import argparse
import csv
import glob
import os
import statistics
import sys

LOST_AFTER = 2.0     # same as m06_follow.py


def read_samples(path):
    """-> list of (time_s, known: bool), and the format letter."""
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames or []
        fmt = "A" if "new_source" in cols else ("B" if "state" in cols else None)
        if fmt is None or "time_s" not in cols:
            raise ValueError("not a tracker/follow CSV (need time_s and new_source or state)")
        out = []
        for r in rd:
            try:
                t = float(r["time_s"])
            except (TypeError, ValueError):
                continue
            if fmt == "A":
                known = (r.get("new_source") or "none").strip().lower() != "none"
            else:
                known = bool((r.get("x1") or "").strip())
            out.append((t, known))
    out.sort(key=lambda s: s[0])
    return out, fmt


def analyse(samples, bridge=0.0):
    if not samples:
        return None
    ts = [t for t, _ in samples]
    step = statistics.median([b - a for a, b in zip(ts, ts[1:])]) if len(ts) > 1 else 0.0
    dur = ts[-1] - ts[0] + step
    known = [k for _, k in samples]
    first = next((i for i, k in enumerate(known) if k), None)
    res = {"samples": len(samples), "duration_s": round(dur, 1), "step_s": round(step, 3),
           "known_%": round(100 * sum(known) / len(known), 1)}
    if first is None:
        res.update({"first_find_s": None, "losses": 0, "not_recovered": 0, "lost_ge2s": 0, "recovery_mean_s": None,
                    "recovery_median_s": None, "recovery_max_s": None, "longest_continuous_s": 0.0,
                    "note": "user never found"})
        return res
    res["first_find_s"] = round(ts[first] - ts[0], 2)
    # gaps after the first find: (start index, end index exclusive)
    gaps, i, n = [], first, len(known)
    while i < n:
        if known[i]:
            i += 1
            continue
        j = i
        while j < n and not known[j]:
            j += 1
        gaps.append((i, j))
        i = j
    rec, unrec, lost2 = [], 0, 0
    for a, b in gaps:
        if b >= n:                       # runs to the end of the clip: never recovered
            unrec += 1
            if ts[-1] - ts[a] + step >= LOST_AFTER:
                lost2 += 1
        else:
            d = ts[b] - ts[a]            # from first missing sample to the first known sample again
            rec.append(d)
            if d >= LOST_AFTER:
                lost2 += 1
    res.update({"losses": len(gaps), "not_recovered": unrec, "lost_ge2s": lost2,
                "recovery_mean_s": round(statistics.mean(rec), 2) if rec else None,
                "recovery_median_s": round(statistics.median(rec), 2) if rec else None,
                "recovery_max_s": round(max(rec), 2) if rec else None})
    # longest continuous known period (optionally bridging short gaps)
    best = cur_start = None
    last_known_t = None
    for t, k in samples:
        if k:
            if cur_start is None or (last_known_t is not None and t - last_known_t > bridge + step * 1.5):
                cur_start = t
            last_known_t = t
            best = max(best or 0.0, last_known_t - cur_start + step)
    res["longest_continuous_s"] = round(best or 0.0, 1)
    return res


def collect(paths):
    files = []
    for p in paths:
        if os.path.isdir(p):
            files += sorted(glob.glob(os.path.join(p, "*_frames.csv"))) + sorted(glob.glob(os.path.join(p, "*_follow*.csv")))
        else:
            hits = glob.glob(p)
            files += sorted(hits) if hits else [p]
    return files


def main():
    ap = argparse.ArgumentParser(description="M06: tracking losses and recovery time from per-frame CSVs")
    ap.add_argument("paths", nargs="+", help="CSV files, globs or folders")
    ap.add_argument("--bridge", type=float, default=0.0, help="bridge gaps shorter than this many s when finding the longest continuous period")
    ap.add_argument("--out", help="write the markdown table here")
    ap.add_argument("--csv", help="write the numbers as CSV here")
    a = ap.parse_args()

    rows = []
    for f in collect(a.paths):
        try:
            samples, fmt = read_samples(f)
        except Exception as e:
            print(f"skip {os.path.basename(f)}: {e}", file=sys.stderr)
            continue
        r = analyse(samples, a.bridge)
        if r is None:
            continue
        r["file"] = os.path.basename(f)
        rows.append(r)
    if not rows:
        sys.exit("no usable CSV files found")

    cols = ["file", "duration_s", "known_%", "first_find_s", "losses", "not_recovered", "lost_ge2s",
            "recovery_mean_s", "recovery_median_s", "recovery_max_s", "longest_continuous_s"]
    head = ["file", "dur s", "known %", "first find s", "losses", "not recovered", "LOST >= 2 s",
            "recovery mean s", "median s", "max s", "longest continuous s"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        lines.append("| " + " | ".join("-" if r.get(c) is None else str(r.get(c)) for c in cols) + " |")
    table = "\n".join(lines)
    print(table)
    print("\nknown = a user box is held (not proof it is the right person). loss = gap after the first find; "
          "recovery = gap length; LOST >= 2 s = hover state of m06_follow.py.")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(table + "\n")
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main()
