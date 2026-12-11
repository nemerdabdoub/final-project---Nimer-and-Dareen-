"""
envelope.py - Project 3760 (10.12): OPERATING ENVELOPE = the fastest user the drone can keep in view, by distance.
Automatic: uses the newest measured curve from the STICK LADDER (M05_data/results/ladder/curve_*.json, written by
stick_ladder.py); if none yet, the 10.12 numbers in m06_follow.STICK_CURVE (marked ESTIMATED in the output).

Physics (pinhole camera, user at horizontal distance d):
 1. TURN LIMIT - a user walking ACROSS at v m/s moves through the picture at v/d rad/s. The drone keeps up only if its turn
    rate at the stick it uses (zone stick, or max_yaw) is at least that:  v_turn = rate x d.
 2. DELAY LIMIT - the drone reacts only after she passes the zone line (enter) plus the loop delay T. In that time she must
    not reach the picture edge: margin (deg) = (1 - enter) x HFOV/2 >= (v/d) x T  ->  v_delay = margin x d / T.
 3. WALK AWAY - she walks straight away at v: the drone must fly forward at least v (forward stick -> m/s from the forward
    ladder; unknown until measured).
 v_max (across) = min(v_turn, v_delay). Everything is per HORIZONTAL distance; height makes d (slant) bigger = easier.

Use:  python envelope.py [--stick 0.20] [--enter 0.30] [--delay 0.46] [--hfov 82] [--curve <json>]
Writes M05_data/results/ladder/envelope.md (+ envelope.png) and prints the table.
"""
import argparse
import json
from pathlib import Path

import numpy as np

import m06_follow as F

OUT = Path(__file__).resolve().parent.parent / "M05_data" / "results" / "ladder"
WALK = {"slow walk": 0.8, "normal walk": 1.4, "fast walk": 2.0}


def load_curve(path):
    """(stick values, deg/s, forward [(stick, m/s)] or None, source text)"""
    files = [Path(path)] if path else sorted(OUT.glob("curve_*.json"), key=lambda p: p.stat().st_mtime)
    for f in reversed(files):
        try:
            j = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if j.get("yaw_dps"):
            xs, ys = zip(*([(0.0, 0.0)] + j["yaw_dps"]))
            return np.array(xs), np.array(ys), j.get("fwd_mps"), f"MEASURED ({f.name})"
    xs, ys = F.STICK_CURVE
    return np.array(xs), np.array(ys), None, "ESTIMATED (m06_follow.STICK_CURVE, 10.12 numbers; fly the stick ladder to measure)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stick", type=float, default=0.20, help="yaw stick the drone uses to follow (zone stick)")
    ap.add_argument("--enter", type=float, default=0.30, help="zone line: |x error| where turning starts (0..1)")
    ap.add_argument("--delay", type=float, default=0.46, help="loop delay, s (10.12 raw video: median 0.46)")
    ap.add_argument("--hfov", type=float, default=76.1, help="horizontal field of view of the picture, deg (MEASURED 11.12 chessboard; was 82 estimated)")
    ap.add_argument("--fwd-stick", type=float, default=0.25, help="forward stick limit (session --max-fwd)")
    ap.add_argument("--curve", default="", help="curve json (default: newest from the stick ladder)")
    a = ap.parse_args()
    xs, ys, fwd, src = load_curve(a.curve)
    rate = float(np.interp(a.stick, xs, ys))                       # deg/s the drone really turns at this stick
    margin = (1.0 - a.enter) * a.hfov / 2.0                        # deg between the zone line and the picture edge
    v_fwd = float(np.interp(a.fwd_stick, *zip(*([(0.0, 0.0)] + fwd)))) if fwd else None
    dists = [2, 3, 4, 5, 7, 10]
    lines = [f"# Operating envelope - fastest user the drone keeps in view", "",
             f"Turn curve: {src}. Stick {a.stick:.2f} -> {rate:.1f} deg/s. Zone line {a.enter:.2f} -> margin {margin:.1f} deg "
             f"to the edge. Delay {a.delay:.2f} s. HFOV {a.hfov:.0f} deg (76 = MEASURED 11.12).", "",
             "| distance m | turn limit m/s | delay limit m/s | max speed ACROSS m/s | " + " | ".join(WALK) + " |",
             "|---|---|---|---|" + "---|" * len(WALK)]
    v_rows = []
    for d in dists:
        v_turn = np.radians(rate) * d
        v_delay = np.radians(margin) * d / a.delay
        v = min(v_turn, v_delay)
        v_rows.append(v)
        ok = " | ".join("OK" if s <= v else "too fast" for s in WALK.values())
        lines.append(f"| {d} | {v_turn:.2f} | {v_delay:.2f} | **{v:.2f}** | {ok} |")
    need = {n: s / np.radians(rate) for n, s in WALK.items()}       # distance where the turn limit allows each walk
    lines += ["", "Minimum distance to follow someone walking ACROSS (turn limit): "
              + ", ".join(f"{n} {s} m/s -> {need[n]:.1f} m" for n, s in WALK.items()),
              "", "Walking straight AWAY: " + (f"forward stick {a.fwd_stick:.2f} -> {v_fwd:.2f} m/s (MEASURED) -> follows walkers up "
                                               f"to {v_fwd:.2f} m/s" if v_fwd is not None else
                                               "forward speed NOT measured yet -> fly the forward ladder (FIELD_TODAY 16), then rerun."),
              "", "Limits of this model: user exactly side-on (worst case), straight walk, steady turn rate (no speed-up time), "
              "no help from --predict. Check: flight 14 (zone) - note where she left the picture vs her speed."]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "envelope.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        dd = np.linspace(1, 10, 100)
        fig, ax = plt.subplots(figsize=(6, 3.6))
        ax.plot(dd, np.radians(rate) * dd, label=f"turn limit (stick {a.stick:.2f} = {rate:.0f} deg/s)")
        ax.plot(dd, np.radians(margin) * dd / a.delay, label=f"delay limit ({a.delay:.2f} s, margin {margin:.0f} deg)")
        for n, s in WALK.items():
            ax.axhline(s, ls=":", lw=1, color="grey")
            ax.text(10, s, f" {n}", va="center", fontsize=8)
        ax.set_xlabel("horizontal distance to the user (m)")
        ax.set_ylabel("max sideways walking speed (m/s)")
        ax.set_title("Operating envelope: user walking across (below both lines = OK)", fontsize=10)
        ax.set_ylim(0, 3)
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(OUT / "envelope.png", dpi=130)
    except Exception as e:
        print("plot skipped:", e)


if __name__ == "__main__":
    main()
