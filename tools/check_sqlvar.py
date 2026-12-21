#!/usr/bin/env python3
"""SQL 難度 3「小變化」填空題檢查：python3 tools/check_sqlvar.py [-v] [關卡代號]

題目程式碼欄要附小資料表（格式同 check_sql.py：「-- X 表」、欄名列、資料列，後面接有一個 ___ 的查詢）。
CASES 每一列：(關卡, 題目裡的一段文字, 正解的結果, {錯誤選項: 結果})
- 把每個選項填進 ___，用 sqlrun.py（SQLite＋補上的 MySQL 函數）實際執行；結果是每一列用「, 」接起來，
  一列有多欄時欄位用「 | 」，沒有結果寫 '沒有任何結果'，會報錯的寫 '錯誤'
- 正解的結果要和這裡寫的一樣，錯誤選項的結果也要和這裡寫的一樣（詳解照這些數字寫），而且不能等於正解
- 2026-12-19 起，附資料表的 SQL 難度 3 填空題一定要有一列；改題目或詳解裡的例子時這裡要一起改
- 選錯項目的寫法要避開 SQLite 和 MySQL 結果不同的情況（例如 IS NOT 接一般值、MAX(a, b)、
  GROUP BY 沒包含 SELECT 的欄位、同分沒有指定順序），只有兩邊都會報錯才可以寫 '錯誤'
- -v 印出每個選項的結果，寫詳解時照實寫"""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from sqlrun import run_sql, table_question
root = pathlib.Path(__file__).resolve().parent.parent
V = '-v' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('-')]
E = '錯誤'
CASES = [
 ('sqlsel', '面積 ≥ 300「而且」人口', 'Brazil, Canada',
  {'OR': 'Algeria, Brazil, Canada', 'AND NOT': '沒有任何結果', 'OR NOT': 'Brazil, Canada, Fiji'}),
 ('sqlsel', '面積在 200 到 900 之間', 'Algeria, Brazil',
  {'NOT BETWEEN': 'Canada, Fiji', '>=': 'Algeria, Brazil, Canada', 'IN': E}),
 ('sqlsel', '「不在」亞洲、也不在歐洲', 'Kenya, Chile',
  {'IN': 'Japan, France', '<>': E, 'NOT LIKE': E}),
 ('sqlord', '「第 2、3 名」', 'Cat, Ben',
  {'2, 1': 'Ben', '1, 3': 'Cat, Ben, Dan', '2, 3': 'Ben, Dan'}),
 ('sqlord', '同分時改成「依名字的字母順序」', 'Amy, Cat, Eve, Ben',
  {'name DESC': 'Eve, Cat, Amy, Ben', 'id': 'Cat, Eve, Amy, Ben', 'id DESC': 'Amy, Eve, Cat, Ben'}),
 ('sqlord', '「第三高的分數」', '80',
  {'3': '70', '1': '90', '0': '95'}),
 ('sqlnull', '獎金少於 1000 的人', 'Amy, Ben, Dan',
  {'NULLIF': 'Amy', 'ISNULL': E, 'SUM': E}),
 ('sqlnull', '算平均獎金', '625.0',
  {'bonus': '1250.0', 'bonus IS NULL': '0.5', 'bonus = NULL': 'NULL'}),
 ('sqlnull', '改排「最後面」', 'Bill, Jane, Zack, Will',
  {'referee_id IS NOT NULL': 'Will, Bill, Jane, Zack', 'referee_id DESC': 'Zack, Jane, Bill, Will', 'name': 'Bill, Jane, Will, Zack'}),
 ('sqlagg', '「有幾筆」即時訂單', '3',
  {'COUNT': '5', 'AVG': '0.6', 'MAX': '1'}),
 ('sqlagg', '「分數比平均高」', 'Amy, Cat',
  {'SUM': '沒有任何結果', 'COUNT': 'Amy, Ben, Cat, Dan', 'MIN': 'Amy, Ben, Cat'}),
 ('sqlagg', '「沒有填 email」', '2',
  {'*': '0', 'DISTINCT email': '3', 'NULL': '5'}),
 ('sqlgrp', '「只算一次」', 'Art',
  {'*': 'Art, Math', 'DISTINCT class': '沒有任何結果', 'sid': 'Art, Math'}),
 ('sqlgrp', '同一種商品「只列一次」', '1 | cola,tea, 2 | milk',
  {'item': '1 | cola,tea,tea, 2 | milk', 'UNIQUE item': E, 'day': '1 | 1,1,1, 2 | 2'}),
 ('sqlgrp', '中間用「/」隔開', 'A | Amy/Ben, B | Cat',
  {'DELIMITER': E, ',': 'A | Amy,Ben, B | Cat', 'WITH': E}),
 ('sqlgrp', '「業績總和最高」', 'north',
  {'COUNT(*)': 'south', 'MAX(amount)': 'east', 'AVG(amount)': 'east'}),
 ('sqlgrp', '「平均分數 ≥ 80」', 'B',
  {'MAX': 'B, C', 'MIN': '沒有任何結果', 'SUM': 'A, B, C'}),
 ('sqlcase', '「及格（≥ 60）的有幾人」', '3',
  {'score': '227', '60': '180', '0': '0'}),
 ('sqlcase', '改成「顯示 0」', '1 | 200, 2 | 0',
  {'ELSE NULL': '1 | 200, 2 | NULL', 'ELSE revenue': '1 | 300, 2 | 300', 'ELSE 1': '1 | 201, 2 | 1'}),
 ('sqlcase', '90 分以上（含 90）是「優」', 'Amy | 優, Ben | 及格, Cat | 不及格, Dan | 優',
  {'score > 90': 'Amy | 及格, Ben | 及格, Cat | 不及格, Dan | 優',
   'score >= 60': 'Amy | 優, Ben | 優, Cat | 不及格, Dan | 優',
   'score < 90': 'Amy | 及格, Ben | 優, Cat | 優, Dan | 及格'}),
 ('sqlcase', '沒人的也要顯示 0', '低 | 1, 中 | 0, 高 | 2',
  {'SUM(income)': '低 | 1, 中 | NULL, 高 | 2', 'income': '低 | 1, 高 | 2', 'COUNT(*), 0': E}),
 ('sqljoin', '「從來沒下過單」', 'Ben',
  {'IS NOT NULL': 'Amy, Amy, Cat', '= NULL': '沒有任何結果', '<> NULL': '沒有任何結果'}),
 ('sqljoin', '「每位學生都要列出」', 'Amy, Ben, Cat',
  {'INNER': 'Amy, Cat', 'RIGHT': 'NULL, Amy, Cat', 'NATURAL': E}),
 ('sqljoin', '沒下過單的要顯示 0', 'Amy | 2, Ben | 0, Cat | 1',
  {'*': 'Amy | 2, Ben | 1, Cat | 1', 'c.id': 'Amy | 2, Ben | 1, Cat | 1', 'DISTINCT c.id': 'Amy | 1, Ben | 1, Cat | 1'}),
 ('sqljoin', '要數每人每一科考幾次', 'Amy | Art | 0, Amy | Math | 1, Ben | Art | 1, Ben | Math | 0',
  {'e.subj': 'Amy | Art | 1, Amy | Math | 1, Ben | Art | 1, Ben | Math | 1',
   "'Math'": 'Amy | Art | 1, Amy | Math | 1, Ben | Art | 0, Ben | Math | 0',
   's.name': 'Amy | Art | 0, Amy | Math | 0, Ben | Art | 0, Ben | Math | 0'}),
 ('sqlsub', '「自己部門的平均」高', 'Amy, Cat',
  {'e2.dept <> e.dept': 'Amy, Ben', 'e2.name = e.name': '沒有任何結果', '1 = 1': 'Amy'}),
 ('sqlsub', '「第二高」的薪水', '200',
  {'<=': '300', '>': 'NULL', '=': '300'}),
 ('sqlsub', '「排除 NULL 後」再比', 'Henry, Max',
  {'cid IS NULL': '沒有任何結果', 'cid <> NULL': 'Joe, Henry, Sam, Max', 'cid = NULL': 'Joe, Henry, Sam, Max'}),
 ('sqlwin', '取「前 2 名」的薪水', 'Ann, Jim, Joe, Max, Sam',
  {'d < 2': 'Jim, Joe, Max', 'd = 2': 'Ann, Sam', 'd >= 2': 'Ann, Bob, Sam'}),
 ('sqlwin', 'OVER () 是跟全公司平均比', 'Jim, Joe',
  {'PARTITION BY name': '沒有任何結果', 'GROUP BY dept': E, 'ORDER BY dept': 'Joe'}),
 ('sqlwin', '下一位是第 3 名', '1, 1, 3, 4',
  {'DENSE_RANK': '1, 1, 2, 3', 'ROW_NUMBER': '1, 2, 3, 4', 'NTILE': E}),
 ('sqlwin', '找「比後一天高」', '2, 3',
  {'LAG': '2, 5', 'FIRST_VALUE': '2, 3, 4, 5', 'MAX': '沒有任何結果'}),
 ('sqlwin', '「近 3 天（自己和前 2 天）」', '10, 30, 60, 90, 120',
  {'3 PRECEDING': '10, 30, 60, 100, 140', 'UNBOUNDED PRECEDING': '10, 30, 60, 100, 150', '1 PRECEDING': '10, 30, 50, 70, 90'}),
 ('sqldate', '「比前一天熱」', '2, 4',
  {'-1': '2', '0': '沒有任何結果', '2': '3, 4'}),
 ('sqldate', '算「每個月」的總額', '2025-12 | 100, 2026-01 | 80, 2026-12 | 20',
  {"'%m'": '01 | 80, 12 | 120', "'%Y'": '2025 | 100, 2026 | 100',
   "'%Y-%m-%d'": '2025-12-05 | 100, 2026-01-10 | 50, 2026-01-20 | 30, 2026-12-01 | 20'}),
 ('sqldate', '「晚了幾天出貨」', '1 | 2, 2 | 3, 3 | -1',
  {'DATEDIFF(due, ship)': '1 | -2, 2 | -3, 3 | 1', 'DAY(ship) - DAY(due)': '1 | 2, 2 | -28, 3 | -1',
   'MONTH(ship) - MONTH(due)': '1 | 0, 2 | 1, 3 | 0'}),
]

