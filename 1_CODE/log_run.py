"""
log_run.py - run a script and ALSO save everything it prints to 3_EVIDENCE/<date>/<time>_<name>_log.txt (8.12),
so Claude can read the results itself (no copying from the screen).
  python run_with_adb.py log_run.py ground_checks.py
  python log_run.py preflight.py
"""
import os
import runpy
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 2:
    sys.exit(__doc__)
script = sys.argv[1]
day = os.path.join(HERE, "..", "3_EVIDENCE", time.strftime("%Y-%m-%d"))
os.makedirs(day, exist_ok=True)
path = os.path.join(day, f"{time.strftime('%H%M%S')}_{os.path.splitext(script)[0]}_log.txt")


class Tee:
    def __init__(self, a, f):
        self.a, self.f = a, f

    def write(self, s):
        self.a.write(s)
        self.f.write(s)
        self.f.flush()
        return len(s)

    def flush(self):
        self.a.flush()
        self.f.flush()


with open(path, "w", encoding="utf-8") as f:
    f.write(f"# {time.strftime('%Y-%m-%d %H:%M:%S')}  {' '.join(sys.argv[1:])}\n")
    sys.stdout = Tee(sys.__stdout__, f)
    sys.argv = sys.argv[1:]
    sys.path.insert(0, HERE)
    try:
        runpy.run_path(os.path.join(HERE, script), run_name="__main__")
    except SystemExit:
        pass
    finally:
        sys.stdout = sys.__stdout__
print(f"(saved: {path})")
