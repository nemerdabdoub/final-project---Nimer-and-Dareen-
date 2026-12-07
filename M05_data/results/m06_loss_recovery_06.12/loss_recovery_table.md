| file | dur s | known % | first find s | losses | not recovered | LOST >= 2 s | recovery mean s | median s | max s | longest continuous s |
|---|---|---|---|---|---|---|---|---|---|---|
| 161825_recording_test30_botsort_frames.csv | 30.1 | 61.4 | 11.6 | 0 | 0 | 0 | - | - | - | 18.5 |
| 161825_recording_test30_bytetrack_frames.csv | 30.1 | 61.4 | 11.6 | 0 | 0 | 0 | - | - | - | 18.5 |
| 161825_recording_test30_deepocsort_frames.csv | 30.1 | 61.4 | 11.6 | 0 | 0 | 0 | - | - | - | 18.5 |
| 161825_recording_test30_fasttrack_frames.csv | 30.1 | 61.4 | 11.6 | 0 | 0 | 0 | - | - | - | 18.5 |
| 161825_recording_test30_ocsort_frames.csv | 30.1 | 61.4 | 11.6 | 0 | 0 | 0 | - | - | - | 18.5 |
| 161825_recording_test30_tracktrack_frames.csv | 30.1 | 61.2 | 11.68 | 0 | 0 | 0 | - | - | - | 18.4 |
| 161951_recording_test60_botsort_frames.csv | 60.1 | 83.6 | 3.28 | 9 | 0 | 1 | 0.73 | 0.08 | 5.04 | 9.9 |
| 161951_recording_test60_bytetrack_frames.csv | 60.1 | 82.2 | 3.84 | 12 | 0 | 1 | 0.57 | 0.08 | 5.36 | 14.5 |
| 161951_recording_test60_deepocsort_frames.csv | 60.1 | 82.8 | 3.84 | 10 | 0 | 1 | 0.65 | 0.08 | 5.12 | 14.5 |
| 161951_recording_test60_fasttrack_frames.csv | 60.1 | 82.3 | 3.84 | 12 | 0 | 1 | 0.57 | 0.08 | 5.36 | 14.5 |
| 161951_recording_test60_ocsort_frames.csv | 60.1 | 82.7 | 3.84 | 10 | 0 | 1 | 0.66 | 0.12 | 5.12 | 14.5 |
| 161951_recording_test60_tracktrack_frames.csv | 60.1 | 82.7 | 3.28 | 11 | 0 | 1 | 0.65 | 0.08 | 5.12 | 9.9 |

## Cause of the longest loss (BoT-SORT, 161951, 19.4 → 24.5 s = 5.04 s) — checked by eye 6.12
18.8 s the actor (turban) walks out of the picture on the right; 19.4–22.6 s only a woman in a white top is in view —
turban score 0.00 every frame → correctly **not** taken as the user (**0 false picks during the gap**); 23.4–24.2 s fast
camera pan, nobody in view; 24.8 s the actor is back, turban seen, lock returns. → **The loss = user out of view, not a
tracker failure.** In flight this is what the search turn must fix (turn toward the side he left). Side note: YOLO boxed a
dark doorway as a "person" twice (no turban → harmless). Frames: `gap_161951_19-25s.jpg`.
