#!/usr/bin/env python3
"""SQL 關卡的教學檢查：guide.json 裡有 demo.sql 的關卡，
1) 完整範例用 SQLite 實際執行，結果要和 demo.out.sql 一字不差；
2) 模板（sql）與第二模板（tpl2.sql）接在範例的建表敘述後面，要能執行不出錯。
用法：python3 tools/check_sql.py"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from sqlrun import run_sql
root = pathlib.Path(__file__).resolve().parent.parent
g = json.loads((root/'guide.json').read_text())
err, n = [], 0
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
    except Exception as ex:
        err.append(f'{k}: SQL 執行失敗：{ex}')
if err: print('\n'.join(err)); sys.exit(1)
print(f'sql OK（{n} 個 SQL 範例）')
