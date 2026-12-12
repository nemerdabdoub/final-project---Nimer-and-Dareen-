# Contribution log - DareenJu (since 2026-09-01)

Generated from git history (facts only). Re-run `python contrib_log.py` to update.

Commits: 99 on 6 days.

## 2026-11-30 (1 commits)
- `81e64b9` 💬 Dareen to Nimer: field day Wednesday 2.12 - messages/20261130_203518_Dareen.txt

## 2026-11-26 (4 commits)
- `0351203` Twin vs hand labels: accuracy sweep, 6 trackers, YOLO26; 11m/26m 78-80% vs 11n 71%, trackers tied (keep BoT-SORT); to-do till 7.12 - 1_CODE/twin.py, 2_MILESTONES/M06_summary_draft_7.12.md, 2_MILESTONES/M06_twin_accuracy_and_trackers_26.11.md, 4_DOCUMENTS/mid_project_presentation_log.md (+8 more)
- `e9bee00` Twin vs hand labels (session 1): right 68->71 %, wrong 2.4 %, 0 false picks - 2_MILESTONES/SESSION_HANDOFF_26.11.md, M05_data/results/twin_25.11/twin_results.md
- `85500e3` Session handoff note (all decisions, code, results, open items); twin label check - 1_CODE/twin.py, 2_MILESTONES/SESSION_HANDOFF_26.11.md
- `75e85cb` Draft one-page summary for the 7.12 tracking milestone; twin on the crossing clip - 2_MILESTONES/M06_summary_draft_7.12.md, M05_data/results/twin_25.11/twin_results.md

