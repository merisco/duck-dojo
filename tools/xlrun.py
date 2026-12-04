"""Excel 題目與教學的實際計算：把小表格與公式寫進 .xlsx，交給 LibreOffice（headless）重新計算後讀回結果。
複製公式（往下拉／往右拉）用 openpyxl 的 Translator 產生，和 Excel 一樣會依 $ 決定哪些參照要移動。
check_xl.py 使用。

表格文字格式（題目的程式碼欄、教學範例的 xl 欄）：
      | A    | B
    1 | 匯率 | 30
    2 | 美元 | 台幣
    B3 =A3*$B$1      （公式行：儲存格、空白、= 開頭的公式；後面空兩格以上可以寫說明，引號裡的空白不算）"""
import re, subprocess, tempfile, pathlib, shutil, datetime
from openpyxl.utils import column_index_from_string, get_column_letter
from openpyxl import Workbook, load_workbook
from openpyxl.formula.translate import Translator

ROW = re.compile(r'^\s*(\d+)\s*\|(.*)$')
HEAD = re.compile(r'^\s*\|((?:\s*[A-Z]+\s*\|?)+)$')
FORMULA = re.compile(r'^([A-Z]+[0-9]+)\s+(?:輸入\s*)?(=.*)$')

def _cut(f):
    """公式到「引號外的兩個空白」或行尾為止（後面是說明）；引號裡的空白（像 " "）保留。"""
    q = False
    for i, ch in enumerate(f):
        if ch == '"': q = not q
        elif not q and f.startswith('  ', i): return f[:i]
    return f.rstrip()

DATE = re.compile(r'^(\d{4})/(\d{1,2})/(\d{1,2})$')   # 表格裡的 2026/12/3 是日期（Excel 輸入後也會變成日期）

def _val(s):
    s = s.strip()
    if s == '': return None
    m = DATE.match(s)
    if m: return datetime.datetime(*map(int, m.groups()))
    try: return int(s)
    except ValueError: pass
    try: return float(s)
    except ValueError: return s

def parse(text):
    """回傳 (grid: {儲存格: 值}, formulas: [(儲存格, 公式)])"""
    cols, grid, formulas = None, {}, []
    for line in text.splitlines():
        if HEAD.match(line): cols = [c.strip() for c in line.strip().strip('|').split('|')]; continue
        m = ROW.match(line)
        if m and cols:
            for c, v in zip(cols, m.group(2).split('|')):
                v = _val(v)
                if v is not None: grid[f'{c}{m.group(1)}'] = v
            continue
        m = FORMULA.match(line.strip())
        if m: formulas.append((m.group(1), _cut(m.group(2))))
    return grid, formulas

def shift(formula, src, dst):
    return Translator(formula, origin=src).translate_formula(dst)

def fmt(v):
    if isinstance(v, bool): return 'TRUE' if v else 'FALSE'   # 和 Excel 顯示一樣
    # 日期顯示成台灣 Excel 預設的 2026/12/3；兩個日期相減 LibreOffice 會給「期間」格式，Excel 顯示的是天數
    if isinstance(v, datetime.datetime) and v.time() == datetime.time(): return f'{v.year}/{v.month}/{v.day}'
    if isinstance(v, datetime.timedelta) and v.seconds == 0: return str(v.days)
    if isinstance(v, float):
        v = round(v, 9)
        if v == int(v): v = int(v)
    return '' if v is None else str(v)

# Microsoft 365／2010 之後的新函數：寫進 .xlsx 時檔案格式規定要加 _xlfn. 前綴（Excel 自己存檔也是這樣），
# 沒加的話 LibreOffice 會當成不認識的名稱、算成 #NAME?。題目與教學照使用者在 Excel 看到的樣子寫，不用加前綴。
NEWFN = {'CONCAT', 'TEXTJOIN', 'IFS', 'SWITCH', 'XOR', 'MAXIFS', 'MINIFS', 'IFNA', 'XLOOKUP', 'XMATCH', 'LET',
         'TEXTBEFORE', 'TEXTAFTER', 'TEXTSPLIT', 'DAYS', 'ISOWEEKNUM', 'NUMBERVALUE', 'UNICHAR', 'UNICODE', 'SEQUENCE',
         'RANDARRAY', 'VSTACK', 'HSTACK', 'TAKE', 'DROP', 'CHOOSECOLS', 'CHOOSEROWS', 'TOCOL', 'TOROW'}
