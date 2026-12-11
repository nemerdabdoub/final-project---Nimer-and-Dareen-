"""Reminder for the 21.12 milestone. Runs when VS Code opens the folder.
Stops by itself after 21.12.2026, or when the file tools/.rrt_reminder_done exists
(create it with:  python tools/rrt_reminder.py done)."""
import datetime, pathlib, sys

DONE = pathlib.Path(__file__).with_name(".rrt_reminder_done")
if len(sys.argv) > 1 and sys.argv[1] == "done":
    DONE.write_text("done\n")
    print("OK - reminders stopped on this laptop.")
elif datetime.date.today() <= datetime.date(2026, 12, 21) and not DONE.exists():
    print("=" * 70)
    print("Reminder for the 21.12 milestone (target detection + RRT* simulation):")
    print("Have you looked at the PythonRobotics RRT* reference yet?")
    print("Read it, check the licence, note the citation, pick the first piece to adapt.")
    print("To stop these reminders:  python tools/rrt_reminder.py done")
    print("=" * 70)
