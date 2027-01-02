#!/usr/bin/env python3
"""檢查 questions.json 格式。用法：python3 tools/validate.py"""
import json, pathlib, re, sys, datetime
root = pathlib.Path(__file__).resolve().parent.parent
UNITS = {'cx','hash','two','win','stack','bs','ll','tree','trie','heap','bt','graph','iv','greedy','dp1','dp2','bit','prefix','mq','bst','uf','dijk','knap','seg','kmp','bitdp',
         'sqlsel','sqlord','sqlnull','sqlagg','sqlgrp','sqlcase','sqljoin','sqlsub','sqlwin','sqldate',
         'xlref','xlif','xltxt','xlcnt','xllk','xldate','xlpvt','xlarr',
         'jpg1','jpg2','jpg3','jpg4','jpg5','jpg6','jpg7','jpg8','jpg9','jpg10','jpg11','jpg12','jpg13','jpg14','jpg15','jpg16','jpg17','jpg18','jpg19','jpg20','jpg21','jpg22','jpg23','jpg24','jpg25','jpg26','jpg27','jpg28','jpg29','jpg30','jpg31','jpg32','jpg33','jpg34','jpg35','jpg36','jpg37','jpg38','jpg39','jpg40','jpg41','jpg42','jpg43','jpg44','jpg45'}
qs = json.loads((root/'questions.json').read_text())
err = []
seen = {}
for i, q in enumerate(qs):
    tag = f'#{i} {q[2][:20] if len(q)>2 else q}'
    if not (7 <= len(q) <= 10): err.append(f'{tag}: 欄位數應為 7~10'); continue
    lang = q[6]
    if lang not in ('', 'cpp', 'py', 'sql', 'xl', 'jp'): err.append(f'{tag}: 語言要是 "" / "cpp" / "py" / "sql" / "xl" / "jp"')
    if q[0].startswith('jp') != (lang == 'jp'): err.append(f'{tag}: 日文 N1 關卡（jp 開頭）的題目語言一定要是 "jp"，其他關卡不能用 "jp"')
    if (q[0].startswith('sql') and lang not in ('', 'sql')) or (q[0].startswith('xl') and lang not in ('', 'xl')): err.append(f'{tag}: SQL 關卡語言用 "sql"、Excel 關卡用 "xl"')
    u, t, text, code, opts, expl = q[:6]
    if u not in UNITS: err.append(f'{tag}: 未知單元 {u}')
    if t not in ('mc','fill','tf','ord'): err.append(f'{tag}: 未知類型 {t}')
    if not text.strip() or not expl.strip(): err.append(f'{tag}: 題目或解說是空的')
    if t == 'tf':
        if not isinstance(opts, bool): err.append(f'{tag}: 是非題第 5 欄要是 true/false')
    elif t == 'ord':
        if not (isinstance(opts, list) and 4 <= len(opts) <= 7 and all(isinstance(o,str) and o.strip() for o in opts)):
            err.append(f'{tag}: 排程式碼題的選項要 4~7 段非空字串（依正確順序）')
        elif len(set(opts)) != len(opts): err.append(f'{tag}: 排程式碼題的段落不能重複')
        elif sum(o.count('\n')+1 for o in opts) > 10: err.append(f'{tag}: 排程式碼題總共不要超過 10 行')
        if code: err.append(f'{tag}: 排程式碼題的程式碼欄要是空的（程式碼放在選項）')
        if lang == '': err.append(f'{tag}: 排程式碼題要標語言 cpp 或 py')
        code = '\n'.join(opts) if isinstance(opts, list) else ''
    else:
        if not (isinstance(opts, list) and 2 <= len(opts) <= 4 and all(isinstance(o,str) and o.strip() for o in opts)):
            err.append(f'{tag}: 選項要 2~4 個非空字串')
        elif len(set(opts)) != len(opts): err.append(f'{tag}: 選項重複')
        # 選擇題正解明顯比錯誤選項長（自帶說明），一眼就猜得到：把錯誤選項寫得一樣具體（改選項不會改到題目 ID）
        elif t == 'mc' and len(opts) >= 3:
            r, mx = len(opts[0]), max(len(o) for o in opts[1:])
            if r > 1.5 * mx and r - mx >= 8: err.append(f'{tag}: 正解（{r} 字）比最長的錯誤選項（{mx} 字）長太多，一眼就猜得到；把錯誤選項寫得一樣具體')
    if t == 'fill' and code.count('___') != 1: err.append(f'{tag}: 填空題程式碼要剛好一個 ___')
    if t != 'fill' and '___' in code: err.append(f'{tag}: 非填空題不該有 ___')
    if len(q) >= 8 and q[7] not in (1,2,3): err.append(f'{tag}: 難度要是 1/2/3')
    if len(q) >= 9 and q[8] != '':
        try: datetime.date.fromisoformat(q[8])
        except Exception: err.append(f'{tag}: 日期格式要 YYYY-MM-DD 或空字串')
    if len(q) >= 9 and q[8] and (len(q) < 10 or not q[9]): err.append(f'{tag}: 新題（有新增日期）一定要有詳解')
    if q[1] == 'fill' and len(q) < 10: err.append(f'{tag}: 填空題要有詳解（第 10 欄）：為什麼正解對、錯誤選項錯在哪、一個小例子')
    if len(q) == 10 and not (isinstance(q[9], str) and len(q[9].strip()) >= 20): err.append(f'{tag}: 詳解要是 20 字以上的字串')
    key = (u, text.strip(), code.strip(), lang)
    if key in seen: err.append(f'{tag}: 和 #{seen[key]} 重複')
    seen[key] = i
    if code and lang == '': err.append(f'{tag}: 有程式碼的題目要標語言 cpp / py / sql / xl / jp')
    if lang == 'cpp' and re.search(r'\b(enumerate|elif|def |heapq|None\b|True\b|False\b)', code): err.append(f'{tag}: 標 cpp 但程式碼像 Python')
    if lang == 'py' and re.search(r'(;\s*$|->|std::|vector<|nullptr|\+\+)', code, re.M): err.append(f'{tag}: 標 py 但程式碼像 C++')
