---
name: beyblade-tier
description: 「陀螺零件天梯」戰鬥陀螺 X 排行榜與配裝網站的接手指南：網址、檔案架構、資料更新程式、發布到 claude.ai 與 GitHub Pages 的方式、踩過的坑和使用者定下的規則。改這個專案前先讀。
---

# 陀螺零件天梯（beyblade-tier）

戰鬥陀螺 X 的零件排行榜＋配裝小幫手。純靜態網站：一個 `index.html` 加上 `data/*.js` 資料檔和 `img/` 零件照片，不需要伺服器。

## 網址

| 版本 | 網址 | 說明 |
|---|---|---|
| claude.ai 私人版 | https://claude.ai/artifact/N3aToeYYBGicdfS4hY3tTR | artifact slug `aa6c056b-e83b-4acf-a6bf-da89f60559a8`；只有使用者看得到；宣告了 db、user、downloads |
| 公開版 | https://frank8520999-ui.github.io/beyblade-tier/ | GitHub Pages，main 分支根目錄 |
| GitHub | https://github.com/frank8520999-ui/beyblade-tier | 帳號 **frank8520999-ui**（不是使用者其他專案的 he01166575） |

## 頁面結構（index.html，靠網址 # 切換）

- 無 `#`：首頁，四張部位卡片（手機兩欄）＋資料更新時間＋「我的陀螺」入口
- `#blade` `#ratchet` `#assist` `#bit`：各部位排行榜，S+～D 六級、等級跳轉鈕；手機篩選收在「篩選」鈕、零件三欄方格
  - 平常只能看；按「編輯排行」才有新增、復原、匯出匯入，才能拖曳
  - 點零件開資訊卡：重量、來源產品、**哪一盒有**、原裝配置、建議配置
- `#mine`：我的陀螺，三個分頁
  - 勾陀螺：產品清單（套組每顆分開、隨機包勾款式，每顆有自己的實物照）＋我有的零件
  - 配置建議：比賽三顆（零件不重複，可勾「三顆打法不同」，附「零件從哪來」）、現在能組的、只差一個零件（缺的零件滑過／點一下看哪一盒有）
  - 該買什麼：下一盒買什麼最划算（依效果／依 CP 值）

## 資料檔與產生它們的程式

| 檔案 | 內容 | 由誰產生 |
|---|---|---|
| data/raw_tiers.tsv | 8 份玩家天梯表的原始列 | tools/fetch_tiers.py |
| data/parts.json / parts.js | 265 個零件（戰刃 152、固鎖 38、輔助 19、軸心 56） | tools/build_data.py（也下載照片到 img/） |
| data/unrated.json | 32 個沒有天梯表評過的零件，併入 D 級並標「未評級」 | **手動維護**（build_data.py 讀它） |
| data/combos.js | 比賽前四名＋玩家推薦配置（上次約 142 筆） | tools/fetch_combos.py |
| data/products.js | 177 個產品的零件組成、建議售價、照片位置 | tools/fetch_products.py |
| img/bey.webp | 所有陀螺實物照併成的一張大圖（128px 一格、每列 18 格） | tools/fetch_products.py |
| data/names.js | 軸心、輔助戰刃字母代號的英文全名（74 個） | tools/fetch_names.py |
| data/weights.js | 每個零件的平均重量、偏重門檻、實測範圍（241 個；偏重＝平均＋0.3g，10g 以下零件＋0.1g；來源：kyoganken.sakura.ne.jp） | tools/fetch_weights.py（日文名對照表寫在程式裡，新零件要手動加） |
| data/updated.js | 首頁的「資料更新時間」 | tools/stamp.py（資料有變才寫） |

注意：每週排程目前**沒有**跑 fetch_weights.py，重量要手動更新（跑完再跑 stamp.py、發布 data/weights.js）。

資料都來自 beybladehub.app 的公開頁面（伺服器端產生的 HTML，可直接用 Python 抓）。
更新：在專案資料夾（Git Bash），依序執行

```
PYTHONIOENCODING=utf-8 python -I tools/fetch_tiers.py "$(pwd -W)/data/raw_tiers.tsv"
PYTHONIOENCODING=utf-8 python -I tools/build_data.py "$(pwd -W)"
PYTHONIOENCODING=utf-8 python -I tools/fetch_combos.py "$(pwd -W)"
PYTHONIOENCODING=utf-8 python -I tools/fetch_products.py "$(pwd -W)" "<新的空暫存資料夾>"
PYTHONIOENCODING=utf-8 python -I tools/fetch_names.py "$(pwd -W)"
PYTHONIOENCODING=utf-8 python -I tools/fetch_weights.py
PYTHONIOENCODING=utf-8 python -I tools/stamp.py "$(pwd -W)"
```

### fetch_products.py 裡手寫的例外（來源頁面不完整或有錯）

