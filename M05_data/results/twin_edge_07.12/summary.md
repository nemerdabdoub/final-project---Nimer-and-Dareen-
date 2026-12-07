# Edge catching in the twin (7.12, cloud run) - clip 161951 (20.11), YOLO11n, clothes learning, 60 s, 5 settings
| setting | FOLLOWING % | mean off-centre | user in view % | yaw flips/min |
|---|---|---|---|---|
| baseline (max yaw 0.25) | 81.2 | 0.271 | 94.1 | 12 |
| + predict | 81.7 | 0.290 | 94.3 | 13 |
| + edge-extra 0.15 | 79.7 | 0.283 | 93.5 | 13 |
| + edge-extra 0.25 | 79.5 | 0.281 | 93.3 | 13 |
| + edge-extra 0.25 + predict | 81.5 | 0.289 | 93.7 | 13 |
Reading: no gain. Edge boost is slightly WORSE (-1.5 points), predict +0.5 = noise. On this clip the user rarely reaches the edge faster than the drone turns, so it cannot show a benefit (user already in view 94 %). Limits: one clip, CPU run, YOLO11n.
Decision: edge-extra stays OFF (default 0). Re-run on the 25.11 walk clips on the laptop (they have fast walks to the edge); apply in flight only if clearly better.
