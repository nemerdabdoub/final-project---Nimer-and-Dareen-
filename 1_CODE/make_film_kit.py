"""Make the FILM KIT (7.12): what to film on the flight day for Gabi, in order, with times, floor marks and one card
per person. Moves are read from session.py (CUES), so the kit always matches the beeps.
  python make_film_kit.py   -> 4_DOCUMENTS/FILM_KIT.docx (+ .pdf if Word is installed) + FILM_KIT_floor.png
Run with the system python (has python-docx + matplotlib).
"""
import ast
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "4_DOCUMENTS"
OUT = DOCS / "FILM_KIT.docx"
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


SHOTS = [  # (shot, what, program, minutes, needs)
    ("S0", "Slate + clap test (both cameras running, 10 s)", "-", "1", "always"),
    ("S1", "LEVEL ladder: STAND 60 s + STEP 9 beeps (real following)",
     "FLIGHT_DAY.bat step 3", "4", "MUST"),
    ("S1b", "repeat S1 ONLY if it failed for a reason we fixed (max 1)", "same", "4", "if needed"),
    ("S2", "Climb + camera down by hand-held phone only (no flight), check the user is seen",
     "FLIGHT_DAY.bat step 4", "4", "before S3"),
    ("S3", "FROM ABOVE ladder: climbs by itself, camera -30, STAND + STEP",
     "FLIGHT_DAY.bat step 5", "5", "MUST if ceiling >= 4 m"),
    ("S3b", "repeat S3 ONLY if needed (max 1)", "same", "5", "if needed"),
    ("S4", "RUN A / RUN B (out-of-view time), only if batteries and time are left",
     "FLIGHT_DAY.bat steps 6-7", "16", "optional"),
]