# 題目提到 LeetCode 題名時，一定要在 src/web.html 的 PB 有「題目背景」說明（使用者回報過多次看不懂題名）
_web = (root/'src/web.html').read_text()
_pb = re.findall(r"\['([^']+)','\d+\. [^']+','", _web[_web.index('const PB=['):_web.index('function pbOf')])
# Excel 的辨識模式是工作情境（不是 LeetCode 題名），不算進題名檢查
_rec = re.findall(r'^\["([^"]+)","(?!xl)', _web[_web.index('const REC=['):_web.index('const PB=[')], re.M)
_names = set(_rec) | {'股票', '逆波蘭', '合併 K', '下一個更大', '接雨水', '零錢', '編輯距離', '跳躍遊戲', '課程表', '子集', 'Kadane', 'LCS', 'Koko', '3Sum', '第二高的薪水', 'Second Highest'}
for i, q in enumerate(qs):
    text = q[2]
    if any(k in text for k in _pb): continue
    hit = [n for n in _names if n in text and n not in ('子集',)]
    hit += re.findall(r'\b[A-Z][a-z]+(?: [A-Z][a-z]+)+\b', text)
    if hit: err.append(f'#{i} {text[:20]}: 提到題名 {hit}，請在 src/web.html 的 PB 加上「題目背景」')
# REC 每一列要以「,」結尾（最後一列「];」）：少了逗號 JS 會把兩列當成 [..][..] 取索引，不會報錯，那一題就默默不見了
_recb = _web[_web.index('const REC=[') + len('const REC=['):_web.index('const PB=[')].strip().splitlines()
for _ln in _recb:
    _ln = _ln.strip()
    if _ln.startswith('[') and not (_ln.endswith('],') or _ln.endswith(']];') or _ln.endswith('];')):
        err.append(f'src/web.html REC：這一列結尾少了逗號：{_ln[:30]}…')
# 每個關卡的教學都要有「延伸閱讀」：[標題, 網址（紙本書留空）, 一句說明]（bitdp 曾漏掉）
for _u, _g in json.loads((root/'guide.json').read_text()).items():
    _rd = _g.get('read')
    if not _rd: err.append(f'guide.json {_u}: 缺少「延伸閱讀」read'); continue
    for _r in _rd:
        if not (isinstance(_r, list) and len(_r) == 3 and _r[0] and _r[2] and (_r[1] == '' or _r[1].startswith('https://'))):
            err.append(f'guide.json {_u}: 延伸閱讀格式要是 [標題, https 網址或空字串, 說明]：{_r}')
print(f'{len(qs)} 題（共用 {sum(1 for q in qs if len(q)>6 and q[6]=="")}、C++ {sum(1 for q in qs if len(q)>6 and q[6]=="cpp")}、Python {sum(1 for q in qs if len(q)>6 and q[6]=="py")}）')
for lg in ('cpp','py'):
    print(lg, '，'.join(f'{u}:{sum(1 for q in qs if q[0]==u and len(q)>6 and q[6] in ("",lg))}' for u in sorted(UNITS) if any(q[0]==u for q in qs)))
if err:
    print('\n'.join(err)); sys.exit(1)
print('OK')
