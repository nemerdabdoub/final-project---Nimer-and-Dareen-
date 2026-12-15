# NIMER - WEDNESDAY IN 6 LINES
1. We start 11:20. First we measure the ceiling. TEST_SET.bat asks for it (in metres) - the drone then flies 1 m below it.
2. Then we press the tests in this order: 0, 1, F1, S, 3, F3, 4, F4, 5, F5, 4W, 3M, 6, 7, F7, 9, F9, 8 (2 only if ceiling >= 5 m).
3. In S you stand far away - the drone moves by itself (we measure its speed).
4. In all other tests the laptop SAYS what to do (stand / step / walk). Just follow the voice.
5. Before every take-off: you say "OK". Esc = stop. Phone in hand.
6. A paper marker lies on the floor all day - don't step on it, don't move it.

# TIMELINE Wed 16.12, 11:20-16:00 (3 batteries; P = normal portrait view, F = full screen; each main test once P, once F)
| time | battery | what | note |
|---|---|---|---|
| 11:20-11:45 | - | set up: MEASURE THE CEILING, 2-3 matte tape strips + 60 cm marks, marker on the floor, side phone recording, all chargers on | type the ceiling in TEST_SET.bat (tests climb to ceiling - 1 m) |
| 11:45-11:55 | - | **0 CHECK** (ground, cable pull) | all OK, battery >= 30 % |
| 11:55-12:25 | 1 | **1 P -> F1 -> S side -> S forward** | read H on the screen during S; battery 1 to the charger |
| 12:25-12:35 | - | read the S table (R) -> decide 4W (smooth at 0.25-0.40?) | Nimer's OK |
| 12:35-13:05 | 2 | **3 P -> F3 -> 4 P -> F4** | battery 2 to the charger |
| 13:05-13:35 | 3 | **5 P -> F5 -> 4W** (or 6 if S said no) | all MUST done here |
| 13:35-14:10 | - | break + R results + charge | if a MUST failed: repeat it first after the break |
| 14:10-14:40 | 1 | **7 P -> F7 -> 6** | two views: real switch time in the air |
| 14:40-15:10 | 2 | **3M -> 9 P -> F9** (3M = steps with minimum push 0.10, A/B vs 3; only if S showed 0.10 moves it) | 8 if battery left; 2 only if ceiling >= 5 m |
| 15:10-15:35 | 3 / spare | repeat whatever failed, or extra marker tries | marker: count found / 10 |
| 15:35-16:00 | - | R results, BACKUP_EVIDENCE.bat, photos of the setup, 5 lines in the field note | nothing left only on the phone |

# Flight day Wed 16.12 + results Thu 17.12 (Dareen, 13.12 - replaces `old/PLAN_16-17.12_Nimer_Dareen.md`)

**The flight day answers 4 questions. Nothing else.**
1. Does the drone hold the user from above, steady, and follow single steps? (Gabi)
2. **How fast does the drone really slide per stick?** (NEW 13.12 - decides the camera strategy, see below)
3. Does it keep the user for 60 s of walking and find him again when he leaves? (work plan)
4. Does YOLO see the user >= 90 % with the camera at -60, and does the TWO VIEWS camera switch work in the air?

**Why the speed test is new (13.12, simulation v2 after 2 external code reviews):** the drone slides only ~0.09 m/s at the max
overhead stick we fly with (0.15; measured from the 9.12 videos). At that speed EVERY camera strategy loses a walking user
(simulated 32-59 %); at ~0.6 m/s straight down would be best (74 %). So the camera choice waits for one number: stick -> speed.
**Expect test 4 WALK to lose the user (simulated ~20-40 %) = the speed limit, NOT a tracker bug.** Details: `M06_strategy_sim_13.12.md`.

## The tests in order (`TEST_SET.bat` - type the name)

