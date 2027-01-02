#!/usr/bin/env python3
"""瀏覽器實測（check.py 會呼叫）：python3 tools/smoke.py <chrome 路徑> <dist/web.html> [情境名稱…]

- 每個情境是一個 async 函式 (b, pg, errs)，各自用一個全新的頁面（進度 localStorage 互不相通），所以可以同時跑；
  情境不能依賴別的情境留下的進度，需要的進度在一開始自己寫進 localStorage
- 發現問題就 errs.append(說明)；後面的步驟沒辦法繼續時寫 `if errs: raise Stop`。失敗時截圖存在 /tmp/_duck_fail_情境.png
- 新增情境：寫好函式後加進最下面的 GROUPS。只想跑其中幾個時，把名稱接在後面（推送前仍要全部跑）
"""
import asyncio, sys, time
from playwright.async_api import async_playwright
PAGES = 4   # 同時開幾個頁面
class Stop(Exception): pass
import re as _re, json as _js, pathlib as _pl
# 頁面的 const／let 在區塊裡拿不到：課程順序、關卡名稱、REC 從原始碼讀出來傳進去
sys.argv[2] = str(_pl.Path(sys.argv[2]).resolve())   # README 教的是相對路徑 dist/web.html，file:// 網址要絕對路徑
_src = _pl.Path(sys.argv[2]).read_text()
_U = dict(_re.findall(r"\['(\w+)','([^']+)'\]", _src[_src.index('const U=['):_src.index('const UN=')]))
_order = [k for sec in _re.findall(r"\[\'[^']+\',\[([^\]]+)\]\]", _re.search(r"algo:\{name:'[^']+',sec:(.*)\}", _src).group(1)) for k in _re.findall(r"'(\w+)'", sec)]
_rec = [_js.loads(m.group(1)) for m in _re.finditer(r'^(\[".*\])(,|\];)$', _src[_src.index('const REC=['):_src.index('const PB=[')], _re.M)]

def make_lesson(pg, errs, rec_seen):
    """rec_seen：上課時出現過的辨識模式題 (關卡, 題目, 選項)"""
    async def lesson(tag, why):
        """走完一堂課：選擇／填空／是非點選項；排程式碼題第一次故意排錯（走答錯流程），重出時排對。"""
        known = {}; seen_ord = 0; done_fill = [0]
        for k in range(150):
            if await pg.evaluate("document.querySelector('#check').textContent") == '完成': return seen_ord
            q = await pg.evaluate("document.querySelector('#lbody .q').textContent")
            if any(k in q for k in ('Two Sum', 'Move Zeroes', 'Valid Parentheses', 'Container With Most Water', '3Sum', '打家劫舍', '第二高的薪水', '超過 5 名學生的課', '查找重複的電子郵箱', '計算特殊獎金', '組合兩個表', '超過經理收入的員工', '從不訂購的客戶', '分數排名', '部門工資最高的員工', '上升的溫度', '修復表中的名字', '滑動窗口最大值', '分割等和子集', '零錢兌換 II', '優美的排列', '兩個陣列最小的異或值之和')) and not await pg.query_selector('#lbody .recd'):
                errs.append('提到 LeetCode 題名的題目沒有題目背景: ' + q); return seen_ord
            if await pg.evaluate("document.querySelector('#lbody .kind').textContent") == '辨識模式' and not await pg.query_selector('#lbody .recd'):
                errs.append('辨識模式題沒有題目說明: ' + q); return seen_ord
            if await pg.evaluate("document.querySelector('#lbody .kind').textContent") == '辨識模式':
                rec_seen.append((tag, q, await pg.evaluate("[...document.querySelectorAll('#lbody .opt')].map(b=>b.textContent.trim())")))
            if await pg.query_selector('#lbody #ordB'):
                seen_ord += 1
                hint = await pg.evaluate("document.querySelector('#lbody .ordhint').textContent")
                if tag.startswith('sql') and '書寫順序' not in hint: errs.append('SQL 排程式碼題應提示「書寫順序」: ' + hint)
                if not tag.startswith('sql') and '執行順序' not in hint: errs.append('程式排程式碼題應提示「執行順序」: ' + hint)
                n = await pg.evaluate("document.querySelectorAll('#lbody #ordB .ln').length")
                shown = await pg.evaluate("[...document.querySelectorAll('#lbody #ordB .ln')].map(b=>b.dataset.l)")
                order = [str(i) for i in range(n)] if q in known else shown
                await pg.click('#lbody #ordB .ln[data-l="%s"]' % order[0]); await pg.wait_for_timeout(60)
                await pg.click('#lbody #ordA .ln[data-l="%s"]' % order[0]); await pg.wait_for_timeout(60)  # 拿回來
                if await pg.query_selector('#lbody #ordA .ln[data-in]'): errs.append('ord undo failed: ' + q); return seen_ord
                for v in order:
                    await pg.click('#lbody #ordB .ln[data-l="%s"]:not(.used)' % v, timeout=5000); await pg.wait_for_timeout(50)
                if await pg.evaluate("document.querySelector('#check').disabled"): errs.append('ord check disabled: ' + q); return seen_ord
                await pg.click('#check', timeout=5000); await pg.wait_for_timeout(80)
                ok = await pg.evaluate("document.querySelector('#lfoot').classList.contains('ok')")
                if (q in known) != ok: errs.append('ord judged wrongly: ' + q); return seen_ord
                known[q] = 'ord'
            else:
                kind = await pg.evaluate("document.querySelector('#lbody .kind').textContent")
                fill_wrong = kind.startswith('填空題') and q not in known and not done_fill[0]
                sel = '#lbody .opt[data-o="%s"]' % ('1' if fill_wrong else known.get(q, '0'))
                for _ in range(3):
                    await pg.click(sel, timeout=5000); await pg.wait_for_timeout(80)
                    if not await pg.evaluate("document.querySelector('#check').disabled"): break
                else:
                    errs.append('option click did not register: ' + q); return seen_ord
                await pg.click('#check', timeout=5000); await pg.wait_for_timeout(80)
                known[q] = await pg.evaluate("document.querySelector('#lbody .opt.right').dataset.o")
                if fill_wrong:
                    # 填空答錯：詳解要把你的答案代進程式碼（紅色標記）並附上「為什麼？」
                    done_fill[0] = 1
                    await pg.click('#why', timeout=5000); await pg.wait_for_timeout(150)
                    if not await pg.query_selector('#gB .cmp .yo pre mark.bad') or not await pg.query_selector('#gB .talk'):
                        errs.append('填空答錯的詳解缺少代入程式碼或為什麼: ' + q); return seen_ord
                    await pg.click('#gBack', timeout=5000); await pg.wait_for_timeout(100)
            if k == 0 or (why and q.startswith('排出') and known.get(q) == 'ord' and why.pop()):
                await pg.click('#why', timeout=5000); await pg.wait_for_timeout(150); await pg.click('#gBack', timeout=5000); await pg.wait_for_timeout(100)
            await pg.click('#check', timeout=5000); await pg.wait_for_timeout(80)
        errs.append(tag + ': lesson did not finish'); return seen_ord
    return lesson

async def rec_course(pg, errs, rec_seen, _c, _pre):   # 上完該課程的課之後才呼叫，rec_seen 要有東西
    # SQL／Excel 的辨識模式（2026-12-13 起）：上課時要真的出現，題目用「哪一關學的方法」，選項全是該課程的關卡名稱；
    # 再對每一列 REC 直接抽 20 次 recQ：正解是自己的關卡、3 個錯誤選項不重複、都在同一門課、不含第 5 欄「其實也解得出來」的關卡
    _names_c = {v for k, v in _U.items() if k.startswith(_pre)}
    _seen_c = [r for r in rec_seen if r[0].startswith(_pre)]
    if not _seen_c: errs.append(_c + ' 課程上課時沒有出現辨識模式題')
    for _t, _q, _o in _seen_c:
        if not _q.endswith('最適合用哪一關學的方法？') or len(_o) != 4 or not set(_o) <= _names_c: errs.append('%s 辨識模式題目或選項不對：%s %r' % (_c, _q, _o))
    _rows = [r for r in _rec if r[1].startswith(_pre)]
    _units_c = sorted(k for k in _U if k.startswith(_pre))
    if len({r[1] for r in _rows}) < len(_units_c) - 1: errs.append(_c + ' 辨識模式涵蓋的關卡太少：%r' % sorted({r[1] for r in _rows}))
    bad = await pg.evaluate("""([c, rows, UNm, units]) => { const out = []; setCourse(c);
        const ku = Object.fromEntries(units.map(k => [UNm[k], k]));
        for (const r of rows) for (let t = 0; t < 20; t++) { const q = recQ(r), w = q.o.slice(1).map(n => ku[n]);
          if (q.o[0] !== UNm[r[1]] || q.o.length !== 4 || new Set(q.o).size !== 4 || w.some(k => !k || (r[4] || []).includes(k)) || !q.q.endsWith('最適合用哪一關學的方法？')) { out.push(r[0] + ' → ' + q.o.join('／')); break; } }
        return out; }""", [_c, _rows, _U, _units_c])
    if bad: errs.append(_c + ' 辨識模式選項不對：%r' % bad)

async def home(b, pg, errs):
    """搬移舊題目 ID、首頁「這 7 天」"""
    # 改過程式碼的題目：舊 ID 的複習進度打開後要搬到新 ID（MOVED）
    _mv = __import__('re').search(r"const MOVED=\{([^}]*)\}", (__import__('pathlib').Path(sys.argv[2]).resolve().parent.parent/'src/web.html').read_text())
    _pairs = __import__('re').findall(r"(\w+):'(\w+)'", _mv.group(1)) if _mv else []
    if _pairs:
        (oa, ob), (oc, od) = _pairs[0], _pairs[-1]
        pg3 = await b.new_page(viewport={'width': 375, 'height': 760}); pg3.on('pageerror', lambda e: errs.append(str(e)))
        await pg3.goto('file://' + sys.argv[2]); await pg3.wait_for_timeout(200)
        await pg3.evaluate("""([a, c, d]) => { const s = {days: {'2026-01-01': 1}, crowns: {cx: 1}, xp: 50,
            srs: {[a]: {stage: 3, due: '2030-01-01'}, [c]: {stage: 1, due: '2030-01-01'}, [d]: {stage: 4, due: '2031-01-01'}},
            seen: {[a]: 5}, wrong: {[a]: 2}}; localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }""", [oa, oc, od])
        await pg3.reload(); await pg3.wait_for_timeout(400)
        st3 = await pg3.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
        if oa in st3['srs'] or (st3['srs'].get(ob) or {}).get('stage') != 3 or st3['seen'].get(ob) != 5 or st3['wrong'].get(ob) != 2:
            errs.append(f'舊 ID 的進度沒有搬到新 ID：{st3["srs"]} {st3["seen"]} {st3["wrong"]}')
        if (st3['srs'].get(od) or {}).get('stage') != 4 or oc in st3['srs']:
            errs.append('新 ID 已有紀錄時應保留新的、刪掉舊的')
        await pg3.close()
        print(f'MOVED 搬移實測 OK（{len(_pairs)} 組）')
    # 首頁「這 7 天」：最近 7 天經驗值加總（不算 7 天前）＋最常錯的關卡（S.wrong 加總最多），「練這關」打開該關
    import json as _j, datetime as _dt, pathlib as _pl
    def _h(x0):
        x = 5381
        for c in x0: x = ((x * 33) & 0xffffffff) ^ ord(c)
        d, o = '0123456789abcdefghijklmnopqrstuvwxyz', ''
        while True:
            o = d[x % 36] + o; x //= 36
            if not x: break
        return 'h' + o
    _Q = _j.loads((_pl.Path(sys.argv[2]).resolve().parent.parent/'questions.json').read_text())
    _qi = lambda q: _h(q[0] + '|' + q[2] + '|' + q[3] + ('|' + q[6] if q[6] else ''))
    _w = [_qi(q) for q in _Q if q[0] == 'win' and q[6] in ('', 'cpp')][:2]; _hs = [_qi(q) for q in _Q if q[0] == 'hash' and q[6] in ('', 'cpp')][:2]
    _t = _dt.date.today(); _xd = {str(_t - _dt.timedelta(days=i)): v for i, v in [(0, 30), (3, 12), (6, 5), (7, 99)]}
    pg4 = await b.new_page(viewport={'width': 375, 'height': 760}); pg4.on('pageerror', lambda e: errs.append(str(e)))
    await pg4.goto('file://' + sys.argv[2]); await pg4.wait_for_timeout(200)
    if '答錯的題目會記在這裡' not in await pg4.evaluate("document.getElementById('wk').innerText"): errs.append('新使用者的「這 7 天」應顯示說明文字')
    await pg4.evaluate("""([xd, w]) => localStorage.setItem('duck-dojo-v1', JSON.stringify({xp: 146, xpDay: xd, days: {[Object.keys(xd)[0]]: 1},
        crowns: {cx: 1, hash: 1, two: 1, win: 1}, wrong: w}))""", [_xd, {_w[0]: 2, _w[1]: 1, _hs[0]: 2, _hs[1]: 0}])
    await pg4.reload(); await pg4.wait_for_timeout(400)
    _wk = await pg4.evaluate("document.getElementById('wk').innerText")
    if '+47 經驗值' not in _wk or '滑動窗口' not in _wk or '2 題還沒答對回來' not in _wk: errs.append('「這 7 天」內容不對：' + _wk.replace('\n', ' | '))
    if await pg4.evaluate("document.querySelectorAll('#wk .wkb > div').length") != 7: errs.append('「這 7 天」應有 7 根長條')
    await pg4.click('#wk [data-u="win"]'); await pg4.wait_for_timeout(200)
    if not await pg4.query_selector('#uS.on [data-start="win"]'): errs.append('「練這關」沒有打開滑動窗口關卡')
    await pg4.click('#uS', position={'x': 10, 'y': 10}); await pg4.wait_for_timeout(150)
    # 「只練錯的 N 題」：只出 S.wrong > 0 的題（錯 0 次的不算），錯越多次越先出；按鈕要整顆在畫面寬度內
    _wb = await pg4.evaluate("(()=>{const b=document.getElementById('wrongGo');if(!b)return null;const r=b.getBoundingClientRect();return [b.textContent,r.left,r.right]})()")
    if not _wb or _wb[0] != '只練錯的 3 題' or _wb[1] < 0 or _wb[2] > 375: errs.append('「只練錯的題」按鈕不對：%r' % (_wb,))
    else:
        _ids = await pg4.evaluate("wrongList().slice(0,6).map(q=>q.id)")
        await pg4.click('#wrongGo'); await pg4.wait_for_timeout(300)
        if not await pg4.query_selector('#lesson.on'): errs.append('「只練錯的題」沒有開始上課')
        if sorted(_ids) != sorted([_w[0], _w[1], _hs[0]]) or _ids[-1] != _w[1]: errs.append('「只練錯的題」出的題目不對：%r' % _ids)
        await make_lesson(pg4, errs, [])('wrong', [])
        _end = await pg4.evaluate("document.getElementById('lbody').innerText")
        if '錯誤紀錄' not in _end and '都答對回來了' not in _end: errs.append('「只練錯的題」結束畫面沒有說明：' + _end.replace('\n', ' | '))
        _sw = await pg4.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1')).wrong")
        if sum(_sw.values()) >= 5: errs.append('「只練錯的題」答對後錯誤紀錄沒有減少：%r' % _sw)
        await pg4.click('#check'); await pg4.wait_for_timeout(200)
        if await pg4.query_selector('#lesson.on'): errs.append('「只練錯的題」按完成沒有回到首頁')
    await pg4.close()
    print('首頁「這 7 天」實測 OK')

