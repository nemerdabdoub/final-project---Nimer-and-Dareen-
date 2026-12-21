"""REPLAY simulator: a REAL earlier drone video, controlled by the OLD rule and by the NEW speed_ctrl (Nimer 21.12).

How it works
  1. Detection (once, cached): YOLO finds people in every 2nd frame of the real video, the turban picks the user
     (m05.hybrid_user, flight colour range); if no turban, the person box closest to the last user box is kept.
  2. Closed loop: two VIRTUAL drones start where the real camera was. Each one gets the user's position in ITS OWN
     picture, its controller sends sticks, and the drone model (Dareen's 16.12 stick -> speed table, delay 0.55 s,
     lag 0.6 s - same as speed_ctrl_sim.py) moves it sideways. Moving = the real picture slides the other way
     (black = outside the real footage). If the controller is too slow or overshoots, the user really leaves the picture.
  3. Video out: LEFT = OLD rule (17.12 settings), RIGHT = NEW controller, + numbers at the end.

  python speed_ctrl_replay.py <video> [--start 30 --dur 60] [--mode walk|steps|fast] [--overhead --height 1.5]

  Forward camera (default): SIDEWAYS only; distance to the user from his box height (1.7 m person, f = 690 px).
  --overhead (camera -90): both directions, scale from --height (camera height above the head, m).
Limits (say them when showing it): the real camera also moved during the recording, so the virtual drone moves ON TOP
of the real camera; picture outside the real frame is unknown (black). SIMULATION ON REAL FOOTAGE - not flown.
"""
import argparse, collections, json, math, pathlib, time
import cv2
import numpy as np
from ovh_control import ovh_push
from speed_ctrl import SpeedCtrl, speed_of, SIDE_MAP, FWD_MAP, F_PX_1080

DELAY, LAG = 0.55, 0.6
PERSON_M = 1.7
OLD = {"steps": dict(k=0.5, dead=0.08, mx=0.25, mn=0.18), "walk": dict(k=1.0, dead=0.08, mx=0.35, mn=0.18),
       "fast": dict(k=1.0, dead=0.08, mx=0.35, mn=0.18)}
NEW = {"steps": dict(v_max=0.5), "walk": dict(v_max=0.6, match_walk=True), "fast": dict(v_max=1.2, match_walk=True)}


def detect(video, start, dur, model_name, every):
    """user box per used frame (full-frame pixels) or None; cached next to the outputs."""
    root = pathlib.Path(__file__).resolve().parent.parent / "3_EVIDENCE" / "replay"
    root.mkdir(parents=True, exist_ok=True)
    cache = root / f"{pathlib.Path(video).stem}_{start:g}_{dur:g}_{model_name.split('.')[0]}_det.json"
    if cache.exists():
        return json.loads(cache.read_text()), root
    import m05
    m05.TURBAN_HSV = m05.TURBAN_HSV_FLIGHT
    model = m05.load_model(model_name)
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(start * fps))
    out, last, i, t0 = [], None, 0, time.time()
    n_tot = int(dur * fps)
    while i < n_tot:
        ok, img = cap.read()
        if not ok:
            break
        if i % every == 0:
            people = m05.people_of(model, img)
            user = m05.hybrid_user(m05.turban_mask_boxes(img, people), people) if people else None
            how = "turban"
            if user is None and last is not None and people:      # no turban: keep the box nearest the last one
                lx, ly = (last[0] + last[2]) / 2, (last[1] + last[3]) / 2
                best = min(people, key=lambda b: math.hypot((b[0] + b[2]) / 2 - lx, (b[1] + b[3]) / 2 - ly))
                if math.hypot((best[0] + best[2]) / 2 - lx, (best[1] + best[3]) / 2 - ly) < 0.15 * img.shape[1]:
                    user, how = [int(v) for v in best], "nearest"
            if user is None:
                how = "none"
            out.append({"t": i / fps, "box": user, "how": how})
            last = user or last
            if len(out) % 50 == 0:
                print(f"  detection {len(out)} frames ({time.time() - t0:.0f} s)")
        i += 1
    cache.write_text(json.dumps(out))
    return out, root


