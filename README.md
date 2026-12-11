<div align="center">

# 🛸 Project 3760 — A drone that finds you, follows you, and guides you

**A small consumer drone (DJI Neo) that recognises *one* person in a crowd, keeps them in view from above,
and (next semester) leads them to a target — using only its camera and a laptop.**

👩‍💻 Dareen Jubran · 👨‍💻 Nimer Dabdoub — 🎓 Tel Aviv University, B.Sc. final project 2026–27 · 🧑‍🏫 Mentor: Dr. Gabi Davidov

`Python` · `OpenCV` · `YOLO11 (Ultralytics)` · `BoT-SORT` · `scrcpy + ADB` · `PyTorch (CUDA)`

</div>

> 📍 **Status:** user detection ✅ · user tracking ✅ (level) · tracking **from above** 🔄 in flight testing ·
> guidance to a target ⏳ semester B.  Every number below is **measured** unless marked *estimated*.

---

## 🎯 The idea in one picture

```mermaid
flowchart LR
    A[📷 DJI Neo camera] -->|video| B[📱 Phone: DJI Fly]
    B -->|screen mirror - scrcpy| C[💻 Laptop]
    C --> D[🔍 YOLO11m: find people]
    D --> E[🧣 Turban + clothes: which one is the user?]
    E --> F[🔗 BoT-SORT + sticky ID: keep the same user]
    F --> G[🎮 Controller: turn / slide / forward-back]
    G -->|virtual joysticks, multi-touch| B
    F --> H[🛡️ Safety: FOLLOWING / UNSURE / LOST]
    H --> G
```

🕹️ The drone has **no API** for our use: we drive the DJI Fly app's on-screen joysticks from the laptop
(two fingers held down at once, moved continuously = proportional control, both sticks together).

---

## 📊 Results so far (measured)

| What | Result | Data |
|---|---|---|
| 🔍 **Detector choice** (12 detectors: YOLO, RT-DETR, RF-DETR) | YOLO11m: 89.6 % frames correct, 1 wrong pick / 164, **0 false alarms**, ~45 FPS on GPU | 403 hand-labelled frames |
| 🧣 **Which person is the user** (turban + clothes score) | AUC **0.978** (turban alone 0.914) | hand labels, strangers in view |
| 👀 **Identity depends on the view** | clothes learned at eye level: AUC 0.99 at level → **0.10 from above**; learned from above: 0.99 | 80–87 user boxes per view |
| 🔗 **Tracking fix** (re-lock by position) | indoor following 29 % → **73 %**, 0 strangers followed | digital twin, recorded flights |
| 🦅 **From above — turban backup when YOLO is blind** | user found 58.4 % → **73.8 %**, 0 wrong | 493 frames with the user |
| 🚫 **Never steering to a stranger** (hand check) | **388 / 388** right person (95 % range: 0–1.0 % wrong) | every backup pick, checked by eye |
| ⚡ **Live speed on laptop battery** | YOLO11m ~12–19 FPS | flights 9–10.12 |
| ⏱️ **Loop delay** (command → picture moves) | 0.5–0.9 s *(3 pulses — 10-pulse re-test planned)* | flight 10.12 |

<sub>⚠️ Wrong person = the worst failure, so it is reported separately and must stay at 0.</sub>

---

## 🧠 Engineering decisions (and why)

- 🎯 **YOLO finds people, a colour marker picks the user.** A plain detector cannot tell *who* is who; a red turban
  makes identity cheap and robust. From straight above YOLO often sees no person at all — then the turban
  alone steers, but **only near where the user is predicted to be** and never if two candidates are equally close.
- 👀 **One appearance model per camera view.** Clothes look completely different from above (shoulders, not a shirt),
  so the clothes check is switched off when the camera looks down — measured, not assumed.
- 🧪 **A digital twin before every flight.** Recorded flights are replayed through the real code with a simulated drone
  (validated: 50 % vs 55 % in the real flight), so ideas are tested on the ground first.
- 🔁 **Closed loop, every frame.** Pre-timed "blind" moves do not repeat (the drone speeds up and brakes differently
  each time); our controller corrects from the picture every frame.
- 🔒 **Locked test set.** The same 5 tests from above, the same way, every field day, with pass numbers fixed *before* flying.

## 🛡️ Safety (each rule comes from a real flight or a measured case)

- 🚦 States **FOLLOWING / UNSURE / LOST** — the drone moves only when it is sure it sees the user.
- ✂️ **Cut-off guard:** if the user's box touches the top/bottom edge (legs out of the picture), never fly forward —
  found in our logs: the box looks short, so "far" was believed while the user was close.
- 🚨 People-close alarm (~1 m), frozen-video stop, no take-off below 30 % battery, automatic landing at 15 %, automatic landing, `force_land` at any moment,
  pilot always holds the phone (DJI Fly manual control).

---

## 🚀 Run it

1. 🐍 Python 3 + `pip install opencv-python numpy ultralytics` (GPU optional: PyTorch with CUDA).
2. 📦 Copy the lab's control files from [Penkov-D/DJI-Neo-to-PC](https://github.com/Penkov-D/DJI-Neo-to-PC) into `1_CODE/`
   (`DJIneo.py`, `scrcpy.py`, the scrcpy server `.jar`, `adb.exe` + `.dll` — third-party, not committed).
3. 🔌 Phone connected by USB, DJI Fly open. `settings.txt` = the screen map of our phone (Samsung S10).
4. 🛫 Flight day: `FIELD_TODAY.bat` → menu → `1_CODE/session.py` (checks, take-off, test steps, voice cues, landing, logs).
5. 🧪 Offline: `python 1_CODE/twin.py` (digital twin on a recorded flight), `python 1_CODE/test_control_signs.py` (50 sign checks).

## 🗂️ Repository map

| Folder | What is inside |
|---|---|
| 💻 `1_CODE/` | all our code — key files below |
| 📝 `2_MILESTONES/` | one note per milestone / field day: what was flown, results, decisions |
| 📄 `4_DOCUMENTS/` | plans and reports |
| 🏷️ `M05_data/` | hand labels, frames and result tables (small files only) |

| Key file | Role |
|---|---|
| 🚪 `drone_interface.py` | the only door to the drone: take-off, land, sticks, video, battery from the screen |
| 🛫 `session.py` | a whole flight session: checks → take-off → tests → landing, logs + videos |
| 🔍 `m05.py` | detection + turban colour (incl. the from-above backup) |
| 🔗 `m06_follow.py` | tracking, sticky ID, safety states, controller (incl. cut-off guard) |
| 🧪 `twin.py`, `sim_drone.py` | digital twin / simulator |
| 📏 `track_metrics.py`, `review_tool.py`, `label_tool.py` | measuring results and checking them by hand |
| 📐 `calibrate_camera.py`, `control_compare.py` | camera calibration through our video chain; stick-control repeatability |

## 🗺️ Roadmap

- [x] ✅ Drone controlled from code · user detection · user tracking at eye level
- [ ] 🦅 From above: locked test set flown (stand, steps, 60 s walk, out-and-back, crossing)
- [ ] 📐 Measured camera calibration and loop delay (10 pulses)
- [ ] 🧭 Semester B: guide the user to a target

<!-- AUTO-STATUS: this block is meant to be refreshed from the results files before a push (not automated yet). -->

<div align="center"><sub>Made with ☕ and 🛸 · Tel Aviv University · Project 3760 · 2026–27</sub></div>
