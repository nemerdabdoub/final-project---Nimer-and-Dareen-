"""Make the FLIGHT DAY MISSION BOOK (8.12; replaces the 7.12 film kit): the whole filming day, one card per mission
(why / start / pilot / walker / camera / saved / done when / if it fails), timeline, roles, battery plan, floor marks,
side camera, solo rehearsal. Missions are read from flight_day.py and moves from session.py, so the book always matches.
  python make_film_kit.py   -> 4_DOCUMENTS/FLIGHT_DAY_MISSION_BOOK.docx (+ .pdf if Word) + FILM_KIT_floor.png
Run with the system python (has python-docx + matplotlib).
"""
import ast
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "4_DOCUMENTS"
PNG = DOCS / "FILM_KIT_floor.png"
START_M, STEP_M = 4.0, 0.7          # user starts 4 m from the drone; one normal step ~0.7 m


def cues():
    t = ast.parse((HERE / "session.py").read_text(encoding="utf-8"))
    for n in t.body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "CUES":
            return ast.literal_eval(n.value)
    raise SystemExit("CUES not found in session.py")


def floor_png():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7.2, 8.6))
    ax.add_patch(plt.Rectangle((-2.5, -1.0), 5.0, 8.0, fill=False, ls="--", lw=1.2, color="grey"))
    ax.text(0, 7.15, "free floor needed: about 5 m wide x 8 m long (no walls, no people inside)", ha="center",
            fontsize=9, color="grey")
    # drone
    ax.plot(0, 0, marker="^", ms=18, color="tab:blue")
    ax.text(0.25, -0.35, "D = drone take-off\n(camera looks UP the page)", fontsize=9, color="tab:blue")
    ax.plot([0, 0], [0.35, 3.6], color="tab:blue", lw=0.8, ls=":")
    # user marks
    y = START_M
    marks = [("S", 0, y, "START (4 m)")]
    for i in range(3):
        marks.append((f"A{i+1}", 0, y + STEP_M * (i + 1), ""))
    ya = y + 3 * STEP_M
    for i in range(3):                                   # user's RIGHT = page LEFT (user faces the drone, down the page)
        marks.append((f"R{i+1}", -STEP_M * (i + 1), ya, ""))
    for x, yy, lab, sub in [(m[1], m[2], m[0], m[3]) for m in marks]:
        ax.plot(x, yy, marker="X", ms=12, color="tab:red")
        ax.text(x + 0.12, yy + 0.12, lab, fontsize=11, weight="bold", color="tab:red")
        if sub:
            ax.text(x + 0.35, yy - 0.25, sub, fontsize=9, color="tab:red")
    ax.annotate("", xy=(0, ya), xytext=(0, y), arrowprops=dict(arrowstyle="->", color="tab:red"))
    ax.annotate("", xy=(-3 * STEP_M, ya - 0.25), xytext=(0, ya - 0.25), arrowprops=dict(arrowstyle="->", color="tab:red"))
    ax.annotate("", xy=(0, ya + 0.35), xytext=(-3 * STEP_M, ya + 0.35), arrowprops=dict(arrowstyle="->", color="green"))
    ax.text(-2.35, ya - 0.8, "steps 4-6:\nto the USER's right", fontsize=8.5, color="tab:red")
    ax.text(-1.6, ya + 0.5, "steps 7-9: back LEFT on the same marks (R2, R1, A3)", fontsize=8.5, color="green")
    ax.text(0.2, (y + ya) / 2, "steps 1-3: AWAY\nfrom the drone", fontsize=8.5, color="tab:red")
    # side camera
    ax.plot(2.3, 3.0, marker="s", ms=13, color="black")
    ax.text(1.05, 2.35, "C = tripod side camera\n2.5 m to the side, 1.2 m high,\nsees D and S..A3 together", fontsize=8.5)
    # from above
    ax.plot(0, 2.5, marker="o", ms=8, color="purple")
    ax.text(-2.4, 2.1, "FROM ABOVE only: S' = start 2.5 m\n(ceiling >= 4 m!)", fontsize=8.5, color="purple")
    ax.set_xlim(-2.8, 2.8)
    ax.set_ylim(-1.3, 7.5)
    ax.set_aspect("equal")
    ax.set_xlabel("metres (tape marks on the floor: X = tape cross)")
    ax.grid(alpha=0.25)
    ax.set_title("FLOOR MARKS - Gabi's ladder (view from the ceiling)", fontsize=12, weight="bold")
    fig.tight_layout()
    fig.savefig(PNG, dpi=160)
    plt.close(fig)


