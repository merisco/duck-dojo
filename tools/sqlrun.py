"""用 SQLite 執行一段 SQL（可以有多個敘述），回傳最後一個有結果的查詢，格式：第一行欄名，之後每列用 " | " 分隔，NULL 顯示成 NULL（和 MySQL 一樣）。
check_sql.py 與 check_ord.py 共用。

題目與教學寫的是 MySQL（LeetCode 預設），SQLite 沒有的日期／字串函數在這裡照 MySQL 的規則補上：
  DATEDIFF(晚, 早)        只看日期部分相減的天數；任一邊是 NULL 或不是日期 → NULL
  DATE_ADD / DATE_SUB(d, INTERVAL n DAY|WEEK|MONTH|YEAR)
                          加月／年後日子超過該月最後一天時，調成月底（1/31 加 1 個月 → 2/28）；
                          d 只有日期就回傳 'YYYY-MM-DD'，有時間就保留時間
  DATE_FORMAT(d, 格式)    支援 %Y %y %m %c %d %e %M %b %W %a %H %i %s %%，其他格式直接報錯
  YEAR / MONTH / DAY(d)   整數
  LEFT / RIGHT(s, n)、CHAR_LENGTH(s)（字數）
  LENGTH(s)               和 MySQL 一樣算 UTF-8 位元組（中文一個字 3），蓋掉 SQLite 的字數版本
  CONCAT(...)             任一個是 NULL 結果就是 NULL（SQLite 內建的 concat 會當成空字串，所以蓋掉）
  CONCAT_WS(分隔, ...)    跳過 NULL
限制（題目要避開，否則 SQLite 和 MySQL 結果會不同）：
  - 日期以文字 'YYYY-MM-DD' 存放、以文字比較；日期字串一定要補零（'2019-07-05'，不能寫 '2019-7-5'），run_sql 會檢查
  - 含時間的欄位和「只有日期」的字串比相等（'2019-07-27 00:00:00' = '2019-07-27'）MySQL 是相等、SQLite 不相等，題目資料不要剛好落在午夜
  - 不支援 d + INTERVAL 1 DAY 寫法（請用 DATE_ADD），也不支援日期直接 +1（MySQL 會變成數字 20150102）
"""
import calendar, datetime, re, sqlite3

_IV = '\x00IV:'  # INTERVAL 轉成的標記字串，只能交給 DATE_ADD／DATE_SUB

def _parse(v):
    """MySQL 日期／日期時間字串 → (datetime, 有沒有時間)；不是日期回傳 (None, False)"""
    if v is None: return None, False
    s = str(v).strip()
    for fmt, has_t in (('%Y-%m-%d %H:%M:%S', True), ('%Y-%m-%d', False)):
        try: return datetime.datetime.strptime(s, fmt), has_t
        except ValueError: pass
    return None, False

def _out(d, has_t):
    return d.strftime('%Y-%m-%d %H:%M:%S' if has_t else '%Y-%m-%d')

def _iv(n, unit):
    if n is None: return None
    return f'{_IV}{int(n)}:{unit.upper()}'

def _shift(d, iv, sign):
    if d is None or iv is None: return None
    if not (isinstance(iv, str) and iv.startswith(_IV)):
        raise ValueError('DATE_ADD／DATE_SUB 的第二個參數要寫 INTERVAL n DAY')
    n, unit = iv[len(_IV):].split(':'); n = int(n) * sign
    t, has_t = _parse(d)
    if t is None: return None
    if unit == 'DAY': t += datetime.timedelta(days=n)
    elif unit == 'WEEK': t += datetime.timedelta(weeks=n)
    elif unit in ('MONTH', 'YEAR'):
        m = t.year * 12 + t.month - 1 + (n if unit == 'MONTH' else 12 * n)
        y, mo = divmod(m, 12); mo += 1
        t = t.replace(year=y, month=mo, day=min(t.day, calendar.monthrange(y, mo)[1]))
    else: raise ValueError('INTERVAL 只支援 DAY、WEEK、MONTH、YEAR')
    return _out(t, has_t)

def _datediff(a, b):
    x, _ = _parse(a); y, _ = _parse(b)
    if x is None or y is None: return None
    return (x.date() - y.date()).days

