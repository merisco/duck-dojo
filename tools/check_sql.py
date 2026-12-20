#!/usr/bin/env python3
"""SQL 關卡的教學檢查：guide.json 裡有 demo.sql 的關卡，
1) 完整範例用 SQLite 實際執行，結果要和 demo.out.sql 一字不差；
2) 模板（sql）與第二模板（tpl2.sql）接在範例的建表敘述後面，要能執行不出錯；
   第三段（tpl3.sql）用 tpl3.chk.setup 建表，每個查詢的結果要和 tpl3.chk.out 依序一字不差；
0) 先跑 sqlrun.py 的自我測試：補上的 MySQL 日期／字串函數（DATEDIFF、DATE_ADD、DATE_FORMAT、CONCAT…）結果要和 MySQL 一樣。
用法：python3 tools/check_sql.py"""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from sqlrun import run_sql, selftest, SELFTEST
root = pathlib.Path(__file__).resolve().parent.parent
g = json.loads((root/'guide.json').read_text())
err, n = selftest(), 0
if not err: print(f'✓ MySQL 日期／字串函數自我測試 {len(SELFTEST)} 個和 MySQL 8.0 結果一致')
for k, e in g.items():
    d = e.get('demo') or {}
    if 'sql' not in d: continue
    n += 1
    try:
        got = run_sql(d['sql'])
        if got != d['out'].get('sql'): err.append(f'{k}: 範例執行結果\n{got}\n和 out.sql 不同\n{d["out"].get("sql")}')
        else: print(f'✓ {k} 範例 → {got.splitlines()[1:]}')
        setup = ''.join(s.strip() + ';\n' for s in d['sql'].split(';\n') if s.lstrip().upper().startswith(('CREATE', 'INSERT')))
        for name, code in (('模板', e.get('sql')), ('第二模板', (e.get('tpl2') or {}).get('sql'))):
            if code:
                r = run_sql(setup + code)
                print(f'✓ {k} {name} 可執行 → {r.splitlines()[1:] if r else r}')
        # 第三段（tpl3）用自己的資料表（chk.setup，例如 LAG 要有日期順序的業績表），
        # 每個查詢（以「;」結尾分開）的結果都要和 chk.out 依序一字不差；教學逐步範例裡的數字照這些結果寫
        t3 = e.get('tpl3')
        if t3 and t3.get('sql'):
            c = t3.get('chk') or {}
            qs = [s.strip() + ';' for s in re.split(r';[ \t]*(?:\n|$)', t3['sql']) if s.strip()]
            if not c.get('setup') or len(c.get('out') or []) != len(qs):
                err.append(f'{k}: tpl3 要有 chk.setup 和每個查詢一筆的 chk.out（{len(qs)} 個查詢）')
            else:
                for i, (q, want) in enumerate(zip(qs, c['out']), 1):
                    got = run_sql(c['setup'] + '\n' + q)
                    if got != want: err.append(f'{k}: tpl3 第 {i} 個查詢結果\n{got}\n和 chk.out 不同\n{want}')
                    else: print(f'✓ {k} 第三段第 {i} 個查詢 → {got.splitlines()[1:]}')
    except Exception as ex:
        err.append(f'{k}: SQL 執行失敗：{ex}')
# 3) 附小資料表的 SQL 選擇題（程式碼欄用「-- X 表」＋欄名列＋資料列寫表格，後面接查詢）：
#    用 SQLite 實際執行，單欄結果用「, 」接起來要等於正解（第一個選項），而且不能等於任何錯誤選項
import re
from sqlrun import table_question
nq = 0
for q in json.loads((root/'questions.json').read_text()):
    if q[6] != 'sql' or q[1] != 'mc' or not re.search(r'^--\s*\w+\s*表\s*$', q[3], re.M): continue
    nq += 1; tag = f'{q[0]} {q[2][:24]}'
    try:
        setup, query = table_question(q[3])
        got = run_sql(setup + query + '\n').split('\n')
        if ' | ' in got[0]: err.append(f'{tag}: 只支援單欄結果，請改題目或擴充檢查'); continue
        ans = ', '.join(got[1:]) if len(got) > 1 else '沒有任何結果'
        if ans != q[4][0]: err.append(f'{tag}: 實際執行結果是 {ans!r}，正解寫的是 {q[4][0]!r}')
        elif ans in q[4][1:]: err.append(f'{tag}: 錯誤選項也和執行結果一樣')
        else: print(f'✓ {tag} → {ans}')
    except Exception as ex:
        err.append(f'{tag}: 題目資料表或查詢執行失敗：{ex}')
if err: print('\n'.join(err)); sys.exit(1)
print(f'sql OK（{n} 個 SQL 範例、{nq} 題附資料表的選擇題）')
