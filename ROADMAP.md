# 小鴨刷題 改善清單

自動改善排程（每 6 小時）每次從「待辦」挑**一項**最有價值、做得完的項目實作，完成後移到「已完成」並寫進 CHANGELOG.md。可以新增、調整、刪除待辦項目，但要寫一句理由。

## 使用者與目標
- 使用者：剛入行的工程師，iPhone、沒有 Mac，用 Scriptable 跑小鴨；繁體中文；可切換 C++ / Python
- 小鴨的定位：每天 3 分鐘、低難度、保持接觸；很多觀念是第一、二次學，需要完整易懂的教學
- 長期目標：LeetCode Medium 九成、Hard 五成（真正刷題交給「刷題道場」與 LeetCode，小鴨負責保持手感與打底）

## 待辦（由上到下優先）
標記：【大】一次執行只做這一項；【小】一次執行最多可做 3 項。使用者提出的需求優先。

依學習研究排序（見下方「設計依據」）：
- [ ] 【大】補 SQL 課程「準備中」關卡（使用者要求：做 SQL & Excel 版的刷題）。一次做一關，依序：~~sqlsel~~ → ~~sqlord~~ → ~~sqlnull~~ → ~~sqlagg~~ → ~~sqlgrp~~ → ~~sqlcase~~ → ~~sqljoin~~ → ~~sqlsub~~ → ~~sqlwin~~（已完成）→ sqldate（下一次就做這關，也是 SQL 最後一關；DATE 比較、日期加減、DATE_FORMAT／字串函數，MySQL 和 SQLite 日期函數寫法不同，要先想好 check_sql.py 怎麼驗證，例如只出兩邊都能跑的寫法、或在詳解註明 MySQL 寫法）。每關要：guide.json 加同名 key（模板放 `sql` 欄位）＋用 sqlite3 實際執行的完整範例（輸出寫進 out.sql）＋ 8 題以上（語言標 sql 或 ""，所有新題附詳解，題目附小資料表；附資料表的選擇題答案寫成「單欄結果用 , 接起來」，tools/check_sql.py 會實際執行比對）；格式見 README「課程」 — 理由：使用者想同時練 SQL，路徑已放好、內容逐步補上
- [ ] 【小】選擇題與是非題補詳解（雙指針、雜湊表、滑動窗口已完成；其他單元約 87 題只有一句解說），每次補 2～3 個單元，從使用者已解鎖的前面關卡往後補，下一批是堆疊、二分搜尋、鏈結串列；題目提到 LeetCode 題名但 PB 沒有的也順便補：為什麼正解對、錯誤選項錯在哪、一個具體例子 — 理由：使用者回報答錯時只看到一句話，不知道自己為什麼錯
- [ ] 【大】補「準備中」關卡（路徑上已經放好，使用者要求先上架、之後補）。一次做一關，依序：prefix 前綴和 → mq 單調佇列（滑動窗口最大值）→ bst 二元搜尋樹 → uf 併查集 → dijk 最短路徑（Dijkstra）→ knap 背包 DP → seg 線段樹／樹狀陣列 → kmp 字串匹配 → bitdp 狀態壓縮 DP。每關要：guide.json 加同名 key（加了就自動開放）＋可執行完整範例（實際編譯執行、輸出寫進 out）＋ 8 題以上（填空必附詳解，所有新題附詳解）＋ REC 加 2 題辨識模式＋題目提到 LeetCode 題名時補 PB — 理由：使用者一天上一兩關，先讓路徑完整、內容逐步補上
- [ ] 【大】逐步放手路線第二步：用每關教學的完整範例程式碼自動產生「挖 1 個空 → 挖 3 個空」的練習（同一段程式碼逐步挖空），接在路線的「看教學」和「排程式碼」之間 — 理由：第一步（關卡頁路線＋LeetCode 打勾）已完成，還缺研究建議的漸進挖空
- [ ] 【小】（單元綜合練習已提供單元內的交錯練習）關卡學完後加重交錯練習：每天的課在已解鎖 2 個以上關卡時，混入 2～3 題其他已學關卡的題目，並多出 1 題「辨識模式」題
- [ ] 【小】圖論教學補「拓撲排序」與「BFS 最短步數」段落（類似二分搜尋的 tpl2）＋題目
- [ ] 【小】其他關卡也加排程式碼題（雙指針、滑動窗口、堆疊、二元樹遍歷、一維 DP 各 C++ / Python 一題，記得在 tools/check_ord.py 補測試外框）— 理由：目前只有 4 個關卡有這個題型，其他關卡的模板也需要「排序」這一步來銜接逐步放手路線
- [ ] 【小】演算法教學的程式碼框在手機上要左右捲動：check.py 量測 375 寬有 68 個框（教學＋題目）放不下，多半是行尾的中文註解和 cout 長行。逐關把行尾註解移到上一行、長行拆開（改完重新編譯執行、更新 out），改好的關卡加進 check.py 量測的「一定要放得下」清單 — 理由：初學者在手機上看模板時，註解常常被切在畫面外，要左右滑才看得到
- [ ] 【小】首頁顯示「最常錯的單元」與「本週 XP」
- [ ] 【小】每日提醒：如果 21:00 那次沒上課，23:00 再補一次語氣比較急的提醒
- [ ] 【小】Scriptable 畫面頂端與 Scriptable 本身的關閉／分享按鈕重疊的問題：首頁已改為固定頂端列，課程與教學頁仍需在實機確認

