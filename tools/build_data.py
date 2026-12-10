"""Merge the downloaded tier lists into one parts list and fetch a photo for each part.

Input : data/raw_tiers.tsv  (from fetch_tiers.py)
Output: data/parts.json     (the list the web page uses)
        img/<kind>/<key>.webp  (160 px photos)

How a tier is decided: every list gives a part a level T0, T0.5, T1 ... T5.
Those become numbers 0, 1, 2 ... 10. A part listed several times in one list keeps
its best spot. The numbers from all lists are averaged and rounded, then turned
into the page's six tiers S+, S, A, B, C, D.
"""
import sys, os, json, io, urllib.request
from collections import defaultdict, Counter
from PIL import Image

ROOT = sys.argv[1]
LETTERS = ["S+", "S", "A", "B", "C", "D"]


def letter(avg):
    """average score (T0=0, T0.5=1 ... T5=10) -> one of six tiers.
    T0-T0.5 -> S+, T1-T1.5 -> S, T2-T2.5 -> A, T3 -> B, T4 -> C, T5 -> D"""
    for limit, l in ((1.5, "S+"), (3.5, "S"), (5.5, "A"), (7, "B"), (9, "C")):
        if avg < limit:
            return l
    return "D"
STYLE = {"攻擊": "攻擊", "防守": "防禦", "防禦": "防禦", "持久": "耐久", "耐久": "耐久", "均衡": "均衡", "平衡": "均衡"}

# CX parts: hub key -> (shown name, product code, product name)
CX = {
    "chip-Em": ("帝王", "CX-11", "紋章"), "chip-Vl": ("戰神", "BXH-14", "紋章"),
    "metal-Dl": ("極變", "CX-17", "金屬刃"), "metal-Bl": ("閃擊", "CX-13", "金屬刃"),
    "metal-Fr": ("堡壘", "CX-14", "金屬刃"), "metal-Rg": ("狂怒", "CX-15", "金屬刃"),
    "metal-Wh": ("鞭打", "CX-18", "金屬刃"), "metal-Tr": ("裂甲", "CX-19", "金屬刃"),
    "metal-Fc": ("武力", "CX-20", "金屬刃"),
    "main-Bl": ("爆擊", "CX-07", "主戰刃"), "main-Mg": ("威能", "CX-11", "主戰刃"),
    "main-Fr": ("閃焰", "CX-12", "主戰刃"), "main-Bs": ("九尾", "CX-06", "主戰刃"),
    "main-Ec": ("滅世", "CX-09", "主戰刃"), "main-Br": ("勇氣", "CX-01", "主戰刃"),
    "main-Vl": ("伏特", "BXH-14", "主戰刃"), "main-Fn": ("獠牙", "CX-00", "主戰刃"),
    "main-Dr": ("幽冥", "CX-03", "主戰刃"), "main-Fl": ("烈焰", "CX-08", "主戰刃"),
    "main-Hn": ("狩獵", "CX-10", "主戰刃"), "main-Ar": ("至尊", "CX-02", "主戰刃"),
    "main-Rp": ("獵魂", "CX-05", "主戰刃"),
    "over-F": ("流速 F", "", "超越刃"), "over-P": ("巔峰 P", "", "超越刃"),
    "over-T": ("堅韌 T", "", "超越刃"), "over-O": ("超越 O", "", "超越刃"),
    "over-B": ("破裂 B", "", "超越刃"), "over-G": ("守護 G", "", "超越刃"),
    "over-W": ("加重 W", "", "超越刃"),
}


def key_of(path):
    """blades-color/ArPg-bxg24.webp -> ('blade', 'ArPg'); ratchets/8-80-v2.webp -> ('ratchet', '8-80')"""
    folder, file = path.split("/", 1)
    stem = file.rsplit(".", 1)[0]
    if folder in ("blades-db", "blades-color"):
        return "blade", stem.split("-")[0].split("_")[0]
    if folder == "blades-cx":
        parts = stem.split("-")
        k = parts[0] + "-" + parts[1]
        return ("assist" if parts[0] == "assist" else "blade"), k
    if folder == "ratchets":
        return "ratchet", stem.replace("-v2", "")
    if folder == "bits":
        return "bit", stem.split("_")[0]
    return None, None


