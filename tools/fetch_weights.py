"""Download per-part weight measurements and save average / heavy threshold per part.

Source: kyoganken.sakura.ne.jp (a Japanese hobby site that weighs every part, several samples each).
Output: data/weights.js  ->  window.WEIGHTS = {"blade/DrSw": {avg, min, max, n, heavy}}
"""
import json, os, re, sys, unicodedata, urllib.request

URL = "https://kyoganken.sakura.ne.jp/beyx/weight1.htm"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# "heavy" = this many grams above the average; light parts (under 10 g) vary less
MARGIN = lambda avg: 0.1 if avg < 10 else 0.3


def pairs(text):
    return dict(x.split("=") for x in text.split())


# Japanese part name in the source -> this site's photo key
CX = pairs("ブレイブ=main-Br アーク=main-Ar ダーク=main-Dr リーパー=main-Rp ブラッシュ=main-Bs ブラスト=main-Bl "
           "フレイム=main-Fl ボルト=main-Vl エクリプス=main-Ec ハント=main-Hn マイト=main-Mg ファング=main-Fn "
           "フレア=main-Fr フォート=main-Ft リグル=main-Wg アントラーズ=main-An "
           "ブリッツ=metal-Bl フォートレス=metal-Fr レイジ=metal-Rg デルタ=metal-Dl ウィップ=metal-Wh "
           "トレッド=metal-Tr ファルコン=metal-Fc")
OVER = {"B": "over-B", "G": "over-G", "F": "over-F", "P": "over-P", "O": "over-O", "T": "over-T"}
BLADES = pairs(
    "ドランソード=DrSw ヘルズサイズ=HlSc ウィザードアロー=WzAr ナイトシールド=KnSh ドランザースパイラル=DrSp "
    "コバルトドレイク=CbDg ナイトランス=KnLn シャークエッジ=ShEd レオンクロー=LnCl ヴァイパーテイル=VpTl "
    "ライノホーン=RhHr ドランダガー=DrDg ヘルズチェイン=HlCh フェニックスフェザー=PhFt フェニックスウイング=PhWn "
    "ワイバーンゲイル=WyGl ユニコーンスティング=UnSt スフィンクスカウル=SpCw ドランバスター=DrBs ヘルズハンマー=HlHm "
    "ウィザードロッド=WzRd ティラノビート=TyBt ドライガースラッシュ=DrSl シノビシャドウ=ShSh ヴァイスタイガー=WsTg "
    "エアロペガサス=ArPg コバルトドラグーン=CbDr ブラックシェル=BlSh レオンクレスト=LnCr フェニックスラダー=PhRd "
    "ホエールウェーブ=WhWv シルバーウルフ=SlWl ベアスクラッチ=BrSc サムライセイバー=SmSb クリムゾンガルーダ=CrGr "
    "ナイトメイル=KnMl プテラスイング=PtSw シノビナイフ=ShKn マンモスタスク=MmTs インパクトドレイク=ImDr "
    "ゴーストサークル=GhCr ドラシエルシールド=DrSh ゴーレムロック=GlRc クロコランチ=CrCr シェルタードレイク=ShDr "
    "ドラグーンストーム=DgSt ストームペガシス=StPg ビクトリーヴァルキリー=V2 ゼノエクスカリバー=XnXc "
    "スコーピオスピア=ScSp アイアンマン=Iron サノス=Than スパイダーマン=Spid ヴェノム=Veno ルーク・スカイウォーカー=Luke "
    "ダース・ベイダー=Dart マンダロリアン=Mand モフ・ギデオン=Moff オプティマスプライム=Opme メガトロン=Mega "
    "オプティマスプライマル=Opal スタースクリーム=Star トリケラプレス=TrPr サムライスチール=SmSt ロックレオーネ=RkLn "
    "トリケラスパイキー=TrSp ティラノロア=TyRr サムライカリバー=SmCl シャークスケイル=ShSc クロックミラージュ=ClMr "
    "ゴートタックル=GtTc シャークギル=ShGl ワイバーンホバー=WyHv メテオドラグーン=MtDg マミーカース=MmCr "
    "オロチクラスタ=OrCl ストームスプリガン=S2 ドランストライク=DrSt ヘブンズリング=HvRg ドランソードV2=DrSw2 "
    "ラスタードラグーン=LuDr ウィザードアローV2=WzAr2 ナイトシールドV2=KnSh2 グローリーワルキューレ=GlVl "
    "ヘルズネザー=HlNt")