NEWFN_WS = {'FILTER', 'SORT', 'SORTBY', 'UNIQUE'}   # 動態陣列函數另外要 _xlws.
_FN = re.compile(r'(?<![A-Za-z0-9_.])([A-Z][A-Z0-9.]*)(?=\()')

def xlfn(formula):
    """把公式裡（引號外）的新函數加上 _xlfn. 前綴；已經有前綴的不重複加。"""
    if not isinstance(formula, str) or not formula.startswith('='): return formula
    parts = formula.split('"')
    for i in range(0, len(parts), 2):   # 偶數段在引號外
        parts[i] = _FN.sub(lambda m: ('_xlfn._xlws.' if m.group(1) in NEWFN_WS else '_xlfn.' if m.group(1) in NEWFN else '') + m.group(1), parts[i])
    return '"'.join(parts)

# LibreOffice 24.2 還不認得 XLOOKUP、XMATCH（24.8 才支援），計算前換成等價寫法：
#   位置 = SUMPRODUCT(MATCH(TRUE(),(查找範圍)=(查找值),0))
# 用「=」比較而不是 MATCH(值,範圍,0)，才會和 XLOOKUP 預設的完全比對一樣：不分大小寫、* 和 ? 只是普通字元、
# 文字 "2" 不等於數字 2（LibreOffice 的 MATCH 會把它們當成相等，也會把 * 當萬用字元）。SUMPRODUCT 讓比較逐格計算。
#   XLOOKUP(值,查找範圍,回傳範圍[,找不到時]) → INDEX(回傳範圍,位置)，有「找不到時」再包 IFNA
#   XMATCH(值,查找範圍) → 位置
# 只支援預設的完全比對、由上往下找；其他比對模式、回傳整列多欄會直接報錯，避免算出看似正確的假結果。
_COMPAT = re.compile(r'(?<![A-Za-z0-9_.])(XLOOKUP|XMATCH|DATEDIF)\(')
_RANGE = re.compile(r'^\$?([A-Z]+)\$?(\d+):\$?([A-Z]+)\$?(\d+)$')

def _args(s, i):
    """s[i] 是「(」：回傳 (各引數字串, 右括號後的位置)"""
    depth, q, start, out = 0, False, i + 1, []
    for j in range(i, len(s)):
        ch = s[j]
        if ch == '"': q = not q
        elif q: continue
        elif ch == '(': depth += 1
        elif ch == ')':
            depth -= 1
            if depth == 0: out.append(s[start:j]); return out, j + 1
        elif ch == ',' and depth == 1: out.append(s[start:j]); start = j + 1
    raise ValueError(f'括號沒有成對：{s}')

def _col(c):
    n = 0
    for ch in c: n = n * 26 + ord(ch) - 64
    return n

def compat(formula):
    """把公式裡（引號外）的 XLOOKUP／XMATCH 換成 LibreOffice 24.2 算得出來的等價寫法。"""
    if not isinstance(formula, str) or not formula.startswith('='): return formula
    out, i, q = [], 0, False
    while i < len(formula):
        ch = formula[i]
        if ch == '"': q = not q
        m = None if q else _COMPAT.match(formula, i)
        if m and (i == 0 or not re.match(r'[A-Za-z0-9_.]', formula[i - 1])):
            name = m.group(1)
            args, i = _args(formula, m.end() - 1)
            args = [compat('=' + a.strip())[1:] if a.strip() else '' for a in args]
            if name == 'DATEDIF':
                # Excel：開始日比結束日晚是 #NUM!；LibreOffice 是 #VALUE!。ASIN(2) 在兩邊都是 #NUM!
                if len(args) != 3: raise ValueError(f'DATEDIF 要剛好 3 個引數：{formula}')
                out.append(f'IF(({args[0]})-({args[1]})>0,ASIN(2),DATEDIF({",".join(args)}))'); continue   # 用相減比較，日期文字才會先轉成日期
            mode = (args[2:4] if name == 'XMATCH' else args[4:6]) + ['', '']
            if mode[0] not in ('', '0') or mode[1] not in ('', '1'):
                raise ValueError(f'{name} 只支援預設的完全比對、由上往下找：{formula}')
            if len(args) < (2 if name == 'XMATCH' else 3): raise ValueError(f'{name} 引數不夠：{formula}')
            pos = f'SUMPRODUCT(MATCH(TRUE(),({args[1]})=({args[0]}),0))'
            if name == 'XMATCH': out.append(pos); continue
            r = _RANGE.match(args[2].replace(' ', ''))
            if r and _col(r.group(1)) != _col(r.group(3)) and r.group(2) != r.group(4):
                raise ValueError(f'XLOOKUP 回傳多欄多列（會溢出成一整列）無法驗證：{formula}')
            res = f'INDEX({args[2]},{pos})'
            out.append(f'IFNA({res},{args[3]})' if len(args) > 3 and args[3] != '' else res)
            continue
        out.append(ch); i += 1
    return ''.join(out)

