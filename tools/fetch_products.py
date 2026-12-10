"""Build the product list: which parts are inside each boxed beyblade (data/products.js).

For every product on beybladehub.app/parts/combos the detail page is downloaded
(cached in <cache folder>) and read in one of three ways:
  - set (套組內容): several beys, each with links to its blade / ratchet / bit / CX parts
  - random booster (包含款式): several possible beys, written like "暴龍霸擊 4-70Q"
  - single bey: the 規格速覽 table (上蓋 / 固鎖 / 軸心 / 原裝配置) plus the part links

A config string is read like this:
  "4-70Q"     ratchet 4-70, bit Q
  "J 3-60GF"  CX: assist J, ratchet 3-60, bit GF
  "PO3-60GU"  CX: over blade P, assist O, ratchet 3-60, bit GU
  "ATr"       CX with no ratchet: assist A, bit Tr (ratchet built into the bit)

Parts are written as the photo paths the web page uses, e.g. "blade/WzRd", "ratchet/5-70",
"bit/DB", "assist/assist-J", "blade/main-Br", "blade/over-P", so the page can match them.

Run:  python tools/fetch_products.py <project folder> <cache folder>
"""
import sys, os, re, io, json, time, hashlib, html as H, urllib.request
from PIL import Image

ROOT, CACHE = sys.argv[1], sys.argv[2]
UA = {"User-Agent": "Mozilla/5.0"}
CELL, COLS = 128, 18                                  # size of one photo and photos per row in img/bey.webp
PARTS = json.load(open(os.path.join(ROOT, "data/parts.json"), encoding="utf-8"))
KEY = lambda p: p["img"][4:-5]                       # img/blade/WzRd.webp -> blade/WzRd
BLADE_BY_NAME = {p["name"]: KEY(p) for p in PARTS if p["kind"] == "blade" and p["sub"] not in ("紋章", "超越刃")}
CX_MAIN = {p["name"]: KEY(p) for p in PARTS if p["sub"] in ("主戰刃", "金屬刃")}
LOWER = {KEY(p).lower(): KEY(p) for p in PARTS}   # fix letter case, e.g. bit/OP -> bit/Op


def fix(k):
    k = re.sub(r"-v2$", "", k)
    return LOWER.get(k.lower(), k)


def get(url, path):
    if not os.path.exists(path):
        data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
        open(path, "wb").write(data)
        time.sleep(0.2)
    return open(path, encoding="utf-8").read()


def text(s):
    return H.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def blade_key(name):
    """Chinese blade name -> key. CX names like 帝王威能 end with the main blade's name."""
    name = re.sub(r"（.*?）|\(.*?\)", "", name).strip()
    if name in BLADE_BY_NAME:
        return BLADE_BY_NAME[name]
    for n, k in sorted(CX_MAIN.items(), key=lambda x: -len(x[0])):
        if name.endswith(n):
            return k
    for n, k in sorted(BLADE_BY_NAME.items(), key=lambda x: -len(x[0])):
        if n in name:
            return k
    return None


def cfg_parts(cfg, cx):
    """'PO3-60GU' -> [over/P, assist/O, ratchet 3-60, bit GU] (see the top of this file)"""
    cfg = cfg.replace(" ", "")
    m = re.match(r"^([A-Z]*?)([0-9M]-\d{2})([A-Za-z]+)?$", cfg)
    out = []
    if m:
        letters, ratchet, bit = m.groups()
        if cx and len(letters) == 2:
            out += [fix("blade/over-" + letters[0]), fix("assist/assist-" + letters[1])]
        elif cx and len(letters) == 1:
            out.append(fix("assist/assist-" + letters))
        out.append(fix("ratchet/" + ratchet))
        if bit:
            out.append(fix("bit/" + bit))
    elif re.fullmatch(r"[A-Z][A-Za-z]*", cfg):
        if cx and len(cfg) > 1:
            out += [fix("assist/assist-" + cfg[0]), fix("bit/" + cfg[1:])]
        else:
            out.append(fix("bit/" + cfg))
    return out


