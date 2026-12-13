"""
view_strategy_sim.py - 13.12 (Dareen): WHICH CAMERA STRATEGY LOSES THE USER LEAST? A small 2D simulation, no drone.

The drone hovers ~3 m up and follows the user on the floor. Each strategy decides where the camera looks and what the drone
does when the user is lost. Same walks, same random seeds for every strategy -> a fair comparison (ablation).

  A  camera fixed at -90 (straight down), the drone slides to keep the user under it (our 9.12 'from above' mode)
  B  camera fixed at -60 (down and ahead), the drone turns + flies forward, never backward (cannot see behind)
  C  TWO VIEWS: -60 <-> -90 switched by the REAL state machine (twoview.py, same thresholds), 2.7 s per switch
  D  C + search turn toward the side he left (only at FRONT, never while looking down) = test 6 as it will fly
  E  C + move toward his PREDICTED position (last place + last speed); seen moves free, blind moves only inside a 0.5 m budget

MEASURED inputs: loop delay 0.55 s (11.12), switch 2.7 s (shelf test 13.12), search turn 22 deg/s at stick 0.20 (10.12 curve),
HFOV 76.1 deg (calibration), detection from the front 99 % / from above 92 % (9.12, Dareen as the user).
ESTIMATED inputs (marked, and swept where they matter): VFOV 44 deg, drone top speed 0.8 m/s (swept 0.5 / 1.2), follow gain 1/s,
detection right under the drone (head only) 50 %, person height 1.75 m.
OUT: M05_data/results/strategy/strategy_sim.md + strategy_sim.png
RUN: python view_strategy_sim.py            (~1-2 min)
"""
import math
import os
import random
import statistics

import numpy as np

import twoview as TV

H_DRONE = 3.0            # m (flight height from above)
DT = 0.1                 # s
DELAY = 0.55             # s, measured loop delay
SWITCH_S = 2.7           # s, measured (shelf test)
YAW_SEARCH = 22.0        # deg/s at stick 0.20 (measured curve 10.12)
YAW_FOLLOW = 30.0        # deg/s max follow turn (stick ~0.30 on the measured curve)
HFOV, VFOV = 76.1, 44.0  # deg (VFOV estimated)
P_FRONT, P_DOWN = 0.99, 0.92   # share of time YOLO sees him when in view (front / from above), 9.12 Dareen
P_UNDER = P_DOWN         # right under the drone: from 3 m the whole body shows (validated: stand-still A must give ~99.7 %, as
                         # flown 9.12 15:18). The 18 % head-only shelf number was at < 1 m - not this case.
LOST_AFTER = 1.0         # s without a detection -> lost (the tracker bridges shorter gaps; flights: UNSURE up to 2 s, then LOST)
K_SLIDE = 1.0            # 1/s, follow gain (estimated): 1 m off -> 1 m/s asked (capped by the slide speed)
BLIND_SPELL_S = 3.0      # 13.12: misses come in RUNS (9.12: YOLO blind to Nimer for seconds), mean length of a blind spell
BLIND_BUDGET = 0.5       # m, strategy E: blind (unseen) travel allowed per loss
RUN_S = 60.0
HALL = 8.0               # m, the user stays inside +-HALL/2


def rot(v, psi):
    c, s = math.cos(psi), math.sin(psi)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])


def rel(u, d, psi):
    """user position in the drone frame: (forward, left)"""
    return rot(u - d, -psi)


def in_view(view, fwd, lat, tilt=-60.0):
    """is the user (whole enough for YOLO) inside the picture? FRONT: feet on the visible floor and head not cut off."""
    if view == "DOWN":
        return abs(fwd) <= H_DRONE * math.tan(math.radians(VFOV / 2)) and abs(lat) <= H_DRONE * math.tan(math.radians(HFOV / 2))
    if fwd <= 0.05:
        return False
    top, bot = -tilt - VFOV / 2, -tilt + VFOV / 2          # angles below the horizon, 38 .. 82 deg
    a_feet = math.degrees(math.atan2(H_DRONE, fwd))
    a_mid = math.degrees(math.atan2(H_DRONE - 0.9, fwd))
    if not (top <= a_mid and a_feet <= bot + 4):           # body centre in the picture, feet at most just below the edge
        return False
    slant = math.hypot(fwd, H_DRONE)
    return abs(lat) <= slant * math.tan(math.radians(HFOV / 2)) * 0.9