# EDATE、EOMONTH、WORKDAY 在 Excel 回傳的是日期序號（例如 46387），要自己把格子設成日期格式才會顯示 2026/12/31。
# 教學與題目都假設已經設好日期格式（教學的常見錯誤有寫），所以「整個公式就是這幾個函數（後面最多 +/- 天數）」的格子
# 先設成日期格式再計算；=EDATE(…)-B5 這種日期相減是天數，不設格式。
DATEFN = re.compile(r'^=(EDATE|EOMONTH|WORKDAY)\(')

def is_datefn(v):
    if not isinstance(v, str): return False
    m = DATEFN.match(v)
    if not m: return False
    try: _, end = _args(v, m.end() - 1)
    except ValueError: return False
    return re.fullmatch(r'([+-]\d+)?', v[end:].replace(' ', '')) is not None

# 公式裡的日期文字（="2026/12/3"+1、DAYS("2026/12/25",A1)）：Excel 會自動當成日期計算，LibreOffice（en-US）
# 只認得 2026-12-3 這種 ISO 寫法、其他是 #VALUE!。只在 Excel 會轉成日期的地方換成 ISO 寫法：
# 前後是 + - * / ^，或直接是日期函數的引數。& 接起來、比較（"2026/12/3"=A1 在 Excel 是 FALSE）、文字函數裡維持文字。
DATELIT = re.compile(r'^(\d{4})/(\d{1,2})/(\d{1,2})$')
DATEARG = {'DATEDIF', 'DAYS', 'NETWORKDAYS', 'NETWORKDAYS.INTL', 'WORKDAY', 'WORKDAY.INTL', 'EDATE', 'EOMONTH', 'YEAR', 'MONTH',
           'DAY', 'WEEKDAY', 'WEEKNUM', 'ISOWEEKNUM', 'DATEVALUE', 'YEARFRAC', 'DAYS360'}

def _fn_of_arg(f, i):
    """f[i] 是某個引數的開頭：回傳包住它的函數名稱（沒有就回傳 None）"""
    depth, q = 0, False
    for j in range(i - 1, -1, -1):
        ch = f[j]
        if ch == '"': q = not q
        elif q: continue
        elif ch == ')': depth += 1
        elif ch == '(':
            if depth == 0:
                m = re.search(r'([A-Z][A-Z0-9.]*)$', f[:j])
                return m.group(1) if m else None
            depth -= 1
    return None

def datelit(formula):
    if not isinstance(formula, str) or not formula.startswith('='): return formula
    out, i = [], 0
    while i < len(formula):
        if formula[i] != '"': out.append(formula[i]); i += 1; continue
        j = i + 1
        while j < len(formula):
            if formula[j] == '"':
                if formula[j + 1:j + 2] == '"': j += 2; continue
                break
            j += 1
        lit = formula[i + 1:j]
        m = DATELIT.match(lit)
        if m:
            prev = formula[:i].rstrip()[-1:]
            nxt = formula[j + 1:].lstrip()[:1]
            arith = prev in tuple('+-*/^') or nxt in tuple('+-*/^')
            if arith or (prev in ('(', ',') and _fn_of_arg(formula, i) in DATEARG):
                lit = '-'.join(m.groups())
        out.append('"' + lit + '"'); i = j + 1
    return ''.join(out)

