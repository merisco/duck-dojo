#!/usr/bin/env python3
"""挖空練習（guide.json 的 demo.fade）檢查：python3 tools/check_fade.py [-v] [關卡代號開頭，例如 xl]

每個空格 {"f": 在完整範例裡只出現一次的一段文字, "b": f 裡面要挖掉的部分（省略就是整段 f）,
          "w": [3 個錯誤選項], "e": 為什麼（答完顯示）}
- 第 1 個空格是第 1 輪「挖 1 空」用的，3 個空格一起是第 2 輪「挖 3 空」
- 正解填回去：C++ 用 g++（ASan/UBSan）編譯執行、Python 用 python3 執行、SQL 用 tools/sqlrun.py（SQLite＋MySQL 函數），輸出要和 demo.out 一字不差
- SQL 的空格只能挖在查詢裡（建表 CREATE／INSERT 之後），手機上只顯示查詢；錯誤選項在 MySQL 也要是錯的（SQLite 與 MySQL 行為不同的寫法不要拿來當選項）
- 每個錯誤選項代回去：一定要編譯失敗、執行錯誤、跑不完（2 秒）或輸出和正解不同；輸出一樣就失敗（等於有兩個正解）
- Excel（demo.fade.xl）：空格只能挖在 demo.xl 的主公式行（demo.chk 第一列的 [前綴, 格子, 公式, …]，demo.xl 要有一行「格子 公式」和它一樣）的公式裡；
  選項填回去後重新讀出主公式，demo.chk 裡用主公式的每一列（例如往下拉到 D4、D5）都用 tools/xlrun.py（LibreOffice）實際計算：
  正解要和原本的結果一樣，錯誤選項至少要有一格算出不同的值或出錯（公式打不進去也算）
- 說明卡（demo.fdesc，沒有就用 demo.zh＋inp）不能出現挖空的函數／關鍵字名稱（例如 SUMIF），不然等於直接給答案
- -v 會印出每個錯誤選項代回去的結果，寫「為什麼」時照實寫
"""
import json, re, pathlib, subprocess, sys, tempfile, hashlib, os
from concurrent.futures import ThreadPoolExecutor
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root/'tools'))
from sqlrun import run_sql
from xlrun import parse as xl_parse, shift as xl_shift, calc_many as xl_calc, _cut as xl_cut
G = json.loads((root/'guide.json').read_text())
V = '-v' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('-')]   # 只檢查代號以這些開頭的關卡（例如 xl），改資料時比較快；推送前要全部跑
tmp = pathlib.Path(tempfile.mkdtemp(prefix='duck_fade_'))
errs = []

# 範例都用 #include <bits/stdc++.h>，每次重新解析要 1 秒多；先做成預編譯標頭（編譯選項要完全相同 g++ 才會用），
# 每個選項的編譯時間約剩三分之一。範例原本的 #include 還在，所以程式內容與檢查結果不變；做不出來就照原本的方式編譯
CXX = ['-std=c++17', '-O0', '-fsanitize=address,undefined', '-fno-sanitize-recover=all']
def make_pch():
    h = tmp/'pch.h'; h.write_text('#include <bits/stdc++.h>\n')
    r = subprocess.run(['g++', *CXX, '-x', 'c++-header', '-o', str(h) + '.gch', str(h)], capture_output=True, text=True)
    return ['-include', str(h)] if r.returncode == 0 else []
PCH = []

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
            c = subprocess.run(['g++', *CXX, *(PCH if re.match(r'#include <bits/stdc\+\+\.h>\n', code) else []), '-o', str(d/'a'), str(d/'a.cpp')], capture_output=True, text=True, timeout=120)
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

def xl_main(d):
    """Excel 主公式：demo.chk 第一列的 (格子, 公式)，和 demo.xl 裡那一行公式的 [開始, 結束) 位置"""
    _, src, f, _ = d['chk'][0]
    pos = 0
    for line in d['xl'].split('\n'):
        m = re.match(r'^([A-Z]+[0-9]+)\s+(=.*)$', line)
        if m and m.group(1) == src and xl_cut(m.group(2)) == f:
            s = pos + m.start(2); return src, f, (s, s + len(f))
        pos += len(line) + 1
    return src, f, None

def xl_rows(d, src, f):
    """demo.chk 裡用主公式的列（往下拉到哪幾格）"""
    return [dst for _, s0, f0, dst in d['chk'] if s0 == src and f0 == f]

