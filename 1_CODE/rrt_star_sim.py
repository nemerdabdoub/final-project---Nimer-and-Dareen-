"""
rrt_star_sim.py - 12.12 (Dareen): path planning in simulation, step 1 (work plan: RRT* in simulation by 21.12).

Question: from the user's spot to the target, around obstacles - which planner? RRT, RRT* or a grid search (A*)?
Same 2D maps in METRES (a hall with pillars/tables, and a maze), same start/goal, 100 random seeds per planner.
Measured: success %, planning time (median and worst 95 %), path length vs the A* length (= "how close to the best").

  A*    grid 0.1 m, 8 neighbours. Not random: always the same path; finds one if one exists on the grid.
        Its length is our "best possible" reference (a little long: grid paths only go in 45-degree steps).
  RRT   (LaValle 1998) grow a random tree from the start: pick a random point, step 0.5 m from the nearest tree node
        towards it, keep the step if it hits nothing. Stop at the first branch that reaches the goal. Fast, crooked.
  RRT*  (Karaman & Frazzoli 2011) same tree, two extra steps for every new node:
        choose parent = connect it to the nearby node that gives the SHORTEST way from the start;
        rewire        = nearby nodes switch to the new node if that makes their way shorter.
        Keeps improving while it runs -> path gets shorter with more iterations ("asymptotically optimal").

The drone is a point; every obstacle is made bigger by SAFETY (0.4 m) so the path keeps that distance.
Use:  python rrt_star_sim.py            -> M05_data/results/rrt/rrt_step1.md + rrt_<map>.png
      python rrt_star_sim.py --seeds 20 (quick)
Written from the papers (no outside code). PythonRobotics (MIT) = reference to compare with in study time.
"""
import argparse
import heapq
import math
import time
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent.parent / "M05_data" / "results" / "rrt"
SAFETY = 0.4          # m kept from every obstacle
STEP = 0.5            # m, longest new branch
GOAL_BIAS = 0.10      # 10 % of random points are the goal itself (pulls the tree there)
GOAL_TOL = 0.4        # m, "reached the goal"
MAX_IT = 6000         # both: give up after this many tries without a path
STAR_EXTRA = 1500     # RRT*: after its first path, keeps improving for this many more tries

# maps: (width, height, start, goal, obstacles as rectangles x1, y1, x2, y2), metres
MAPS = {
    "hall": (20.0, 12.0, (1.5, 6.0), (18.5, 6.0),
             [(4, 2, 5, 3), (4, 9, 5, 10), (9, 4.5, 11, 7.5), (14, 2, 15, 3), (14, 9, 15, 10),     # pillars, table
              (6.5, 0, 7, 5), (6.5, 7, 7, 12), (12.5, 0, 13, 3.5), (12.5, 8.5, 13, 12)]),           # walls with doors
    "maze": (12.0, 12.0, (1.0, 1.0), (11.0, 11.0),
             [(2, 0, 2.5, 9), (4.5, 3, 5, 12), (7, 0, 7.5, 9), (9.5, 3, 10, 12), (2.5, 6, 3.2, 6.5)]),
}


class World:
    def __init__(self, name):
        self.W, self.H, self.start, self.goal, rects = MAPS[name]
        self.name = name
        self.rects = np.array(rects, float)
        self.big = self.rects + np.array([-SAFETY, -SAFETY, SAFETY, SAFETY])     # obstacles grown by the safety distance

    def free_pts(self, p):
        """p: (k, 2) points -> True where the point is outside every grown obstacle and inside the room"""
        x, y = p[:, :1], p[:, 1:]
        inside = (x >= self.big[:, 0]) & (x <= self.big[:, 2]) & (y >= self.big[:, 1]) & (y <= self.big[:, 3])
        room = (p[:, 0] >= SAFETY) & (p[:, 0] <= self.W - SAFETY) & (p[:, 1] >= SAFETY) & (p[:, 1] <= self.H - SAFETY)
        return ~inside.any(axis=1) & room

    def free_seg(self, a, b):
        """straight segment a -> b checked every 5 cm"""
        n = max(2, int(math.dist(a, b) / 0.05) + 1)
        t = np.linspace(0, 1, n)[:, None]
        return bool(self.free_pts(np.asarray(a) * (1 - t) + np.asarray(b) * t).all())


def length(path):
    return sum(math.dist(path[i], path[i + 1]) for i in range(len(path) - 1)) if path else math.inf


