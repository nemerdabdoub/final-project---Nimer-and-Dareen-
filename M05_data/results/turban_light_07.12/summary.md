# Turban colour under lamps: image processing vs wider hue (7.12)

Measured on the 403 hand-labelled frames (M05 + 22.11 sessions 1-2), detector yolo11m.pt; 130 user boxes, 228 other-person boxes (first 5 user frames of each clip used only for 'learned' and not scored, for every way, so all rows use the same boxes).

| way | AUC user vs others | users with score >= 0.5 | others with score >= 0.5 (danger) |
|---|---|---|---|
| old | 0.964 | 85.4% | 1.8% (4) |
| indoor8 | 0.964 | 83.1% | 3.1% (7) |
| wb_old | 0.971 | 82.3% | 2.6% (6) |
| wb_indoor8 | 0.973 | 82.3% | 3.1% (7) |
| clahe8 | 0.944 | 68.5% | 2.6% (6) |
| learned | 0.898 | 59.2% | 8.8% (20) |

Learned ranges per clip (H, S, V low/high):

- 154848: [((170, 106, 49), (179, 255, 255)), ((0, 106, 49), (3, 255, 255))]
- 161825: [((174, 162, 47), (179, 255, 255)), ((0, 162, 47), (12, 255, 255))]
- 161951: [((174, 162, 30), (179, 255, 255)), ((0, 162, 30), (12, 255, 255))]
- 143404: [((163, 81, 85), (176, 255, 255))]
- 144943: [((165, 110, 70), (179, 255, 255)), ((0, 190, 40), (8, 255, 255))]
