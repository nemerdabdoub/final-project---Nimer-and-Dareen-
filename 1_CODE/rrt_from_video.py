"""
rrt_from_video.py - 12.12 (Dareen): path planning step 2 = a REAL floor map from our drone's video.

Every 0.5 s of a flight video:
  1. YOLO11m finds the people; the turban (hybrid rule) says which one is the user.
  2. Each person's FEET (bottom centre of the box) are projected onto the floor in metres with the pinhole camera:
     measured HFOV 76.1 deg (chessboard 11.12), camera HEIGHT_M above the floor, tilted TILT_DEG below horizontal.
     You need to understand this: a pixel = a ray from the camera; where the ray hits the floor (z = 0) is the spot.
  3. Floor map: the user = start, every other person = an obstacle (0.3 m body + 0.4 m safety), floor the camera
     cannot see = unknown = blocked (same idea as Team B's trapezoid region of interest).
  4. RRT* (0.3 s cap + smoothing, from rrt_star_sim.py) plans user -> target; the old path is kept while still free.
  5. The path is drawn back onto the video (floor -> pixel) and on a top-down map.
The target is a PLACEHOLDER floor point (no ArUco marker in this video yet). Desks/chairs are NOT detected (YOLO looks
for people only) -> the planner cannot see them: obstacle detection = a later milestone. Tilt and height are ESTIMATED
(DJI shows the gimbal angle; the stickers gave the height) - not measured per frame.
Use (GPU env, ~2 min):  python rrt_from_video.py
  -> 3_EVIDENCE/rrt/rrt_video_map.mp4 (video, not in git) + M05_data/results/rrt/rrt_video_map.png (one still)
"""
import argparse
import math
import time
from pathlib import Path

import cv2
import numpy as np

import m05
import rrt_star_sim as R

ROOT = Path(__file__).resolve().parent.parent
VIDEO = ROOT / "3_EVIDENCE" / "m06_tracking" / "session_20261210_151217_raw.mp4"
HFOV_DEG = 76.1
HEIGHT_M = 3.36          # stickers in the log: "CLIMB stopped by the stickers at ~336 cm"
TILT_DEG = 30.0          # DJI's gimbal reading in this clip: -29 .. -34 deg
X_HALF, Y_NEAR, Y_FAR = 4.0, 0.5, 7.0     # map area in metres (x across, y forward); back wall at ~7 m (wall foot at row ~250 of 608)
TARGET_PX = (430, 270)   # placeholder target: open floor near the far end of the room (pixel in the 1080x608 picture)


class Cam:
    def __init__(self, W, H):
        self.cx, self.cy = W / 2, H / 2
        self.f = (W / 2) / math.tan(math.radians(HFOV_DEG / 2))
        t = math.radians(TILT_DEG)
        self.xc = np.array([1.0, 0.0, 0.0])                    # picture right
        self.yc = np.array([0.0, -math.sin(t), -math.cos(t)])  # picture down
        self.zc = np.array([0.0, math.cos(t), -math.sin(t)])   # looking direction (forward and down)

    def to_floor(self, u, v):
        d = (u - self.cx) / self.f * self.xc + (v - self.cy) / self.f * self.yc + self.zc
        if d[2] >= -1e-6:
            return None                                        # at or above the horizon: never hits the floor
        s = HEIGHT_M / -d[2]
        return np.array([s * d[0], s * d[1]])

    def to_pixel(self, X, Y):
        P = np.array([X, Y, -HEIGHT_M])
        z = P @ self.zc
        return self.cx + self.f * (P @ self.xc) / z, self.cy + self.f * (P @ self.yc) / z


