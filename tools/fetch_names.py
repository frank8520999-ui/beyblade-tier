"""Full English names of the letter-coded parts (bit "H" is Hexa, assist "H" is Heavy) -> data/names.js.

Run:  python tools/fetch_names.py <project folder>
"""
import sys, os, re, json, html as H, urllib.request

ROOT = sys.argv[1]
PARTS = json.load(open(os.path.join(ROOT, "data/parts.json"), encoding="utf-8"))
UA = {"User-Agent": "Mozilla/5.0"}
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode("utf-8")
pages = {"bit": get("https://beybladehub.app/parts/bits"), "assist": get("https://beybladehub.app/parts/blades")}
names = {}
for p in PARTS:
    kind = p["kind"]
    if kind not in pages:
        continue
    key = p["img"][4:-5].split("/")[1]
    s = pages[kind]
    i = s.find('id="bit-%s"' % key if kind == "bit" else 'id="blade-cx-%s"' % key)
    if i < 0:
        continue
    t = [H.unescape(x.strip()) for x in re.split(r"<[^>]+>", s[s.find(">", i) + 1:i + 4000]) if x.strip()]
    mark = "軸" if kind == "bit" else "輔助戰刃"
    if mark in t:
        full = next((x for x in t[t.index(mark) + 1:t.index(mark) + 4] if re.fullmatch(r"[A-Za-z][A-Za-z \-]+", x) and x != "Fused"), "")
        if full:
            names[p["img"][4:-5]] = full
with open(os.path.join(ROOT, "data/names.js"), "w", encoding="utf-8") as f:
    f.write("window.FULL=" + json.dumps(names, ensure_ascii=False, separators=(",", ":")) + ";\n")
print(len(names), "names")
print({k: v for k, v in names.items()})
