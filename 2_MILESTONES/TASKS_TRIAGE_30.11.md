# ALL TASKS — one triaged list for both (30.11.2026)

Built from `PROJECT_NOTEBOOK_todo_research_25.11.md`, `SESSION_HANDOFF_26.11.md`, `M06_twin_accuracy_and_trackers_26.11.md`,
`M06_summary_draft_7.12.md` and the open lists in `UPDATES.md`. **Tracking milestone due 7.12 (7 days). Nimer abroad 12.12–3.1.**
Triage: **P0** = without it 7.12 fails · **P1** = needed for a strong 7.12 · **P2** = before 12.12 (Nimer leaves) · **P3** = backlog / next milestones.
Tick `[x]` and push. Owner: N = Nimer, D = Dareen, B = both.

## P0 — blocks 7.12 (this week)
| # | task | owner | pass line / output | by |
|---|---|---|---|---|
| 1 | [x] **DONE 30.11: Nimer said YES, both .bat files use YOLO11m.** **Decide YOLO11m for flights** (3 checks agree: p = 0.016, twin 78 vs 71 %, hold-out 6/7; 18–21 FPS on battery) → `--model yolo11m.pt` in `AUTO_TESTS.bat` | N says yes/no, D edits | one line in UPDATES | today |
| 2 | **Field day** — AUTO_TESTS on YOLO11m with clothes learning | B | FOLLOW ≥ 80 % FOLLOWING, 0 wrong-person | ≤ 2.12 |
| 3 | Same field day: **crossing clips** — 3 people, ≥ 10 crossings, from hover (no red shirt during closed-loop flights) | B | videos in 3_EVIDENCE | ≤ 2.12 |
| 4 | Same field day: **DELAY TEST ×10 + TURN SPEED** → calibrate the twin | B | delay mean ± sd, yaw rate / stick | ≤ 2.12 |
| 5 | Label crossings in **CVAT** (~5 fps, user = ID 1) → ID swaps, IDF1/HOTA (TrackEval); BoT-SORT vs OC-SORT vs TrackTrack, ReID on/off | split clips N/D | ≤ 1 swap / 10 crossings | ≤ 4.12 |
| 6 | **Final one-page summary** (`M06_summary_draft_7.12.md`) + 1-min demo video + questions for Gabi | D writes, N reviews | 1 page + video | ≤ 6.12 |

## P1 — makes 7.12 strong (stand-out)
| # | task | owner | output |
|---|---|---|---|
| 7 | Requirement trace `M06_requirement_trace.md` (plan words → test → result → status) | N | table |
| 8 | One **no-turban run** (clothes only) | B, field day | right % without marker |
| 9 | Agree M06 pass lines with Gabi (≥ 90 % kept, ≤ 1 swap/10, 0 wrong follows, 60 s, ≥ 10 FPS) | N emails | yes/no from Gabi |
| 10 | Spot-check ~30 of Claude's session-1 labels (all twin numbers rest on them) | N | % agreement |
| 11 | Delay budget line: video 256 + detection ~34 + command (from #4) | D | one table row |

## P2 — before Nimer leaves (12.12)
| # | task | owner |
|---|---|---|
| 12 | `m05_final_table.py` — one final comparison table (all methods, 95 % CI, CPU/GPU charger/battery) | D |
| 13 | Deck `M05_for_Gabi_24.11_GPU_update.pptx`: final table, notes slides 13–15, keep/remove slide 15 | D |
| 14 | Nimer's AI-log line in `5_LOGS/Project_logs.xlsx` | N |
| 15 | Find the 12.11 "moves" flight video (phone) | N |
| 16 | Upload session-1 + M05 demo videos to the shared Drive | D |
| 17 | Crazyflie: reply to Israel (decline politely) | B |
| 18 | Ask Gabi/lab: portable power station (pure sine, ≥ 300 W, ≥ 500 Wh) or budget | N |
| 19 | Update CLAUDE.md model line after #1/#2 | whoever flies |
| 20 | Handover: what Dareen runs alone 12.12–3.1 (RRT* sim due 21.12) | B |

## P3 — backlog (next milestones, ranked by main risk = wrong person)
21. YOLO11n-pose → real head for the turban (red-shirt fix at the source).
22. Deep re-ID body score (BoT-SORT `with_reid` / OSNet) vs `--colour`.
23. Fit cue weights (logistic regression) → calibrated "is the user" probability; tune `COMBO_MIN`.
24. Camera-tilt automation (keep head in top third) via `gimbal.py`.
25. Yaw PD + prediction, step-response metrics (needs #4).
26. TensorRT FP16 for YOLO11m.
27. Level vs above comparison (Gabi).
28. Backlight self-correction (Dareen's idea 13).
29. **RRT\* — sim by 21.12, milestone 11.1.27** (Dareen mostly, Nimer abroad).
30. Obstacles training (strollers/scooters/bikes, one YOLO with all classes) · low-light dusk flight · 20-run end test · 3D sim (Gazebo/PX4).

## Dates to keep in view
7.12 tracking · 12.12 Nimer leaves · 21.12 RRT* sim · 11.1.27 RRT* · 15.2 mid presentation · 5.4 static obstacles · 17.5 dynamic · 7.6 moving target · 21.6 20 runs · 19.7 book.