async def algo1(b, pg, errs):
    """新使用者第一堂課 → 前綴和 → 單調佇列、交錯練習與辨識模式選項"""
    await pg.goto('file://' + sys.argv[2]); await pg.wait_for_timeout(600)
    rec_seen = []; lesson = make_lesson(pg, errs, rec_seen)
    # 首頁沒有「開始」大按鈕了：點閃爍的目前關卡 → 開始上課；新使用者的目前關卡是第一關
    if await pg.evaluate("document.querySelector('.nb.cur').dataset.u") != 'cx': errs.append('new user current unit should be cx')
    await pg.click('.nb.cur'); await pg.wait_for_timeout(150); await pg.click('[data-start="cx"]'); await pg.wait_for_timeout(300)
    if await pg.query_selector('#gS.on'): await pg.click('#gStart'); await pg.wait_for_timeout(200)
    await lesson('first', [])
    if errs: raise Stop
    await pg.click('#check'); await pg.wait_for_timeout(200)
    # 上完第一關的 1 堂課後，「開始」要移到下一個還沒上過的關卡（雜湊表）；時間複雜度的路線不能有空的填空／排程式碼步驟
    cur = await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u")
    # 回到首頁時要自動捲到目前關卡（在畫面內）
    await pg.wait_for_timeout(200)
    vis = await pg.evaluate("(()=>{const r=document.querySelector('.nb.cur').getBoundingClientRect();return r.top>0&&r.bottom<innerHeight})()")
    if not vis: errs.append('current unit not scrolled into view')
    if cur != 'hash': errs.append('current unit should move to hash, got %r' % cur)
    await pg.click('[data-u="cx"]'); await pg.wait_for_timeout(150)
    cxroad = await pg.evaluate("[...document.querySelectorAll('#uP .road li')].map(l=>l.innerText)")
    if len(cxroad) != 2 or any('還沒有' in t or '準備中' in t for t in cxroad): errs.append('cx road wrong: %r' % cxroad)
    await pg.click('#uS', position={'x': 10, 'y': 10}); await pg.wait_for_timeout(100)
    if errs: raise Stop
    # 前綴和關卡（原本是「準備中」）：上完滑動窗口的使用者，目前關卡要變成前綴和；第一次點先看教學（模板、進階的前綴和＋雜湊表、LeetCode 560 範例），再走完一堂含排程式碼題的課
    await pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('duck-dojo-v1') || '{}'); s.crowns = s.crowns || {};
        for (const k of ['cx','hash','two','win']) s.crowns[k] = Math.max(1, s.crowns[k] || 0); s.lang = 'cpp';
        localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }""")
    await pg.reload(); await pg.wait_for_timeout(500)
    if await pg.query_selector('#uS.on'): await pg.click('#repX'); await pg.wait_for_timeout(100)
    if await pg.query_selector('[data-soon="prefix"]'): errs.append('prefix should no longer be 準備中')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'prefix': errs.append('current unit after win should be prefix')
    if not await pg.query_selector('[data-u="stack"].lock'): errs.append('stack should wait for prefix (no crowns yet)')
    await pg.click('[data-u="prefix"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="prefix"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('prefix guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'pre[r + 1] - pre[l]' not in gt or '前綴和＋雜湊表' not in gt or 'cnt[0] = 1' not in gt or '560' not in gt: errs.append('prefix guide missing template, tpl2 or demo')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    n = await lesson('prefix', [1])
    if not n: errs.append('prefix: lesson had no ord question')
    if errs: raise Stop
    await pg.click('#check'); await pg.wait_for_timeout(200)
    if await pg.query_selector('[data-u="stack"].lock'): errs.append('stack should unlock after a prefix lesson')
    # 單調佇列關卡（原本是「準備中」）：上完堆疊的使用者（Python），目前關卡要變成單調佇列、二分搜尋要等它；第一次點先看教學（模板、239 範例），再走完一堂含排程式碼題的課，上完後二分搜尋解鎖
    await pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('duck-dojo-v1') || '{}'); s.crowns = s.crowns || {};
        for (const k of ['cx','hash','two','win','prefix','stack']) s.crowns[k] = Math.max(1, s.crowns[k] || 0); s.lang = 'py';
        localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }""")
    await pg.reload(); await pg.wait_for_timeout(500)
    if await pg.query_selector('#uS.on'): await pg.click('#repX'); await pg.wait_for_timeout(100)
    if await pg.query_selector('[data-soon="mq"]'): errs.append('mq should no longer be 準備中')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'mq': errs.append('current unit after stack should be mq')
    if not await pg.query_selector('[data-u="bs"].lock'): errs.append('bs should wait for mq (no crowns yet)')
    await pg.click('[data-u="mq"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="mq"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('mq guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'nums[dq[-1]] <= x' not in gt or 'dq.popleft()' not in gt or '239' not in gt or '[3, 3, 5, 5, 6, 7]' not in gt or '[9, 8, 7]' not in gt: errs.append('mq guide missing template or demo (incl. 隊頭滑出窗口的第二組輸入)')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    n = await lesson('mq', [1])
    if not n: errs.append('mq: lesson had no ord question')
    if errs: raise Stop
    await pg.click('#check'); await pg.wait_for_timeout(200)
    if await pg.query_selector('[data-u="bs"].lock'): errs.append('bs should unlock after an mq lesson')
    # 交錯練習：已學過其他關卡時，關卡課固定混入 2 題別關的題目（不在第一題、彼此不相鄰）、2 題辨識模式（至少 1 題考別關）；
    # 只學過一關的人不能混入別關。用 buildLesson 直接抽 30 次檢查組成
    bad = await pg.evaluate("""() => { const out = [];
        for (let t = 0; t < 30; t++) { const qs = buildLesson('mq');
          const oi = qs.map((q, i) => (!q.rec && q[0] !== 'mq') ? i : -1).filter(i => i >= 0);
          const rc = qs.filter(q => q.rec), seen = new Set(qs.map(q => q.id));
          if (oi.length !== 2 || oi[0] === 0 || oi[1] - oi[0] < 2 || rc.length !== 2 || !rc.some(q => q.u !== 'mq') || !rc.some(q => q.u === 'mq')
              || qs.length !== 8 || seen.size !== qs.length || qs.some(q => !q.rec && !(q[0] === 'mq' || openU(q[0]))))
            out.push(qs.map(q => q.rec ? 'rec:' + q.u : q[0]).join(',')); }
        return out; }""")
    _keep = await pg.evaluate("localStorage.getItem('duck-dojo-v1')")
    await pg.evaluate("() => { const s = JSON.parse(localStorage.getItem('duck-dojo-v1')); s.crowns = {cx: 1}; s.srs = {}; localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }")
    await pg.reload(); await pg.wait_for_timeout(400)
    bad += await pg.evaluate("""() => { const out = [];
        for (let t = 0; t < 10; t++) { const solo = buildLesson('cx');
          if (solo.some(q => q.rec ? q.u !== 'cx' : q[0] !== 'cx')) out.push('只學過一關卻混入別關：' + solo.map(q => q.rec ? 'rec:' + q.u : q[0]).join(',')); }
        return out; }""")
    await pg.evaluate("(v) => localStorage.setItem('duck-dojo-v1', v)", _keep)
    await pg.reload(); await pg.wait_for_timeout(400)
    if await pg.query_selector('#uS.on'): await pg.click('#repX'); await pg.wait_for_timeout(100)
    if bad: errs.append('交錯練習的課程組成不對: ' + ' | '.join(bad[:3]))
    # 辨識模式的錯誤選項：只學過 3 關（2 關上過課、1 關只看過教學）時，錯誤選項要是已學過的關卡（全部都要用上），
    # 不夠才用課程順序上離正解最近的沒學過關卡補；實際上一堂雙指針的課（buildLesson）抽 30 次，再對已學過關卡的每一列 REC 直接檢查
    await pg.evaluate("() => { const s = JSON.parse(localStorage.getItem('duck-dojo-v1')); s.crowns = {cx: 1, hash: 1}; s.guide = {two: 1}; s.srs = {}; localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }")
    await pg.reload(); await pg.wait_for_timeout(400)
    bad = await pg.evaluate("""([UNm, ORD, RECS]) => { const out = [], learned = ['cx', 'hash', 'two'], ku = Object.fromEntries(ORD.map(k => [UNm[k], k])), UIx = Object.fromEntries(ORD.map((k, i) => [k, i]));
        const chk = (q) => { const r = RECS.find(x => 'r:' + x[0] === q.id), ex = r[4] || [], wrong = q.o.slice(1).map(n => ku[n]);
          if (q.o[0] !== UNm[q.u] || wrong.length !== 3 || new Set(wrong).size !== 3 || wrong.some(u => !u || u === q.u || ex.includes(u))) return '選項不對：' + q.o.join('/');
          const lw = ORD.filter(u => learned.includes(u) && u !== q.u && !ex.includes(u) && avail(u));
          if (lw.some(u => !wrong.includes(u)) && wrong.some(u => !learned.includes(u))) return '沒用上已學過的關卡：' + q.o.join('/');
          const d = u => Math.abs(UIx[u] - UIx[q.u]), un = wrong.filter(u => !learned.includes(u));
          const pool = ORD.filter(u => !learned.includes(u) && u !== q.u && !ex.includes(u) && avail(u)).map(d).sort((a, b) => a - b);
          if (un.length && un.some(u => d(u) > pool[un.length - 1])) return '補的沒學過關卡離正解太遠：' + q.o.join('/') + '（' + q.u + '）';
          return ''; };
        let n = 0;
        for (let t = 0; t < 30; t++) for (const q of buildLesson('two').filter(q => q.rec)) { n++; const m = chk(q); if (m) out.push(m); }
        for (const r of RECS.filter(r => learned.includes(r[1]))) for (let t = 0; t < 10; t++) { n++; const m = chk(recQ(r)); if (m) out.push(m); }
        if (n < 60) out.push('檢查到的辨識模式題太少：' + n);
        return out; }""", [_U, _order, _rec])
    await pg.evaluate("(v) => localStorage.setItem('duck-dojo-v1', v)", _keep)
    await pg.reload(); await pg.wait_for_timeout(400)
    if await pg.query_selector('#uS.on'): await pg.click('#repX'); await pg.wait_for_timeout(100)
    if bad: errs.append('辨識模式錯誤選項沒有優先用已學過的關卡: ' + ' | '.join(sorted(set(bad))[:3]))
    # 辨識模式「滑動窗口最大值」：滑動窗口、堆積其實也解得出來，不能當錯誤選項
    _row = _js.loads(_re.search(r'^\["滑動窗口最大值",.*\],?$', _pl.Path(sys.argv[2]).read_text(), _re.M).group(0).rstrip(','))
    bad = await pg.evaluate("""(r) => { let b = 0;
        for (let t = 0; t < 40; t++) { const q = recQ(r); if (q.o.slice(1).some(o => o === '滑動窗口' || o === '堆積')) b++; } return b; }""", _row)
    if bad: errs.append('辨識模式「滑動窗口最大值」出現了也算對的錯誤選項（滑動窗口／堆積）')

async def algo2(b, pg, errs):
    """二元搜尋樹、挖空練習（三門課）、二分搜尋與圖論"""
    await pg.goto('file://' + sys.argv[2]); await pg.wait_for_timeout(600)
    rec_seen = []; lesson = make_lesson(pg, errs, rec_seen)
    # 二元搜尋樹關卡（原本是「準備中」）：上完二元樹的使用者（C++），目前關卡要變成二元搜尋樹、字典樹要等它；第一次點先看教學（找值／插入模板、上下界驗證、98 範例），再走完一堂含排程式碼題的課，上完後字典樹解鎖
    await pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('duck-dojo-v1') || '{}'); s.crowns = s.crowns || {};
        for (const k of ['cx','hash','two','win','prefix','stack','mq','bs','ll','tree']) s.crowns[k] = Math.max(1, s.crowns[k] || 0); s.lang = 'cpp';
        localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }""")
    await pg.reload(); await pg.wait_for_timeout(500)
    if await pg.query_selector('#uS.on'): await pg.click('#repX'); await pg.wait_for_timeout(100)
    if await pg.query_selector('[data-soon="bst"]'): errs.append('bst should no longer be 準備中')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'bst': errs.append('current unit after tree should be bst')
    if not await pg.query_selector('[data-u="trie"].lock'): errs.append('trie should wait for bst (no crowns yet)')
    await pg.click('[data-u="bst"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="bst"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('bst guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'node = node->left;' not in gt or 'insert(node->left, x)' not in gt or '帶著上下界' not in gt or 'LONG_MIN, LONG_MAX' not in gt or '98' not in gt or 'true false' not in gt: errs.append('bst guide missing template, tpl2 or demo')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    n = await lesson('bst', [1])
    if not n: errs.append('bst: lesson had no ord question')
    if errs: raise Stop
    await pg.click('#check'); await pg.wait_for_timeout(200)
    if await pg.query_selector('[data-u="trie"].lock'): errs.append('trie should unlock after a bst lesson')
    # 辨識模式「驗證二元搜尋樹」「二元搜尋樹中第 K 小的元素」：一般二元樹（DFS）／堆積其實也解得出來，不能當錯誤選項
    for _nm, _no in (('驗證二元搜尋樹', ['二元樹']), ('二元搜尋樹中第 K 小的元素', ['二元樹', '堆積'])):
        _row = _js.loads(_re.search(r'^\["%s",.*\],?$' % _nm, _pl.Path(sys.argv[2]).read_text(), _re.M).group(0).rstrip(','))
        bad = await pg.evaluate("""([r, no]) => { let b = 0;
            for (let t = 0; t < 40; t++) { const q = recQ(r); if (q.o[0] !== '二元搜尋樹' || q.o.slice(1).some(o => no.includes(o))) b++; } return b; }""", [_row, _no])
        if bad: errs.append('辨識模式「%s」答案不是二元搜尋樹，或出現了也算對的錯誤選項' % _nm)
    # 挖空練習（逐步放手路線第二步）：有 demo.fade 的關卡，C++／Python 都要產生 4 題（第 1 輪 1 空、第 2 輪 3 空依序填），
    # 每題的程式碼剛好一個 ___、還沒輪到的空是 ？？？（依序 0、2、1、0 個），選項 4 個不同；沒有資料的關卡（時間複雜度）路線上不出現這一步
    _fg = _js.loads((_pl.Path(sys.argv[2]).resolve().parent.parent/'guide.json').read_text())
    fade_units = [k for k, v in _fg.items() if (v.get('demo') or {}).get('fade')]
    fade_pairs = [[k, l] for k in fade_units for l in _fg[k]['demo']['fade']]
    if len(fade_units) < 8: errs.append('挖空練習關卡太少: %r' % fade_units)
    # 演算法關卡 C++／Python 都要有；SQL 關卡用 sql（只顯示查詢，不能露出建表的 CREATE／INSERT）
    for k in fade_units:
        want = {'sql'} if k.startswith('sql') else {'xl'} if k.startswith('xl') else {'cpp', 'py'}
        if set(_fg[k]['demo']['fade']) != want: errs.append('%s 挖空練習的語言應該是 %r' % (k, sorted(want)))
    if not any(l == 'sql' for _, l in fade_pairs): errs.append('SQL 課程沒有挖空練習')
    # SQL 10 關都要有挖空練習（2026-12-12 前 5 關、之後補完後 5 關）
    _sql_missing = [k for k in _fg if k.startswith('sql') and k not in fade_units]
    if _sql_missing: errs.append('SQL 關卡缺少挖空練習: %r' % _sql_missing)
    # Excel 8 關都要有挖空練習（2026-12-12 先做「公式基本功」3 關、之後補完後 5 關）
    _xl_missing = [k for k in _fg if k.startswith('xl') and k not in fade_units]
    if _xl_missing: errs.append('Excel 關卡缺少挖空練習: %r' % _xl_missing)
    # 有 demo.fdesc 的關卡，挖空練習的說明卡要用它（不能露出要挖的函數名稱，例如 SUMIF）
    _fd = await pg.evaluate("""(ks) => ks.map(([k, l]) => { const f = fadeOf(k, l), q = buildFade(k, l)[0];
        return [k, !!f && q.d.startsWith(f.d.fdesc), q.o[0], q.d.includes(q.o[0])]; })""",
        [[k, l] for k in fade_units if _fg[k]['demo'].get('fdesc') for l in _fg[k]['demo']['fade']])
    if len(_fd) < 3: errs.append('demo.fdesc 的關卡太少（xlcnt、xldate、xlpvt 應該都有）: %r' % _fd)
    for k, used, ans, leak in _fd:
        if not used: errs.append('%s 挖空練習的說明卡沒有用 demo.fdesc' % k)
        if leak: errs.append('%s 挖空練習的說明卡露出正解「%s」' % (k, ans))
    bad = await pg.evaluate("""(ps) => { const out = [], c0 = ['sql', 'xl'].includes(GL()) ? GL() : 'algo';
        { for (const [k, l] of ps) { const qs = buildFade(k, l);
            if (qs.length !== 4) { out.push(k + l + ' 題數 ' + qs.length); continue; }
            qs.forEach((q, i) => { const n = norm(q);
              if (q.code.split('___').length !== 2) out.push(k + l + i + ' 沒有剛好一個 ___');
              if (q.code.split('？？？').length - 1 !== [0, 2, 1, 0][i]) out.push(k + l + i + ' ？？？ 數量不對');
              if (new Set(n.opts).size !== 4 || n.type !== 'fill' || !n.kind.startsWith('挖空練習')) out.push(k + l + i + ' 選項／題型不對');
              if (/#include|int main|^print\\(/m.test(q.code)) out.push(k + l + i + ' 沒有裁掉 include／main');
              if (l === 'sql' && (/CREATE|INSERT/i.test(q.code) || !/^(--|SELECT|WITH)/.test(q.code))) out.push(k + l + i + ' SQL 沒有裁掉建表敘述：' + q.code.slice(0, 30));
              /* Excel：要看得到整張表格（第一行欄標）；說明卡的計算結果只給格子和值，不能露出完整公式（等於直接給答案） */
              if (l === 'xl' && (!/^\\s*\\|\\s*A/.test(q.code) || / → /.test(n.desc) === false || /=[A-Z]+\\(|=[A-Z]+\\d/.test(n.desc) || n.descT !== '這個公式在算什麼' || /LeetCode/.test(n.desc))) out.push(k + l + i + ' Excel 題目的表格或說明不對：' + n.desc.slice(0, 60)); });
            setCourse(l === 'sql' ? 'sql' : l === 'xl' ? 'xl' : 'algo');
            if (!roadSteps(k).st.some(x => x.fade)) out.push(k + ' 路線沒有挖空練習'); } }
        setCourse('algo');
        if (roadSteps('cx').st.some(x => x.fade)) out.push('cx 不該有挖空練習');
        setCourse(c0);
        return out; }""", fade_pairs)
    if bad: errs.append('挖空練習產生的題目不對: %r' % bad[:6])
    # 填空／是非的選項（題庫與挖空練習）：兩欄排列時，375 寬（作答區 339px）每個按鈕都要一行放得下，放不下的要改成一欄（optOne）；
    # 也確認改成一欄的真的是因為兩欄放不下（不要太早變一欄）
    _fills = [r[4] for r in _js.loads((_pl.Path(sys.argv[2]).resolve().parent.parent/'questions.json').read_text()) if r[1] == 'fill']
    bad = await pg.evaluate("""([us, fills]) => { const sets = fills.slice();
        for (const [k, l] of us) for (const q of buildFade(k, l)) sets.push(norm(q).opts);
        const box = document.createElement('div'); box.style.cssText = 'position:fixed;left:0;top:0;width:339px;visibility:hidden';
        document.body.appendChild(box); const out = []; let ones = 0, need = 0;
        for (const o of sets) {
          const one = optOne(o);
          const g = document.createElement('div'); g.className = 'opts chips' + (one ? ' one' : '');
          for (const x of o) { const bt = document.createElement('button'); bt.className = 'opt'; bt.textContent = String(x); g.appendChild(bt); }
          box.replaceChildren(g);
          const tall = [...box.querySelectorAll('.opt')].some(b => b.offsetHeight > 60);
          if (!one && tall) out.push('兩欄放不下：' + o.join(' ／ '));
          if (one) { ones++; box.firstChild.classList.remove('one');
            if ([...box.querySelectorAll('.opt')].some(b => b.offsetHeight > 60)) need++; } }
        box.remove();
        if (sets.length < 200) out.push('選項組太少 ' + sets.length);
        if (ones && need < ones * 0.6) out.push('改成一欄的 ' + ones + ' 組裡只有 ' + need + ' 組兩欄真的放不下');
        return out; }""", [fade_pairs, _fills])
    if bad: errs.append('填空選項排列不對: %r' % bad[:4])
    # 實際走一次（C++ 雙指針）：第 1 題故意答錯（要重出、詳解要把錯的答案代進程式碼），其他答對；完成後記在 fade、不加皇冠、不進複習排程，回到關卡頁這一步打勾
    before = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    await pg.click('[data-u="two"]'); await pg.wait_for_timeout(150)
    if not await pg.query_selector('#uP [data-fade="two"]'): errs.append('雙指針關卡頁沒有「開始挖空練習」')
    else:
        await pg.click('#uP [data-fade="two"]'); await pg.wait_for_timeout(250)
        asked, wrong_done = 0, False
        for _ in range(12):
            if await pg.evaluate("document.querySelector('#check').textContent") == '完成': break
            if not (await pg.evaluate("document.querySelector('#lbody .kind').textContent")).startswith('挖空練習'): errs.append('挖空練習題型標籤不對'); break
            if not await pg.query_selector('#lbody pre.qc #blank'): errs.append('挖空練習題目沒有空格'); break
            asked += 1
            await pg.click('#lbody .opt[data-o="%s"]' % ('0' if wrong_done else '1')); await pg.wait_for_timeout(60)
            await pg.click('#check'); await pg.wait_for_timeout(80)
            ok = await pg.evaluate("document.querySelector('#lfoot').classList.contains('ok')")
            if not wrong_done:
                if ok: errs.append('挖空練習選錯卻判對'); break
                wrong_done = True
                await pg.click('#why'); await pg.wait_for_timeout(150)
                if not await pg.query_selector('#gB .cmp .yo pre mark.bad') or 'LeetCode 167' not in await pg.text_content('#gB'): errs.append('挖空練習答錯的詳解缺少代入程式碼或題目說明')
                await pg.click('#gBack'); await pg.wait_for_timeout(100)
            elif not ok: errs.append('挖空練習選正解卻判錯'); break
            await pg.click('#check'); await pg.wait_for_timeout(80)
        else: errs.append('挖空練習沒有結束')
        if asked != 5: errs.append('挖空練習應該是 4 題＋答錯重出 1 題，實際 %d 題' % asked)
        await pg.click('#check'); await pg.wait_for_timeout(250)
        st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
        if not (st.get('fade') or {}).get('two:cpp'): errs.append('挖空練習完成沒有存檔')
        if st['crowns'].get('two') != before['crowns'].get('two'): errs.append('挖空練習不該加皇冠')
        if any(k.startswith('f:') for part in ('srs', 'seen', 'wrong') for k in (st.get(part) or {})): errs.append('挖空練習不該進複習排程／錯題統計')
        road = await pg.evaluate("[...document.querySelectorAll('#uS.on #uP .road li')].map(l=>l.className+'|'+l.innerText)")
        if not any(r.startswith('ok|') and '挖空練習' in r and '再練一次' in r for r in road): errs.append('完成後關卡頁的挖空練習沒有打勾: %r' % road)
        if await pg.query_selector('#uS.on'): await pg.click('#uS', position={'x': 10, 'y': 10}); await pg.wait_for_timeout(100)
    # SQL 課程的挖空練習：切到 SQL，第一關「SELECT 與 WHERE」的關卡頁要有這一步；題目只顯示查詢（不含建表），全部答對後存在 fade['sqlsel:sql']、路線打勾
    await pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('duck-dojo-v1') || '{}'); s.course = 'sql'; localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }""")
    await pg.reload(); await pg.wait_for_timeout(500)
    await pg.click('[data-u="sqlsel"]'); await pg.wait_for_timeout(150)
    if not await pg.query_selector('#uP [data-fade="sqlsel"]'): errs.append('SQL 第一關的關卡頁沒有「開始挖空練習」')
    else:
        await pg.click('#uP [data-fade="sqlsel"]'); await pg.wait_for_timeout(250)
        asked = 0
        for _ in range(8):
            if await pg.evaluate("document.querySelector('#check').textContent") == '完成': break
            kind = await pg.evaluate("document.querySelector('#lbody .kind').textContent")
            code = await pg.evaluate("(document.querySelector('#lbody pre.qc') || {}).textContent || ''")
            if not kind.startswith('挖空練習') or 'SQL' not in kind: errs.append('SQL 挖空練習題型標籤不對: %r' % kind); break
            if 'CREATE' in code or 'INSERT' in code or 'SELECT' not in code or not await pg.query_selector('#lbody pre.qc #blank'): errs.append('SQL 挖空練習的程式碼應該只有查詢、而且有空格: %r' % code[:60]); break
            asked += 1
            await pg.click('#lbody .opt[data-o="0"]'); await pg.wait_for_timeout(60)
            await pg.click('#check'); await pg.wait_for_timeout(80)
            if not await pg.evaluate("document.querySelector('#lfoot').classList.contains('ok')"): errs.append('SQL 挖空練習選正解卻判錯'); break
            await pg.click('#check'); await pg.wait_for_timeout(80)
        if asked != 4: errs.append('SQL 挖空練習應該是 4 題，實際 %d 題' % asked)
        await pg.click('#check'); await pg.wait_for_timeout(250)
        st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
        if not (st.get('fade') or {}).get('sqlsel:sql'): errs.append('SQL 挖空練習完成沒有存檔')
        road = await pg.evaluate("[...document.querySelectorAll('#uS.on #uP .road li')].map(l=>l.className+'|'+l.innerText)")
        if not any(r.startswith('ok|') and '挖空練習' in r for r in road): errs.append('SQL 挖空練習完成後關卡頁沒有打勾: %r' % road)
        if await pg.query_selector('#uS.on'): await pg.click('#uS', position={'x': 10, 'y': 10}); await pg.wait_for_timeout(100)
    # Excel 課程的挖空練習：切到 Excel，第一關「儲存格參照與 $」關卡頁要有這一步；題目顯示整張表格＋公式，
    # 第 1 題故意答錯（詳解要把錯的答案代進公式），其他答對；完成後存在 fade['xlref:xl']、路線打勾
    await pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('duck-dojo-v1') || '{}'); s.course = 'xl'; localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }""")
    await pg.reload(); await pg.wait_for_timeout(500)
    await pg.click('[data-u="xlref"]'); await pg.wait_for_timeout(150)
    if not await pg.query_selector('#uP [data-fade="xlref"]'): errs.append('Excel 第一關的關卡頁沒有「開始挖空練習」')
    else:
        await pg.click('#uP [data-fade="xlref"]'); await pg.wait_for_timeout(250)
        asked, wrong_done = 0, False
        for _ in range(12):
            if await pg.evaluate("document.querySelector('#check').textContent") == '完成': break
            kind = await pg.evaluate("document.querySelector('#lbody .kind').textContent")
            code = await pg.evaluate("(document.querySelector('#lbody pre.qc') || {}).textContent || ''")
            if not kind.startswith('挖空練習') or 'Excel' not in kind: errs.append('Excel 挖空練習題型標籤不對: %r' % kind); break
            if '服務費' not in code or 'D3 =' not in code or not await pg.query_selector('#lbody pre.qc #blank'): errs.append('Excel 挖空練習的程式碼應該有表格、公式和空格: %r' % code[:60]); break
            asked += 1
            await pg.click('#lbody .opt[data-o="%s"]' % ('0' if wrong_done else '1')); await pg.wait_for_timeout(60)
            await pg.click('#check'); await pg.wait_for_timeout(80)
            ok = await pg.evaluate("document.querySelector('#lfoot').classList.contains('ok')")
            if not wrong_done:
                if ok: errs.append('Excel 挖空練習選錯卻判對'); break
                wrong_done = True
                await pg.click('#why'); await pg.wait_for_timeout(150)
                if not await pg.query_selector('#gB .cmp .yo pre mark.bad') or 'D4 → 165' not in await pg.text_content('#gB'): errs.append('Excel 挖空練習答錯的詳解缺少代入公式或計算結果')
                await pg.click('#gBack'); await pg.wait_for_timeout(100)
            elif not ok: errs.append('Excel 挖空練習選正解卻判錯'); break
            await pg.click('#check'); await pg.wait_for_timeout(80)
        else: errs.append('Excel 挖空練習沒有結束')
        if asked != 5: errs.append('Excel 挖空練習應該是 4 題＋答錯重出 1 題，實際 %d 題' % asked)
        await pg.click('#check'); await pg.wait_for_timeout(250)
        st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
        if not (st.get('fade') or {}).get('xlref:xl'): errs.append('Excel 挖空練習完成沒有存檔')
        if any(k.startswith('f:') for part in ('srs', 'seen', 'wrong') for k in (st.get(part) or {})): errs.append('Excel 挖空練習不該進複習排程／錯題統計')
        road = await pg.evaluate("[...document.querySelectorAll('#uS.on #uP .road li')].map(l=>l.className+'|'+l.innerText)")
        if not any(r.startswith('ok|') and '挖空練習' in r for r in road): errs.append('Excel 挖空練習完成後關卡頁沒有打勾: %r' % road)
        if await pg.query_selector('#uS.on'): await pg.click('#uS', position={'x': 10, 'y': 10}); await pg.wait_for_timeout(100)
    await pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('duck-dojo-v1') || '{}'); s.course = 'algo'; localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }""")
    await pg.reload(); await pg.wait_for_timeout(500)
    if errs: raise Stop
    # 已解鎖到後面關卡的使用者：二分搜尋（C++）與圖論（Python）的課要各出現一題排程式碼題並走完
    for unit, lang in (('bs', 'cpp'), ('graph', 'py')):
        await pg.evaluate("""([u, lang]) => { const ks = ['cx','hash','two','win','prefix','stack','mq','bs','ll','tree','bst','trie','heap','bt','graph'];
            const s = JSON.parse(localStorage.getItem('duck-dojo-v1') || '{}'); s.crowns = s.crowns || {}; s.guide = s.guide || {};
            for (const k of ks.slice(0, ks.indexOf(u))) s.crowns[k] = Math.max(1, s.crowns[k] || 0);
            s.guide[u] = 1; s.lang = lang; localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }""", [unit, lang])
        await pg.reload(); await pg.wait_for_timeout(500)
        if await pg.query_selector('#uS.on'): await pg.click('#repX'); await pg.wait_for_timeout(100)
        await pg.click('[data-u="%s"]' % unit); await pg.wait_for_timeout(150)
        await pg.click('[data-start="%s"]' % unit); await pg.wait_for_timeout(300)
        n = await lesson(unit, [1])
        if not n: errs.append(unit + ': lesson had no ord question')
        if errs: raise Stop
        await pg.click('#check'); await pg.wait_for_timeout(200)
    # 圖論教學（目前是 Python）：兩個進階段落 BFS 最少步數（tpl2）與拓撲排序（tpl3）都要顯示，而且是 Python 版程式碼
    gt = await pg.evaluate("() => { openGuide('graph', 'view'); const t = document.getElementById('gB').textContent; closeGuide(); return t; }")
    if 'BFS 最少步數' not in gt or '拓撲排序（排出修課順序）' not in gt or 'dist[nr][nc] = d + 1' not in gt or 'indeg[v] -= 1' not in gt or 'r, c = q.popleft()' not in gt:
        errs.append('graph guide missing BFS 最少步數 (tpl2) or 拓撲排序 (tpl3) section in Python')

