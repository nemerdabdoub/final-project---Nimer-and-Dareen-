# Flight day Wed 16.12 + results Thu 17.12 (Dareen, 13.12 - replaces `old/PLAN_16-17.12_Nimer_Dareen.md`)

**The flight day answers 3 questions. Nothing else.**
1. Does the drone hold the user from above, steady, and follow single steps? (Gabi)
2. Does it keep the user for 60 s of walking and find him again when he leaves? (work plan)
3. Does YOLO see the user >= 90 % with the camera at -60, and does the TWO VIEWS camera switch work in the air?

## The tests (`TEST_SET.bat` - type the number) - in this order, nothing added on the day
| Type | Test | Answers | The user does | Pass |
|---|---|---|---|---|
| 0 | CHECK (ground, no flight) | safety | nothing | all OK, battery >= 30 % |
| 1 | STAND 60 s | Q1 | stands still under the drone | kept >= 95 % |
| 2 | STEPS | Q1 | 3 away, 3 right, 3 left (the voice says when) | every move the right way, kept >= 80 % |
| 3 | WALK 60 s | Q2 | slow walk, then normal (voice) | losses <= 5, all recovered |
| 4 | OUT AND BACK | Q2 | walks out left, back, out right, back (voice) | found again both times |
| 5 | LOOK STEEP (drone hovers still ~3 m, camera -60) | Q3 | stands 1 m in front, small steps when the voice says | YOLO finds him >= 90 % |
| 8 / F8 | TWO VIEWS (camera -60 <-> -90 by itself; lost plan + search turn) | Q3 | the walk of 3 | right switches, kept %, 0 blind backing |

- MUST = 0-4. Then 5. Then 8 only if 0-5 are done, 5 looked good and battery is left (else skip, no discussion). ~8 min flying = about 2 batteries.
- 5 is a hover, not a follow: it measures only "does YOLO see him at -60" (clean). At -60 from 3 m the WHOLE person is in the picture
  only ~0.5-1.5 m in front (computed) -> in 5 the user stays within 2 small steps.
- 8 is ready: shelf-tested on the real gimbal 13.12 (2.7 s per switch, both layouts, right way every time), simulator OK, 39/39 checks.
  Start it in the MIDDLE of the hall (the search turns on the spot).
- Later days: 6 CROSSING (needs a 3rd person), 7 FREE WALK; F + number = the same test in full screen (F2 = STEPS in full screen).
  (Inside the files the old ids stay: 1-4 = A1-A4, 5 = A3S, 6 = A5, 7 = A6, 8 = A3V.)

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
5. If time runs out: drop 8, then 5. Never drop 0-4.

## NOT this day
6 CROSSING, 7 FREE WALK, full screen F2, turban-first A/B, level tests, 10 ArUco tries, hover-still twin clip, StrongSORT.

## Thursday 17.12 - results
| what | who |
|---|---|
| together 1-1.5 h: table of tests 0-8 vs the pass numbers; write `2_MILESTONES/M06_field_day_16.12.md`; choose max 2 fixes for the next flight | both |
| fill owners + dates in `COMMITMENTS_12.12-3.1.md` | both |
| target for 21.12: ArUco marker found 8/10 (`aruco_target.py`); RRT* simulation is already done (`rrt_star_sim.py`, 12.12) | open |
| short update for Gabi (1 page + side videos) + ask for the next meeting date | open |

## Open questions
1. Which hall on Wednesday, and at what hour?
2. Is a third person (helper) coming?
3. Who keeps the drone after Thursday?