# FILTER、SORT、UNIQUE（動態陣列，結果會「溢出」到下面好幾格）：LibreOffice 24.2 不認得，結果也不是一格。
# 做法：範圍的值與 FILTER 每一列的條件交給 LibreOffice 算（第一次計算），FILTER／SORT／UNIQUE 本身依 Excel 的規則
# 在這裡算；整格公式就是這幾個函數時，結果顯示成「紅茶、綠茶」（多欄：「紅茶 30、綠茶 25」）；
# 外面還包著別的函數（COUNTA、TEXTJOIN、INDEX、SUM…）時，換成陣列常數 {"紅茶";"綠茶"} 再交給 LibreOffice（第二次計算）。
# Excel 的規則：FILTER 空白格變 0、沒有符合又沒寫第三個引數是 #CALC!；UNIQUE 不分大小寫、保留第一次出現的寫法；
# SORT 數字排在文字前面、文字不分大小寫、同值維持原本順序；溢出範圍裡已經有東西是 #SPILL!。
# 只支援由上往下（by_col 不支援）；中文排序依 Excel 地區設定（筆畫或注音）不同，SORT 遇到中文直接報錯。
SPILLFN = re.compile(r'(?<![A-Za-z0-9_.])(FILTER|SORT|UNIQUE)\(')
_RANGE_TOK = re.compile(r'(?<![A-Za-z0-9_.$])\$?([A-Z]{1,3})\$?(\d+)(?::\$?([A-Z]{1,3})\$?(\d+))?(?![A-Za-z0-9_(])')

def _cells(ref):
    m = _RANGE_TOK.fullmatch(ref.strip())
    if not m: return None
    c1, r1, c2, r2 = m.group(1), int(m.group(2)), m.group(3) or m.group(1), int(m.group(4) or m.group(2))
    a, b = column_index_from_string(c1), column_index_from_string(c2)
    return [[f'{get_column_letter(c)}{r}' for c in range(a, b + 1)] for r in range(r1, r2 + 1)]

def _outside_quotes(f, fn):
    """把 f 引號外的部分交給 fn 處理"""
    parts = f.split('"')
    return '"'.join(fn(p) if k % 2 == 0 else p for k, p in enumerate(parts))

def _literal(a):
    a = a.strip()
    if re.fullmatch(r'"(?:[^"]|"")*"', a): return a[1:-1].replace('""', '"')
    if re.fullmatch(r'-?\d+(\.\d+)?', a): return float(a) if '.' in a else int(a)
    if a in ('TRUE', 'FALSE'): return a == 'TRUE'
    raise ValueError(f'這裡只支援直接寫的文字或數字：{a}')

def _parse_spill(expr, helpers):
    e = expr.strip()
    m = SPILLFN.match(e)
    if m:
        name = m.group(1)
        args, end = _args(e, m.end() - 1)
        if e[end:].strip(): raise ValueError(f'{name}(…) 後面不能再接運算：{expr}')
        args = [a.strip() for a in args]
        arr = _parse_spill(args[0], helpers)
        if name == 'FILTER':
            if arr[0] != 'range': raise ValueError(f'FILTER 的第一個引數只支援範圍：{expr}')
            h = len(arr[1])
            if len(args) < 2 or not args[1]: raise ValueError(f'FILTER 要有條件：{expr}')
            if SPILLFN.search(args[1]): raise ValueError(f'FILTER 的條件裡不能再有 FILTER／SORT／UNIQUE：{expr}')
            found = []
            def row(i):
                def sub(m):
                    if not m.group(3): return m.group(0)   # 單一格（例如 $E$1）不動
                    cs = _cells(m.group(0))
                    if len(cs) != h or len(cs[0]) != 1: raise ValueError(f'FILTER 條件裡的範圍 {m.group(0)} 要和第一個引數一樣高、只有一欄：{expr}')
                    found.append(1); return cs[i][0]
                return '=' + _outside_quotes(args[1], lambda p: _RANGE_TOK.sub(sub, p))
            conds = [helpers(row(i)) for i in range(h)]
            if not found: raise ValueError(f'FILTER 的條件要用到範圍（例如 B2:B6="北區"）：{expr}')
            ife = _literal(args[2]) if len(args) > 2 and args[2] != '' else None
            return ('FILTER', arr, conds, ife)
        if name == 'UNIQUE':
            by_col = _literal(args[1]) if len(args) > 1 and args[1] else False
            once = _literal(args[2]) if len(args) > 2 and args[2] else False
            if by_col: raise ValueError(f'UNIQUE 只支援由上往下：{expr}')
            return ('UNIQUE', arr, bool(once))
        idx = _literal(args[1]) if len(args) > 1 and args[1] else 1
        order = _literal(args[2]) if len(args) > 2 and args[2] else 1
        if len(args) > 3 and args[3] and _literal(args[3]): raise ValueError(f'SORT 只支援由上往下：{expr}')
        if order not in (1, -1) or not isinstance(idx, int) or idx < 1: raise ValueError(f'SORT 的引數不對：{expr}')
        return ('SORT', arr, idx, order)
    cs = _cells(e)
    if cs is None: raise ValueError(f'FILTER／SORT／UNIQUE 的第一個引數只支援範圍或另一個 FILTER／SORT／UNIQUE：{expr}')
    return ('range', cs, [[helpers(c, cell=True) for c in r] for r in cs])

