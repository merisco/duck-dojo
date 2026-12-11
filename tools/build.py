#!/usr/bin/env python3
"""由 src/web.html＋questions.json 產生 dist/web.html（網頁版）與 core.js（Scriptable 主程式）。
用法：python3 tools/validate.py && python3 tools/build.py"""
import re, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
qs = json.loads((root/'questions.json').read_text())
h = (root/'src/web.html').read_text()
assert h.count('__QUESTIONS__') == 1
qjs = '[\n' + ',\n'.join(json.dumps(q, ensure_ascii=False) for q in qs) + '\n]'
h = h.replace('__QUESTIONS__', qjs.replace('</', '<\\/'))
h = h.replace('__GUIDE__', json.dumps(json.loads((root/'guide.json').read_text()), ensure_ascii=False).replace('</', '<\\/'))
import datetime
BUILD = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M')
# 最新一段更新紀錄（CHANGELOG.md 第一個 ## 段落的前 4 條）
NEWS, _sec = [], 0
for line in (root/'CHANGELOG.md').read_text().splitlines():
    if line.startswith('## '):
        _sec += 1
        if _sec > 1: break
    elif _sec == 1 and line.startswith('- '):
        NEWS.append(line[2:].strip())
NEWS = NEWS[:4]
h = h.replace('__BUILD__', BUILD).replace('__NEWS__', json.dumps(NEWS, ensure_ascii=False))
(root/'dist').mkdir(exist_ok=True)
(root/'dist/web.html').write_text(h)
def rep(a, b):
    global h
    assert a in h, a[:60]
    h = h.replace(a, b, 1)
rep("try{const v=JSON.parse(localStorage.getItem(LS)||'null');if(v&&v.days)S={...S,...v}}catch(e){}",
    "try{const v=JSON.parse(localStorage.getItem(LS)||'null');if(v&&v.days)S={...S,...v}}catch(e){}\ntry{const v=window.__DUCK_STATE;if(v&&v.days)S={...S,...v}}catch(e){}\nwindow.__duckState=S;")
rep("function save(){try{localStorage.setItem(LS,JSON.stringify(S))}catch(e){}clearTimeout(saveT);if(dbRef)saveT=setTimeout(()=>dbRef.set({json:JSON.stringify(S),at:Date.now()}).catch(()=>{}),600)}",
    "function save(){window.__duckState=S;try{localStorage.setItem(LS,JSON.stringify(S))}catch(e){}clearTimeout(saveT);saveT=setTimeout(()=>{try{location.href='duck://save?d='+encodeURIComponent(JSON.stringify(S))}catch(e){}},300)}")
h, n = re.subn(r"\(async\(\)=>\{\s*try\{\s*const cl=window\.claude[\s\S]*?\}\)\(\);\n", "", h); assert n == 1
rep('<p class="mute small" id="syncNote" style="text-align:center">進度存在這台裝置</p>',
    '<label class="goal" style="justify-content:space-between;margin-top:22px"><b style="font-size:16px">每日提醒</b><select id="remind" style="font:inherit;font-weight:700;min-height:44px;border-radius:12px;border:2px solid var(--line);background:var(--bg);color:var(--ink);padding:0 10px"></select></label>\n    <label class="goal" style="justify-content:space-between;margin-top:0"><b style="font-size:16px">還沒上課<br>再提醒一次</b><select id="remind2" style="font:inherit;font-weight:700;min-height:44px;border-radius:12px;border:2px solid var(--line);background:var(--bg);color:var(--ink);padding:0 10px"><option value="1">2 小時後</option><option value="0">不用</option></select></label>\n    <p class="mute small" id="remindNote" style="text-align:center">進度存在 iCloud。今天還沒上課時，會在提醒時間通知你。</p>')
rep("applyFreeze();renderHome();",
    "{const sel=$('remind');const hs=[-1,7,8,9,12,18,19,20,21,22,23];sel.innerHTML=hs.map(x=>`<option value=\"${x}\">${x<0?'不提醒':x+':00'}</option>`).join('');sel.value=String(S.remindAt??21);const s2=$('remind2');s2.value=S.remind2===false?'0':'1';const rn=()=>{const h=S.remindAt??21,ok=h>=0&&h<=21;s2.disabled=!ok;s2.style.opacity=ok?'':'.5';$('remindNote').textContent='進度存在 iCloud。今天還沒上課時，會在提醒時間通知你'+(h<0?'。':ok&&S.remind2!==false?'；'+(h+2)+':00 還沒上課會再提醒一次。':ok?'。':'；提醒時間在 22:00 以後就不再補提醒。')};rn();sel.addEventListener('change',()=>{S.remindAt=+sel.value;save();rn();say(S.remindAt<0?'好，我不吵你。':'每天 '+S.remindAt+':00 我會來找你！')});s2.addEventListener('change',()=>{S.remind2=s2.value==='1';save();rn();say(S.remind2?'沒上課的話，2 小時後我會再來敲門！':'好，一天只提醒一次。')})}\napplyFreeze();renderHome();")
rep("<script>\n{\nconst U=[", "<script>/*__STATE__*/</script>\n<script>document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('a[target]');if(a)a.removeAttribute('target')},true)</script>\n<script>\n{\nconst U=[")
core = (root/'src/core_head.js').read_text() + "const HTML = " + json.dumps(h, ensure_ascii=False) + ";\nconst DUCK_BUILD = " + json.dumps(BUILD) + ";\nconst DUCK_NEWS = " + json.dumps(NEWS, ensure_ascii=False) + ";\n\n" + (root/'src/core_tail.js').read_text()
(root/'core.js').write_text(core)
print('questions', len(qs), '| core.js', len(core))
