# Turban first from above - gated (11.12)

Rule `m05.turban_first()`: when YOLO picks nobody, steer on the turban patch only if it is the ONLY turban-sized patch, within 0.15 + 0.25/s of the picture width from the last position (max 0.4), and x1/3..x3 the size of the last turban. Flight colour range, YOLO11m.

## A. On Dareen's labels (606 top-view frames of 9.12, 1.5 s apart)

493 frames with a person, 113 empty. YOLO11m hybrid first in all rows.

| backup when YOLO picks nobody | right | wrong | missed | false pick (empty frame) | right % |
|---|---|---|---|---|---|
| none (YOLO alone, today) | 288 | 0 | 205 | 0 | **58.4 %** |
| turban patch, NO gates (any time) | 370 | 0 | 123 | 0 | **75.1 %** |
| **turban first, gated** (one patch, near, same size) | 364 | 0 | 129 | 1* | **73.8 %** |

Why the gated patch said no (frames where YOLO picked nobody): no patch 231 (turban not in the picture), ok 77, no last position 6, wrong size 4

\* the one 'false pick' (top_164524_00655) is Nimer right under the drone - a missed label, the patch was RIGHT. Real false picks: 0.

Fixes found by LOOKING at the refused frames (11.12): (1) the turban breaks at its folds and Nimer's red-white scarf gives 2 stripes -> pieces closer than half a patch are merged (`m05.merge_patches`); (2) the red mural at the left edge of flight 102721 was a real second red patch -> patches far from the last position are ignored (jump limit 0.5 -> 0.4 of the picture width). Two near patches still = no steering + 'Only the user under me'.

## B. Strangers from above (19 real flights 9.12 + 10.12, every 0.5 s)

3087 frames. YOLO saw 2+ people in **456** of them; two turban-sized patches in 2 of those.
In the 2+ people frames the gated patch fired 0 times (only possible when the hybrid picked nobody): on a YOLO person 0, on no YOLO person 0.
Gated patch fired with YOLO fully blind: 371 frames (every 6th on the sheet).

Sheet `turban_first_strangers.jpg`: blue = YOLO people, yellow = turban-sized patches, red = gated patch. **Check by eye whether red is ever on a stranger or a thing.**

### Looked at by eye (16 sheet tiles, all flights; NOT all 371 fires)
Every red (gated) box is on the user's turban: mural ignored (102721), a stranger standing right next to her with YOLO blind to both (123521 t=142.9) - patch stayed on her; 2-person frames without her patch -> no steering.

### Limits (honest)
- Labels are 9.12 frames, 1.5 s apart (live = 25 frames/s, the position gate is then much tighter).
- No stranger with a RED top/hat appeared in any flight -> that case is untested; the 'two near patches' rule is the guard.
- Not flown yet: FIELD_TODAY menu 17 = menu 4 + `--turban-first 60` (A/B vs 4).

### Hand check by Dareen (11.12, `review_tool.py`, ALL 388 gated fires in 19 real flights)
- 377 OK (box on the user's head), 11 unsure, **0 wrong**.
- The 11 unsure (looked at): all on the USER - turban strap, or the turban half out of the picture at the edge (8 of them =
  one moment of flight 132857). Right person, less precise box -> the drone still slides toward her.
- Right person 388/388 -> wrong rate 0 % (95 % range 0-1.0 %); box exactly on the head 377/388 = 97 %.