WHY = {  # Gabi's ask / why each mission is on the day
    "check": "Nothing breaks in the air because of a cable or a closed app.",
    "ground": "Camera tilt works and a frozen picture is caught (safety) - before anything flies.",
    "ladder": "GABI 7.12: 'first stability' - hover still 1 min, then one step at a time, the drone really follows.",
    "above_hand": "GABI 7.12: 'hold it high and walk around' - is the user still recognised from above? No flying risk.",
    "ladder_above": "GABI 7.12: 'it stands above' - the same ladder with the drone high and the camera down.",
    "runA": "Today's full follow run = the baseline (out-of-view time, FOLLOWING %).",
    "runB": "Same walk + the improvements (profile B) -> A vs B = measured gain, not a feeling.",
    "outframe": "R2: the user leaves the picture - does the drone find him again, and how fast?",
    "manual": "R3/R7: crossings (ID swaps), from above walking, delay x10, turn speed - footage for later analysis.",
    "results": "The numbers of the day, printed before we pack.",
}
FIX = {
    "check": "Fix the line it names (cable, DJI Fly open, drone on). Still red after 3 min -> stop the day.",
    "ground": "Tilt fails -> note it, fly anyway with the camera level (no auto-tilt in RUN B).",
    "ladder": "Wobble / drift > 1 m -> Esc, land, note it (that IS a result). Repeat ONCE only if we know why.",
    "above_hand": "User not found from above -> note it; still fly mission 5 (the numbers will show it).",
    "ladder_above": "Ceiling < 4 m -> SKIP. Too close to the ceiling -> Esc. Repeat ONCE only if we know why.",
    "runA": "Lost him -> keep walking the card; the program keeps going. Wrong person -> Esc, note it.",
    "runB": "Same as RUN A.",
    "outframe": "Not found in 10 s -> Esc, land by hand, note it.",
    "manual": "Skip any part that has no helpers; crossings need 2-3 people.",
    "results": "No table -> tell Claude 'flight day done', it is made at home.",
}
SIDE = {"ladder", "ladder_above", "runA", "runB", "outframe"}   # side camera rolls in these