class _Blank:
    """範圍裡的空白格：FILTER、UNIQUE 的結果顯示成 0（和 Excel 一樣）；SORT 遇到空白格的排法不好說明，直接報錯"""
BLANK = _Blank()

def _iserr(v): return isinstance(v, str) and v.startswith('#')

def _key(v):
    """Excel 比較用的鍵：數字 < 文字（不分大小寫）< TRUE/FALSE"""
    if isinstance(v, datetime.datetime): v = _serial(v)
    if isinstance(v, bool): return (2, v)
    if isinstance(v, (int, float)): return (0, v)
    return (1, str(v).lower())

def _serial(d): return (d - datetime.datetime(1899, 12, 30)).days

def _eval_spill(node, val):
    kind = node[0]
    if kind == 'range': return [[val(h) for h in r] for r in node[2]]
    arr = _eval_spill(node[1], val)
    if _iserr(arr): return arr
    if kind != 'SORT': arr = [[0 if v is BLANK else v for v in r] for r in arr]
    if kind == 'FILTER':
        out = []
        for r, h in zip(arr, node[2]):
            c = val(h)
            if _iserr(c): return c
            if isinstance(c, str): return '#VALUE!'
            if c: out.append(r)
        if out: return out
        return '#CALC!' if node[3] is None else [[node[3]]]
    if kind == 'UNIQUE':
        keys = [tuple(_key(v) for v in r) for r in arr]
        out = [r for i, r in enumerate(arr) if keys.index(keys[i]) == i and (not node[2] or keys.count(keys[i]) == 1)]
        return out or '#CALC!'
    idx, order = node[2], node[3]
    if idx > len(arr[0]): return '#VALUE!'
    for r in arr:
        if any(v is BLANK for v in r): raise ValueError('SORT 的範圍裡有空白格：Excel 排序空白格的位置不直覺，題目請避開')
        v = r[idx - 1]
        if isinstance(v, str) and not v.isascii():
            raise ValueError('SORT 遇到中文：Excel 的中文排序依地區設定（筆畫或注音）不同，題目請改用數字或英文排序')
    return sorted(arr, key=lambda r: _key(r[idx - 1]), reverse=order == -1)

def _arrlit(rows):
    def lit(v):
        if isinstance(v, bool): return 'TRUE' if v else 'FALSE'
        if isinstance(v, datetime.datetime): return str(_serial(v))
        if isinstance(v, (int, float)): return repr(v)
        return '"' + str(v).replace('"', '""') + '"'
    return '{' + ';'.join(','.join(lit(v) for v in r) for r in rows) + '}'

def _spill_text(rows):
    return '、'.join(' '.join(fmt(v) for v in r) for r in rows)

def _spill_calls(f):
    """f 裡（引號外）最外層的 FILTER／SORT／UNIQUE 呼叫：[(開始, 結束)]"""
    out, i, q = [], 0, False
    while i < len(f):
        ch = f[i]
        if ch == '"': q = not q
        m = None if q else SPILLFN.match(f, i)
        if m and (i == 0 or not re.match(r'[A-Za-z0-9_.]', f[i - 1])):
            _, end = _args(f, m.end() - 1); out.append((i, end)); i = end; continue
        i += 1
    return out

