"""9.12 speed check: old full-picture turban mask vs turban_mask_boxes (+ FP16), on the same real flight frames.
Checks that the user pick and the scores are IDENTICAL, then measures FPS of the whole per-frame pipeline
(YOLO11m track + mask + scores + hybrid pick), like session.py. Run in the GPU env."""
import sys, time
import cv2, numpy as np, psutil
from ultralytics import YOLO
import m05
from user_score import user_score

clip = sys.argv[1] if len(sys.argv) > 1 else "../3_EVIDENCE/m06_tracking/session_20261209_120344_raw.mp4"
top = "--top" in sys.argv
m05.TURBAN_HSV = m05.TURBAN_HSV_FLIGHT
m05.TOP_VIEW = top
b = psutil.sensors_battery()
print("laptop", b.percent, "% plugged in" if b.power_plugged else "% ON BATTERY", "| clip", clip.split("/")[-1], "| top view" if top else "")
v = cv2.VideoCapture(clip); n = int(v.get(7)); v.set(1, int(n * 0.45))
frames = [v.read()[1] for _ in range(240)][::2]
def run(new, half):
    m = YOLO("yolo11m.pt")
    for f in frames[:5]:
        m.track(f, persist=True, classes=[0], conf=m05.CONF, tracker="botsort.yaml", verbose=False, half=half)
    m = YOLO("yolo11m.pt"); out = []; tm = 0.0
    t = time.perf_counter()
    for f in frames:
        r = m.track(f, persist=True, classes=[0], conf=m05.CONF, tracker="botsort.yaml", verbose=False, half=half)[0]
        boxes = r.boxes.xyxy.cpu().numpy().astype(int).tolist()
        t1 = time.perf_counter()
        mask = m05.turban_mask_boxes(f, boxes) if new else m05.turban_mask(f)
        sc = [round(user_score(mask, bx), 4) for bx in boxes]
        pick = m05.hybrid_user(mask, boxes)
        tm += time.perf_counter() - t1
        out.append((boxes, sc, pick))
    dt = time.perf_counter() - t
    return out, len(frames) / dt, 1000 * tm / len(frames)
base, f0, c0 = run(False, False)
print(f"OLD (full mask, FP32):        {f0:5.1f} FPS   colour part {c0:5.1f} ms/frame")
for name, new, half in (("NEW mask in boxes, FP32", True, False), ("NEW mask in boxes + FP16", True, True), ("OLD mask, FP16 only", False, True)):
    res, f1, c1 = run(new, half)
    same_pick = sum(a[2] == b_[2] for a, b_ in zip(base, res)); same_all = sum(a == b_ for a, b_ in zip(base, res))
    print(f"{name:29s} {f1:5.1f} FPS   colour part {c1:5.1f} ms/frame   same pick {same_pick}/{len(frames)}   same boxes+scores+pick {same_all}/{len(frames)}")