def name_cfg(s):
    """'獨角極變 PO3-60GU' -> ('獨角極變', 'PO3-60GU')"""
    s = re.sub(r"\s*[（(][^）)]*[）)]\s*$", "", s.strip())   # drop a colour note like （綠色）
    m = re.match(r"^(.*[^\x00-\x7f])\s*([A-Za-z0-9][A-Za-z0-9 \-]*)$", s)
    return (m.group(1).strip(), m.group(2).strip()) if m else (s.strip(), "")


def bey_from_name(s):
    name, cfg = name_cfg(s)
    b = blade_key(name)
    parts = [b] if b else []
    return parts + cfg_parts(cfg, bool(b and b.startswith(("blade/main-", "blade/metal-"))))


ANCHOR = re.compile(r'<a [^>]*href="/parts/(blade|ratchet|bit)s#(?:blade|ratchet|bit)-([^"]+)"[^>]*>', re.S)


def anchors(chunk):
    out = []
    for kind, val in ANCHOR.findall(chunk):
        if kind == "blade" and val.startswith("cx-"):
            v = val[3:]
            k = ("assist/" if v.startswith("assist-") else "blade/") + v
        else:
            k = kind + "/" + val
        out.append(fix(k))
    return out


def section(s, start, ends):
    i = s.find(start)
    if i < 0:
        return ""
    j = min([s.find(e, i + len(start)) for e in ends if s.find(e, i + len(start)) > 0] or [len(s)])
    return s[i:j]


def merge(*lists):
    """keep the first of each kind (one blade-type part per slot, one ratchet, one bit)"""
    out, seen = [], set()
    for lst in lists:
        for k in lst:
            kind = k.split("/")[0]
            slot = kind if kind in ("ratchet", "bit") else k.split("/")[1].split("-")[0] if "-" in k.split("/")[1] and k.split("/")[1].split("-")[0] in ("chip", "main", "metal", "over", "assist") else kind
            if slot in seen or k in out:
                continue
            seen.add(slot)
            out.append(k)
    return out


