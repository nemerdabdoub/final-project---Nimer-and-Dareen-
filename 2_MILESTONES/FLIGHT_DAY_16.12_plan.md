# Flight day Wed 16.12 + results Thu 17.12 (Dareen, 13.12 - replaces `old/PLAN_16-17.12_Nimer_Dareen.md`)

**The flight day answers 3 questions. Nothing else.**
1. Does the drone hold the user from above, steady, and follow single steps? (Gabi)
2. Does it keep the user for 60 s of walking and find him again when he leaves? (work plan)
3. Does YOLO see the user >= 90 % with the camera at -60, and does the TWO VIEWS camera switch work in the air?

## The tests (`TEST_SET.bat` - type the number). The number IS the order of the day. Nothing added on the day.
| Type | Test | Answers | The user does | Pass |
|---|---|---|---|---|
| 0 | CHECK (ground, no flight) | safety | nothing | all OK, battery >= 30 % |
| 1 | STAND 60 s (~3 m) | Q1 | stands still under the drone | kept >= 95 % |
| 2 | STAND HIGH 60 s (~4 m, FULL SCREEN so the height is logged; only if the ceiling >= 5 m) | height | the same | kept % vs test 1 -> how high YOLO still sees him |
| 3 | STEPS | Q1 | 3 away, 3 right, 3 left (the voice says when) | every move the right way, kept >= 80 % |
| 4 | WALK 60 s | Q2 | slow walk, then normal (voice) | losses <= 5, all recovered |
| 5 | OUT AND BACK | Q2 | walks out left, back, out right, back (voice) | found again both times |
| 6 | LOOK STEEP (drone hovers still ~3 m, camera -60) | Q3 | stands 1 m in front, small steps when the voice says | YOLO finds him >= 90 % |
| 7 | TWO VIEWS (camera -60 <-> -90 by itself; lost plan + search turn) | Q3 | the walk of 4 | right switches, kept %, 0 blind backing |
| 8 | STEPS WITH TURBAN FIRST (test 3 again, turban backup on = A/B, same place) | Q1 | same as 3 | kept % vs test 3 - ONLY if test 3 was < 80 % |
| 9 | FREE WALK (the user walks freely, the drone follows) | Q2 | walks where he likes: turns, stops, speed changes | kept %, losses, all found again |

- MUST = 0, 1, 3, 4, 5. Then 2 (right after 1, same battery, if the ceiling allows), 6, 7, 8, 9 only with battery left (8 only if test 3
  was < 80 %). About 3 batteries for all.
- **Why 2 (height):** simulation 13.12: higher = the drone sees a bigger floor patch -> a walker stays in view longer (normal walking,
  straight down: 2 m 41 %, 3 m 55 %, 4 m 68 %, 5 m 77 %, estimated) - but the user gets smaller, so YOLO sees him worse. Tests 1 + 2 measure
  how fast YOLO drops with height -> the height choice becomes a measured decision. Keep >= 1 m below the ceiling.
- 6 is a hover, not a follow: it measures only "does YOLO see him at -60" (clean). At -60 from 3 m the WHOLE person is in the picture
  only ~0.5-1.5 m in front (computed) -> in 6 the user stays within 2 small steps.
- 7 is ready: shelf-tested on the real gimbal 13.12 (2.7 s per switch, both layouts, right way every time), simulator OK, 39/39 checks.
  Start it in the MIDDLE of the hall (the search turns on the spot).
  Simulation 13.12 (`M06_strategy_sim_13.12.md`): if YOLO sees the user >= 70 % from above, camera fixed straight down beats two views
  (69 vs 51 %) -> test 7 is a CHECK of the simulation, not the expected winner. With a ~1 s switch the two views + prediction would
  reach 72 % (simulated) -> worth checking if DJI Fly has a gimbal speed setting.
- Later day: 10 CROSSING (needs a 3rd person). F + number = the same test in full screen (F1, F3, F4, F5, F7, F9, F10).
  (Inside the files the old ids stay: 1 = A1, 2 = A1H, 3-5 = A2-A4, 6 = A3S, 7 = A3V, 8 = A2T, 9 = A6, 10 = A5.)

## Free (no extra flying, no extra thinking)
- ArUco marker flat on the floor near the user's spot in every test -> target data for 21.12.
- FPS, delay, H are logged by themselves. Test 1 with the laptop UNPLUGGED (FPS on battery, required once); all others plugged in.

## Side video (Gabi wants it)
A phone leaned on a chair/bag ~3 m to the side, drone + user both in the picture, started BEFORE each test by the user or a helper,
not touched during the test. The pilot never films (pilot = phone + laptop).

Roles: either of us can be pilot or user - decided on the day.

## Rules of the day (5)
1. One test at a time; the other person (not the pilot) says OK before every take-off.
2. No code changes, no new ideas on the day -> ideas go on a paper list.
3. Each test max one repeat; a failed test = write why, move on.
4. Battery < 30 % -> no take-off. Phone in hand, Manual Control.
5. If time runs out: drop from the end (9, 8, 7, 6, then 2). Never drop 0, 1, 3, 4, 5.

## NOT this day
10 CROSSING, full screen F3, level tests, 10 ArUco tries, hover-still twin clip, StrongSORT.

## Thursday 17.12 - results
| what | who |
|---|---|
| together 1-1.5 h: table of tests 0-9 vs the pass numbers; write `2_MILESTONES/M06_field_day_16.12.md`; choose max 2 fixes for the next flight | both |
| fill owners + dates in `COMMITMENTS_12.12-3.1.md` | both |
| target for 21.12: ArUco marker found 8/10 (`aruco_target.py`); RRT* simulation is already done (`rrt_star_sim.py`, 12.12) | open |
| short update for Gabi (1 page + side videos) + ask for the next meeting date | open |

## Open questions
1. Which hall on Wednesday, and at what hour?
2. Is a third person (helper) coming?
3. Who keeps the drone after Thursday?
