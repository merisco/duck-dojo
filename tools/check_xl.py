#!/usr/bin/env python3
"""Excel 關卡的實際計算檢查（用 LibreOffice 重新計算，見 tools/xlrun.py）：
1) 教學完整範例（demo.xl 表格＋demo.chk）：每一列 [前綴, 公式所在格, 公式, 複製到哪一格]，
   結果要和 demo.out.xl 一字不差（每行「前綴＋格子 公式 → 結果」）。加 --write 會把算出來的結果寫回 guide.json。
2) 模板與第二模板裡「=… 往下拉 → =…」「=… 往右拉 → =…」「B2 拉到 D4 → =…」的寫法，用 openpyxl Translator 驗證。
3) 題目：程式碼欄有小表格的 xl 題，一定要在下面 CASES 寫檢查；opt0 代表「第一個選項（正解）」。
   填空題會把每個選項填進去計算，只有正解能通過；選項是數值的選擇題，錯誤選項不能剛好等於計算結果。
   ('val', 格子, 預期)、('copy', 來源格, 目的格, 預期公式)、('copyval', 來源格, 目的格, 預期值)、
   ('eq', 等價公式, 預期)：題目沒有公式（例如樞紐分析表看結果），用等價公式（SUMIFS、COUNTIFS…）在表格上算出預期值
用法：python3 tools/check_xl.py [--write]"""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from xlrun import parse, shift, calc_many, compat, _plan

