"""20.12 M07: the ONE place where a camera picture + the tracker's answer become a mission.py observation.
Used by BOTH the live flight (session.py --mission log|live) and the offline replay (mission_replay.py), so what was
replayed on a real flight is exactly what flies. Nothing here sends sticks.

Per picture:  marker pose (height + tilt, median of the last 5 pairs) -> feet of the user + marker on the floor (metres)
              -> MARKER frame when both are in the picture, else DRONE frame (presence only, never for a path)
              frozen picture = this frame is (almost) identical to the previous one -> frame_age grows.
    python mission_glue.py     (self-test: synthetic picture, user + marker -> marker frame; frozen picture; no marker)"""
import math

import numpy as np

import aruco_target as AT
import guide as G
import mission as M

DEFAULT_H, DEFAULT_TILT = 3.5, 60.0      # used until the first marker reading (same as the replay on 130829)
FREEZE_DIFF = 0.5                        # mean grey difference (160x90) below this = the picture did not change


class MissionRunner:
    def __init__(self, obstacles=()):
        self.m = M.Mission(obstacles)
        self.poses = []
        self.prev = None
        self.t_new = None
        self.n_frames = self.n_marker = 0
        self.rows = []                   # one row per tick: the whole mission can be replayed and scored later

    def update(self, fr, box, t, tracker_following, authorized=True, abort=False):
        """fr = BGR picture, box = user box [x1,y1,x2,y2] or None, tracker_following = tracker state == FOLLOWING
        (identity confirmed THIS tick). Returns (Decision, info)."""
        import cv2
        H, W = fr.shape[:2]
        small = cv2.resize(fr, (160, 90)).astype(np.int16)
        if self.prev is None or np.abs(small - self.prev).mean() > FREEZE_DIFF:
            self.t_new = t
        self.prev = small
        tg = AT.find_target(fr)
        if tg is not None:
            p = AT.pose(tg, W, H)
            if p and 0.3 < p["height"] < 10:
                self.poses = (self.poses + [(p["height"], p["tilt"])])[-5:]
        h, tilt = sorted(self.poses, key=lambda q: q[1])[len(self.poses) // 2] if self.poses else (DEFAULT_H, DEFAULT_TILT)
        use_box = box if (tracker_following and box is not None) else None
        feet = G.to_ground((use_box[0] + use_box[2]) / 2, use_box[3], W, H, h, tilt) if use_box else None
        mk = G.to_ground(float(tg["centre"][0]), float(tg["centre"][1]), W, H, h, tilt) if tg is not None else None
        self.n_frames += 1
        self.n_marker += mk is not None
        if feet and mk:
            u, tgt, frame = (feet[0] - mk[0], feet[1] - mk[1]), (0.0, 0.0), "marker"      # MARKER frame: does not move with the drone
        else:
            u, tgt, frame = feet, None, "drone"
        o = M.Obs(t, frame_age=t - self.t_new, user_xy=u, user_ok=feet is not None, target_xy=tgt,
                  frame=frame, authorized=authorized, abort=abort)
        d = self.m.step(o)
        dist = None if not (feet and mk) else round(math.hypot(*u), 2)
        info = dict(h=round(h, 2), tilt=round(tilt, 1), marker=mk is not None, frame=frame, dist=dist, age=round(o.frame_age, 2))
        self.rows.append((round(t, 2), d.state, int(d.follow), d.reason, d.say or "", None if u is None else (round(u[0], 2), round(u[1], 2)),
                          frame, dist, info["h"], info["tilt"]))
        return d, info

    HEADER = ["time_s", "mission_state", "follow_allowed", "reason", "said", "user_xy_m", "frame", "user_marker_dist_m", "h_m", "tilt_deg"]


def _selftest():
    ok = True
    W, H = 1080, 608
    img = AT.render(3.0, 45, 3.0, 0.0, w=W, h=H, noise=0)
    fx, fy = G.to_pixel(-1.0, 3.0, W, H, 3.0, 45)                      # user 1 m left of the marker
    box = [fx - 30, fy - 200, fx + 30, fy]
    r = MissionRunner()
    for i in range(40):                                                # a changing picture (brightness steps) so it is not "frozen"
        pic = np.clip(img.astype(np.int16) + (i % 3) * 6, 0, 255).astype(np.uint8)
        d, info = r.update(pic, box, i * 0.1, True)
    print("  user + marker:", d.state, info, d.say)
    ok &= info["frame"] == "marker" and info["marker"] and abs(info["dist"] - 1.0) < 0.15 and d.state in (M.PLAN, M.GUIDE)
    d2, info2 = r.update(pic, box, 4.1, True)                         # same picture again -> frozen
    d3, info3 = r.update(pic, box, 5.5, True)
    print("  frozen picture:", d3.state, d3.reason, info3["age"])
    ok &= info3["age"] > M.FRESH_S and d3.state == M.PAUSED
    r2 = MissionRunner()
    blank = np.zeros((H, W, 3), np.uint8)
    for i in range(30):
        b = np.clip(blank.astype(np.int16) + (i % 3) * 6, 0, 255).astype(np.uint8)
        d4, info4 = r2.update(b, box, i * 0.1, True)
    print("  no marker:", d4.state, info4["frame"], d4.reason)
    ok &= info4["frame"] == "drone" and d4.state in (M.FOLLOW, M.EXPLORE, M.ACQUIRE) and not info4["marker"]
    r3 = MissionRunner()
    for i in range(10):
        p = np.clip(img.astype(np.int16) + (i % 3) * 6, 0, 255).astype(np.uint8)
        d5, _ = r3.update(p, box, i * 0.1, False)                      # tracker NOT following: user never confirmed
    print("  tracker not following:", d5.state, d5.reason)
    ok &= d5.state == M.ACQUIRE and not d5.follow
    print("mission_glue self-test:", "OK" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    import sys
    sys.exit(0 if _selftest() else 1)
