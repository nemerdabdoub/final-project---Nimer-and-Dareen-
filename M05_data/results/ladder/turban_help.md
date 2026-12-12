# Can the turban help YOLO find the person from above? (12.12, offline)

606 top-view frames of 9.12 (493 with a person), Dareen's labels, YOLO11m, flight colour range. Weak box = conf 0.05-0.25; zoom crop = 0.5 x picture height around each patch.

| variant | right | wrong | missed | false pick | right % | found by: strong / weak / zoom / patch |
|---|---|---|---|---|---|---|
| today: hybrid -> gated patch | 364 | 0 | 129 | 1 | **73.8 %** | 288 / 0 / 0 / 76 |
| + idea 1 (weak box with turban) | 376 | 0 | 117 | 1 | **76.3 %** | 288 / 63 / 0 / 25 |
| + idea 2 (zoom on the turban) | 372 | 0 | 121 | 1 | **75.5 %** | 288 / 0 / 42 / 42 |
| + ideas 1 and 2 | 379 | 0 | 114 | 1 | **76.9 %** | 288 / 63 / 19 / 9 |

Time (GPU, median): base YOLO pass 23 ms/frame; zoom passes 36 ms on frames with a turban patch (393 of 606).

Right = the pick overlaps her hand-labelled box (same rule as turban_first.md). A 'false pick' on an empty frame must be checked by eye (turban_first.md found one missed label).