class VideoWorld(R.World):
    """floor map in metres; map x = floor X + X_HALF so everything is positive"""
    def __init__(self, cam, W, H):
        self.name, self.cam, self.Wpx, self.Hpx = "video", cam, W, H
        self.W, self.H = 2 * X_HALF, Y_FAR
        self.rects = np.zeros((0, 4))
        self.big = np.zeros((0, 4))
        self.people = []

    def free_pts(self, p):
        X, Y = p[:, 0] - X_HALF, p[:, 1]
        P = np.stack([X, Y, -HEIGHT_M * np.ones_like(X)], 1)
        z = P @ self.cam.zc
        u = self.cam.cx + self.cam.f * (P @ self.cam.xc) / z
        v = self.cam.cy + self.cam.f * (P @ self.cam.yc) / z
        seen = (z > 0) & (u >= 5) & (u <= self.Wpx - 5) & (v >= 5) & (v <= self.Hpx - 5) & (Y >= Y_NEAR)
        ok = seen.copy()
        for x, y, r in self.people:
            ok &= np.hypot(p[:, 0] - x, p[:, 1] - y) > r
        return ok


def feet(cam, b):
    q = cam.to_floor((b[0] + b[2]) / 2, b[3])
    return None if q is None else np.array([q[0] + X_HALF, q[1]])


def nearest_free(w, p):
    """move a point to the nearest free spot (the feet can sit on the map edge)"""
    if w.free_pts(np.array([p]))[0]:
        return p
    for r in np.arange(0.1, 1.5, 0.1):
        for a in np.linspace(0, 2 * math.pi, 16, endpoint=False):
            q = p + r * np.array([math.cos(a), math.sin(a)])
            if w.free_pts(q[None])[0]:
                return q
    return None