async def algo3(b, pg, errs):
    """併查集、最短路徑、學習路線、單元綜合練習"""
    await pg.goto('file://' + sys.argv[2]); await pg.wait_for_timeout(600)
    rec_seen = []; lesson = make_lesson(pg, errs, rec_seen)
    # 二分搜尋的教學要先看過，後面的學習路線才會是「看教學打勾、挖空練習是目前」
    await pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('duck-dojo-v1') || '{}'); s.guide = s.guide || {}; s.guide.bs = 1;
        localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }""")
    # 併查集關卡（原本是「準備中」）：上完圖論的使用者（Python），目前關卡要變成併查集、區間要等它（最短路徑還是準備中，不擋）；
    # 第一次點先看教學（find／union 模板、按大小合併、547 範例），再走完一堂含排程式碼題的課，上完後區間解鎖
    await pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('duck-dojo-v1') || '{}'); s.crowns = s.crowns || {};
        for (const k of ['cx','hash','two','win','prefix','stack','mq','bs','ll','tree','bst','trie','heap','bt','graph']) s.crowns[k] = Math.max(1, s.crowns[k] || 0);
        delete s.crowns.uf; if (s.guide) delete s.guide.uf; s.lang = 'py'; localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }""")
    await pg.reload(); await pg.wait_for_timeout(500)
    if await pg.query_selector('#uS.on'): await pg.click('#repX'); await pg.wait_for_timeout(100)
    if await pg.query_selector('[data-soon="uf"]'): errs.append('uf should no longer be 準備中')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'uf': errs.append('current unit after graph should be uf')
    if not await pg.query_selector('[data-u="iv"].lock'): errs.append('iv should wait for uf (no crowns yet)')
    await pg.click('[data-u="uf"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="uf"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('uf guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'parent[x] = find(parent[x])' not in gt or 'parent[rb] = ra' not in gt or '按大小合併' not in gt or 'size[ra] += size[rb]' not in gt or '547' not in gt or '2 3 1' not in gt: errs.append('uf guide missing template, tpl2 or demo (incl. 已經同一組的第三組輸入)')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    n = await lesson('uf', [1])
    if not n: errs.append('uf: lesson had no ord question')
    if errs: raise Stop
    await pg.click('#check'); await pg.wait_for_timeout(200)
    # 上完併查集：目前關卡變最短路徑，區間還要等它
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'dijk': errs.append('current unit after uf should be dijk')
    if not await pg.query_selector('[data-u="iv"].lock'): errs.append('iv should wait for dijk (no crowns yet)')
    # 最短路徑關卡（原本是「準備中」）：換成 C++，第一次點先看教學（Dijkstra 模板、網格進階、743 範例），再走完一堂含排程式碼題的課，上完後區間解鎖
    await pg.evaluate("() => { const s = JSON.parse(localStorage.getItem('duck-dojo-v1')); s.lang = 'cpp'; localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }")
    await pg.reload(); await pg.wait_for_timeout(500)
    if await pg.query_selector('#uS.on'): await pg.click('#repX'); await pg.wait_for_timeout(100)
    if await pg.query_selector('[data-soon="dijk"]'): errs.append('dijk should no longer be 準備中')
    await pg.click('[data-u="dijk"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="dijk"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('dijk guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'greater<P>> pq;' not in gt or 'if (d > dist[u]) continue;' not in gt or '網格上的 Dijkstra' not in gt or 'pq.push({nd, nr, nc});' not in gt or '743' not in gt or '2 -1' not in gt: errs.append('dijk guide missing template, tpl2 or demo')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    n = await lesson('dijk', [1])
    if not n: errs.append('dijk: lesson had no ord question')
    if errs: raise Stop
    await pg.click('#check'); await pg.wait_for_timeout(200)
    if await pg.query_selector('[data-u="iv"].lock'): errs.append('iv should unlock after a dijk lesson')
    # 辨識模式：網路延遲時間／最小體力消耗路徑的答案是最短路徑，圖論、堆積（以及 1631 的二分搜尋、併查集）也解得出來不能當錯誤選項；腐爛的橘子不能出現最短路徑當錯誤選項
    for _nm, _ans, _no in (('網路延遲時間', '最短路徑', ['圖論', '堆積']), ('最小體力消耗路徑', '最短路徑', ['圖論', '堆積', '二分搜尋', '併查集']), ('腐爛的橘子', '圖論', ['最短路徑'])):
        _row = _js.loads(_re.search(r'^\["%s",.*\],?$' % _nm, _pl.Path(sys.argv[2]).read_text(), _re.M).group(0).rstrip(','))
        bad = await pg.evaluate("""([r, ans, no]) => { let b = 0;
            for (let t = 0; t < 40; t++) { const q = recQ(r); if (q.o[0] !== ans || q.o.slice(1).some(o => no.includes(o))) b++; } return b; }""", [_row, _ans, _no])
        if bad: errs.append('辨識模式「%s」答案不是%s，或出現了也算對的錯誤選項' % (_nm, _ans))
    # 辨識模式：省份數量／冗餘連接的答案是併查集，圖論（DFS）也解得出來不能當錯誤選項；島嶼數量、最長連續序列也能用併查集，併查集不能當它們的錯誤選項
    for _nm, _ans, _no in (('省份數量', '併查集', ['圖論']), ('冗餘連接', '併查集', ['圖論']), ('島嶼數量', '圖論', ['併查集']), ('最長連續序列', '雜湊表', ['併查集'])):
        _row = _js.loads(_re.search(r'^\["%s",.*\],?$' % _nm, _pl.Path(sys.argv[2]).read_text(), _re.M).group(0).rstrip(','))
        bad = await pg.evaluate("""([r, ans, no]) => { let b = 0;
            for (let t = 0; t < 40; t++) { const q = recQ(r); if (q.o[0] !== ans || q.o.slice(1).some(o => no.includes(o))) b++; } return b; }""", [_row, _ans, _no])
        if bad: errs.append('辨識模式「%s」答案不是%s，或出現了也算對的錯誤選項' % (_nm, _ans))
    if errs: raise Stop
    # 關卡頁的逐步放手路線：二分搜尋要有 5 步（看教學 → 挖空練習 → 填空 → 排程式碼 → LeetCode），看過教學那步要打勾、剛好一步是「目前」（還沒做的挖空練習）；LeetCode 打勾會存進 S.lc 並加 5 XP，再按一次取消
    await pg.click('[data-u="bs"]'); await pg.wait_for_timeout(200)
    road = await pg.evaluate("[...document.querySelectorAll('#uP .road li')].map(l=>l.className.trim())")
    if len(road) != 5 or road[0] != 'ok' or road[1] != 'now' or road.count('now') != 1: errs.append('road steps wrong: %r' % road)
    if '挖空練習' not in await pg.evaluate("document.querySelectorAll('#uP .road li')[1].innerText"): errs.append('road step 2 should be 挖空練習')
    xp0 = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1')).xp")
    await pg.click('[data-lcdone="bs"]'); await pg.wait_for_timeout(150)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if not (st.get('lc') or {}).get('bs') or st['xp'] != xp0 + 5: errs.append('lc check failed')
    if not await pg.query_selector('#uP .road li:last-child.ok'): errs.append('lc step not marked')
    await pg.click('[data-lcdone="bs"]'); await pg.wait_for_timeout(150)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('lc') or {}).get('bs') or st['xp'] != xp0: errs.append('lc uncheck failed')
    await pg.click('#uS', position={'x': 10, 'y': 10}); await pg.wait_for_timeout(100)
    # 大單元：第 1 單元四關都上過 → 單元綜合練習要能打開、走完，並記錄 secDone；頂端橫幅要顯示單元名稱
    if not (await pg.evaluate("document.querySelector('#secT').textContent")): errs.append('section banner empty')
    if await pg.query_selector('[data-sec-go="0"].lock'): errs.append('section 0 review should be open')
    await pg.click('[data-sec-go="0"]'); await pg.wait_for_timeout(150)
    await pg.click('[data-sec-start="0"]'); await pg.wait_for_timeout(300)
    await lesson('sec0', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    sd = await pg.evaluate("(JSON.parse(localStorage.getItem('duck-dojo-v1')).secDone||{})['0']")
    if sd != 1: errs.append('secDone not recorded: %r' % sd)
    if not await pg.query_selector('[data-sec-go="5"].lock'): errs.append('last section review should be locked')
    if errs: raise Stop

async def algo4(b, pg, errs):
    """背包 DP、線段樹、字串匹配、狀態壓縮 DP、準備中的關卡"""
    await pg.goto('file://' + sys.argv[2]); await pg.wait_for_timeout(600)
    rec_seen = []; lesson = make_lesson(pg, errs, rec_seen)
    # 背包 DP 關卡（原本是「準備中」）：二維 DP 以前都有皇冠的使用者（Python），目前關卡要變成背包 DP、位元運算要等它；
    # 第一次點先看教學（0/1 背包模板、完全背包進階、416 範例），再走完一堂含排程式碼題的課，上完後位元運算解鎖
    await pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('duck-dojo-v1') || '{}'); s.crowns = s.crowns || {};
        for (const k of ['cx','hash','two','win','prefix','stack','mq','bs','ll','tree','bst','trie','heap','bt','graph','uf','dijk','iv','greedy','dp1','dp2']) s.crowns[k] = Math.max(1, s.crowns[k] || 0);
        s.lang = 'py'; localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }""")
    await pg.reload(); await pg.wait_for_timeout(500)
    if await pg.query_selector('#uS.on'): await pg.click('#repX'); await pg.wait_for_timeout(100)
    if await pg.query_selector('[data-soon="knap"]'): errs.append('knap should no longer be 準備中')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'knap': errs.append('current unit after dp2 should be knap')
    if not await pg.query_selector('[data-u="bit"].lock'): errs.append('bit should wait for knap (no crowns yet)')
    await pg.click('[data-u="knap"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="knap"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('knap guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'for c in range(W, w[i] - 1, -1):' not in gt or '完全背包' not in gt or 'dp[x] += dp[x - c]' not in gt or '416' not in gt or 'True False False' not in gt: errs.append('knap guide missing template, tpl2 or demo')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    n = await lesson('knap', [1])
    if not n: errs.append('knap: lesson had no ord question')
    if errs: raise Stop
    await pg.click('#check'); await pg.wait_for_timeout(200)
    if await pg.query_selector('[data-u="bit"].lock'): errs.append('bit should unlock after a knap lesson')
    # 辨識模式：分割等和子集／目標和的答案是背包 DP，一維／二維 DP、回溯也解得出來不能當錯誤選項；零錢兌換（完全背包）不能出現背包 DP 當錯誤選項
    for _nm, _ans, _no in (('分割等和子集', '背包 DP', ['一維 DP', '二維 DP', '回溯']), ('目標和', '背包 DP', ['一維 DP', '二維 DP', '回溯']), ('零錢兌換', '一維 DP', ['背包 DP'])):
        _row = _js.loads(_re.search(r'^\["%s",.*\],?$' % _nm, _pl.Path(sys.argv[2]).read_text(), _re.M).group(0).rstrip(','))
        bad = await pg.evaluate("""([r, ans, no]) => { let b = 0;
            for (let t = 0; t < 40; t++) { const q = recQ(r); if (q.o[0] !== ans || q.o.slice(1).some(o => no.includes(o))) b++; } return b; }""", [_row, _ans, _no])
        if bad: errs.append('辨識模式「%s」答案不是%s，或出現了也算對的錯誤選項' % (_nm, _ans))
    # 線段樹關卡（原本是「準備中」）：位元運算以前都有皇冠的使用者（C++），目前關卡要變成線段樹（Hard 衝刺第一關）；
    # 第一次點先看教學（線段樹模板、樹狀陣列進階、307 範例），再走完一堂含排程式碼題的課，上完後 Hard 衝刺的綜合練習開放
    await pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('duck-dojo-v1') || '{}'); s.crowns = s.crowns || {};
        for (const k of ['cx','hash','two','win','prefix','stack','mq','bs','ll','tree','bst','trie','heap','bt','graph','uf','dijk','iv','greedy','dp1','dp2','knap','bit']) s.crowns[k] = Math.max(1, s.crowns[k] || 0);
        s.lang = 'cpp'; localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }""")
    await pg.reload(); await pg.wait_for_timeout(500)
    if await pg.query_selector('#uS.on'): await pg.click('#repX'); await pg.wait_for_timeout(100)
    if await pg.query_selector('[data-soon="seg"]'): errs.append('seg should no longer be 準備中')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'seg': errs.append('current unit after bit should be seg')
    if not await pg.query_selector('[data-sec-go="6"].lock'): errs.append('Hard 衝刺 review should be locked before a seg lesson')
    await pg.click('[data-u="seg"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="seg"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('seg guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'tr[node] = tr[lc] + tr[rc];' not in gt or '樹狀陣列' not in gt or 'for (; i > 0; i -= i & -i)' not in gt or '307' not in gt or '9 8' not in gt: errs.append('seg guide missing template, tpl2 or demo')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    n = await lesson('seg', [1])
    if not n: errs.append('seg: lesson had no ord question')
    if errs: raise Stop
    await pg.click('#check'); await pg.wait_for_timeout(200)
    if (await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1')).crowns.seg") or 0) < 1: errs.append('seg crown not saved after lesson')
    if not await pg.query_selector('[data-sec-go="6"].lock'): errs.append('Hard 衝刺 review should stay locked after seg until 字串匹配 has a lesson')
    # 辨識模式：307／315 的答案是線段樹；303、239、1438 線段樹也解得出來，線段樹不能當它們的錯誤選項
    for _nm, _ans, _no in (('區域和檢索 - 陣列可修改', '線段樹', []), ('計算右側小於當前元素的個數', '線段樹', ['二分搜尋', '二元搜尋樹']),
                           ('區域和檢索 - 陣列不可變', '前綴和', ['線段樹']), ('滑動窗口最大值', '單調佇列', ['線段樹']), ('絕對差不超過限制的最長連續子陣列', '單調佇列', ['線段樹'])):
        _row = _js.loads(_re.search(r'^(\["%s",.*\])(,|\];)$' % _re.escape(_nm), _pl.Path(sys.argv[2]).read_text(), _re.M).group(1))
        bad = await pg.evaluate("""([r, ans, no]) => { let b = 0;
            for (let t = 0; t < 40; t++) { const q = recQ(r); if (q.o[0] !== ans || q.o.slice(1).some(o => no.includes(o))) b++; } return b; }""", [_row, _ans, _no])
        if bad: errs.append('辨識模式「%s」答案不是%s，或出現了也算對的錯誤選項' % (_nm, _ans))
    # 字串匹配關卡（原本是「準備中」）：上完線段樹後目前關卡要變成字串匹配；第一次點先看教學（lps 模板、重複子字串進階、LeetCode 28 範例），
    # 再走完一堂含排程式碼題的課（C++ 排 kmp 比對），上完後 Hard 衝刺的綜合練習開放（狀態壓縮 DP 還在準備中、不擋）
    await pg.reload(); await pg.wait_for_timeout(500)
    if await pg.query_selector('#uS.on'): await pg.click('#repX'); await pg.wait_for_timeout(100)
    if await pg.query_selector('[data-soon="kmp"]'): errs.append('kmp should no longer be 準備中')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'kmp': errs.append('current unit after seg should be kmp')
    await pg.click('[data-u="kmp"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="kmp"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('kmp guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'k = lps[k - 1];' not in gt or '重複的子字串' not in gt or 'return L > 0 && n % unit == 0;' not in gt or '28' not in gt or '0 -1 2' not in gt: errs.append('kmp guide missing template, tpl2 or demo')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    n = await lesson('kmp', [1])
    if not n: errs.append('kmp: lesson had no ord question')
    if errs: raise Stop
    await pg.click('#check'); await pg.wait_for_timeout(200)
    if (await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1')).crowns.kmp") or 0) < 1: errs.append('kmp crown not saved after lesson')
    if not await pg.query_selector('[data-sec-go="6"].lock'): errs.append('Hard 衝刺 review should stay locked after seg + kmp until 狀態壓縮 DP has a lesson')
    # 辨識模式：28／459 的答案是字串匹配，雙指針、滑動窗口、雜湊（滾動雜湊）也解得出來，不能當錯誤選項
    for _nm in ('找出字串中第一個匹配項的下標', '重複的子字串'):
        _row = _js.loads(_re.search(r'^(\["%s",.*\])(,|\];)$' % _re.escape(_nm), _pl.Path(sys.argv[2]).read_text(), _re.M).group(1))
        bad = await pg.evaluate("""([r, ans, no]) => { let b = 0;
            for (let t = 0; t < 40; t++) { const q = recQ(r); if (q.o[0] !== ans || q.o.slice(1).some(o => no.includes(o))) b++; } return b; }""", [_row, '字串匹配', ['雙指針', '滑動窗口', '雜湊表']])
        if bad: errs.append('辨識模式「%s」答案不是字串匹配，或出現了也算對的錯誤選項' % _nm)
    # 狀態壓縮 DP 關卡（原本是「準備中」，最後一關）：上完字串匹配後目前關卡要變成狀態壓縮 DP；第一次點先看教學（工作分配模板、dp[mask][i] 進階、LeetCode 526 範例），
    # 再走完一堂含排程式碼題的課（Python 排工作分配主迴圈），上完後 Hard 衝刺的綜合練習開放
    await pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('duck-dojo-v1') || '{}'); s.lang = 'py'; localStorage.setItem('duck-dojo-v1', JSON.stringify(s)); }""")
    await pg.reload(); await pg.wait_for_timeout(500)
    if await pg.query_selector('#uS.on'): await pg.click('#repX'); await pg.wait_for_timeout(100)
    if await pg.query_selector('[data-soon]'): errs.append('all algo units are open now, no 準備中 node expected')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'bitdp': errs.append('current unit after kmp should be bitdp')
    await pg.click('[data-u="bitdp"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="bitdp"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('bitdp guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'i = bin(mask).count("1")' not in gt or 'dp[mask][i]' not in gt or 'dp[nm][j] = nd' not in gt or '526' not in gt or '2 3 8 36 24679' not in gt: errs.append('bitdp guide missing template, tpl2 or demo')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    n = await lesson('bitdp', [1])
    if not n: errs.append('bitdp: lesson had no ord question')
    if errs: raise Stop
    await pg.click('#check'); await pg.wait_for_timeout(200)
    if (await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1')).crowns.bitdp") or 0) < 1: errs.append('bitdp crown not saved after lesson')
    if await pg.query_selector('[data-sec-go="6"].lock'): errs.append('Hard 衝刺 review should open after seg + kmp + bitdp lessons')
    # 辨識模式：526／1879 的答案是狀態壓縮 DP，回溯、位元運算（1879 再加貪心）不能當錯誤選項
    for _nm, _no in (('優美的排列', ['回溯', '位元運算']), ('兩個陣列最小的異或值之和', ['回溯', '位元運算', '貪心'])):
        _row = _js.loads(_re.search(r'^(\["%s",.*\])(,|\];)$' % _re.escape(_nm), _pl.Path(sys.argv[2]).read_text(), _re.M).group(1))
        bad = await pg.evaluate("""([r, ans, no]) => { let b = 0;
            for (let t = 0; t < 40; t++) { const q = recQ(r); if (q.o[0] !== ans || q.o.slice(1).some(o => no.includes(o))) b++; } return b; }""", [_row, '狀態壓縮 DP', _no])
        if bad: errs.append('辨識模式「%s」答案不是狀態壓縮 DP，或出現了也算對的錯誤選項' % _nm)
    if errs: raise Stop
    # 準備中的關卡：演算法關卡已全部開放，改用「拿掉狀態壓縮 DP 教學」的頁面副本測試：要顯示、點了只跳提示，不能打開任何東西
    _src = _pl.Path(sys.argv[2]).read_text()
    if _src.count('"bitdp": {"an"') != 1: errs.append('準備中測試：找不到 bitdp 教學可以暫時拿掉')
    _pl.Path('/tmp/_duck_soon.html').write_text(_src.replace('"bitdp": {"an"', '"_soon_test": {"an"'))
    await pg.goto('file:///tmp/_duck_soon.html'); await pg.wait_for_timeout(500)
    if await pg.query_selector('#uS.on'): await pg.click('#repX'); await pg.wait_for_timeout(100)
    if not await pg.query_selector('[data-soon="bitdp"]'): errs.append('soon node bitdp missing when its guide is removed')
    else:
        await pg.click('[data-soon="bitdp"]'); await pg.wait_for_timeout(200)
        if await pg.query_selector('#lesson.on') or await pg.query_selector('#uS.on'): errs.append('soon node opened something')
        if not await pg.query_selector('#toast.on'): errs.append('toast not shown for soon node')
    await pg.goto('file://' + sys.argv[2]); await pg.wait_for_timeout(600)
    if await pg.query_selector('#uS.on'): await pg.click('#repX'); await pg.wait_for_timeout(100)
    if errs: raise Stop

async def sql(b, pg, errs):
    """SQL 課程 10 關"""
    await pg.goto('file://' + sys.argv[2]); await pg.wait_for_timeout(600)
    rec_seen = []; lesson = make_lesson(pg, errs, rec_seen)
    # SQL 課程：從課程選單切到 SQL，第一關「SELECT 與 WHERE」第一次點會先看教學（SQL 模板＋執行結果），再上完一堂含排程式碼題的課
    await pg.click('#langB'); await pg.click('[data-course="sql"]'); await pg.wait_for_timeout(200)
    if (await pg.text_content('#langT')).strip() != 'SQL': errs.append('course label should be SQL')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'sqlsel': errs.append('sql current unit should be sqlsel')
    await pg.click('[data-u="sqlsel"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="sqlsel"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('sql guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'SQL 模板' not in gt or 'Algeria | 37100000 | 2381741' not in gt: errs.append('sql guide missing template or demo output')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    n = await lesson('sqlsel', [1])
    if not n: errs.append('sqlsel: lesson had no ord question')
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if st.get('course') != 'sql' or (st.get('crowns') or {}).get('sqlsel') != 1: errs.append('sql progress not saved: %r' % {k: st.get(k) for k in ('course',)})
    # SQL 第二關「排序與 LIMIT」：上完第一關後要變成目前關卡，第一次點先看教學（範例 1148 的執行結果），再上完一堂含排程式碼題的課
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'sqlord': errs.append('sql current unit should be sqlord after sqlsel')
    await pg.click('[data-u="sqlord"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="sqlord"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('sqlord guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'SQL 模板' not in gt or 'ORDER BY score DESC, name' not in gt or '1148' not in gt or 'LIMIT 1 OFFSET 1' not in gt: errs.append('sqlord guide missing template, steps or demo')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not await lesson('sqlord', [1]): errs.append('sqlord: lesson had no ord question')
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('sqlord') != 1: errs.append('sqlord progress not saved')
    # SQL 第三關「NULL 與條件」：上完第二關後要變成目前關卡，第一次點先看教學（IS NULL 模板、584 範例的執行結果），再上完一堂含排程式碼題的課
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'sqlnull': errs.append('sql current unit should be sqlnull after sqlord')
    await pg.click('[data-u="sqlnull"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="sqlnull"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('sqlnull guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'SQL 模板' not in gt or 'WHERE referee_id IS NULL' not in gt or '584' not in gt or 'COALESCE' not in gt or 'UNKNOWN' not in gt: errs.append('sqlnull guide missing template, steps or demo')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not await lesson('sqlnull', [1]): errs.append('sqlnull: lesson had no ord question')
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('sqlnull') != 1: errs.append('sqlnull progress not saved')
    # SQL 第四關「聚合函數」：上完第三關後要變成目前關卡，第一次點先看教學（COUNT 模板、1173 範例的執行結果 33.33），再上完一堂含排程式碼題的課
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'sqlagg': errs.append('sql current unit should be sqlagg after sqlnull')
    await pg.click('[data-u="sqlagg"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="sqlagg"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('sqlagg guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'SQL 模板' not in gt or 'COUNT(DISTINCT customer_id)' not in gt or '1173' not in gt or '33.33' not in gt or 'AVG(COALESCE' not in gt: errs.append('sqlagg guide missing template, steps or demo')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not await lesson('sqlagg', [1]): errs.append('sqlagg: lesson had no ord question')
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('sqlagg') != 1: errs.append('sqlagg progress not saved')
    # SQL 第五關「GROUP BY 與 HAVING」：上完第四關後要變成目前關卡，第一次點先看教學（GROUP BY 模板、596 範例的執行結果 Math），再上完一堂含排程式碼題的課；提到 596／182 的題目要有題目背景
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'sqlgrp': errs.append('sql current unit should be sqlgrp after sqlagg')
    await pg.click('[data-u="sqlgrp"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="sqlgrp"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('sqlgrp guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'SQL 模板' not in gt or 'HAVING COUNT(*) >= 5' not in gt or '596' not in gt or 'Math' not in gt or 'HAVING COUNT(*) > 1' not in gt: errs.append('sqlgrp guide missing template, duplicates section or demo')
        if '把同一組的值串成一格' not in gt or 'GROUP_CONCAT(DISTINCT product' not in gt or 'Basketball,Headphone,T-Shirt' not in gt: errs.append('sqlgrp guide missing GROUP_CONCAT section (tpl3)')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not await lesson('sqlgrp', [1]): errs.append('sqlgrp: lesson had no ord question')
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('sqlgrp') != 1: errs.append('sqlgrp progress not saved')
    # SQL 第六關「CASE WHEN」：上完第五關後要變成目前關卡，第一次點先看教學（分等級模板、條件計數、1873 範例的執行結果 7400），再上完一堂含排程式碼題的課
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'sqlcase': errs.append('sql current unit should be sqlcase after sqlgrp')
    await pg.click('[data-u="sqlcase"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="sqlcase"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('sqlcase guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'SQL 模板' not in gt or "WHEN salary >= 7000 THEN '高'" not in gt or '1873' not in gt or '9 | 7700' not in gt or 'THEN 1 ELSE 0 END' not in gt: errs.append('sqlcase guide missing template, conditional count section or demo')
        if '把兩個查詢的結果上下疊起來' not in gt or "SELECT 'Average Salary', COUNT(*)" not in gt or 'Average Salary 0' not in gt: errs.append('sqlcase guide missing UNION ALL section (tpl3)')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not await lesson('sqlcase', [1]): errs.append('sqlcase: lesson had no ord question')
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('sqlcase') != 1: errs.append('sqlcase progress not saved')
    # SQL 第七關「JOIN」（第 3 單元第一關）：上完第六關後要變成目前關卡，第一次點先看教學（LEFT JOIN 模板、找沒有配對的第二模板、175 範例的 NULL 結果），再上完一堂含排程式碼題的課
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'sqljoin': errs.append('sql current unit should be sqljoin after sqlcase')
    await pg.click('[data-u="sqljoin"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="sqljoin"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('sqljoin guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'SQL 模板' not in gt or 'LEFT JOIN Address a' not in gt or '175' not in gt or 'Allen | Wang | NULL | NULL' not in gt or 'WHERE a.personId IS NULL' not in gt: errs.append('sqljoin guide missing template, anti-join section or demo')
        if '每個組合都要有一列' not in gt or 'CROSS JOIN Subjects b' not in gt or 'Cat Math 0' not in gt: errs.append('sqljoin guide missing CROSS JOIN section (tpl3)')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not await lesson('sqljoin', [1]): errs.append('sqljoin: lesson had no ord question')
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('sqljoin') != 1: errs.append('sqljoin progress not saved')
    # SQL 第八關「子查詢與 CTE」：上完 sqljoin 後要變成目前關卡，第一次點先看教學（IN／FROM 子查詢模板、CTE 與 NOT EXISTS 第二模板、183 範例的結果、NOT IN 遇到 NULL 的陷阱），再上完一堂含排程式碼題的課
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'sqlsub': errs.append('sql current unit should be sqlsub after sqljoin')
    await pg.click('[data-u="sqlsub"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="sqlsub"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('sqlsub guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'SQL 模板' not in gt or 'WHERE id IN (' not in gt or ') AS t;' not in gt or 'WITH cnt AS (' not in gt or 'NOT EXISTS' not in gt or '183' not in gt or 'Henry' not in gt or 'id <> NULL' not in gt: errs.append('sqlsub guide missing template, CTE section, NULL pitfall or demo')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not await lesson('sqlsub', [1]): errs.append('sqlsub: lesson had no ord question')
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('sqlsub') != 1: errs.append('sqlsub progress not saved')
    # SQL 第九關「視窗函數」（第 4 單元第一關）：上完 sqlsub 後要變成目前關卡，第一次點先看教學（三種排名模板、PARTITION BY、每組前幾名第二模板、184 範例結果、WHERE 不能用名次的陷阱），再上完一堂含排程式碼題的課；提到 178／184 的題目要有題目背景
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'sqlwin': errs.append('sql current unit should be sqlwin after sqlsub')
    await pg.click('[data-u="sqlwin"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="sqlwin"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('sqlwin guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'SQL 模板' not in gt or 'DENSE_RANK() OVER (' not in gt or 'PARTITION BY departmentId' not in gt or 'WHERE drk <= 3;' not in gt or '184' not in gt or 'IT | Max | 90000' not in gt or 'WHERE rk = 1' not in gt: errs.append('sqlwin guide missing template, top-N section, pitfall or demo')
        if '和前一列比、近 n 天' not in gt or 'LAG(amount) OVER (' not in gt or 'ROWS BETWEEN 2 PRECEDING' not in gt or '370' not in gt: errs.append('sqlwin guide missing LAG／ROWS BETWEEN section (tpl3)')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not await lesson('sqlwin', [1]): errs.append('sqlwin: lesson had no ord question')
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('sqlwin') != 1: errs.append('sqlwin progress not saved')
    # SQL 第十關「日期與字串」（第 4 單元第二關、SQL 最後一關）：上完 sqlwin 後要變成目前關卡，第一次點先看教學（DATE_ADD／DATEDIFF／DATE_FORMAT 模板、字串函數第二模板、197 範例結果、BETWEEN 遇到時間與 LENGTH 位元組的陷阱），再上完一堂含排程式碼題的課；提到 197／1667 的題目要有題目背景
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'sqldate': errs.append('sql current unit should be sqldate after sqlwin')
    await pg.click('[data-u="sqldate"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="sqldate"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('sqldate guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'SQL 模板' not in gt or 'INTERVAL 1 DAY) AS prev_day' not in gt or "'%Y-%m') AS ym" not in gt or 'LOWER(SUBSTRING(name, 2))' not in gt or '197' not in gt or 'ON DATEDIFF(w1.recordDate' not in gt or '20150132' not in gt or 'CHAR_LENGTH' not in gt: errs.append('sqldate guide missing template, string section, pitfalls or demo')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not await lesson('sqldate', [1]): errs.append('sqldate: lesson had no ord question')
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('sqldate') != 1: errs.append('sqldate progress not saved')
    await rec_course(pg, errs, rec_seen, 'sql', 'sql')

async def excel(b, pg, errs):
    """Excel 課程 8 關"""
    await pg.goto('file://' + sys.argv[2]); await pg.wait_for_timeout(600)
    rec_seen = []; lesson = make_lesson(pg, errs, rec_seen)
    # Excel 課程：第一關「儲存格參照與 $」第一次點會先看教學（Excel 模板＋計算結果、沒有 LeetCode 連結），再上完一堂課；路線不能有 LeetCode 那一步
    await pg.click('#langB'); await pg.click('[data-course="xl"]'); await pg.wait_for_timeout(200)
    if (await pg.text_content('#langT')).strip() != 'Excel': errs.append('course label should be Excel')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'xlref': errs.append('xl current unit should be xlref')
    await pg.click('[data-u="xlref"]'); await pg.wait_for_timeout(150)
    xroad = await pg.evaluate("[...document.querySelectorAll('#uP .road li')].map(l=>l.innerText)")
    # 看教學 → 挖空練習（2026-12-12 起 Excel 也有）→ 填空
    if any('LeetCode' in t for t in xroad) or len(xroad) != 3 or not any('挖空練習' in t for t in xroad): errs.append('xl road wrong: %r' % xroad)
    await pg.click('[data-start="xlref"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('xl guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'Excel 模板' not in gt or 'D4 =B4*C4*(1+$B$1) → 165' not in gt or '計算結果' not in gt: errs.append('xl guide missing template or demo output')
        if 'LeetCode' in gt or await pg.query_selector('#gB a[href*="leetcode"]'): errs.append('xl guide should not link LeetCode')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    await lesson('xlref', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if st.get('course') != 'xl' or (st.get('crowns') or {}).get('xlref') != 1: errs.append('xl progress not saved')
    # Excel 第二關「IF 與邏輯函數」：上完第一關後要變成目前關卡，第一次點先看教學（AND 範例的計算結果、巢狀 IF），再上完一堂課
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'xlif': errs.append('xl current unit should be xlif after xlref')
    await pg.click('[data-u="xlif"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="xlif"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('xlif guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'Excel 模板' not in gt or 'D4 =IF(AND(B4>=$B$1,C4="是"),"通過","補考") → 補考' not in gt or '巢狀 IF' not in gt: errs.append('xlif guide missing template, nested IF or demo output')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    await lesson('xlif', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('xlif') != 1: errs.append('xlif progress not saved')
    # Excel 第三關「文字函數」：上完 xlif 後變成目前關卡，第一次點先看教學（FIND＋LEFT 範例的計算結果、TEXTJOIN），再上完一堂課
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'xltxt': errs.append('xl current unit should be xltxt after xlif')
    await pg.click('[data-u="xltxt"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="xltxt"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('xltxt guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'Excel 模板' not in gt or 'D3 =LEFT(C3,FIND("@",C3)-1) → mei.li' not in gt or 'TEXTJOIN' not in gt: errs.append('xltxt guide missing template, TEXTJOIN or demo output')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    await lesson('xltxt', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('xltxt') != 1: errs.append('xltxt progress not saved')
    # Excel 第四關「COUNTIFS 與 SUMIFS」：第二單元第一關，上完 xltxt 後變成目前關卡，第一次點先看教學（SUMIF 報表範例的計算結果、「或者」與萬用字元），再上完一堂課
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'xlcnt': errs.append('xl current unit should be xlcnt after xltxt')
    await pg.click('[data-u="xlcnt"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="xlcnt"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('xlcnt guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'Excel 模板' not in gt or 'F3 =SUMIF($B$2:$B$6,E3,$C$2:$C$6) → 130' not in gt or '萬用字元' not in gt: errs.append('xlcnt guide missing template, wildcard section or demo output')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    await lesson('xlcnt', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('xlcnt') != 1: errs.append('xlcnt progress not saved')
    # Excel 第五關「XLOOKUP 與 VLOOKUP」：上完 xlcnt 後變成目前關卡，第一次點先看教學（訂單帶出單價範例的計算結果、近似比對），再上完一堂課
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'xllk': errs.append('xl current unit should be xllk after xlcnt')
    await pg.click('[data-u="xllk"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="xllk"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('xllk guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'Excel 模板' not in gt or 'C3 =VLOOKUP(A3,$D$2:$F$4,3,FALSE) → 50' not in gt or '近似比對' not in gt or 'INDEX' not in gt: errs.append('xllk guide missing template, approximate match section or demo output')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    await lesson('xllk', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('xllk') != 1: errs.append('xllk progress not saved')
    # Excel 第六關「日期函數」：上完 xllk 後變成目前關卡，第一次點先看教學（會員到期表範例的計算結果、工作天與年資），再上完一堂課
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'xldate': errs.append('xl current unit should be xldate after xllk')
    await pg.click('[data-u="xldate"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="xldate"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('xldate guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'Excel 模板' not in gt or 'D3 =EDATE(B3,C3) → 2027/3/3' not in gt or '工作天與年資' not in gt or 'E4 =DAYS(EDATE(B4,C4),$B$5) → -20' not in gt: errs.append('xldate guide missing template, workday section or demo output')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    await lesson('xldate', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('xldate') != 1: errs.append('xldate progress not saved')
    # Excel 第七關「樞紐分析表」：第 3 單元第一關，上完 xldate 後變成目前關卡，第一次點先看教學（SUMIFS 驗算範例的計算結果、公式版交叉表），再上完一堂課
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'xlpvt': errs.append('xl current unit should be xlpvt after xldate')
    await pg.click('[data-u="xlpvt"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="xlpvt"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('xlpvt guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'Excel 模板' not in gt or 'F3 =SUMIFS($C$2:$C$7,$A$2:$A$7,E3) → 150' not in gt or '公式版交叉表' not in gt or '樞紐分析表欄位名稱無效' not in gt: errs.append('xlpvt guide missing template, cross-table section, pitfalls or demo output')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    await lesson('xlpvt', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('xlpvt') != 1: errs.append('xlpvt progress not saved')
    # Excel 第八關「FILTER、SORT、UNIQUE」：第 3 單元第二關（Excel 最後一關），上完 xlpvt 後變成目前關卡，第一次點先看教學（溢出結果、公式版報表 E2#），再上完一堂課
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'xlarr': errs.append('xl current unit should be xlarr after xlpvt')
    await pg.click('[data-u="xlarr"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="xlarr"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('xlarr guide not shown on first lesson')
    else:
        gt = await pg.text_content('#gB')
        if 'Excel 模板' not in gt or 'E2 =SORT(B2:C7,2,-1) → Dan 150、Amy 120' not in gt or 'E2#' not in gt or '#SPILL!' not in gt: errs.append('xlarr guide missing template, spill-reference section, pitfalls or demo output')
        await pg.click('#gStart'); await pg.wait_for_timeout(200)
    await lesson('xlarr', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('xlarr') != 1: errs.append('xlarr progress not saved')
    await rec_course(pg, errs, rec_seen, 'xl', 'xl')
    await pg.evaluate("setCourse('xl')")
    if errs: raise Stop
    for lang in ('py', 'cpp'):
        await pg.click('#langB'); await pg.click(f'[data-course=algo][data-lang={lang}]'); await pg.wait_for_timeout(100)
    if (await pg.text_content('#langT')).strip() != 'C++': errs.append('switch back to algo failed')

async def width(b, pg, errs):
    """375 寬程式碼框"""
    # 375 寬手機上程式碼框要不要左右捲動：逐行量測（等寬字型＋中文字），超出框寬的列出來。
    # SQL／Excel 教學一定要放得下（長說明移到上一行、「往下拉 →」後面換行、長運算式拆行），否則失敗；
    # 演算法教學：ALGO_FIT 裡的關卡（已整理過：行尾註解移到上一行、長行拆開）也一定要放得下；
    # 演算法教學全部關卡都已整理好；題目程式碼框（pre.qc，含詳解裡填回正解的版本）會用 fitPre 自動縮小字體（最小 10.5px），縮到底還太寬也算失敗：
    # 請拆行，改到既有題目的程式碼時在 src/web.html 的 MOVED 加「舊 ID → 新 ID」，複習進度才不會不見。
    ALGO_FIT = {'cx', 'hash', 'two', 'win', 'prefix', 'stack', 'mq', 'bs', 'll', 'tree', 'bst', 'trie', 'heap', 'bt', 'graph', 'uf', 'dijk', 'iv', 'greedy', 'dp1', 'dp2', 'knap', 'bit', 'seg', 'kmp', 'bitdp'}
    import json as _j, pathlib as _p
    _root = _p.Path(sys.argv[2]).resolve().parent.parent
    G = _j.loads((_root/'guide.json').read_text()); QS = _j.loads((_root/'questions.json').read_text())
    pg2 = await b.new_page(viewport={'width': 375, 'height': 760}); pg2.on('pageerror', lambda e: errs.append(str(e)))
    await pg2.goto('file://' + sys.argv[2]); await pg2.wait_for_timeout(400)
    MEASURE = """([units, codes]) => {
      const cv = document.createElement('canvas').getContext('2d'), out = [];
      const wide = p => { const cs = getComputedStyle(p); cv.font = cs.font;
        const avail = p.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
        return p.textContent.split('\\n').filter(l => cv.measureText(l).width > avail + 1); };
      for (const u of units) { openGuide(u, 'view');
        document.querySelectorAll('#gB pre').forEach(p => { if (p.scrollWidth <= p.clientWidth + 1) return;
          let h = p.previousElementSibling; while (h && h.tagName !== 'H3') h = h.previousElementSibling;
          out.push([u, h ? h.textContent.replace(/^\\d+/, '') : '?', wide(p)]); });
        closeGuide(); }
      openGuide(units[0], 'view'); const B = document.getElementById('gB');
      let shrunk = 0;
      for (const c of codes) { const p = document.createElement('pre'); p.className = 'qc'; p.textContent = c; B.appendChild(p);
        fitPre(B); if (p.style.fontSize) shrunk++;
        if (p.scrollWidth > p.clientWidth + 1) out.push(['題目', '', wide(p)]); p.remove(); }
      out.push(['__shrunk__', '', shrunk]);
      closeGuide(); return out; }"""
    hard, soft, shrunk_total = [], [], 0
    for course, lang in (('algo', 'cpp'), ('algo', 'py'), ('sql', 'cpp'), ('xl', 'cpp')):
        await pg2.click('#langB'); await pg2.click(f'[data-course={course}]' + (f'[data-lang={lang}]' if course == 'algo' else '')); await pg2.wait_for_timeout(150)
        want = {'cpp': 'C++', 'py': 'Python'}[lang] if course == 'algo' else {'sql': 'SQL', 'xl': 'Excel'}[course]
        if want not in (await pg2.text_content('#langT')): errs.append(f'量測前切換課程失敗：{course} {lang}'); break
        L = lang if course == 'algo' else course
        units = [u for u in G if (u[:3] == 'sql' if course == 'sql' else u[:2] == 'xl' if course == 'xl' else u[:3] != 'sql' and u[:2] not in ('xl', 'jp'))]
        codes = [c for q in QS if q[3] and q[6] == L for c in ([q[3], q[3].replace('___', str(q[4][0]))] if q[1] == 'fill' else [q[3]])]
        for u, box, lines in await pg2.evaluate(MEASURE, [units, codes]):
            if u == '__shrunk__': shrunk_total += lines; continue
            (hard if u == '題目' or course != 'algo' or u in ALGO_FIT else soft).append(f'{L} {u}「{box}」：' + ' ／ '.join(lines[:2]))
    await pg2.close()
    if hard: errs.append('教學或題目的程式碼框在 375 寬要左右捲動（請拆行；改既有題目記得加 MOVED）:\n  ' + '\n  '.join(hard))
    else: print(f'375 寬程式碼框：SQL／Excel 教學與演算法 {"、".join(sorted(ALGO_FIT))} 全部放得下；題目程式碼框（含詳解填回正解）全部放得下，其中 {shrunk_total} 個自動縮小字體')
    for s in soft[:5]: print('  ·', s)
    # 375×760 上，每一題（排程式碼題除外）的選項都要完整看得到、不能被底部「檢查」按鈕蓋住（用 runQs 逐題開一堂只有這題的課量測）。
    # 演算法題目一定要做到（被蓋住就縮短題目文字或程式碼，改既有題目記得加 MOVED）；SQL 附資料表的題目大多放不下，
    # 改成檢查底部的「↓ 往下還有 N 個選項」：被蓋住時一定要出現、N 要對、按下去（moreGo）之後 4 個選項都看得到而且提示消失；沒被蓋住時不能出現
    COVER = """async () => { const out = [], bad = []; let moved = 0; for (const q of QL()) { if (q[1] === 'ord') continue; runQs([q], {});
      const B = document.getElementById('lbody'), lim = B.getBoundingClientRect().bottom, m = document.getElementById('more');
      const os = [...B.querySelectorAll('.opt')], mx = Math.max(...os.map(o => o.getBoundingClientRect().bottom));
      const k = os.filter(o => o.getBoundingClientRect().bottom > lim + 1).length, on = !!m && m.classList.contains('on');
      const tag = q[0] + ' ' + q.id + '：' + q[2].slice(0, 24);
      if (mx > lim + 1) { out.push(q[0] + ' ' + q.id + ' 蓋住 ' + Math.round(mx - lim) + 'px：' + q[2].slice(0, 24));
        if (!on || m.textContent !== '↓ 往下還有 ' + k + ' 個選項') bad.push('被蓋住卻沒有正確的提示（' + (m ? m.textContent : '沒有 #more') + '）' + tag);
        moreGo(false); updMore();
        if (os.some(o => o.getBoundingClientRect().bottom > B.getBoundingClientRect().bottom + 1)) bad.push('按提示後選項仍被蓋住 ' + tag);
        if (m.classList.contains('on')) bad.push('按提示後提示沒有消失 ' + tag);
      } else if (on) bad.push('沒被蓋住卻出現提示 ' + tag);
      // 選最上面的錯誤選項就按檢查：回饋區變高後，標綠的正解一定要自動捲到完整看得到（showRight），而且選錯的那個也還看得到
      runQs([q], {}); const B2 = document.getElementById('lbody');
      const w = [...B2.querySelectorAll('.opt')].find(o => +o.dataset.o !== (q[1] === 'tf' ? (q[4] ? 0 : 1) : 0)); pick(+w.dataset.o); check();
      const vis = () => { const b = B2.getBoundingClientRect(), r = B2.querySelector('.opt.right').getBoundingClientRect(); return r.top >= b.top - 1 && r.bottom <= b.bottom + 1; };
      if (!vis()) { moved++; for (let t = 0; t < 20 && !vis(); t++) await new Promise(r => setTimeout(r, 50)); }
      if (!vis()) bad.push('答錯後正解選項不在畫面內 ' + tag);
      else { const b = B2.getBoundingClientRect(), x = B2.querySelector('.opt.wrong').getBoundingClientRect(); if (x.bottom < b.top + 1) bad.push('捲到正解後選錯的選項整個捲出畫面 ' + tag); } }
      document.getElementById('lesson').classList.remove('on'); document.body.style.overflow = ''; return [out, bad, moved]; }"""
    pg5 = await b.new_page(viewport={'width': 375, 'height': 760}); pg5.on('pageerror', lambda e: errs.append(str(e)))
    await pg5.goto('file://' + sys.argv[2]); await pg5.wait_for_timeout(400)
    for course, lang in (('algo', 'cpp'), ('algo', 'py'), ('sql', ''), ('xl', ''), ('n1', '')):
        await pg5.click('#langB'); await pg5.click(f'[data-course={course}]' + (f'[data-lang={lang}]' if lang else '')); await pg5.wait_for_timeout(150)
        cov, bad, moved = await pg5.evaluate(COVER)
        print(f'375×760 {course} {lang}：答錯後正解被回饋區擠出畫面、自動捲回來的有 {moved} 題')
        if bad: errs.append(f'{course} {lang} 選項被蓋住的處理不對（往下還有 N 個選項／答錯後捲到正解）:\n  ' + '\n  '.join(bad[:10]))
        if course == 'sql': print(f'375×760 選項被底部按鈕蓋住：SQL {len(cov)} 題（附資料表，有「往下還有 N 個選項」提示，按下去全部看得到）'); continue
        if cov: errs.append(f'{course} {lang} 有題目的選項在 375×760 被底部按鈕蓋住，要往下捲才看得到（請縮短題目或程式碼，記得加 MOVED）:\n  ' + '\n  '.join(cov))
    await pg5.close()
    if not errs: print('375×760 演算法、Excel、日文 N1 每一題的選項都完整看得到')

async def n1(b, pg, errs):
    """日文 N1 課程（2026-12-22 開課）"""
    # 已經有演算法進度的使用者：切到日文 N1 不能動到原本的進度；第一關「文法：一…就…」第一次點先看教學（句型與接續、延伸閱讀，
    # 不能出現「程式碼」「模板」「LeetCode」），再走完一堂課（第一題填空故意答錯，詳解要把錯的答案代進句子）；
    # 日文句子要自動換行（375 寬不能左右捲動）、用 lang="ja"；上完後皇冠記在 jpg1，切回演算法時原本的進度和語言都還在
    await pg.goto('file://' + sys.argv[2]); await pg.wait_for_timeout(300)
    await pg.evaluate("""() => localStorage.setItem('duck-dojo-v1', JSON.stringify({days: {'2026-01-01': 1}, xp: 40, crowns: {cx: 2, hash: 1}, lang: 'py', course: 'algo'}))""")
    await pg.reload(); await pg.wait_for_timeout(500)
    rec_seen = []; lesson = make_lesson(pg, errs, rec_seen)
    await pg.click('#langB'); await pg.wait_for_timeout(100)
    opt = await pg.text_content('[data-course="n1"]')
    if '日文 N1' not in opt or '623 題' not in opt: errs.append('課程選單的日文 N1 要顯示名稱與題數：' + opt)
    await pg.click('[data-course="n1"]'); await pg.wait_for_timeout(200)
    if (await pg.text_content('#langT')).strip() != '日文 N1': errs.append('course label should be 日文 N1')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg1': errs.append('n1 current unit should be jpg1')
    await pg.click('[data-u="jpg1"]'); await pg.wait_for_timeout(150)
    road = await pg.evaluate("document.querySelector('#uP').innerText")
    if any(w in road for w in ('程式碼', '模板', 'LeetCode')): errs.append('日文 N1 的學習路線不能出現程式相關字眼：' + road)
    await pg.click('[data-start="jpg1"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg1 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or 'たが最後' not in gt or '延伸閱讀' not in gt: errs.append('jpg1 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('日文 N1 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg1 教學在 375 寬要左右捲動')
    # 2026-12-28 使用者回饋「核心觀念」一大段字不想讀：日文課每個句型拆成卡片（句型標題、接續、意思與說明一句一行）。
    # 每一關的核心觀念都要拆得開：卡片數＝句型數、每張都有標題和至少一行說明、拆完的字（去掉標點）不能少
    ideas = {k: v['idea'] for k, v in _js.loads((_pl.Path(__file__).resolve().parent.parent / 'guide.json').read_text()).items() if k.startswith('jp')}
    bad = await pg.evaluate("""(ideas) => Object.keys(ideas).filter(k => {
        const d = document.createElement('div'); d.innerHTML = guideHtml(k);
        const lis = [...d.querySelectorAll('ul.jpi > li')], strip = t => t.replace(/[。；：\\s]|接續/g, '');
        return lis.length !== ideas[k].length || lis.some((l, i) => !l.querySelector('.jph') || !l.querySelector('.jpn') || strip(l.textContent) !== strip(ideas[k][i]));
    })""", ideas)
    if bad: errs.append('日文 N1 核心觀念沒有拆成句型卡片：%r' % bad)
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    # 走課前先檢查每一題：日文句子框不能左右捲動、要有 lang="ja"，畫面上不能出現「程式碼」
    bad = await pg.evaluate("""() => { const out = []; for (const q of QL()) { runQs([q], {}); const B = document.getElementById('lbody'), p = B.querySelector('pre.qc');
        if (p && (p.scrollWidth > p.clientWidth + 1 || p.getAttribute('lang') !== 'ja')) out.push('句子框：' + q[2]);
        if (/程式碼/.test(B.innerText)) out.push('出現程式碼字眼：' + q[2]); }
      document.getElementById('lesson').classList.remove('on'); document.body.style.overflow = ''; return out; }""")
    if bad: errs.append('日文 N1 題目畫面不對：\n  ' + '\n  '.join(bad))
    await pg.click('[data-u="jpg1"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg1"]'); await pg.wait_for_timeout(300)
    if await pg.query_selector('#gS.on'): errs.append('第二次開課不該再跳出教學'); await pg.click('#gStart'); await pg.wait_for_timeout(200)
    await lesson('jpg1', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if st.get('course') != 'n1' or (st.get('crowns') or {}).get('jpg1') != 1: errs.append('n1 progress not saved: %r' % st.get('crowns'))
    if (st.get('crowns') or {}).get('cx') != 2 or st.get('lang') != 'py' or st.get('xp', 0) <= 40: errs.append('切到日文 N1 後原本的進度不見了: %r' % {k: st.get(k) for k in ('crowns', 'lang', 'xp')})
    # 第二關「文法：開頭、結尾、分界」（2026-12-23）：jpg1 拿到皇冠後才解鎖，第一次點先看教學，再走完一堂課，皇冠記在 jpg2
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg2': errs.append('上完 jpg1 後目前關卡應該是 jpg2')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg2\"]') || document.querySelector('[data-u=\"jpg2\"]').classList.contains('lock')"): errs.append('jpg2 should unlock after jpg1'); raise Stop
    await pg.click('[data-u="jpg2"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg2"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg2 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or 'を皮切' not in gt or 'を境' not in gt or '延伸閱讀' not in gt: errs.append('jpg2 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg2 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg2 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg2 lesson has no question'); raise Stop
    await lesson('jpg2', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if (st.get('crowns') or {}).get('jpg2') != 1 or (st.get('crowns') or {}).get('jpg1') != 1: errs.append('jpg2 progress not saved: %r' % st.get('crowns'))
    # 第三關「文法：連…都、一個也不」（2026-12-23）：jpg2 上完才解鎖，綜合練習要三關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg3 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg3': errs.append('上完 jpg2 後目前關卡應該是 jpg3')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg3\"]') || document.querySelector('[data-u=\"jpg3\"]').classList.contains('lock')"): errs.append('jpg3 should unlock after jpg2'); raise Stop
    await pg.click('[data-u="jpg3"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg3"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg3 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or 'たりとも' not in gt or 'だに' not in gt or 'さえ～ば' not in gt or '延伸閱讀' not in gt: errs.append('jpg3 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg3 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg3 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg3 lesson has no question'); raise Stop
    await lesson('jpg3', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ('jpg1', 'jpg2', 'jpg3')] != [1, 1, 1]: errs.append('jpg3 progress not saved: %r' % st.get('crowns'))
    # 第四關「文法：因為…（理由）」（2026-12-23）：jpg3 上完才解鎖，綜合練習要四關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg4 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg4': errs.append('上完 jpg3 後目前關卡應該是 jpg4')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg4\"]') || document.querySelector('[data-u=\"jpg4\"]').classList.contains('lock')"): errs.append('jpg4 should unlock after jpg3'); raise Stop
    await pg.click('[data-u="jpg4"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg4"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg4 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or 'とあって' not in gt or 'こととて' not in gt or '考えればこそ' not in gt or '手前' not in gt or '延伸閱讀' not in gt: errs.append('jpg4 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg4 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg4 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg4 lesson has no question'); raise Stop
    await lesson('jpg4', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ('jpg1', 'jpg2', 'jpg3', 'jpg4')] != [1, 1, 1, 1]: errs.append('jpg4 progress not saved: %r' % st.get('crowns'))
    # 第五關「文法：不顧、儘管」（2026-12-23）：jpg4 上完才解鎖，綜合練習要五關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg5 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg5': errs.append('上完 jpg4 後目前關卡應該是 jpg5')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg5\"]') || document.querySelector('[data-u=\"jpg5\"]').classList.contains('lock')"): errs.append('jpg5 should unlock after jpg4'); raise Stop
    await pg.click('[data-u="jpg5"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg5"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg5 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or 'をものともせず' not in gt or 'をよそに' not in gt or '人目もかまわず' not in gt or 'を押して' not in gt or 'にもかかわらず' not in gt or '延伸閱讀' not in gt: errs.append('jpg5 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg5 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg5 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg5 lesson has no question'); raise Stop
    await lesson('jpg5', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ('jpg1', 'jpg2', 'jpg3', 'jpg4', 'jpg5')] != [1, 1, 1, 1, 1]: errs.append('jpg5 progress not saved: %r' % st.get('crowns'))
    # 第六關「文法：極其、極致」（2026-12-23）：jpg5 上完才解鎖，綜合練習要六關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg6 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg6': errs.append('上完 jpg5 後目前關卡應該是 jpg6')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg6\"]') || document.querySelector('[data-u=\"jpg6\"]').classList.contains('lock')"): errs.append('jpg6 should unlock after jpg5'); raise Stop
    await pg.click('[data-u="jpg6"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg6"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg6 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or 'といったらない' not in gt or '危険極まりない' not in gt or 'の極み' not in gt or '若気の至り' not in gt or 'ことこの上ない' not in gt or '延伸閱讀' not in gt: errs.append('jpg6 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg6 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg6 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg6 lesson has no question'); raise Stop
    await lesson('jpg6', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ('jpg1', 'jpg2', 'jpg3', 'jpg4', 'jpg5', 'jpg6')] != [1, 1, 1, 1, 1, 1]: errs.append('jpg6 progress not saved: %r' % st.get('crowns'))
    # 第七關「文法：不只、別說」（2026-12-24）：jpg6 上完才解鎖，綜合練習要七關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg7 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg7': errs.append('上完 jpg6 後目前關卡應該是 jpg7')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg7\"]') || document.querySelector('[data-u=\"jpg7\"]').classList.contains('lock')"): errs.append('jpg7 should unlock after jpg6'); raise Stop
    await pg.click('[data-u="jpg7"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg7"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg7 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or 'はおろか' not in gt or 'どころか' not in gt or '見た目もさることながら' not in gt or '国内にとどまらず' not in gt or 'のみならず' not in gt or '延伸閱讀' not in gt: errs.append('jpg7 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg7 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg7 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg7 lesson has no question'); raise Stop
    await lesson('jpg7', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ('jpg1', 'jpg2', 'jpg3', 'jpg4', 'jpg5', 'jpg6', 'jpg7')] != [1, 1, 1, 1, 1, 1, 1]: errs.append('jpg7 progress not saved: %r' % st.get('crowns'))
    # 第八關「文法：被迫、不禁」（2026-12-24）：jpg7 上完才解鎖，綜合練習要八關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg8 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg8': errs.append('上完 jpg7 後目前關卡應該是 jpg8')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg8\"]') || document.querySelector('[data-u=\"jpg8\"]').classList.contains('lock')"): errs.append('jpg8 should unlock after jpg7'); raise Stop
    await pg.click('[data-u="jpg8"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg8"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg8 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or 'を余儀（よぎ）なくされる' not in gt or 'ずにはすまない' not in gt or 'ずにはおかない' not in gt or 'を禁（きん）じ得（え）ない' not in gt or 'せざるを得ない' not in gt or '延伸閱讀' not in gt: errs.append('jpg8 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg8 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg8 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg8 lesson has no question'); raise Stop
    await lesson('jpg8', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ('jpg1', 'jpg2', 'jpg3', 'jpg4', 'jpg5', 'jpg6', 'jpg7', 'jpg8')] != [1] * 8: errs.append('jpg8 progress not saved: %r' % st.get('crowns'))
    # 第九關「文法：唯有、不可少」（2026-12-24）：jpg8 上完才解鎖，綜合練習要九關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg9 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg9': errs.append('上完 jpg8 後目前關卡應該是 jpg9')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg9\"]') || document.querySelector('[data-u=\"jpg9\"]').classList.contains('lock')"): errs.append('jpg9 should unlock after jpg8'); raise Stop
    await pg.click('[data-u="jpg9"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg9"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg9 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '日本ならではの食べ物' not in gt or '彼をおいてほかにいない' not in gt or 'お客様あっての店' not in gt or '努力なくして成功はない' not in gt or '許可なしには入れない' not in gt or '延伸閱讀' not in gt: errs.append('jpg9 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg9 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg9 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg9 lesson has no question'); raise Stop
    await lesson('jpg9', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ('jpg1', 'jpg2', 'jpg3', 'jpg4', 'jpg5', 'jpg6', 'jpg7', 'jpg8', 'jpg9')] != [1] * 9: errs.append('jpg9 progress not saved: %r' % st.get('crowns'))
    # 第十關「文法：順便、兼做」（2026-12-25）：jpg9 上完才解鎖，綜合練習要十關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg10 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg10': errs.append('上完 jpg9 後目前關卡應該是 jpg10')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg10\"]') || document.querySelector('[data-u=\"jpg10\"]').classList.contains('lock')"): errs.append('jpg10 should unlock after jpg9'); raise Stop
    await pg.click('[data-u="jpg10"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg10"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg10 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '散歩（さんぽ）がてら' not in gt or 'お礼（れい）かたがた' not in gt or '勤（つと）めるかたわら' not in gt or 'ついでに' not in gt or '聞（き）きながら' not in gt or '延伸閱讀' not in gt: errs.append('jpg10 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg10 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg10 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg10 lesson has no question'); raise Stop
    await lesson('jpg10', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ('jpg1', 'jpg2', 'jpg3', 'jpg4', 'jpg5', 'jpg6', 'jpg7', 'jpg8', 'jpg9', 'jpg10')] != [1] * 10: errs.append('jpg10 progress not saved: %r' % st.get('crowns'))
    # 第十一關「文法：也好、也罷」（2026-12-25）：jpg10 上完才解鎖，綜合練習要十一關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg11 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg11': errs.append('上完 jpg10 後目前關卡應該是 jpg11')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg11\"]') || document.querySelector('[data-u=\"jpg11\"]').classList.contains('lock')"): errs.append('jpg11 should unlock after jpg10'); raise Stop
    await pg.click('[data-u="jpg11"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg11"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg11 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '味（あじ）といい量（りょう）といい' not in gt or '手（て）といわず足（あし）といわず' not in gt or '大人（おとな）であれ子供（こども）であれ' not in gt or '調（しら）べるなり聞（き）くなり' not in gt or '掃除（そうじ）やら洗濯（せんたく）やら' not in gt or '延伸閱讀' not in gt: errs.append('jpg11 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg11 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg11 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg11 lesson has no question'); raise Stop
    await lesson('jpg11', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ('jpg1', 'jpg2', 'jpg3', 'jpg4', 'jpg5', 'jpg6', 'jpg7', 'jpg8', 'jpg9', 'jpg10', 'jpg11')] != [1] * 11: errs.append('jpg11 progress not saved: %r' % st.get('crowns'))
    # 第十二關「文法：像是、彷彿」（2026-12-25）：jpg11 上完才解鎖，綜合練習要十二關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg12 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg12': errs.append('上完 jpg11 後目前關卡應該是 jpg12')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg12\"]') || document.querySelector('[data-u=\"jpg12\"]').classList.contains('lock')"): errs.append('jpg12 should unlock after jpg11'); raise Stop
    await pg.click('[data-u="jpg12"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg12"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg12 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '春（はる）めく' not in gt or '先輩（せんぱい）ぶる' not in gt or '子供（こども）じみた' not in gt or '泣（な）かんばかりに' not in gt or '「出（で）ていけ」とばかりに' not in gt or '延伸閱讀' not in gt: errs.append('jpg12 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg12 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg12 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg12 lesson has no question'); raise Stop
    await lesson('jpg12', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ('jpg1', 'jpg2', 'jpg3', 'jpg4', 'jpg5', 'jpg6', 'jpg7', 'jpg8', 'jpg9', 'jpg10', 'jpg11', 'jpg12')] != [1] * 12: errs.append('jpg12 progress not saved: %r' % st.get('crowns'))
    # 第十三關「文法：為了…」（2026-12-25）：jpg12 上完才解鎖，綜合練習要十三關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg13 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg13': errs.append('上完 jpg12 後目前關卡應該是 jpg13')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg13\"]') || document.querySelector('[data-u=\"jpg13\"]').classList.contains('lock')"): errs.append('jpg13 should unlock after jpg12'); raise Stop
    await pg.click('[data-u="jpg13"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg13"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg13 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '合格（ごうかく）するために' not in gt or '泳（およ）げるように' not in gt or '免許（めんきょ）を取（と）るには' not in gt or '解決（かいけつ）すべく' not in gt or '勝（か）たんがために' not in gt or '延伸閱讀' not in gt: errs.append('jpg13 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg13 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg13 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg13 lesson has no question'); raise Stop
    await lesson('jpg13', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ('jpg1', 'jpg2', 'jpg3', 'jpg4', 'jpg5', 'jpg6', 'jpg7', 'jpg8', 'jpg9', 'jpg10', 'jpg11', 'jpg12', 'jpg13')] != [1] * 13: errs.append('jpg13 progress not saved: %r' % st.get('crowns'))
    # 第十四關「文法：值得、不必」（2026-12-26）：jpg13 上完才解鎖，綜合練習要十四關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg14 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg14': errs.append('上完 jpg13 後目前關卡應該是 jpg14')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg14\"]') || document.querySelector('[data-u=\"jpg14\"]').classList.contains('lock')"): errs.append('jpg14 should unlock after jpg13'); raise Stop
    await pg.click('[data-u="jpg14"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg14"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg14 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '任（まか）せるに足る人' not in gt or '尊敬（そんけい）に値する' not in gt or '鑑賞（かんしょう）に堪える' not in gt or '見（み）るに堪えない' not in gt or '感謝（かんしゃ）の念に堪えません' not in gt or '言（い）うまでもない' not in gt or '延伸閱讀' not in gt: errs.append('jpg14 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg14 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg14 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg14 lesson has no question'); raise Stop
    await lesson('jpg14', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ('jpg1', 'jpg2', 'jpg3', 'jpg4', 'jpg5', 'jpg6', 'jpg7', 'jpg8', 'jpg9', 'jpg10', 'jpg11', 'jpg12', 'jpg13', 'jpg14')] != [1] * 14: errs.append('jpg14 progress not saved: %r' % st.get('crowns'))
    # 第十五關「文法：即使…也」（2026-12-26）：jpg14 上完才解鎖，綜合練習要十五關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg15 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg15': errs.append('上完 jpg14 後目前關卡應該是 jpg15')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg15\"]') || document.querySelector('[data-u=\"jpg15\"]').classList.contains('lock')"): errs.append('jpg15 should unlock after jpg14'); raise Stop
    await pg.click('[data-u="jpg15"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg15"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg15 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '急（いそ）いだところで' not in gt or '言（い）おうが' not in gt or '降（ふ）ろうが降るまいが' not in gt or '専門家（せんもんか）とて' not in gt or '満点（まんてん）は取（と）れないまでも' not in gt or '延伸閱讀' not in gt: errs.append('jpg15 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg15 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg15 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg15 lesson has no question'); raise Stop
    await lesson('jpg15', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ('jpg1', 'jpg2', 'jpg3', 'jpg4', 'jpg5', 'jpg6', 'jpg7', 'jpg8', 'jpg9', 'jpg10', 'jpg11', 'jpg12', 'jpg13', 'jpg14', 'jpg15')] != [1] * 15: errs.append('jpg15 progress not saved: %r' % st.get('crowns'))
    # 第十六關「文法：身分、立場」（2026-12-26）：jpg15 上完才解鎖，綜合練習要十六關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg16 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg16': errs.append('上完 jpg15 後目前關卡應該是 jpg16')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg16\"]') || document.querySelector('[data-u=\"jpg16\"]').classList.contains('lock')"): errs.append('jpg16 should unlock after jpg15'); raise Stop
    await pg.click('[data-u="jpg16"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg16"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg16 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '警察官（けいさつかん）ともあろう者が' not in gt or '社長（しゃちょう）ともなると' not in gt or '教師（きょうし）たる者' not in gt or '教師にあるまじき行為（こうい）' not in gt or '子供（こども）なりに' not in gt or '延伸閱讀' not in gt: errs.append('jpg16 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg16 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg16 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg16 lesson has no question'); raise Stop
    await lesson('jpg16', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ('jpg1', 'jpg2', 'jpg3', 'jpg4', 'jpg5', 'jpg6', 'jpg7', 'jpg8', 'jpg9', 'jpg10', 'jpg11', 'jpg12', 'jpg13', 'jpg14', 'jpg15', 'jpg16')] != [1] * 16: errs.append('jpg16 progress not saved: %r' % st.get('crowns'))
    # 第十七關「文法：滿是、傾向」（2026-12-27）：jpg16 上完才解鎖，綜合練習要十七關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg17 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg17': errs.append('上完 jpg16 後目前關卡應該是 jpg17')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg17\"]') || document.querySelector('[data-u=\"jpg17\"]').classList.contains('lock')"): errs.append('jpg17 should unlock after jpg16'); raise Stop
    await pg.click('[data-u="jpg17"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg17"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg17 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '間違（まちが）いだらけ' not in gt or '汗（あせ）まみれ' not in gt or '黒（くろ）ずくめ' not in gt or '過保護（かほご）のきらいがある' not in gt or '遅（おく）れがち' not in gt or '延伸閱讀' not in gt: errs.append('jpg17 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg17 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg17 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg17 lesson has no question'); raise Stop
    await lesson('jpg17', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 18)]] != [1] * 17: errs.append('jpg17 progress not saved: %r' % st.get('crowns'))
    # 第十八關「文法：取決、不論」（2026-12-27）：jpg17 上完才解鎖，綜合練習要十八關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg18 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg18': errs.append('上完 jpg17 後目前關卡應該是 jpg18')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg18\"]') || document.querySelector('[data-u=\"jpg18\"]').classList.contains('lock')"): errs.append('jpg18 should unlock after jpg17'); raise Stop
    await pg.click('[data-u="jpg18"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg18"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg18 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '成績（せいせき）のいかんで' not in gt or '天候（てんこう）のいかんにかかわらず' not in gt or '理由（りゆう）のいかんを問わず' not in gt or '届（とど）き次第' not in gt or '年齢（ねんれい）を問わず' not in gt or '延伸閱讀' not in gt: errs.append('jpg18 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg18 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg18 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg18 lesson has no question'); raise Stop
    await lesson('jpg18', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 19)]] != [1] * 18: errs.append('jpg18 progress not saved: %r' % st.get('crowns'))
    # 第十九關「文法：依據、按照」（2026-12-27）：jpg18 上完才解鎖，綜合練習要十九關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg19 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg19': errs.append('上完 jpg18 後目前關卡應該是 jpg19')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg19\"]') || document.querySelector('[data-u=\"jpg19\"]').classList.contains('lock')"): errs.append('jpg19 should unlock after jpg18'); raise Stop
    await pg.click('[data-u="jpg19"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg19"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg19 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '現実（げんじつ）に即して' not in gt or '法律（ほうりつ）にのっとって' not in gt or '規則（きそく）に照らして' not in gt or '結果（けっか）を踏まえて' not in gt or '川（かわ）に沿って' not in gt or 'データに基づいて' not in gt or '延伸閱讀' not in gt: errs.append('jpg19 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg19 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg19 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg19 lesson has no question'); raise Stop
    await lesson('jpg19', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 20)]] != [1] * 19: errs.append('jpg19 progress not saved: %r' % st.get('crowns'))
    # 第二十關「文法：雖然、誰知」（2026-12-27）：jpg19 上完才解鎖
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg20 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg20': errs.append('上完 jpg19 後目前關卡應該是 jpg20')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg20\"]') || document.querySelector('[data-u=\"jpg20\"]').classList.contains('lock')"): errs.append('jpg20 should unlock after jpg19'); raise Stop
    await pg.click('[data-u="jpg20"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg20"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg20 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '勝（か）つと思いきや' not in gt or '相談（そうだん）すればいいものを' not in gt or '十二月（じゅうにがつ）とはいえ' not in gt or '知（し）りながら' not in gt or '子供（こども）のくせに' not in gt or '雨（あめ）なのに' not in gt or '延伸閱讀' not in gt: errs.append('jpg20 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg20 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg20 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg20 lesson has no question'); raise Stop
    await lesson('jpg20', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 21)]] != [1] * 20: errs.append('jpg20 progress not saved: %r' % st.get('crowns'))
    # 第二十一關「文法：無從、不難」（2026-12-27）：jpg20 上完才解鎖，綜合練習要二十一關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg21 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg21': errs.append('上完 jpg20 後目前關卡應該是 jpg21')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg21\"]') || document.querySelector('[data-u=\"jpg21\"]').classList.contains('lock')"): errs.append('jpg21 should unlock after jpg20'); raise Stop
    await pg.click('[data-u="jpg21"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg21"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg21 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '望（のぞ）むべくもない' not in gt or '行（い）こうにも行けない' not in gt or '直（なお）しようがない' not in gt or 'できっこない' not in gt or '想像に難くない' not in gt or '延伸閱讀' not in gt: errs.append('jpg21 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg21 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg21 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg21 lesson has no question'); raise Stop
    await lesson('jpg21', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 22)]] != [1] * 21: errs.append('jpg21 progress not saved: %r' % st.get('crowns'))
    # 第二十二關「文法：要是、與其」（2026-12-28）：jpg21 上完才解鎖，綜合練習要二十二關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg22 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg22': errs.append('上完 jpg21 後目前關卡應該是 jpg22')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg22\"]') || document.querySelector('[data-u=\"jpg22\"]').classList.contains('lock')"): errs.append('jpg22 should unlock after jpg21'); raise Stop
    await pg.click('[data-u="jpg22"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg22"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg22 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '遅（おく）れようものなら' not in gt or '戻（もど）れるものなら' not in gt or '必要（ひつよう）とあれば' not in gt or '負（ま）けるくらいなら' not in gt or '技術（ぎじゅつ）をもってすれば' not in gt or '延伸閱讀' not in gt: errs.append('jpg22 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg22 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg22 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg22 lesson has no question'); raise Stop
    await lesson('jpg22', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 23)]] != [1] * 22: errs.append('jpg22 progress not saved: %r' % st.get('crowns'))
    # 第二十三關「文法：下場、地步」（2026-12-28）：jpg22 上完才解鎖，綜合練習要二十三關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg23 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg23': errs.append('上完 jpg22 後目前關卡應該是 jpg23')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg23\"]') || document.querySelector('[data-u=\"jpg23\"]').classList.contains('lock')"): errs.append('jpg23 should unlock after jpg22'); raise Stop
    await pg.click('[data-u="jpg23"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg23"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg23 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '休（やす）む始末だ' not in gt or '行（い）かずじまい' not in gt or '合意（ごうい）に至る' not in gt or '部長（ぶちょう）に至っては' not in gt or '迷（まよ）ったあげく' not in gt or '延伸閱讀' not in gt: errs.append('jpg23 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg23 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg23 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg23 lesson has no question'); raise Stop
    await lesson('jpg23', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 24)]] != [1] * 23: errs.append('jpg23 progress not saved: %r' % st.get('crowns'))
    # 第二十四關「文法：撇開、又不是」（2026-12-28）：jpg23 上完才解鎖，綜合練習要二十四關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg24 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg24': errs.append('上完 jpg23 後目前關卡應該是 jpg24')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg24\"]') || document.querySelector('[data-u=\"jpg24\"]').classList.contains('lock')"): errs.append('jpg24 should unlock after jpg23'); raise Stop
    await pg.click('[data-u="jpg24"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg24"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg24 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '冗談（じょうだん）はさておき' not in gt or '見（み）た目（め）はともかく' not in gt or '赤（あか）ちゃんならいざ知らず' not in gt or '一度（いちど）ならまだしも' not in gt or '子供（こども）じゃあるまいし' not in gt or '延伸閱讀' not in gt: errs.append('jpg24 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg24 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg24 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg24 lesson has no question'); raise Stop
    await lesson('jpg24', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 25)]] != [1] * 24: errs.append('jpg24 progress not saved: %r' % st.get('crowns'))
    # 第二十五關「文法：相比、相反」（2026-12-29）：jpg24 上完才解鎖，綜合練習要二十五關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg25 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg25': errs.append('上完 jpg24 後目前關卡應該是 jpg25')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg25\"]') || document.querySelector('[data-u=\"jpg25\"]').classList.contains('lock')"): errs.append('jpg25 should unlock after jpg24'); raise Stop
    await pg.click('[data-u="jpg25"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg25"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg25 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '兄（あに）にひきかえ' not in gt or '以前（いぜん）にもまして' not in gt or '予想（よそう）に反して' not in gt or '外向的（がいこうてき）なのに対して' not in gt or '先月（せんげつ）に比べて' not in gt or '延伸閱讀' not in gt: errs.append('jpg25 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg25 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg25 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg25 lesson has no question'); raise Stop
    await lesson('jpg25', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 26)]] != [1] * 25: errs.append('jpg25 progress not saved: %r' % st.get('crowns'))
    # 第二十六關「文法：只好、罷了」（2026-12-29）：jpg25 上完才解鎖，綜合練習要二十六關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg26 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg26': errs.append('上完 jpg25 後目前關卡應該是 jpg26')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg26\"]') || document.querySelector('[data-u=\"jpg26\"]').classList.contains('lock')"): errs.append('jpg26 should unlock after jpg25'); raise Stop
    await pg.click('[data-u="jpg26"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg26"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg26 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '歩（ある）いて帰（かえ）るまでだ' not in gt or '答（こた）えたまでだ' not in gt or '使（つか）わなければそれまでだ' not in gt or '帰るよりほかない' not in gt or 'うわさにすぎない' not in gt or '延伸閱讀' not in gt: errs.append('jpg26 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg26 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg26 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg26 lesson has no question'); raise Stop
    await lesson('jpg26', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 27)]] != [1] * 26: errs.append('jpg26 progress not saved: %r' % st.get('crowns'))
    # 第二十七關「文法：衷心、忍不住」（2026-12-29）：jpg26 上完才解鎖，綜合練習要二十七關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg27 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg27': errs.append('上完 jpg26 後目前關卡應該是 jpg27')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg27\"]') || document.querySelector('[data-u=\"jpg27\"]').classList.contains('lock')"): errs.append('jpg27 should unlock after jpg26'); raise Stop
    await pg.click('[data-u="jpg27"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg27"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg27 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '成功（せいこう）を祈（いの）ってやまない' not in gt or '言（い）ってはばからない' not in gt or '気（き）になってならない' not in gt or '笑（わら）わずにはいられない' not in gt or '嬉（うれ）しい限りだ' not in gt or '延伸閱讀' not in gt: errs.append('jpg27 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg27 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg27 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg27 lesson has no question'); raise Stop
    await lesson('jpg27', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 28)]] != [1] * 27: errs.append('jpg27 progress not saved: %r' % st.get('crowns'))
    # 第二十八關「文法：藉口、契機」（2026-12-29）：jpg27 上完才解鎖，綜合練習要二十八關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg28 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg28': errs.append('上完 jpg27 後目前關卡應該是 jpg28')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg28\"]') || document.querySelector('[data-u=\"jpg28\"]').classList.contains('lock')"): errs.append('jpg28 should unlock after jpg27'); raise Stop
    await pg.click('[data-u="jpg28"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg28"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg28 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '出張（しゅっちょう）にかこつけて' not in gt or '先生（せんせい）がいないのをいいことに' not in gt or '仕事（しごと）にかまけて' not in gt or '転職（てんしょく）を機に' not in gt or '友人（ゆうじん）の誘（さそ）いをきっかけに' not in gt or '延伸閱讀' not in gt: errs.append('jpg28 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg28 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg28 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg28 lesson has no question'); raise Stop
    await lesson('jpg28', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 29)]] != [1] * 28: errs.append('jpg28 progress not saved: %r' % st.get('crowns'))
    # 第二十九關「文法：不經意、任憑」（2026-12-30）：jpg28 上完才解鎖，綜合練習要二十九關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg29 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg29': errs.append('上完 jpg28 後目前關卡應該是 jpg29')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg29\"]') || document.querySelector('[data-u=\"jpg29\"]').classList.contains('lock')"): errs.append('jpg29 should unlock after jpg28'); raise Stop
    await pg.click('[data-u="jpg29"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg29"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg29 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '見（み）るともなく見る' not in gt or 'どこからともなく' not in gt or '涙（なみだ）ながらに' not in gt or '気（き）の向（む）くままに' not in gt or '電気（でんき）をつけたまま' not in gt or '延伸閱讀' not in gt: errs.append('jpg29 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg29 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg29 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg29 lesson has no question'); raise Stop
    await lesson('jpg29', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 30)]] != [1] * 29: errs.append('jpg29 progress not saved: %r' % st.get('crowns'))
    # 第三十關「文法：處境、時機」（2026-12-30）：jpg29 上完才解鎖，綜合練習要三十關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg30 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg30': errs.append('上完 jpg29 後目前關卡應該是 jpg30')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg30\"]') || document.querySelector('[data-u=\"jpg30\"]').classList.contains('lock')"): errs.append('jpg30 should unlock after jpg29'); raise Stop
    await pg.click('[data-u="jpg30"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg30"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg30 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or 'この非常時（ひじょうじ）にあって' not in gt or '四十歳（よんじゅっさい）にして初（はじ）めて' not in gt or '猫（ねこ）を飼（か）ってからというもの' not in gt or 'お忙（いそが）しいところを' not in gt or '大講堂（だいこうどう）において' not in gt or '延伸閱讀' not in gt: errs.append('jpg30 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg30 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg30 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg30 lesson has no question'); raise Stop
    await lesson('jpg30', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 31)]] != [1] * 30: errs.append('jpg30 progress not saved: %r' % st.get('crowns'))
    # 第三十一關「文法：雖說、哪怕」（2026-12-30）：jpg30 上完才解鎖，綜合練習要三十一關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg31 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg31': errs.append('上完 jpg30 後目前關卡應該是 jpg31')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg31\"]') || document.querySelector('[data-u=\"jpg31\"]').classList.contains('lock')"): errs.append('jpg31 should unlock after jpg30'); raise Stop
    await pg.click('[data-u="jpg31"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg31"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg31 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or 'ベテランの医者（いしゃ）といえども' not in gt or '一目（ひとめ）なりとも' not in gt or '言（い）わずとも' not in gt or '合格（ごうかく）したとはいえ' not in gt or '一秒（いちびょう）たりとも' not in gt or '延伸閱讀' not in gt: errs.append('jpg31 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg31 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg31 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg31 lesson has no question'); raise Stop
    await lesson('jpg31', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 32)]] != [1] * 31: errs.append('jpg31 progress not saved: %r' % st.get('crowns'))
    # 第三十二關「文法：不是不、未必」（2026-12-30）：jpg32 上完才解鎖，綜合練習要三十二關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg32 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg32': errs.append('上完 jpg31 後目前關卡應該是 jpg32')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg32\"]') || document.querySelector('[data-u=\"jpg32\"]').classList.contains('lock')"): errs.append('jpg32 should unlock after jpg31'); raise Stop
    await pg.click('[data-u="jpg32"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg32"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg32 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '間（ま）に合（あ）わないものでもない' not in gt or '気（き）がしなくもない' not in gt or '食（た）べられないことはない' not in gt or '正（ただ）しいとは限らない' not in gt or '高（たか）ければいいというものでもない' not in gt or '延伸閱讀' not in gt: errs.append('jpg32 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg32 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg32 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg32 lesson has no question'); raise Stop
    await lesson('jpg32', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 33)]] != [1] * 32: errs.append('jpg32 progress not saved: %r' % st.get('crowns'))
    # 第三十三關「文法：應該、不可」（2026-12-30）：jpg33 上完才解鎖，綜合練習要三十三關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg33 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg33': errs.append('上完 jpg32 後目前關卡應該是 jpg33')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg33\"]') || document.querySelector('[data-u=\"jpg33\"]').classList.contains('lock')"): errs.append('jpg33 should unlock after jpg32'); raise Stop
    await pg.click('[data-u="jpg33"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg33"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg33 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '評価（ひょうか）されてしかるべきだ' not in gt or '芝生（しばふ）に入（はい）るべからず' not in gt or '許（ゆる）すべからざる行為（こうい）' not in gt or '確認（かくにん）するに越したことはない' not in gt or '約束（やくそく）は守（まも）るべきだ' not in gt or '延伸閱讀' not in gt: errs.append('jpg33 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg33 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg33 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg33 lesson has no question'); raise Stop
    await lesson('jpg33', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 34)]] != [1] * 33: errs.append('jpg33 progress not saved: %r' % st.get('crowns'))
    # 第三十四關「文法：多達、大概」（2026-12-31）：jpg34 上完才解鎖，綜合練習要三十四關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg34 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg34': errs.append('上完 jpg33 後目前關卡應該是 jpg34')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg34\"]') || document.querySelector('[data-u=\"jpg34\"]').classList.contains('lock')"): errs.append('jpg34 should unlock after jpg33'); raise Stop
    await pg.click('[data-u="jpg34"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg34"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg34 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '10キロからある荷物（にもつ）' not in gt or '100万円（ひゃくまんえん）からする時計（とけい）' not in gt or '1万人（いちまんにん）からの観客（かんきゃく）' not in gt or 'バスで15分（じゅうごふん）といったところだ' not in gt or '山（やま）というより丘（おか）といったところだ' not in gt or '延伸閱讀' not in gt: errs.append('jpg34 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg34 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg34 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg34 lesson has no question'); raise Stop
    await lesson('jpg34', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 35)]] != [1] * 34: errs.append('jpg34 progress not saved: %r' % st.get('crowns'))
    # 第三十五關「文法：抱怨、傻眼」（2026-12-31）：jpg35 上完才解鎖，綜合練習要三十五關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg35 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg35': errs.append('上完 jpg34 後目前關卡應該是 jpg35')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg35\"]') || document.querySelector('[data-u=\"jpg35\"]').classList.contains('lock')"): errs.append('jpg35 should unlock after jpg34'); raise Stop
    await pg.click('[data-u="jpg35"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg35"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg35 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or 'うちの兄（あに）ときたら' not in gt or '人（ひと）をからかうにもほどがある' not in gt or 'こう暑（あつ）くてはかなわない' not in gt or '彼（かれ）が遅刻（ちこく）するとは' not in gt or '寒（さむ）さといったらない' not in gt or '延伸閱讀' not in gt: errs.append('jpg35 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg35 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg35 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg35 lesson has no question'); raise Stop
    await lesson('jpg35', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 36)]] != [1] * 35: errs.append('jpg35 progress not saved: %r' % st.get('crowns'))
    # 第三十六關「文法：來回、遲早」（2026-12-31）：jpg36 上完才解鎖，綜合練習要三十六關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg36 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg36': errs.append('上完 jpg35 後目前關卡應該是 jpg36')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg36\"]') || document.querySelector('[data-u=\"jpg36\"]').classList.contains('lock')"): errs.append('jpg36 should unlock after jpg35'); raise Stop
    await pg.click('[data-u="jpg36"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg36"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg36 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '行（い）きつ戻（もど）りつ' not in gt or '書（か）いては消（け）し' not in gt or '遅（おそ）かれ早（はや）かれ' not in gt or '行（い）こうか行くまいか' not in gt or '降（ふ）ろうが降るまいが' not in gt or '延伸閱讀' not in gt: errs.append('jpg36 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg36 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg36 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg36 lesson has no question'); raise Stop
    await lesson('jpg36', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 37)]] != [1] * 36: errs.append('jpg36 progress not saved: %r' % st.get('crowns'))
    # 第三十七關「文法：不必、比不上」（2026-12-31）：jpg37 上完才解鎖，綜合練習要三十七關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg37 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg37': errs.append('上完 jpg36 後目前關卡應該是 jpg37')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg37\"]') || document.querySelector('[data-u=\"jpg37\"]').classList.contains('lock')"): errs.append('jpg37 should unlock after jpg36'); raise Stop
    await pg.click('[data-u="jpg37"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg37"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg37 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '驚（おどろ）くには当たらない' not in gt or 'ご心配（しんぱい）には及びません' not in gt or '足元（あしもと）にも及ばない' not in gt or '言（い）うまでもない' not in gt or '急（いそ）ぐことはない' not in gt or '延伸閱讀' not in gt: errs.append('jpg37 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg37 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg37 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg37 lesson has no question'); raise Stop
    await lesson('jpg37', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 38)]] != [1] * 37: errs.append('jpg37 progress not saved: %r' % st.get('crowns'))
    # 第三十八關「文法：不惜、不顧」（2027-01-01）：jpg38 上完才解鎖，綜合練習要三十八關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg38 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg38': errs.append('上完 jpg37 後目前關卡應該是 jpg38')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg38\"]') || document.querySelector('[data-u=\"jpg38\"]').classList.contains('lock')"): errs.append('jpg38 should unlock after jpg37'); raise Stop
    await pg.click('[data-u="jpg38"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg38"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg38 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '嘘（うそ）をついてまで' not in gt or '訴訟（そしょう）も辞さない' not in gt or '危険（きけん）を顧みず' not in gt or '苦労（くろう）をいとわない' not in gt or '怪我（けが）をものともせず' not in gt or '延伸閱讀' not in gt: errs.append('jpg38 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg38 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg38 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg38 lesson has no question'); raise Stop
    await lesson('jpg38', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 39)]] != [1] * 38: errs.append('jpg38 progress not saved: %r' % st.get('crowns'))
    # 第三十九關「文法：加上、攸關」（2027-01-01）：jpg39 上完才解鎖，綜合練習要三十九關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg39 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg39': errs.append('上完 jpg38 後目前關卡應該是 jpg39')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg39\"]') || document.querySelector('[data-u=\"jpg39\"]').classList.contains('lock')"): errs.append('jpg39 should unlock after jpg38'); raise Stop
    await pg.click('[data-u="jpg39"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg39"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg39 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '景色（けしき）と料理（りょうり）が相まって' not in gt or '命（いのち）にかかわる病気' not in gt or '天候（てんこう）にかかわらず' not in gt or '基本料金（きほんりょうきん）に加えて' not in gt or '歴史（れきし）に関する本' not in gt or '延伸閱讀' not in gt: errs.append('jpg39 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg39 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg39 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg39 lesson has no question'); raise Stop
    await lesson('jpg39', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 40)]] != [1] * 39: errs.append('jpg39 progress not saved: %r' % st.get('crowns'))
    # 第四十關「文法：正是、不外乎」（2027-01-01）：jpg40 上完才解鎖，綜合練習要四十關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg40 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg40': errs.append('上完 jpg39 後目前關卡應該是 jpg40')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg40\"]') || document.querySelector('[data-u=\"jpg40\"]').classList.contains('lock')"): errs.append('jpg40 should unlock after jpg39'); raise Stop
    await pg.click('[data-u="jpg40"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg40"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg40 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or 'これが奇跡（きせき）でなくてなんだろう' not in gt or '時間（じかん）の無駄（むだ）以外の何ものでもない' not in gt or '努力（どりょく）の結果（けっか）にほかならない' not in gt or 'それが親（おや）というものだ' not in gt or 'うわさにすぎない' not in gt or '延伸閱讀' not in gt: errs.append('jpg40 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg40 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg40 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg40 lesson has no question'); raise Stop
    await lesson('jpg40', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 41)]] != [1] * 40: errs.append('jpg40 progress not saved: %r' % st.get('crowns'))
    # 第四十一關「文法：由於、正因為」（2027-01-01）：jpg41 上完才解鎖，綜合練習要四十一關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg41 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg41': errs.append('上完 jpg40 後目前關卡應該是 jpg41')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg41\"]') || document.querySelector('[data-u=\"jpg41\"]').classList.contains('lock')"): errs.append('jpg41 should unlock after jpg40'); raise Stop
    await pg.click('[data-u="jpg41"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg41"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg41 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '人手不足（ひとでぶそく）ゆえに' not in gt or '初心者（しょしんしゃ）ゆえのミス' not in gt or '改装中（かいそうちゅう）につき' not in gt or '心配（しんぱい）のあまり' not in gt or '元（もと）教師（きょうし）だけに' not in gt or '延伸閱讀' not in gt: errs.append('jpg41 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg41 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg41 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg41 lesson has no question'); raise Stop
    await lesson('jpg41', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 42)]] != [1] * 41: errs.append('jpg41 progress not saved: %r' % st.get('crowns'))
    # 第四十二關「文法：搶先、前夕」（2027-01-02）：jpg42 上完才解鎖，綜合練習要四十二關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg42 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg42': errs.append('上完 jpg41 後目前關卡應該是 jpg42')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg42\"]') || document.querySelector('[data-u=\"jpg42\"]').classList.contains('lock')"): errs.append('jpg42 should unlock after jpg41'); raise Stop
    await pg.click('[data-u="jpg42"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg42"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg42 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '他社（たしゃ）に先駆けて' not in gt or '大事（だいじ）な試験（しけん）を控えて' not in gt or '工事（こうじ）に先立って' not in gt or '卒業（そつぎょう）に際して' not in gt or 'にあたって' not in gt or '延伸閱讀' not in gt: errs.append('jpg42 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg42 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg42 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg42 lesson has no question'); raise Stop
    await lesson('jpg42', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 43)]] != [1] * 42: errs.append('jpg42 progress not saved: %r' % st.get('crowns'))
    # 第四十三關「文法：如同、區區」（2027-01-02）：jpg43 上完才解鎖，綜合練習要四十三關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg43 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg43': errs.append('上完 jpg42 後目前關卡應該是 jpg43')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg43\"]') || document.querySelector('[data-u=\"jpg43\"]').classList.contains('lock')"): errs.append('jpg43 should unlock after jpg42'); raise Stop
    await pg.click('[data-u="jpg43"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg43"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg43 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '山（やま）のごとく' not in gt or '子供（こども）のごとき笑顔（えがお）' not in gt or 'ごとし' not in gt or '新人（しんじん）ごとき' not in gt or '知（し）らないかのように' not in gt or '延伸閱讀' not in gt: errs.append('jpg43 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg43 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg43 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg43 lesson has no question'); raise Stop
    await lesson('jpg43', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 44)]] != [1] * 43: errs.append('jpg43 progress not saved: %r' % st.get('crowns'))
    # 第四十四關「文法：了事、免不了」（2027-01-02）：jpg44 上完才解鎖，綜合練習要四十四關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg44 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg44': errs.append('上完 jpg43 後目前關卡應該是 jpg44')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg44\"]') || document.querySelector('[data-u=\"jpg44\"]').classList.contains('lock')"): errs.append('jpg44 should unlock after jpg43'); raise Stop
    await pg.click('[data-u="jpg44"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg44"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg44 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '千円（せんえん）で済む' not in gt or '行（い）かずに済んだ' not in gt or '罰金（ばっきん）では済まない' not in gt or '謝（あやま）って済む問題ではない' not in gt or '謝（あやま）らずにはすまない' not in gt or '延伸閱讀' not in gt: errs.append('jpg44 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg44 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg44 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg44 lesson has no question'); raise Stop
    await lesson('jpg44', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 45)]] != [1] * 44: errs.append('jpg44 progress not saved: %r' % st.get('crowns'))
    # 第四十五關「文法：就算、依我看」（2027-01-02）：jpg45 上完才解鎖，綜合練習要四十五關都上過才打開
    if await pg.query_selector('[data-sec-go="0"]:not(.lock)'): errs.append('jpg45 還沒上，文法單元綜合練習不該打開')
    if await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'jpg45': errs.append('上完 jpg44 後目前關卡應該是 jpg45')
    if await pg.evaluate("!document.querySelector('[data-u=\"jpg45\"]') || document.querySelector('[data-u=\"jpg45\"]').classList.contains('lock')"): errs.append('jpg45 should unlock after jpg44'); raise Stop
    await pg.click('[data-u="jpg45"]'); await pg.wait_for_timeout(150); await pg.click('[data-start="jpg45"]'); await pg.wait_for_timeout(300)
    if not await pg.query_selector('#gS.on'): errs.append('jpg45 guide not shown on first lesson'); raise Stop
    gt = await pg.text_content('#gB')
    if '句型與接續' not in gt or '専門家（せんもんか）にしたところで' not in gt or '私（わたし）に言わせれば' not in gt or '親（おや）にしたら' not in gt or '急（いそ）いだところで' not in gt or '延伸閱讀' not in gt: errs.append('jpg45 教學缺少句型與接續或延伸閱讀')
    if any(w in gt for w in ('程式碼', '模板', 'LeetCode', '執行結果')): errs.append('jpg45 教學不能出現程式相關字眼')
    if await pg.evaluate("document.querySelector('#gB').scrollWidth > document.querySelector('#gB').clientWidth + 1"): errs.append('jpg45 教學在 375 寬要左右捲動')
    await pg.click('#gStart'); await pg.wait_for_timeout(200)
    if not (await pg.text_content('#lbody .q')): errs.append('jpg45 lesson has no question'); raise Stop
    await lesson('jpg45', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    st = await pg.evaluate("JSON.parse(localStorage.getItem('duck-dojo-v1'))")
    if [(st.get('crowns') or {}).get(k) for k in ['jpg%d' % i for i in range(1, 46)]] != [1] * 45: errs.append('jpg45 progress not saved: %r' % st.get('crowns'))
    # 四十五關都上過後，「文法」單元綜合練習打開：說明不能重複「文法：文法：」、日文課沒有辨識模式題就不提，走完一堂混合課
    if await pg.query_selector('[data-sec-go="0"].lock'): errs.append('日文 N1 文法單元綜合練習應該打開')
    await pg.click('[data-sec-go="0"]'); await pg.wait_for_timeout(150)
    mt = await pg.evaluate("document.querySelector('#uP').innerText")
    # 每一關的關卡名（拿掉「文法：」）都要出現在說明裡；用迴圈比對 _U，新增關卡不用再手動接條件
    miss = [n for u, n in _U.items() if u.startswith('jpg') and n.replace('文法：', '', 1) not in mt]
    if '文法：文法' in mt or '辨識模式' in mt or miss: errs.append('日文 N1 綜合練習說明不對：少了 %r；%s' % (miss, mt[:120]))
    await pg.click('[data-sec-start="0"]'); await pg.wait_for_timeout(300)
    await lesson('jpsec', [])
    await pg.click('#check'); await pg.wait_for_timeout(200)
    # 回報表單：日文課的原因要寫「日文句子或讀音有錯」，不是程式碼
    await pg.evaluate("() => { runQs([QL().find(q => q[1] === 'fill')], {}); pick(0); check(); reportSheet(); }")
    rp = await pg.text_content('#uP')
    if '日文句子或讀音有錯' not in rp or '程式碼' in rp: errs.append('日文 N1 回報原因不對：' + rp[:80])
    await pg.evaluate("() => { document.getElementById('uS').classList.remove('on'); closeLesson(); }")
    await pg.click('#langB'); await pg.click('[data-course="algo"][data-lang="py"]'); await pg.wait_for_timeout(200)
    if (await pg.text_content('#langT')).strip() != 'Python' or await pg.evaluate("(document.querySelector('.nb.cur')||{dataset:{}}).dataset.u") != 'two':
        errs.append('切回演算法後應該是 Python、目前關卡雙指針')

async def startlbl(b, pg, errs):
    """首頁「開始」標籤不能壓到別的關卡"""
    # 2026-12-26 發現：目前關卡上方的「開始」標籤往上凸，會壓到上一關的名稱和星星（日文 N1 第 14、15 關）。
    # 每門課逐一把「目前關卡」設成每一關（前面的關都給 1 顆星），量「開始」標籤和路線上其他元素（關卡名、星星、按鈕、單元分隔）有沒有重疊
    await pg.goto('file://' + sys.argv[2]); await pg.wait_for_timeout(300)
    for course in ('algo', 'sql', 'xl', 'n1'):
        await pg.evaluate("""(c) => localStorage.setItem('duck-dojo-v1', JSON.stringify({days: {'2026-01-01': 1}, xp: 40, lang: 'cpp', course: c}))""", course)
        await pg.reload(); await pg.wait_for_timeout(150)
        units = await pg.evaluate("""() => [...document.querySelectorAll('#path .nb[data-u]')].map(e => e.dataset.u)""")
        if len(units) < 5: errs.append(f'{course} 路線上的關卡太少：{units}'); raise Stop
        for n in range(len(units)):
            await pg.evaluate("""([c, us, n]) => { const cr = {}; us.slice(0, n).forEach(u => cr[u] = 1);
                localStorage.setItem('duck-dojo-v1', JSON.stringify({days: {'2026-01-01': 1}, xp: 40, lang: 'cpp', course: c, crowns: cr})); }""", [course, units, n])
            await pg.reload(); await pg.wait_for_timeout(120)
            hit = await pg.evaluate("""() => { const s = document.querySelector('#path .start'); if (!s) return 'no-start';
              const r = s.getBoundingClientRect(), own = s.closest('.node');
              for (const e of document.querySelectorAll('#path .nl, #path .crowns, #path .nb, #path .secdiv, #path .small')) {
                if (own.contains(e)) continue; const q = e.getBoundingClientRect(); if (!q.width || !q.height) continue;
                if (r.left < q.right && q.left < r.right && r.top < q.bottom && q.top < r.bottom) return (e.textContent || e.className).trim().slice(0, 20); }
              return ''; }""")
            if hit == 'no-start': errs.append(f'{course} 第 {n+1} 關是目前關卡卻沒有「開始」標籤')
            elif hit: errs.append(f'{course} 第 {n+1} 關的「開始」標籤壓到了：{hit}')
            if len(errs) > 5: raise Stop
GROUPS = [sql, excel, algo4, algo2, algo1, algo3, width, home, n1, startlbl]   # 久的排前面
async def main():
    only = sys.argv[3:]
    groups = [g for g in GROUPS if not only or g.__name__ in only]
    if not groups: print('沒有這個情境：', only, '，可以用的：', [g.__name__ for g in GROUPS]); sys.exit(1)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=sys.argv[1]); sem = asyncio.Semaphore(PAGES)
        async def one(g):
            async with sem:
                t = time.time(); errs = []
                pg = await b.new_page(viewport={'width': 375, 'height': 760}); pg.on('pageerror', lambda e: errs.append('JS 錯誤：' + str(e)))
                try: await g(b, pg, errs)
                except Stop: pass
                except Exception as ex: errs.append(f'測試中斷：{type(ex).__name__} {ex}')
                if errs: await pg.screenshot(path=f'/tmp/_duck_fail_{g.__name__}.png')
                await pg.close()
                return g.__name__, errs, time.time() - t
        res = await asyncio.gather(*(one(g) for g in groups))
        await b.close()
    print('情境：' + '、'.join(f'{n} {s:.0f} 秒' for n, _, s in res))
    bad = [(n, e) for n, e, _ in res if e]
    for n, e in bad: print(f'FAIL {n}（截圖 /tmp/_duck_fail_{n}.png）：', e)
    if bad: sys.exit(1)
    print(f'browser smoke OK（{len(res)} 個情境' + ('）' if not only else '，只跑了一部分）'))
if __name__ == '__main__': asyncio.run(main())
