# Camera calibration 2026-12-11 17:51 (MEASURED, chessboard, 20 views)

- picture 1080 x 608 (what our code gets from scrcpy)
- reprojection error 0.20 px (good < 0.5, OK < 1.0)
- **fx = 690 px, fy = 691 px, fx/fy = 0.998** (NOT squeezed (within 3 %))
- centre cx, cy = 549, 306 (picture centre 540, 304)
- lens bending k1 k2 p1 p2 k3 = -0.019 0.084 0.006 -0.001 -0.083 (|k1| < 0.1 = small, can be ignored)
- horizontal FOV = 76.1 deg (our estimate was 82), vertical FOV = 47.5 deg
- board distances in the views: 0.25-0.53 m

Compare: ESTIMATED before: fx ~ 621 px (HFOV 82), fy ~ 708 px (height at 3 m).
Source: Zhang Z., 'A flexible new technique for camera calibration', IEEE TPAMI 22(11), 2000.
