"""16.12 HEIGHT CURVE (Dareen): after every climb, how long does the drone REALLY need to stop?
session.py saves <session>_height_curve.csv by itself (marker height every frame, phase burst/pause).
For every pause: settle time = time from stick release until the marker height stops changing (< 3 cm from the final value).
That settle time = braking + 0.55 s video delay -> the pause AH_SETTLE in session.py (1.2 s now) can be set from data.
Run by hand:  python height_curve.py <file>_height_curve.csv"""
import csv, sys
from pathlib import Path
import statistics as st


def analyse(path, show=False):
    path = Path(path)
    rows = [(float(r["time_s"]), r["phase"], float(r["marker_height_cm"]) if r["marker_height_cm"] else None)
            for r in csv.DictReader(open(path))]
    pauses, cur = [], None                        # group consecutive "pause" frames
    for t, ph, h in rows:
        if ph == "pause":
            if cur is None:
                cur = []
                pauses.append(cur)
            cur.append((t, h))
        else:
            cur = None
    lines, settles = [f"HEIGHT CURVE {path.name}  ({sum(1 for r in rows if r[2] is not None)}/{len(rows)} frames with the marker)"], []
    for k, p in enumerate(pauses, 1):
        hs = [(t, h) for t, h in p if h is not None]
        if len(hs) < 5:
            lines.append(f"  pause {k}: marker seen in {len(hs)} frames - no result")
            continue
        t0 = p[0][0]
        final = st.median(h for _, h in hs[-5:])
        moving = [t for t, h in hs if abs(h - final) >= 3.0]
        settle = (max(moving) - t0) if moving else 0.0
        coast = final - hs[0][1]
        settles.append(settle)
        lines.append(f"  pause {k}: height {hs[0][1]:.0f} -> {final:.0f} cm (still moved {coast:+.0f} cm after release), "
                     f"flat after {settle:.2f} s (pause was {p[-1][0] - t0:.2f} s)")
    if settles:
        lines.append(f"  => settle time median {st.median(settles):.2f} s, max {max(settles):.2f} s "
                     f"(n = {len(settles)}). AH_SETTLE should be about max + 0.3 s.")
    out = "\n".join(lines)
    print(out)
    path.with_suffix(".txt").write_text(out, encoding="utf-8")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot([r[0] for r in rows if r[2] is not None], [r[2] for r in rows if r[2] is not None], ".-", ms=3)
        for p in pauses:
            ax.axvspan(p[0][0], p[-1][0], color="orange", alpha=0.2)
        ax.set_xlabel("time (s)  - orange = pause (stick released)")
        ax.set_ylabel("marker height (cm)")
        ax.set_title(path.stem)
        fig.tight_layout()
        fig.savefig(path.with_suffix(".png"), dpi=110)
    except Exception as e:
        print("  (no plot:", e, ")")
    return settles


if __name__ == "__main__":
    analyse(sys.argv[1])
