"""Dated log of ONE person's own commits (facts only: date, message, files touched).

Usage (from the repo, any folder):
    python contrib_log.py                 # author = git config user.name
    python contrib_log.py --author DareenJu --since 2026-09-01 --out ..\\4_DOCUMENTS\\contributions_log_Dareen.md
It reads only git history of the chosen author and never changes any file in the repo except --out.
"""
import argparse, subprocess, sys, collections

def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8").stdout

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--author", default=git("config", "user.name").strip())
    p.add_argument("--since", default="2026-09-01")
    p.add_argument("--out", default="")
    a = p.parse_args()
    if not a.author:
        sys.exit("give --author")
    sep = "\x1e"
    raw = git("log", f"--author={a.author}", f"--since={a.since}", "--date=short",
              f"--format={sep}%ad|%h|%s", "--name-only")
    days = collections.OrderedDict()
    n = 0
    for chunk in raw.split(sep)[1:]:
        lines = [l for l in chunk.strip().splitlines() if l.strip()]
        head, files = lines[0], lines[1:]
        date, h, subj = head.split("|", 2)
        days.setdefault(date, []).append((h, subj, files))
        n += 1
    out = [f"# Contribution log - {a.author} (since {a.since})", "",
           "Generated from git history (facts only). Re-run `python contrib_log.py` to update.", "",
           f"Commits: {n} on {len(days)} days.", ""]
    for date, items in days.items():
        out.append(f"## {date} ({len(items)} commits)")
        for h, subj, files in items:
            shown = ", ".join(files[:4]) + (f" (+{len(files)-4} more)" if len(files) > 4 else "")
            out.append(f"- `{h}` {subj}" + (f" - {shown}" if files else ""))
        out.append("")
    text = "\n".join(out)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
        print("wrote", a.out, "-", n, "commits")
    else:
        print(text)

if __name__ == "__main__":
    main()
