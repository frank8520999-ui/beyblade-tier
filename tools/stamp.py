"""Record when the page's data last changed (data/updated.js, shown on the home page).

Run:  python tools/stamp.py <project folder>
Writes the current local time only if a data file or picture differs from the last commit,
so a run that finds nothing new keeps the old time.
"""
import sys, os, time, subprocess

ROOT = sys.argv[1]
WATCH = ["data/parts.js", "data/combos.js", "data/products.js", "data/names.js", "data/weights.js", "img"]
changed = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--"] + WATCH,
                         capture_output=True, text=True, check=True).stdout.strip()
if changed:
    with open(os.path.join(ROOT, "data/updated.js"), "w", encoding="utf-8") as f:
        f.write('window.UPDATED="%s";\n' % time.strftime("%Y/%m/%d %H:%M"))
    print("updated.js stamped")
else:
    print("no data change")