# ------------------------------------------------------------------ A* on a grid (reference)
def astar(w, res=0.1):
    nx, ny = int(w.W / res), int(w.H / res)
    xs, ys = (np.arange(nx) + 0.5) * res, (np.arange(ny) + 0.5) * res
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    free = w.free_pts(np.c_[gx.ravel(), gy.ravel()]).reshape(nx, ny)
    cell = lambda p: (min(nx - 1, int(p[0] / res)), min(ny - 1, int(p[1] / res)))
    s, g = cell(w.start), cell(w.goal)
    h = lambda c: math.hypot(c[0] - g[0], c[1] - g[1])
    best, came, pq = {s: 0.0}, {}, [(h(s), s)]
    moves = [(dx, dy, math.hypot(dx, dy)) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
    while pq:
        _, c = heapq.heappop(pq)
        if c == g:
            path = [c]
            while c in came:
                c = came[c]
                path.append(c)
            return [((i + 0.5) * res, (j + 0.5) * res) for i, j in reversed(path)]
        for dx, dy, d in moves:
            n = (c[0] + dx, c[1] + dy)
            if 0 <= n[0] < nx and 0 <= n[1] < ny and free[n] and best[c] + d < best.get(n, math.inf):
                best[n], came[n] = best[c] + d, c
                heapq.heappush(pq, (best[n] + h(n), n))
    return None


# ------------------------------------------------------------------ shortcut smoothing
def smooth(w, path, rng, tries=150):
    """pick two points on the path; if the straight line between them is free, cut out everything between them.
    Cheap (milliseconds) and removes most of RRT's zig-zag."""
    path = list(path)
    for _ in range(tries):
        if len(path) < 3:
            break
        i, j = sorted(rng.choice(len(path), 2, replace=False))
        if j - i > 1 and w.free_seg(path[i], path[j]):
            path = path[:i + 1] + path[j:]
    return path


# ------------------------------------------------------------------ RRT and RRT*
def plan(w, rng, star, time_cap=None):
    """time_cap (s, RRT* only): stop improving after this time once a path exists (for replanning in a live loop)"""
    nodes = np.zeros((MAX_IT + 2, 2))
    t0, t_first, it_first = time.perf_counter(), None, None
    parent, cost, kids = [-1], [0.0], [[]]
    nodes[0] = w.start
    n, goal_node = 1, None
    goal = np.array(w.goal)
    for it in range(MAX_IT):
        if it_first is not None and (it >= it_first + STAR_EXTRA or
                                     (time_cap and time.perf_counter() - t0 > time_cap)):
            break
        q = goal if rng.random() < GOAL_BIAS else rng.random(2) * (w.W, w.H)     # 1. random point (sometimes the goal)
        d = np.hypot(*(nodes[:n] - q).T)
        near_i = int(d.argmin())                                                 # 2. nearest tree node
        p = nodes[near_i]
        new = q if d[near_i] <= STEP else p + (q - p) * STEP / d[near_i]         # 3. step at most 0.5 m towards it
        if not w.free_seg(p, new):                                               # 4. hits an obstacle -> drop it
            continue
        best_p, best_c = near_i, cost[near_i] + math.dist(p, new)
        if star:
            r = min(1.5, 6.0 * math.sqrt(math.log(n + 1) / (n + 1)))             # neighbourhood shrinks as the tree grows
            dn = np.hypot(*(nodes[:n] - new).T)
            nbr = np.flatnonzero(dn <= r)
            for j in nbr:                                                        # 5. choose parent: shortest way in
                c = cost[j] + dn[j]
                if c < best_c and w.free_seg(nodes[j], new):
                    best_p, best_c = int(j), c
        nodes[n] = new
        parent.append(best_p)
        cost.append(best_c)
        kids.append([])
        kids[best_p].append(n)
        if star:
            for j in nbr:                                                        # 6. rewire: neighbours go through new
                c = best_c + dn[j]
                if c < cost[j] and w.free_seg(new, nodes[j]):
                    delta = c - cost[j]
                    kids[parent[j]].remove(j)
                    parent[j], cost[j] = n, c
                    kids[n].append(j)
                    stack = list(kids[j])                                        # their children get shorter too
                    while stack:
                        k = stack.pop()
                        cost[k] += delta
                        stack += kids[k]
        if math.dist(new, goal) <= GOAL_TOL and (goal_node is None or cost[n] < cost[goal_node]):
            goal_node = n
            if it_first is None:
                t_first, it_first = 1000 * (time.perf_counter() - t0), it
            if not star:
                n += 1
                break                                                            # RRT stops at the first path
        n += 1
    if goal_node is None:
        return None, None
    path, k = [], goal_node
    while k != -1:
        path.append(tuple(nodes[k]))
        k = parent[k]
    return path[::-1] + [tuple(goal)], t_first


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=100)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    lines = ["# Path planning in simulation, step 1 (12.12): RRT vs RRT* vs A*", "",
             f"2D maps in metres, safety distance {SAFETY} m from every obstacle, step {STEP} m, goal bias "
             f"{int(GOAL_BIAS * 100)} %, both give up after {MAX_IT} tries without a path; RRT stops at its first path, RRT* "
             f"keeps improving for {STAR_EXTRA} more tries. {a.seeds} random seeds per planner and map, pure Python on Dareen's laptop (CPU, one core).", "",
             "| map | planner | success | first path, median (ms) | total time median (ms) | total worst 95 % (ms) | length median (m) | length vs A* |",
             "|---|---|---|---|---|---|---|---|"]
    for name in MAPS:
        w = World(name)
        t0 = time.perf_counter()
        ref = astar(w)
        t_a = 1000 * (time.perf_counter() - t0)
        L_ref = length(ref)
        lines.append(f"| {name} | A* (grid 0.1 m) | 1/1 (fixed) | {t_a:.0f} | {t_a:.0f} | {t_a:.0f} | {L_ref:.2f} | 1.00 |")
        print(lines[-1], flush=True)
        examples = {"A*": ref}
        for label, star in (("RRT", False), ("RRT*", True)):
            ok, ts, Ls, tf = 0, [], [], []
            for s in range(a.seeds):
                rng = np.random.default_rng(s)
                t0 = time.perf_counter()
                path, t_first = plan(w, rng, star)
                ts.append(1000 * (time.perf_counter() - t0))
                if path:
                    ok += 1
                    Ls.append(length(path))
                    tf.append(t_first)
                    if s == 0 or label not in examples:
                        examples[label] = path
            ts = np.array(ts)
            Lm = float(np.median(Ls)) if Ls else math.nan
            lines.append(f"| {name} | {label} | {ok}/{a.seeds} = {100 * ok / a.seeds:.0f} % | "
                         f"{np.median(tf) if tf else math.nan:.0f} | {np.median(ts):.0f} | "
                         f"{np.percentile(ts, 95):.0f} | {Lm:.2f} | {Lm / L_ref:.2f} |")
            print(lines[-1], flush=True)
        draw(w, examples, OUT / f"rrt_{name}.png")
    lines += ["", "Length vs A*: 1.00 = as short as the grid search; A* itself is a little long (45-degree grid steps), "
              "so a smooth RRT* path can come out below 1.00.",
              "Pictures: `rrt_hall.png`, `rrt_maze.png` (grey = obstacle, light grey = safety distance, seed 0).",
              "Not yet: moving obstacles + replanning time (step 3), a real map from our drone's top view (step 2)."]
    (OUT / "rrt_step1.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("->", OUT / "rrt_step1.md")


def draw(w, paths, file):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 8 * w.H / w.W))
    for (x1, y1, x2, y2), (b1, c1, b2, c2) in zip(w.rects, w.big):
        ax.add_patch(plt.Rectangle((b1, c1), b2 - b1, c2 - c1, color="0.85"))
        ax.add_patch(plt.Rectangle((x1, y1), x2 - x1, y2 - y1, color="0.4"))
    style = {"A*": ("tab:green", "A* (grid)"), "RRT": ("tab:orange", "RRT"), "RRT*": ("tab:blue", "RRT*")}
    for k, p in paths.items():
        if p:
            p = np.array(p)
            ax.plot(p[:, 0], p[:, 1], color=style[k][0], lw=2, label=f"{style[k][1]}  {length(list(map(tuple, p))):.1f} m")
    ax.plot(*w.start, "o", color="red", ms=10, label="user (start)")
    ax.plot(*w.goal, "*", color="black", ms=14, label="target")
    ax.set_xlim(0, w.W), ax.set_ylim(0, w.H), ax.set_aspect("equal")
    ax.set_xlabel("m"), ax.set_ylabel("m"), ax.set_title(f"{w.name}: user -> target")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3, fontsize=8)
    fig.tight_layout()
    fig.savefig(file, dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    main()