_FMT = {'Y': '%Y', 'y': '%y', 'm': '%m', 'd': '%d', 'M': '%B', 'b': '%b', 'W': '%A', 'a': '%a', 'H': '%H', 'i': '%M', 's': '%S'}
def _date_format(d, f):
    t, _ = _parse(d)
    if t is None or f is None: return None
    out, i = '', 0
    while i < len(f):
        if f[i] == '%' and i + 1 < len(f):
            c = f[i + 1]; i += 2
            if c == '%': out += '%'
            elif c == 'c': out += str(t.month)
            elif c == 'e': out += str(t.day)
            elif c in _FMT: out += t.strftime(_FMT[c])
            else: raise ValueError(f'DATE_FORMAT 的 %{c} 還沒支援')
        else: out += f[i]; i += 1
    return out

def _part(attr):
    def f(d):
        t, _ = _parse(d)
        return None if t is None else getattr(t, attr)
    return f

def _s(v):
    return v if isinstance(v, str) else str(v)

def _concat(*a):
    return None if any(v is None for v in a) else ''.join(_s(v) for v in a)

def _concat_ws(sep, *a):
    return None if sep is None else _s(sep).join(_s(v) for v in a if v is not None)

def _length(v):
    if v is None: return None
    return len(v) if isinstance(v, bytes) else len(_s(v).encode('utf-8'))

def _mysql(con):
    con.create_function('__iv', 2, _iv, deterministic=True)
    con.create_function('DATE_ADD', 2, lambda d, iv: _shift(d, iv, 1), deterministic=True)
    con.create_function('DATE_SUB', 2, lambda d, iv: _shift(d, iv, -1), deterministic=True)
    con.create_function('DATEDIFF', 2, _datediff, deterministic=True)
    con.create_function('DATE_FORMAT', 2, _date_format, deterministic=True)
    for name, attr in (('YEAR', 'year'), ('MONTH', 'month'), ('DAY', 'day')):
        con.create_function(name, 1, _part(attr), deterministic=True)
    con.create_function('LEFT', 2, lambda s, n: None if s is None or n is None else _s(s)[:max(int(n), 0)], deterministic=True)
    con.create_function('RIGHT', 2, lambda s, n: None if s is None or n is None else (_s(s)[-int(n):] if int(n) > 0 else ''), deterministic=True)
    con.create_function('CHAR_LENGTH', 1, lambda s: None if s is None else len(_s(s)), deterministic=True)
    con.create_function('LENGTH', 1, _length, deterministic=True)
    con.create_function('CONCAT', -1, _concat, deterministic=True)
    con.create_function('CONCAT_WS', -1, _concat_ws, deterministic=True)

