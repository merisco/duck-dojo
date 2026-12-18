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
 ('sqlgrp', '「業績總和最高」', 'north',
  {'COUNT(*)': 'south', 'MAX(amount)': 'east', 'AVG(amount)': 'east'}),
 ('sqlgrp', '「平均分數 ≥ 80」', 'B',
  {'MAX': 'B, C', 'MIN': '沒有任何結果', 'SUM': 'A, B, C'}),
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
