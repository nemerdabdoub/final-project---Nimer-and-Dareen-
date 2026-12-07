# Tracking (7.12): why the follow broke indoors and the fix (Dareen, 7.12)

**Problem (25.11 auto run, indoor):** the drone FOLLOWED Nimer only ~30-55 % of the time although he was in view.
**Cause found in the code (`1_CODE/m06_follow.py`, class `Follower`):** the drone follows a tracker NUMBER (track ID), and
1. when the tracker gave the same person a new number, ONLY the turban could hand the lock to it -> indoors (lamps,
   turban score 0.00-0.4) he was never taken back;
2. after 10 s without the turban the state went to UNSURE (= hover) even when he was the only person and kept the same number.

## The fix (3 rules, each with its guard)
| rule | what | guard against the wrong person |
|---|---|---|
| A re-lock by position | her number vanished < 1 s ago and a NEW number appears where she was (centre within 0.75 box widths, height +-50 %) -> take it | only NEW numbers; a stranger already tracked is never taken |
| A2 old number back | the tracker flickers (her old number returns) -> go back to it | only her own earlier numbers; forgotten after a real switch |
| C re-confirm only with others | the 10 s turban re-confirm applies only when another person is in view | an ID swap needs a second person; then the old rule applies |
Old behaviour kept for comparison: `--no-relock` (twin) / `Follower(relock=False)`.

## Measured in the digital twin (YOLO11m + clothes, BoT-SORT; same frames, old vs new)
| clip | old | new | wrong person / false picks |
|---|---|---|---|
| **25.11 indoor auto run (184201, the failing case)** | FOLLOWING 29.4 % | **44.4 %** | only one person ever in view -> cannot pick a wrong one |
| session 1 outdoor, red shirt, 151 hand-labelled frames | 78 % right in view | 78 % (same) | 1 wrong, 0 false / 98 (same) |
| session 2 hold-out, 148 labelled | 6/7 right | 6/7 (same) | 0 false / 141 |
| 60 s walk (164955) | 15.1 % | 15.1 % (same) | - |
Timeline (`M05_data/results/relock_07.12/autorun_timeline_*.txt`): old rules hover in UNSURE 10.4-37.8 s with him alone and
tracked; new rules follow 0-42 s without a break (fix C). The 2 re-locks were 1-frame tracker flickers, fix A2 returned to the old number.
First version (A without A2) made it WORSE (29 -> 11 %): it jumped to a flicker number and ignored the real one -> found in the
timeline and fixed. (Reported because a failed first try is part of the method.)

## Honest limits
- Twin on a flight video (the drone already moved; overlays in the picture) -> compare old vs new only, not an exact flight %.
- The remaining losses (42-54 s, 78-110 s) = nobody detected in view, not the logic.
- Risk of fix A/C: a stranger stepping into her exact place within 1 s while she leaves. Not in our clips -> **crossing clips**
  (3 people) on the next field day must show 0 wrong-person frames; pass line FOLLOW >= 80 %, 0 wrong person.
- `session.py` (AUTO_TESTS) uses the same Follower -> the next flight flies the fix automatically.

## Levers 3 + 4: longer tracker memory and ReID (7.12, same day)
Question: can the tracker itself keep her old number (so fewer new numbers)? BoT-SORT settings (`1_CODE/trackers/*.yaml`,
checked in code that they are really applied: max_frames_lost 30 / 90, ReID encoder on), YOLO11m + clothes + today's fix:
| setting | session 1 right in view | hold-out | indoor auto run FOLLOWING |
|---|---|---|---|
| memory 30 frames (default, ~2 s in the twin) | 78 % (32/1/8), 0 false | 6/7, 0 false | 44.4 % |
| memory 60 (~4 s) | 78 % | 6/7 | 44.4 % |
| memory 90 (~6 s) | 78 % | 6/7 | 44.4 % |
| ReID on | 78 % | 6/7 | 44.4 % |
| ReID on + memory 60 | 78 % | 6/7 | 44.4 % |
**Result: no effect.** Why: the remaining losses are LONG gaps with nobody detected (auto run: 44.5 -> 54.6 s = 10 s,
79.7 -> 110 s = 30 s), longer than any memory, and the short number changes are already caught by the re-lock rules.
**Decision: keep the default BoT-SORT (memory 30, ReID off)** - simpler and no extra compute. A "no effect" result is reported.
**What is left = keeping her in view / detected** (search turn, distance, camera tilt, YOLO misses) -> needs a real flight.
Command: `python twin.py --video ... --labels ... --seconds 0 --colour --model yolo11m.pt --sweep-memory`.

## The long gaps + the real indoor cause: turban colour under lamps (7.12, same day)
**Gaps checked by eye** (`autorun_gaps_42-111s.jpg`): at 84-111 s Nimer stands centred and fully visible and the drone says
LOST -> not turning, not detection: **recognition**.
**Clothes alone cannot be the fix:** clothes score Nimer 0.50-0.57 vs strangers 0.25-0.47 (up to 0.58) - white/beige clothes
like the lobby and other people -> "clothes decide" would pick strangers. Not done.
**Turban colour measured** (`autorun_nimer_heads_indoor.jpg`, 12 frames): under the lobby lamps his red turban = **hue 8-11**
(orange-red); our range was 165-179 -> score 0.00. Ranges tested (head score of the biggest person vs the others):
hue 0-8 / 0-10 / 0-12 x saturation >= 130 / 160 / 190. Hue 0-12 picks the wooden walls; low saturation picks skin.
| turban range | indoor auto run FOLLOWING (twin) | session 1 (labels) | hold-out | who was locked (every 2 s, by eye) |
|---|---|---|---|---|
| old 165-179 | 44.4 % | 78 %, 1 wrong, 0 false | 6/7, 0 false | Nimer |
| **+ hue 0-8, S >= 190 (chosen)** | **73.0 %** | 78 % (same) | 6/7 (same) | **Nimer in every sample** (65 s = pilot's hand at the lens) |
| + hue 0-10, S >= 160 | 75.0 % | 78 % (same) | 6/7 (same) | **a stranger at 86 s** -> rejected |
**Decision:** flights use `m05.TURBAN_HSV_FLIGHT` (old range + hue 0-8, S >= 190): set in `session.py` and `m06_follow.py`.
The M05 tables keep the old range (results stay reproducible).
**Indoor auto run, all of today:** 29 % (old rules) -> 44 % (re-lock + re-confirm rule) -> **73 %** (indoor turban colour).
**Limits:** one indoor clip (tuned on it -> the next flight is the real test); turning back and forth rose from 4.6 to 11 per min
in the twin (more following = more turning; watch for wobble in flight); sampled every 2 s, not every frame.
