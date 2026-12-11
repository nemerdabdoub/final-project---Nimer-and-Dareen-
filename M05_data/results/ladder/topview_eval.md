# Our output vs Dareen's hand labels - top view (9.12 frames)

606 labelled frames (493 with the user in the picture). Flight turban range, top-view head rule.

| model | right | wrong | missed (YOLO blind / turban miss) | false pick | right when she is in the picture |
|---|---|---|---|---|---|
| yolo11m.pt | 288 | 0 | 205 (142 / 63) | 0 | **58.4 %** |
| yolo26m.pt | 260 | 0 | 233 (156 / 77) | 0 | **52.7 %** |
| yolo11n.pt | 170 | 0 | 323 (287 / 36) | 0 | **34.5 %** |
| yolo26n.pt | 217 | 1 | 275 (200 / 75) | 0 | **44.0 %** |

Sheet of failures (first model): `topview_failures.jpg` - green = her label, blue = YOLO boxes, red = our pick.

Turban blob alone as a backup (11.12): of the 205 YOLO11m misses, the biggest turban-coloured blob lies inside her box in 121
(95 of the 142 YOLO-blind frames). YOLO + turban, then turban blob if nothing picked: 288 + 121 = 409 / 493 = 83.0 % right;
blob on a frame with nobody labelled: 2 / 113 (1.8 %). Caveat: 9.12 frames were mostly her alone (few strangers).
