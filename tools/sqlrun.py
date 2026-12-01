"""用 SQLite 執行一段 SQL（可以有多個敘述），回傳最後一個有結果的查詢，格式：第一行欄名，之後每列用 " | " 分隔，NULL 顯示成 NULL（和 MySQL 一樣）。
check_sql.py 與 check_ord.py 共用。"""
import sqlite3

def run_sql(script):
    con = sqlite3.connect(':memory:')
    out, buf = None, ''
    for line in script.splitlines(keepends=True):
        buf += line
        if sqlite3.complete_statement(buf):
            cur = con.execute(buf); buf = ''
            if cur.description:
                rows = cur.fetchall()
                out = '\n'.join([' | '.join(d[0] for d in cur.description)] + [' | '.join('NULL' if v is None else str(v) for v in r) for r in rows])
    if buf.strip(): raise ValueError('最後一段 SQL 沒有分號結尾：' + buf.strip()[:60])
    con.close()
    return out