CASES = {
 'D2 輸入 =B2*C2 後往下拉到 D3，D3 裡的公式會是？': [('copy', 'D2', 'D3', 'opt0'), ('copyval', 'D2', 'D3', '150')],
 'B3 輸入 =A3+$B$1 後往下拉到 B4，B4 會顯示什麼？': [('copyval', 'B3', 'B4', 'opt0')],
 'B3 的空格要填什麼，往下拉到 B4 時匯率才不會跑掉？': [('val', 'B3', '300'), ('copyval', 'B3', 'B4', '750')],
 '九九乘法表：B2 輸入 =$A2*B$1，複製到 D5 會變成？': [('copy', 'B2', 'D5', 'opt0')],
 'E1 的結果是多少？': [('val', 'E1', 'opt0')],
 'B3 顯示 80 是對的，但往下拉到 B4 出現 #VALUE!，為什麼？': [('val', 'B3', '80'), ('copyval', 'B3', 'B4', '#VALUE!')],
 'IF 判斷及格：C2 會顯示什麼？': [('val', 'C2', 'opt0')],
 '要「分數 60 以上，而且有出席」才算通過，空格填什麼？': [('val', 'D2', '補考'), ('copyval', 'D2', 'D3', '通過')],
 'D2 會顯示什麼？': [('val', 'D2', 'opt0')],
 '巢狀 IF：C2 會顯示什麼？': [('val', 'C2', 'opt0')],
 '這個公式想把 95 分判成 A，C2 實際會顯示什麼？': [('val', 'C2', 'opt0')],
 '消費 1000 元以上顯示 VIP，空格要怎麼寫？': [('val', 'C2', 'VIP'), ('copyval', 'C2', 'C3', '一般')],
 '人數是 0 時，C2 會顯示什麼？': [('val', 'C2', 'opt0')],
 'C3 輸入下面的公式後往下拉到 C4，C4 裡的公式會是？': [('copy', 'C3', 'C4', 'opt0'), ('copyval', 'C3', 'C4', '補考')],
 '用 & 把姓和名接起來：C2 會顯示什麼？': [('val', 'C2', 'opt0')],
 '想在姓和名中間加一個空白，空格填什麼？': [('val', 'C2', '王 小明')],
 'FIND 找位置：C2 會顯示什麼？': [('val', 'C2', 'opt0')],
 '取出 Email 的 @ 前面的帳號，空格填什麼？': [('val', 'B2', 'amy'), ('copyval', 'B2', 'B3', 'mei.li')],
 'RIGHT 取末三碼：B2 會顯示什麼？': [('val', 'B2', 'opt0')],
 'MID 的第三個數字是「取幾個字」：B2 會顯示什麼？': [('val', 'B2', 'opt0')],
 'SUBSTITUTE 拿掉符號：B2 會顯示什麼？': [('val', 'B2', 'opt0')],
 'TRIM 清空白：B2 會顯示什麼？': [('val', 'B2', 'opt0')],
 '把英文名字改成每個字首大寫，空格填什麼？': [('val', 'B2', 'Mary Jane')],
 'TEXT 加千分位：C2 會顯示什麼？': [('val', 'C2', 'opt0')],
 'LEFT 取出的數字拿去加總：B4 會顯示什麼？': [('val', 'B4', 'opt0'), ('val', 'B2', '100')],
 'TEXTJOIN 接一整排：D2 會顯示什麼？': [('val', 'D2', 'opt0')],
 'COUNTIF 數北區：D1 會顯示什麼？': [('val', 'D1', 'opt0')],
 '要數及格（60 分以上）有幾個人，空格填什麼？': [('val', 'C1', '3')],
 'SUMIF 加總飲料：D1 會顯示什麼？': [('val', 'D1', 'opt0')],
 'SUMIFS 的加總範圍放第一個，空格填什麼？': [('val', 'D1', '80')],
 'COUNTIFS 兩個條件：D1 會顯示什麼？': [('val', 'D1', 'opt0')],
 'AVERAGEIF 算甲班平均：C1 會顯示什麼？': [('val', 'C1', 'opt0')],
 '及格分數寫在 D1，條件要跟著 D1 變，空格填什麼？': [('val', 'E1', '2')],
 '萬用字元 *：D1 會顯示什麼？': [('val', 'D1', 'opt0')],
 '要數「北區或東區」有幾筆：C1 會顯示什麼？': [('val', 'C1', 'opt0')],
 'F2 輸入 =SUMIF(B2:B5,E2,C2:C5) 後往下拉到 F3，F3 裡的公式會是？': [('copy', 'F2', 'F3', 'opt0'), ('copyval', 'F2', 'F3', '80')],
 'COUNT 只數數字：C1 會顯示什麼？': [('val', 'C1', 'opt0')],
 'VLOOKUP 查單價：E1 會顯示什麼？': [('val', 'E1', 'opt0')],
 '要查出 P03 的品名，空格填什麼？': [('val', 'E1', '便當')],
 '想用品名查編號：E1 會顯示什麼？': [('val', 'E1', 'opt0')],
 'XLOOKUP 用單價查品名：E1 會顯示什麼？': [('val', 'E1', 'opt0')],
 'XLOOKUP 找不到時要顯示「查無此商品」，空格填什麼？': [('val', 'E1', '查無此商品')],
 'E2 輸入 =VLOOKUP(D2,A2:C4,3,FALSE) 後往下拉到 E3，E3 會顯示什麼？': [('val', 'E2', '30'), ('copyval', 'E2', 'E3', 'opt0')],
 'MATCH 找位置：E1 會顯示什麼？': [('val', 'E1', 'opt0')],
 'INDEX＋MATCH 用品名查單價，空格填什麼？': [('val', 'E1', '30')],
 '近似比對查等級：E1 會顯示什麼？': [('val', 'E1', 'opt0')],
 # 公式基本功的難度 3「小變化」填空（每個選項都會填進去實算，只有正解能通過全部檢查）
 '這次公式是往右拉到 D3（不是往下），匯率要鎖住，空格填什麼？': [('val', 'B3', '300'), ('copyval', 'B3', 'D3', '1200')],
 'B2 要能往右「也」往下拉，做出價格×折扣的整張表，空格填什麼？': [('val', 'B2', '90'), ('copy', 'B2', 'C3', '=$A3*C$1'), ('copyval', 'B2', 'C3', '160')],
 'C 欄要算「從第一筆加到這一列」的累計金額，往下拉到 C4，空格填什麼？': [('val', 'C2', '50'), ('copy', 'C2', 'C4', '=SUM($B$2:B4)'), ('copyval', 'C2', 'C4', '100')],
 '規則改成消費「超過」1000 才是 VIP（剛好 1000 不算），空格填什麼？': [('val', 'C2', 'VIP'), ('copyval', 'C2', 'C3', '一般'), ('copyval', 'C2', 'C4', '一般')],
 '等第改成 90 以上 A、80 以上 B、其他 C，空格填什麼？': [('val', 'C2', 'B'), ('copyval', 'C2', 'C3', 'B'), ('copyval', 'C2', 'C4', 'C')],
 '人數是 0 時要顯示 0（不要出現 #DIV/0!），其他照常算平均，空格填什麼？': [('val', 'C2', '75'), ('copyval', 'C2', 'C3', '0')],
 '這次要取出 @ 後面的網域（duck.tw），空格填什麼？': [('val', 'B2', 'duck.tw'), ('copyval', 'B2', 'B3', 'mail.com')],
 'B 欄用 LEFT 取出數字，B4 要能加總出 350，空格填什麼？': [('val', 'B4', '350')],
 '標籤要用「、」接起來，中間的空白格要跳過，空格填什麼？': [('val', 'F2', '奶茶、紅茶、綠茶')],
 # 條件統計、查找、日期、動態陣列的難度 3「小變化」填空（同上，每個選項都實算）
 '缺考記成 0 分，平均時要把 0 排除，空格填什麼？': [('val', 'C1', '80')],
 '這次範圍從品名的 B 欄開始，要拿單價，空格填什麼？': [('val', 'F1', '30')],
 '訂單每一列都要查單價，F2 往下拉到 F4，空格填什麼？': [('val', 'F2', '90'), ('copyval', 'F2', 'F3', '30'), ('copyval', 'F2', 'F4', '50')],
 '要算出「下個月 1 號」（月底的隔天），空格填什麼？': [('val', 'B2', '2027/1/1')],
 '星期六、日要標成「週末」，空格填什麼？': [('val', 'B2', '週末'), ('copyval', 'B2', 'B3', '平日'), ('copyval', 'B2', 'B4', '週末')],
 '改成篩出「北區或金額 50 以上」，空格填什麼？': [('val', 'E2', '紅茶、奶茶、咖啡')],
 '地區改成看 E1 選了哪一區，空格填什麼？': [('val', 'E2', '奶茶、咖啡')],
 # 日期（xlrun：表格裡的 2026/12/3 是日期，結果顯示成 2026/12/3；EDATE／EOMONTH／WORKDAY 的格子視為已設日期格式）
 '下單 30 天後付款：B2 會顯示什麼？': [('val', 'B2', 'opt0')],
 '兩個日期相減：C1 會顯示什麼？': [('val', 'C1', 'opt0')],
 '要組出 2026 年 12 月 25 日，空格填什麼？': [('val', 'B1', '2026/12/25')],
 'DATE 的月份寫了 13：A1 會顯示什麼？': [('val', 'A1', 'opt0')],
 '加一個月：B2 會顯示什麼？（B2 已設成日期格式）': [('val', 'B2', 'opt0')],
 '要算出這個月的最後一天（月底結帳），空格填什麼？': [('val', 'B2', '2026/12/31')],
 'WEEKDAY 算星期幾：B2 會顯示什麼？（2026/12/6 是星期日）': [('val', 'B2', 'opt0')],
 'NETWORKDAYS 算工作天：C1 會顯示什麼？（12/7 是星期一）': [('val', 'C1', 'opt0')],
 '日期打成 2026.12.3（文字）：C2 會顯示什麼？': [('val', 'C2', 'opt0')],
 '活動從 B1 到 C1，頭尾兩天都算，共幾天？空格填什麼？': [('val', 'D1', '3')],
 # 樞紐分析表（題目只有原始資料與欄位設定，用等價的 SUMIFS／COUNTIFS／AVERAGEIFS 算出樞紐表會顯示的數字）
 '樞紐分析表加總：北區那一列會顯示多少？': [('eq', '=SUMIFS(C2:C5,A2:A5,"北區")', 'opt0')],
 '同一張表，值改成「計數 - 金額」：北區會顯示多少？': [('eq', '=COUNTIFS(A2:A5,"北區")', 'opt0')],
 '交叉表：北區和咖啡交叉的那一格會顯示多少？': [('eq', '=SUMIFS(C2:C5,A2:A5,"北區",B2:B5,"咖啡")', 'opt0')],
 '用公式驗算樞紐分析表「北區」的加總，空格填什麼？': [('val', 'E1', '270')],
 '值的顯示方式改成「總計百分比」：北區會顯示多少？': [('eq', '=TEXT(SUMIFS(B2:B5,A2:A5,"北區")/SUM(B2:B5),"0.00%")', 'opt0')],
 '值改成「平均值 - 金額」：北區會顯示多少？': [('eq', '=AVERAGEIFS(C2:C5,A2:A5,"北區")', 'opt0')],
 # 樞紐分析表的難度 3「小變化」填空：欄位設定改一點，驗算公式要改哪裡（每個選項都實算；
 # 預期值另外用 eq 從原始資料算一次，確認和樞紐表的意思一致）
 '交叉表的「總計」欄不分品項，驗算南區，空格填什麼？': [('val', 'E1', '150'), ('eq', '=SUM(C3,C4,C6)', '150')],
 '值改成「平均值 - 金額」，驗算南區那一列要換成哪個函數？': [('val', 'E1', '50'), ('eq', '=AVERAGE(C3,C4,C6)', '50')],
 '篩選只勾「咖啡」、值改成計數，驗算南區那一格，空格填什麼？': [('val', 'E1', '2'), ('eq', '=COUNT(C3,C6)', '2')],
 # 動態陣列（FILTER／SORT／UNIQUE 由 xlrun 照 Excel 規則計算，溢出結果用「、」接起來）
 'FILTER 篩出北區：E2 寫下面的公式，E 欄會出現什麼（由上往下）？': [('val', 'E2', 'opt0')],
 '篩出金額 50 以上的品名，空格填什麼？': [('val', 'E2', '奶茶、咖啡')],
 '兩個條件用 * 接起來：E 欄會出現什麼？': [('val', 'E2', 'opt0'), ('eq', '=FILTER(A2:A5,(B2:B5="北區")+(C2:C5>=30))', '紅茶、奶茶、綠茶、咖啡')],
 'FILTER 一筆都沒找到：E2 會顯示什麼？': [('val', 'E2', 'opt0')],
 'SORT 由大到小：E 欄會出現什麼？': [('val', 'E2', 'opt0'), ('eq', '=SORT(C2:C5)', '20、30、50、80')],
 'SORT 的第二個數字是「第幾欄」：E2 會顯示什麼？': [('val', 'E2', 'opt0'), ('eq', '=INDEX(SORT(A2:C5,3),1,1)', '綠茶')],
 'UNIQUE 去掉重複：E 欄會出現什麼？': [('val', 'E2', 'opt0')],
 'UNIQUE 的第三個引數寫 TRUE：E 欄會出現什麼？': [('val', 'E2', 'opt0')],
 '數出有幾個不同的地區，空格填什麼？': [('val', 'E1', '2')],
 '北區的合計：E1 會顯示什麼？': [('val', 'E1', 'opt0'), ('eq', '=SUMIFS(C2:C5,B2:B5,"北區")', '130')],
 'E3 已經打了「備註」兩個字：E2 會顯示什麼？': [('val', 'E2', 'opt0')],
}

