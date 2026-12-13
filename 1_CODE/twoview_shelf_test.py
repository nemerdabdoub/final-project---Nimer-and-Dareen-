"""
twoview_shelf_test.py - 13.12 (Dareen): check the TWO VIEW camera switch with the REAL gimbal and the REAL picture,
WITHOUT FLYING. GROUND ONLY, MOTORS OFF. This script never takes off and never moves a stick (only drone.stop()).

SETUP: drone ON, MOTORS OFF, gimbal guard removed, on a high shelf / wardrobe (~2 m), camera side facing the room,
       phone connected, DJI Fly open in the camera view, Manual Control, PORTRAIT (normal) view.
RUN:   C:\\Users\\LOREN\\venvs\\gpu\\Scripts\\python.exe twoview_shelf_test.py        (Esc = stop; ~2-3 min)
WHAT YOU DO: stand ~1 m in front of the shelf, face it. After the voice/screen says GO:
   1. walk slowly TOWARD the shelf until you are right under it   -> it should switch DOWN (one drag, camera to -90)
   2. walk slowly AWAY from the shelf (2-3 m)                      -> it should switch FRONT (one drag, back to -60)
   3. repeat 3 times. Note: from only ~2 m high, the camera at -60 sees mostly your legs when you are far - that is
      expected here (in flight it is ~3 m); this test checks the SWITCH and the GIMBAL, not the recognition.
PASS: every switch the right way, the camera really moves (see the saved video), no switch while you stand still,
      each drag time printed (that is the real gimbal speed for the two-view design).
OUT:  3_EVIDENCE/<date>/twoview_shelf/  shelf_<time>.mp4 (picture + state) and events_<time>.txt
"""
import os
import sys
import time
from datetime import datetime

os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.environ["PATH"] = os.getcwd() + os.pathsep + os.environ.get("PATH", "")

import cv2  # noqa: E402

import gimbal  # noqa: E402
import twoview  # noqa: E402
from drone_interface import Drone  # noqa: E402

MODEL = "yolo11m.pt"
RUN_S = 150