def xl_sheets(d, code):
    """把（填了選項的）demo.xl 讀成每一格要算的表；主公式讀不出來（公式被弄壞）回傳 None"""
    src, f, _ = xl_main(d)
    grid, fs = xl_parse(code)
    nf = dict(fs).get(src)
    if not nf or not nf.startswith('='): return None
    try: return [(dst, {**grid, src: nf, dst: xl_shift(nf, src, dst)}) for dst in xl_rows(d, src, f)]
    except Exception: return None

jobs = []  # (unit, lang, idx, option, code, is_right)
count = 0
for u, g in G.items():
    d = g.get('demo') or {}
    fd = d.get('fade')
    if not fd or (ONLY and not u.startswith(tuple(ONLY))): continue
    for lang, blanks in fd.items():
        code = d.get(lang)
        if lang not in ('cpp', 'py', 'sql', 'xl') or not code: errs.append(f'{u}.{lang}: 沒有這個語言的完整範例'); continue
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
            if lang == 'xl':
                _, _, mspan = xl_main(d)
                if not mspan: errs.append(f'{tag}: demo.xl 要有一行和 demo.chk 第一列一樣的主公式'); continue
                if not (mspan[0] <= s and s + len(b) <= mspan[1]): errs.append(f'{tag}: Excel 的空格要挖在主公式（{d["chk"][0][1]} 那一行的公式）裡'); continue
            spans.append((s, s + len(b)))
            desc = d.get('fdesc') or (d.get('zh', '') + ' ' + d.get('inp', ''))
            if re.fullmatch(r'[A-Z_]{3,}(\(\))?', b) and re.search(r'(?<![A-Za-z])' + re.escape(b.rstrip('()')) + r'(?![A-Za-z])', desc):
                errs.append(f'{tag}: 挖空的函數／關鍵字「{b}」出現在題目上方的說明卡（demo.zh／inp），等於直接給答案；請在 demo.fdesc 寫一段不提到它的說明')
            count += 1
            for opt in [b] + w:
                jobs.append((u, lang, i, opt, code[:s] + opt + code[s + len(b):], opt == b, d['out'].get(lang, d['out'].get('cpp'))))
        spans.sort()
        if any(spans[k][1] > spans[k+1][0] for k in range(len(spans) - 1)): errs.append(f'{u}.{lang}: 空格位置重疊')

def xl_run_all(xjobs):
    """Excel 的選項一起交給 LibreOffice 算（一次開一個 LibreOffice 比較快）；回傳每個選項的 (狀態, 每格結果)"""
    out, sheets, where = [None] * len(xjobs), [], []
    for n, j in enumerate(xjobs):
        ss = xl_sheets(G[j[0]]['demo'], j[4])
        if ss is None: out[n] = ('compile', '公式打不進去（Excel 會跳出公式有問題）'); continue
        for dst, sh in ss: sheets.append(sh); where.append((n, dst))
    try: res = xl_calc(sheets)
    except Exception:   # 有選項讓計算整批失敗時一張一張算，找出是哪個
        res = []
        for sh in sheets:
            try: res.append(xl_calc([sh])[0])
            except Exception as ex: res.append({'_err': str(ex)[:120]})
    got = {}
    for (n, dst), r in zip(where, res): got.setdefault(n, []).append(f'{dst} → {r.get(dst, "?")}' if '_err' not in r else f'{dst} 無法計算（{r["_err"]}）')
    for n, lines in got.items():
        bad = any('無法計算' in l for l in lines)
        out[n] = ('runtime' if bad else 'ok', '／'.join(lines))
    return out

def xl_expect(u):
    """正解（原本範例）的結果：取 demo.out.xl 裡對應主公式的那幾行（out 的每一行和 demo.chk 同順序）"""
    d = G[u]['demo']; src, f, _ = xl_main(d); lines = d['out']['xl'].split('\n')
    return '／'.join(f'{c[3]} → {lines[i].rsplit(" → ", 1)[1]}' for i, c in enumerate(d['chk']) if c[1] == src and c[2] == f and i < len(lines))

xi = [n for n, j in enumerate(jobs) if j[1] == 'xl']
if any(j[1] == 'cpp' for j in jobs): PCH = make_pch()
with ThreadPoolExecutor(max_workers=max(2, os.cpu_count() or 2)) as ex:
    res = list(ex.map(lambda j: ('skip', '') if j[1] == 'xl' else run(j[1], j[4]), jobs))
if xi:
    for n, r in zip(xi, xl_run_all([jobs[n] for n in xi])): res[n] = r
    for n in xi: jobs[n] = jobs[n][:6] + (xl_expect(jobs[n][0]),)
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
