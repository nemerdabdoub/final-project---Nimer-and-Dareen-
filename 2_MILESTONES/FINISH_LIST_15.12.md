# FINISH LIST 15.12 - everything left until the deck, in one page
Goal of the project: the drone finds the user, finds the target, plans a route and guides the user there.

## Already DONE (measured)
- Find the user: YOLO11m + turban, 89.6 % frames right, 0 false alarms (403 frames, 24.11).
- Track him: BoT-SORT + sticky lock, flown; from above standing 99.7 %, small steps 92-100 % (9.12).
- Flight from code: take-off, landing, battery and safety stops, voice (flown many times).
- Route planning: RRT* + replanning around moving people, checked against a reference (12.12).
- Target: ArUco finder + height from the marker (coded, 7/7 offline).

## LEFT - only 6 things
| # | what | by | done when |
|---|---|---|---|
| 1 | Flight day: 0, 1, S, 3, 4, 5 (P + F) | 16.12 | numbers in the field note |
| 2 | Marker 8/10 real tries + RRT* time + 1 page for Gabi | 21.12 | page sent |
| 3 | Pick camera + max stick from S (straight down if >= ~0.5 m/s, else -60 and turn) | 17-18.12 | one line in DECISIONS |
| 4 | GUIDE v1 (guide.py): user position -> RRT* path -> voice "forward / left / stop", drone hovering | 22-28.12 | works with a still camera, then hovering drone |
| 5 | Full run on the drone: find user -> find marker -> plan -> guide -> arrive (video) | 14.1 (signed plan) | 1 video + numbers |
| 6 | Deck: requirement table, numbers, AI-review story, video | 17.1 -> Moodle 20.1 | uploaded |

## NOT needed for the deck (after 20.1 or never)
fast following of a walker, two views (unless test 7 shows a fast switch), YOLO top-view retraining (week of 28.12 only if time),
climb-to-search, ceiling triangulation, more AI review rounds.

## The safe demo (works even if the drone stays slow)
Drone hovers above, sees user + marker, plans, and the voice guides the user step by step; it moves only when the user
reaches the edge of the picture. This meets "a drone that guides a user to a target".
