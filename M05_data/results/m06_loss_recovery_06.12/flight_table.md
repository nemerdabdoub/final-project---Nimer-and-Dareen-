# Tracking losses + recovery in REAL flights (25.11), from the flight logs — 6.12
Script: `1_CODE/m06_loss_recovery.py --bridge 0.5` (gaps < 0.5 s = box flicker, bridged for "longest unbroken").
"user known" = a user box is held (NOT proof it is the right person). Auto run = `session_20261125_184201.csv`, split per test (running = 1).
YOLO11n, max yaw 0.2, no clothes learning (both added later).

| run (25.11) | dur s | user known | first find s | losses | not recovered | recovery median / max s | longest unbroken s |
|---|---|---|---|---|---|---|---|
| table test indoor, drone in hand (A6b try 2) | 44.7 | 99.9 % | 3.5 | 0 | 0 | – | 41.2 |
| flight, yaw only, run 1 (16:24) | 29.8 | 76.9 % | 4.7 | 1 | 1 | – | 19.9 |
| flight, yaw only, run 3 (16:33) | 29.8 | 94.8 % | 5.7 | 1 | 0 | 0.5 / 0.5 | 24.1 |
| flight, distance + yaw (16:34) | 19.8 | 63.9 % | 10.0 | 1 | 0 | 0.2 / 0.2 | 9.9 |
| flight, distance + yaw (16:40) | 10.0 | 51.7 % | 7.1 | 1 | 0 | 0.2 / 0.2 | 2.9 |
| auto run, TURN test | 40.0 | 34.4 % | 15.9 | 2 | 0 | 4.9 / 9.4 | 8.5 |
| **auto run, FOLLOW test** | 60.0 | **58.2 %** | 0.7 | 1 | 0 | **23.4** | **24.9** |
| auto run, SIDE test | 40.0 | 32.6 % | 5.3 | 3 | 1 | 0.3 / 0.4 | 14.4 |

**Reading.** Short losses recover fast (0.2–0.5 s), but one loss in the FOLLOW test lasted 23 s. **Corrected 6.12 after checking the video (`auto_follow_every5s.jpg`):** the user did NOT leave the picture - he stood centred in front of the drone, turban on, but the turban score was 0.00 under the indoor lamps and his track ID had changed (24 -> new), so nothing re-confirmed him -> LOST, hover. **Cause = recognition, not turning** (= the twin's finding). Longest unbroken = 25 s < 60 s
pass line → **60 s continuous not met yet**. Fix that targets this: clothes learning after take-off (+ YOLO11m) - coded, to be flown. 11 other logs show 0 % (drone still on the ground / DJI Fly not on camera view / dry runs, see
field-day lessons 1–2) and are excluded; raw table of all 24 logs: `all_logs_raw_table.md`.
