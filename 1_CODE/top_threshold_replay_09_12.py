"""9.12: replay a real from-above flight through YOLO11m TRACK mode: old (conf 0.25, botsort.yaml) vs new
(conf 0.10, botsort_top.yaml). Counts frames where the hybrid picks a user (turban in the whole box, TOP_VIEW)."""
import sys, csv, cv2
from ultralytics import YOLO
import m05
m05.TURBAN_HSV = m05.TURBAN_HSV_FLIGHT; m05.TOP_VIEW = True
sess = sys.argv[1]
base = f"../3_EVIDENCE/m06_tracking/{sess}"
r = [x for x in csv.DictReader(open(base + ".csv")) if x['step'] in ('STAND ABOVE', 'STEP ABOVE') and x['time_s'] and x['state']]
t0, t1 = float(r[0]['time_s']) + 20, float(r[-1]['time_s'])     # from ~camera down to the end of the step
v = cv2.VideoCapture(base + "_raw.mp4"); fps = v.get(5); v.set(0, t0 * 1000)
frames = []
while v.get(0) / 1000 < t1:
    ok, f = v.read()
    if not ok: break
    frames.append(f)
frames = frames[::2]
print(sess, f"{t0:.0f}-{t1:.0f} s, {len(frames)} frames")
for name, conf, trk in (("OLD 0.25 botsort", 0.25, "botsort.yaml"), ("NEW 0.10 botsort_top", 0.10, "botsort_top.yaml")):
    m = YOLO("yolo11m.pt"); box = pick = 0; ids = set()
    for f in frames:
        res = m.track(f, persist=True, classes=[0], conf=conf, tracker=trk, verbose=False)[0]
        b = res.boxes.xyxy.cpu().numpy().astype(int).tolist()
        if res.boxes.id is not None: ids |= set(res.boxes.id.int().tolist())
        box += bool(b)
        mask = m05.turban_mask_boxes(f, b)
        pick += m05.hybrid_user(mask, b) is not None
    n = len(frames)
    print(f"  {name:22s} person tracked {100*box/n:5.1f} %   user picked {100*pick/n:5.1f} %   track ids used {len(ids)}")
