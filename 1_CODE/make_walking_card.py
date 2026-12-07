"""Make the WALKING CARD for the user (7.12): the moves of the automatic tests, in order, read from session.py itself
(CUES + STEPS), so the card always matches the beeps. Print it, the user holds it during RUN A / RUN B.
  python make_walking_card.py      -> 4_DOCUMENTS/WALKING_CARD.docx (+ .pdf if Word is installed)
Beeps: 2 beeps = a new test starts (go to the next box), 1 beep = do the next move, 3 fast beeps = warning (stop, stand still).
"""
import ast
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "4_DOCUMENTS" / "WALKING_CARD.docx"
AUTO = ["TURN TEST", "FOLLOW TEST", "SIDE TEST", "ORBIT TEST"]       # the order of session.py --auto


def cues_from_session():
    tree = ast.parse((HERE / "session.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "CUES":
            return ast.literal_eval(node.value)
    raise SystemExit("CUES not found in session.py")


def main():
    from docx import Document
    from docx.shared import Pt, Cm
    cues = cues_from_session()
    d = Document()
    for s in d.sections:
        s.left_margin = s.right_margin = Cm(1.5)
        s.top_margin = s.bottom_margin = Cm(1.2)
    d.styles["Normal"].font.name = "Calibri"
    d.styles["Normal"].font.size = Pt(13)

    def p(t, b=False, sz=None):
        q = d.add_paragraph()
        r = q.add_run(t)
        r.bold = b
        if sz:
            r.font.size = Pt(sz)
        q.paragraph_format.space_after = Pt(2)

    p("WALKING CARD - automatic tests", True, 18)
    p("2 beeps = NEW TEST, go to the next box     1 beep = NEXT MOVE     3 fast beeps = WARNING: stop, stand still", True, 12)
    p("Turban on. Walk SLOWLY. If unsure: stop and stand still facing the drone - always safe.", sz=12)

    def start():
        p("START", True, 14)
        p("2 beeps: stand 4 m in front of the drone, face it (take-off in 10 s).")
        p("1 beep (drone in the air): stand ALONE, face the drone, stay still ~6 s (it learns your clothes).")

    p("FLIGHT 1 - GABI'S LADDER (indoors, side camera filming)", True, 16)
    start()
    p("STAND TEST   (2 beeps = get ready, 5 s)", True, 14)
    p("Stand STILL 1 minute, face the drone. Beeps at half way and near the end: keep still.", sz=14)
    p("STEP TEST   (2 beeps = get ready, 5 s)", True, 14)
    p("each beep = ONE step, then stand still:   AWAY, AWAY, AWAY  ->  RIGHT, RIGHT, RIGHT  ->  LEFT, LEFT, LEFT", sz=14)
    p("END: 3 fast beeps - the drone lands, step back.")
    p("FLIGHT 2 - THE SAME LADDER FROM ABOVE (drone ~3 m high, camera down)", True, 16)
    p("2 beeps 'climbing by itself': wait while it rises and the camera tilts down. Then the same STAND (1 min still) and STEP "
      "(AWAY x3, RIGHT x3, LEFT x3) - one step per beep, then stand still.", sz=14)
    p("RUN A and RUN B (same walk both times)", True, 16)
    start()
    for name in AUTO:
        p(f"{name}   (2 beeps = get ready, 5 s)", True, 12)
        moves = [re.sub(r"^[A-Za-z]+ test\.\s*", "", txt).rstrip(".") for _t, txt in cues.get(name, [])]
        p("each beep -> next:   " + "  ->  ".join(moves), sz=12)
    p("END", True, 14)
    p("3 fast beeps: the drone lands - step back, stay back.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    d.save(OUT)
    print("saved", OUT)
    try:                                                                  # PDF through Word (Windows), optional
        import subprocess
        pdf = OUT.with_suffix(".pdf")
        ps = (f"$w=New-Object -ComObject Word.Application;$w.Visible=$false;$d=$w.Documents.Open('{OUT}');"
              f"$d.SaveAs([ref]'{pdf}',[ref]17);$d.Close();$w.Quit()")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, timeout=120)
        print("saved", pdf)
    except Exception as e:
        print("PDF not made (Word):", e)


if __name__ == "__main__":
    main()
