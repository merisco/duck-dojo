"""實際編譯／執行一段 C++ 或 Python，回傳 (狀態, 輸出)：狀態 ok／compile／runtime／timeout。
check_fade.py（挖空練習）和 check_var.py（難度 3 變化題）共用，兩邊的編譯選項與判定才會一樣。"""
import hashlib, os, pathlib, re, subprocess, tempfile
tmp = pathlib.Path(tempfile.mkdtemp(prefix='duck_run_'))
# 範例都用 #include <bits/stdc++.h>，每次重新解析要 1 秒多；先做成預編譯標頭（編譯選項要完全相同 g++ 才會用），
# 每個選項的編譯時間約剩三分之一。範例原本的 #include 還在，所以程式內容與檢查結果不變；做不出來就照原本的方式編譯
CXX = ['-std=c++17', '-O0', '-fsanitize=address,undefined', '-fno-sanitize-recover=all']
PCH = []
def make_pch():
    h = tmp/'pch.h'; h.write_text('#include <bits/stdc++.h>\n')
    r = subprocess.run(['g++', *CXX, '-x', 'c++-header', '-o', str(h) + '.gch', str(h)], capture_output=True, text=True)
    PCH[:] = ['-include', str(h)] if r.returncode == 0 else []

def run(lang, code):
    h = hashlib.sha1((lang + code).encode()).hexdigest()[:16]
    d = tmp/h; d.mkdir(exist_ok=True)
    try:
        if lang == 'cpp':
            (d/'a.cpp').write_text(code)
            c = subprocess.run(['g++', *CXX, *(PCH if re.match(r'#include <bits/stdc\+\+\.h>\n', code) else []), '-o', str(d/'a'), str(d/'a.cpp')], capture_output=True, text=True, timeout=120)
            if c.returncode: return 'compile', c.stderr.strip().split('\n')[0][:160]
            r = subprocess.run([str(d/'a')], capture_output=True, text=True, timeout=2, env={**os.environ, 'ASAN_OPTIONS': 'detect_leaks=0'})
        else:
            (d/'a.py').write_text(code)
            r = subprocess.run(['python3', '-I', str(d/'a.py')], capture_output=True, text=True, timeout=2)
    except subprocess.TimeoutExpired:
        return 'timeout', '超過 2 秒（無窮迴圈）'
    if r.returncode:
        last = [l for l in r.stderr.strip().split('\n') if l.strip()]
        msg = next((l for l in last if 'ERROR' in l or 'runtime error' in l), last[-1] if last else '')
        return 'runtime', (r.stdout.strip() + ' ｜ ' if r.stdout.strip() else '') + msg.strip()[:160]
    return 'ok', r.stdout.strip()
