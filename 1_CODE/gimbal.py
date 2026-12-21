"""
gimbal.py - Project 3760: tilt the DJI Neo camera (1-axis gimbal) from the laptop, through ADB drags on DJI Fly.

Found 25.11 with the drone on the table (A3b): in DJI Fly's camera view there is a handle ( ^ = v ) on the LEFT of the live
picture. Dragging it UP tilts the camera up, DOWN tilts it down; the angle shows on a scale while dragging (green dot at 0).
  * range: -90 deg (straight down) ... about +50 deg (up)
  * about 11.4 phone pixels of drag per degree (portrait screen 1080 x 2280, handle at x=55, y=536)
  * the angle is NOT read back by code yet -> tilt_to() first drives to the -90 stop (always the same), then up by a known
    number of degrees. tilt_by() moves relative to wherever it is.
NOTE: measured in the PORTRAIT layout of DJI Fly. If the flight screen is in LANDSCAPE, the handle moves (left side, middle
height) -> re-measure (python gimbal.py calibrate) before using it in flight.
REMOVE THE GIMBAL GUARD before tilting.

  python gimbal.py to -30      camera to -30 deg (looking down 30 deg, e.g. "from above" filming)
  python gimbal.py by 10       10 deg further up (negative = down)
  python gimbal.py level       back to 0 deg
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ADB = os.path.join(HERE, "adb.exe")
PORTRAIT = (55, 536, 11.4)          # handle x, y (phone pixels), drag px per degree - measured 25.11
FULLSCREEN = (186, 540, 10.0)       # 11.12 MEASURED in full screen (--gimbal): 150 px = 15 deg; < ~30 px does nothing


def _phone_rotation():
    """13.12 SAFEGUARD: ask the PHONE how it is turned right now (0 = portrait, 1/3 = sideways). ~0.2 s. None if unknown.
    Shelf test 13.12: the phone was turned at the start, DJI_LAYOUT still said full screen -> 5 drags at the wrong spot."""
    try:
        out = subprocess.run([ADB, "shell", "dumpsys", "input"], capture_output=True, text=True, timeout=2).stdout
        for line in out.splitlines():
            if "SurfaceOrientation:" in line:
                return int(line.split(":")[1])
    except Exception:
        pass
    return None


def _handle(live=False):
    """13.12 BUG FIX: the layout is read at EVERY drag (drone_interface.auto_layout sets DJI_LAYOUT when the phone turns).
    Before, it was read once at import -> in full screen the drag went to the PORTRAIT spot (wrong place on the screen).
    live=True (every real drag): the PHONE's own rotation wins over DJI_LAYOUT (which is only updated when a picture is read)."""
    if live:
        r = _phone_rotation()
        if r is not None:
            return FULLSCREEN if r in (1, 3) else PORTRAIT
    return FULLSCREEN if os.environ.get("DJI_LAYOUT", "").lower() == "fullscreen" else PORTRAIT


HANDLE_X, HANDLE_Y, PX_PER_DEG = _handle()   # kept for old scripts that read them
MAX_DRAG = 285                      # one drag at a time (stays on the screen)
MIN_DEG, MAX_DEG = -90, 50


def _drag(dy, ms=1500):
    """dy < 0 = drag up = camera up"""
    hx, hy, _ = _handle(live=True)
    subprocess.run([ADB, "shell", "input", "swipe", str(hx), str(hy), str(hx), str(int(hy + dy)),
                    str(ms)], check=True)
    time.sleep(0.3)


def tilt_by(deg, ms=1500, max_drag=None):
    """move the camera deg degrees (+ up, - down), relative. ms = duration of one drag (10.12: 700 for follow nudges).
    max_drag: longest single drag in px (13.12: two-view uses ONE long drag - the shelf test measured 5.3 s for 2 drags)"""
    px = -deg * _handle(live=True)[2]
    lim = max_drag or MAX_DRAG
    while abs(px) > 1:
        step = max(-lim, min(lim, px))
        _drag(step, ms)
        px -= step


def tilt_to(deg, fast=False):
    """absolute: to the -90 stop first, then up to deg.
    19.12 late FAST (Dareen: the start took ~14 s): 4 quick drags down (4 x 25 = 100 deg: enough from any start angle up to
    +10 deg - the Neo starts at 0 or where the last flight left it, -60 / -90) at 0.5 s each, and the way up at 0.6 s per drag.
    ~5 s instead of ~14 s. NOT yet checked on the drone: table test first (python gimbal.py to -60 --fast, read the angle)."""
    deg = max(MIN_DEG, min(MAX_DEG, deg))
    t0 = time.time()
    for _ in range(4 if fast else 5):     # 5 x 25 deg > 140 deg = surely at the bottom stop
        _drag(MAX_DRAG, 500 if fast else 1500)
    tilt_by(deg - MIN_DEG, ms=600 if fast else 1500)
    return time.time() - t0


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "to":
        print(f"took {tilt_to(float(a[1]), fast='--fast' in a):.1f} s - now READ the angle on the DJI Fly scale (drag the handle 1 px)")
    elif a[0] == "by":
        tilt_by(float(a[1]))
    elif a[0] == "level":
        tilt_to(0)
    else:
        sys.exit(__doc__)
    print("done")
