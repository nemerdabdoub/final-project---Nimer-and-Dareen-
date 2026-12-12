"""
rrt_reference_check.py - 12.12 (Dareen): is OUR RRT* (rrt_star_sim.py, written from the paper) correct?
Check: run it and a known-good open implementation (PythonRobotics RRT*, Atsushi Sakai et al., MIT licence, downloaded
12.12 to 3_EVIDENCE/ref_pythonrobotics/ - NOT copied into our code, only run for comparison) on IDENTICAL maps.

Fair set-up: PythonRobotics only knows circle obstacles, so BOTH planners get the same circle map (each wall / pillar /
table of our hall and maze covered by overlapping circles + a ring of circles along the room edge). Same step 0.5 m,
same safety distance 0.4 m, same goal bias 10 %, same number of tries (RRT* keeps improving until the last try),
same seeds. Compared: success, path length (and length vs A* on the same circle map), time.
If our lengths are close to theirs, our implementation behaves like the reference (a correctness check, not a race:
theirs is written for teaching, so it is slower).
Use:  python rrt_reference_check.py [--seeds 20]   -> M05_data/results/rrt/rrt_reference_check.md
"""
import argparse
import contextlib
import io
import math
import random
import sys
import time
from pathlib import Path

import numpy as np

import rrt_star_sim as R

REF = Path(__file__).resolve().parent.parent / "3_EVIDENCE" / "ref_pythonrobotics" / "RRTStar"
ITERS = {"hall": 1500, "maze": 4000}       # same number of tries for both planners


def circles_for(name):
    """cover every rectangle with circles of radius = half its thickness, 0.5 x radius apart; ring along the room edge"""
    W, H, start, goal, rects = R.MAPS[name]
    out = []
    for x1, y1, x2, y2 in rects:
        w, h = x2 - x1, y2 - y1
        r = min(w, h) / 2
        nx, ny = max(1, math.ceil(w / r)), max(1, math.ceil(h / r))
        for i in range(nx + 1):
            for j in range(ny + 1):
                out.append((x1 + r + (w - 2 * r) * i / nx, y1 + r + (h - 2 * r) * j / ny, r * 1.15))
    for k in np.arange(0, max(W, H) + 0.01, 0.25):                  # room edge (outside the room)
        for x, y in ((k, -0.3), (k, H + 0.3), (-0.3, k), (W + 0.3, k)):
            if -0.5 <= x <= W + 0.5 and -0.5 <= y <= H + 0.5:
                out.append((x, y, 0.3))
    return W, H, start, goal, out


class CircleWorld(R.World):
    """our planner on the SAME circle map"""
    def __init__(self, name):
        self.name = name
        self.W, self.H, self.start, self.goal, self.circ = circles_for(name)
        self.c = np.array(self.circ)
        self.rects = np.zeros((0, 4))
        self.big = np.zeros((0, 4))

    def free_pts(self, p):
        d = np.hypot(p[:, :1] - self.c[:, 0], p[:, 1:] - self.c[:, 1])
        return ~(d <= self.c[:, 2] + R.SAFETY).any(axis=1)


def ours(w, seed, iters):
    R.MAX_IT, R.STAR_EXTRA = iters, iters            # never stops early: exactly `iters` tries
    t0 = time.perf_counter()
    path, _ = R.plan(w, np.random.default_rng(seed), True)
    return path, time.perf_counter() - t0


def theirs(w, seed, iters, step=None):
    sys.path.insert(0, str(REF.parent))
    sys.path.insert(0, str(REF))
    from rrt_star import RRTStar
    random.seed(seed)
    pl = RRTStar(start=list(w.start), goal=list(w.goal), obstacle_list=w.circ, rand_area=[0, max(w.W, w.H)],
                 expand_dis=step or R.STEP, path_resolution=0.05, goal_sample_rate=10, max_iter=iters,
                 connect_circle_dist=6.0, search_until_max_iter=True, robot_radius=R.SAFETY)
    t0 = time.perf_counter()
    with contextlib.redirect_stdout(io.StringIO()):  # it prints every try
        path = pl.planning(animation=False)
    return ([tuple(p) for p in path[::-1]] if path else None), time.perf_counter() - t0


def verify(w, path):
    """independent check: every 1 cm of the path is outside every circle + safety distance (tiny tolerance)"""
    for a, b in zip(path, path[1:]):
        n = max(2, int(math.dist(a, b) / 0.01) + 1)
        t = np.linspace(0, 1, n)[:, None]
        p = np.asarray(a) * (1 - t) + np.asarray(b) * t
        d = np.hypot(p[:, :1] - w.c[:, 0], p[:, 1:] - w.c[:, 1]) - (w.c[:, 2] + R.SAFETY)
        if (d < -0.02).any():
            return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=10)
    a = ap.parse_args()
    lines = ["# Is our RRT* correct? Comparison with PythonRobotics RRT* (12.12)", "",
             "Identical circle maps, step 0.5 m, safety 0.4 m, goal bias 10 %, same tries, same seeds. No smoothing.", "",
             "| map | tries | planner | success | length median (m) | length vs A* | time median (s) | paths hitting an obstacle (1 cm check) |",
             "|---|---|---|---|---|---|---|---|"]
    for name in ("hall", "maze"):
        w = CircleWorld(name)
        L_ref = R.length(R.astar(w))
        lines.append(f"| {name} | - | A* (grid 0.1 m), same circle map | 1/1 | {L_ref:.2f} | 1.00 | - | - |")
        for label, fn in (("OURS (step 0.5)", ours), ("PythonRobotics, step 0.5 (= ours)", theirs),
                          ("PythonRobotics, step 1.5 (its rewire circle = ours)", lambda w, s, it: theirs(w, s, it, 1.5))):
            ok, Ls, ts, bad = 0, [], [], 0
            for s in range(a.seeds):
                path, dt = fn(w, s, ITERS[name])
                if path and not verify(w, path):
                    bad += 1
                ts.append(dt)
                if path:
                    ok += 1
                    Ls.append(R.length(path))
            Lm = float(np.median(Ls)) if Ls else math.nan
            lines.append(f"| {name} | {ITERS[name]} | {label} | {ok}/{a.seeds} | {Lm:.2f} | {Lm / L_ref:.2f} | "
                         f"{np.median(ts):.1f} | {bad} |")
            print(lines[-1], flush=True)
    lines += ["", "Reference: A. Sakai et al., PythonRobotics, github.com/AtsushiSakai/PythonRobotics (MIT), "
              "PathPlanning/RRTStar. Algorithm: S. Karaman, E. Frazzoli, 'Sampling-based algorithms for optimal "
              "motion planning', IJRR 2011."]
    R.OUT.mkdir(parents=True, exist_ok=True)
    (R.OUT / "rrt_reference_check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
