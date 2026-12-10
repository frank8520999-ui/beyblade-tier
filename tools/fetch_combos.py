"""Download the competitive combos page and save every combo as data/combos.js.

Two kinds of combos are on the page, grouped under each blade's heading (h3):
  - tournament: real top-4 results (冠軍/亞軍/季軍/殿軍), with event level G1/G3 and
    how many events the same combo placed in (×N 場)
  - community: recommended builds (固鎖 + 軸心, CX also 輔助戰刃), with a play style

Run:  python tools/fetch_combos.py <project folder>
"""
import sys, os, re, json, urllib.request
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.kids = tag, dict(attrs), parent, []

    def text(self):
        return "".join(k if isinstance(k, str) else k.text() for k in self.kids)

    def els(self):
        return [k for k in self.kids if isinstance(k, Node)]


class Tree(HTMLParser):
    """Turns the page into a simple tree of Node objects."""
    def __init__(self):
        super().__init__()
        self.root = Node("root", [], None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs, self.cur)
        self.cur.kids.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, d):
        self.cur.kids.append(d)


def walk(n):
    yield n
    for k in n.els():
        yield from walk(k)


PLACES = {"冠軍", "亞軍", "季軍", "殿軍"}
LABELS = {"固鎖": "ratchet", "軸心": "bit", "輔助戰刃": "assist", "超越刃": "over", "超越": "over"}


def part_from_link(a):
    href = a.attrs.get("href") or ""
    m = re.search(r"#(ratchet|bit)-(.+)$", href)
    if m:
        return m.group(1), m.group(2)
    return None, None


def main(root):
    html = urllib.request.urlopen(urllib.request.Request(
        "https://beybladehub.app/combos", headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode("utf-8")
    t = Tree()
    t.feed(html)
    main_el = next(n for n in walk(t.root) if n.tag == "main")
    combos, blade, variant = [], "", ""
    for n in walk(main_el):
        if n.tag == "h3":
            blade, variant = n.text().strip(), ""
            continue
        kids = n.els()
        txt = n.text().strip() if not kids else ""
        if txt.startswith("重型變體・") or txt.startswith("一般紋章"):
            variant = txt
        # tournament record: <div><span>冠軍</span><span>G1</span><div><span>name</span>...<a>9-60</a><a>E</a></div></div><p>event</p>
        if n.tag == "span" and not kids and txt in PLACES:
            head = n.parent
            rec = head.parent
            grade = next((k.text().strip() for k in head.els() if k is not n and k.tag == "span"
                          and re.fullmatch(r"G\d", k.text().strip())), "")
            box = next((k for k in head.els() if k.tag == "div"), None)
            if not box:
                continue
            names = [k.text().strip() for k in box.els() if k.tag == "span"]
            c = {"blade": blade, "shown": names[0] if names else blade, "type": "賽場", "grade": grade,
                 "place": txt, "count": 1}
            for extra in names[1:]:
                if extra.startswith("輔助"):
                    c["assist"] = extra.replace("輔助", "").strip()
                elif extra.startswith("超越"):
                    c["over"] = extra.replace("超越", "").strip()
            for a in box.els():
                if a.tag == "a":
                    kind, val = part_from_link(a)
                    if kind:
                        c[kind] = val
            whole = rec.text()
            m = re.search(r"×(\d+) 場", whole)
            if m:
                c["count"] = int(m.group(1))
            p = next((k for k in rec.els() if k.tag == "p"), None)
            c["event"] = re.sub(r"\s+", " ", p.text()).strip() if p else ""
            for chip in ("帝王", "戰神"):
                if c["shown"].startswith(chip) and c["shown"] != chip:
                    c["chip"] = chip
            combos.append(c)
            continue
        # community build: <div><a><span>固鎖</span><span>9-60</span>..</a><a>..</a><span>攻擊型</span></div>
        if n.tag == "div" and kids:
            links = [k for k in kids if k.tag == "a"]
            if not links or not all(l.els() and l.els()[0].text().strip() in LABELS for l in links):
                continue
            c = {"blade": blade, "shown": blade, "type": "社群", "count": 1}
            for l in links:
                spans = l.els()
                c[LABELS[spans[0].text().strip()]] = spans[1].text().strip()
            tags = [k.text().strip() for k in kids if k.tag == "span"]
            c["style"] = next((x for x in tags if x.endswith("型")), "")
            m = re.search(r"賽場驗證 ×(\d+)", " ".join(tags))
            if m:
                c["verified"] = int(m.group(1))
            if "帝王" in variant:
                c["chip"] = "帝王"
            elif "戰神" in variant:
                c["chip"] = "戰神"
            nxt = n.parent.els()
            i = nxt.index(n)
            if i + 1 < len(nxt) and nxt[i + 1].tag == "p":
                c["note"] = re.sub(r"\s+", " ", nxt[i + 1].text()).strip()
            combos.append(c)
    out = os.path.join(root, "data", "combos.js")
    with open(out, "w", encoding="utf-8") as f:
        f.write("window.COMBOS=" + json.dumps(combos, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(len(combos), "combos;", sum(c["type"] == "賽場" for c in combos), "tournament,",
          sum(c["type"] == "社群" for c in combos), "community")


main(sys.argv[1])