def _plan(cells):
    """回傳 (第一次計算要的表, resolve)；resolve(第一次的結果) → (第二次計算的表, {格子: 直接顯示的結果})。沒有溢出函數回傳 None。"""
    spill = {k: v for k, v in cells.items() if isinstance(v, str) and v.startswith('=') and _spill_calls(v)}
    if not spill: return None
    p1 = {k: v for k, v in cells.items() if k not in spill}
    hmap, n = {}, [0]
    def helpers(x, cell=False):
        if cell:
            v = cells.get(x)
            if not (isinstance(v, str) and v.startswith('=')): return ('v', BLANK if v is None else v)
            if x in spill: raise ValueError(f'{x} 本身是溢出公式，不支援再拿來當範圍')
            x = '=' + x
        if x not in hmap:
            n[0] += 1; hmap[x] = f'AAA{n[0]}'; p1[hmap[x]] = x
        return ('h', hmap[x])
    plans = {}
    for k, f in spill.items():
        calls = [(a, b, _parse_spill(f[a:b], helpers)) for a, b in _spill_calls(f)]
        plans[k] = (f, calls, f.strip() == '=' + f[calls[0][0]:calls[0][1]].strip() if len(calls) == 1 else False)
    def resolve(r1):
        val = lambda h: h[1] if h[0] == 'v' else r1[h[1]]
        p2 = {k: v for k, v in cells.items() if k not in spill}
        show = {}
        for k, (f, calls, whole) in plans.items():
            res = [_eval_spill(node, val) for _, _, node in calls]
            err = next((x for x in res if _iserr(x)), None)
            if whole:
                rows = res[0]
                if err: show[k] = err; p2[k] = '=NA()'; continue
                col, row = re.match(r'([A-Z]+)(\d+)', k).groups()
                c0, r0 = column_index_from_string(col), int(row)
                area = [f'{get_column_letter(c0 + j)}{r0 + i}' for i in range(len(rows)) for j in range(len(rows[0]))][1:]
                if any(a in cells for a in area): show[k] = '#SPILL!'; p2[k] = '=NA()'; continue
                show[k] = _spill_text(rows); p2[k] = rows[0][0]
                continue
            if err: show[k] = err; p2[k] = '=NA()'; continue
            out, last = [], 0
            for (a, b, _), rows in zip(calls, res): out += [f[last:a], _arrlit(rows)]; last = b
            p2[k] = ''.join(out) + f[last:]
        return p2, show
    return p1, resolve

def _calc(sheets):
    """sheets: [ {儲存格: 值或公式} ]，回傳每張表的 {儲存格: 原始值}"""
    if not shutil.which('soffice'): raise RuntimeError('需要 LibreOffice（soffice）才能計算 Excel 公式')
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        wb = Workbook(); wb.remove(wb.active)
        for i, cells in enumerate(sheets):
            ws = wb.create_sheet(f's{i}')
            for k, v in cells.items():
                ws[k] = xlfn(compat(datelit(v)))
                if is_datefn(v): ws[k].number_format = 'yyyy/m/d'
        wb.save(d/'in.xlsx')
        r = subprocess.run(['soffice', '--headless', '--calc', '--convert-to', 'xlsx', '--outdir', str(d/'out'), str(d/'in.xlsx')],
                           capture_output=True, text=True, timeout=120, env={'HOME': str(d), 'PATH': '/usr/bin:/bin'})
        if not (d/'out'/'in.xlsx').exists(): raise RuntimeError('LibreOffice 計算失敗：' + r.stderr[-300:])
        wb2 = load_workbook(d/'out'/'in.xlsx', data_only=True)
        return [{k: wb2[f's{i}'][k].value for k in cells} for i, cells in enumerate(sheets)]

def calc_many(sheets):
    """sheets: [ {儲存格: 值或公式} ]，回傳每張表的 {儲存格: 計算後的值（字串）}。有 FILTER／SORT／UNIQUE 時會算兩次。"""
    plans = [_plan(c) for c in sheets]
    idx = [i for i, p in enumerate(plans) if p]
    shows = [{} for _ in sheets]
    if idx:
        r1 = _calc([plans[i][0] for i in idx])
        sheets = list(sheets)
        for i, r in zip(idx, r1): sheets[i], shows[i] = plans[i][1](r)
    res = _calc(sheets)
    return [{k: show.get(k, fmt(v)) for k, v in r.items() if not k.startswith('AAA')} for r, show in zip(res, shows)]