- `EXTRA_BEYS`：CX-20 補鮫鯊狂鱗、魔導神杖兩顆＋備用零件（依日本部落格整理，未對到官方頁面）；UX-10 加備用零件。
- `FIRST_PARTS`：UX-10 第一顆被讀錯（把「U」當軸心），固定為 3-85BS。
- `MISSING_PARTS`：FC 巴塞隆納開球套組補惡魔戰鎚。
- `SERIES`：聯名系列名稱（漫威、星際大戰、變形金剛、侏羅紀世界），供搜尋。
- 「HOp」是輔助 H＋軸心 Op，不是軸心。
- 套組頁面沒有每顆照片時（聯名套組），改用文字讀名稱與零件連結。

等級換算：天梯表 T0～T5（含 .5）→ 分數 0～10，同表取最佳、各表平均；<1.5 S+、<3.5 S、<5.5 A、<7 B、<9 C、其餘 D。購買建議：S+/S 推薦、A/B 視情況、C/D 不推薦。

## 發布

- claude.ai：用 claude-artifacts 的 `publish_files`（patch 模式）列出改過的檔案；`base_version` 先用 `get_artifact` 取得。
- GitHub：`git push origin main`，Pages 1～2 分鐘自動更新。這台電腦已記住 frank8520999-ui 的登入。
- 排程「陀螺天梯每週更新」（taskId `beyblade-tier-weekly-update`，每週一 9 點多，自動模式）：跑五支抓資料程式→安全檢查（零件<250、配置<50、產品<150、全名<60 就還原不發布）→stamp.py→發布 claude.ai→commit＋push。排程要這台電腦的 Claude 應用程式開著才會跑。使用者決定維持每週。

## 本機預覽

`.claude/launch.json` 設定 `tier-site`：`python -m http.server 8790`（autoPort false）。用 Claude 的 preview_start 開。

## 本機儲存（localStorage 鍵）

`beytier.v3` 排行榜編輯、`beytier.owned.v1` 我有的零件、`beytier.beys.v1` 勾選的陀螺、`beytier.balance` 平衡開關、`beytier.mine.ts` 最後修改時間。claude.ai 版另外同步到 db 的 `data/users/<id>/mine`（較新的一份勝出）。

## 踩過的坑

- 預覽伺服器埠號：preview 工具會自動換埠，但 `http.server` 的埠是寫死在參數裡，兩邊對不上就打不開。已改成 8790＋`autoPort:false`。
- localStorage 在 `data:` 網址（file 預覽）不能用，要用 http 伺服器測。
- 卡片清單放在限高捲動框裡、卡片又有 `overflow:hidden` 時，格線會把每列壓扁；要加 `grid-auto-rows:max-content`。
- 舊官方產品照片（raw/、tools/crop.py）已不用：官方照片沒標零件名，改用 BeybladeHub 的單零件照。
- fetch_products.py 會快取下載的頁面，每次更新都要給新的空資料夾。
- 沒附照片的套組曾整盒被程式略過（漫威、星戰等 12 盒）。改抓資料程式後要比對「列出幾個、讀到幾個」。目前只有兩盒單賣軸心組沒收。
- 262 張照片逐張發布到 claude.ai 太笨重，改併成一張大圖用 CSS 截格子。products.js 和 bey.webp 必須一起發布。
- 新變數 `editing` 和原有的撞名，整頁空白。改完 index.html 一定要在瀏覽器開一次看主控台。
- CX 的主戰刃要有紋章，金屬刃還要超越刃；自動配裝曾漏掉。
- 使用者看到舊畫面多半是瀏覽器暫存，請按 Ctrl+F5。
- Git Bash 讀 Windows 產生的檔案可能帶 `\r`，迴圈讀檔名會壞掉；用 Python 處理比較穩。
- 第一次推送到 frank8520999-ui 時，電腦記住的是 he01166575 而被拒（403）；遠端網址改成 `https://frank8520999-ui@github.com/...` 會跳登入。登入期間不要中斷指令，否則瀏覽器停在 127.0.0.1 空白頁、沒存到登入。用背景執行比較安全。
- GitHub Pages 網址區分大小寫，Windows 不分；照片檔名要和 data 裡的路徑大小寫一致。

## 和使用者講好的規則

- 等級只用 S+、S、A、B、C、D 六級。
- 首頁四個部位入口、各部位各一頁。
- 每種零件只列一次，不列顏色／塗裝版本。
- claude.ai 私人版頁面不寫資料來源；公開版頁尾要有來源小字（頁面用「沒有 `window.claude`」判斷是公開版）。
- 登記陀螺用勾選清單，不要搜尋＋按鈕。
- 請使用者到網站操作時，每一步都給可點的網址。
- 技術筆記要用白話解釋。
- claude.ai 版和公開版兩個都保留，改版兩邊一起發布。
- 配置名稱寫全名（部位＋名稱，字母代號附英文全名）。
