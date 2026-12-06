# Every video checked (6.12, Dareen) — which ones really follow, demo choice, "from above"

**Why:** before the 7.12 meeting: does the drone really follow in our videos, and do we have Gabi's "from above" view?
Latest videos = 25.11 (no flights since). 37 videos from 25.11 + all earlier recordings checked: log per video + frames by eye.
Frames: `M05_data/results/m06_video_check_06.12/`.

## 1. 25.11 videos (37)
| group | videos | what they really are |
|---|---|---|
| **real flights that follow** | `live_..._162446` (30 s, outdoor, Dareen user): USER box on her in every frame, drone turns with her (FOLLOWING 77 %) · `live_..._163306` (10 s): USER every frame (95 %) | **best follow evidence** |
| full automatic run | `session_..._184201` (184 s, indoor hall, Nimer user) | self take-off → TURN/FOLLOW/SIDE → self landing; follows when it recognises him; **23 s with Nimer centred in view but not recognised** (turban 0.00 indoors, after an ID change) |
| table test | `live_..._145353` (drone in hand, "DRY nothing sent") | recognition + enrolment only, 100 % — not a flight |
| **simulator runs (NOT flights)** | `live_..._171234`, `171323_pred`, `175037` | replay an older sunny clip through `sim_drone.py` (timed after sunset) — never show as flights |
| set-up / failed starts | 11 logs at 0 % (drone on the ground, DJI Fly not on camera view) | excluded |
| **broken files** | `session_..._175712`, `180426`, `183959`, `190634` ("moov atom not found" = recording not closed) | unusable; fix: always end recordings with Esc / Q, not by closing the window |

## 2. Demo for 7.12
1. **Main: `live_20261125_162446_follow.mp4`** (30 s, outdoor): clear USER box, drone turns to keep her in view.
2. **Autonomy: `session_20261125_184201.mp4`**: FOLLOW test from ~1:05; show 1:05–1:15 (follows) and **1:20–1:35 (recognition miss)** honestly.
3. Slide: `gap_161951_19-25s.jpg` (other person in view correctly NOT picked).

## 3. "From above" (Gabi) — not filmed yet
- No dedicated from-above clips exist (planned in the field-day manual B2b, dropped on 25.11 for light/time).
- Closest: **session 1 (22.11), 96–132 s**, drone a few metres up: user in view 5 labelled frames → 3 right, 1 missed,
  1 pick of her head cut at the bottom edge; 0 picks among other small people. **205–250 s** (roof height): 23 frames, only
  other people, 0 false picks. Session 2 high parts (car park): user not in view.
- Honest reading: from a few metres the turban is still seen from above, and strangers far below are not picked — but
  5 user frames prove nothing. **Needs the 4 planned clips** (`cross_front_LR_above`, `turn_away_above`,
  `redshirt_side_above`, `continuous_60s_above`) at the next field day.
