# 小鴨刷題 duck-dojo

每天 3 分鐘的演算法、SQL、Excel 小課，跑在 iPhone 的 [Scriptable](https://apps.apple.com/app/id1405459188) 上：選擇題＋填空題、連勝、主畫面／鎖定畫面小工具、每日提醒。

## 檔案
- `小鴨刷題.js`：啟動器。放進 iCloud 雲碟 › Scriptable，只需安裝一次。
- `core.js`：主程式（題目、畫面、小工具、通知）。啟動器每次打開會自動下載最新版，小工具則每 6 小時檢查一次。

學習進度存在 iCloud 雲碟 › Scriptable › duck-dojo › state.json，不會上傳到這裡。

## 題庫
`questions.json`，每題一列：`[單元, 類型, 題目, 程式碼, 選項, 解說, 語言, 難度?, 新增日期?, 詳解?]`
- 單元：cx（時間複雜度） hash two win prefix（前綴和） stack mq（單調佇列） bs ll tree bst（二元搜尋樹） trie heap bt graph uf（併查集） dijk（最短路徑） iv greedy dp1 dp2 knap（背包 DP） bit seg（線段樹） kmp（字串匹配） bitdp（狀態壓縮 DP）
- 類型：`mc` 選擇、`fill` 填空（程式碼裡剛好一個 `___`）、`tf` 是非（選項欄放 true/false）、`ord` 排程式碼（Parsons：程式碼欄留空，選項欄依**正確順序**列出 4～7 段程式碼，一段可以用 `\n` 包含多行，總共不超過 10 行；一定要標語言；會順序互換也對的行要合成同一段）
- `ord` 題要在 `tools/check_ord.py` 有該單元＋語言的測試外框，推送前會把正確順序接起來實際編譯／執行
- 選項的**第一個是正解**，畫面上會自動打亂；選擇題的錯誤選項要和正解一樣具體，正解不能明顯比較長（自帶說明）——超過最長錯誤選項 1.5 倍又多 8 字以上，`tools/validate.py` 會報錯
- 難度 3 的演算法填空題（小變化：條件改一點，模板要改哪一行）要在 `tools/check_var.py` 的 `CASES` 補一列：測試外框（輸入用詳解裡舉的例子）、正解輸出、每個錯誤選項的輸出（會當掉寫 `'錯誤'`）、Python 暴力比對；選項等寬字不超過 13 格才會排成兩欄，每一題都要看一下 4 個選項在 375×760 是不是都看得到（題目超過 3 行、選項又排成一欄時，程式碼不到 10 行也會被底部按鈕蓋住；`tools/smoke.py` 的 width 情境會逐題量測演算法與 Excel 題目，選項被蓋住就失敗）
- 時間複雜度的難度 3 題（給一段程式選複雜度，正解要是 O(n)／O(n log n)／O(n²)）要在 `tools/check_cx.py` 的 `CASES` 補一列：在哪幾行前面插計數、輸入怎麼產生、跑哪些 n；會實際執行量步數，確認正解的成長方式最吻合、其他兩種明顯不吻合
- 難度 1 觀念、2 語法／模板、3 小變化；新增日期 `YYYY-MM-DD` 會在首頁顯示「本週新增」
- 語言：`""` 兩種語言共用（純觀念、沒有程式碼）、`"cpp"` 只出現在 C++、`"py"` 只出現在 Python；有程式碼或語法專屬的題目一定要標語言
- 使用者可在首頁左上角切換 C++ / Python
- 題目 ID 由「單元｜題目｜程式碼｜語言」算出：改既有題目的這幾欄（例如程式碼太寬要拆行）會讓那題的複習進度失效，要在 `src/web.html` 的 `MOVED` 加「舊 ID → 新 ID」，`tools/check.py` 會比對上一版擋下漏加的
- 題目文字提到 LeetCode 題名（例如 Container With Most Water、打家劫舍）時，要在 `src/web.html` 的 `PB` 加一列：關鍵字、題號與中文名、一句「這題在問什麼」，作答時會顯示「題目背景」卡片
- 詳解（填空題與所有新題必填，舊的選擇／是非題陸續補上）：寫給第一次學這個觀念的人，3～5 句：為什麼正解對、錯誤選項錯在哪、一個具體的小例子。要填詳解時，難度與新增日期也要填（舊題沒有日期可填 `""`）
- 作答後按「看詳解」會顯示：完整程式碼（填空處補上正解）、你的答案 vs 正解、解說、詳解，再接該單元的教學

## 課程
`src/web.html` 的 `COURSES`：`algo` 演算法（C++ / Python 可切換）、`sql` SQL、`xl` Excel、`n1` 日文 N1。每門課有自己的 `sec`（大單元與關卡），關卡依 `sec` 的順序解鎖；連勝、經驗值、連勝保護全部共用。使用者在首頁左上角切換，存在 `state.course`（預設 `algo`）。
- SQL 關卡代號以 `sql` 開頭、Excel 以 `xl` 開頭，兩者都要放進 `U`、`COURSES` 與 `tools/validate.py` 的 `UNITS`
- 日文 N1（`COURSES.n1`，`lang:'jp'`）：關卡代號以 `jp` 開頭（文法 `jpg1`…），題目語言一定是 `"jp"`（`validate.py` 會擋）。填空題的「程式碼」欄放一句日文，句中剛好一個 `___`；畫面上會自動換行、用日文字型（`lang="ja"`），不會出現「程式碼」字眼。教學的句型整理放在 guide.json 的 `jp` 欄位（每行一個句型，顯示成「句型與接續」清單），沒有 `demo`、`more`。內容規則：每個句型的意思、接續、用法至少對照兩個公開來源並寫進 `read`；漢字附讀音（括號平假名）；例句和題目自己寫，不抄歷屆試題與教材；錯誤選項要確定放進句子是錯的（接續錯、意思錯或語氣錯），不能只是比較不自然；不寫「N1 必考」
- 題目語言：SQL 關卡用 `"sql"`（或 `""` 純觀念）、Excel 關卡用 `"xl"`（或 `""`）；程式碼欄放 SQL 查詢或 Excel 公式，SQL 註解用 `--`
- SQL 題目寫 MySQL（LeetCode 預設）和 SQLite 都能跑的標準寫法；兩者行為不同時（例如 WHERE 用別名、雙引號字串）以 MySQL／標準 SQL 為準並在詳解說明。需要資料時在程式碼欄用 `--` 註解列出 3～7 列的小資料表（格式：`-- 表名 表`、`-- 欄 | 欄`、`-- 值 | 值`，只有一欄時不用 `|`、資料列之間不能插其他註解，後面接查詢）。附資料表的 SQL 選擇題由 `tools/check_sql.py` 用 SQLite 實際執行：結果要是單欄，正解寫成各列值用 `, ` 接起來（沒有結果寫「沒有任何結果」），錯誤選項不能也一樣
- SQL 難度 3 的「小變化」填空題（條件改一點，查詢要改哪裡）：程式碼欄附小資料表（格式同上）＋有一個 `___` 的查詢，要在 `tools/check_sqlvar.py` 的 `CASES` 補一列：正解和每個錯誤選項填進去實際執行的結果（每列用 `, ` 接、多欄用 ` | `、會報錯寫 `'錯誤'`），詳解照這些結果寫；錯誤選項的結果不能等於正解。錯誤選項要避開 SQLite 和 MySQL 結果不同的寫法（`IS NOT` 接一般值、`MAX(a, b)`、GROUP BY 沒包含 SELECT 的欄位、同分沒指定順序），只有兩邊都會報錯的才寫 `'錯誤'`。`-v` 印出每個選項的結果
- SQL 的日期／字串函數寫 MySQL 的（DATEDIFF、DATE_ADD／DATE_SUB(d, INTERVAL n DAY)、DATE_FORMAT、YEAR／MONTH／DAY、LEFT／RIGHT、CONCAT、CONCAT_WS、CHAR_LENGTH、LENGTH）和 GROUP_CONCAT（DISTINCT、ORDER BY、SEPARATOR）：`tools/sqlrun.py` 照 MySQL 的規則補進 SQLite（CONCAT 遇到 NULL 是 NULL、LENGTH 算位元組、加月份遇到月底調成月底；GROUP_CONCAT 一定要寫 ORDER BY，順序才固定，不能用中文欄位排序，DISTINCT 只能用同一個欄位排序），`check_sql.py` 每次先跑對照 MySQL 結果的自我測試。日期一律寫成補零的 `'YYYY-MM-DD'`（沒補零會報錯）；不支援 `日期 + INTERVAL`；含時間的資料不要剛好落在午夜（SQLite 用文字比較，'2019-07-27 00:00:00' 和 '2019-07-27' 不相等，MySQL 相等）
- Excel 題目用 Microsoft 365 的函數（XLOOKUP、FILTER 可用），公式以 `=` 開頭；題目要給一張小表格（儲存格位置 A1、B2…）讓人推算結果
- Excel 小表格寫在程式碼欄，格式固定（`tools/xlrun.py` 會解析）：第一行 `  | A    | B` 欄標、之後 `1 | 匯率 | 30` 每列一行，最後 `B3 =A3*$B$1` 公式行（公式後面空兩格以上可寫說明，引號裡的空白不算；CONCAT、TEXTJOIN、IFS 等新函數照 Excel 的樣子寫，xlrun.py 會自動加 `_xlfn.` 前綴）。有表格的 xl 選擇／填空題要在 `tools/check_xl.py` 的 `CASES` 寫檢查，推送前用 LibreOffice 實際計算：正解要算得出來、錯誤選項不能也對。題目沒有公式時（例如樞紐分析表「北區會顯示多少」），用 `('eq', 等價公式, 預期)` 以 SUMIFS／COUNTIFS 等公式在題目表格上算出預期值；表格後面可以寫一行欄位設定（例如 `列：地區　值：加總 - 金額`），不會被當成資料。表格裡寫 `2026/12/3` 會當成真正的日期，結果的日期顯示成 `2026/12/3`、兩個日期相減顯示天數，以 EDATE／EOMONTH／WORKDAY 開頭的公式格視為已設成日期格式（Excel 預設會顯示序號，題目要註明）。XLOOKUP、XMATCH（預設的完全比對）會自動換成等價寫法再計算。FILTER、SORT、UNIQUE 由 xlrun.py 照 Excel 的規則另外算：整格公式就是這些函數時，結果（溢出的每一格）用「、」接起來，例如 `tea、TEA、coffee`，多欄的一列內用空白（`tea 北區 30、coffee 北區 80`），找不到是 `#CALC!`、溢出範圍有東西是 `#SPILL!`；外面包 COUNTA、TEXTJOIN、INDEX 等也能算。只支援由上往下、FILTER 第一個引數要是範圍；SORT 不能排中文（Excel 依地區設定用筆畫或注音）或有空白格的範圍，會直接報錯。公式裡的日期文字（`="2026/12/3"+1`）和 DATEDIF 寫反（#NUM!）已和 Excel 一致
- Excel 教學範例（`demo.xl` 表格＋`demo.chk`：`[前綴, 公式所在格, 公式, 複製到哪一格]`）由 `tools/check_xl.py` 計算，結果要和 `out.xl` 一字不差（`python3 tools/check_xl.py --write` 產生）；Excel 範例沒有 `lc`，不會出現 LeetCode 連結與打勾步驟，`talkT` 可把「面試時這樣講」換成「工作上這樣用」。模板裡 `=… 往下拉 → =…` 的寫法也會自動驗證
- 教學（guide.json）：SQL 關卡把模板放在 `sql` 欄位、Excel 放在 `xl` 欄位（取代 `cpp` / `py`）；`demo.out` 也用 `sql` / `xl` 當 key。SQL 範例（`demo.sql`，要含 CREATE TABLE／INSERT）由 `tools/check_sql.py` 用 SQLite 實際執行，結果必須和 `out.sql` 一字不差（格式：第一行欄名，每列用 ` | ` 分隔）；模板 `sql` 與 `tpl2.sql` 也會接在範例的建表敘述後面執行。SQL 的 `ord` 題在 `tools/check_ord.py` 用範例資料表實際執行（題目沒寫 ORDER BY 時，外框第三個欄位寫 `'不比順序'`，只比欄名和每一列）

## 辨識模式
`src/web.html` 的 `REC`：`[題名或情境, 關卡, 這題在問什麼, 為什麼用這個方法, 其實也解得出來的關卡?]`，上課時出「最適合用哪個模式／哪一關學的方法？」，錯誤選項從同一門課的關卡挑、不會挑到第 5 欄。SQL 用 LeetCode 題名（題目文字提到時一樣要有 `PB`），Excel 用工作情境（不算 LeetCode 題名）。
- SQL 的 REC 說明裡寫出的 SQL，要在 `tools/check_rec.py` 的 `CASES` 補一筆：說明裡的 SQL 片段（`frag`，要原封不動出現在說明裡）、照說明寫成的完整查詢、LeetCode 範例資料與答案，說明提到「這樣寫會錯」的寫法也列進 `wrong`（範例要看得出差別，看不出來就自己加一組資料）。推送前用 `sqlrun.py` 實際執行，漏補或結果不對都會擋
- 演算法的 REC 要在 `tools/check_rec_algo.py` 補一筆 `case(...)`：說明裡的關鍵句（`frag`，要原封不動出現在說明裡）、照說明寫成的 Python 解法、LeetCode 範例、隨機小資料與暴力解（每題比對 400 組，暴力解不能和解法用同一個想法），說明提到「這樣寫會錯」的寫法列進 `wrong`。`-v` 印出每一題
- Excel 的 REC 要在 `tools/check_rec.py` 的 `XL_CASES` 補一筆：說明寫出的每個 `=公式` 都要列進 `frag`，放在用說明例子做成的小表格上（`t`、`f`、`want`）用 `xlrun.py` 實際計算，說明提到的錯誤寫法列進 `wrong`；說明沒有公式（例如樞紐分析表）寫 `none`。`python3 tools/check_rec.py xl` 只跑 Excel

## 大單元
演算法課程的大單元（`COURSES.algo.sec`）：7 個大單元，每個單元列出包含的關卡。新增關卡時要放進某個單元。每個單元最後有「單元綜合練習」，單元內每關都上過一堂後開放，混合出題。

新增關卡：在 `src/web.html` 的 `U`、該課程的 `COURSES[...].sec` 與 `tools/validate.py` 的 `UNITS` 加上代號（prefix、mq、bst、uf、dijk、knap、seg、kmp、bitdp 都是這樣補上的，演算法關卡目前全部開放）。guide.json 還沒有這個 key 時，路徑上顯示「準備中」；補上教學後自動開放（`tools/check.py` 會用拿掉 bitdp 教學的頁面副本測試「準備中」）。

## 教學
`guide.json`：每個單元一份教學，欄位 `an` 生活比喻、`idea` 核心觀念、`when` 什麼時候用、`ex` 一步一步的範例（`t` 題目、`s` 步驟）、`cpp` / `py` 模板、`pit` 常見錯誤。`demo` 完整範例（LeetCode 題號 `lc`、可執行的 `cpp` / `py` 程式、實際執行輸出 `out`、`talk` 面試時怎麼講）、`more` 延伸練習題、`read` 延伸閱讀。範例程式改動後要實際編譯執行，更新 `out`。第一次進某個關卡會先顯示，點關卡也可以隨時看。
- 進階段落 `tpl2`（`t` 標題、`note` 說明、`ex` 逐步範例、`cpp` / `py`），需要第二段時用 `tpl3`（例如圖論的 BFS 最少步數＋拓撲排序）。演算法的進階段落要在 `tools/check_tpl.py` 的 `HARNESS` 補測試外框與預期輸出，推送前會實際編譯／執行（目前涵蓋圖論）
- 挖空練習 `demo.fade`：`{"cpp": [空格×3], "py": [空格×3]}`，每個空格 `{"f": 在範例裡只出現一次的一段文字, "b": f 裡面要挖掉的部分（省略就是整段 f）, "w": [3 個錯誤選項], "e": 為什麼}`。第 1 個空格是第 1 輪（挖 1 空），3 個一起是第 2 輪（由上往下依序填）；畫面只顯示函式本體（拿掉 #include／import 和 main／最後的測試呼叫），空格不能放在被拿掉的地方。`tools/check_fade.py` 會把正解和每個錯誤選項代回範例實際執行：正解輸出要等於 `out`，錯誤選項不能得到同樣的輸出（`-v` 印出每個錯誤選項的結果，「為什麼」照實寫）。範例程式改了，挖空資料要跟著檢查。Excel 用 `{"xl": [空格×3]}`：空格只能挖在 demo.xl 的主公式（和 demo.chk 第一列同一行）裡，check_fade.py 用 LibreOffice 把主公式往下拉的每一格算出來比對；手機上顯示整張表格，說明卡只列「格子 → 值」。挖空練習上方的說明卡用 `demo.zh`＋`demo.inp`；如果裡面提到要挖掉的函數或關鍵字（例如「在 F2 寫 SUMIF」），另外寫 `demo.fdesc`（只給挖空練習用、不提到答案），check_fade.py 會擋

## 開發
- 推送前一律執行 `python3 tools/check.py`（驗證、建置、語法、模擬 Scriptable、瀏覽器實際上一堂課）
- 瀏覽器測試在 `tools/smoke.py`，分成幾個情境同時跑（`sql`、`excel`、`algo1`～`algo4`、`width`、`home`）；每個情境用全新的頁面，需要的進度自己先寫進 localStorage，不能依賴別的情境。改畫面時可以只跑一個：`python3 tools/smoke.py $(which google-chrome) dist/web.html excel`（推送前仍要跑完整的 check.py）
- 手機寬度（375）上，SQL／Excel 教學的程式碼框不能需要左右捲動（check.py 逐行量測）：長說明放上一行、「往下拉 →」後面換行、長運算式與 CREATE TABLE 拆行
- 改善清單見 ROADMAP.md，更新紀錄見 CHANGELOG.md
- `src/web.html`：網頁版原始碼（題目由 build 注入）
- `python3 tools/validate.py && python3 tools/build.py`：驗證題庫並產生 `dist/web.html` 與 `core.js`
- 間隔複習：答對 3 → 7 → 21 → 60 天，答錯隔天再出

## 題目回報
作答後的「看詳解」頁有「這題怪怪的？回報給我」，會開一張標題為 `[題目回報] …` 的 GitHub issue，內容附題目、選項、使用者的答案與題目 ID。每週排程會讀取並處理這些 issue。
