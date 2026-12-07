# FLIGHT DAY - the simple run (7.12). One menu: double-click `FLIGHT_DAY.bat` and type the number.

Safety as always: phone in hand, DJI Fly in Manual Control, big open space, drone battery > 40 %, Esc = hover,
`FORCE_LAND.bat` any time. Nothing new flies that was not tested on the ground or in the twin first.

## The day before / that morning (Claude does it when you say "flight day")
- Twin tests of the new switches (~1.5 h on charger) -> Claude writes the winners into `1_CODE/flight_profile_B.txt` (one line).
  Today it holds the candidates: `--gallery --kd 0.1 --smooth 0.5 --search-lost --kd-fwd 0.2`.
- Edge test (R5) on the 25.11 walk clips -> only if it passes, `--edge-extra 0.25 --predict` is added to profile B.
- Charge 3 drone batteries, laptop on charger if possible, phone charged, turban + 2-3 helpers for the crossings.

## On site - in this order (about 1 battery per block)
| block | menu | what you do | time | what we get |
|---|---|---|---|---|
| ground | **1** | pre-flight check | 1 min | phone / drone / screen OK |
| ground | **2** | ground checks, props OFF: camera tilts -16 and back (watch the scale) + pull the phone cable 3 s | 3 min | G2 tilt PASS/FAIL, G1 freeze seconds |
| battery 1 | **3** | RUN A: today's flight version, user 4 m in front, follow the voice | 6 min | baseline numbers |
| battery 2 | **4** (or **5** if G2 = PASS) | RUN B: same walk with the improvements (+ camera auto-tilt in 5) | 6 min | A vs B, same place, same walker |
| battery 3 | **6** | out-of-frame: pilot takes off by hand, user walks out of the picture left, then right | 2 min | re-find time with search |
| battery 3 | **7** | SPACE through: FROM ABOVE (climb by hand to 3.5-4 m first), DELAY TEST (x10 turns), TURN SPEED; in READY (hover) film the crossings: 3 people cross between drone and user >= 10 times | 10 min | from-above clips, delay mean +- sd, crossing clips (R3) |
| after | **8** | results table of all today's runs | 1 min | centred %, off-centre, wobble, per test |
Every run saves 2 videos automatically (with boxes + CLEAN `_raw.mp4`) and a CSV - nothing to remember.

## After the field day (say "flight day done" to Claude)
Claude fills the field note: A vs B table, G1/G2, delay x10, FPS live on battery (from the CSV fps column = R4),
tracker re-runs on the clean videos (R1), loss/recovery (`m06_loss_recovery.py`), and lists the crossing clips for CVAT (R3/R6).
Still done at the laptop, not on site: CPU-only FPS for 11n/11m (R4).