def box(view, fwd, tilt=-60.0, Hpx=608):
    """(y1, y2) of the user's box in pixels, for the two-view thresholds"""
    if view == "DOWN":
        half = H_DRONE * math.tan(math.radians(VFOV / 2))
        yc = (0.5 - fwd / (2 * half)) * Hpx
        return yc - 0.12 * Hpx, yc + 0.12 * Hpx
    top = -tilt - VFOV / 2
    y = lambda ang: (ang - top) / VFOV * Hpx
    return (max(0.0, y(math.degrees(math.atan2(H_DRONE - 1.75, fwd)))),
            min(float(Hpx), y(math.degrees(math.atan2(H_DRONE, fwd)))))


# ---------------- the walks (user path, 60 s at 10 Hz) ----------------
def walk(kind, speed, rng):
    n = int(RUN_S / DT)
    p = np.zeros((n, 2))
    if kind == "toward_under_past":      # starts 2.5 m ahead, walks through under the drone to 2.5 m behind, waits, comes back
        pos, d, wait = np.array([2.5, 0.0]), -1, 0.0
        for i in range(n):
            if wait > 0:
                wait -= DT
            else:
                pos = pos + np.array([d * speed * DT, 0.0])
                if pos[0] < -2.5 and d < 0:
                    d, wait = 1, 3.0
                elif pos[0] > 2.5 and d > 0:
                    d, wait = -1, 3.0
            p[i] = pos
    elif kind == "away_and_back":       # 1 m ahead, walks 4 m away, stops 3 s, comes back past the drone, repeats
        pos, d, wait = np.array([1.0, 0.0]), 1, 0.0
        for i in range(n):
            if wait > 0:
                wait -= DT
            else:
                pos = pos + np.array([d * speed * DT, 0.0])
                if pos[0] > 4.0 and d > 0:
                    d, wait = -1, 3.0
                elif pos[0] < -1.5 and d < 0:
                    d, wait = 1, 3.0
            p[i] = pos
    elif kind == "out_side_and_back":   # 1 m ahead, steps out 3 m left, back, 3 m right, back
        pos, targets, k = np.array([1.0, 0.0]), [(1.0, 3.0), (1.0, 0.0), (1.0, -3.0), (1.0, 0.0)] * 3, 0
        for i in range(n):
            tgt = np.array(targets[k % len(targets)])
            dv = tgt - pos
            if np.linalg.norm(dv) < speed * DT:
                k += 1
            else:
                pos = pos + dv / np.linalg.norm(dv) * speed * DT
            p[i] = pos
    else:                               # free walk: new direction + speed every 3-6 s, stops sometimes, stays in the hall
        pos, ang, sp, t_next = np.array([1.0, 0.0]), rng.uniform(-math.pi, math.pi), speed, 0.0
        for i in range(n):
            t = i * DT
            if t >= t_next:
                ang += rng.uniform(-2.0, 2.0)
                sp = 0.0 if rng.random() < 0.2 else speed * rng.uniform(0.6, 1.2)
                t_next = t + rng.uniform(3, 6)
            step = np.array([math.cos(ang), math.sin(ang)]) * sp * DT
            if np.any(np.abs(pos + step) > HALL / 2):
                ang += math.pi
                step = -step
            pos = pos + step
            p[i] = pos
    return p