def main():
    from docx import Document
    from docx.shared import Pt, Cm
    c = cues()
    floor_png()
    d = Document()
    for s in d.sections:
        s.left_margin = s.right_margin = Cm(1.6)
        s.top_margin = s.bottom_margin = Cm(1.2)
    st = d.styles["Normal"]
    st.font.name, st.font.size = "Calibri", Pt(10.5)

    # ---- page 1: shot list -------------------------------------------------------------------------------------
    d.add_heading("FILM KIT - flight day (Gabi's ladder, meeting 7.12)", 1)
    d.add_paragraph("Goal: ONE clean side-camera video of each of Gabi's asks + the numbers from m06_ladder.py. "
                    "Film only what is on this list. New ideas -> press I in FLIGHT_DAY (parked), not now.")
    t = d.add_table(rows=1, cols=5)
    t.style = "Light Grid Accent 1"
    for cell, h in zip(t.rows[0].cells, ["Shot", "What", "Program", "Min", "Status"]):
        cell.text = h
    for row in SHOTS:
        cells = t.add_row().cells
        for cell, v in zip(cells, row):
            cell.text = v
    d.add_paragraph("Total MUST: about 20 min of flying (S0-S3 + one repeat), 2 batteries. "
                    "Before: room checked (8 x 5 m free floor, ceiling >= 4 m for S3, textured floor - no shiny tiles), "
                    "batteries charged, tape marks down (page 2), tripod set.")
    d.add_heading("Rules (to save battery and time)", 2)
    for r in ["Max ONE repeat per shot, and only if we changed something. Otherwise: note it, move on.",
              "STOP rule: drone drifts > 1 m or wobbles in hover -> Esc, land, write it down. That IS a result for Gabi.",
              "Battery < 40 % -> land, change battery. No flight under 40 %.",
              "Nobody inside the 8 x 5 m box except the walker. Pilot holds the phone the whole time.",
              "No code changes on the flight day. Only the programs on this list."]:
        d.add_paragraph(r, style="List Bullet")
    d.add_heading("Slate and file names (so video, log and numbers match)", 2)
    for r in ["Start the side camera FIRST. Hold a paper 'S1 take 1' in front of the side camera, then clap ONCE "
              "where the drone camera also sees it -> the clap is the sync point of both videos.",
              "The program writes 3_EVIDENCE/m06_tracking/session_<stamp>.mp4 + .csv (stamp = date_time, shown in the "
              "terminal).",
              "Rename the side video right after the shot: S1_take1_<same stamp>_side.mp4 (e.g. "
              "S1_take1_20261208_121503_side.mp4). Write the stamp on the shot list now, not later."]:
        d.add_paragraph(r, style="List Bullet")
    d.add_page_break()

    # ---- page 2: floor -----------------------------------------------------------------------------------------
    d.add_heading("Floor marks (tape them before the drone comes out)", 2)
    d.add_picture(str(PNG), width=Cm(15.5))
    d.add_paragraph(f"One step = {STEP_M} m (tape the marks so the walker always steps onto a cross). "
                    "The drone moves with the user (forward/back + slide), so it may end ~2 m from D: that is why "
                    "the box is 8 m long. A dorm room is too small even for the level test.")
    d.add_page_break()

    # ---- page 3: cards ---------------------------------------------------------------------------------------
    d.add_heading("CARD 1 - WALKER (hat / turban on)", 2)
    d.add_paragraph("2 beeps = test starts. 1 beep + voice = do the move, then STAND STILL until the next beep. "
                    "3 fast beeps = stop, stand still.")
    for name in ("STAND TEST", "STEP TEST"):
        p = d.add_paragraph()
        p.add_run(name + ": ").bold = True
        p.add_run(" | ".join(f"{s}s {txt}" for s, txt in c[name]))
    d.add_paragraph("Stand on START facing the drone. Normal step length, one step per beep, land on the tape cross. "
                    "Hands down (no waving). FROM ABOVE: same moves, start on S'.")
    d.add_heading("CARD 2 - PILOT (laptop + phone)", 2)
    for r in ["Phone in hand, DJI Fly Manual Control, battery > 40 %. Esc = hover; FORCE_LAND.bat any time.",
              "Run FLIGHT_DAY.bat, follow its steps. Write the session stamp on the shot list after each shot.",
              "FROM ABOVE: the drone climbs by itself - press SPACE when it is about 3 m high (1 m under the ceiling), "
              "hands off while the camera tilts (~10 s).",
              "Watch the hover, not the screen. Drift > 1 m or wobble -> Esc, land, note it."]:
        d.add_paragraph(r, style="List Bullet")
    d.add_heading("CARD 3 - SIDE CAMERA (tripod, any phone)", 2)
    for r in ["Tripod at C (2.5 m to the side, 1.2 m high), landscape, 1080p 30 fps, focus locked, no zoom.",
              "Frame: the drone at D AND the walker at A3 both in view. Do not move the tripod during a take.",
              "Start recording before the slate, stop after landing. Rename the file right away (page 1)."]:
        d.add_paragraph(r, style="List Bullet")
    d.add_heading("SOLO version (rehearsal, Dareen alone)", 2)
    for r in ["Where: corridor / common room / lobby with 8 x 5 m free floor - NOT a dorm room.",
              "Run REHEARSAL_SOLO.bat: STAND + STEP only, forward/back + turning, NO sideways slide "
              "(--no-slide; safer alone, one change at a time).",
              "Phone on the tripod as side camera, laptop on a chair near D. You walk; the phone stays within reach "
              "(or a second person holds it). Esc on the laptop = hover.",
              "Goal: find problems (beeps heard? marks right? hover still?) - NOT the final video for Gabi."]:
        d.add_paragraph(r, style="List Bullet")
    d.save(OUT)
    print("saved", OUT)
    try:
        pdf = OUT.with_suffix(".pdf")
        ps = (f"$w=New-Object -ComObject Word.Application;$w.Visible=$false;$d=$w.Documents.Open('{OUT}');"
              f"$d.SaveAs([ref]'{pdf}',[ref]17);$d.Close();$w.Quit()")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, timeout=120)
        print("saved", pdf)
    except Exception as e:
        print("no PDF (Word not available):", e)


if __name__ == "__main__":
    main()
