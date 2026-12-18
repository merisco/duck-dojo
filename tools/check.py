#!/usr/bin/env python3
"""推送前的完整檢查：python3 tools/check.py（全部通過才可以 push）"""
import subprocess, sys, re, pathlib, json
root = pathlib.Path(__file__).resolve().parent.parent
def run(cmd, **kw):
    print('$', ' '.join(cmd)); r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, **kw)
    print(r.stdout[-1500:], r.stderr[-1500:]);
    if r.returncode: print('❌ 失敗'); sys.exit(1)
run(['python3', 'tools/validate.py'])
run(['python3', 'tools/build.py'])
run(['python3', 'tools/check_ord.py'])
run(['python3', 'tools/check_sql.py'])
run(['python3', 'tools/check_sqlvar.py'])
run(['python3', 'tools/check_rec.py'])
run(['python3', 'tools/check_rec_algo.py'])
run(['python3', 'tools/check_xl.py'])
run(['python3', 'tools/check_fade.py'])
run(['python3', 'tools/check_var.py'])
run(['python3', 'tools/check_cx.py'])
run(['python3', 'tools/check_tpl.py'])
json.loads((root/'guide.json').read_text())
h = (root/'dist/web.html').read_text()
s = re.findall(r'<script>\n\{([\s\S]*?)</script>', h)[-1]
pathlib.Path('/tmp/_duck_page.js').write_text('{' + s)
run(['node', '--check', '/tmp/_duck_page.js'])
run(['node', '-e', "new Function('module','return (async()=>{'+require('fs').readFileSync('core.js','utf8')+'})()')({exports:{}})"])
run(['node', 'tools/mock_scriptable.js'])
# 文字對比：答對／答錯回饋與黃色小標在淺色、深色模式都要至少 4.5（WCAG AA）；
# okd／nod／yd 是陰影和框線用的顏色，當文字會太淡或太暗，要用 okt／not／yt
def _contrast():
    src = (root/'src/web.html').read_text(); css = src[src.index('<style>'):src.index('</style>')]
    def var(n, dark):
        v = re.search(r'--%s:(light-dark\((#\w{6}),(#\w{6})\)|#\w{6})' % n, css)
        v = (v.group(3) if dark else v.group(2)) if v.group(2) else v.group(1)
        return [int(v[i:i+2], 16) for i in (1, 3, 5)]
    lum = lambda c: sum(w * (x / 255 / 12.92 if x / 255 <= .04045 else ((x / 255 + .055) / 1.055) ** 2.4) for w, x in zip((.2126, .7152, .0722), c))
    bad = [f'color:var(--{n}) 不能當文字顏色，請改用 --{t}' for n, t in (('okd', 'okt'), ('nod', 'not'), ('yd', 'yt')) if re.search(r'(?<![-\w])color:var\(--%s\)' % n, src)]
    low = 99
    for dark in (False, True):
        bg = var('bg', dark)
        mix = lambda n, p: [a * p + b * (1 - p) for a, b in zip(var(n, dark), bg)]
        for t, name, b in (('okt', '答對回饋', mix('ok', .16)), ('not', '答錯回饋', mix('no', .14)), ('okt', '頁面底色', bg), ('yt', '頁面底色', bg), ('yt', '卡片底色', var('card', dark))):
            x, y = sorted((lum(var(t, dark)), lum(b))); r = (y + .05) / (x + .05); low = min(low, r)
            if r < 4.5: bad.append(f'{"深色" if dark else "淺色"}模式 --{t} 在{name}上對比只有 {r:.2f}（至少 4.5）')
    if bad: print('❌ 文字對比不足：\n  ' + '\n  '.join(bad)); sys.exit(1)
    print(f'文字對比：回饋與小標在淺色／深色模式最低 {low:.2f}（要求 4.5）')
_contrast()
# 題目 ID（由單元｜題目｜程式碼｜語言算出）改了，使用者那題的複習進度就會失效：
# 上一版（origin/main）的每個 ID 現在都要還在，或寫進 src/web.html 的 MOVED（舊 ID → 新 ID）
def _hid(s):
    x = 5381
    for c in s: x = ((x * 33) & 0xffffffff) ^ ord(c)
    d, o = '0123456789abcdefghijklmnopqrstuvwxyz', ''
    while True:
        o = d[x % 36] + o; x //= 36
        if not x: break
    return 'h' + o
_qid = lambda q: _hid(q[0] + '|' + q[2] + '|' + q[3] + ('|' + q[6] if q[6] else ''))
_ids = {_qid(q) for q in json.loads((root/'questions.json').read_text())}
_mv = re.search(r'const MOVED=\{([^}]*)\}', (root/'src/web.html').read_text())
MOVED = dict(re.findall(r"(\w+):'(\w+)'", _mv.group(1))) if _mv else {}
_bad = [f'{a} → {b}' for a, b in MOVED.items() if b not in _ids or a in _ids]
if _bad: print('❌ MOVED 的新 ID 要是現有題目、舊 ID 不能還是現有題目：', _bad); sys.exit(1)
_prev = subprocess.run(['git', 'show', 'origin/main:questions.json'], cwd=root, capture_output=True, text=True)
if _prev.returncode == 0:
    _lost = [q[0] + '：' + q[2] for q in json.loads(_prev.stdout) if _qid(q) not in _ids and _qid(q) not in MOVED]
    if _lost: print('❌ 這些題目的 ID 變了（改到題目文字或程式碼），使用者的複習進度會不見；請在 src/web.html 的 MOVED 加「舊 ID → 新 ID」：\n  ' + '\n  '.join(_lost)); sys.exit(1)
    print(f'題目 ID：上一版的題目都還在，MOVED 搬移 {len(MOVED)} 題')
else:
    print('⚠️ 讀不到 origin/main 的 questions.json，略過題目 ID 檢查')
# 瀏覽器實測（有 Chrome + Playwright 才跑）：上一堂完整的課、打開教學與詳解，不能有任何 JS 錯誤
import shutil
chrome = shutil.which('google-chrome') or shutil.which('chromium') or shutil.which('chromium-browser')
try:
    import playwright  # noqa
    ok = True
except Exception:
    ok = False
if chrome and ok:
    run(['python3', 'tools/smoke.py', chrome, str(root/'dist/web.html')])
else:
    print('⚠️ 沒有 Chrome/Playwright，略過瀏覽器實測')
print('✅ 全部檢查通過')
