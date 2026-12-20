# Plan 19.12 -> 20.1 (proposal by Nimer, built on Dareen's `FINISH_LIST_15.12.md`)

**Goal:** one filmed full run by 14.1: find the user -> find the marker -> plan -> guide by voice -> arrive. Deck on Moodle 20.1.
Dareen's 6 items and her safe demo (the drone hovers, the voice guides) stay. Owners and flight dates are proposals until we both say OK.

## What changes compared with the 15.12 list
| # | change | why |
|---|---|---|
| 1 | **Push the 16-17.12 code and results first** | `--ovh-kd`, `--ovh-ff`, `--model-top` and tests 1R / 1N / 4P are not in git, and neither are the 16.12 results. One broken laptop = the best version is lost |
| 2 | **Read the marker from the 1R flight videos** | the marker was placed at 3 / 5 / 7 m: evidence from the real drone camera, without a new flight |
| 3 | **Keep the first route short (~3 m)** | a hovering drone at 3 m sees only ~4.7 x 2.6 m of floor (computed from HFOV 76.1 / VFOV 47.5). User and marker must both fit |
| 4 | **Obstacles: 1-2 boxes at measured places** | RRT* needs a map and we have no obstacle detection yet (planned for semester B). We say this openly |
| 5 | **Pass numbers for the full run, and repeats** | one video shows that it can work, not how often |
| 6 | **Landing is a gate** | DJI refused the automatic landing in 2 flights on 17.12 |
| 7 | **Spare flight day + fallback levels** | the plan had no room for a bad day |

## Where we are
| part | status | number |
|---|---|---|
| Stand, from above | close, not repeated | 91 % on 17.12 (pass 95 %), one flight; 0 % and 45 % on 16.12 with the old YOLO |
| Single steps | close, not repeated | test 3D: 5/6 settled, median 5.9 s (goal 3 s), no overshoot (16.12); before: 6/98 (9-10.12) |
| Walking | behind | 68 % (16.12); with prediction 66 % and 62 % (17.12) = no gain |
| RRT* + replanning | done in simulation | 0/30 too-close runs, 0.36 s per new plan (hall) |
| Marker | simulated pictures only | 6/6 steep, 1/3 at 30 degrees; real: open |
| Guide (voice) | not started | - |

16-17.12 numbers: `4_DOCUMENTS/MINI_PRESENTATION_21.12.pptx` (Dareen, 20.12); the 16.12 logs are not in git.

## Week by week
| when | what | proposed owner | done when |
|---|---|---|---|
| **19-20.12** | Push the 16-17.12 code + session files + a short field note | Dareen | Nimer can run the same version |
| | Score both 4P flights; marker found or not at 3 / 5 / 7 m in the 1R videos (`aruco_target.py --video`) | Dareen (has the videos) | 2 numbers |
| | 10 real marker tries: `python aruco_target.py --camera 0 --camera-tries 10` | Nimer | x/10 (pass 8) |
| **Mon 21.12** | Fill the 2 gaps in `4_DOCUMENTS/Project3760_update_21.12_DRAFT.docx`, both read it, send to Gabi | both | sent |
| **22-28.12** | GUIDE v1 (`guide.py`), still camera: user + marker -> metres on the floor -> RRT* -> "forward / left / right / stop" | Nimer: route -> voice. Dareen: picture -> metres | 5 walks with a still camera, >= 4 arrive |
| **Tue 29.12: flight day 1** | Landing x5; 1N x3 and 3D x3, shared between both users; side video | both | gates A + B |
| **30.12-4.1** | Run GUIDE on the 29.12 videos; fix at most 2 things | both | the right direction in >= 90 % of 20 checked moments |
| **Tue 5.1: flight day 2** | GUIDE with the drone hovering: no obstacle, then 1 box | both | gate C |
| **Tue 12.1: flight day 3** | Full run x5, filmed from the side | both | gate D |
| **Thu 14.1** | Spare flight day (milestone date) | both | - |
| **15-17.1** | Deck; each of us explains our own blocks without notes | both | ready 17.1 |
| **Wed 20.1** | Moodle | one uploads, one checks | uploaded |

## Gates: don't go on before these pass
- **A, landing:** 5/5 automatic landings. If not: every test ends with a landing by hand, and we say so.
- **B, hold:** 1N kept >= 95 % in 3/3 flights, and 3D settles >= 80 % of steps, with both of us as the user.
- **C, hovering guide:** arrives in >= 3 of 5 tries without an obstacle.
- **D, full run:** stops within 0.5 m of the marker in >= 4 of 5 tries, 0 touches of a box, 0 wrong person. Report all 5, also the failures.

## If something fails: fallback levels
1. Full run with the drone hovering and following (the goal).
2. Drone hovers and does not follow; user and marker stay in the picture.
3. Guide runs on a recorded drone video + a separate live hover.
**Decide on 5.1:** if gate C fails, level 2 or 3 becomes the demo, and 12.1 is used to film it well.

## Not before 20.1
Two views, fast walking, full-screen A/B, crossings / HOTA, climb-to-search, new trackers, more AI review rounds.

## Open questions
1. Dareen: can you push the 16-17.12 code and the 16.12 results today?
2. Who has the drone, and are we both here on 29.12, 5.1 and 12.1?
3. Which hall? The ceiling must be >= 4 m to fly at 3 m.
4. Are the owners OK?
