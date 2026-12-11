"""
topview_turban_first.py - 11.12 (Dareen: "turban first from above, but look for strangers first").
Two checks of m05.turban_first() (steer on the turban patch when YOLO is blind, only if: ONE patch, near the last
position, same size):

 A. ON HER LABELS (3_EVIDENCE/topview_train, 606 frames, 1.5 s apart, in flight order):
    YOLO11m hybrid first; if it picks nobody -> gated turban patch. Right = overlaps her box (IoU >= 0.1 for the small
    patch vs the body box, or patch centre inside her box). Compared with: YOLO alone, and the UNGATED patch (old idea).
 B. STRANGERS (19 real from-above flights 9.12 + 10.12, every 0.5 s): frames where YOLO sees 2+ people or the gated patch
    fires with NO YOLO person -> where does the patch land? Saves a picture sheet to look at by eye
    (turban_first_strangers.jpg: blue = YOLO people, red = gated patch, yellow = other turban-sized patches).
Use (GPU env, ~6-8 min):  python topview_turban_first.py
Writes M05_data/results/ladder/turban_first.md
"""
import csv
from pathlib import Path

import cv2
import numpy as np

import m05
from topview_eval import read_gt
from yolo_compare_above import above_times

ROOT = Path(__file__).resolve().parent.parent
TV = ROOT / "3_EVIDENCE" / "topview_train"
TRK = ROOT / "3_EVIDENCE" / "m06_tracking"
OUT = ROOT / "M05_data" / "results" / "ladder"


def centre(b, W, H):
    return (b[0] + b[2]) / 2 / W, (b[1] + b[3]) / 2 / H


def turban_area_in(bgr, box):
    """area fraction of the biggest turban-sized patch whose centre is inside box (None if none)"""
    for b, a in m05.turban_blobs(bgr):
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        if box[0] <= cx <= box[2] and box[1] <= cy <= box[3]:
            return a
    return None


def hit(pick, g):
    if pick is None:
        return False
    cx, cy = (pick[0] + pick[2]) / 2, (pick[1] + pick[3]) / 2
    return m05.iou(pick, g) >= 0.1 or (g[0] <= cx <= g[2] and g[1] <= cy <= g[3])


def part_a(model, lines):
    items = sorted((TV / "labels").glob("*.txt"))           # names top_<flight>_<t*10> -> flight order by name
    r = {k: dict(right=0, wrong=0, miss=0, false=0) for k in ("yolo", "ungated", "gated")}
    reasons, n_user, last, flight = {}, 0, None, None
    for p in items:
        im = cv2.imread(str(TV / "images" / (p.stem + ".jpg")))
        if im is None:
            continue
        _, fl, ts = p.stem.split("_")
        t = int(ts) / 10
        if fl != flight:
            flight, last = fl, None                         # new flight: nothing known yet
        H, W = im.shape[:2]
        gt = read_gt(p, W, H)
        people = m05.people_of(model, im)
        y = m05.hybrid_user(m05.turban_mask(im), people) if people else None
        picks = {"yolo": y, "ungated": y if y is not None else m05.turban_blob(im)}
        if y is not None:
            cx, cy = centre(y, W, H)
            last = m05.tf_update(last, cx, cy, t, turban_area_in(im, y))
            picks["gated"] = y
        else:
            g, why = m05.turban_first(im, last, t)
            reasons[why] = reasons.get(why, 0) + 1
            picks["gated"] = g
            if g is not None:                               # the patch itself becomes the new last position
                cx, cy = centre(g, W, H)
                last = m05.tf_update(last, cx, cy, t)
        if gt:
            n_user += 1
        for k, pk in picks.items():
            if gt:
                if any(hit(pk, g) for g in gt):
                    r[k]["right"] += 1
                elif pk is not None:
                    r[k]["wrong"] += 1
                else:
                    r[k]["miss"] += 1
            elif pk is not None:
                r[k]["false"] += 1
    lines += ["## A. On Dareen's labels (606 top-view frames of 9.12, 1.5 s apart)", "",
              f"{n_user} frames with a person, {len(items) - n_user} empty. YOLO11m hybrid first in all rows.", "",
              "| backup when YOLO picks nobody | right | wrong | missed | false pick (empty frame) | right % |",
              "|---|---|---|---|---|---|"]
    names = {"yolo": "none (YOLO alone, today)", "ungated": "turban patch, NO gates (any time)",
             "gated": "**turban first, gated** (one patch, near, same size)"}
    for k in ("yolo", "ungated", "gated"):
        x = r[k]
        lines.append(f"| {names[k]} | {x['right']} | {x['wrong']} | {x['miss']} | {x['false']} | "
                     f"**{100 * x['right'] / max(1, n_user):.1f} %** |")
    lines += ["", "Why the gated patch said no (frames where YOLO picked nobody): "
              + ", ".join(f"{k} {v}" for k, v in sorted(reasons.items(), key=lambda kv: -kv[1])), ""]
    print("\n".join(lines[-8:]), flush=True)