| # | Test | What the user does | What it measures | PASS | Must? | Sim predicts |
|---|---|---|---|---|---|---|
| 0 | CHECK (ground) | nothing | safety, cable pull | all OK, battery >= 30 % | MUST | - |
| 1 | STAND 60 s (~3 m) | stands still under the drone | holding still (Gabi) | kept >= 95 % | MUST | ~99 % |
| **S** | **SPEED** (new) | **stands far away, out of the way** | **m/s at sticks 0.15 / 0.25 / 0.40, sideways then forward** | **table stick -> m/s, smooth, no drift** | **MUST** | 0.15 = ~0.09 m/s |
| 2 | STAND HIGH 60 s (~4 m, full screen) | the same | how YOLO drops with height | kept % vs test 1 | if ceiling >= 5 m | not modelled |
| 3 | STEPS | 3 away, 3 right, 3 left (voice) | single steps (Gabi) | right way, kept >= 80 % | MUST | ~99 % (40 cm steps) |
| 4 | WALK 60 s | slow, then normal (voice) | walking, max stick 0.15 | losses <= 5, all found | MUST | **~20-40 % (too slow)** |
| **4W** | **WALK FAST** (new) | the walk of 4 | **the same walk, max stick 0.30** | kept % vs test 4 | **only if S showed 0.25-0.40 smooth + big room** | better than 4 if S >= 0.3 m/s |
| 5 | OUT AND BACK | out left, back, out right, back | finding him again | found both times | MUST | - |
| 6 | LOOK STEEP (hover, camera -60) | 1 m in front, small steps | YOLO at -60 | YOLO >= 90 % | battery left | - |
| 7 | TWO VIEWS | the walk of 4 | camera switch in the air | right switches, 0 blind backing | battery left | loses at 2.7 s/switch |
| 8 | STEPS + TURBAN FIRST | as 3 | turban backup A/B | kept % vs 3 | only if 3 < 80 % | - |
| 9 | FREE WALK | walks freely | full tracker | kept %, losses, all found | battery left | - |

- **MUST = 0, 1, S, 3, 4, 5.** Then 4W (only if S allows), 2, 6, 7, 8, 9 with battery left. About 3 batteries.
- **S SPEED (~2 x 1 min, two take-offs; the side/forward ladder was never flown - the yaw ladder was, 10.12):** the drone takes off by itself (~1.5 m), camera goes straight down, then slides by itself
  +0.15, -0.15, +0.25, -0.25, +0.40, -0.40 (**3 s each** - review 13.12: the drone needs ~1.7 s to reach its speed; comes back
  to the start), first sideways, then forward. Needs **3 m free on every side**, nobody near, floor with tiles/lines. The laptop prints the m/s table at the end. The side video also shows it.
  **Stop at once (Esc / phone) if it drifts or moves faster than walking.** Put 2-3 strips of matte, high-contrast tape on the floor first
  (plain shiny tiles can confuse the drone's own downward sensor -> drift; review 13.12). This is test C3 of the locked test list.
- **4W only if S shows:** stick 0.25-0.40 gives a smooth, controlled slide (no jumps), the room is big, and the other person says OK.
- **Why 2 (height):** a bigger floor patch from higher up (sim: 4 m helps every strategy) - but the user gets smaller and YOLO at 4 m is
  NOT in the simulation (9.12: Nimer high = worse). Tests 1 + 2 measure it. Keep >= 1 m below the ceiling.
- 6 is a hover, not a follow: it measures only "does YOLO see him at -60" (clean). At -60 from 3 m the whole person is in the picture
  only ~0.2-2 m in front (computed, sim v2) -> in 6 the user stays within 2 small steps.
- 7 is ready: shelf-tested (2.7 s per switch), 4 bugs fixed after the code review (13.12), 44/44 checks. Start it in the MIDDLE of the hall.
  Simulation v2: with the 2.7 s switch two views lose; with ~1 s they would win -> worth checking if DJI Fly has a gimbal speed setting.
- Later day: 10 CROSSING (needs a 3rd person). F + number = the same test in full screen (F1, F3, F4, F5, F7, F9, F10).
  (Inside the files the old ids stay: 1 = A1, 2 = A1H, 3-5 = A2-A4, 4W = A3W, 6 = A3S, 7 = A3V, 8 = A2T, 9 = A6, 10 = A5.)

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
5. If time runs out: drop from the end (9, 8, 7, 6, 2, then 4W). Never drop 0, 1, S, 3, 4, 5.

## NOT this day
10 CROSSING, full screen F3, level tests, 10 ArUco tries, hover-still twin clip, StrongSORT.

## Thursday 17.12 - results
| what | who |
|---|---|
| together 1-1.5 h: table of tests 0-9 vs the pass numbers + the stick -> m/s table (decides the camera strategy, re-run the sim with it); write `2_MILESTONES/M06_field_day_16.12.md`; choose max 2 fixes for the next flight | both |
| fill owners + dates in `COMMITMENTS_12.12-3.1.md` | both |
| target for 21.12: ArUco marker found 8/10 (`aruco_target.py`); RRT* simulation is already done (`rrt_star_sim.py`, 12.12) | open |
| short update for Gabi (1 page + side videos) + ask for the next meeting date | open |

## Open questions
1. Which hall on Wednesday, and at what hour?
2. Is a third person (helper) coming?
3. Who keeps the drone after Thursday?
