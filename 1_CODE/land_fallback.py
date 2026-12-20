"""Land with the LEFT STICK DOWN when DJI Fly refuses the Land button (Nimer 21.12).

17.12 (Judaism & Archaeology building): twice the laptop said "Landing refused. Land by hand now." - DJI Fly ignored
the Land taps / its Landing Protection refused (11.12: 'Area under aircraft unsuitable for landing'), and the pilot
had to land by hand. On DJI drones the usual way past this is to keep the throttle (left stick) DOWN until the drone
touches down; the app's Land button is not needed. NOT CHECKED FOR THE NEO YET: check the DJI Neo / DJI Fly manual and
try it once low (~1 m), phone in hand, before using it in a test.

Use, after drone.land() returned "... LAND BY HAND ...":
    from land_fallback import stick_land
    r = stick_land(drone, clear_below=lambda: not someone_under())
Safety: it only goes DOWN (never sideways), pauses while someone is under the drone, stops at once on Esc
(stop_flag) or FORCE_LAND, and gives up after max_s seconds -> the pilot lands by hand.
"""
import time


def stick_land(drone, clear_below=None, max_s=20.0, up=-0.6, stop_flag=None, log=print, sleep=time.sleep, clock=time.time):
    """Hold the left stick down until DJI Fly shows the on-ground screen 3 times in a row. Returns a short text."""
    t0 = clock()
    landed_n = paused = 0
    try:
        while clock() - t0 < max_s:
            if stop_flag is not None and stop_flag():
                return "STICK LANDING stopped by the pilot - LAND BY HAND NOW"
            if clear_below is not None and not clear_below():
                drone.stop()                                   # someone under it: hover and wait
                paused += 1
                if paused == 1:
                    log("STICK LANDING paused: someone under the drone")
                sleep(0.1)
                continue
            drone.send_speeds(up=up)
            g = drone.landed_screen()
            landed_n = landed_n + 1 if g else 0
            if landed_n >= 3:
                return f"LANDED by holding the stick down ({clock() - t0:.1f} s)"
            sleep(0.1)
        return f"STICK LANDING: no touch-down after {max_s:.0f} s - LAND BY HAND NOW"
    finally:
        drone.stop()                                           # always release the sticks