def main():
    rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(ROOT, "data/raw_tiers.tsv"), encoding="utf-8") if l.strip()]
    best = defaultdict(dict)          # (kind,key) -> {list: score}
    info = {}                         # (kind,key) -> dict
    styles = defaultdict(Counter)
    weights = {}                      # (kind,key) -> weight text such as "35.37g"
    for lid, tier, cap, img, typ, alt, *rest in rows:
        if not img or not tier.startswith("T"):
            continue
        kind, key = key_of(img)
        if not kind:
            continue
        score = round(float(tier[1:]) * 2)
        k = (kind, key)
        if rest and rest[0] and not img.startswith("blades-color"):
            weights[k] = rest[0]
        best[k][lid] = min(score, best[k].get(lid, 99))
        if typ:
            styles[k][STYLE.get(typ, "")] += 1
        if k not in info or img.startswith("blades-db"):   # prefer the plain photo over a colour variant
            info[k] = {"cap": cap, "img": img, "alt": alt}

    parts = []
    for (kind, key), per in best.items():
        avg = sum(per.values()) / len(per)
        tier = letter(avg)
        i = info[(kind, key)]
        sub = ""
        if kind == "blade" and key in CX:
            name, code, sub = CX[key]
        elif kind == "blade":
            cap = i["cap"]
            first = cap.split(" ")[0]
            if "-" in first and first[:2] in ("BX", "UX", "CX"):
                code = first
                name = cap[len(first):].strip() or i["alt"]
            else:
                code, name = "", cap
            if not name or name == code:
                name = i["alt"] or code
        elif kind == "assist":
            name, code = key.split("-")[1], ""
        else:
            name, code = key, ""
        st = styles[(kind, key)].most_common(1)
        style = st[0][0] if st else ("防禦" if kind == "blade" else "")
        idx = LETTERS.index(tier)
        rec = "yes" if idx <= 1 else ("maybe" if idx <= 3 else "no")
        parts.append({"name": name, "code": code, "kind": kind, "sub": sub, "tier": tier, "rec": rec,
                      "style": style, "img": f"img/{kind}/{key}.webp", "src": i["img"], "n": len(per),
                      "weight": weights.get((kind, key), ""), "avg": round(avg, 2)})

    # parts that no tier list rates (data/unrated.json): kept in D and flagged, so they are
    # listed and can be registered; a part drops out of that file's effect once a list rates it
    extra = os.path.join(ROOT, "data/unrated.json")
    have = {p["img"] for p in parts}
    for u in (json.load(open(extra, encoding="utf-8")) if os.path.exists(extra) else []):
        kind, key = u["key"].split("/")
        img = f"img/{kind}/{key}.webp"
        if img not in have:
            parts.append({"name": u["name"], "code": u["code"], "kind": kind, "sub": u["sub"], "tier": "D",
                          "rec": "no", "style": u["style"], "img": img, "src": u["src"], "n": 0,
                          "weight": u["weight"], "avg": 99, "unrated": True})

    # fetch photos
    for p in parts:
        out = os.path.join(ROOT, p["img"])
        if os.path.exists(out):
            continue
        os.makedirs(os.path.dirname(out), exist_ok=True)
        req = urllib.request.Request("https://img.beybladehub.app/" + p["src"], headers={"User-Agent": "Mozilla/5.0"})
        im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=30).read())).convert("RGBA")
        bb = im.getbbox()
        if bb:
            im = im.crop(bb)
        s = max(im.size)
        sq = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        sq.paste(im, ((s - im.width) // 2, (s - im.height) // 2))
        sq.resize((160, 160), Image.LANCZOS).save(out, "WEBP", quality=82)

    order = {"blade": 0, "ratchet": 1, "assist": 2, "bit": 3}
    parts.sort(key=lambda p: (order[p["kind"]], p["avg"], p["code"], p["name"]))
    for p in parts:
        del p["src"], p["avg"]
    with open(os.path.join(ROOT, "data/parts.json"), "w", encoding="utf-8") as f:
        json.dump(parts, f, ensure_ascii=False, indent=0)
    # same list as a script the page loads directly (works even when opened as a local file)
    with open(os.path.join(ROOT, "data/parts.js"), "w", encoding="utf-8") as f:
        f.write("window.PARTS=" + json.dumps(parts, ensure_ascii=False, separators=(",", ":")) + ";\n")
    c = Counter(p["kind"] for p in parts)
    print(dict(c), "total", len(parts))


main()
