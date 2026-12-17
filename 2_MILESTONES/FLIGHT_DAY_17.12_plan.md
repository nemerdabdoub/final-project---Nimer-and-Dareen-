# Flight day 17.12 — test plan (order of the day)

One rule: **change one thing at a time.** One test ≈ 15 % battery → about 4 tests per battery (90 → 30 %).

## Already done on 16.12 (don't repeat)
S SPEED (side + forward) · 3 STEPS · 3M · 3D (6/6 steps settled) · 4 WALK (full screen, 68 % following, fell behind)
Test 1 STAND flew but kept only 0 % (portrait) / 45 % (F1) → redone today as 1N.

## Before flying (15 min)
- [ ] Laptop on the charger · measure the ceiling: ____ m (type it in the menu)
- [ ] ArUco marker on the floor, 0.6 m in front of the user
- [ ] Side phone on a fixed spot, recording; one clap at the start
- [ ] **0 CHECK** (ground)

## Battery 1 — menu question "NEW YOLO…?" → **N**
| # | Test | User does | Pass |
|---|---|---|---|
| 1 | **1N** STAND, new YOLO straight down | stands still | kept ≥ 95 %, no wrong person, FPS ≥ 15 |
| 2 | **4P** WALK + prediction | slow, then normal walk | better than yesterday's 4 (68 %) |
| 3 | **1R** TARGET FROM FAR (camera −45, hover) | stands; marker at 3, 5, 7 m | marker found at what distance |

**Decide now:** 1N passed → answer **Y** from here on. Failed → stay **N**.

## Battery 2 — menu Y (or N)
| # | Test | User does | Pass |
|---|---|---|---|
| 4 | **5** OUT AND BACK | out left, back, out right, back | found again both times |
| 5 | **9** FREE WALK 60 s — **laptop UNPLUGGED** (FPS on battery) | walks freely | kept %, all losses found |
| 6 | **2** STAND HIGH ~4 m | stands still | kept % vs 1N — only if ceiling ≥ 5 m |
| 7 | **6** LOOK STEEP (hover, −60) | 1 m in front, small steps | YOLO ≥ 90 % |

## Battery 3 — if batteries are left
| # | Test | User does | Pass |
|---|---|---|---|
| 8 | **10** CROSSING ×3 | 2nd person walks between | user keeps his number |
| 9 | **7** TWO VIEWS | the walk of 4 | right switches, 0 blind backing |
| 10 | **4W** WALK FAST | the walk of 4 | kept % vs 4P — only in the big room |
| 11 | HOVER-STILL clip (drone holds, user does the walk) | walk | clip for the twin |

## Battery 4+ — extras
F3 / F5 / F9 (full screen versions) · repeat whatever failed · tape check: drone held at 1.5 m vs ArUco height

## Skipped on purpose
- **8 TURBAN FIRST** — only needed if steps < 80 %; 3D got 6/6.

## After flying (desk, no Nimer needed)
4P vs 4 → damping (D term) · 1R → target distance · 10 → HOTA labels · FPS cause (full screen)