root = pathlib.Path(__file__).resolve().parent.parent
g = json.loads((root/'guide.json').read_text())
qs = json.loads((root/'questions.json').read_text())
err, jobs = [], []   # jobs: (說明, cells, 回呼)

def sheet(grid, formulas):
    c = dict(grid); c.update(formulas); return c

# 0) XLOOKUP／XMATCH 換寫法（xlrun.compat）的自我測試：預期值是 Microsoft 365 Excel 的結果
#    （完全比對、不分大小寫、* 不是萬用字元、文字 "2" ≠ 數字 2、找不到是 #N/A 或第 4 個引數）
XT = parse('''  | A    | B   | C  | D  | E
1 | 紅茶 | 30  | 紅茶 | 綠茶 | 茶*
2 | 綠茶 | 25  | 30   | 25   | 99
3 | 茶*  | 99  |      |      |
4 | 2    | 7   |      |      |
5 | Amy  |     |      |      |''')[0]
SELF = [
 ('=XLOOKUP("綠茶",A1:A5,B1:B5)', '25'), ('=XLOOKUP("綠茶",$A$1:$A$5,$B$1:$B$5)*2', '50'),
 ('=XLOOKUP("amy",A1:A5,A1:A5)', 'Amy'), ('=XLOOKUP("茶*",A1:A5,B1:B5)', '99'),
 ('=XLOOKUP("*",A1:A5,B1:B5)', '#N/A'), ('=XLOOKUP("紅*",A1:A5,B1:B5,"找不到")', '找不到'),
 ('=XLOOKUP("2",A1:A5,B1:B5)', '#N/A'), ('=XLOOKUP(2,A1:A5,B1:B5)', '7'),
 ('=XLOOKUP("Amy",A1:A5,B1:B5)', '0'), ('=XLOOKUP("奶茶",A1:A5,B1:B5,0)+1', '1'),
 ('=XLOOKUP("綠茶",C1:E1,C2:E2)', '25'), ('=XLOOKUP(XLOOKUP(99,B1:B5,A1:A5),C1:E1,C2:E2)', '99'),
 ('=XLOOKUP("紅茶",A1:A5,B1:B5,,0,1)&"元"', '30元'), ('=XMATCH("茶*",A1:A5)', '3'), ('=XMATCH("x",A1:A5)', '#N/A'),
]
for f, want in SELF:
    jobs.append((f'XLOOKUP 自我測試 {f}', sheet(XT, {'G1': f}),
                 lambda r, f=f, want=want: err.append(f'xlrun.compat：{f} 算出 {r["G1"]}，Excel 應該是 {want}') if r['G1'] != want else print(f'✓ compat {f} → {want}')))
