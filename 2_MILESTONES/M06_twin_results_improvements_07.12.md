# Twin results 7.12 evening: PD, smoothing, prediction, search, gallery, edge turn, turban light, weighted mix

All numbers are **measured in the digital twin** (`twin.py`, YOLO11m, BoT-SORT, wider turban hue `indoor8`, clothes learning on)
on recorded videos, or on the 403 hand-labelled frames. Runs on Dareen's laptop (RTX 5050), on charger.
Raw CSVs: `3_EVIDENCE/twin/b712_*.csv` (laptop only). **Not flown yet** - flight A vs B decides.

Clips: indoor = 25.11 auto run `session_20261125_184201` (2300 frames, lobby lamps); outdoor tuning = 22.11 session 1
(hand labels, other people around); outdoor hold-out = 22.11 session 2 (hand labels; user in view only 9 % -> weak clip);
walk = 25.11 60 s walk; follow = 25.11 162446.

**Limit of the twin (important):** the video is recorded, so when the user leaves the filmed picture no virtual turn can bring
him back. The twin shows whether a fix is SAFE and whether turning gets SMOOTHER; it cannot show the full "keep him in view"
gain. That is measured only in flight (run A vs run B, out-of-view time).

## 1. All fixes together (kd 0.1 + smooth 0.5 + search + gallery + prediction)

| clip | FOLLOWING % off -> on | turn flips / min | wrong person |
|---|---|---|---|
| indoor | 73.0 -> 74.2 | 11.1 -> 8.5 (-23 %) | no change |
| outdoor session 1 | 22.3 -> 22.4 | 4.2 -> 3.8 | 1 -> 1 |

On minus one (indoor): without gallery 72.9 (gallery gives the +1.3); without prediction flips 10.4 (prediction = the flip cut).

## 2. Each fix

| fix | result | profile B |
|---|---|---|
| prediction `--predict` | flips -23 % indoor, walk +1.4 pts | **ON** |
| PD `--kd 0.1` | flips 11.1 -> 9.8 indoor, walk +1.3 pts | **ON** |
| gallery `--gallery` | indoor +1.3 pts, 0 harm, hold-out unchanged | **ON** |
| smoothing `--smooth 0.5` | no gain, walk flips 1.7 -> 2.5 | **OFF (removed)** |
| search `--search-lost` | twin: autorun +0, walk +1.2; session 1 right-when-in-view 82 -> 78 % (small, 41 frames) | **ON, flight-only check** (watch it never turns to a stranger) |
| edge turn `--edge-extra` 0.15/0.25 | no effect on walk / 162446 | OFF (flight R5 decides) |

## 3. Turban under lamps: image processing vs wider hue (Dareen + Nimer's idea)

403 hand-labelled frames (`1_CODE/turban_light_test.py`, `M05_data/results/turban_light_07.12/summary.md`):

| way | AUC | users >= 0.5 | others >= 0.5 |
|---|---|---|---|
| old range | 0.964 | 85.4 % | 4 / 228 |
| wider hue (flight) | 0.964 | 83.1 % | 7 / 228 |
| white balance + old | 0.971 | 82.3 % | 6 / 228 |
| white balance + wider | 0.973 | 82.3 % | 7 / 228 |
| contrast boost (CLAHE) | 0.944 | 68.5 % | 6 / 228 |
| colour learned at take-off | 0.898 | 59.2 % | 20 / 228 |

Indoor twin (whole auto run): old 44.4 %, old + white balance **34.6 %**, wider hue **73.0 %**, wider + white balance 70.7 %,
indoor10 75.0 %. On the screenshot frame (2:01) the turban is hue 12-13: old range 0.00, wider hue 0.42-0.72, white balance 0.00.
**Decision: white balance, contrast and learned colour rejected; wider hue stays.** Likely reason (not measured): bright lamp on
red cloth saturates the red channel, the colour slides to orange - not a tint white balance can remove; the orange walls also
pull gray-world the wrong way. Cost of the wider hue outdoors: 7 instead of 4 other people above 0.5 (of 228).

## 4. Weighted mix: user score = w x turban + (1 - w) x clothes (Gabi: the number should mean "match to the user")

| w (turban weight) | indoor FOLLOWING | session 1 right / wrong / missed | session 1 right % in view |
|---|---|---|---|
| **0.5 (until now)** | 73.0 | 32 / 1 / 8 | **78.0** |
| 0.4 | 73.0 | 31 / 2 / 8 | 75.6 |
| 0.3 | 73.8 | 30 / 2 / 12 | 68.2 |
| 0.2 | 73.7 | 29 / **4** / 11 | 65.9 |
| 0.5 + gallery | 74.3 | 32 / 1 / 8 | 78.0 |
| 0.3 + gallery | 74.9 | 29 / 2 / 10 | 70.7 |

Hold-out session 2: identical for all (6 right, 0 wrong). **Decision: keep w = 0.5.** Less turban weight gains < 1 point indoors
but doubles to quadruples the wrong-person frames when other people are around. Note: the flight program already learns the
clothes at take-off (auto "this is me"), so the number on every box in runs A and B is already the 50/50 mix, not turban only.
The 0.00 on the 25.11 screen was the turban-only score of that older run.

## 5. Flight profile B (`1_CODE/flight_profile_B.txt`)

`--gallery --kd 0.1 --predict --search-lost --kd-fwd 0.2` (smoothing removed, prediction added; distance PD stays a flight-only
candidate). Run A = today's defaults. Pass in flight: B less out-of-view time and fewer flips than A, 0 wrong-person frames.
