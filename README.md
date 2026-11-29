# 小鴨刷題 duck-dojo

每天 3 分鐘的演算法小課，跑在 iPhone 的 [Scriptable](https://apps.apple.com/app/id1405459188) 上：選擇題＋填空題、連勝、主畫面／鎖定畫面小工具、每日提醒。

## 檔案
- `小鴨刷題.js`：啟動器。放進 iCloud 雲碟 › Scriptable，只需安裝一次。
- `core.js`：主程式（題目、畫面、小工具、通知）。啟動器每次打開會自動下載最新版，小工具則每 6 小時檢查一次。

學習進度存在 iCloud 雲碟 › Scriptable › duck-dojo › state.json，不會上傳到這裡。

## 開發
- `src/web.html`：網頁版原始碼（也是題庫所在）。題目程式碼為 C++。
- `python3 tools/build.py`：由 `src/web.html` 產生 `core.js`。
