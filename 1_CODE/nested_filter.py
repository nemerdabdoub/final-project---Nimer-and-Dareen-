"""18.12 (Dareen; Gemini review 18.12): drop a person box that lies almost completely INSIDE a bigger person box, BEFORE the
tracker sees it. From above YOLO sometimes gives a second, smaller box inside the user's box (head/torso) -> the tracker
juggles two tracks on one person -> many ID changes (17.12 at 4.5 m: 35-41). Filtering after the tracker did not help
(the tracker had already split the identity).
How: an Ultralytics callback on 'on_predict_postprocess_end', added BEFORE the first .track() call, so it runs before the
tracker's own callback. Rule: intersection / area of the SMALLER box >= IOMIN (0.85) -> drop the smaller one.
    import nested_filter; nested_filter.attach(model)      (once, before model.track)"""
import numpy as np

IOMIN = 0.85
CROWD_SEEN = 8    # 18.12 replay: one-frame stray boxes switched the guard on (173748: ID changes 0 -> 11) -> need 8 frames in a row
CROWD_HOLD = 45   # 18.12 night CROSSING GUARD: frames (~3 s at 15 FPS) the filter stays OFF after two SEPARATE people were seen.
#   A duplicate box appears on ONE person out of nowhere; a crossing starts with two people apart who then overlap. So if two
#   apart boxes were seen in the last ~3 s, a box inside another is a real person walking behind -> keep it (old behaviour).


def keep_mask(xyxy, iomin=IOMIN):
    b = np.asarray(xyxy, float).reshape(-1, 4)
    n = len(b)
    keep = np.ones(n, bool)
    area = np.maximum(1.0, (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1]))
    for i in range(n):
        for j in range(n):
            if i == j or area[j] <= area[i]:
                continue
            iw = max(0.0, min(b[i, 2], b[j, 2]) - max(b[i, 0], b[j, 0]))
            ih = max(0.0, min(b[i, 3], b[j, 3]) - max(b[i, 1], b[j, 1]))
            if iw * ih / area[i] >= iomin:
                keep[i] = False
                break
    return keep


def apart(xyxy):
    """True if at least two boxes do not touch (two separate people)"""
    b = np.asarray(xyxy, float).reshape(-1, 4)
    for i in range(len(b)):
        for j in range(i + 1, len(b)):
            if min(b[i, 2], b[j, 2]) <= max(b[i, 0], b[j, 0]) or min(b[i, 3], b[j, 3]) <= max(b[i, 1], b[j, 1]):
                return True
    return False


class Gate:
    """frame counter for the crossing guard (separate object so the self-test and replays can use it without YOLO)"""
    def __init__(self, hold=None):
        self.hold, self.left = (CROWD_HOLD if hold is None else hold), 0
        self.seen, self.need = 0, (CROWD_SEEN if hold is None else 1)

    def mask(self, xyxy):
        m = keep_mask(xyxy)
        self.seen = self.seen + 1 if (len(m) > 1 and apart(xyxy)) else 0
        if self.seen >= self.need:
            self.left = self.hold
        elif self.left > 0:
            self.left -= 1
        if self.left > 0:
            return np.ones(len(m), bool)            # people around: drop nothing
        return m


def _cb(predictor):
    g = getattr(predictor, "nested_gate", None)
    if g is None:
        g = predictor.nested_gate = Gate()
    for k, r in enumerate(predictor.results):
        if r.boxes is None or len(r.boxes) == 0:
            g.seen = 0
            if g.left > 0:
                g.left -= 1
            continue
        if len(r.boxes) >= 1:
            m = g.mask(r.boxes.xyxy.cpu().numpy())
            if not m.all():
                predictor.results[k] = r[np.flatnonzero(m)]
                predictor.nested_dropped = getattr(predictor, "nested_dropped", 0) + int((~m).sum())


def attach(model):
    if not getattr(model, "_nested_on", False):
        model.add_callback("on_predict_postprocess_end", _cb)
        model._nested_on = True
    return model


if __name__ == "__main__":
    ok = keep_mask([[0, 0, 100, 200], [20, 20, 80, 120]]).tolist() == [True, False]          # inside -> dropped
    ok &= keep_mask([[0, 0, 100, 200], [80, 0, 180, 200]]).tolist() == [True, True]           # two people side by side
    ok &= keep_mask([[0, 0, 100, 200], [50, 50, 150, 250]]).tolist() == [True, True]          # half overlap (crossing)
    g = Gate(hold=3)                                       # crossing: apart -> overlap fully -> inner box KEPT for 3 frames
    ok &= g.mask([[0, 0, 100, 200], [300, 0, 400, 200]]).all()
    ok &= g.mask([[0, 0, 100, 200], [20, 20, 80, 120]]).all()
    g2 = Gate(hold=3)                                      # one person, duplicate out of nowhere -> dropped
    ok &= g2.mask([[0, 0, 100, 200], [20, 20, 80, 120]]).tolist() == [True, False]
    print("nested_filter self-test:", "OK" if ok else "FAIL")