## 設計依據（學習研究）
- 練習測驗與分散練習效用最高（Dunlosky et al., 2013）→ 出題＋間隔複習（已有）
- 初學者先看完整範例，再逐步挖空放手（worked example / faded examples；程度提高後範例效果會下降）
- Parsons problems：學習成效與從頭寫程式相當、較省時、較不挫折（Ericson et al., 2023）
- 交錯練習提升「看題目選解法」的能力，但要先有基本熟悉，且學習者會覺得比較難（Rohrer 等）

## 規則
- 不能讓使用者既有的進度（state.json：days、crowns、srs、xp、lang、guide）失效；新增欄位要有預設值
- 不改 `小鴨刷題.js`（啟動器），改了使用者必須手動重裝
- 題目格式與內容規範見 README；新程式碼範例要實際編譯／執行，輸出寫進 guide.json
- 每次推送前必須 `python3 tools/check.py` 全部通過
- CHANGELOG.md：新的紀錄寫在最上面那個 `## 日期` 段落的**最上方**；這一段的前幾條會變成手機的更新通知和 app 裡的「小鴨更新了」，所以要寫使用者看得懂的白話（例如「新增前綴和關卡」）

## 已完成
- 2026-12-04 SQL 第九關「視窗函數」上線（第 4 單元「進階分析」第一關）：教學（發成績單在每張考卷寫名次的比喻、Amy／Ben／Cat／Dan 同分時 ROW_NUMBER／RANK／DENSE_RANK 逐步比較、三種排名＋PARTITION BY＋AVG() OVER 模板、「每組前幾名與第 N 高」第二模板（CTE 裡算 DENSE_RANK、外層 WHERE drk <= 3；第二高的薪水包 MAX 找不到回傳 NULL）、常見錯誤含名次寫在 WHERE、同分用 ROW_NUMBER 只留一個、RANK = 2 找不到第二高、OVER 的 ORDER BY 不保證輸出順序、AS rank 在 MySQL 8.0 是保留字、PARTITION BY 寫成 GROUP BY、MySQL 5.7 沒有視窗函數；LeetCode 184 完整範例＋SQLite 實際執行結果 IT Jim／Max、Sales Henry）、13 題（含 1 題排程式碼、全部附詳解，6 題附資料表由 check_sql.py 實際執行；2 題填空填回正解用 SQLite 執行並確認錯誤選項結果不同或報錯；「WHERE rk = 1」題實測 SQLite 也報錯）、PB 補「分數排名」「部門工資最高的員工」；check_ord.py 新增 Employee／Department 表外框，並支援「不比順序」（LeetCode 184 不要求輸出順序，只比欄名和每一列）；瀏覽器測試上完 sqlsub 後接著走完 sqlwin 一堂課，375 寬教學程式碼框不用左右捲動、頁面沒有橫向捲動，淺色／深色截圖確認（排程式碼的長行拆短避免折行）。延伸閱讀 2 個 MySQL 8.0 手冊連結已用搜尋確認。下一次做 SQL 第十關 sqldate
- 2026-12-04 使用者要求：Excel 第八關「FILTER、SORT、UNIQUE」上線（第 3 單元「資料分析」第二關，Excel 課程 8 關全部開放）：教學（影印機一次印出一整疊＝溢出的比喻、6 筆業績撈出北區／排行榜／地區清單的逐步範例、FILTER 而且用 *、或者用 +、找不到時第三個引數、SORT 第幾欄與 -1、UNIQUE 與只出現一次、組合 SORT(FILTER)／COUNTA(UNIQUE)／SUM(FILTER) 模板、「公式版報表：UNIQUE＋SUMIFS 與 E2#」第二模板銜接上一關樞紐分析表、常見錯誤含 #SPILL! 被擋住、#CALC! 找不到而 IFNA 接不住、往下拉反而擋住溢出、AND 不能用在 FILTER、SORT 第幾欄從範圍數起、SORT 中文依地區設定、舊版 Excel #NAME?；業績清單完整範例 9 個公式由 check_xl.py 實際計算）、14 題（全部附詳解，11 題附表格由 check_xl.py 實際計算，包含 #CALC!、#SPILL! 與用 eq 確認 + 或者／小到大等錯誤選項的結果；填空題填入 COUNT、SUM 等錯誤選項確認算不出正解）；瀏覽器測試上完 xlpvt 後接著走完 xlarr 一堂課，375 寬淺色／深色截圖確認、頁面沒有橫向捲動。延伸閱讀 4 個 Microsoft 支援連結已用搜尋確認。下一次做 SQL 第九關 sqlwin
- 2026-12-04 三個【小】：(1) tools/xlrun.py 讓 FILTER／SORT／UNIQUE 也能驗證：範圍的值與 FILTER 每列的條件交給 LibreOffice 算，三個函數照 Excel 規則在 Python 算（FILTER 空白格變 0、找不到是 #CALC!、UNIQUE 不分大小寫、SORT 數字在文字前且同值維持原順序、溢出範圍有東西是 #SPILL!），整格就是這些函數時結果顯示成「紅茶、綠茶」（多欄用空白），外面包 COUNTA／TEXTJOIN／INDEX／SUM 等時換成陣列常數 {…} 再交給 LibreOffice；SORT 遇到中文（排序依地區設定）或空白格、由左往右、FILTER 第一個引數不是範圍都直接報錯；check_xl.py 加 20 個溢出自我測試與 6 個拒絕測試；(2) 日期和 Excel 不同的兩處修好並加 10 個自我測試：DATEDIF 開始日比結束日晚改成和 Excel 一樣是 #NUM!（原本 #VALUE!）；公式裡的 "2026/12/3" 在 + - * / 旁邊或日期函數的引數裡會當成日期（換成 LibreOffice 認得的 2026-12-3），& 接起來、比較、文字函數裡維持文字；(3) 雜湊表、滑動窗口 11 題選擇／是非題補詳解（為什麼對、錯誤選項錯在哪、具體例子）
- 2026-12-04 使用者要求：SQL 第八關「子查詢與 CTE」上線（第 3 單元「多表查詢」第二關）：教學（先打電話問櫃台再做事的比喻、Scores 高於平均的逐步範例、IN 名單／= 單一值／FROM 子查詢取別名模板、「CTE（WITH）與 NOT EXISTS」第二模板、常見錯誤含 NOT IN 遇到 NULL 一個結果都沒有、= 接多列子查詢 MySQL 報錯但 SQLite 悄悄取第一列、FROM 子查詢沒別名 MySQL 報錯、IN 子查詢回傳兩欄、聚合寫在 WHERE、WITH 只對緊接的查詢有效、相關子查詢可能變慢；LeetCode 183 完整範例＋SQLite 實際執行結果 Henry、Max）、14 題（含 1 題排程式碼、全部附詳解，7 題附資料表由 check_sql.py 實際執行，包含 NOT IN 遇到 NULL 與改用 NOT EXISTS 的對照；2 題填空填回正解用 SQLite 執行並確認錯誤選項會報錯或結果不同）、PB 補「從不訂購的客戶」；check_ord.py 新增 Customers／Orders 表外框；瀏覽器測試上完 sqljoin 後接著走完 sqlsub 一堂課，375 寬教學程式碼框不用左右捲動，淺色／深色截圖確認。延伸閱讀連結（SQLBolt 子查詢、MySQL 8.0 WITH 手冊）已用搜尋確認。下一次照交替規則做 Excel 第八關 xlarr（要先完成 FILTER／SORT／UNIQUE 驗證的【小】）
- 2026-12-03 使用者要求：Excel 第七關「樞紐分析表」上線（第 3 單元「資料分析」第一關）：教學（整理發票分疊加總比喻、6 筆訂單拖出各地區業績的逐步範例、列／欄／值／篩選四個區域與值欄位設定模板、每個數字的等價 SUMIFS／COUNTIFS 公式、「公式版交叉表」第二模板（SUMIFS＋$E2／F$1 混合參照，拉到 G4 由 check_xl.py 驗證）、常見錯誤含忘了重新整理、新增列不在資料來源範圍、空白格或「120元」讓值變成計數、「北區 」多空白拆成兩列、欄位名稱無效、GETPIVOTDATA、平均是原始資料的平均；各地區業績報表完整範例＋LibreOffice 實際計算）、13 題（全部附詳解，7 題由 check_xl.py 實際計算）；check_xl.py 新增 ('eq', 等價公式, 預期) 檢查：樞紐分析表看結果的題目沒有公式，改用等價的 SUMIFS／COUNTIFS／AVERAGEIFS 在題目表格上算出樞紐表會顯示的數字，錯誤選項不能也一樣；瀏覽器測試上完 xldate 後接著走完 xlpvt 一堂課，375 寬淺色／深色截圖確認。延伸閱讀連結已用搜尋確認是 Microsoft 支援頁。下一次照交替規則做 SQL 第八關 sqlsub
- 2026-12-03 使用者要求：SQL 第七關「JOIN 合併資料表」上線（第 3 單元「多表查詢」第一關）：教學（點名單對成績單比喻、Students／Scores 一對多與 LEFT JOIN 補 NULL 的逐步範例、INNER JOIN／LEFT JOIN／COUNT(右表欄) 模板、「找沒有配對的資料」第二模板（LEFT JOIN … IS NULL）與條件寫在 ON 的對照、常見錯誤含忘了 ON 變成每列配每列、LEFT JOIN 後 WHERE 篩右表變回 INNER、同名欄位 ambiguous、一對多後 SUM 重複加、COUNT(*) 把沒配到的算 1、NULL 不會配對、左右放反；LeetCode 175 完整範例＋SQLite 實際執行結果）、14 題（含 1 題排程式碼與 1 題 self join、全部附詳解，8 題附資料表由 check_sql.py 實際執行、2 題填空填回正解用 SQLite 執行並確認錯誤選項會報錯或結果不同、ambiguous 題實測 SQLite 報錯）、PB 補「組合兩個表」「超過經理收入的員工」；check_ord.py 新增 Person／Address 表外框；瀏覽器測試上完 sqlcase 後接著走完 sqljoin 一堂課，375 寬教學程式碼框不用左右捲動，淺色／深色截圖確認。下一次照交替規則做 Excel 第七關 xlpvt
- 2026-12-03 使用者要求：Excel 第六關「日期函數」上線：教學（日期是從 1900/1/1 起算的序號＝日曆頁碼比喻、下單日算付款期限／剩幾天／月底結帳／星期幾的逐步範例、日期加減／TODAY／DAYS／DATE／YEAR／MONTH／DAY／EDATE／EOMONTH／WEEKDAY 模板、「工作天與年資」第二模板（NETWORKDAYS、WORKDAY、DATEDIF）、常見錯誤含日期其實是文字、相減顯示成怪日期、EDATE 顯示序號、+30 不等於一個月、含頭尾要 +1、DATEDIF 寫反 #NUM!、WEEKDAY 星期日是 1、會員到期表完整範例＋LibreOffice 實際計算結果）、14 題（全部附詳解，10 題由 check_xl.py 實際計算、3 題填空確認錯誤選項算不出正解）；tools/xlrun.py 支援日期：表格裡的 2026/12/3 寫成真正的日期、結果顯示成 2026/12/3、日期相減顯示天數，EDATE／EOMONTH／WORKDAY 格子視為已設日期格式；瀏覽器測試上完 xllk 後接著走完 xldate 一堂課，375 寬教學程式碼框不用左右捲動。下一次照交替規則做 SQL 第七關 sqljoin
- 2026-12-03 使用者要求：SQL 第六關「CASE WHEN」上線：教學（郵局分信比喻、Scores 分 A／B／C 含 NULL 缺考的逐步範例、分等級／簡單 CASE／ORDER BY 自訂排序模板、「條件計數」第二模板（SUM(CASE WHEN … THEN 1 ELSE 0 END)、COUNT(CASE …)、搭配 GROUP BY）、常見錯誤含 WHEN 順序寫反、END CASE、沒寫 ELSE 變 NULL、NULL 掉到 ELSE 與 WHEN NULL 永遠不成立、COUNT(… THEN 0)、WHERE 不能用 SELECT 別名、LeetCode 1873 完整範例＋SQLite 實際執行結果）、12 題（含 1 題排程式碼、全部附詳解，7 題附資料表由 check_sql.py 實際執行、2 題填空填回正解用 SQLite 執行並確認錯誤選項都會報錯）、PB 補「計算特殊獎金」；順便完成【小】sqlagg 常見錯誤補「SUM(條件) 只有 MySQL／SQLite 能用，通用寫法是 SUM(CASE WHEN …)」並在 sqlcase 出 1 題是非題對照；check_ord.py 新增 Employees 表外框；瀏覽器測試上完 sqlgrp 後接著走完 sqlcase 一堂課，375 寬教學程式碼框不用左右捲動。下一次照交替規則做 Excel 第六關 xldate
- 2026-12-02 使用者要求：Excel 第五關「XLOOKUP 與 VLOOKUP」上線：教學（拿號碼牌去櫃台查資料比喻、查 P02 單價的逐步範例、VLOOKUP／XLOOKUP／IFNA／MATCH／INDEX＋MATCH 模板、「近似比對：分數換等級」第二模板（TRUE 與門檻表）、常見錯誤含忘了 FALSE、查找值不在第一欄、欄號從範圍數起、表格沒加 $、插入欄後欄號不變、數字與文字的 1001、重複值只回傳第一筆、訂單帶出單價完整範例＋LibreOffice 實際計算結果）、13 題（全部附詳解，9 題由 check_xl.py 實際計算、3 題填空確認錯誤選項算不出正解）；瀏覽器測試上完 xlcnt 後接著走完 xllk 一堂課，375 寬教學程式碼框不用左右捲動。下一次照交替規則做 SQL 第六關 sqlcase（順便做 sqlagg 補 CASE WHEN 通用寫法的【小】）
- 2026-12-02 兩個【小】：(1) tools/xlrun.py 讓 XLOOKUP、XMATCH 在 LibreOffice 24.2 也能計算（換成 SUMPRODUCT(MATCH(TRUE(),範圍=值,0)) 再 INDEX，和 Excel 一樣不分大小寫、* 不是萬用字元、文字 "2" 不等於數字 2；有「找不到時」包 IFNA；其他比對模式與多欄回傳直接報錯），check_xl.py 每次跑 15 個自我測試對照 Excel 的結果，「拉到 →」後面可以換行；(2) check.py 瀏覽器測試在 375 寬逐行量測每份教學與題目的程式碼框，SQL／Excel 教學放不下就失敗，演算法先列出數量；修好 xlif、sqlsel、sqlord、sqlnull、sqlagg 的長行（「往下拉 →」後面換行、長註解拆兩行、CREATE TABLE 與長運算式拆行），SQL 範例重新執行結果不變。下一次照交替規則做 Excel 第五關 xllk（XLOOKUP 已能驗證）
- 2026-12-02 使用者要求：SQL 第五關「GROUP BY 與 HAVING」上線：教學（考卷依班級分疊比喻、Sales 依地區加總再用 HAVING 篩組的逐步範例、GROUP BY／HAVING／WHERE 先篩列的模板、「找重複的值」第二模板（HAVING COUNT(*) > 1）、常見錯誤含聚合寫在 WHERE、SELECT 放沒分組的欄位（ONLY_FULL_GROUP_BY）、GROUP BY 不保證排序、HAVING 用別名不通用、0 筆的組不會出現、LeetCode 596 完整範例＋SQLite 實際執行結果 Math）、12 題（含 1 題排程式碼、全部附詳解，6 題附資料表由 check_sql.py 實際執行、2 題填空填回正解並確認錯誤選項會報錯或結果不同）、PB 補「超過 5 名學生的課」「查找重複的電子郵箱」；check_ord.py 新增 Courses 表外框；瀏覽器測試上完 sqlagg 後接著走完 sqlgrp 一堂課，375 寬量測教學與題目程式碼框都不用左右捲動。下一次照交替規則做 Excel 第五關 xllk（先處理 XLOOKUP 驗證的【小】項目）
- 2026-12-02 使用者要求：Excel 第四關「COUNTIFS 與 SUMIFS」上線（第 2 單元第一關）：教學（點名舉手比喻、北區筆數與合計逐步範例、COUNTIF／SUMIF／AVERAGEIF／COUNTIFS／SUMIFS／COUNT／COUNTA 模板、「或者」要兩個 COUNTIF 相加與 * 萬用字元的第二模板、常見錯誤含條件沒加引號、">=E1" 要寫成 ">="&E1、SUMIF 與 SUMIFS 順序相反、往下拉沒加 $ 漏掉資料、各地區業績報表完整範例＋LibreOffice 實際計算結果）、12 題（全部附詳解，11 題由 check_xl.py 實際計算、3 題填空確認錯誤選項算不出正解）；教學裡的長公式拆行，375 寬手機上程式碼框不用左右捲動；瀏覽器測試上完 xltxt 後接著走完 xlcnt 一堂課。下一次照交替規則做 SQL 第五關 sqlgrp
- 2026-12-01 使用者要求：SQL 第四關「聚合函數」上線：教學（收銀機結帳比喻、Orders 有 NULL 的 COUNT(*)／COUNT(欄)／SUM／AVG 逐步範例、COUNT／COUNT(DISTINCT)／MIN／MAX／SUM(條件)／AVG(條件) 模板、「最大值是哪一列」第二模板（子查詢、並列全部列出、第二大）、常見錯誤含 AVG 跳過 NULL、聚合不能寫在 WHERE、整數除法、查不到時 COUNT 是 0 其他是 NULL、LeetCode 1173 完整範例＋SQLite 實際執行結果 33.33）、12 題（含 1 題排程式碼、全部附詳解，8 題附資料表由 check_sql.py 實際執行、2 題填空填回正解用 SQLite 執行確認）、PB 補「即時食物配送」；check_ord.py 新增 Delivery 表外框；瀏覽器測試上完 sqlnull 後接著走完 sqlagg 一堂課。下一次照交替規則做 Excel 第四關 xlcnt
- 2026-12-01 使用者要求：Excel 第三關「文字函數」上線：教學（剪刀和膠水比喻、FIND＋LEFT 取 Email 帳號逐步範例、& / LEFT / RIGHT / MID / FIND / LEN / TRIM / SUBSTITUTE / PROPER / TEXT 模板、TEXTJOIN 第二模板、常見錯誤含 MID 第三參數是長度、LEFT 取出的數字 SUM 會變 0、& 丟掉千分位、TRIM 清不掉全形空白、會員資料整理完整範例＋LibreOffice 實際計算結果）、14 題（全部附詳解，12 題由 check_xl.py 實際計算、填空錯誤選項確認算不出正解）；順便完成【小】xlrun.py 自動加 `_xlfn.` 前綴（TEXTJOIN 要用到，沒加會算成 #NAME?）、TRUE/FALSE 顯示成 Excel 的寫法、公式行支援引號裡的空白（" "）；瀏覽器測試上完 xlif 後接著走完 xltxt 一堂課。下一次照交替規則做 SQL 第四關 sqlagg
- 2026-12-01 使用者要求：SQL 第三關「NULL 與條件」上線：教學（問卷沒填的比喻、三值邏輯 UNKNOWN、「不是 2 號推薦」逐步範例、IS NULL／IS NOT NULL 模板、COALESCE 與 LeetCode 176「查不到回傳 NULL」的包一層 SELECT、常見錯誤含 NULL 排序位置與空字串、LeetCode 584 完整範例＋SQLite 實際執行結果）、12 題（含 1 題排程式碼、全部附詳解，6 題附資料表由 check_sql.py 實際執行）；sqlrun.py 結果的 NULL 顯示成 NULL（原本是 Python 的 None），check_sql.py 的題目小資料表支援寫 NULL；check_ord.py 新增 Customer 表外框；瀏覽器測試上完 sqlord 後接著走完 sqlnull 一堂課。下一次照交替規則做 Excel 第三關 xltxt
- 2026-12-01 使用者要求：Excel 第二關「IF 與邏輯函數」上線：教學（捷運閘門比喻、業績獎金逐步範例、IF／AND／OR／NOT／IFERROR 模板、巢狀 IF 與 IFS、常見錯誤含手機全形引號與 60<=B2<=80、補考名單完整範例＋LibreOffice 實際計算結果）、12 題（全部附詳解，8 題附表格由 check_xl.py 實際計算、填空的錯誤選項確認算不出正解）；check_xl.py 修正「X 拉到 Y → =…」的檢查遇到公式裡的半形逗號會截斷；瀏覽器測試上完 xlref 後接著走完 xlif 一堂課。下一次照交替規則做 SQL 第三關 sqlnull
- 2026-11-30 使用者要求：SQL 第二關「排序與 LIMIT」上線：教學（比喻、同分再比名字的前三名逐步範例、SQL 模板、DISTINCT 與第 N 名、常見錯誤、LeetCode 1148 完整範例＋SQLite 實際執行結果）、11 題（含 1 題排程式碼、全部附詳解）、PB 補「第二高的薪水」；check_sql.py 新增：附小資料表的 SQL 選擇題用 SQLite 實際執行，正解要等於執行結果、錯誤選項不能也對（sqlsel 的舊題一併檢查通過）；順便修正 SQL 排程式碼題提示寫「依照執行順序」，但 SQL 書寫順序（SELECT 在前）和執行順序（FROM 在前）不同，會和教學矛盾，改為「依照 SQL 的書寫順序」。下一次照交替規則做 Excel 第二關 xlif
- 2026-11-30 使用者要求：Excel 第一關「儲存格參照與 $」上線：教學（比喻、帳單逐步範例、Excel 模板、九九乘法表混合參照、常見錯誤、餐廳帳單完整範例）、13 題（全部附詳解）；新增 tools/xlrun.py、tools/check_xl.py（用 LibreOffice 實際計算範例與題目、openpyxl Translator 驗證複製公式後的參照，錯誤選項不能也對）；Excel 範例沒有 LeetCode 連結與打勾步驟；瀏覽器測試會切到 Excel 課程走完一堂課。下一次照交替規則做 SQL 第二關 sqlord
- 2026-11-30 使用者第 3 次回報看不懂題名（股票買賣）：PB 補 4 個題名；validate.py 新增檢查——題目文字出現 REC 題名、常見題名關鍵字或英文 Title Case 題名時，PB 一定要有對應說明，否則推送前檢查失敗
- 2026-11-30 使用者要求：SQL 第一關「SELECT 與 WHERE」上線：教學（比喻、逐步範例、SQL 模板與常用條件、常見錯誤、LeetCode 595 完整範例＋SQLite 實際執行結果）、12 題（含 1 題排程式碼、全部附詳解）、PB 補 Big Countries；新增 tools/sqlrun.py、tools/check_sql.py（SQL 範例與模板實際執行比對），check_ord.py 支援 SQL，瀏覽器測試會切到 SQL 課程走完一堂課
- 2026-11-30 使用者要求：新增 SQL 與 Excel 課程。首頁左上角改成課程選單（演算法・C++ / 演算法・Python / SQL / Excel），每門課有自己的大單元與解鎖順序（COURSES，在 src/web.html），連勝與經驗值共用；SQL 4 個單元 10 關、Excel 3 個單元 8 關先以「準備中」上架；state.course 預設 algo，演算法的 secDone 鍵維持原本的單元序號，不影響既有進度
- 2026-11-30 使用者要求擴充內容：路徑先放上 9 個「準備中」關卡與第 7 單元「Hard 衝刺」（guide.json 沒有教學的關卡自動顯示準備中、不擋解鎖）；小鴨提示在對話框捲出畫面時改為底部提示；同時移除重複的待辦（前綴和、併查集、單調佇列併入補關卡項目；引導語已放在單元綜合練習說明）
- 2026-11-30 使用者要求：仿 Duolingo 分大單元。6 個單元（SEC，在 src/web.html），頂端固定橫幅顯示目前捲到的單元與完成關數，單元之間有分隔線；每個單元最後有「單元綜合練習」（單元內每關都上過一堂才開放，交錯出題＋2 題辨識模式、錯誤選項優先用同單元的模式；完成次數存在 state.secDone，預設空物件），不影響既有關卡解鎖
- 2026-11-30 使用者回饋：首頁太臃腫。移除今日目標卡（1/1）、一週打勾列、「開始今天的課」大按鈕；頂端數值列改為固定在上方（也避免內容捲到 Scriptable 關閉鈕底下）；今天未上課時火焰變灰；開 app 與上完課自動捲到目前關卡（仿 Duolingo）
- 2026-11-30 使用者回報：題目直接用 LeetCode 英文題名，不認識題目就無從作答。新增 PB 對照表（25 個題名），作答與詳解都顯示「題目背景」；README 規定之後新題提到題名要補 PB
- 2026-11-30 使用者回報修正：46 題填空題全部補上詳解（難度暫填 1，維持原本出題順序）；答錯時詳解把使用者的答案代進程式碼並排對照；關閉程式碼字型連字（!= 被顯示成 ≠）；修正「和上一段重疊」Python 題的 -1 選項其實也對（改成 end）；validate.py 要求填空題必附詳解
- 2026-11-30 使用者回報修正：辨識模式題只給 LeetCode 題名，初學者不認識題目只能硬背。46 題都補上「這題在問什麼」與「為什麼用這個模式」，詳解頁也會顯示並引導看該模式的完整教學
- 2026-11-30 使用者回報修正：首頁「開始」改指向最前面還沒上過課的已解鎖關卡（全部上過才回頭補滿星）；學習路線隱藏沒有題目的步驟，純觀念關卡改顯示「上完 3 堂課」
- 2026-11-30 逐步放手路線第一步：點關卡會看到 4 步學習路線（看教學 → 填空 → 排程式碼 → 去 LeetCode 自己寫範例題），依現有進度自動打勾、標出目前這一步；LeetCode 那步自行打勾（存在 state.lc，預設空物件，+5 XP，可取消）；check.py 會驗證路線與打勾
- 2026-11-30 新題型「排程式碼」（Parsons problems）：二分找邊界、反轉鏈結串列、BFS、子集回溯，C++ / Python 各一題；有這種題的關卡每堂課出一題；tools/check_ord.py 會把正解實際編譯執行，瀏覽器測試會走完含排程式碼題的課（含答錯、拿回、看詳解）
- 2026-11-29 間隔複習、C++/Python 切換、關卡教學與看詳解、完整範例與延伸閱讀、時間複雜度單元、二分找邊界、題目回報按鈕、推送前檢查腳本