class VDrone:
    """virtual drone offset from the real camera (metres, +x right, +y forward) with delay + lag on the sticks."""

    def __init__(self, kind, mode):
        self.kind = kind
        self.ctrl = SpeedCtrl(**NEW[mode]) if kind == "new" else None
        self.p = OLD[mode]
        self.x = self.y = self.vx = self.vy = 0.0
        self.sent = collections.deque()
        self.stick = (0.0, 0.0)
        self.trace = []

    def step(self, t, dt, cx, cy, scale_m, overhead):
        if cx is None:
            side = fwd = 0.0
            if self.ctrl:
                self.ctrl.step(t, None, None, 1080)
        elif self.ctrl:
            self.ctrl.h = scale_m                      # metres per (picture width / f) at the user
            side, fwd, _ = self.ctrl.step(t, cx, cy if overhead else 0.5, 1080)
        else:
            p = self.p
            side = ovh_push(cx - 0.5, p["k"], p["dead"], p["mx"], p["mn"]) if abs(cx - 0.5) > p["dead"] else 0.0
            fwd = (-ovh_push(cy - 0.5, p["k"], p["dead"], p["mx"], p["mn"]) if abs(cy - 0.5) > p["dead"] else 0.0) if overhead else 0.0
        if not overhead:
            fwd = 0.0
        self.stick = (side, fwd)
        self.sent.append((t, side, fwd))
        while len(self.sent) > 1 and self.sent[1][0] <= t - DELAY:
            self.sent.popleft()
        s, f = (self.sent[0][1], self.sent[0][2]) if self.sent[0][0] <= t - DELAY else (0.0, 0.0)
        k = 1 - math.exp(-dt / LAG)
        self.vx += (speed_of(s, SIDE_MAP) - self.vx) * k
        self.vy += (speed_of(f, FWD_MAP) - self.vy) * k
        self.x += self.vx * dt
        self.y += self.vy * dt


