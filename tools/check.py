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
json.loads((root/'guide.json').read_text())
h = (root/'dist/web.html').read_text()
s = re.findall(r'<script>\n\{([\s\S]*?)</script>', h)[-1]
pathlib.Path('/tmp/_duck_page.js').write_text('{' + s)
run(['node', '--check', '/tmp/_duck_page.js'])
run(['node', '-e', "new Function('module','return (async()=>{'+require('fs').readFileSync('core.js','utf8')+'})()')({exports:{}})"])
run(['node', 'tools/mock_scriptable.js'])
# 瀏覽器實測（有 Chrome + Playwright 才跑）：上一堂完整的課、打開教學與詳解，不能有任何 JS 錯誤
smoke = r'''
import asyncio, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=sys.argv[1])
        pg = await b.new_page(viewport={'width': 375, 'height': 760})
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file://' + sys.argv[2]); await pg.wait_for_timeout(600)
        await pg.click('#go'); await pg.wait_for_timeout(300)
        if await pg.query_selector('#gS.on'): await pg.click('#gStart'); await pg.wait_for_timeout(200)
        known = {}
        for k in range(150):
            if await pg.evaluate("document.querySelector('#check').textContent") == '完成': break
            q = await pg.evaluate("document.querySelector('#lbody .q').textContent")
            sel = '.opt[data-o="%s"]' % known.get(q, '0')
            for _ in range(3):
                await pg.click(sel, timeout=5000); await pg.wait_for_timeout(80)
                if not await pg.evaluate("document.querySelector('#check').disabled"): break
            else:
                errs.append('option click did not register: ' + q); break
            await pg.click('#check', timeout=5000); await pg.wait_for_timeout(80)
            known[q] = await pg.evaluate("document.querySelector('#lbody .opt.right').dataset.o")
            if k == 0: await pg.click('#why', timeout=5000); await pg.wait_for_timeout(150); await pg.click('#gBack', timeout=5000); await pg.wait_for_timeout(100)
            await pg.click('#check', timeout=5000); await pg.wait_for_timeout(80)
        else: errs.append('lesson did not finish')
        if errs:
            await pg.screenshot(path='/tmp/_duck_fail.png'); print('FAIL:', errs); sys.exit(1)
        await pg.click('#check'); await pg.wait_for_timeout(200)
        for lang in ('py', 'cpp'):
            await pg.click('#langB'); await pg.click(f'[data-lang={lang}]'); await pg.wait_for_timeout(100)
        await b.close()
        if errs: print('JS errors:', errs); sys.exit(1)
        print('browser smoke OK')
asyncio.run(main())
'''
import shutil
chrome = shutil.which('google-chrome') or shutil.which('chromium') or shutil.which('chromium-browser')
try:
    import playwright  # noqa
    ok = True
except Exception:
    ok = False
if chrome and ok:
    pathlib.Path('/tmp/_duck_smoke.py').write_text(smoke)
    run(['python3', '/tmp/_duck_smoke.py', chrome, str(root/'dist/web.html')])
else:
    print('⚠️ 沒有 Chrome/Playwright，略過瀏覽器實測')
print('✅ 全部檢查通過')