def photo(url):
    """Download one bey photo into the cache as a 128 px square; return that file, or "" if it fails."""
    out = os.path.join(CACHE, "bey_" + hashlib.md5(url.encode()).hexdigest()[:12] + ".png")
    if os.path.exists(out):
        return out
    try:
        data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
        im = Image.open(io.BytesIO(data)).convert("RGBA")
        bb = im.getbbox()
        if bb:
            im = im.crop(bb)
        im.thumbnail((CELL, CELL), Image.LANCZOS)
        sq = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
        sq.paste(im, ((CELL - im.width) // 2, (CELL - im.height) // 2))
        sq.save(out)
        time.sleep(0.1)
        return out
    except Exception as e:
        print("photo failed", url, e)
        return ""


def sheet(files):
    """Put all bey photos into one picture (img/bey.webp); the page cuts out the square it needs."""
    rows = (len(files) + COLS - 1) // COLS
    big = Image.new("RGBA", (COLS * CELL, rows * CELL), (0, 0, 0, 0))
    for i, f in enumerate(files):
        big.paste(Image.open(f), ((i % COLS) * CELL, (i // COLS) * CELL))
    big.save(os.path.join(ROOT, "img/bey.webp"), "WEBP", quality=80)
    return rows


# Sets whose source page only describes part of the box, filled in by hand.
# CX-20: three beys plus spare parts (checked against Japanese release write-ups, 2026-12).
IMG_HOST = "https://img.beybladehub.app/"
EXTRA_BEYS = {
    # UX-10: only Knight Mail 3-85BS is a fixed bey; the rest are loose parts
    "UX-10": [
        {"name": "備用零件：翼龍神翼、暴龍霸擊、惡魔戰鎚、固鎖與軸心", "extra": True,
         "url": IMG_HOST + "blades-db/PtSw.webp",
         "parts": ["blade/PtSw", "blade/TyBt", "blade/HlHm", "ratchet/7-70", "ratchet/1-60", "bit/P", "bit/B", "bit/RA", "bit/R", "bit/MN"]},
    ],
    "CX-20": [
        {"name": "鮫鯊狂鱗 1-70LR（橘色版）", "parts": ["blade/ShSc", "ratchet/1-70", "bit/LR"],
         "url": IMG_HOST + "blades-color/ShSc-cx20-orange-v2.webp"},
        {"name": "魔導神杖 8-80HN（金屬藍）", "parts": ["blade/WzRd", "ratchet/8-80", "bit/HN"],
         "url": IMG_HOST + "blades-color/WzRd-cx20-blue-v2.webp"},
        {"name": "備用零件：惡魔紅鐮 2.0、UF、K、LO", "parts": ["blade/HlSc2", "bit/UF", "bit/K", "bit/LO"],
         "url": IMG_HOST + "blades-db/HlSc2-v2.webp", "extra": True},
    ],
}

# name of the fixed bey in those sets (their source page names it after the whole box)
FIRST_NAME = {"CX-20": "鳳凰武力 WH M-65MT", "UX-10": "騎士圓甲 3-85BS"}

# the page for UX-10 gave the wrong ratchet / bit (it read the "U" of "customize set U" as a bit)
FIRST_PARTS = {"UX-10": ["blade/KnMl", "ratchet/3-85", "bit/BS"]}
# pages that list only the ratchet and bit although the box has a ranked blade
MISSING_PARTS = {"UX-00-bxg19": ["blade/HlHm"]}      # FC Barcelona set: Hells Hammer

# collab series, so people can search by "漫威", "星際大戰" and so on
SERIES = {"漫威 Marvel": ["BXA-03", "BXA-04", "BXG-29", "BXG-30"],
          "星際大戰 Star Wars": ["BXA-05", "BXA-06", "BXG-33", "BXG-34"],
          "變形金剛 Transformers": ["BXG-36", "BXG-37"],
          "侏羅紀世界 Jurassic World": ["BXG-40", "BXG-41"]}


def main():
    os.makedirs(CACHE, exist_ok=True)
    listing = get("https://beybladehub.app/parts/combos", os.path.join(CACHE, "_list.html"))
    cards = []
    for m in re.finditer(r'data-combo-id="([^"]+)"(.*?)(?=data-combo-id=|$)', listing, re.S):
        if any(c[0] == m.group(1) for c in cards):
            continue
        nm = re.search(r'truncate">(.*?)</div>', m.group(2))
        tags = [text(t) for t in re.findall(r"<span class=\"text-\[9px\][^\"]*\">(.*?)</span>", m.group(2))]
        cards.append((m.group(1), text(nm.group(1)) if nm else m.group(1), tags))
    thumbs = {}
    for m in re.finditer(r'data-combo-id="([^"]+)"(.*?)(?=data-combo-id=|$)', listing, re.S):
        im = re.search(r'<img[^>]*src="([^"]+)"', m.group(2))
        if im:
            thumbs.setdefault(m.group(1), H.unescape(im.group(1)))
    products, files = [], []
    for pid, cname, tags in cards:
        s = get("https://beybladehub.app/parts/combos/" + pid, os.path.join(CACHE, pid + ".html"))
        rows = {text(a): text(b) for a, b in re.findall(r'<th scope="row"[^>]*>(.*?)</th><td[^>]*>(.*?)</td>', s)}
        code = rows.get("型號") or (tags[0] if tags else pid)
        beys, random = [], False
        box = section(s, "套組內容", ["← 回完整陀螺列表", "規格速覽"])
        rnd = section(s, "包含款式", ["← 回完整陀螺列表", "規格速覽"])
        # picture of each bey in a set / booster: alt text -> address (the two can be in either order)
        pics = {}
        for tag in re.findall(r"<img[^>]*>", box or rnd):
            a, u = re.search(r'alt="([^"]+)"', tag), re.search(r'src="([^"]+)"', tag)
            if a and u:
                pics.setdefault(a.group(1), u.group(1))
        if box:
            for m in re.finditer(r'alt="([^"]+)".*?<div[^>]*>((?:\s*<a [^>]*href="/parts/[^"]+"[^>]*>.*?</a>)+)\s*</div>', box, re.S):
                nm = H.unescape(m.group(1))
                ks = merge(anchors(m.group(2)), bey_from_name(nm))
                if ks:
                    beys.append({"name": nm, "parts": ks, "url": pics.get(m.group(1), "")})
            if not beys:
                # some collab sets have no photo per bey: read each name and its part links instead
                for chunk in re.split(r'<div class="text-sm text-gray-100 font-medium[^"]*">', box)[1:]:
                    nm = text(chunk.split("</div>")[0])
                    ks = merge(anchors(chunk), bey_from_name(nm))
                    if ks:
                        # url None = the page shows the ranked blade's photo; "" = use the box photo
                        ranked = any(k.startswith("blade/") and k.lower() in LOWER for k in ks)
                        beys.append({"name": nm, "parts": ks, "url": None if ranked else ""})
        elif rnd:
            random = True
            for alt in re.findall(r'alt="([^"]+)"', rnd):
                url = pics.get(alt, "")
                alt = H.unescape(alt)
                ks = bey_from_name(alt)
                if ks:
                    beys.append({"name": alt, "parts": ks, "url": url})
        else:
            spec = []
            b = blade_key(rows.get("上蓋", "")) if rows.get("上蓋") else None
            if b:
                spec.append(b)
            if rows.get("固鎖"):
                spec.append(fix("ratchet/" + rows["固鎖"].split("（")[0].strip()))
            if rows.get("軸心"):
                spec.append(fix("bit/" + rows["軸心"].split("（")[0].strip()))
            links = anchors(section(s, "內含零件", ["← 回完整陀螺列表", "規格速覽"])) + \
                anchors(section(s, "零件詳解", ["用在哪些配置", "影片", "實測重點"]))
            # the Japanese product title ends with the config, e.g. ペガサスブラストATr
            jp = re.search(r"[゠-ヿ]{3,}([A-Z][A-Za-z0-9\-]*)\s*<", s)
            guess = bey_from_name(cname + " " + (rows.get("原裝配置") or (jp.group(1) if jp else "")))
            ks = merge(spec, links, guess)
            if ks:
                beys.append({"name": cname, "parts": ks})
        # Taiwan suggested price, e.g. 台灣 ... NT$ 295 (0 when the page has none)
        pm = re.search(r"台灣</[^>]+>\s*(?:<[^>]+>\s*)*NT\$\s*(?:<!-- -->)?\s*(?:<[^>]+>\s*)*([\d,]+)", s)
        price = int(pm.group(1).replace(",", "")) if pm else 0
        if pid in EXTRA_BEYS:
            beys[0]["name"] = FIRST_NAME[pid]
            beys[0]["parts"] = FIRST_PARTS.get(pid, beys[0]["parts"])
            beys[0]["url"] = thumbs.get(pid, "")
            beys += [dict(b) for b in EXTRA_BEYS[pid]]
        if pid in MISSING_PARTS and beys:
            beys[0]["parts"] = MISSING_PARTS[pid] + [k for k in beys[0]["parts"] if k not in MISSING_PARTS[pid]]
        for b in beys:
            # "HOp" is assist H plus bit Op (ratchet built in); the page links spell it differently
            if "bit/HOp" in b["parts"]:
                b["parts"] = [k for k in b["parts"] if k not in ("bit/HOp", "ratchet/Op")]
                b["parts"] += [k for k in ("assist/assist-H", "bit/Op") if k not in b["parts"]]
            url = b.pop("url", "")
            if url == "":
                url = thumbs.get(pid, "")
            f = photo(H.unescape(url)) if url else ""
            if f:
                if f not in files:
                    files.append(f)
                b["pic"] = files.index(f)                  # which square of img/bey.webp
        if beys:
            products.append({"id": pid, "code": code, "name": cname, "tag": next((t for t in tags if t != code), ""),
                             "series": next((n for n, ids in SERIES.items() if pid in ids), ""),
                             "random": random, "price": price, "beys": beys})
    rows = sheet(files)
    with open(os.path.join(ROOT, "data/products.js"), "w", encoding="utf-8") as f:
        f.write("window.BEYSHEET={\"cols\":%d,\"rows\":%d};\n" % (COLS, rows))
        f.write("window.PRODUCTS=" + json.dumps(products, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(len(cards), "products listed,", len(products), "with parts")


main()
