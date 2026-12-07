# Meeting with Gabi - 7.12.2026 (Zoom, about 17 min)

Present: Gabi Davidov, Dareen Jubran, Nimer Dabdoub. Source: the Zoom recording, transcribed on Dareen's laptop
(the automatic Hebrew transcript is rough; times are in the recording, minutes:seconds). Recording + transcript stay on the
laptop (3_EVIDENCE), not in git.

## What we showed
The 25.11 indoor auto-run video (USER score 0.00 under the lobby lamps; the wider turban colour fix), a hover over the
outdoor field, the tracking pipeline (BoT-SORT with its Kalman filter, PD added in code), and that all moves are controlled
from the laptop (up/down, left/right, forward/back, turn).

## What Gabi asked for
1. **Stability first** (20:46, 22:28): "we have not broken the ice yet". The simplest test: the user stands still and the drone
   hovers still for a minute without wobbling. If it wobbles, fix that first.
2. **Then single steps, slowly** (16:11, 19:47-20:59): the user takes one step forward and stops, the drone follows and stops;
   repeat; then only right, then only left. This is "the horse to work on most". Fast walking comes later.
3. **Closed space, no wind first** (20:54-21:02); wind corrections later.
4. **Delays and the drone's physics** (18:14-19:47, 22:28): delays are critical; to move, the drone first tilts and then levels
   (the camera picture tilts with it); look at the ratio between FPS and speed.
5. **From above** (09:07-10:04): the project is about looking from above, where the picture changes completely (only the hat is
   seen). Hold the drone high in a room and walk around to see the new problems.
6. **Image processing for the turban** (20:46): first make the basic level work. (Measured anyway on 7.12: white balance,
   contrast and a learned colour were all worse than the wider colour range - `M06_twin_results_improvements_07.12.md`.)
7. **For the next meeting:** a video of the user standing with the red turban, the drone above holding still, then one step and
   stand, several times - **filmed from the side with a second camera**. "I want to see results already."

No dates were changed in the meeting.

## What we do (decided 7.12)
- Flight day starts with **Gabi's ladder** (`FLIGHT_DAY.bat` step 3): STAND TEST 60 s + STEP TEST (3 away, 3 right, 3 left),
  indoors, a helper films from the side. Numbers from `1_CODE/m06_ladder.py`: sticks busy %, picture drift (hover), settle time
  and overshoot per step. First pass lines: sticks busy <= 10 %, drift <= 5 %, every step settles <= 3 s, overshoot <= 15 %.
- Step 4: from above by hand (no flying, laptop only watches).
- Step 5: **the same ladder FROM ABOVE** (Gabi: "you stand, we see the red hat, and it stands above"): the drone climbs by itself (the pilot presses SPACE at ~3 m on the phone's height reading), camera -30 deg, the drone holds the distance it starts at (2 s measurement), side camera again.
- In all ladder steps the drone really follows (Gabi: follow, not only look): forward/back to keep the start distance and a sideways slide to keep the user centred, plus a little turning.
- Then run A vs run B (the more complex walks), as planned.
- If the hover is not still: widen the dead band / check that no stick is sent while the user stands.
