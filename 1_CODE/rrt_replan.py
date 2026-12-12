"""
rrt_replan.py - 12.12 (Dareen): path planning step 3 = SPEED-UPS + MOVING PEOPLE (replanning).

Work plan line: a new path in < 1 s (original description: path updated within 5 s).
Step 1 (`rrt_star_sim.py`) found: RRT* takes 0.9 s (hall) / 2.5 s (maze) -> too slow to replan live.

Part A - speed-ups, same maps and 100 seeds as step 1:
  RRT + smoothing        RRT's first path, then shortcut smoothing (cut corners where the straight line is free)
  RRT* 0.3 s + smoothing RRT* stops improving 0.3 s after it starts (once it has a path), then smoothing
Part B - moving people in the hall (2 people walk across the room, 1 and 0.8 m/s, up and down):
  the guided user walks the path at 1 m/s; every 0.5 s (our measured loop delay) the planner checks the next 3 m of
  the path against the people (each person = 0.3 m body + 0.4 m safety + 0.5 m for their walking); if blocked -> replan
  from where the user is. No path (a person in a door) -> wait 0.5 s and try again.
  Measured per run: reached the target?, closest distance to a person, number of replans, replan time (median, worst),
  waiting time, time to the target. 30 seeds per planner (people start at random spots).
Use:  python rrt_replan.py      -> M05_data/results/rrt/rrt_step3_replan.md + rrt_replan_example.gif
"""
import math
import time

import numpy as np

import rrt_star_sim as R

DT, SPEED, LOOK = 0.5, 1.0, 3.0       # s per loop, user walking speed (m/s), how far ahead we check (m)
BODY, MOVE_PAD = 0.3, 0.5             # m: person radius, extra room for where the person walks in the next moment
T_MAX = 90.0                          # s: give up
PEOPLE = [(8.5, 1.0), (16.0, 0.8)]    # x of each walking line (m), speed (m/s); they walk up and down the room
PRED = 1.5                            # s: FIX 12.12 - a person blocks the strip they will walk through in the next 1.5 s
CONTACT = 0.6                         # m between centres = two bodies touch (0.3 + 0.3)


class LiveWorld(R.World):
    """the step-1 world plus moving people (circles) that the planner must keep away from"""
    def __init__(self, name):
        super().__init__(name)
        self.people = []              # (x, y, r) or, with prediction, (x, y, r, x_later, y_later)

    def free_pts(self, p):
        ok = super().free_pts(p)
        for q in self.people:
            x, y, r = q[:3]
            x2, y2 = q[3:] if len(q) > 3 else (x, y)
            ok &= seg_dist(p, x, y, x2, y2) > r                # distance to the strip the person walks through
        return ok


def seg_dist(p, x1, y1, x2, y2):
    """distance from points p (k, 2) to the segment (x1, y1)-(x2, y2)"""
    d = np.array([x2 - x1, y2 - y1])
    L2 = float(d @ d)
    t = np.clip(((p[:, 0] - x1) * d[0] + (p[:, 1] - y1) * d[1]) / L2, 0, 1) if L2 > 1e-9 else np.zeros(len(p))
    return np.hypot(p[:, 0] - (x1 + t * d[0]), p[:, 1] - (y1 + t * d[1]))


def person_y(y0, v, t, H):
    """walks up and down between 0.5 m and H - 0.5 m"""
    span = H - 1.0
    s = (y0 - 0.5 + v * t) % (2 * span)
    return 0.5 + (s if s <= span else 2 * span - s)


def run_planner(w, kind, rng):
    t0 = time.perf_counter()
    if kind == "A*":
        path = R.astar(w)
    elif kind == "RRT + smoothing":
        path, _ = R.plan(w, rng, False)
        path = R.smooth(w, path, rng) if path else None
    else:
        path, _ = R.plan(w, rng, True, time_cap=0.3)
        path = R.smooth(w, path, rng) if path else None
    return path, 1000 * (time.perf_counter() - t0)