def draw(im, cam, w, people, user, path, t, ms, size=480):
    v = im.copy()
    # floor grid every 1 m, drawn into the picture
    for X in np.arange(-X_HALF, X_HALF + 0.01, 1.0):
        pts = [cam.to_pixel(X, Y) for Y in np.linspace(Y_NEAR, Y_FAR, 30)]
        cv2.polylines(v, [np.int32(pts)], False, (200, 200, 200), 1)
    for Y in np.arange(1, Y_FAR + 0.01, 1.0):
        pts = [cam.to_pixel(X, Y) for X in np.linspace(-X_HALF, X_HALF, 30)]
        cv2.polylines(v, [np.int32(pts)], False, (200, 200, 200), 1)
    for b in people:
        c = (0, 255, 0) if b is user else (255, 160, 0)
        cv2.rectangle(v, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), c, 3)
    if path:
        px = [cam.to_pixel(x - X_HALF, y) for x, y in path]
        cv2.polylines(v, [np.int32(px)], False, (255, 60, 0), 5)
    g = cam.to_pixel(w.goal[0] - X_HALF, w.goal[1])
    cv2.drawMarker(v, (int(g[0]), int(g[1])), (0, 0, 0), cv2.MARKER_STAR, 40, 4)
    cv2.putText(v, f"t={t:.1f}s  " + (f"NEW PLAN {ms:.0f} ms" if ms else "same path"), (230, 40), 0, 1.0, (0, 0, 255), 2)
    cv2.putText(v, "star = placeholder target (fixed in the drone's view, moves when it turns) - real target = ArUco",
                (10, v.shape[0] - 12), 0, 0.55, (0, 0, 255), 2)
    v = cv2.resize(v, (int(size * v.shape[1] / v.shape[0]), size))
    # top-down map (1 m = s px)
    s = size / Y_FAR
    m = np.full((size, int(2 * X_HALF * s), 3), 255, np.uint8)
    yy, xx = np.mgrid[0:size, 0:m.shape[1]]
    pts = np.stack([(xx.ravel() + 0.5) / s, (size - yy.ravel() - 0.5) / s], 1)
    vis = w.free_pts(pts).reshape(size, -1)
    m[~vis] = (225, 225, 225)
    for x, y, r in w.people:
        cv2.circle(m, (int(x * s), int(size - y * s)), int(r * s), (120, 120, 255), -1)
        cv2.circle(m, (int(x * s), int(size - y * s)), int(0.3 * s), (40, 40, 200), -1)
    if path:
        cv2.polylines(m, [np.int32([(x * s, size - y * s) for x, y in path])], False, (255, 60, 0), 3)
    cv2.circle(m, (int(w.start[0] * s), int(size - w.start[1] * s)), 7, (0, 180, 0), -1)
    cv2.drawMarker(m, (int(w.goal[0] * s), int(size - w.goal[1] * s)), (0, 0, 0), cv2.MARKER_STAR, 22, 3)
    cv2.putText(m, "floor map (1 square = 1 m)", (6, 18), 0, 0.5, (0, 0, 0), 1)
    for k in range(1, int(Y_FAR)):
        cv2.line(m, (0, int(size - k * s)), (6, int(size - k * s)), (0, 0, 0), 1)
    return np.hstack([v, m])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default=str(VIDEO))
    ap.add_argument("--start", type=float, default=71)
    ap.add_argument("--end", type=float, default=109)
    a = ap.parse_args()
    m05.TURBAN_HSV, m05.TOP_VIEW = m05.TURBAN_HSV_FLIGHT, True
    model = m05.load_model("yolo11m.pt")
    cap = cv2.VideoCapture(a.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    Wpx, Hpx = int(cap.get(3)), int(cap.get(4))
    cam = Cam(Wpx, Hpx)
    w = VideoWorld(cam, Wpx, Hpx)
    gq = cam.to_floor(*TARGET_PX)
    goal = np.array([gq[0] + X_HALF, gq[1]])
    out_dir = ROOT / "3_EVIDENCE" / "rrt"
    out_dir.mkdir(parents=True, exist_ok=True)
    writer, path, rng, stats, still = None, None, np.random.default_rng(0), [], None
    for t in np.arange(a.start, a.end, 0.5):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps))
        ok, im = cap.read()
        if not ok:
            break
        people = m05.people_of(model, im)
        user = m05.hybrid_user(m05.turban_mask(im), people) if people else None
        user_box = next((b for b in people if user and [int(x) for x in b] == user), None)
        w.people = []
        for b in people:
            if b is user_box:
                continue
            q = feet(cam, b)
            if q is not None:
                w.people.append((q[0], q[1], 0.3 + R.SAFETY))
        ms, note = 0.0, ""
        start = feet(cam, user_box) if user_box is not None else None
        start = nearest_free(w, start) if start is not None else None
        w.goal = tuple(nearest_free(w, goal) if nearest_free(w, goal) is not None else goal)
        if start is None:
            path, note = None, "user not found"
        else:
            w.start = tuple(start)
            ahead = [tuple(start)] + (path[1:] if path else [])
            moved = path is not None and math.dist(path[-1], w.goal) > 0.3     # target spot moved (drone turned)
            if not path or moved or not all(w.free_seg(p, q) for p, q in zip(ahead, ahead[1:])):
                t0 = time.perf_counter()
                new, _ = R.plan(w, rng, True, time_cap=0.3)
                path = R.smooth(w, new, rng) if new else None
                ms = 1000 * (time.perf_counter() - t0)
                stats.append((ms, path is not None))
            else:
                path = ahead
        fr = draw(im, cam, w, people, user_box, path, t, ms)
        if note:
            cv2.putText(fr, note, (20, 80), 0, 1.0, (0, 0, 255), 2)
        if writer is None:
            writer = cv2.VideoWriter(str(out_dir / "rrt_video_map.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 4,
                                     (fr.shape[1], fr.shape[0]))
        writer.write(fr)
        if still is None and path and len(w.people) >= 1:
            still = fr
    writer.release()
    R.OUT.mkdir(parents=True, exist_ok=True)
    if still is not None:
        cv2.imwrite(str(R.OUT / "rrt_video_map.png"), still)
    ok_n = sum(1 for _, k in stats if k)
    ts = sorted(m for m, _ in stats)
    print(f"plans: {len(stats)}, found {ok_n}; plan time median {ts[len(ts) // 2]:.0f} ms, max {ts[-1]:.0f} ms"
          if ts else "no plans")
    print("->", out_dir / "rrt_video_map.mp4")


if __name__ == "__main__":
    main()