# lock chips (紋章): every plain chip weighs the same, the two metal ones are their own part
CHIPS = {"ノーマル": None, "メタル(ワルキューレ)": "chip-Vl", "メタル(エンペラー)": "chip-Em"}


def key_of(section, name):
    if section == "chip":
        return ("blade", CHIPS[name] or "chip-*") if name in CHIPS else None
    if section == "main":
        return ("blade", CX[name]) if name in CX else None
    if section in ("over", "assist"):
        letter = name.split("(")[0]
        if section == "assist":
            return "assist", "assist-" + letter
        return ("blade", OVER[letter]) if letter in OVER else None
    if section == "blade":
        return ("blade", BLADES[name]) if name in BLADES else None
    if section == "ratchet":
        return "ratchet", name
    if section == "bit":
        return "bit", name.split("(")[0]
    return None


HEADS = {"ロックチップ": "chip", "メインブレード": "main", "オーバーブレード": "over", "メタルブレード": "main",
         "アシストブレード": "assist", "ブレード(50音順)": "blade", "ラチェット一体ブレード": "blade",
         "ラチェット一体型ビット": "bit", "ラチェット": "ratchet", "ビット": "bit"}


def parse(html):
    t = re.sub(r"(?is)<(script|style).*?</\1>", "", html)
    t = re.sub(r"(?i)</tr>", "\n", t)
    t = re.sub(r"(?i)</t[dh]>", " | ", t)
    t = re.sub(r"<[^>]+>", "", t)
    section, name, samples, unknown = None, None, {}, []
    for line in t.split("\n"):
        line = unicodedata.normalize("NFKC", line).strip()
        if not line:
            continue
        bare = line.strip(" |")
        if bare in HEADS:
            section, name = HEADS[bare], None
            continue
        if section is None:
            continue
        sample = re.match(r"^(\d{1,2}\.\d)[^「\d]{0,12}「", line)
        if sample:
            if name:
                key = key_of(section, name)
                if key:
                    samples.setdefault(key, []).append(float(sample.group(1)))
                else:
                    unknown.append(name)
            continue
        cells = [c.strip() for c in bare.split("|")]
        head = None
        if section == "ratchet":                      # "013-60" = no. 01, ratchet 3-60
            m = re.match(r"^\d\d((?:\d|M)-\d\d)$", cells[0])
            head = m and m.group(1)
        elif section == "bit":
            m = re.match(r"^(?:\d\d)?([A-Z][A-Za-z]?\(.+?\))$", cells[0])
            head = m and m.group(1)
        else:                                         # "08 | シャークエッジ" or "08シャークエッジ"
            m = re.match(r"^\d{1,2}\s*(?:\|\s*)?([^\d\s|.「][^|]*?)(?:\s*\|.*)?$", bare)
            head = m and m.group(1).strip()
        if head:
            name = head
    return samples, sorted(set(unknown))


def main():
    if len(sys.argv) > 1:                             # a saved copy of the page, for testing
        html = open(sys.argv[1], encoding="utf-8").read()
    else:
        req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    samples, unknown = parse(html)
    parts = json.load(open(os.path.join(ROOT, "data/parts.json"), encoding="utf-8"))
    out, missing = {}, []
    for p in parts:
        kind, key = p["img"][4:-5].split("/")
        got = samples.get((kind, key))
        if not got and key.startswith("chip-"):
            got = samples.get((kind, "chip-*"))
        if not got:
            missing.append(p["name"])
            continue
        avg = round(sum(got) / len(got) + 1e-9, 1)
        out[f"{kind}/{key}"] = {"avg": avg, "min": min(got), "max": max(got), "n": len(got),
                                "heavy": round(avg + MARGIN(avg), 1)}
    print(f"{len(out)} of {len(parts)} parts have weights")
    print("no data:", " ".join(missing))
    print("source names not matched:", " ".join(unknown))
    if len(out) < 180:
        sys.exit("too few parts matched - the page layout may have changed; data/weights.js left as it was")
    with open(os.path.join(ROOT, "data/weights.js"), "w", encoding="utf-8", newline="\n") as f:
        f.write("window.WEIGHTS=" + json.dumps(out, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + ";\n")


if __name__ == "__main__":
    main()