def shifted(img, dx_px, dy_px):
    M = np.float32([[1, 0, -dx_px], [0, 1, dy_px]])
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), borderValue=(20, 20, 20))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--dur", type=float, default=60.0)
    ap.add_argument("--mode", choices=list(NEW), default="walk")
    ap.add_argument("--overhead", action="store_true")
    ap.add_argument("--height", type=float, default=1.5)
    ap.add_argument("--model", default="yolo11n.pt")
    ap.add_argument("--every", type=int, default=2, help="use every N-th frame (25 fps video / 2 = 12.5 fps loop)")
    a = ap.parse_args()

    det, root = detect(a.video, a.start, a.dur, a.model, a.every)
    cap = cv2.VideoCapture(a.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    Wv, Hv = int(cap.get(3)), int(cap.get(4))
    f_px = F_PX_1080 * Wv / 1080.0
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(a.start * fps))
    drones = {"old": VDrone("old", a.mode), "new": VDrone("new", a.mode)}
    stats = {k: {"seen": 0, "centre": 0, "n": 0} for k in drones}
    real = {"seen": 0, "centre": 0}
    pw, ph = 640, int(640 * Hv / Wv)
    tag = "overhead" if a.overhead else "side"
    out_path = root / f"replay_{pathlib.Path(a.video).stem}_{a.start:g}s_{a.mode}_{tag}.mp4"
    vw = cv2.VideoWriter(str(out_path), cv2.VideoWriter_fourcc(*"mp4v"), fps / a.every, (2 * pw + 6, ph + 150))
    dt = a.every / fps
    scale_last = 4.0
    i = 0
    for d in det:
        while True:
            ok, img = cap.read(); i += 1
            if not ok or (i - 1) % a.every == 0:
                break
        if not ok:
            break
        t, box = d["t"], d["box"]
        if box:
            ux, uy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            if not a.overhead:
                scale_last = min(30.0, max(1.5, f_px * PERSON_M / max(10, box[3] - box[1])))   # distance to the user (m)
                real["seen"] += 1; real["centre"] += abs(ux / Wv - 0.5) < 0.15
        scale = a.height if a.overhead else scale_last
        canvas = np.full((ph + 150, 2 * pw + 6, 3), 245, np.uint8)
        for j, (k, dr) in enumerate(drones.items()):
            dx_px, dy_px = dr.x * f_px / scale, dr.y * f_px / scale
            cx = cy = None
            if box:
                vx_, vy_ = ux - dx_px, uy + dy_px                       # user in the virtual picture
                if 0 <= vx_ < Wv and 0 <= vy_ < Hv:
                    cx, cy = vx_ / Wv, 0.5 + (vy_ - Hv / 2) / Wv       # share of the picture width (same f both ways)
            dr.step(t, dt, cx, cy, scale, a.overhead)
            st = stats[k]; st["n"] += box is not None             # only frames where the detector found the user
            st["seen"] += cx is not None; st["centre"] += cx is not None and abs(cx - 0.5) < 0.15
            view = shifted(img, dx_px, dy_px)
            if cx is not None:
                b = [box[0] - dx_px, box[1] + dy_px, box[2] - dx_px, box[3] + dy_px]
                cv2.rectangle(view, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), (40, 40, 230), 3)
            cv2.line(view, (Wv // 2, 0), (Wv // 2, Hv), (255, 255, 255), 1)
            for xx in (int(Wv * 0.35), int(Wv * 0.65)):
                cv2.line(view, (xx, 0), (xx, Hv), (200, 200, 200), 1)
            if box and cx is None:
                cv2.putText(view, "USER OUT OF PICTURE", (30, Hv - 30), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (40, 40, 240), 3)
            x0 = j * (pw + 6)
            canvas[0:ph, x0:x0 + pw] = cv2.resize(view, (pw, ph))
            n = max(1, st["n"])
            lines = [("OLD rule (17.12 settings)" if k == "old" else "NEW speed controller") + f"   mode {a.mode}",
                     f"stick side {dr.stick[0]:+.2f}" + (f"  fwd {dr.stick[1]:+.2f}" if a.overhead else "")
                     + f"   drone moved {dr.x:+.2f} m" + (f", {dr.y:+.2f} m" if a.overhead else ""),
                     f"user in picture {100 * st['seen'] / n:.0f} %   in centre band {100 * st['centre'] / n:.0f} %",
                     f"t {t:5.1f} s   user {'%.1f m away' % scale if not a.overhead else 'H %.1f m' % scale}   pick: {d['how']}"]
            for li, ln in enumerate(lines):
                cv2.putText(canvas, ln, (x0 + 10, ph + 28 + 28 * li), cv2.FONT_HERSHEY_SIMPLEX, 0.55 if li else 0.65,
                            (30, 30, 30), 2 if li == 0 else 1)
        canvas[:, pw:pw + 6] = (60, 60, 60)
        cv2.putText(canvas, "REAL FOOTAGE, VIRTUAL DRONE - simulation, not flown", (2 * pw - 470, ph - 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
        vw.write(canvas)
    n = max(1, stats["old"]["n"])
    rc = 100 * real["centre"] / max(1, real["seen"])
    end = np.full((ph + 150, 2 * pw + 6, 3), (35, 30, 25), np.uint8)
    rows = [("Replay on real footage: " + pathlib.Path(a.video).name + f"  {a.start:g}-{a.start + a.dur:g} s", 0.75),
            (f"user in picture:  OLD {100 * stats['old']['seen'] / n:.0f} %   NEW {100 * stats['new']['seen'] / n:.0f} %", 0.8),
            (f"user in centre band (+-15 %):  OLD {100 * stats['old']['centre'] / n:.0f} %   NEW {100 * stats['new']['centre'] / n:.0f} %" + ("" if a.overhead else f"   (real camera {rc:.0f} %)"), 0.8),
            (f"counted on the {n} frames where the detector found the user", 0.6),
            ("virtual drone on top of the real camera; black = outside the real picture", 0.6),
            ("SIMULATION ON REAL FOOTAGE - not flown   |   work: Nimer Dabdoub", 0.6)]
    for _ in range(int(5 * fps / a.every)):
        for r, (txt, sc) in enumerate(rows):
            cv2.putText(end, txt, (40, 90 + 70 * r), cv2.FONT_HERSHEY_SIMPLEX, sc, (235, 235, 235), 2)
        vw.write(end)
    vw.release()
    found = sum(1 for d in det if d["box"])
    print(f"user found by the detector in {found}/{len(det)} frames ({100 * found / max(1, len(det)):.0f} %); numbers below = on those frames")
    if not a.overhead:
        print(f"REAL camera (as recorded): user in centre band {rc:.0f} %")
    for k in drones:
        print(f"{k.upper()}: user in picture {100 * stats[k]['seen'] / n:.0f} %, in centre band {100 * stats[k]['centre'] / n:.0f} %")
    print("video:", out_path)


if __name__ == "__main__":
    main()