for bad in ('=XLOOKUP(1,A1:A5,B1:B5,,-1)', '=XLOOKUP(1,A1:A5,B1:B5,,0,-1)', '=XLOOKUP("紅茶",A1:A5,A1:B5)'):
    try: compat(bad); err.append(f'xlrun.compat 應該拒絕不支援的寫法：{bad}')
    except ValueError: print(f'✓ compat 拒絕 {bad}')
# 0b) FILTER／SORT／UNIQUE（xlrun._plan：LibreOffice 24.2 不認得，照 Excel 的規則另外算）的自我測試，預期值是 Excel 的結果：
#     溢出結果用「、」接起來、多欄用空白；FILTER 空白格變 0、找不到是 #CALC!；UNIQUE 不分大小寫；溢出範圍有東西是 #SPILL!
ST = parse('''  | A      | B    | C
1 | 品名   | 地區 | 金額
2 | tea    | 北區 | 30
3 | Milk   | 南區 | 50
4 | TEA    | 北區 | 20
5 | coffee | 北區 | 80
6 | milk   | 東區 |''')[0]
SPILL = [
 ('=FILTER(A2:A6,B2:B6="北區")', 'tea、TEA、coffee'), ('=FILTER(A2:C6,(B2:B6="北區")*(C2:C6>25))', 'tea 北區 30、coffee 北區 80'),
 ('=FILTER(A2:A6,B2:B6=$B$3)', 'Milk'), ('=FILTER(C2:C6,B2:B6="東區")', '0'),
 ('=FILTER(A2:A6,B2:B6="西區")', '#CALC!'), ('=FILTER(A2:A6,B2:B6="西區","沒有")', '沒有'),
 ('=UNIQUE(A2:A6)', 'tea、Milk、coffee'), ('=UNIQUE(A2:A6,,TRUE)', 'coffee'), ('=UNIQUE(B2:B6)', '北區、南區、東區'),
 ('=SORT(C2:C5)', '20、30、50、80'), ('=SORT(C2:C5,1,-1)', '80、50、30、20'), ('=SORT(A2:C5,3,-1)', 'coffee 北區 80、Milk 南區 50、tea 北區 30、TEA 北區 20'),
 ('=SORT(UNIQUE(A2:A6))', 'coffee、Milk、tea'), ('=SORT(FILTER(C2:C6,B2:B6<>"南區"),1,-1)', '80、30、20、0'),
 ('=COUNTA(UNIQUE(B2:B6))', '3'), ('=ROWS(FILTER(A2:A6,C2:C6>=30))', '3'), ('=SUM(FILTER(C2:C6,B2:B6="北區"))', '130'),
 ('=TEXTJOIN(", ",TRUE,FILTER(A2:A6,B2:B6="北區"))', 'tea, TEA, coffee'), ('=INDEX(SORT(C2:C5,1,-1),2)', '50'),
]
for f, want in SPILL:
    jobs.append((f'溢出自我測試 {f}', sheet(ST, {'G1': f}),
                 lambda r, f=f, want=want: err.append(f'xlrun 溢出函數：{f} 算出 {r["G1"]}，Excel 應該是 {want}') if r['G1'] != want else print(f'✓ 溢出 {f} → {want}')))