# ---------------- one run ----------------
def run(strategy, path, rng, v_slide):
    # every test starts LOCKED, the user where this strategy's camera sees him (A: under the drone; others: 1 m in front)
    d = path[0].copy() if strategy == "A" else path[0] - np.array([1.0, 0.0])
    psi = 0.0                                # heading (x = forward at start)
    view = "DOWN" if strategy == "A" else "FRONT"
    tv = TV.TwoView(-90 if strategy == "A" else -60)
    tv.off = strategy in ("A", "B")
    busy_until, obs = -1.0, []               # obs = (t, user pos as seen, seen?) - used DELAY s later
    last_det, last_pos, last_vel, prev_seen = 0.0, path[0].copy(), np.zeros(2), None
    lost_since, blind_used, search_until, search_dir = None, 0.0, -1.0, 1
    in_view_n, losses, reacq, followed = 0, 0, [], 0
    was_lost, blind = False, False
    for i, u in enumerate(path):
        t = i * DT
        r = rel(u, d, psi)
        vis = in_view(view, r[0], r[1]) and t >= busy_until
        p_det = (P_UNDER if (view == "DOWN" and np.hypot(*r) < 0.5) else (P_DOWN if view == "DOWN" else P_FRONT))
        # two-state detector: GOOD (sees him) / BLIND (sees nothing) with mean blind spell BLIND_SPELL_S; share of GOOD = p_det
        p_exit = DT / BLIND_SPELL_S
        p_enter = p_exit * (1 - p_det) / max(1e-6, p_det)
        blind = (rng.random() >= p_exit) if blind else (rng.random() < p_enter)
        det = vis and not blind
        in_view_n += vis
        obs.append((t, u.copy() if det else None))
        # what the controller knows = the picture DELAY s ago
        k = max(0, i - int(round(DELAY / DT)))
        seen_pos = obs[k][1]
        if seen_pos is not None:
            if last_pos is not None and t - last_det < 1.0:
                last_vel = 0.7 * last_vel + 0.3 * (seen_pos - last_pos) / max(DT, t - last_det)
            last_det, last_pos = t, seen_pos
        following = t - last_det <= LOST_AFTER
        followed += following
        if not following and not was_lost and t > 1.0:
            losses += 1
            lost_since, blind_used = t, 0.0
            rr = rel(last_pos, d, psi) if last_pos is not None else np.zeros(2)
            search_dir = 1 if rr[1] >= 0 else -1
        if following and was_lost and lost_since is not None:
            reacq.append(t - lost_since)
            lost_since = None
        was_lost = not following and t > 1.0
        # ---- two views: the REAL state machine (C, D, E) ----
        if strategy in ("C", "D", "E") and t >= busy_until:
            if following and last_pos is not None:
                rr = rel(last_pos, d, psi)
                y1, y2 = box(view, rr[0])
                bx = (0, y1, 10, y2)
                want = tv.update(t, "FOLLOWING", bx, 608)
            else:
                want = tv.update(t, "LOST", None, 608)
            if want is not None:
                busy_until = t + SWITCH_S
                vanished = tv.why == "vanished"
                tv.done(t + SWITCH_S, want, vanished)
                view = want
                continue                          # sticks at zero while the finger drags
        if t < busy_until:
            continue
        # ---- the drone moves ----
        vel, yaw_rate = np.zeros(2), 0.0
        if following and last_pos is not None:
            rr = rel(last_pos, d, psi)
            if view == "DOWN":                    # slide to keep him under the drone (both ways, it sees under itself)
                v = K_SLIDE * rr
                if np.linalg.norm(v) > v_slide:
                    v = v / np.linalg.norm(v) * v_slide
                vel = rot(v, psi)
            else:                                 # FRONT: turn to face him, fly forward to keep ~1 m, never back
                bearing = math.degrees(math.atan2(rr[1], rr[0]))
                yaw_rate = max(-YAW_FOLLOW, min(YAW_FOLLOW, 1.5 * bearing))
                fwd = max(0.0, min(v_slide, K_SLIDE * (rr[0] - 1.0)))
                vel = rot(np.array([fwd, 0.0]), psi)
        else:                                     # LOST
            if strategy in ("C", "D", "E"):
                c = tv.creep(t, "LOST")           # the lost plan's slow creep (stick 0.10 ~ 0.2 m/s, estimated)
                if c:
                    vel = rot(np.array([0.2 * (1 if c > 0 else -1), 0.0]), psi)
            if strategy == "D" and tv.may_search(t) and lost_since is not None and t - lost_since < 360 / YAW_SEARCH + 2:
                yaw_rate = YAW_SEARCH * search_dir
            if (strategy == "E" and last_pos is not None and lost_since is not None and t - lost_since < 8
                    and (view == "DOWN" or tv.may_search(t))):    # never fight the camera switch (same rule as the search turn)
                pred = last_pos + last_vel * min(3.0, t - lost_since + DELAY)
                rr = rel(pred, d, psi)
                want_v = np.array(rr) * 0.6
                if np.linalg.norm(want_v) > v_slide:
                    want_v = want_v / np.linalg.norm(want_v) * v_slide
                if view == "FRONT":               # forward = seen; sideways/back = blind -> budget
                    seen_part = np.array([max(0.0, want_v[0]), 0.0])
                    blind_part = want_v - seen_part
                    room = max(0.0, BLIND_BUDGET - blind_used)
                    bl = np.linalg.norm(blind_part) * DT
                    if bl > room:
                        blind_part = blind_part * (room / bl) if bl > 0 else blind_part
                    blind_used += np.linalg.norm(blind_part) * DT
                    want_v = seen_part + blind_part
                    bearing = math.degrees(math.atan2(rr[1], rr[0]))
                    yaw_rate = max(-YAW_SEARCH, min(YAW_SEARCH, 1.5 * bearing))
                vel = rot(want_v, psi)
        d = d + vel * DT
        psi += math.radians(yaw_rate) * DT
    n = len(path)
    return {"in_view": 100 * in_view_n / n, "followed": 100 * followed / n, "losses": losses,
            "reacq": statistics.median(reacq) if reacq else None, "never_back": losses - len(reacq)}


