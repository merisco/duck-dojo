#!/usr/bin/env python3
"""挖空練習（guide.json 的 demo.fade）檢查：python3 tools/check_fade.py [-v]

每個空格 {"f": 在完整範例裡只出現一次的一段文字, "b": f 裡面要挖掉的部分（省略就是整段 f）,
          "w": [3 個錯誤選項], "e": 為什麼（答完顯示）}
- 第 1 個空格是第 1 輪「挖 1 空」用的，3 個空格一起是第 2 輪「挖 3 空」
- 正解填回去：C++ 用 g++（ASan/UBSan）編譯執行、Python 用 python3 執行、SQL 用 tools/sqlrun.py（SQLite＋MySQL 函數），輸出要和 demo.out 一字不差
- SQL 的空格只能挖在查詢裡（建表 CREATE／INSERT 之後），手機上只顯示查詢；錯誤選項在 MySQL 也要是錯的（SQLite 與 MySQL 行為不同的寫法不要拿來當選項）
- 每個錯誤選項代回去：一定要編譯失敗、執行錯誤、跑不完（2 秒）或輸出和正解不同；輸出一樣就失敗（等於有兩個正解）
- -v 會印出每個錯誤選項代回去的結果，寫「為什麼」時照實寫
"""
import json, pathlib, subprocess, sys, tempfile, hashlib, os
from concurrent.futures import ThreadPoolExecutor
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root/'tools'))
from sqlrun import run_sql
G = json.loads((root/'guide.json').read_text())
V = '-v' in sys.argv
tmp = pathlib.Path(tempfile.mkdtemp(prefix='duck_fade_'))
errs = []

def run(lang, code):
    """回傳 (狀態, 輸出)：狀態 ok／compile／runtime／timeout"""
    if lang == 'sql':
        try: return 'ok', (run_sql(code) or '').strip()
        except Exception as ex: return 'runtime', str(ex)[:160]
    h = hashlib.sha1((lang + code).encode()).hexdigest()[:16]
    d = tmp/h; d.mkdir(exist_ok=True)
    try:
        if lang == 'cpp':
            (d/'a.cpp').write_text(code)
            c = subprocess.run(['g++', '-std=c++17', '-O0', '-fsanitize=address,undefined', '-fno-sanitize-recover=all', '-o', str(d/'a'), str(d/'a.cpp')], capture_output=True, text=True, timeout=120)
            if c.returncode: return 'compile', c.stderr.strip().split('\n')[0][:160]
            r = subprocess.run([str(d/'a')], capture_output=True, text=True, timeout=2, env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=0'})
        else:
            (d/'a.py').write_text(code)
            r = subprocess.run(['python3', '-I', str(d/'a.py')], capture_output=True, text=True, timeout=2)
    except subprocess.TimeoutExpired:
        return 'timeout', '超過 2 秒（無窮迴圈）'
    if r.returncode:
        last = [l for l in r.stderr.strip().split('\n') if l.strip()]
        msg = next((l for l in last if 'ERROR' in l or 'runtime error' in l), last[-1] if last else '')
        return 'runtime', (r.stdout.strip() + ' ｜ ' if r.stdout.strip() else '') + msg.strip()[:160]
    return 'ok', r.stdout.strip()

def sql_query_start(code):
    """建表敘述（CREATE／INSERT …;）結束之後的位置；手機上的挖空練習只顯示這之後的查詢（和 src/web.html 的 fadeCrop 一致）"""
    pos, end = 0, 0
    for part in code.split(';\n'):
        if part.lstrip().upper().startswith(('CREATE', 'INSERT')): end = pos + len(part) + 2
        pos += len(part) + 2
    return end

jobs = []  # (unit, lang, idx, option, code, is_right)
count = 0
for u, g in G.items():
    d = g.get('demo') or {}
    fd = d.get('fade')
    if not fd: continue
    for lang, blanks in fd.items():
        code = d.get(lang)
        if lang not in ('cpp', 'py', 'sql') or not code: errs.append(f'{u}.{lang}: 沒有這個語言的完整範例'); continue
        if len(blanks) != 3: errs.append(f'{u}.{lang}: 要剛好 3 個空格（第 1 輪用第 1 個，第 2 輪 3 個一起）'); continue
        spans = []
        for i, bl in enumerate(blanks):
            f, b, w, e = bl.get('f'), bl.get('b', bl.get('f')), bl.get('w'), bl.get('e')
            tag = f'{u}.{lang} 第 {i+1} 空「{b}」'
            if not f or code.count(f) != 1: errs.append(f'{tag}: f 要在完整範例裡剛好出現一次（現在 {code.count(f or "@@")} 次）'); continue
            if b not in f or f.count(b) != 1: errs.append(f'{tag}: b 要在 f 裡剛好出現一次'); continue
            if not isinstance(w, list) or len(w) != 3 or len(set(w + [b])) != 4 or any(not x.strip() for x in w): errs.append(f'{tag}: 要有 3 個不同、而且和正解不同的錯誤選項'); continue
            if not e or len(e) < 15: errs.append(f'{tag}: 缺少「為什麼」'); continue
            if '\n' in b or any('\n' in x for x in w): errs.append(f'{tag}: 空格不能跨行'); continue
            if '___' in code or '？？？' in code: errs.append(f'{tag}: 範例裡不能本來就有 ___ 或 ？？？'); continue
            s = code.index(f) + f.index(b)
            if lang == 'sql' and s < sql_query_start(code): errs.append(f'{tag}: SQL 的空格要挖在查詢裡，不能挖在建表的 CREATE／INSERT'); continue
            spans.append((s, s + len(b)))
            count += 1
            for opt in [b] + w:
                jobs.append((u, lang, i, opt, code[:s] + opt + code[s + len(b):], opt == b, d['out'].get(lang, d['out'].get('cpp'))))
        spans.sort()
        if any(spans[k][1] > spans[k+1][0] for k in range(len(spans) - 1)): errs.append(f'{u}.{lang}: 空格位置重疊')

with ThreadPoolExecutor(max_workers=max(2, os.cpu_count() or 2)) as ex:
    res = list(ex.map(lambda j: run(j[1], j[4]), jobs))
for (u, lang, i, opt, code, right, out), (st, got) in zip(jobs, res):
    tag = f'{u}.{lang} 第 {i+1} 空'
    if right:
        if st != 'ok' or got != out.strip(): errs.append(f'{tag}: 填回正解「{opt}」後執行結果 {st} {got!r}，應該是 {out!r}')
    else:
        if V: print(f'  {tag} 填「{opt}」→ {st}: {got}')
        if st == 'ok' and got == out.strip(): errs.append(f'{tag}: 錯誤選項「{opt}」代回去輸出和正解一樣（{got!r}），等於也算對，請換一個')
if errs:
    print('❌ 挖空練習檢查失敗：'); [print('  -', e) for e in errs]; sys.exit(1)
print(f'挖空練習：{count} 個空格、{len(jobs)} 個選項代回範例實際執行，正解輸出正確、錯誤選項都不會得到同樣的結果')