jobs.append(('溢出自我測試 #SPILL!', sheet(ST, {'G1': '=UNIQUE(B2:B6)', 'G3': '擋路'}),
             lambda r: err.append(f'xlrun 溢出函數：下面有東西應該是 #SPILL!，算出 {r["G1"]}') if r['G1'] != '#SPILL!' else print('✓ 溢出 #SPILL!')))
for bad in ('=FILTER(SORT(C2:C5),C2:C5>1)', '=FILTER(A2:A6,C2:C4>1)', '=UNIQUE(A2:C2,TRUE)', '=SORT(A2:A5,1,2)'):
    try: _plan(sheet(ST, {'G1': bad})); err.append(f'xlrun 應該拒絕不支援的寫法：{bad}')
    except ValueError as ex: print(f'✓ 溢出拒絕 {bad}（{ex}）')
# 中文排序、空白格排序要看到值才知道，算一次確認會被拒絕
for bad in ('=SORT(B2:B5)', '=SORT(C2:C6)'):
    try: calc_many([sheet(ST, {'G1': bad})]); err.append(f'xlrun 應該拒絕不支援的寫法：{bad}')
    except ValueError as ex: print(f'✓ 溢出拒絕 {bad}（{ex}）')

# 0c) 日期和 Excel 不同的兩處（xlrun.compat 的 DATEDIF、xlrun.datelit）：預期值是 Excel 的結果
DT = parse('''  | A         | B
1 | 2026/12/5 | 2026/12/1''')[0]
DATES = [
 ('=DATEDIF(A1,B1,"d")', '#NUM!'), ('=DATEDIF(B1,A1,"d")', '4'), ('=DATEDIF(DATE(2026,1,31),DATE(2026,2,28),"m")', '0'),
 ('="2026/12/3"+1', '46360'), ('="2026/12/5"-"2026/12/1"', '4'), ('=DAYS("2026/12/25",B1)', '24'), ('=DATEDIF("2026/1/1",B1,"m")', '11'),
 ('="2026/12/3"&"到期"', '2026/12/3到期'), ('=LEN("2026/12/3")', '9'), ('=IF("2026/12/1"=B1,"同","不同")', '不同'),
]
for f, want in DATES:
    jobs.append((f'日期自我測試 {f}', sheet(DT, {'G1': f}),
                 lambda r, f=f, want=want: err.append(f'xlrun 日期：{f} 算出 {r["G1"]}，Excel 應該是 {want}') if r['G1'] != want else print(f'✓ 日期 {f} → {want}')))