## 2026-11-25 (52 commits)
- `95dd34a` 💬 Dareen: end-of-day summary for Nimer - messages/20261125_193141_Dareen.txt
- `d95c61a` CLAUDE.md status: 25.11 evening (auto tests, digital twin, next steps) - CLAUDE.md
- `9cbee10` Digital twin: validated vs real run; recognition is the bottleneck; clothes learning 50 -> 82.6 % followed - 1_CODE/twin.py, 4_DOCUMENTS/mid_project_presentation_log.md, M05_data/results/twin_25.11/twin_results.md, M05_data/results/twin_25.11/twin_run.csv (+2 more)
- `05ed032` 💬 Dareen: what is /updtd? Added a simple /updtd command (pull + partner changes + open items) - .claude/commands/updtd.md, messages/20261125_192608_Dareen.txt
- `1825c80` 💬 Dareen: evening summary - auto tests, recognition fix, digital twin (twin.py) - 1_CODE/twin.py, UPDATES.md, messages/20261125_192347_Dareen.txt
- `0d4dc2f` Session: learn the user's clothes after take-off (auto, 6 s) + E key; clothes can identify the user when the turban colour is not seen (indoor lamps) - 1_CODE/session.py
- `606ad54` Short low-battery auto run: FOLLOW + ORBIT, follow stops at 15% - 1_CODE/session.py, AUTO_TESTS_SHORT_LOWBATT.bat
- `5849c88` Session: spoken user commands; SAFETY: no forward/sideways moves when another person or the user is close - 1_CODE/session.py, UPDATES.md
- `2413485` Faster follow (max yaw 0.3, K 0.6, side 0.25), search turn when user lost <2 s, ORBIT TEST in the auto sequence - 1_CODE/m06_follow.py, 1_CODE/session.py, AUTO_TESTS.bat
- `b8b9ee8` Field day: full automatic run (self take-off, turn/follow/side, self landing) results - 2_MILESTONES/M06_field_day_25.11.md, 4_DOCUMENTS/mid_project_presentation_log.md, UPDATES.md
- `c604de3` AUTO_TESTS.bat path fix - AUTO_TESTS.bat
- `678fad2` AUTO_TESTS.bat: double-click = take off, TURN, FOLLOW, SIDE with timers, land - 1_CODE/session.py, AUTO_TESTS.bat
- `66382ed` Follow window: big countdown when --seconds is set - 1_CODE/m06_follow.py
- `05e2146` Protocol: ALL IN ONE GO with session.py - 2_MILESTONES/M06_flight_test_protocol.md
- `f97eee5` session.py: all 7.12 flight tests in one guided run (SPACE = next, one video + CSV); sim-checked - 1_CODE/session.py
- `c79cc70` Follow: SIDE mode (--side, slides with the user) + new video part when picture size changes - 1_CODE/m06_follow.py, UPDATES.md
- `ea1157b` Flight tests: simple names (STOP, TABLE, TURN, DISTANCE, FOLLOW, SIDE, CROSS, DELAY, RECORD) - 2_MILESTONES/M06_flight_test_protocol.md
- `19d881c` M06 flight test protocol: one test at a time (T0-T7), why + pass criteria; drone turns + forward/back, no sideways yet - 2_MILESTONES/M06_flight_test_protocol.md
- `1c09463` Follow: optional Smith predictor (--predict, off by default; sim check inconclusive); record_loop.py - 1_CODE/m06_follow.py, 1_CODE/record_loop.py, UPDATES.md
- `217f603` Quick filming steps, one clip at a time - 2_MILESTONES/filming_steps_quick.md
- `f7fa47f` Follow script: drone battery <= 30% stops following (hover, LAND NOW); stops recording when DJI Fly shows landed; drone battery in CSV - 1_CODE/m06_follow.py
- `c67c68b` Field day 25.11: first closed loop flown (yaw 77-95% following, distance stops at target, loop delay ~0.5 s) - 2_MILESTONES/M06_field_day_25.11.md, 4_DOCUMENTS/mid_project_presentation_log.md, CLAUDE.md, UPDATES.md
- `0e12233` Speed/battery corrected for live field use with the cabled phone - 2_MILESTONES/M06_field_day_manual.md, 4_DOCUMENTS/M06_field_day_checklist.docx, M05_data/results/speed_charger_vs_battery_25.11/speed.md, UPDATES.md
- `59f3acd` Checklist: field layout with the phone cabled to the laptop (one base) - 2_MILESTONES/M06_field_day_manual.md, 4_DOCUMENTS/M06_field_day_checklist.docx, UPDATES.md
- `b1b208f` Notebook: backlight/sun self-correction idea (item 13), when to do it - 2_MILESTONES/PROJECT_NOTEBOOK_todo_research_25.11.md, UPDATES.md
- `e7944de` A6b live colour enrolment passed after fixing backlight; E key debounced - 1_CODE/m06_follow.py, 2_MILESTONES/M06_field_day_manual.md, 4_DOCUMENTS/M06_field_day_checklist.docx, 4_DOCUMENTS/mid_project_presentation_log.md (+1 more)
- `faf03c1` Speed charger vs battery: 11m keeps ~21 FPS on battery -> passes the 15 FPS rule - 4_DOCUMENTS/mid_project_presentation_log.md, M05_data/results/speed_charger_vs_battery_25.11/speed.md, UPDATES.md
- `476e8fb` Table tests passed (recording, live dry yaw sign 269/269); run_with_adb.py fixes adb; countdown.py - 1_CODE/countdown.py, 1_CODE/run_with_adb.py, 2_MILESTONES/M06_field_day_manual.md, 4_DOCUMENTS/M06_field_day_checklist.docx (+1 more)
- `b80034c` Camera tilt coded (gimbal.py): range -90..+50 deg, tested -30 and level on the table - 1_CODE/gimbal.py, 2_MILESTONES/M06_field_day_manual.md, 4_DOCUMENTS/M06_field_day_checklist.docx, UPDATES.md
- `bcfb067` Checklist A2: compare old rule vs new red-shirt fix - 2_MILESTONES/M06_field_day_manual.md, 4_DOCUMENTS/M06_field_day_checklist.docx
- `018bbd3` Red-shirt fix: guarded switch + head area 20% (session 1: red shirt never USER, switches 10->3; 403 frames 89.8% correct) - 1_CODE/m05_head_area_test.py, 1_CODE/m06_follow.py, 2_MILESTONES/M06_field_day_manual.md, 4_DOCUMENTS/M06_field_day_checklist.docx (+3 more)
- `19b4472` Delay test fixed: phase-correlation turn detection, tap cooldown, --auto; sim check 294 ms / dir 10/10; checklist B3 uses --auto - 1_CODE/command_delay_test.py, 2_MILESTONES/M06_field_day_manual.md, 4_DOCUMENTS/M06_field_day_checklist.docx, UPDATES.md
- `54a32d9` 💬 Dareen: your simulate-first idea is done (sim_drone.py, DRONE_SIM) - read before tomorrow - messages/20261125_060349_Dareen.txt
- `41b541d` Fix checklist path characters; rebuild Word checklist; message file name - 2_MILESTONES/M06_field_day_manual.md, 4_DOCUMENTS/M06_field_day_checklist.docx, messages/20261125_060200_Dareen.txt
- `1e23d98` Simulated drone (DRONE_SIM) + rehearsal of field day: yaw loop sign correct 111/111; checklist updated - 1_CODE/drone_interface.py, 1_CODE/sim_drone.py, 2_MILESTONES/M06_field_day_manual.md, 2_MILESTONES/PROJECT_NOTEBOOK_todo_research_25.11.md (+3 more)
- `d4ee9cd` Notebook: emulator decided for after the field day - 2_MILESTONES/PROJECT_NOTEBOOK_todo_research_25.11.md
- `4d1371b` Notebook: Nimer's synthesis/emulation/simulation idea with recommendation (emulator first) - 2_MILESTONES/PROJECT_NOTEBOOK_todo_research_25.11.md
- `a4b1556` Field-day checklist as Word with click-to-tick boxes; message to Nimer - 4_DOCUMENTS/M06_field_day_checklist.docx, UPDATES.md, messages/20261125_054514_Dareen.txt
- `a9f598a` Field-day checklist rewritten: roles, pack list, exact commands, clock slots, tips, safety - 2_MILESTONES/M06_field_day_manual.md
- `106baf6` Full field-day checklist (commands, tools, times, tips) + project notebook of to-dos/research; message to Nimer - 2_MILESTONES/PROJECT_NOTEBOOK_todo_research_25.11.md, CLAUDE.md, UPDATES.md, messages/20261125_052953_Dareen.txt
- `e8084f5` Checklist: film from above (Gabi) + yaw rate per stick - 2_MILESTONES/M06_field_day_manual.md, 4_DOCUMENTS/mid_project_presentation_log.md, UPDATES.md
- `464831e` 💬 Dareen: tomorrow's checklist + tonight's results (open M06_field_day_manual.md) - messages/20261125_044627_Dareen.txt
- `777a5d0` Power rules for drone and laptop in the checklist; follow CSV logs laptop battery - 1_CODE/m06_follow.py, 2_MILESTONES/M06_field_day_manual.md, UPDATES.md
- `f9b2c48` Checklist A3b: gimbal tilt discovery - 2_MILESTONES/M06_field_day_manual.md, UPDATES.md
- `384bd27` m06_follow --colour: turban + clothes colour with E-key enrolment; tests added to field-day checklist - 1_CODE/m06_follow.py, 1_CODE/user_score.py, 2_MILESTONES/M06_field_day_manual.md, 4_DOCUMENTS/mid_project_presentation_log.md (+1 more)
- `73408c2` Nimer's ideas tested: body colour + turban AUC 0.978, edges no gain; optical flow, CPU/GPU, yaw loop note - 1_CODE/m05_body_cues.py, 2_MILESTONES/M06_nimer_ideas_body_cues_motion_yaw_25.11.md, 4_DOCUMENTS/mid_project_presentation_log.md, M05_data/results/body_cues_25.11/summary.md (+1 more)
- `e79fb65` User score per box (identity, not detection conf): AUC 0.914 on 403 frames; red-shirt weak spot; demo boxes show it - 1_CODE/m05_user_score_hist.py, 1_CODE/m06_follow.py, 1_CODE/user_score.py, 2_MILESTONES/M06_field_day_manual.md (+6 more)
- `2f3b83d` Tomorrow M05->controller manual; paired test 11m vs 11n (p=0.016); m06_follow.py sticky ID + states + controller - 1_CODE/m05_paired_test.py, 1_CODE/m06_follow.py, 2_MILESTONES/M06_field_day_manual.md, 2_MILESTONES/M06_plan_together_step_by_step.md (+3 more)
- `2477b80` M06 field-day manual (tick boxes, commands, times) + command_delay_test.py - 1_CODE/command_delay_test.py, 2_MILESTONES/M06_field_day_manual.md, 2_MILESTONES/M06_plan_together_step_by_step.md, UPDATES.md
- `6fa0b5b` M06 plan revised: one long field day first, then computer work; tools and aim added - 2_MILESTONES/M06_plan_together_step_by_step.md, UPDATES.md
- `8d9cf2a` M06 plan together: step-by-step tick boxes with time estimates - 2_MILESTONES/M06_plan_together_step_by_step.md, UPDATES.md
- `e9fd2b3` UPDATES: YOLO11n vs YOLO11m considerations (not decided), wording for Nimer - UPDATES.md