def part_a(lines, seeds=100):
    lines += ["## A. Speed-ups (same maps as step 1, 100 seeds)", "",
              "| map | planner | success | time median (ms) | worst 95 % (ms) | length median (m) | length vs A* |",
              "|---|---|---|---|---|---|---|"]
    for name in R.MAPS:
        w = R.World(name)
        L_ref = R.length(R.astar(w))
        for kind in ("RRT + smoothing", "RRT* 0.3 s + smoothing"):
            ok, ts, Ls = 0, [], []
            for s in range(seeds):
                path, ms = run_planner(w, kind, np.random.default_rng(s))
                ts.append(ms)
                if path:
                    ok += 1
                    Ls.append(R.length(path))
            Lm = float(np.median(Ls))
            lines.append(f"| {name} | {kind} | {ok}/{seeds} | {np.median(ts):.0f} | {np.percentile(ts, 95):.0f} | "
                         f"{Lm:.2f} | {Lm / L_ref:.2f} |")
            print(lines[-1], flush=True)


def simulate(kind, seed, record=False, predict=False):
    w = LiveWorld("hall")
    rng = np.random.default_rng(seed)
    y0 = rng.uniform(0.5, w.H - 0.5, len(PEOPLE))
    pos, goal = np.array(w.start, float), np.array(w.goal)
    path, t, replans, times, wait, closest, frames, touch = None, 0.0, 0, [], 0.0, math.inf, [], 0
    while t < T_MAX:
        tick_ms, status = 0.0, "walking"
        ppl = [(x, person_y(y, v, t, w.H)) for (x, v), y in zip(PEOPLE, y0)]
        dnow = min(math.dist(pos, p) for p in ppl)
        closest = min(closest, dnow)
        touch += dnow < CONTACT
        if math.dist(pos, goal) < R.GOAL_TOL:
            break
        if predict:
            later = [(x, person_y(y, v, t + PRED, w.H)) for (x, v), y in zip(PEOPLE, y0)]
            w.people = [(x, y, BODY + R.SAFETY, x2, y2) for (x, y), (x2, y2) in zip(ppl, later)]
            if not w.free_pts(pos[None])[0]:                   # someone will come within reach: give way
                pos = give_way(w, pos, ppl)
                wait += DT
                path = None
                if record:
                    frames.append((t, pos.copy(), [tuple(p) for p in ppl], [], 0.0, "GIVE WAY", later))
                t += DT
                continue
        else:
            w.people = [(x, y, BODY + R.SAFETY + MOVE_PAD) for x, y in ppl]
        ahead = cut(path, pos, LOOK) if path else None
        if ahead is None or not all(w.free_seg(a, b) for a, b in zip(ahead, ahead[1:])):
            w.start = tuple(pos)
            if not predict:
                w.people = [(x, y, min(r, math.dist(pos, (x, y)) - 0.05)) for x, y, r in w.people]   # never start inside a zone
            new, ms = run_planner(w, kind, rng)
            tick_ms, status = ms, "NEW PLAN"
            times.append(ms)
            replans += path is not None
            path = new
        if path is None:
            wait += DT                                         # nobody can pass now: wait for the person to move
        else:
            pos, path = walk(path, SPEED * DT)
        if record:
            frames.append((t, pos.copy(), [tuple(p) for p in ppl], list(path) if path else [], tick_ms,
                           status if path else "waiting", later if predict else None))
        t += DT
    reached = math.dist(pos, goal) < R.GOAL_TOL
    return dict(reached=reached, t=t, replans=replans, times=times, wait=wait, closest=closest, touch=touch), frames


