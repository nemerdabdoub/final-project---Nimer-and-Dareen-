"""
drone_interface.py (v3) - Project 3493
Thin interface layer: the rest of our code talks ONLY to this class.
Switching drone (Neo / Pro / other) = rewriting this one file.

Backend: DJIneo.py from https://github.com/Penkov-D/DJI-Neo-to-PC
(controls the DJI Fly app on an Android phone through scrcpy + ADB).
Put this file in the same folder as DJIneo.py, scrcpy.py and settings.txt.

WHAT CHANGED IN v5.1 (battery) AND v5
  battery_percent() reads the DRONE battery from the ring in the top bar of DJI Fly: the length of the coloured arc is
  the percentage (checked on 5 of your screenshots: 45, 46, 45, 44, 71 all read correctly, within 1%). It only looks at
  a picture that is already in memory, so it never slows a take-off or a flight.
  v5:
  takeoff() now LOOKS AT THE SCREEN: it waits until DJI Fly shows the Take Off circle, presses, then checks that
  the joysticks appeared (= the drone is in the air); if not, it presses once more. It tells you what happened
  instead of failing silently (the first hover attempt on 7.11 did nothing).
  land() does the TWO-STEP landing of DJI Fly (short tap on the small Land button, then hold the big Land circle on the confirmation screen), taps OK only if the dark "safe to land?" pop-up appears, and then checks that the red STOP screen appeared = the landing really started (v5.3).
  Tested on the real drone: starting it, get_frame(), close(), take-off from code, landing from code (7.11).
  The screen checks (Take Off circle / joysticks / pop-up) were tested on saved screenshots of your phone.
"""
import os
import time

import cv2
import numpy as np
import DJIneo


from force_land import requested as force_land_requested, clear as force_land_clear, report as force_land_report  # noqa: E402


