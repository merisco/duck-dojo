"""Excel 題目與教學的實際計算：把小表格與公式寫進 .xlsx，交給 LibreOffice（headless）重新計算後讀回結果。
複製公式（往下拉／往右拉）用 openpyxl 的 Translator 產生，和 Excel 一樣會依 $ 決定哪些參照要移動。
check_xl.py 使用。

表格文字格式（題目的程式碼欄、教學範例的 xl 欄）：
      | A    | B
    1 | 匯率 | 30
    2 | 美元 | 台幣
    B3 =A3*$B$1      （公式行：儲存格、空白、= 開頭的公式；後面空兩格以上可以寫說明，引號裡的空白不算）"""
import re, subprocess, tempfile, pathlib, shutil, datetime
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
_COMPAT = re.compile(r'(?<![A-Za-z0-9_.])(XLOOKUP|XMATCH)\(')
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

def calc_many(sheets):
    """sheets: [ {儲存格: 值或公式} ]，回傳每張表的 {儲存格: 計算後的值（字串）}"""
    if not shutil.which('soffice'): raise RuntimeError('需要 LibreOffice（soffice）才能計算 Excel 公式')
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        wb = Workbook(); wb.remove(wb.active)
        for i, cells in enumerate(sheets):
            ws = wb.create_sheet(f's{i}')
            for k, v in cells.items():
                ws[k] = xlfn(compat(v))
                if is_datefn(v): ws[k].number_format = 'yyyy/m/d'
        wb.save(d/'in.xlsx')
        r = subprocess.run(['soffice', '--headless', '--calc', '--convert-to', 'xlsx', '--outdir', str(d/'out'), str(d/'in.xlsx')],
                           capture_output=True, text=True, timeout=120, env={'HOME': str(d), 'PATH': '/usr/bin:/bin'})
        if not (d/'out'/'in.xlsx').exists(): raise RuntimeError('LibreOffice 計算失敗：' + r.stderr[-300:])
        wb2 = load_workbook(d/'out'/'in.xlsx', data_only=True)
        return [{k: fmt(wb2[f's{i}'][k].value) for k in cells} for i, cells in enumerate(sheets)]