if shift('=XLOOKUP(E2,$A$2:$A$5,$B$2:$B$5,"無")', 'F2', 'F3') != '=XLOOKUP(E3,$A$2:$A$5,$B$2:$B$5,"無")':
    err.append('XLOOKUP 往下拉的參照平移不對')

# 1) 教學範例
for k, e in g.items():
    d = e.get('demo') or {}
    if 'xl' not in d: continue
    grid, _ = parse(d['xl'])
    if not grid: err.append(f'{k}: demo.xl 沒有讀到表格'); continue
    if not d.get('chk'): err.append(f'{k}: Excel 範例要有 demo.chk'); continue
    lines = []
    for pre, src, f, dst in d['chk']:
        f2 = shift(f, src, dst)
        idx = len(lines); lines.append(None)
        jobs.append((f'{k} 範例 {dst}', sheet(grid, {src: f, dst: f2}),
                     lambda r, pre=pre, dst=dst, f2=f2, idx=idx, L=lines: L.__setitem__(idx, f'{pre}{dst} {f2} → {r[dst]}')))
    d['_lines'] = lines

# 2) 模板裡寫的「往下拉／往右拉」
DRAG = re.compile(r'(=\S+)\s+往(下|右)拉\s*→\s*(=\S+)')
MOVE = re.compile(r'([A-Z]+\d+) 拉到 ([A-Z]+\d+) →\s*(=[^，\s]+)')   # → 後面可以換行（手機上一行放不下）
for k, e in g.items():
    texts = [e.get('xl'), (e.get('tpl2') or {}).get('xl'), (e.get('demo') or {}).get('xl')]
    for t in filter(None, texts):
        base = parse(t)[1]
        for f, way, want in DRAG.findall(t):
            got = shift(f, 'D5', 'D6' if way == '下' else 'E5')
            if got != want: err.append(f'{k} 模板：{f} 往{way}拉應該是 {got}，寫成 {want}')
            else: print(f'✓ {k} 模板 {f} 往{way}拉 → {got}')
        for src, dst, want in MOVE.findall(t):
            f = dict(base).get(src)
            got = shift(f, src, dst) if f else None
            if got != want: err.append(f'{k} 模板：{src} 拉到 {dst} 應該是 {got}，寫成 {want}')
            else: print(f'✓ {k} 模板 {src} 拉到 {dst} → {got}')

