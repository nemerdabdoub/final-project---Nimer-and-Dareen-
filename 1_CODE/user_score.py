"""
user_score.py - Project 3760: a USER SCORE (0..1) for every person box = "how much does this person look like OUR user?"

YOLO's number on a box is the DETECTION confidence ("is this a person?") - it is high for everyone, user or not.
This score answers the IDENTITY question ("is this person the user?"), like a re-identification / match score:
the user should get close to 1, everybody else close to 0.

It is built from the same two measurements the hybrid rule already uses (m05.hybrid_user):
  frac     = share of the head area (top 35% of the box) that is turban-coloured
  contrast = frac / share of turban colour just beside the head (a red wall or car behind = low contrast)
  score    = S(frac / 0.03) * S(contrast / 2),   S(r) = r^3 / (1 + r^3)
  -> at the hybrid's own thresholds (3% of the head, 2x contrast) each factor is 0.5;
     a clear turban (>= 6% and >= 4x) gives > 0.8; no turban colour gives ~0.
  A box that fills the frame (hand at the lens filter of M05) gets 0.
It is a SCORE, not a calibrated probability (that would need fitting on labelled data).
"""
import numpy as np

import m05


def _s(r):
    r3 = r ** 3
    return r3 / (1.0 + r3)


def turban_parts(mask, box):
    """(frac, side_frac) for one person box, exactly as in m05.hybrid_user; None if the hand filter rejects it."""
    H, W = mask.shape[:2]
    x1, y1, x2, y2 = [int(v) for v in box]
    if x2 - x1 > m05.MAX_USER_W * W and y2 - y1 > m05.MAX_USER_H * H:
        return None
    hy2 = y2 if m05.TOP_VIEW else y1 + max(1, int((y2 - y1) * m05.HEAD_PART))  # 8.12 top view: whole box
    head = mask[max(0, y1):hy2, max(0, x1):x2]
    if not head.size:
        return None
    frac = float((head > 0).mean())
    sw = max(4, (x2 - x1) // 2)
    side = np.concatenate([mask[max(0, y1):hy2, max(0, x1 - sw):max(0, x1)].ravel(),
                           mask[max(0, y1):hy2, min(W, x2):min(W, x2 + sw)].ravel()])
    side_frac = float((side > 0).mean()) if side.size else 0.0
    return frac, side_frac


def user_score(mask, box):
    p = turban_parts(mask, box)
    if p is None:
        return 0.0
    frac, side_frac = p
    if frac <= 0:
        return 0.0
    contrast = frac / max(side_frac, 1e-3)
    return float(_s(frac / m05.MIN_HEAD_FRACTION) * _s(contrast / m05.CONTRAST))


def user_scores(mask, boxes):
    return [user_score(mask, b) for b in boxes]


# ---- body colour (Nimer's idea, 25.11): clothes colour shades compared to the user's enrolled template ----
def body_crop(img, box):
    """the body below the head area (top 35% = head is skipped)"""
    x1, y1, x2, y2 = [int(v) for v in box]
    yb = y1 + int((y2 - y1) * m05.HEAD_PART)
    c = img[max(0, yb):max(yb + 1, y2), max(0, x1):max(x1 + 1, x2)]
    return c if c.size else None


def colour_feat(crop):
    """hue x saturation histogram (18 x 8) of the clothes, normalised"""
    import cv2
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    h = cv2.calcHist([hsv], [0, 1], None, [18, 8], [0, 180, 0, 256])
    return cv2.normalize(h, h).flatten()


def colour_similarity(template, img, box):
    """0..1: 1 = same clothes colours as the enrolled user (1 - Bhattacharyya distance)"""
    import cv2
    c = body_crop(img, box)
    if template is None or c is None:
        return 0.0
    return float(1.0 - cv2.compareHist(template, colour_feat(c), cv2.HISTCMP_BHATTACHARYYA))


# ---- APPEARANCE GALLERY (7.12, off by default): many views of the user instead of one averaged template ----
# Team A (Technion) kept ~20 saved images of the user and matched candidates against them; industry follow-me trackers keep
# a gallery of appearance views that is UPDATED ONLINE ONLY WHILE THE IDENTITY IS CERTAIN (here: the turban confirms her),
# so the gallery learns her back / side / other light without learning a stranger. Score = mean of the best 3 matches
# (one lucky view does not decide). Kept diverse: a new view almost equal to a stored one is skipped.
class Gallery:
    def __init__(self, n_max=20, add_every_s=1.0, min_turban=0.5, same=0.9, top_k=3):
        self.views, self.n_max, self.every, self.min_turban, self.same, self.k = [], n_max, add_every_s, min_turban, same, top_k
        self.t_add = None
        self.added = 0

    @staticmethod
    def _sim(a, b):
        import cv2
        return float(1.0 - cv2.compareHist(a, b, cv2.HISTCMP_BHATTACHARYYA))

    def add_feat(self, f):
        if any(self._sim(f, v) >= self.same for v in self.views):
            return False                                   # nearly the same view already stored
        self.views.append(f)
        if len(self.views) > self.n_max:
            self.views.pop(1)                              # keep the first (take-off) view, drop the oldest learned one
        self.added += 1
        return True

    def maybe_add(self, img, box, turban_score, t, others_close=False):
        """add a view of the followed user only when the turban confirms her and nobody overlaps her box"""
        if turban_score < self.min_turban or others_close or (self.t_add is not None and t - self.t_add < self.every):
            return False
        c = body_crop(img, box)
        if c is None:
            return False
        self.t_add = t
        return self.add_feat(colour_feat(c))

    def similarity(self, img, box):
        c = body_crop(img, box)
        if not self.views or c is None:
            return 0.0
        f = colour_feat(c)
        s = sorted((self._sim(f, v) for v in self.views), reverse=True)[:self.k]
        return sum(s) / len(s)
