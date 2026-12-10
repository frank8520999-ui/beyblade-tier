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

- 無 `#`：首頁，四張部位卡片＋「我的陀螺」入口
- `#blade` `#ratchet` `#assist` `#bit`：各部位排行榜，S+/S/A/B/C/D 六級，可拖曳改等級、點零件編輯、匯出匯入
- `#mine`：我的陀螺
  - 勾選我的陀螺（產品清單，套組每顆分開、隨機包勾款式）→ 自動登記零件
  - 我有的零件（一個一個點）
  - 比賽配置建議：比賽三顆（零件不重複，3on3 規則，可勾「三顆打法不同」）、下一盒買什麼最划算（依效果／依 CP 值）、現在能組的主流配置、只差一個零件

## 資料檔與產生它們的程式

| 檔案 | 內容 | 由誰產生 |
|---|---|---|
| data/raw_tiers.tsv | 8 份玩家天梯表的原始列 | tools/fetch_tiers.py |
| data/parts.json / parts.js | 233 個零件（戰刃 123、固鎖 38、輔助 19、軸心 53），平均後的等級、照片路徑 | tools/build_data.py（也下載照片到 img/） |
| data/combos.js | 142 筆配置：95 筆比賽前四名＋47 筆玩家推薦 | tools/fetch_combos.py |
| data/products.js | 165 個產品、270 顆陀螺的零件組成與台灣建議售價 | tools/fetch_products.py |

資料都來自 beybladehub.app 的公開頁面（伺服器端產生的 HTML，可直接用 Python 抓）。
更新：在專案資料夾（Git Bash）

```
PYTHONIOENCODING=utf-8 python -I tools/fetch_tiers.py "$(pwd -W)/data/raw_tiers.tsv"
PYTHONIOENCODING=utf-8 python -I tools/build_data.py "$(pwd -W)"
PYTHONIOENCODING=utf-8 python -I tools/fetch_combos.py "$(pwd -W)"
PYTHONIOENCODING=utf-8 python -I tools/fetch_products.py "$(pwd -W)" "<新的空暫存資料夾>"
```

等級換算：天梯表 T0～T5（含 .5）→ 分數 0～10，同表取最佳、各表平均；<1.5 S+、<3.5 S、<5.5 A、<7 B、<9 C、其餘 D。購買建議：S+/S 推薦、A/B 視情況、C/D 不推薦。

## 發布

- claude.ai：用 claude-artifacts 的 `publish_files`（patch 模式）列出改過的檔案；`base_version` 先用 `get_artifact` 取得。
- GitHub：`git push origin main`，Pages 1～2 分鐘自動更新。這台電腦已記住 frank8520999-ui 的登入。
- 排程「陀螺天梯每週更新」（taskId `beyblade-tier-weekly-update`，每週一 9 點多，自動模式）：跑四支程式→安全檢查（零件<200、配置<50、產品<100 就還原不發布）→發布 claude.ai→commit＋push。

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
