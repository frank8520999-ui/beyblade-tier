# 陀螺零件天梯

戰鬥陀螺 X 的零件排行榜與配裝小幫手。

- 首頁四個入口：戰刃、固鎖、輔助戰刃、軸心，各自一頁，依 S+、S、A、B、C、D 排名
- 我的陀螺：勾選你有的陀螺，算出能組的比賽主流配置、零件不重複的比賽三顆，以及下一盒買什麼最划算

整個網站是靜態檔案：打開 `index.html` 就能用，資料在 `data/`，零件照片在 `img/`。

## 更新資料

在這個資料夾依序執行（Windows 上建議先設 `PYTHONIOENCODING=utf-8`）：

```
python tools/fetch_tiers.py data/raw_tiers.tsv
python tools/build_data.py .
python tools/fetch_combos.py .
python tools/fetch_weights.py
python tools/fetch_products.py . <一個新的空資料夾>
```

| 程式 | 做什麼 | 產生 |
|---|---|---|
| fetch_tiers.py | 抓多份玩家天梯表 | data/raw_tiers.tsv |
| build_data.py | 平均各表等級、下載零件照片 | data/parts.json、data/parts.js、img/ |
| fetch_combos.py | 抓比賽前四名與玩家推薦配置 | data/combos.js |
| fetch_products.py | 抓每個產品內含的零件與售價 | data/products.js |
