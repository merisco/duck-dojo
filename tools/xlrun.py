"""Excel 題目與教學的實際計算：把小表格與公式寫進 .xlsx，交給 LibreOffice（headless）重新計算後讀回結果。
複製公式（往下拉／往右拉）用 openpyxl 的 Translator 產生，和 Excel 一樣會依 $ 決定哪些參照要移動。
check_xl.py 使用。

表格文字格式（題目的程式碼欄、教學範例的 xl 欄）：
      | A    | B
    1 | 匯率 | 30
    2 | 美元 | 台幣
    B3 =A3*$B$1      （公式行：儲存格、空白、= 開頭的公式；後面可以空兩格寫說明）"""
import re, subprocess, tempfile, pathlib, shutil
from openpyxl import Workbook, load_workbook
from openpyxl.formula.translate import Translator

ROW = re.compile(r'^\s*(\d+)\s*\|(.*)$')
HEAD = re.compile(r'^\s*\|((?:\s*[A-Z]+\s*\|?)+)$')
FORMULA = re.compile(r'^([A-Z]+[0-9]+)\s+(?:輸入\s*)?(=\S+)')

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
        if m: formulas.append((m.group(1), m.group(2)))
    return grid, formulas

def shift(formula, src, dst):
    return Translator(formula, origin=src).translate_formula(dst)

def fmt(v):
    if isinstance(v, float):
        v = round(v, 9)
        if v == int(v): v = int(v)
    return '' if v is None else str(v)

def calc_many(sheets):
    """sheets: [ {儲存格: 值或公式} ]，回傳每張表的 {儲存格: 計算後的值（字串）}"""
    if not shutil.which('soffice'): raise RuntimeError('需要 LibreOffice（soffice）才能計算 Excel 公式')
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        wb = Workbook(); wb.remove(wb.active)
        for i, cells in enumerate(sheets):
            ws = wb.create_sheet(f's{i}')
            for k, v in cells.items(): ws[k] = v
        wb.save(d/'in.xlsx')
        r = subprocess.run(['soffice', '--headless', '--calc', '--convert-to', 'xlsx', '--outdir', str(d/'out'), str(d/'in.xlsx')],
                           capture_output=True, text=True, timeout=120, env={'HOME': str(d), 'PATH': '/usr/bin:/bin'})
        if not (d/'out'/'in.xlsx').exists(): raise RuntimeError('LibreOffice 計算失敗：' + r.stderr[-300:])
        wb2 = load_workbook(d/'out'/'in.xlsx', data_only=True)
        return [{k: fmt(wb2[f's{i}'][k].value) for k in cells} for i, cells in enumerate(sheets)]