def part_b(model, lines):
    frames = 0
    multi = dict(n=0, patch_on_none=0, patch_on_one=0, two_patches=0)
    blind_fire = 0
    sheet = []
    for c in sorted(TRK.glob("session_20261209_*.csv")) + sorted(TRK.glob("session_20261210_*.csv")):
        if "SIM" in c.name or not (TRK / f"{c.stem}_raw.mp4").exists():
            continue
        ts = above_times(c)
        if len(ts) < 20:
            continue
        cap = cv2.VideoCapture(str(TRK / f"{c.stem}_raw.mp4"))
        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        nfr = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        last, shown = None, 0
        for t in ts:
            k = int(t * fps)
            if k >= nfr:
                break
            cap.set(cv2.CAP_PROP_POS_FRAMES, k)
            ok, im = cap.read()
            if not ok:
                break
            frames += 1
            H, W = im.shape[:2]
            people = m05.people_of(model, im)
            y = m05.hybrid_user(m05.turban_mask(im), people) if people else None
            if y is not None:
                cx, cy = centre(y, W, H)
                last = m05.tf_update(last, cx, cy, t, turban_area_in(im, y))
                g, why = None, "yolo"
            else:
                g, why = m05.turban_first(im, last, t)
                if g is not None:
                    cx, cy = centre(g, W, H)
                    last = m05.tf_update(last, cx, cy, t)
            blobs = m05.turban_blobs(im)
            show = None
            if len(people) >= 2:
                multi["n"] += 1
                multi["two_patches"] += len(blobs) >= 2
                if g is not None:
                    inside = sum(1 for b in people if hit(g, b))
                    multi["patch_on_none" if inside == 0 else "patch_on_one"] += 1
                show = f"{len(people)} PEOPLE"
            elif g is not None and not people:
                blind_fire += 1
                if blind_fire % 6 == 1:
                    show = "PATCH, YOLO BLIND"
            if show and len(sheet) < 40 and shown < 3 and (not sheet or t - getattr(part_b, 'lt', -9) > 3):
                shown += 1
                part_b.lt = t
                v = im.copy()
                for b in people:
                    cv2.rectangle(v, tuple(int(x) for x in b[:2]), tuple(int(x) for x in b[2:]), (255, 160, 0), 3)
                for b, _ in blobs:
                    cv2.rectangle(v, tuple(int(x) for x in b[:2]), tuple(int(x) for x in b[2:]), (0, 230, 255), 3)
                if g is not None:
                    cv2.rectangle(v, tuple(int(x) for x in g[:2]), tuple(int(x) for x in g[2:]), (0, 0, 255), 5)
                v = cv2.resize(v, (384, 216))
                cv2.putText(v, f"{show} ({why})", (6, 24), 0, 0.6, (0, 0, 255), 2)
                cv2.putText(v, f"{c.stem[8:]} t={t:.1f}", (6, 208), 0, 0.5, (255, 255, 255), 1)
                sheet.append(v)
    lines += ["## B. Strangers from above (19 real flights 9.12 + 10.12, every 0.5 s)", "",
              f"{frames} frames. YOLO saw 2+ people in **{multi['n']}** of them; two turban-sized patches in "
              f"{multi['two_patches']} of those.",
              f"In the 2+ people frames the gated patch fired {multi['patch_on_one'] + multi['patch_on_none']} times "
              f"(only possible when the hybrid picked nobody): on a YOLO person {multi['patch_on_one']}, on no YOLO person "
              f"{multi['patch_on_none']}.",
              f"Gated patch fired with YOLO fully blind: {blind_fire} frames (every 6th on the sheet).", "",
              "Sheet `turban_first_strangers.jpg`: blue = YOLO people, yellow = turban-sized patches, red = gated patch. "
              "**Check by eye whether red is ever on a stranger or a thing.**"]
    print("\n".join(lines[-6:]), flush=True)
    if sheet:
        while len(sheet) % 4:
            sheet.append(np.zeros_like(sheet[0]))
        cv2.imwrite(str(OUT / "turban_first_strangers.jpg"),
                    np.vstack([np.hstack(sheet[k:k + 4]) for k in range(0, len(sheet), 4)]))


def main():
    m05.TURBAN_HSV, m05.TOP_VIEW = m05.TURBAN_HSV_FLIGHT, True
    model = m05.load_model("yolo11m.pt")
    lines = ["# Turban first from above - gated (11.12)", "",
             "Rule `m05.turban_first()`: when YOLO picks nobody, steer on the turban patch only if it is the ONLY "
             "turban-sized patch, within 0.15 + 0.25/s of the picture width from the last position (max 0.4), "
             "and x1/3..x3 the size of the last turban. Flight colour range, YOLO11m.", ""]
    part_a(model, lines)
    part_b(model, lines)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "turban_first.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
