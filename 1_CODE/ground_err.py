"""18.12 (Dareen; Gemini review 18.12): the from-above controller error in METRES ON THE GROUND instead of picture units.

Why: the controller was tuned in picture units. A step of 40 cm is a BIGGER part of the picture when the drone is low
(2.5 m: steps did not settle well) and the forward axis at -60 covers fewer metres per picture height than the
side axis covers per width -> the same picture rule reacts harder there (4P swing). Measured 17.12.

How: flat-ground ray cast (camera height h, tilt below the horizon p, HFOV/VFOV) -> where the user's point is on the floor,
in metres, relative to where the picture centre hits the floor. Then divide by the metres-per-picture-unit of the REFERENCE
flight (3.5 m, camera -60). So at 3.5 m / -60 the controller sees exactly the old numbers near the
centre (same tuning: k 0.5, dead 0.08, min 0.18, cap 0.25, kd 0.5); lower = gentler, higher = firmer, far top of the picture =
correctly farther away.
    python ground_err.py        (self-test)"""
import math

HFOV_DEG = 76.1                     # measured 11.12 (calibrate_camera.py)
ASPECT = 608 / 1080                 # portrait DJI Fly picture
REF_H, REF_TILT = 3.5, -60.0        # reference flight (17.12 H 3.5 m)
_TH = math.tan(math.radians(HFOV_DEG / 2))
_TV = _TH * ASPECT                  # tan(VFOV/2): VFOV ~47.6 deg


def ground(ex, ey, h, tilt):
    """picture offset (fraction of width / height from the centre, + = right / + = down) -> floor (X right, Y forward) in m"""
    p = math.radians(min(90.0, max(20.0, -tilt)))       # pitch below the horizon
    u, v = 2 * ex * _TH, 2 * ey * _TV
    den = max(0.05, math.sin(p) + v * math.cos(p))       # ray near the horizon -> clamp (never infinite)
    s = h / den
    return s * u, s * (math.cos(p) - v * math.sin(p))


def _scale(h, tilt):
    p = math.radians(min(90.0, max(20.0, -tilt)))
    return h / math.sin(p) * 2 * _TH, h / math.sin(p) ** 2 * 2 * _TV    # metres per picture unit at the centre (side, fwd)


R_SIDE, R_FWD = _scale(REF_H, REF_TILT)


def to_ref(ex, ey, h, tilt):
    """picture error -> 'reference picture units' (same meaning as the old error at 3.5 m / -60)."""
    h = max(1.0, min(8.0, h or REF_H))
    X, Y = ground(ex, ey, h, tilt)
    _, Y0 = ground(0.0, 0.0, h, tilt)
    return X / R_SIDE, -(Y - Y0) / R_FWD        # ey + = user low in the picture = behind -> keep the old sign


if __name__ == "__main__":
    ok = True
    a, b = to_ref(0.05, 0.05, 3.5, -60)
    ok &= abs(a - 0.05) < 0.002 and abs(b - 0.05) < 0.004             # reference = old numbers near the centre
    a2, _ = to_ref(0.05, 0.0, 2.5, -60); ok &= abs(a2 - 0.05 * 2.5 / 3.5) < 0.002   # lower = gentler (h / 3.5)
    a3, _ = to_ref(0.05, 0.0, 4.5, -60); ok &= a3 > 0.05                # higher = firmer
    _, top = to_ref(0.0, -0.3, 3.5, -60); _, bot = to_ref(0.0, 0.3, 3.5, -60)
    ok &= abs(top) > abs(bot)                                           # top of the picture = farther = bigger error
    _, d90 = to_ref(0.0, 0.1, 3.5, -90); ok &= d90 > 0                  # straight down works, same sign
    print(f"R_side {R_SIDE:.2f} m, R_fwd {R_FWD:.2f} m per picture unit (3.5 m, -60)")
    print(f"2.5 m: x0.05 -> {a2:.3f} | 4.5 m: x0.05 -> {a3:.3f} | top -0.3 -> {top:.3f}, bottom +0.3 -> {bot:.3f} | -90: {d90:.3f}")
    print("ground_err self-test:", "OK" if ok else "FAIL")
