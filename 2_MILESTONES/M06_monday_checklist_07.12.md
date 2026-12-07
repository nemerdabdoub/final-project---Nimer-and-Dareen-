# M06 meeting checklist (Mon 7.12.26)

## A. Tonight (6.12) - results from the flight logs
- [x] (done 6.12, real flights in `flight_table.md`) `cd 1_CODE` then `python m06_loss_recovery.py ..\3_EVIDENCE\m06_tracking\*_follow.csv --out ..\M05_data\results\m06_loss_recovery_06.12\flight_table.md --csv ..\M05_data\results\m06_loss_recovery_06.12\flight.csv`
- [ ] Open the table: note known %, losses, recovery median/max, longest unbroken (use the 25.11 auto run and the 60 s follow)
- [x] (6.12: user walked out of the picture; woman in view correctly not picked) Watch the ~5 s gap in the 60 s walk video: who/what caused it (write the time + cause)
- [x] (6.12: live_20261125_162446 + auto run 184201, see M06_video_check_06.12.md) Pick ONE demo video (full automatic run), check it plays

## B. Bring / show
- [ ] `2_MILESTONES/M06_summary_draft_7.12.md` (one page) + loss/recovery table
- [ ] Tracker comparison table (6 trackers) + demo video
- [ ] Honest open list: HOTA/IDF1 needs CVAT crossing labels; user kept 33-55 % in flight before clothes fix (twin 82.6 %)

## C. Say it in this order
1. Plan line: 60 s tracking, losses + recovery documented -> table
2. Tracker comparison -> BoT-SORT kept (fewest wrong, handles drone turning)
3. Closed loop flown: turns right way, distance stops, auto run
4. Gap: recognition 33-55 % in flight -> clothes learning + YOLO11m next
5. Plan note 3: missed targets reported with cause

## D. Ask Gabi
- [ ] Do the pass lines match the plan? (identity >= 90 %, 60 s, >= 10 FPS)
- [ ] Is single-identity user F1 acceptable until crossing labels exist?
- [ ] Split of work for target detection + RRT* (due 21.12) - partner unavailable this week for personal reasons
- [ ] Date for the next field day / crossing clips

## E. After Monday
- [ ] Field day: AUTO_TESTS with YOLO11m + clothes, crossing clips (3 people), delay test x10
- [ ] CVAT labels -> TrackEval HOTA/IDF1