def give_way(w, pos, ppl):
    """try 8 directions (0.5 m and 0.25 m); go to the wall-free spot farthest from every person's predicted strip
    (12.12: stepping only straight away from the person pushed the user into a wall in seed 21 -> walked into)"""
    best, best_d = pos, -1.0
    for step in (0.5, 0.25):
        for a in np.arange(8) * math.pi / 4:
            new = pos + step * np.array([math.cos(a), math.sin(a)])
            if not R.World.free_pts(w, new[None])[0]:
                continue
            d = min(float(seg_dist(new[None], *q[:2], *(q[3:] if len(q) > 3 else q[:2]))[0]) for q in w.people)
            if d > best_d:
                best, best_d = new, d
    here = min(float(seg_dist(pos[None], *q[:2], *(q[3:] if len(q) > 3 else q[:2]))[0]) for q in w.people)
    return best if best_d > here else pos
    for step in (0.5, 0.25):
        new = pos + d / n * step
        if R.World.free_pts(w, new[None])[0]:
            return new
    return pos


def cut(path, pos, dist):
    """the part of the path from here, about `dist` metres long"""
    out, left = [tuple(pos)], dist
    for a, b in zip(path, path[1:]):
        d = math.dist(a, b)
        out.append(b if d <= left else tuple(np.array(a) + (np.array(b) - a) * left / d))
        left -= d
        if left <= 0:
            break
    return out


def walk(path, step):
    """move `step` metres along the path; returns the new spot and the rest of the path"""
    p = [np.array(q, float) for q in path]
    while len(p) > 1:
        d = np.linalg.norm(p[1] - p[0])
        if d > step:
            p[0] = p[0] + (p[1] - p[0]) * step / d
            break
        step -= d
        p.pop(0)
    return p[0], [tuple(q) for q in p]


def part_b(lines, seeds=30):
    lines += ["", "## B. Moving people in the hall (2 people walking across, 30 seeds)", "",
              f"Loop every {DT} s; user walks {SPEED} m/s; path ahead checked {LOOK} m; person = {BODY} m body + "
              f"{R.SAFETY} m safety + {MOVE_PAD} m walking room.", "",
              "| planner | reached target | runs with a touch (< 0.6 m) | closest to a person (min / median, m) | replans per run (median) | "
              "replan time median (ms) | replan worst 95 % (ms) | over 1 s | waiting (s, median) | time to target (s, median) |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for kind, pred in (("A*", False), ("RRT + smoothing", False), ("RRT* 0.3 s + smoothing", False),
                       ("A*", True), ("RRT + smoothing", True), ("RRT* 0.3 s + smoothing", True)):
        res = [simulate(kind, s, predict=pred)[0] for s in range(seeds)]
        allt = np.array([x for r in res for x in r["times"]])
        cl = [r["closest"] for r in res]
        lines.append(f"| {kind}{' + PREDICT + give way' if pred else ''} | {sum(r['reached'] for r in res)}/{seeds} | "
                     f"{sum(r['touch'] > 0 for r in res)}/{seeds} | {min(cl):.2f} / {np.median(cl):.2f} | "
                     f"{np.median([r['replans'] for r in res]):.0f} | {np.median(allt):.0f} | "
                     f"{np.percentile(allt, 95):.0f} | {int((allt > 1000).sum())}/{len(allt)} | "
                     f"{np.median([r['wait'] for r in res]):.1f} | {np.median([r['t'] for r in res]):.1f} |")
        print(lines[-1], flush=True)