class Drone:
    def __init__(self, settings_file=None, device=None):
        if settings_file is None:   # 11.12: ONE switch for every script: DJI_LAYOUT=fullscreen (run_with_adb.py --fullscreen)
            settings_file = "settings_fullscreen.txt" if os.environ.get("DJI_LAYOUT", "").lower() == "fullscreen" else "settings.txt"
        self._neo = DJIneo.DJIneo(device=device, settingsFile=settings_file)
        self._last_frame_time = None
        self._apply_layout()

    def _apply_layout(self):
        """11.12: FULL SCREEN layout (phone sideways, 2280 x 1080) when the settings say LAYOUT = fullscreen
        (settings_fullscreen.txt). Portrait (settings.txt) works exactly as before."""
        st = self._neo._settings
        self.fullscreen = str(st.get("LAYOUT", "portrait")).strip().lower() == "fullscreen"
        if self.fullscreen:
            self.RING_CENTER = (1831.5, 62.7)        # MEASURED 11.12 (circle fit, 3 frames): same ring size as portrait
            self.RING_REGION = (0, 130, 1500, 2000)  # top, bottom, left, right: ring + flight timer
        else:
            self.RING_CENTER = Drone.RING_CENTER
            self.RING_REGION = Drone.RING_REGION
        self._crop_lr = (int(st["VIDEO_LEFT"]), int(st["VIDEO_RIGHT"])) if "VIDEO_LEFT" in st and "VIDEO_RIGHT" in st else None
        self._mask = None
        if self.fullscreen:      # 11.12: grey over the app's buttons inside the picture (red record button, battery ring, red X)
            mp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fs_overlay_mask.png")
            m = cv2.imread(mp, cv2.IMREAD_GRAYSCALE)
            self._mask = None if m is None else m > 0
        try:                                         # the camera-tilt handle sits elsewhere in full screen
            import gimbal
            gimbal.HANDLE_X, gimbal.HANDLE_Y, gimbal.PX_PER_DEG = (186, 540, 10.0) if self.fullscreen else (55, 536, 11.4)
        except Exception:
            pass

    def auto_layout(self, frame=None):
        """11.12 (Dareen: 'make it autonomous'): look at the phone. If DJI Fly is in the OTHER layout than the settings,
        release the sticks and load the matching settings file - no human step. Returns a message if it switched, else None."""
        frame = self.screen() if frame is None else frame
        if frame is None or self.layout_problem(frame) is None:
            return None
        want_full = frame.shape[1] > frame.shape[0]
        self._neo.move(0.0, 0.0, 0.0, 0.0)           # sticks released before the stick positions change
        here = os.path.dirname(os.path.abspath(__file__))
        new = self._neo._DJIneo__parse_settings(os.path.join(here, "settings_fullscreen.txt" if want_full else "settings.txt"))
        for k in DJIneo.DJIneo.__REQUIRED_KEYS__:
            new[k] = int(new[k])
        self._neo._settings.clear()
        self._neo._settings.update(new)
        self._apply_layout()
        os.environ["DJI_LAYOUT"] = "fullscreen" if want_full else "portrait"   # 13.12: gimbal.py reads it at every drag
        msg = f"phone is in {'FULL SCREEN' if want_full else 'PORTRAIT'} -> switched to {'settings_fullscreen.txt' if want_full else 'settings.txt'}"
        print("[layout] " + msg, flush=True)
        return msg

    # ---- the drone battery, read from the ring in the top bar ---------------
    RING_CENTER = (758.0, 171.5)          # centre of the battery ring on this phone (1080 x 2280)
    RING_REGION = (112, 232, 690, 1030)   # top, bottom, left, right: ring + flight timer (saved as a small picture)

    def battery_crop(self, frame=None):
        """The small picture of the battery ring and the flight timer, or None."""
        frame = self.screen() if frame is None else frame
        if not self._screen_ok(frame):
            return None
        t, b, l, r = self.RING_REGION
        return frame[t:b, l:r].copy()

    def _ring_profile(self, frame):
        """For each degree around the ring (0 = top, clockwise): how coloured is the arc band (radius 27-34.5)?"""
        import math
        cx, cy = self.RING_CENTER
        prof = []
        for deg in range(360):
            th = math.radians(deg)
            best = 0
            for k in range(16):
                rad = 27 + 0.5 * k
                x = int(round(cx + rad * math.sin(th)))
                y = int(round(cy - rad * math.cos(th)))
                p = frame[y, x]
                best = max(best, int(p.max()) - int(p.min()))
            prof.append(best)
        return prof

    def battery_info(self, frame=None):
        """(percent or None, short text saying how it was read, or why not). Works on a picture already in memory (a few ms)."""
        frame = self.screen() if frame is None else frame
        if frame is None:
            return None, "no picture from the phone yet"
        if not self._screen_ok(frame):
            return None, f"the picture is too small ({frame.shape[1]}x{frame.shape[0]}, expected 1080x2280)"
        prof = sorted(self._ring_profile(frame))
        p95 = prof[int(0.95 * 359)]
        if p95 < 25:
            return None, f"no coloured ring found at the expected place (colour strength {p95}); is the ring on the screen?"
        thr = max(12, 0.4 * p95)
        coloured = [v > thr for v in self._ring_profile(frame)]
        if all(coloured):
            return 100, "full ring"
        count = sum(coloured)
        start = next((d for d in range(-15, 16) if coloured[d % 360]), None)
        if start is not None:                                        # normal case: one arc from the top, clockwise
            end = start
            while end < start + 360 and coloured[(end + 1) % 360]:
                end += 1
            if end - start + 1 >= count - 12:                        # the arc is one piece
                pct = round((end - 4.6) / 3.6)                       # fitted on 44, 45, 46 and 71 percent
                if 1 <= pct <= 100:
                    return pct, f"arc end {end} deg"
        pct = round((count - 12) / 3.6)                              # fallback: total coloured angle
        if 1 <= pct <= 100:
            return pct, f"estimated from the total coloured angle ({count} deg); check the picture"
        return None, f"the ring looks odd ({count} coloured degrees); check the picture"

    def battery_percent(self, frame=None):
        """Drone battery in percent, or None."""
        return self.battery_info(frame)[0]

    def describe_screen(self, frame=None):
        """A short human description of what DJI Fly is showing, for messages."""
        frame = self.screen() if frame is None else frame
        if not self._screen_ok(frame):
            return "no readable picture from the phone"
        if self.popup_visible(frame):
            return "the 'safe to land?' pop-up"
        if self.stop_screen_visible(frame):
            return "the red STOP (landing) screen"
        if self.land_confirm_visible(frame):
            return "the Land confirmation screen (tap 'Back' on the phone)"
        if self.on_ground_ready(frame):
            return "the ground screen with the Take Off circle"
        if self.in_flight_ui(frame):
            return "the in-flight screen with the joysticks (the drone seems to be in the air)"
        return "a screen I do not recognise (is DJI Fly in front, in Manual Control, with the drone connected?)"

    # ---- 1. take off / 2. land ------------------------------------------
    # ---- reading the screen: where are we in the app? --------------------
    GROUND_POINTS = ((440, 1447), (640, 1447), (539, 1560))   # inside the white Take Off circle (brightness 255 on the ground)
    GROUND_OUTSIDE = ((250, 1447), (830, 1447))              # just outside the circle: the grey panel (242)
    FLIGHT_POINTS = ((150, 1519), (950, 1519))                # inside the two joystick circles (brightness about 220 in the air)

    def _patch(self, frame, x, y):
        return float(frame[y - 6:y + 7, x - 6:x + 7].mean())

    def _screen_ok(self, frame):
        if frame is None:
            return False
        if self.fullscreen:
            return frame.shape[1] >= 2000 and frame.shape[0] >= 1000
        return frame.shape[0] >= 1570 and frame.shape[1] >= 960

    def layout_problem(self, frame=None):
        """11.12 SAFETY: the stick positions come from the settings file. If the phone is in the OTHER layout (portrait vs full
        screen), every stick touch lands in the wrong place. Returns a text if they do not match, else None."""
        frame = self.screen() if frame is None else frame
        if frame is None:
            return None
        h, w = frame.shape[:2]
        if self.fullscreen and h > w:
            return "the phone is in PORTRAIT but the settings are FULL SCREEN - turn DJI Fly to full screen or run without --fullscreen"
        if not self.fullscreen and w > h:
            return "the phone is in FULL SCREEN but the settings are PORTRAIT - leave full screen or run with --fullscreen"
        return None

    # ---- full screen (11.12): spots MEASURED on the 11.12 screen recordings (fs_ref frames in 3_EVIDENCE/2026-12-11) ----
    FS_ARROWS = ((1790, 644), (1790, 954), (1636, 796), (1944, 796))  # white arrows of the right stick (only in the air)
    FS_ICON = (432, 222)                                               # Take Off / Land icon (white glyph); yellow while its box is open
    FS_BOX = ((900, 300), (900, 820))                                  # inside the dark Take Off / Land box
    FS_HOLD = (1195, 410)                                              # big circle of both boxes (Take Off 434, Land 394, r 147)

    def _white(self, frame, x, y, r=20):
        p = frame[y - r:y + r, x - r:x + r]
        return float((p.min(2) > 215).mean())

    def _fs_arrows(self, frame):
        return sum(0.15 <= self._white(frame, x, y) <= 0.60 for x, y in self.FS_ARROWS)

    def _dimmed(self, frame):
        return float((cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) < 70).mean()) >= 0.80

    def _fs_box(self, frame):
        """the dark Take Off / Land box with its big circle (screen NOT dimmed around it)"""
        for x, y in self.FS_BOX:
            b, g, r = frame[y - 6:y + 7, x - 6:x + 7].reshape(-1, 3).mean(0)
            if not (22 <= g <= 60 and abs(b - r) < 12):
                return False
        # the big circle is GREY (~140; white only where the finger dot is) -> a spot in its lower half, inside both circles
        # 16.12 FLIGHT: the LAND box circle is darker (~82) than the Take Off circle (~140); box itself ~38 -> threshold 60
        return self._patch(frame, 1195, 480) >= 60 and not self._dimmed(frame)

    def landed_screen(self, frame=None):
        """after a landing: portrait = the Take Off circle is back; full screen = the stick arrows are gone (the dark-light
        banner can hide the icon after landing, so the icon is not needed here). None: unreadable."""
        frame = self.screen() if frame is None else frame
        if not self._screen_ok(frame):
            return None
        if not self.fullscreen:
            return self.on_ground_ready(frame)
        return self._fs_arrows(frame) == 0 and not self._dimmed(frame) and not self._fs_box(frame)

    def on_ground_ready(self, frame=None):
        """True: the Take Off circle is showing. False: it is not. None: the screen cannot be read."""
        frame = self.screen() if frame is None else frame
        if not self._screen_ok(frame):
            return None
        if self.fullscreen:
            return (self._fs_arrows(frame) == 0 and not self._dimmed(frame) and not self._fs_box(frame)
                    and 0.12 <= self._white(frame, *self.FS_ICON, r=22) <= 0.45)
        inside = all(self._patch(frame, x, y) >= 250 for x, y in self.GROUND_POINTS)
        outside = all(self._patch(frame, x, y) < 250 for x, y in self.GROUND_OUTSIDE)      # a plain white page must not count
        return inside and outside

    def in_flight_ui(self, frame=None):
        """True if both joysticks are on the screen (the drone is in the air). None: the screen cannot be read."""
        frame = self.screen() if frame is None else frame
        if not self._screen_ok(frame):
            return None
        if self.fullscreen:
            return self._fs_arrows(frame) >= 3
        return all(150 <= self._patch(frame, x, y) < 232 for x, y in self.FLIGHT_POINTS)

    # ---- 1. take off / 2. land ------------------------------------------
    def takeoff(self, wait_ready=10.0, verify=6.0, tries=2, log=None):
        """Wait for the Take Off circle (and SAY what the phone shows while waiting), press and hold it, check that the joysticks
        appear, retry once. Returns what happened."""
        self.stop()
        self.auto_layout()
        bad = self.layout_problem()
        if bad:
            return "NOT STARTED (nothing pressed): " + bad
        t0 = time.time()
        ready = self.on_ground_ready()
        while ready is None and time.time() - t0 < 3.0:            # no picture yet: give it up to 3 s
            time.sleep(0.3)
            ready = self.on_ground_ready()
        if ready is not None:
            last = 0.0
            while not ready and time.time() - t0 < wait_ready:
                if log is not None and time.time() - last >= 2.5:
                    log(f"waiting for the Take Off circle ... the phone shows: {self.describe_screen()}")
                    last = time.time()
                time.sleep(0.5)
                ready = self.on_ground_ready()
            if not ready:
                return ("NOT STARTED: DJI Fly is not showing the Take Off circle. The phone shows: " + self.describe_screen() +
                        ". Nothing was pressed. Fix the phone screen (Manual Control, 'Takeoff permitted') and run it again.")
        for attempt in range(1, tries + 1):
            if self.fullscreen:                                    # 11.12: tap the icon -> dark box -> HOLD the big circle
                st = self._neo._settings
                self._hold(int(st["TAKEOFF_X"]), int(st["TAKEOFF_Y"]), 0.3)
                t_box = time.time() + 3.0
                while time.time() < t_box and not self.land_confirm_visible():
                    time.sleep(0.3)
                self._hold(int(st.get("TAKEOFF_HOLD_X", 1196)), int(st.get("TAKEOFF_HOLD_Y", 434)), 3.5)
            else:
                self._neo.takeoff()                                # press and hold the Take Off button (3 s)
            if ready is None:
                return "take-off button pressed (the screen could not be read, so it was not checked)"
            end = time.time() + verify
            while time.time() < end:
                time.sleep(0.4)
                if self.in_flight_ui():
                    return f"took off (attempt {attempt})"
        return f"NO TAKE-OFF SEEN after {tries} tries. The phone shows: {self.describe_screen()}. Check the app, or hold Take Off by hand."

    def _hold(self, x, y, seconds):
        dev = self._neo._device
        pid = self._neo._pointerID_general
        dev.touchDown(pid, x, y)
        end = time.time() + seconds
        while time.time() < end:
            dev.touchMove(pid, x, y)
            time.sleep(0.1)
        dev.touchUp(pid, x, y)

    # ---- the "safe to land?" pop-up -------------------------------------
    POPUP_POINTS = ((240, 1070), (300, 1345), (800, 1345))   # three spots inside the dark pop-up (text area, Cancel, OK)
    POPUP_MAX_BRIGHTNESS = 80                                 # pop-up about 37; normal screens 150-242

    def screen(self):
        """The whole phone screen as an image (BGR), or None."""
        return self._neo._device.getLastFrame()

    def popup_visible(self, frame=None):
        """True if the dark 'safe to land?' pop-up is on the screen."""
        frame = self.screen() if frame is None else frame
        if frame is None or self.fullscreen:      # full screen: modal_popup() handles every pop-up
            return False
        h, w = frame.shape[:2]
        for x, y in self.POPUP_POINTS:
            if y + 7 > h or x + 7 > w:
                return False
            if float(frame[y - 6:y + 7, x - 6:x + 7].mean()) >= self.POPUP_MAX_BRIGHTNESS:
                return False
        return True

    def modal_popup(self, frame=None):
        """11.12: any DJI Fly text pop-up that DIMS the whole screen (portrait or full screen), e.g. 'Area under aircraft
        unsuitable for landing ... OK' or 'Make sure landing area is safe before landing  Cancel | OK'. Returns (x, y) of
        the OK text (the right-most button on the lowest text line) or None. Refuses pop-ups with a big WHITE button
        ('Aircraft disconnected - Reconnect / Back to Homepage') so it never taps those.
        Checked on 11.12: 262 saved phone screens + 2 screen recordings -> every landing pop-up found, OK within 1 px
        of the hand measurement, 0 taps on take-off/land circles."""
        frame = self.screen() if frame is None else frame
        if frame is None:
            return None
        g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        H, W = g.shape
        if (g < 70).mean() < 0.80 or (g > 220).mean() > 0.015:
            return None
        cx0, cx1 = int(W * 0.2), int(W * 0.8)
        band = g[:, cx0:cx1] > 170
        rows = np.where(band.sum(1) > 3)[0]
        rows = rows[(rows > H * 0.15) & (rows < H * 0.92)]
        if len(rows) < 8:
            return None
        groups, start = [], rows[0]
        for r0, r1 in zip(rows[:-1], rows[1:]):
            if r1 - r0 > 12:
                groups.append((start, r0))
                start = r1
        groups.append((start, rows[-1]))
        if len(groups) < 2:
            return None
        y0, y1 = groups[-1]
        cols = np.where(band[y0:y1 + 1].any(0))[0] + cx0
        clusters, c0 = [], cols[0]
        for a_, b_ in zip(cols[:-1], cols[1:]):
            if b_ - a_ > 60:
                clusters.append((c0, a_))
                c0 = b_
        clusters.append((c0, cols[-1]))
        x0, x1 = clusters[-1]
        x, y = int((x0 + x1) / 2), int((y0 + y1) / 2)
        if abs(x - W / 2) > 0.25 * W or not (0.25 * H < y < 0.80 * H):
            return None                       # 11.12 guard: fading frames gave taps ON THE STICKS (573,967)/(1790,950)
        return x, y

    STOP_POINTS = ((420, 1500), (660, 1500), (540, 1590))     # inside the red STOP circle of the landing screen

    def stop_screen_visible(self, frame=None):
        """True if the red STOP circle of the landing screen is showing (the landing has started). None: the screen cannot be read."""
        frame = self.screen() if frame is None else frame
        if not self._screen_ok(frame):
            return None
        if self.fullscreen:        # 11.12: full screen has no STOP screen; a red X 'Tap to cancel landing' top-left instead
            x, y = int(self._neo._settings.get("LAND_CANCEL_X", 427)), int(self._neo._settings.get("LAND_CANCEL_Y", 214))
            b, g, r = (float(v) for v in frame[y - 6:y + 7, x - 6:x + 7].reshape(-1, 3).mean(0))
            return r > 190 and r > 1.3 * g and r > 1.3 * b
        for x, y in self.STOP_POINTS:
            b, g, r = (float(v) for v in frame[y - 6:y + 7, x - 6:x + 7].reshape(-1, 3).mean(0))   # frames are BGR
            if not (r > 70 and r > 2.5 * g and r > 2.5 * b):
                return False
        return True

    CONFIRM_OUTSIDE = ((250, 1322), (830, 1322))              # just outside the big circle: the grey panel
    CONFIRM_POINTS = ((440, 1322), (640, 1322), (540, 1420))   # inside the big white "Land" circle of the confirmation screen

    def land_confirm_visible(self, frame=None):
        """True if the confirmation screen is showing (big white Land circle, 'Tap and hold to land'). None: screen unreadable."""
        frame = self.screen() if frame is None else frame
        if not self._screen_ok(frame):
            return None
        if self.fullscreen:
            return self._fs_box(frame)
        inside = all(self._patch(frame, x, y) >= 252 for x, y in self.CONFIRM_POINTS)
        outside = all(self._patch(frame, x, y) < 250 for x, y in self.CONFIRM_OUTSIDE)
        return inside and outside

    def land(self, hold_big=3.0, retries=2):
        """11.12: DJI Landing Protection can REFUSE a landing ('Area under aircraft unsuitable for landing' - only OK; 3x in a
        row in the dorm). Then the drone just keeps hovering. So: try, and if no landing started after a pop-up, try again in
        place (no blind sliding - a wall or bed may be next to it), up to `retries` more times; then say LAND BY HAND."""
        r = self._land_once(hold_big)
        n = 1
        while n <= retries and "NO LANDING STARTED" in r and "pop-up seen" in r:
            time.sleep(1.5)
            n += 1
            r = f"try {n}: " + self._land_once(hold_big)
        if "NO LANDING STARTED" in r or "did not appear" in r:
            r += " | LANDING REFUSED - LAND BY HAND NOW"
        return r

    def _land_once(self, hold_big=3.0):
        """Landing in DJI Fly is TWO steps (seen on 7.11): 1) a short tap on the small Land button opens a confirmation screen
        with a big white Land circle; 2) press and HOLD that big circle. Then a pop-up 'Make sure landing area is safe' may
        appear: tap OK only if it does. Finally check that the red STOP screen (landing started) appeared.
        Returns a short text saying exactly what happened."""
        self.stop()
        self.auto_layout()
        s = self._neo._settings
        already = self.land_confirm_visible()                                     # 17.12: the Land screen was ALREADY open
        if not already:                                                           # (a touch opened it in flight) -> a tap
            self._hold(int(s["LAND_X"]), int(s["LAND_Y"]), 0.3)                   # would CLOSE it again -> go straight to hold
        readable, seen = True, bool(already)
        t_end = time.time() + (0.0 if already else 3.0)
        while time.time() < t_end:
            time.sleep(0.3)
            c = self.land_confirm_visible()
            if c is None:
                readable = False
                time.sleep(1.0)
                break
            if c:
                seen = True
                break
        if readable and not seen:
            return "the Land confirmation screen did not appear after the tap - nothing else was pressed. Hold Land by hand"
        bx = int(s.get("LAND_HOLD_X", self.FS_HOLD[0] if self.fullscreen else 540))
        by = int(s.get("LAND_HOLD_Y", self.FS_HOLD[1] if self.fullscreen else 1322))
        self._hold(bx, by, hold_big)                                              # step 2: hold the big Land circle
        # now watch the screen closely (every 0.15 s, up to 8 s): at 0.6 m the whole descent lasts only 1-2 seconds
        popup_text, taps, last_mp = "no pop-up seen", 0, None
        saw_stop = saw_ground = False
        landed_n = 0
        refused_after_stop = False
        unreadable = False
        t_end = time.time() + 20.0   # 8.12: shiny hall floor -> DJI asks 'safe to land?' again and again; 11.12: up to touch-down
        while time.time() < t_end:
            time.sleep(0.15)
            frame = self.screen()
            if not self._screen_ok(frame):
                unreadable = True
                break
            if time.time() - getattr(self, "_land_dbg_t", 0) > 0.5:          # 11.12: save the phone screen every 0.5 s while
                self._land_dbg_t = time.time()                                # landing -> see the 'area' pop-up we did not catch
                try:
                    import cv2, os
                    dd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "3_EVIDENCE", time.strftime("%Y-%m-%d"), "land_debug")
                    os.makedirs(dd, exist_ok=True)
                    cv2.imwrite(os.path.join(dd, time.strftime("%H%M%S_") + f"{int(time.time() * 10) % 10}.jpg"), cv2.resize(frame, (frame.shape[1] // 2, frame.shape[0] // 2)))
                except Exception:
                    pass
            mp = self.modal_popup(frame) if taps < 4 else None
            same = mp is not None and last_mp is not None and abs(mp[0] - last_mp[0]) < 25 and abs(mp[1] - last_mp[1]) < 25
            last_mp = mp
            if same:                                       # 11.12: dimmed pop-up seen 2 frames in a row at one spot -> tap OK
                last_mp = None
                self._hold(mp[0], mp[1], 0.2)
                taps += 1
                popup_text = f"pop-up seen, tapped OK x{taps} at {mp}"
                continue
            if taps < 4 and self.popup_visible(frame):
                ok = (s.get("LAND_OK_X"), s.get("LAND_OK_Y"))
                if ok[0] is None or ok[1] is None:
                    popup_text = "pop-up seen, but LAND_OK_X / LAND_OK_Y are missing in settings.txt - tap OK by hand"
                    break
                self._hold(int(ok[0]), int(ok[1]), 0.2)
                taps += 1
                popup_text = f"pop-up seen, tapped OK x{taps}"
                continue
            if self.stop_screen_visible(frame):
                saw_stop = True      # 11.12: do NOT stop watching - DJI showed 'landing started' and THEN refused (recording)
                refused_after_stop = False
                continue
            if saw_stop and mp is not None:
                refused_after_stop = True
            landed_n = landed_n + 1 if self.landed_screen(frame) else 0           # 11.12: 3 checks in a row (~0.5 s) - pop-up
            if landed_n >= 3:                                                     # fade frames looked 'landed' for one frame
                saw_ground = True
                break
        if unreadable:
            return popup_text + "; (the screen cannot be read, so the start of the landing was not checked)"
        if saw_ground:
            return popup_text + ("; LANDED (landing screen seen, then on the ground)" if saw_stop else
                                 "; LANDED (on the ground - the landing screen was too short to see)")
        if saw_stop and not refused_after_stop and "pop-up seen" not in popup_text:
            return popup_text + "; LANDING STARTED (still descending after 20 s - watch it)"
        return popup_text + "; NO LANDING STARTED - DJI refused or nothing happened - hold Land by hand now"

    # ---- FORCE LAND (Nimer 25.11): /force_land or FORCE_LAND.bat creates the file 1_CODE/FORCE_LAND. Every running script
    # checks it here on each frame / command: sticks released, landing started, and all later stick commands are ignored.
    _force_landed = False

    def _check_force_land(self):
        if self._force_landed:
            return True
        if not force_land_requested():
            return False
        self._force_landed = True
        force_land_clear()
        print("\n!!! FORCE LAND requested - releasing sticks and landing !!!", flush=True)
        try:
            result = self.land()
        except Exception as e:                       # never let the emergency path crash silently
            result = f"land() failed: {e} - HOLD LAND BY HAND NOW"
        print(f"!!! FORCE LAND: {result}", flush=True)
        force_land_report(result)
        return True

    # ---- 3. send speeds -------------------------------------------------
    def send_speeds(self, forward=0.0, right=0.0, up=0.0, yaw_cw=0.0):
        """All values -1..1 = virtual-stick deflection (NOT m/s).
        Keep them small (0.2-0.3) in early tests."""
        if self._check_force_land():
            return                                   # after a force land, no stick command reaches the drone
        self._neo.move(yaw_cw, up, right, forward)   # DJIneo order: rcw, du, lr, bf

    def stop(self):
        """Release all sticks -> drone hovers in place."""
        self._neo.move(0.0, 0.0, 0.0, 0.0)

    # ---- 4. get frame ---------------------------------------------------
    def get_frame(self):
        """Latest video frame (numpy BGR image) or None if not ready."""
        self._check_force_land()
        self.auto_layout()                     # 11.12: phone turned between portrait / full screen -> follow it by itself
        frame = self._neo.getFrame()
        if frame is not None and self._crop_lr is not None:     # full screen: cut the black side edges (lab code cuts rows only)
            frame = frame[:, self._crop_lr[0]:self._crop_lr[1]].copy()
            if self._mask is not None:
                if self._mask.shape != frame.shape[:2]:
                    self._mask = cv2.resize(self._mask.astype("uint8"), (frame.shape[1], frame.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
                frame[self._mask] = 128          # grey: saturation 0 -> never turban colour; 13.12: ONLY the coloured buttons (red record button, battery ring, top icons) = 2.3 %; knobs + text not greyed (no turban colour, measured on 5 screens)
        if frame is not None:
            self._last_frame_time = time.time()
        return frame

    def height(self):
        """11.12: drone height H in metres read from the FULL-SCREEN DJI Fly text (Windows OCR, ~50-80 ms; 93/98 = 95 % reads
        on the 11.12 recordings). H = above the TAKE-OFF point. None in portrait (no H there) or when unreadable."""
        if not self.fullscreen:
            return None
        if getattr(self, "_hr", None) is None:
            try:
                from h_reader import HReader
                self._hr = HReader()
            except Exception:
                self._hr = False
        return self._hr.read(self.screen()) if self._hr else None

    # ---- 5. get state ---------------------------------------------------
    def get_state(self):
        """The lab library gives no telemetry (battery, altitude, position).
        For now we only report link health."""
        age = None if self._last_frame_time is None else time.time() - self._last_frame_time
        return {"last_frame_age_s": age}

    # ---- cleanup --------------------------------------------------------
    def close(self):
        try:
            self.stop()
        finally:
            self._neo.destroy()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


# ---- rehearsal on the computer (Nimer's "simulate first" idea, 25.11): set DRONE_SIM=<video> -> every script gets the
# simulated drone from sim_drone.py instead of the real one. Empty / unset = the real drone (nothing changes).
import os as _os
if _os.environ.get("DRONE_SIM"):
    from sim_drone import SimDrone as Drone  # noqa: F811,E402