def result(setup, query):
    try: got = run_sql(setup + query + '\n').split('\n')
    except Exception as ex: return E, str(ex)
    return (', '.join(got[1:]) if len(got) > 1 else '沒有任何結果'), ''

err, n, used = [], 0, set()
qs = json.loads((root/'questions.json').read_text())
for unit, frag, want, wrong in CASES:
    if ONLY and unit not in ONLY: continue
    hit = [q for q in qs if q[0] == unit and q[1] == 'fill' and frag in q[2]]
    tag = f'{unit} {frag}'
    if len(hit) != 1: err.append(f'{tag}: 找到 {len(hit)} 題（要剛好 1 題）'); continue
    q = hit[0]; used.add(id(q))
    if set(q[4][1:]) != set(wrong): err.append(f'{tag}: 錯誤選項 {q[4][1:]} 和 CASES {list(wrong)} 不一樣'); continue
    setup, query = table_question(q[3])
    if not setup: err.append(f'{tag}: 題目沒有附資料表'); continue
    for opt in q[4]:
        n += 1
        got, why = result(setup, query.replace('___', opt))
        exp = want if opt == q[4][0] else wrong[opt]
        if V: print(f'  {tag} [{opt}] → {got}' + (f'（{why}）' if why else ''))
        if got != exp: err.append(f'{tag}: 選項 {opt!r} 實際結果 {got!r}' + (f'（{why}）' if why else '') + f'，CASES 寫 {exp!r}')
        elif opt != q[4][0] and got == want: err.append(f'{tag}: 錯誤選項 {opt!r} 的結果和正解一樣')
# 2026-12-19 起新增、附資料表的 SQL 難度 3 填空題都要有 CASES
if not ONLY:
    for q in qs:
        if q[6] == 'sql' and q[1] == 'fill' and len(q) > 8 and q[7] == 3 and (q[8] or '') >= '2026-12-19' \
                and re.search(r'^--\s*\w+\s*表\s*$', q[3], re.M) and id(q) not in used:
            err.append(f'{q[0]} {q[2][:30]}: 難度 3 的 SQL 填空題沒有在 check_sqlvar.py 的 CASES 補一列')
if err: print('\n'.join(err)); sys.exit(1)
print(f'sqlvar OK（{len(CASES) if not ONLY else "部分"} 題 SQL 小變化填空、{n} 個選項實際執行，結果和 CASES 一致、錯誤選項都和正解不同）')