def gif(file, seed=3, mp4=None):
    """demo for Gabi / the presentation: the drone guides the user to the target past 2 walking people (points only)"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image
    _, frames = simulate("RRT* 0.3 s + smoothing", seed, record=True, predict=True)
    w, imgs, trail, last_plan = R.World("hall"), [], [], ""
    for t, pos, ppl, path, ms, status, later in frames:
        trail.append(pos.copy())
        if status == "NEW PLAN":
            last_plan = f"new path planned in {ms:.0f} ms"
        fig, ax = plt.subplots(figsize=(7.2, 4.9))
        for (x1, y1, x2, y2), (b1, c1, b2, c2) in zip(w.rects, w.big):
            ax.add_patch(plt.Rectangle((b1, c1), b2 - b1, c2 - c1, color="0.9"))
            ax.add_patch(plt.Rectangle((x1, y1), x2 - x1, y2 - y1, color="0.45"))
        for k, (x, y) in enumerate(ppl):
            if later:
                x2, y2 = later[k]
                ax.plot([x, x2], [y, y2], color="tab:red", lw=14, alpha=0.15, solid_capstyle="round")
            ax.add_patch(plt.Circle((x, y), BODY, color="tab:red"))
        tr = np.array(trail)
        ax.plot(tr[:, 0], tr[:, 1], color="tab:green", lw=1.5, ls=":")
        if path:
            p = np.array(path)
            ax.plot(p[:, 0], p[:, 1], color="tab:blue", lw=2.5)
        ax.plot(*pos, "o", color="tab:green", ms=11, zorder=5)
        ax.plot(pos[0], pos[1] + 0.55, "^", color="black", ms=9, zorder=6)       # drone just behind / above the user
        ax.plot(*w.goal, "*", color="gold", mec="black", ms=20, zorder=5)
        done = math.dist(pos, w.goal) < R.GOAL_TOL
        line = "ARRIVED" if done else ("GIVE WAY - someone is coming" if status == "GIVE WAY" else last_plan)
        ax.set_title(f"t = {t:4.1f} s   {line}", fontsize=11, color="darkred" if status == "GIVE WAY" else "black")
        ax.set_xlim(0, w.W), ax.set_ylim(0, w.H), ax.set_aspect("equal"), ax.set_xticks([]), ax.set_yticks([])
        ax.text(0.2, -0.8, "green = user (dotted = where she walked)   black = drone   red = people + where they walk next 1.5 s",
                fontsize=7.5)
        ax.text(0.2, -1.6, "blue = RRT* path   star = target   grey = walls / pillars / table (light grey = 0.4 m safety)",
                fontsize=7.5)
        fig.tight_layout()
        fig.canvas.draw()
        img = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[:, :, :3])
        imgs += [img] * (6 if done else 1)
        plt.close(fig)
        if done:
            break
    imgs[0].save(file, save_all=True, append_images=imgs[1:], duration=250, loop=0)
    if mp4:
        import cv2
        h, wd = np.asarray(imgs[0]).shape[:2]
        vw = cv2.VideoWriter(str(mp4), cv2.VideoWriter_fourcc(*"mp4v"), 4, (wd, h))
        for im in imgs:
            vw.write(cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR))
        vw.release()


def main():
    R.OUT.mkdir(parents=True, exist_ok=True)
    lines = ["# Path planning step 3 (12.12): speed-ups + moving people", "",
             "Same code and maps as step 1 (`rrt_star_sim.py`). Pure Python, Dareen's laptop CPU.", ""]
    part_a(lines)
    part_b(lines)
    lines += ["", f"Example run: `rrt_replan_example.gif` (RRT* 0.3 s + smoothing + predict + give way, seed 3).\n\nPREDICT (fix 12.12): each person blocks the strip from where they are to where they will be in {PRED} s (body + safety), instead of a circle where they stand now. GIVE WAY: if that strip reaches the user, the user steps 0.5 m (or 0.25 m) in whichever of 8 directions is free and farthest from every person's strip (or stands) and the path is planned again."]
    (R.OUT / "rrt_step3_replan.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    gif(R.OUT / "rrt_replan_example.gif", mp4=R.OUT.parent.parent.parent / "3_EVIDENCE" / "rrt" / "rrt_guide_demo.mp4")
    print("->", R.OUT / "rrt_step3_replan.md")


if __name__ == "__main__":
    import sys
    if "--demo" in sys.argv:          # only the demo animation (~1 min)
        gif(R.OUT / "rrt_replan_example.gif", mp4=R.OUT.parent.parent.parent / "3_EVIDENCE" / "rrt" / "rrt_guide_demo.mp4")
    else:
        main()
