"""Excel 題目與教學的實際計算：把小表格與公式寫進 .xlsx，交給 LibreOffice（headless）重新計算後讀回結果。
複製公式（往下拉／往右拉）用 openpyxl 的 Translator 產生，和 Excel 一樣會依 $ 決定哪些參照要移動。
check_xl.py 使用。

表格文字格式（題目的程式碼欄、教學範例的 xl 欄）：
      | A    | B
    1 | 匯率 | 30
    2 | 美元 | 台幣
    B3 =A3*$B$1      （公式行：儲存格、空白、= 開頭的公式；後面空兩格以上可以寫說明，引號裡的空白不算）"""
import re, subprocess, tempfile, pathlib, shutil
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

def _val(s):
    s = s.strip()
    if s == '': return None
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

def calc_many(sheets):
    """sheets: [ {儲存格: 值或公式} ]，回傳每張表的 {儲存格: 計算後的值（字串）}"""
    if not shutil.which('soffice'): raise RuntimeError('需要 LibreOffice（soffice）才能計算 Excel 公式')
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        wb = Workbook(); wb.remove(wb.active)
        for i, cells in enumerate(sheets):
            ws = wb.create_sheet(f's{i}')
            for k, v in cells.items(): ws[k] = xlfn(v)
        wb.save(d/'in.xlsx')
        r = subprocess.run(['soffice', '--headless', '--calc', '--convert-to', 'xlsx', '--outdir', str(d/'out'), str(d/'in.xlsx')],
                           capture_output=True, text=True, timeout=120, env={'HOME': str(d), 'PATH': '/usr/bin:/bin'})
        if not (d/'out'/'in.xlsx').exists(): raise RuntimeError('LibreOffice 計算失敗：' + r.stderr[-300:])
        wb2 = load_workbook(d/'out'/'in.xlsx', data_only=True)
        return [{k: fmt(wb2[f's{i}'][k].value) for k in cells} for i, cells in enumerate(sheets)]