def _rewrite(sql):
    """MySQL 的 INTERVAL n DAY 轉成 __iv(n, 'DAY') 交給 DATE_ADD／DATE_SUB；不支援的寫法直接報錯，避免結果和 MySQL 不同卻沒發現"""
    code = re.sub(r'--[^\n]*', '', sql)
    if re.search(r'[+-]\s*INTERVAL\b', code, re.I): raise ValueError('請用 DATE_ADD／DATE_SUB，不支援「日期 + INTERVAL」寫法')
    bad = [d for d in re.findall(r"'(\d{4}-\d{1,2}-\d{1,2})", code) if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', d)]
    if bad: raise ValueError(f'日期字串要補零寫成 YYYY-MM-DD：{bad}')
    return re.sub(r'\bINTERVAL\s+(-?\w+(?:\.\w+)?)\s+(DAY|WEEK|MONTH|YEAR)\b', r"__iv(\1, '\2')", sql, flags=re.I)

def run_sql(script):
    con = sqlite3.connect(':memory:'); _mysql(con)
    out, buf = None, ''
    for line in _rewrite(script).splitlines(keepends=True):
        buf += line
        if sqlite3.complete_statement(buf):
            cur = con.execute(buf); buf = ''
            if cur.description:
                rows = cur.fetchall()
                out = '\n'.join([' | '.join(d[0] for d in cur.description)] + [' | '.join('NULL' if v is None else str(v) for v in r) for r in rows])
    if buf.strip(): raise ValueError('最後一段 SQL 沒有分號結尾：' + buf.strip()[:60])
    con.close()
    return out

# 題目程式碼欄的小資料表（「-- X 表」＋欄名列＋資料列，後面接查詢）→ (建表敘述, 查詢)；check_sql.py、check_sqlvar.py 共用
def table_question(code):
    lines = code.split('\n'); setup, query, i = '', [], 0
    while i < len(lines):
        m = re.match(r'--\s*(\w+)\s*表\s*$', lines[i])
        if m:
            cols = [c.strip() for c in lines[i + 1][2:].split('|')]; rows = []; i += 2
            # 只有一欄的表格沒有「|」：資料列一直到下一個「-- X 表」或查詢為止
            one = len(cols) == 1
            while i < len(lines) and lines[i].startswith('--') and ('|' in lines[i] or (one and not re.match(r'--\s*\w+\s*表\s*$', lines[i]))):
                rows.append([v.strip() for v in lines[i][2:].split('|')]); i += 1
            # 寫 NULL 的格子當成 SQL 的 NULL（不是字串 'NULL'），也不影響這欄是不是整數欄
            isint = [all(r[j] == 'NULL' or re.fullmatch(r'-?\d+', r[j]) for r in rows) for j in range(len(cols))]
            lit = lambda v, j: 'NULL' if v == 'NULL' else v if isint[j] else "'" + v.replace("'", "''") + "'"
            setup += f'CREATE TABLE {m.group(1)} (' + ', '.join(f'{c} {"INT" if isint[j] else "TEXT"}' for j, c in enumerate(cols)) + ');\n'
            setup += f'INSERT INTO {m.group(1)} VALUES ' + ', '.join('(' + ', '.join(lit(v, j) for j, v in enumerate(r)) + ')' for r in rows) + ';\n'
            continue
        if not lines[i].startswith('--'): query.append(lines[i])
        i += 1
    return setup, '\n'.join(query)

# 自我測試：每一列是 MySQL 8.0 實際會回傳的結果（check_sql.py 每次都跑）
SELFTEST = [
    ("SELECT DATEDIFF('2015-01-02', '2015-01-01');", '1'),
    ("SELECT DATEDIFF('2015-01-01', '2015-01-02');", '-1'),
    ("SELECT DATEDIFF('2026-03-01', '2026-02-27');", '2'),
    ("SELECT DATEDIFF('2019-07-28 00:00:01', '2019-07-27 23:59:59');", '1'),
    ("SELECT DATEDIFF('2019-07-27', NULL);", 'NULL'),
    ("SELECT DATE_SUB('2019-07-27', INTERVAL 29 DAY);", '2019-06-28'),
    ("SELECT DATE_ADD('2015-01-31', INTERVAL 1 DAY);", '2015-02-01'),
    ("SELECT DATE_ADD('2026-01-31', INTERVAL 1 MONTH);", '2026-02-28'),
    ("SELECT DATE_ADD('2024-02-29', INTERVAL 1 YEAR);", '2025-02-28'),
    ("SELECT DATE_ADD('2026-12-30', INTERVAL -1 WEEK);", '2026-12-23'),
    ("SELECT DATE_ADD('2019-07-27 10:00:00', INTERVAL 1 DAY);", '2019-07-28 10:00:00'),
    ("SELECT DATE_FORMAT('2018-12-18', '%Y-%m');", '2018-12'),
    ("SELECT DATE_FORMAT('2019-01-07', '%y/%c/%e %M %b %W %a');", '19/1/7 January Jan Monday Mon'),
    ("SELECT DATE_FORMAT('2018-12-18 09:05:30', '%H:%i:%s %%');", '09:05:30 %'),
    ("SELECT YEAR('2019-07-27'), MONTH('2019-07-27'), DAY('2019-07-27');", '2019 | 7 | 27'),
    ("SELECT LEFT('aLice', 1), RIGHT('aLice', 3), SUBSTRING('aLice', 2);", 'a | ice | Lice'),
    ("SELECT CONCAT(UPPER(LEFT('aLice', 1)), LOWER(SUBSTRING('aLice', 2)));", 'Alice'),
    ("SELECT CONCAT('Ben', ' ', NULL);", 'NULL'),
    ("SELECT CONCAT('id-', 7);", 'id-7'),
    ("SELECT CONCAT_WS(' ', 'Ben', NULL, 'Wu');", 'Ben Wu'),
    ("SELECT LENGTH('小鴨'), CHAR_LENGTH('小鴨'), LENGTH('duck');", '6 | 2 | 4'),
]
def selftest():
    err = []
    for q, want in SELFTEST:
        got = run_sql(q).split('\n')[1]
        if got != want: err.append(f'{q} → {got!r}，MySQL 是 {want!r}')
    for q in ("SELECT '2019-07-27' + INTERVAL 1 DAY;", "SELECT DATEDIFF('2019-7-5', '2019-07-01');"):
        try: run_sql(q); err.append(f'{q} 應該被擋下')
        except ValueError: pass
    return err