# 3) 題目
def isnum(s):
    return re.fullmatch(r'-?\d+(\.\d+)?', s) is not None
for q in qs:
    if q[6] != 'xl' or q[1] not in ('mc', 'fill'): continue
    text, code, opts = q[2], q[3], q[4]
    grid, formulas = parse(code.replace('___', '@@'))
    if text not in CASES:
        if grid: err.append(f'xl 題「{text}」有表格，請在 tools/check_xl.py 的 CASES 加上計算檢查')
        continue
    variants = range(len(opts)) if q[1] == 'fill' else [0]
    for vi in variants:
        fs = [(c, f.replace('@@', opts[vi])) for c, f in formulas]
        fd = dict(fs)
        ok_flags = []
        for chk in CASES[text]:
            kind = chk[0]; want = chk[-1]
            want = opts[0] if want == 'opt0' else want
            tag = f'題目「{text}」' + (f'填入 {opts[vi]}' if q[1] == 'fill' else '')
            if kind == 'copy':
                got = shift(fd[chk[1]], chk[1], chk[2])
                if vi == 0:
                    if got != want: err.append(f'{tag}：{chk[1]} 複製到 {chk[2]} 是 {got}，正解寫 {want}')
                    else: print(f'✓ {tag} {chk[1]}→{chk[2]} {got}')
                    for o in opts[1:]:
                        if o == got: err.append(f'{tag}：錯誤選項 {o} 其實也對')
                continue
            if kind == 'val': cells, cell = sheet(grid, fd), chk[1]
            elif kind == 'eq': cells, cell = sheet(grid, {**fd, 'Z99': chk[1]}), 'Z99'
            else: cells, cell = sheet(grid, {chk[1]: fd[chk[1]], chk[2]: shift(fd[chk[1]], chk[1], chk[2])}), chk[2]
            def cb(r, tag=tag, cell=cell, want=want, vi=vi, opts=opts, q=q, flags=ok_flags, n=len(CASES[text])):
                got = r[cell]; flags.append(got == want)
                if vi == 0:
                    if got != want: err.append(f'{tag}：{cell} 算出 {got}，預期 {want}' + ('（LibreOffice 不認得公式裡的某個函數；新函數要加進 xlrun.py 的 NEWFN，或像 XLOOKUP 一樣換成等價寫法）' if got == '#NAME?' else ''))
                    else: print(f'✓ {tag} {cell} = {got}')
                    if q[1] == 'mc' and want == opts[0] and isnum(want):
                        for o in opts[1:]:
                            if o == got: err.append(f'{tag}：錯誤選項 {o} 和計算結果一樣')
                elif len(flags) == n and all(flags):
                    err.append(f'{tag}：錯誤選項也能通過所有檢查（兩個選項都對？）')
            jobs.append((tag, cells, cb))

if jobs:
    try: res = calc_many([c for _, c, _ in jobs])
    except Exception as ex: print('❌', ex); sys.exit(1)
    for (_, _, cb), r in zip(jobs, res): cb(r)

write = '--write' in sys.argv
for k, e in g.items():
    d = e.get('demo') or {}
    lines = d.pop('_lines', None)
    if lines is None: continue
    got = '\n'.join(lines)
    if write: d['out']['xl'] = got; print(f'✎ {k} out.xl 已寫入：\n{got}')
    elif got != d['out'].get('xl'): err.append(f'{k}: 範例計算結果\n{got}\n和 out.xl 不同\n{d["out"].get("xl")}')
    else: print(f'✓ {k} 範例 → {lines}')
if write and not err:
    (root/'guide.json').write_text(json.dumps(g, ensure_ascii=False, indent=1) + '\n')
if err: print('\n'.join(err)); sys.exit(1)
print(f'xl OK（{sum(1 for e in g.values() if "xl" in (e.get("demo") or {}))} 個 Excel 範例、{sum(1 for q in qs if q[6] == "xl" and q[2] in CASES)} 題計算檢查）')