def main():
    import sys
    from docx import Document
    from docx.shared import Pt, Cm, RGBColor
    sys.path.insert(0, str(HERE))
    import flight_day as FD
    c = cues()
    floor_png()
    d = Document()
    for s in d.sections:
        s.left_margin = s.right_margin = Cm(1.5)
        s.top_margin = s.bottom_margin = Cm(1.1)
    st = d.styles["Normal"]
    st.font.name, st.font.size = "Calibri", Pt(10.5)

    def bullets(items):
        for r in items:
            d.add_paragraph(r, style="List Bullet")

    def table(head, rows, style="Light Grid Accent 1", widths=None):
        t = d.add_table(rows=1, cols=len(head))
        t.style = style
        t.autofit = False
        for cell, h in zip(t.rows[0].cells, head):
            cell.text = h
        for row in rows:
            for cell, v in zip(t.add_row().cells, row):
                cell.text = str(v)
        if not any(head):
            t._tbl.remove(t.rows[0]._tr)
        if widths:
            for row in t.rows:
                for cell, w in zip(row.cells, widths):
                    cell.width = Cm(w)
        return t

    # ---- page 1: the day at a glance ---------------------------------------------------------------------------
    d.add_heading("FLIGHT DAY - MISSION BOOK (full filming day)", 0)
    d.add_paragraph("FLIGHT_DAY.bat runs the day: Enter = start mission, S = skip, I = park an idea, Q = end. "
                    "This book = WHO does WHAT. "
                    "Date: ________   Place: ________________   Ceiling: ____ m")
    d.add_heading("Roles (write the names now, not on the day)", 2)
    table(["Role", "Name", "Does"], [
        ["PILOT", "", "Laptop + DJI phone in hand all the time. Presses the keys. Esc = hover, FORCE_LAND.bat = land."],
        ["WALKER", "", "Turban on, walking card in hand, does the moves on the beeps. Nothing else."],
        ["SIDE CAMERA", "", "S24 Ultra on the tripod at C (floor page). Start/stop + slate + rename files."],
        ["HELPERS (2-3)", "", "Only mission 4 (hold the drone high) and mission 9 (cross between drone and walker)."]], widths=[3.2, 3.5, 11.3])
    d.add_heading("Timeline", 2)
    clock, rows = 20, [["0:00", "SET-UP: tape the marks, tripod at C, laptop + charger, batteries B1-B3 checked", "20", "-", "-"]]
    bat = {"ladder": "B1", "ladder_above": "B1 (<60 % -> B2)", "runA": "B2", "runB": "B3", "outframe": "B1 recharged",
           "manual": "any charged"}
    for key, title, *_ in FD.STEPS:
        m = FD.BUDGET.get(key, 5)
        rows.append([f"{clock // 60}:{clock % 60:02d}", title.split(" - ")[0].split(" (")[0],
                     m, bat.get(key, "-"), "MUST" if key in FD.MUST else "bonus"])
        clock += m
    rows.append([f"{clock // 60}:{clock % 60:02d}", "PACK-UP: copy + rename side videos, batteries on charge", "15", "-", "-"])
    clock += 15
    table(["Clock", "Mission", "Min", "Battery", ""], rows, widths=[1.6, 10.4, 1.2, 3.2, 1.6])
    d.add_paragraph(f"Total about {clock // 60} h {clock % 60:02d} min + 30 min spare = book the room for 2.5-3 h. "
                    "B1 goes on the charger right after mission 5 (needed again for mission 8).")
    d.add_heading("Rules of the day (the program enforces them - the program is the referee)", 2)
    bullets(["Only the missions in this book, in this order. Skipping is allowed, adding is not.",
             "No code changes on the day. New idea -> press I (it goes into the field note for after).",
             "Each mission has minutes. Over -> the program says so -> move on.",
             "MUST missions first (1, 2, 3, 5). A failed MUST mission may be repeated ONCE. Nothing else is repeated.",
             "Battery < 40 % -> land. Nobody inside the 8 x 5 m box except the walker. Phone in the pilot's hand always."])
    d.add_page_break()

    # ---- mission cards -----------------------------------------------------------------------------------------
    for i, (key, title, battery, pilot, user, helpers, filmed, passline, cmd, qs) in enumerate(FD.STEPS):
        d.add_heading(f"MISSION {title}", 1)
        p = d.add_paragraph()
        p.add_run(f"{'MUST' if key in FD.MUST else 'bonus'}  |  {FD.BUDGET.get(key, 5)} min  |  {battery}").bold = True
        table(["", ""], [
            ["WHY", WHY.get(key, "")],
            ["START", "Program shows this mission -> PILOT presses Enter." + (" SIDE CAMERA: record + slate + clap BEFORE Enter." if key in SIDE else "")],
            ["PILOT", pilot], ["WALKER", user], ["CAMERA / HELPERS", helpers],
            ["SAVED", filmed + (f"; side video -> M{i+1}_take1_<stamp>_side.mp4" if key in SIDE else "")],
            ["DONE WHEN", passline], ["IF IT FAILS", FIX.get(key, "")],
            ["AFTER", "Answer the program's questions: " + (" / ".join(qs) if qs else "-")]], style="Table Grid",
            widths=[3.4, 14.6])
        if key in ("ladder", "ladder_above"):
            d.add_paragraph("Walker beeps: " + " | ".join(t for _, t in c["STEP TEST"][1:]))
        d.add_paragraph()

    # ---- floor -----------------------------------------------------------------------------------------------
    d.add_page_break()
    d.add_heading("Floor marks (tape them in the set-up, before the drone comes out)", 2)
    d.add_picture(str(PNG), width=Cm(15))
    d.add_paragraph(f"One step = {STEP_M} m. The drone follows (forward/back + slide), so it may end ~2 m from D: "
                    "the box is 8 m long. A dorm room is too small even for the level test.")
    d.add_page_break()

    # ---- side camera + files + solo + checklist ----------------------------------------------------------------
    d.add_heading("Side camera (S24 Ultra on the tripod)", 2)
    bullets(["At C: 2.5 m to the side, 1.2 m high, landscape. 1080p 30 fps, 1x lens, no zoom, hold on the drone = AE/AF lock.",
             "Frame: drone at D AND walker at A3 both in view. Do not move the tripod during a mission.",
             "Before each filmed mission: record -> paper 'M3 take 1' to the lens -> ONE clap where the drone camera sees it "
             "(= the sync point) -> pilot presses Enter.",
             "After landing: stop, rename at once: M<mission>_take<n>_<stamp>_side.mp4 "
             "(stamp = date_time the program prints, e.g. M3_take1_20261209_121503_side.mp4). Free space needed ~3 GB."])
    d.add_heading("Before leaving home (night before)", 2)
    bullets(["3 batteries 100 %, battery charger + power strip, laptop 100 % + charger, DJI phone 100 % + cable.",
             "Turban, printed: this book + WALKING_CARD.pdf, tape + a 5 m measuring tape (or count 0.7 m steps).",
             "Tripod + S24 Ultra (storage free), the room confirmed in writing (day + hours), names in the roles table."])
    d.add_heading("After the day", 2)
    bullets(["Copy the side videos to 3_EVIDENCE/<date>/ (never to git). Batteries on the charger.",
             "Tell Claude: 'flight day done' -> field note, ladder tables, A vs B, losses, FPS, crossings to label."])
    d.add_heading("SOLO rehearsal (alone, before the day)", 2)
    bullets(["Corridor / common room / lobby with 8 x 5 m free floor - not a dorm room.",
             "launchers/old/REHEARSAL_SOLO.bat = missions 3 only (STAND + STEP), no sideways slide (--no-slide, safer alone).",
             "Goal: beeps heard? marks right? hover still? - not the video for Gabi.",
             "DORM ROOM version (Gabi OK'd it): ROOM_TESTS.bat option 3 = STAND 1 min + STEP test with HALF steps (~35 cm), "
             "no slide, take-off height ~1.2 m (NOT 2 m: ceiling suction), walker 2-2.5 m away, >= 1 m from walls, "
             "light on, rug/textured floor, phone in hand."])
    out = DOCS / "FLIGHT_DAY_MISSION_BOOK.docx"
    d.save(out)
    print("saved", out)
    try:
        pdf = out.with_suffix(".pdf")
        ps = (f"$w=New-Object -ComObject Word.Application;$w.Visible=$false;$d=$w.Documents.Open('{out}');"
              f"$d.SaveAs([ref]'{pdf}',[ref]17);$d.Close();$w.Quit()")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, timeout=120)
        print("saved", pdf)
    except Exception as e:
        print("no PDF (Word not available):", e)


if __name__ == "__main__":
    main()
