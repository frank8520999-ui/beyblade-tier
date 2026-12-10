"""Download tier lists from beybladehub.app and save every rated part as rows.

Each row: list id, tier label (T0, T0.5 ...), caption, image path, type, image alt name, weight.
Output: data/raw_tiers.tsv
"""
import sys, os, re, urllib.request
from html.parser import HTMLParser

LISTS = {
    # blades (BX/UX/CX)
    "2hncQPPe": "阿土 9月",
    "4Xuagf8J": "維辰 10月",
    "K3Xsxggr": "LOK 11月",
    "gQH757dK": "12/08",
    "XeGzKMSm": "升仔 12月",
    # ratchets
    "oJeA8Qy3": "升仔 11月 固鎖",
    "UGYKwCh5": "阿土 4月 固鎖",
    # bits
    "HNmfUqAc": "10月 軸心",
}
TYPES = {"攻擊", "防禦", "防守", "持久", "耐久", "平衡", "均衡"}


class P(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.tier = None
        self.in_label = False
        self.item = None      # current item dict
        self.depth = 0        # div depth inside the current item
        self.texts = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        st = a.get("style") or ""
        if tag == "span" and "font-size:24px" in st and "font-weight:800" in st:
            self.in_label = True
            self.tier = ""
        if self.item is not None:
            if tag == "div":
                self.depth += 1
            if tag == "img" and not self.item["img"]:
                self.item["img"] = (a.get("src") or "").replace("https://img.beybladehub.app/", "")
                self.item["alt"] = a.get("alt") or ""
        elif tag == "div" and "data-item-id" in a:
            self.item = {"img": "", "alt": "", "texts": []}
            self.depth = 1

    def handle_endtag(self, tag):
        if tag == "span" and self.in_label:
            self.in_label = False
        if self.item is not None and tag == "div":
            self.depth -= 1
            if self.depth == 0:
                t = self.item["texts"]
                typ = next((x for x in t if x in TYPES), "")
                # the page writes the weight as "43.57" and "g" with a comment between, so join the pieces first
                m = re.search(r"(\d+(?:\.\d+)?)\n?g\b", "\n".join(t))
                weight = m.group(1) + "g" if m else ""
                self.rows.append((self.tier, t[0] if t else "", self.item["img"], typ, self.item["alt"], weight))
                self.item = None

    def handle_data(self, data):
        d = data.strip()
        if self.in_label:
            self.tier += d
        elif self.item is not None and d:
            self.item["texts"].append(d)


def main(out):
    lines = []
    for lid, name in LISTS.items():
        req = urllib.request.Request(f"https://beybladehub.app/t/{lid}", headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
        p = P()
        p.feed(html)
        for r in p.rows:
            lines.append("\t".join((lid,) + r))
        print(lid, name, len(p.rows))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