WALKS = [("toward_under_past", 0.6), ("toward_under_past", 1.2), ("away_and_back", 0.6), ("away_and_back", 1.2),
         ("out_side_and_back", 0.6), ("out_side_and_back", 1.2), ("free", 0.8), ("free", 1.2)]
STRATS = ["A", "B", "C", "D", "E"]
NAMES = {"A": "fixed -90", "B": "fixed -60", "C": "two views", "D": "two views + search turn", "E": "two views + go to predicted"}


def table(v_slide, seeds=20):
    res = {}
    for s in STRATS:
        for wk, sp in WALKS:
            runs = []
            for seed in range(seeds):
                rng = random.Random(seed)
                path = walk(wk, sp, random.Random(1000 + seed))
                runs.append(run(s, path, rng, v_slide))
            res[(s, wk, sp)] = runs
    return res


def summ(runs, key):
    vals = [r[key] for r in runs if r[key] is not None]
    return statistics.mean(vals) if vals else float("nan")


def main():
    global P_DOWN, P_UNDER
    out = os.path.join("..", "M05_data", "results", "strategy")
    os.makedirs(out, exist_ok=True)
    lines = ["# Which camera strategy loses the user least? (simulation, 13.12)", "",
             "SIMULATION = estimated, not flown. Same walks + same random seeds for every strategy (20 seeds each).",
             f"Measured inputs: delay {DELAY} s, switch {SWITCH_S} s, search turn {YAW_SEARCH} deg/s, HFOV {HFOV}, detection front "
             f"{P_FRONT:.0%} / above {P_DOWN:.0%}. Estimated: VFOV {VFOV}, top speed (swept), misses in runs of ~{BLIND_SPELL_S:.0f} s.",
             "VALIDATION (sim vs flight): user standing still under the drone, strategy A -> see the line below; flown 9.12 15:18 = 99.7 %.",
             "'followed' = % of the 60 s the drone had the user (the number our flights report as FOLLOWING).", ""]
    import random as _r
    val = statistics.mean(run("A", np.zeros((600, 2)), _r.Random(sd), 0.8)["followed"] for sd in range(20))
    lines += [f"- **Validation:** stand still under the drone, A: simulated **{val:.1f} %** vs flown **99.7 %** (9.12, Dareen).", ""]
    print(lines[-2])
    allres = {}
    for v_slide in (0.8, 0.5, 1.2):
        res = table(v_slide)
        allres[v_slide] = res
        lines += [f"## Slide speed {v_slide} m/s" + (" (main case)" if v_slide == 0.8 else " (sensitivity)"), "",
                  "| walk | speed m/s | " + " | ".join(f"{s} {NAMES[s]}" for s in STRATS) + " |",
                  "|---|---|" + "---|" * len(STRATS)]
        for wk, sp in WALKS:
            cells = [f"{summ(res[(s, wk, sp)], 'followed'):.0f} % / {summ(res[(s, wk, sp)], 'losses'):.1f}" for s in STRATS]
            lines.append(f"| {wk} | {sp} | " + " | ".join(cells) + " |")
        avg = [statistics.mean(summ(res[(s, wk, sp)], "followed") for wk, sp in WALKS) for s in STRATS]
        los = [statistics.mean(summ(res[(s, wk, sp)], "losses") for wk, sp in WALKS) for s in STRATS]
        rq = [statistics.mean([x for x in (summ(res[(s, wk, sp)], "reacq") for wk, sp in WALKS) if x == x] or [float("nan")]) for s in STRATS]
        nb = [statistics.mean(summ(res[(s, wk, sp)], "never_back") for wk, sp in WALKS) for s in STRATS]
        lines += ["| **mean of all walks** | | " + " | ".join(f"**{a:.0f} % / {l:.1f}**" for a, l in zip(avg, los)) + " |", "",
                  "Cells: followed % / losses per run.  Re-acquire median (s): " +
                  ", ".join(f"{s} {r:.1f}" for s, r in zip(STRATS, rq)) + ".  Losses never recovered per run: " +
                  ", ".join(f"{s} {b:.1f}" for s, b in zip(STRATS, nb)) + ".", ""]
        print("\n".join(lines[-(len(WALKS) + 6):]))
    # 13.12: the result depends on how well YOLO sees him FROM ABOVE (9.12: Dareen 92 %, Nimer 0-41 %) -> sweep it
    keep = (P_DOWN, P_UNDER)
    lines += ["## How much does the answer depend on YOLO seeing the user from above? (top speed 0.8 m/s)", "",
              "| YOLO sees him from above (share of time) | " + " | ".join(f"{s} {NAMES[s]}" for s in STRATS) + " |",
              "|---|" + "---|" * len(STRATS)]
    for pd_, pu in ((0.97, 0.97), (0.92, 0.92), (0.70, 0.70), (0.40, 0.40), (0.20, 0.20)):
        P_DOWN, P_UNDER = pd_, pu
        res = table(0.8, seeds=12)
        avg = [statistics.mean(summ(res[(s, wk, sp)], "followed") for wk, sp in WALKS) for s in STRATS]
        lines.append(f"| {pd_:.0%} | " + " | ".join(f"{a:.0f} %" for a in avg) + " |")
        print(lines[-1])
    P_DOWN, P_UNDER = keep
    lines += ["", "92 % = Dareen from above (9.12). 20-40 % = Nimer from above (9.12: 0-41 %). Mean followed % over all 8 walks.", ""]
    open(os.path.join(out, "strategy_sim.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        res = allres[0.8]
        fig, ax = plt.subplots(figsize=(10, 4.5))
        w = 0.16
        x = np.arange(len(WALKS))
        for j, s in enumerate(STRATS):
            ax.bar(x + (j - 2) * w, [summ(res[(s, wk, sp)], "followed") for wk, sp in WALKS], w, label=f"{s} {NAMES[s]}")
        ax.set_xticks(x)
        ax.set_xticklabels([f"{wk.replace('_', ' ')}\n{sp} m/s" for wk, sp in WALKS], fontsize=7)
        ax.set_ylabel("user followed, % of 60 s")
        ax.set_ylim(0, 105)
        ax.set_title("Camera strategy vs walk (simulation, 20 seeds each, slide 0.8 m/s)")
        ax.legend(fontsize=7, ncol=5, loc="lower center", bbox_to_anchor=(0.5, -0.38))
        fig.tight_layout()
        fig.savefig(os.path.join(out, "strategy_sim.png"), dpi=130)
    except Exception as e:
        print("figure skipped:", e)
    print("->", os.path.join(out, "strategy_sim.md"))


if __name__ == "__main__":
    main()
