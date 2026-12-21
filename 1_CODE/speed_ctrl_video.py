"""Simulator rendered as a VIDEO: OLD rule (17.12 settings) vs NEW speed_ctrl, side by side (Nimer 21.12).
Same drone model as speed_ctrl_live.py / speed_ctrl_sim.py (Dareen's 16.12 stick -> speed table, delay 0.55 s,
lag 0.6 s). The user follows scripted paths instead of the mouse, so the video is the same every time:
  1. Gabi's single steps (0.4 m: 3 away, 3 right, 3 left, one every 8 s)
  2. slow walk 0.6 m/s for 6 m, then stands
  3. normal walk 1.0 m/s for 6 m, then stands
Inset at the bottom right of each panel = what the drone camera sees (user dot, picture centre cross).

    python speed_ctrl_video.py                 -> 3_EVIDENCE/sim_videos/speed_ctrl_sim_<date>.mp4
    python speed_ctrl_video.py --height 2.0    (height above the head, m; default 1.5)
SIMULATION ONLY - estimated, not flown.
"""
import argparse, collections, datetime, math, pathlib
import cv2
import numpy as np
from speed_ctrl_live import SimDrone, draw, OLD, NEW, PW, PH, W, H, ROOM, F_PX_1080
from speed_ctrl_sim import walk

FPS = 30
START = (ROOM[0] / 2 - 2.0, ROOM[1] / 2 - 1.5)     # user start (m), leaves room for the walks (forward-right)
SCENES = [  # (title, walk kind for speed_ctrl_sim.walk, live mode 1/2/3, seconds, "near" threshold m)
    ("1/3  GABI'S SINGLE STEPS (0.4 m, every 8 s)", "steps", 1, 74.0, 0.25),
    ("2/3  SLOW WALK 0.6 m/s, then stands", "walk slow", 2, 16.0, 0.5),
    ("3/3  NORMAL WALK 1.0 m/s, then stands", "walk normal", 3, 16.0, 0.5),
]


def inset(panel, d, ux, uy, h):
    """small camera view: where the user is in the drone's picture."""
    iw, ih = 216, int(216 * H / W)
    x0, y0 = PW - iw - 12, PH - ih - 12
    cam = panel[y0:y0 + ih, x0:x0 + iw]
    cam[:] = (70, 70, 70)
    cv2.line(cam, (iw // 2 - 8, ih // 2), (iw // 2 + 8, ih // 2), (200, 200, 200), 1)
    cv2.line(cam, (iw // 2, ih // 2 - 8), (iw // 2, ih // 2 + 8), (200, 200, 200), 1)
    if d.seen:
        cx = 0.5 + (ux - d.x) * F_PX_1080 / h / W
        cy = 0.5 - (uy - d.y) * F_PX_1080 / h / W * (W / H)
        cv2.circle(cam, (int(cx * iw), int(cy * ih)), 7, (60, 60, 230), -1)
    else:
        cv2.putText(cam, "no user", (iw // 2 - 34, ih // 2 + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (120, 120, 240), 1)
    cv2.rectangle(panel, (x0, y0), (x0 + iw, y0 + ih), (40, 40, 40), 1)
    cv2.putText(panel, "drone camera", (x0, y0 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (80, 80, 80), 1)


def card(img, lines, frames, out):
    for _ in range(frames):
        img[:] = (35, 30, 25)
        for i, (txt, sc) in enumerate(lines):
            (tw, _), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, sc, 2)
            cv2.putText(img, txt, ((img.shape[1] - tw) // 2, 200 + 60 * i), cv2.FONT_HERSHEY_SIMPLEX, sc, (235, 235, 235), 2)
        out.write(img)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--height", type=float, default=1.5, help="drone height above the head (m)")
    ap.add_argument("--no-H", action="store_true", help="NEW controller does not get the on-screen height")
    a = ap.parse_args()
    root = pathlib.Path(__file__).resolve().parent.parent
    dst = root / "3_EVIDENCE" / "sim_videos"
    dst.mkdir(parents=True, exist_ok=True)
    path = dst / f"speed_ctrl_sim_{datetime.date.today():%Y-%m-%d}_h{a.height:.1f}.mp4"
    img = np.zeros((PH, 2 * PW + 6, 3), np.uint8)
    out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (img.shape[1], img.shape[0]))
    card(img, [("Drone follow simulator: OLD rule vs NEW speed controller", 1.0),
               (f"height above the head {a.height:.1f} m   |   delay 0.55 s, lag 0.6 s", 0.7),
               ("stick -> speed from Dareen's 16.12 measurements (test S)", 0.7),
               ("SIMULATION ONLY - not flown   |   work: Nimer Dabdoub", 0.7)], 3 * FPS, out)
    summary = []
    dt = 1.0 / FPS
    for title, kind, mode, dur, thr in SCENES:
        old = SimDrone(*START, old_cfg=OLD[mode])
        new = SimDrone(*START, new_cfg=NEW[mode])
        trail = collections.deque(maxlen=400)
        near = {"old": 0, "new": 0}
        n, t = 0, 0.0
        while t < dur:
            wx, wy = walk(kind, t)
            ux, uy = START[0] + wx, START[1] + wy
            trail.append((ux, uy))
            e_o = old.update(t, dt, ux, uy, a.height, False)
            e_n = new.update(t, dt, ux, uy, a.height, not a.no_H)
            n += 1; near["old"] += e_o < thr; near["new"] += e_n < thr
            common = [title, f"t = {t:4.1f} s   height above head {a.height:.1f} m"]
            draw(img[:, :PW], old, ux, uy, trail, a.height, "OLD rule (17.12 settings)",
                 common + [f"gap {e_o:.2f} m   drone {math.hypot(old.vx, old.vy):.2f} m/s",
                           f"stick side {old.stick[0]:+.2f} fwd {old.stick[1]:+.2f}",
                           f"within {thr} m: {100 * near['old'] / n:.0f} % of the time"])
            draw(img[:, PW + 6:], new, ux, uy, trail, a.height, "NEW speed controller",
                 common + [f"gap {e_n:.2f} m   drone {math.hypot(new.vx, new.vy):.2f} m/s",
                           f"stick side {new.stick[0]:+.2f} fwd {new.stick[1]:+.2f}",
                           f"within {thr} m: {100 * near['new'] / n:.0f} % of the time",
                           f"height used {new.ctrl.h:.2f} m ({new.ctrl.h_src})"])
            inset(img[:, :PW], old, ux, uy, a.height)
            inset(img[:, PW + 6:], new, ux, uy, a.height)
            img[:, PW:PW + 6] = (60, 60, 60)
            cv2.putText(img, "SIMULATION - not flown", (PW - 250, PH - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (120, 120, 120), 1)
            out.write(img)
            t += dt
        summary.append((title.split(" (")[0].split(",")[0][5:].title(), thr, 100 * near["old"] / n, 100 * near["new"] / n))
    card(img, [("Result (this run): % of the time the user is close to the drone", 0.9)] +
         [(f"{s[0]} (within {s[1]} m):  OLD {s[2]:.0f} %   NEW {s[3]:.0f} %", 0.7) for s in summary] +
         [("one run, one height - the 20-run table is in speed_ctrl_sim.md", 0.6)], 5 * FPS, out)
    out.release()
    for s in summary:
        print(f"{s[0]}: within {s[1]} m OLD {s[2]:.0f} %  NEW {s[3]:.0f} %")
    print("video:", path)


if __name__ == "__main__":
    main()
