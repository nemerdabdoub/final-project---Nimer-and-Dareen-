"""Old overhead rule (17.12 flight settings) vs speed_ctrl.SpeedCtrl, in a small 2D simulation (Nimer 21.12).

Drone model, from measured numbers: stick -> speed = Dareen's 16.12 table (test S), loop delay 0.55 s (11.12),
speed-up lag ~0.6 s (estimate: ~1.7 s to full speed). To check that the result does not depend on exact values,
every run draws the true lag from 0.4-0.9 s, the true speed curve from 70-130 % of the table, the true head height
from 1.2-1.8 m, and adds 3 cm of box noise. The controller always uses the nominal values (it does not know the truth).
15 frames/s, the user is seen only while inside the picture.

  python speed_ctrl_sim.py            -> table in M05_data/results/control/speed_ctrl_sim.md
Simulation = estimated, not flown.
"""
import math, random, statistics as st, pathlib
from ovh_control import ovh_push
from speed_ctrl import SpeedCtrl, speed_of, SIDE_MAP, FWD_MAP, F_PX_1080

W, H = 1080, 908
FPS = 15.0
OLD = {   # the old rule with the settings in the 17.12 session files (k = gain, dead/min/max in stick or picture share)
    "OLD stand/steps 17.12 (k 0.5, min 0.18, max 0.25)": dict(k=0.5, dead=0.08, mx=0.25, mn=0.18),
    "OLD walk 4P 17.12 (k 1.0, min 0.18, max 0.35)": dict(k=1.0, dead=0.08, mx=0.35, mn=0.18),
}
NEW = {"NEW steps (v_max 0.5)": dict(v_max=0.5),
       "NEW steps + H from the screen": dict(v_max=0.5, use_H=True),
       "NEW steps + H + speed from the screen": dict(v_max=0.5, use_H=True, use_S=True),
       "NEW walk (v_max 0.6, matches the walker)": dict(v_max=0.6, match_walk=True),
       "NEW walk 0.6 + H from the screen": dict(v_max=0.6, match_walk=True, use_H=True),
       "NEW walk 0.6 + H + speed from the screen": dict(v_max=0.6, match_walk=True, use_H=True, use_S=True),
       "NEW walk (v_max 1.2, matches the walker)": dict(v_max=1.2, match_walk=True)}
# The 17.12 flights also used --ovh-kd 0.5 and --ovh-ff 1.0 (damping, feed-forward). That code is not in git yet,
# so those two are NOT in this simulation: the OLD rows are the rule as it is in git (ovh_control.ovh_push).


