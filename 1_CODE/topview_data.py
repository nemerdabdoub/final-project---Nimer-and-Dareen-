"""topview_data.py - 9.12: data for teaching YOLO people seen STRAIGHT FROM ABOVE (YOLO gives a clear top view 0.02-0.22).
Frames come from the from-above flights of 9.12 (camera at -90, test running), 1 frame every 1.5 s. Each frame gets
SUGGESTED person boxes (YOLO11m from conf 0.05; if YOLO has nothing but the red turban patch is there, a box around the
patch x2.2) for Dareen to correct. Split BY FLIGHT (never the same flight in train and test).
  python topview_data.py extract      -> 3_EVIDENCE/topview_train/{images,labels_suggested}/ + split.csv (laptop only)
Labelling rule: box EVERY person (head + shoulders + whatever body is visible), class 0 = person; nothing on red objects."""
import csv, sys
from pathlib import Path
import cv2
import m05

REPO = Path(__file__).resolve().parent.parent
EV = REPO / "3_EVIDENCE" / "m06_tracking"
OUT = REPO / "3_EVIDENCE" / "topview_train"
FLIGHTS = {  # session -> (who, split)   split by flight: 2 test flights (one each), 1 val, rest train
    "102721": ("Dareen", "train"), "120344": ("Dareen", "train"), "121651": ("Dareen", "train"),
    "133843": ("Dareen", "train"), "135640": ("Dareen", "test"), "151846": ("Dareen", "val"),
    "152231": ("Dareen", "train"), "161852": ("Nimer", "train"), "162613": ("Nimer", "train"),
    "162814": ("Nimer", "val"), "163105": ("Nimer", "test"), "164524": ("Nimer", "train")}
STEP_S = 1.5


def extract():
    from ultralytics import YOLO
    m = YOLO(str(Path(__file__).resolve().parent / "yolo11m.pt"))
    (OUT / "images").mkdir(parents=True, exist_ok=True)
    (OUT / "labels_suggested").mkdir(parents=True, exist_ok=True)
    split_rows = []
    for s, (who, split) in FLIGHTS.items():
        rows = [x for x in csv.DictReader(open(EV / f"session_20261209_{s}.csv"))
                if x["state"] and x["running"] == "1" and "ABOVE" in x["step"]]
        if not rows:
            continue
        v = cv2.VideoCapture(str(EV / f"session_20261209_{s}_raw.mp4"))
        t, t_end, n = float(rows[0]["time_s"]), float(rows[-1]["time_s"]), 0
        while t <= t_end:
            v.set(cv2.CAP_PROP_POS_FRAMES, int(t * 25))
            ok, f = v.read()
            if not ok:
                break
            H, W = f.shape[:2]
            r = m.predict(f, classes=[0], conf=0.05, verbose=False)[0]
            boxes = [list(map(float, b)) for b in r.boxes.xyxy.cpu().numpy()]
            src = "yolo"
            if not boxes:
                bl = m05.turban_blob(f)
                if bl is not None:
                    cx, cy, bw, bh = (bl[0] + bl[2]) / 2, (bl[1] + bl[3]) / 2, (bl[2] - bl[0]) * 2.2, (bl[3] - bl[1]) * 2.2
                    boxes, src = [[max(0, cx - bw / 2), max(0, cy - bh / 2), min(W, cx + bw / 2), min(H, cy + bh / 2)]], "turban"
                else:
                    src = "none"
            name = f"top_{s}_{int(t * 10):05d}"
            cv2.imwrite(str(OUT / "images" / f"{name}.jpg"), f, [cv2.IMWRITE_JPEG_QUALITY, 92])
            with open(OUT / "labels_suggested" / f"{name}.txt", "w") as fh:
                for x1, y1, x2, y2 in boxes:
                    fh.write(f"0 {(x1 + x2) / 2 / W:.6f} {(y1 + y2) / 2 / H:.6f} {(x2 - x1) / W:.6f} {(y2 - y1) / H:.6f}\n")
            split_rows.append([name, s, who, split, src, len(boxes)])
            t += STEP_S
            n += 1
        print(f"{s} {who:6s} {split:5s} {n} frames", flush=True)
    with open(OUT / "split.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "flight", "who", "split", "suggested_by", "n_boxes"])
        w.writerows(split_rows)
    print(f"total {len(split_rows)} frames -> {OUT}")


if __name__ == "__main__":
    {"extract": extract}[sys.argv[1] if len(sys.argv) > 1 else "extract"]()