## 2026-11-24 (6 commits)
- `57f827f` UPDATES: one consolidated list of Dareen's open tasks (model choice, people to ask, drone, M06) - UPDATES.md
- `8471ef3` Checklist: final comparison table for the semester-A presentation (rows, columns, rules) - UPDATES.md
- `a89a1b5` Tomorrow's checklist (model decision, field power, TensorRT, battery speed); laptop slow-down finding; speed script GPU warm-up - 1_CODE/m05_speed_gpu.py, 2_MILESTONES/M05_reselection_GPU_12_detectors_24.11.md, M05_data/results/speed_gpu_24.11.csv, UPDATES.md
- `7fbe12b` Gabi deck updated (20 slides): 12 detectors on the GPU, new choice YOLO11m, 6 trackers compared - 4_DOCUMENTS/M05_for_Gabi_24.11_GPU_update.pptx, UPDATES.md
- `2c34a6a` GPU re-selection: 12 detectors (YOLO, RT-DETR, RF-DETR) on 403 frames, all 6 trackers; proposal hybrid YOLO11m - 1_CODE/m05_all_models.py, 1_CODE/m05_speed_gpu.py, 1_CODE/m05_userpick_allvideos.py, 2_MILESTONES/M05_reselection_GPU_12_detectors_24.11.md (+31 more)
- `1079ef2` Newer models shortlist (Gabi's request): criteria, candidates per layer, plan; m06_track accepts all 6 Ultralytics trackers - 1_CODE/m06_track.py, 2_MILESTONES/M06_newest_models_shortlist_24.11.md, UPDATES.md

## 2026-11-23 (15 commits)
- `39b2ef0` M06 tracker grid: YOLO11n/YOLO26n x ByteTrack/BoT-SORT on 161951; Kalman is in the tracker; lead candidate YOLO11n + BoT-SORT - 2_MILESTONES/M06_tracker_grid_23.11.md, 4_DOCUMENTS/mid_project_presentation_log.md, M05_data/results/m06_tracker_grid_23.11/yolo11n_botsort_frames.csv, M05_data/results/m06_tracker_grid_23.11/yolo11n_botsort_summary.txt (+7 more)
- `74ea4e1` Stand-out strategy vs the two earlier teams: grade weights, comparison, 8 engineering edges, checklist; CLAUDE.md rule - 2_MILESTONES/mentor_playbooks.md, 4_DOCUMENTS/STAND_OUT_STRATEGY.md, CLAUDE.md, UPDATES.md
- `05c3505` Mentor coach panel: playbook of the current process, Gabi's questions, traps, Ask-the-mentor buttons (/mentor) - .claude-plugin/marketplace.json, 2_MILESTONES/mentor_playbooks.md, UPDATES.md, tools/mentor-coach/.claude-plugin/plugin.json (+4 more)
- `12cb911` Mentor playbooks: supervisor advice for every process (steps, Gabi's questions, traps, done-when) - 2_MILESTONES/mentor_playbooks.md, UPDATES.md
- `4361620` UPDATES: meeting brief for Nimer (read first) - UPDATES.md
- `ba53a17` Correction vs approved work plan: req. 1 = user in >=90% of frames (detected 99%, identified 73%) - 2_MILESTONES/M05_engineering_journey_23.11.md, 2_MILESTONES/M05_newclips_bikes_openvocab_22.11.md, 4_DOCUMENTS/mid_project_presentation_log.md, CLAUDE.md (+1 more)
- `a8850cd` YOLO11n simple tweaks tested (cut-off x input size): keep 640/0.25, 800 px small gain for M06 - 1_CODE/m05_tweak_sweep.py, 2_MILESTONES/M05_newclips_bikes_openvocab_22.11.md, 4_DOCUMENTS/mid_project_presentation_log.md, M05_data/results/tweak_sweep_23.11/sweep.md (+1 more)
- `b08a6b6` M05 engineering journey: problems, actions, evidence, final choice (one page) - 2_MILESTONES/M05_engineering_journey_23.11.md, 4_DOCUMENTS/mid_project_presentation_log.md, UPDATES.md
- `6e86e33` All-videos table re-run on charger: same accuracy, clean speeds (YOLO11n hybrid 29.9 FPS) - 2_MILESTONES/M05_newclips_bikes_openvocab_22.11.md, M05_data/results/userpick_allvideos_22.11/counts.csv, M05_data/results/userpick_allvideos_22.11/table.md
- `9f1042c` Final all-videos table on hand labels (403 frames, 13 methods): hybrid YOLO11n confirmed - 1_CODE/m05_userpick_allvideos.py, 2_MILESTONES/M05_newclips_bikes_openvocab_22.11.md, 4_DOCUMENTS/mid_project_presentation_log.md, CLAUDE.md (+3 more)
- `c402683` Test set 22.11: all 299 frames hand-labelled (Dareen did both halves) - M05_data/results/userpick_allvideos_22.11/counts_byeye.csv, M05_data/results/userpick_allvideos_22.11/table_byeye.md, M05_data/test_22.11/labels/143404_recording_session1_00000.txt, M05_data/test_22.11/labels/143404_recording_session1_00050.txt (+167 more)
- `7cb1bf1` UPDATES: Dareen labels Nimer's half of the test set - UPDATES.md
- `9f0c7ec` Test set 22.11: Dareen's 148 hand labels (1 frame to redo) - M05_data/test_22.11/labels/143404_recording_session1_00150.txt, M05_data/test_22.11/labels/143404_recording_session1_00250.txt, M05_data/test_22.11/labels/143404_recording_session1_00350.txt, M05_data/test_22.11/labels/143404_recording_session1_00450.txt (+144 more)
- `58f8b1b` UPDATES: latest pushes line - UPDATES.md
- `4da535c` Hybrid verified on all videos (392 frames, Table-B rules): 1.3% wrong, 0 false alarms; YOLO choice for M06 and obstacles - 1_CODE/m05_userpick_allvideos.py, 2_MILESTONES/M05_newclips_bikes_openvocab_22.11.md, 4_DOCUMENTS/mid_project_presentation_log.md, M05_data/results/userpick_allvideos_22.11/counts.csv (+3 more)

## 2026-11-22 (21 commits)
- `5032284` record_video.py: T = take off, L = land keys in the recording window (not flight-tested yet) - 1_CODE/record_video.py, UPDATES.md
- `a5d5478` New 22.11 clips: M05 honest test (hybrid 83/88, red-shirt problem), YOLO-World/YOLOE scooter/stroller check, test set prepared for labelling - .gitignore, 1_CODE/m05_newclips_auto.py, 1_CODE/m05_openvocab.py, 2_MILESTONES/M05_newclips_bikes_openvocab_22.11.md (+615 more)
- `0dfa612` M05: one table of all 8 detectors measured the same way; YOLO11n = best trade-off meeting the requirements - 1_CODE/m05_all_models.py, 4_DOCUMENTS/mid_project_presentation_log.md, M05_data/results/all_models_22.11/m05_all_models.csv, M05_data/results/all_models_22.11/m05_all_models.md (+1 more)
- `cb1ac66` M05 fine-tuning: gentle run (80-class head, frozen backbone) - portrait gone, detection 84.4% - 1_CODE/m05_finetune.py, 4_DOCUMENTS/mid_project_presentation_log.md, M05_data/results/finetune_22.11/m05_full_comparison_3models.csv, M05_data/results/finetune_22.11/m05_full_comparison_3models.md (+2 more)
- `258d65f` M05 fine-tuning tested: portrait no longer detected, but detection 85.4% -> 77.1%; keep YOLO11n - 1_CODE/m05_full_table.py, 4_DOCUMENTS/mid_project_presentation_log.md, M05_data/results/finetune_22.11/m05_full_comparison_with_extra.csv, M05_data/results/finetune_22.11/m05_full_comparison_with_extra.md (+3 more)
- `e04fbf2` M05 fine-tuning: Dareen's 162 training labels (all 335 done) - M05_data/train/labels/160733_recording_test10_00000.txt, M05_data/train/labels/160733_recording_test10_00025.txt, M05_data/train/labels/160733_recording_test10_00050.txt, M05_data/train/labels/160733_recording_test10_00075.txt (+159 more)
- `25b3268` M05 fine-tuning: add the 20.10 classroom drone clip, split between both halves (335 frames) - 1_CODE/m05_finetune.py, M05_data/train/to_label_Dareen/1_images/1621_drone_view_classroom_flight_REALTIME_00000.jpg, M05_data/train/to_label_Dareen/1_images/1621_drone_view_classroom_flight_REALTIME_00034.jpg, M05_data/train/to_label_Dareen/1_images/1621_drone_view_classroom_flight_REALTIME_00068.jpg (+118 more)
- `2de6ef5` M05 fine-tuning: 275 training frames from the 6 unused 20.11 clips, suggested labels, two halves to label - 1_CODE/m05_finetune.py, M05_data/train/labels/.gitkeep, M05_data/train/to_label_Dareen/1_images/160733_recording_test10_00000.jpg, M05_data/train/to_label_Dareen/1_images/160733_recording_test10_00025.jpg (+551 more)
- `344a3b6` m05.py video: tag every box with its class (USER / person) and YOLO confidence - 1_CODE/m05.py, M05_data/results/demo_yolo11n_22.11/demo_with_labels_user_and_person.jpg, UPDATES.md
- `4ec90d2` m05.py video: optional confidence; cleaner demo at 0.4 + what it removes - 1_CODE/m05.py, 4_DOCUMENTS/mid_project_presentation_log.md, M05_data/results/demo_yolo11n_22.11/conf_0.25_vs_0.4_what_is_removed.jpg, UPDATES.md
- `fa3ab26` M05: summary for Gabi (docx + pdf), winner proposal, status and loose ends - 2_MILESTONES/M05_YOLO_comparison_23.11.md, 4_DOCUMENTS/M05_summary_for_Gabi_23.11.docx, 4_DOCUMENTS/M05_summary_for_Gabi_23.11.pdf, 4_DOCUMENTS/mid_project_presentation_log.md (+2 more)
- `75785a2` M05: one full comparison table (all methods: accuracy, FPS, CPU) on one laptop - 1_CODE/m05_full_table.py, 4_DOCUMENTS/mid_project_presentation_log.md, M05_data/results/full_comparison_22.11/m05_full_comparison.csv, M05_data/results/full_comparison_22.11/m05_full_comparison.md (+1 more)
- `9c321e6` m05.py: fix A (skip frame-filling 'people' in the hybrid) + fix B (Table A column for people > 1/4 height); results - 1_CODE/m05.py, 2_MILESTONES/M05_diagnosis_and_improvements_22.11.md, 4_DOCUMENTS/mid_project_presentation_log.md, M05_data/results/fixes_A_B_22.11/m05_table_A_person_detection_FIX-B.csv (+2 more)
- `1b144f9` M05 notes: changes ranked from easiest to hardest, with what to do in each - 2_MILESTONES/M05_diagnosis_and_improvements_22.11.md, UPDATES.md
- `089a693` M05 notes: the DJI Neo records to built-in storage, not an SD card - 2_MILESTONES/M05_diagnosis_and_improvements_22.11.md, 4_DOCUMENTS/mid_project_presentation_log.md, UPDATES.md
- `d6adbd8` M05: demo video done (YOLO11n), tests toward 90% detection, lessons learned - 1_CODE/m05_improve.py, 2_MILESTONES/M05_diagnosis_and_improvements_22.11.md, 4_DOCUMENTS/mid_project_presentation_log.md, M05_data/results/demo_yolo11n_22.11/demo_user_among_others.jpg (+2 more)
- `3ae5223` M05: diagnosis of the misses + improvement options (note, script, logs) - 1_CODE/m05_diagnose.py, 2_MILESTONES/M05_diagnosis_and_improvements_22.11.md, 4_DOCUMENTS/mid_project_presentation_log.md, UPDATES.md
- `a003c98` M05: step-by-step instructions for Nimer (C2-C4, speed run, winner call) - 2_MILESTONES/M05_instructions_for_Nimer_22.11.md, UPDATES.md
- `0a85c9d` M05: final Table B (C1 + H1-H3) on all corrected labels + no-marker row - 4_DOCUMENTS/mid_project_presentation_log.md, M05_data/results/m05_table_B_finding_the_user_NOMARKER_colour_hybrid.csv, M05_data/results/m05_table_B_finding_the_user_colour.csv, M05_data/results/m05_table_B_finding_the_user_hybrid_yolo11n.csv (+3 more)
- `e47b018` M05_data/results: save Dareen's preliminary Table B CSVs (61 marker frames) - M05_data/results/PRELIM_dareen_half_22.11/README.txt, M05_data/results/PRELIM_dareen_half_22.11/m05_table_B_finding_the_user_colour.csv, M05_data/results/PRELIM_dareen_half_22.11/m05_table_B_finding_the_user_hybrid_yolo11n.csv, M05_data/results/PRELIM_dareen_half_22.11/m05_table_B_finding_the_user_hybrid_yolo12n.csv (+1 more)
- `9387819` M05: preliminary Table B (C1 + H1-H3) on Dareen's 61 marker frames - .claude-plugin/marketplace.json, .github/workflows/notify-partner.yml, .gitignore, 1_CODE/connection_test.py (+575 more)
- 12.12 (Dareen, with Claude) PATH PLANNING SIMULATION: `1_CODE/rrt_star_sim.py` (RRT vs RRT* vs A*, 2 maps, 100 seeds), `1_CODE/rrt_replan.py` (speed-ups, moving people, predict + give way, guiding demo), `1_CODE/rrt_from_video.py` (floor map from a real flight video). Note: the approved work plan (until 21.12) assigned the RRT* simulation to Nimer (remote) and target detection in the field to Dareen; the simulation part was done by Dareen. Also `1_CODE/topview_turban_help.py` (turban helps YOLO from above, offline).