def walk(kind, t):
    """user position (m) on the head plane at time t."""
    if kind.startswith("step"):            # Gabi's ladder: 0.4 m steps, one every 8 s: 3 away, 3 right, 3 left
        dirs = [(0, 1)] * 3 + [(1, 0)] * 3 + [(-1, 0)] * 3
        n = min(int(t // 8.0), 9)
        x = y = 0.0
        for i in range(n):
            x += 0.4 * dirs[i][0]; y += 0.4 * dirs[i][1]
        if n < 9:                          # the step itself takes 0.6 s
            f = min(1.0, (t - 8.0 * n) / 0.6) if t >= 8.0 * n + 0 else 0.0
            f = f if (t - 8.0 * n) < 0.6 else 1.0
            x += 0.4 * dirs[n][0] * (f if n * 8.0 <= t else 0); y += 0.4 * dirs[n][1] * (f if n * 8.0 <= t else 0)
        return x, y
    v = 0.6 if kind == "walk slow" else 1.0
    d = min(6.0, max(0.0, t - 2.0) * v)    # stands 2 s, walks 6 m forward-right, then stands
    return d * 0.8, d * 0.6


def run(ctrl_name, kind, seed):
    rnd = random.Random(seed)
    lag = rnd.uniform(0.4, 0.9); scale = rnd.uniform(0.7, 1.3); h = rnd.uniform(1.0, 2.5); delay = 0.55
    head_true = 1.65 + rnd.uniform(-0.1, 0.1)          # the user is not exactly 1.65 m to the turban
    dur = 76.0 if kind.startswith("step") else 16.0
    cfg = dict(NEW.get(ctrl_name, {})); use_H = cfg.pop("use_H", False); use_S = cfg.pop("use_S", False)
    next_S, vhist = 0.0, []
    new = SpeedCtrl(**cfg) if ctrl_name in NEW else None
    next_H = 0.0
    p = OLD.get(ctrl_name)
    dx = dy = vx = vy = 0.0                                # drone position + speed (m, m/s)
    sent = []                                              # (t, side, fwd)
    t, dt = 0.0, 1.0 / FPS
    rows = []
    half_x, half_y = h * (W / 2) / F_PX_1080, h * (H / 2) / F_PX_1080
    while t < dur:
        ux, uy = walk(kind, t)
        ex_m, ey_m = ux - dx, uy - dy                        # user relative to drone (+y = forward of the drone)
        seen = abs(ex_m) < half_x and abs(ey_m) < half_y
        cx = 0.5 + (ex_m + rnd.gauss(0, 0.03)) * F_PX_1080 / h / W
        cy = 0.5 - (ey_m + rnd.gauss(0, 0.03)) * F_PX_1080 / h / W   # forward of the drone = top of the picture
        if use_H and t >= next_H:                       # H on the screen, read every ~2 s, one decimal
            new.set_drone_height(round(h + head_true + rnd.gauss(0, 0.05), 1), t); next_H = t + 2.0
        vhist.append((t, math.hypot(vx, vy)))
        if use_S and t >= next_S:                       # horizontal speed on the screen: ~3 reads/s, 0.2 s old, one decimal
            old_v = [v for tt, v in vhist if tt <= t - 0.2]
            if old_v:
                new.set_drone_speed(round(old_v[-1], 1), t)
            next_S = t + 0.33
        if not seen:
            side = fwd = 0.0
            if new is not None:
                new.step(t, None, None, W)               # as in the real loop: keeps its model of the drone speed
        elif new is not None:
            side, fwd, _ = new.step(t, cx, cy, W)
        else:
            side = ovh_push(cx - 0.5, p["k"], p["dead"], p["mx"], p["mn"]) if abs(cx - 0.5) > p["dead"] else 0.0
            fwd = -ovh_push(cy - 0.5, p["k"], p["dead"], p["mx"], p["mn"]) if abs(cy - 0.5) > p["dead"] else 0.0
        sent.append((t, side, fwd))
        old = [s for s in sent if s[0] <= t - delay]
        s_side, s_fwd = (old[-1][1], old[-1][2]) if old else (0.0, 0.0)
        tx, ty = scale * speed_of(s_side, SIDE_MAP), scale * speed_of(s_fwd, FWD_MAP)
        k = 1 - math.exp(-dt / lag)
        vx += (tx - vx) * k; vy += (ty - vy) * k
        dx += vx * dt; dy += vy * dt
        rows.append((t, ux, uy, dx, dy, seen, math.hypot(vx, vy)))
        t += dt
    return rows


def step_metrics(rows):
    """per step: settled within 0.25 m and stayed 1 s? time to settle, overshoot past the user (% of the 0.4 m step)."""
    out = []
    for n in range(9):
        seg = [r for r in rows if 8.0 * n <= r[0] < 8.0 * (n + 1)]
        if not seg:
            continue
        ux, uy = seg[-1][1], seg[-1][2]
        sx, sy = seg[0][3], seg[0][4]                       # drone at the start of the step
        ax, ay = ux - sx, uy - sy
        L = math.hypot(ax, ay) or 1.0
        prog = [((r[3] - sx) * ax + (r[4] - sy) * ay) / L for r in seg]
        over = max(0.0, max(prog) - L) / 0.4 * 100
        settle = None
        for i, r in enumerate(seg):
            if all(math.hypot(q[1] - q[3], q[2] - q[4]) < 0.25 for q in seg[i:i + int(FPS)]) and i + int(FPS) <= len(seg):
                settle = r[0] - 8.0 * n
                break
        out.append((settle, over))
    return out


def main():
    names = list(OLD) + list(NEW)
    seeds = range(20)
    res = pathlib.Path(__file__).resolve().parent.parent / "M05_data" / "results" / "control"
    res.mkdir(parents=True, exist_ok=True)
    L = ["# Old overhead rule vs new speed controller (simulation, 21.12, Nimer)", "",
         "Model from measured numbers: stick -> speed (Dareen 16.12, test S), delay 0.55 s (11.12). Per run the true lag",
         "is drawn from 0.4-0.9 s, the speed curve from 70-130 % of the table and the height above the head from 1.0-2.5 m (flown: drone ~2.1-4 m); the",
         "controller does not know them (rows '+ H' get the on-screen height every 2 s, one decimal, and assume a 1.65 m head while the true head is 1.55-1.75 m; rows '+ speed' also get the on-screen horizontal speed ~3 times/s, 0.2 s old, one decimal - ESTIMATED read rate and screen delay). 20 runs per row. **Simulation = estimated, not flown.** The 17.12 damping and",
         "feed-forward options (--ovh-kd, --ovh-ff) are not in git, so the OLD rows are the rule without them.", "",
         "## Gabi's single steps (0.4 m: 3 away, 3 right, 3 left; 9 steps x 20 runs = 180 steps)", "",
         "| controller | settled (< 0.25 m, held 1 s) | median settle s | steps with overshoot > 15 % | worst overshoot | user out of picture |",
         "|---|---|---|---|---|---|"]
    for nm in names:
        ss, ov, out = [], [], 0
        tot = 0
        for sd in seeds:
            rows = run(nm, "steps", sd)
            out += sum(1 for r in rows if not r[5]); tot += len(rows)
            for s_, o_ in step_metrics(rows):
                ss.append(s_); ov.append(o_)
        ok = [s for s in ss if s is not None]
        L.append(f"| {nm} | {len(ok)}/{len(ss)} | {st.median(ok):.1f} | {sum(o > 15 for o in ov)}/{len(ov)} | {max(ov):.0f} % | {100 * out / tot:.1f} % |"
                 if ok else f"| {nm} | 0/{len(ss)} | - | {sum(o > 15 for o in ov)}/{len(ov)} | {max(ov):.0f} % | {100 * out / tot:.1f} % |")
    for kind in ("walk slow", "walk normal"):
        v = "0.6" if kind == "walk slow" else "1.0"
        L += ["", f"## {kind.capitalize()} ({v} m/s for 6 m, then stands; 20 runs)", "",
              "| controller | user in picture | user within 0.5 m | overshoot after he stops (m, median / worst) | top drone speed (median, m/s) |",
              "|---|---|---|---|---|"]
        for nm in names:
            inp, near, ovs, top = [], [], [], []
            for sd in seeds:
                rows = run(nm, kind, sd)
                inp.append(sum(r[5] for r in rows) / len(rows)); near.append(sum(math.hypot(r[1] - r[3], r[2] - r[4]) < 0.5 for r in rows) / len(rows))
                end = [r for r in rows if r[0] > 2.0 + 6.0 / float(v)]
                ux, uy = rows[-1][1], rows[-1][2]
                ovs.append(max([0.0] + [(r[3] * 0.8 + r[4] * 0.6) - (ux * 0.8 + uy * 0.6) for r in end]))
                top.append(max(r[6] for r in rows))
            L.append(f"| {nm} | {100 * st.mean(inp):.0f} % | {100 * st.mean(near):.0f} % | {st.median(ovs):.2f} / {max(ovs):.2f} | {st.median(top):.2f} |")
    L += ["", "Lost = the user left the picture; the simulated drone then hovers (as the real code does, apart from the come-back prompt).",
          "Script: `1_CODE/speed_ctrl_sim.py`, controller: `1_CODE/speed_ctrl.py`."]
    (res / "speed_ctrl_sim.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