def main():
    from ultralytics import YOLO
    out = os.path.join("..", "3_EVIDENCE", datetime.now().strftime("%Y-%m-%d"), "twoview_shelf")
    os.makedirs(out, exist_ok=True)
    stamp = datetime.now().strftime("%H%M%S")
    log = open(os.path.join(out, f"events_{stamp}.txt"), "w", encoding="utf-8")

    def ev(t, txt):
        line = f"{t:7.2f}  {txt}"
        print(line, flush=True)
        log.write(line + "\n")
        log.flush()

    model = YOLO(MODEL)
    with Drone() as d:
        d.stop()                                         # sticks released; nothing else is ever sent
        t0 = time.perf_counter()
        fr, said = None, 0.0                             # 13.12: read the phone FIRST -> layout known (portrait / full screen)
        while fr is None and time.perf_counter() - t0 < 60:  # before the first camera drag (else full screen drags at the
            fr = d.get_frame()                           # portrait spot). The video stream can take a while to start.
            if fr is None and time.perf_counter() - said > 5:
                said = time.perf_counter()
                ev(said - t0, "waiting for the phone picture ... (phone unlocked, screen ON, DJI Fly showing the live camera?)")
            time.sleep(0.05)
        if fr is None:
            ev(time.perf_counter() - t0, "NO PICTURE from the phone in 60 s - unlock the phone, open DJI Fly's camera view. Stopping.")
            return 1
        lay = os.environ.get("DJI_LAYOUT", "portrait") or "portrait"
        ev(time.perf_counter() - t0, f"layout: {lay.upper()} (camera handle at {gimbal._handle()[:2]})")
        down_only = "--down" in sys.argv                 # 13.12: YOLO from straight down only - camera fixed at -90, no switching
        start = -90 if down_only else -60
        ev(0, f"camera to {start} ...")
        g0 = time.perf_counter()
        gimbal.tilt_to(start)
        ev(time.perf_counter() - t0, f"camera at {start} (took {time.perf_counter() - g0:.1f} s)")
        tv = twoview.TwoView(start)
        tv.off = down_only
        n_frames = n_found = 0
        user_id, writer, busy_until = None, None, 0.0
        ev(time.perf_counter() - t0, "GO: stand in the DOWN view (close to the shelf front), move slowly, turn, crouch, 60 s" if down_only
           else "GO: stand ~1 m in front, then walk toward the shelf, then away")
        while time.perf_counter() - t0 < RUN_S:
            fr = d.get_frame()
            if fr is None:
                time.sleep(0.02)
                continue
            now = time.perf_counter()
            t = now - t0
            H, W = fr.shape[:2]
            res = model.track(fr, persist=True, classes=[0], conf=0.25, verbose=False, tracker="botsort.yaml")[0]
            boxes = res.boxes.xyxy.cpu().numpy().tolist() if res.boxes is not None else []
            ids = res.boxes.id.int().cpu().tolist() if (res.boxes is not None and res.boxes.id is not None) else [None] * len(boxes)
            if user_id is None and boxes:                # the user = the person nearest the picture centre, locked once
                k = min(range(len(boxes)), key=lambda j: abs((boxes[j][0] + boxes[j][2]) / 2 - W / 2) + abs((boxes[j][1] + boxes[j][3]) / 2 - H / 2))
                user_id = ids[k]
                ev(t, f"locked user id {user_id}")
            box = next((b for b, i in zip(boxes, ids) if i == user_id and i is not None), None)
            if box is None and len(boxes) == 1 and now > busy_until:   # picture jumped after a drag: one person -> same user
                box, user_id = boxes[0], ids[0]
            state = "FOLLOWING" if box is not None else "LOST"
            n_frames += 1
            n_found += bool(boxes)
            if now >= busy_until:
                want = tv.update(now, state, box, H)
                if want is not None:
                    step = tv.drag_deg(want)
                    ev(t, f"SWITCH -> {want} ({tv.why}): drag {step:+.0f} deg (user centre {((box[1] + box[3]) / 2 / H) if box else -1:.2f})")
                    g0 = time.perf_counter()
                    try:
                        d.stop()
                        gimbal.tilt_by(step, ms=1500, max_drag=420)
                        dt = time.perf_counter() - g0
                        tv.done(time.perf_counter(), want)
                        ev(time.perf_counter() - t0, f"   camera now {tv.deg:.0f} deg - drag took {dt:.1f} s")
                    except Exception as e:
                        tv.failed()
                        ev(time.perf_counter() - t0, f"   DRAG FAILED ({e}) - switch off")
                    busy_until = time.perf_counter() + 1.0     # picture ~0.5 s late after a drag
                    continue
            v = fr.copy()
            for b, i in zip(boxes, ids):
                c = (0, 255, 0) if i == user_id else (160, 160, 160)
                cv2.rectangle(v, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), c, 2)
            for y_share, c in ((twoview.LOW_EDGE, (0, 0, 255)), (twoview.HIGH_EDGE, (255, 0, 0))):
                cv2.line(v, (0, int(y_share * H)), (W, int(y_share * H)), c, 1)
            cv2.putText(v, f"{tv.view} {tv.deg:.0f} deg  {state}  switches {tv.switches}  t {t:.0f}s", (10, 30), 0, 0.8, (0, 0, 255), 2)
            if writer is None:
                writer = cv2.VideoWriter(os.path.join(out, f"shelf_{stamp}.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 10, (W, H))
            writer.write(v)
            cv2.imshow("TWO VIEW shelf test (Esc = stop) - MOTORS OFF", v)
            if cv2.waitKey(1) == 27:
                break
        ev(time.perf_counter() - t0, f"end: {tv.switches} switches; a person found in {n_found}/{n_frames} frames "
           f"({100 * n_found / max(1, n_frames):.0f} %){' - DOWN ONLY (-90)' if down_only else ''}; camera back to level")
        try:
            gimbal.tilt_by(-tv.deg)
        except Exception as e:
            ev(time.perf_counter() - t0, f"level failed ({e}) - level it by hand")
        if writer:
            writer.release()
        cv2.destroyAllWindows()
    log.close()


if __name__ == "__main__":
    sys.exit(main())
