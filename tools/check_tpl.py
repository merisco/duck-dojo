#!/usr/bin/env python3
"""演算法教學的進階段落（guide.json 的 tpl2／tpl3）：把 C++／Python 程式碼接上下面的測試外框，實際編譯（g++ 加 ASan／UBSan）／執行，
輸出要和預期一致。新增或修改有外框的進階段落時，要在 HARNESS 補上或更新外框與預期輸出（教學步驟裡寫的數字要和這裡一致）。
用法：python3 tools/check_tpl.py"""
import json, pathlib, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parent.parent
G = json.loads((root/'guide.json').read_text())
CPP_HEAD = '#include <bits/stdc++.h>\nusing namespace std;\n'
# (關卡, 段落, 語言): (程式碼前面, 程式碼後面, 預期輸出)
HARNESS = {
    ('graph', 'tpl2', 'cpp'): (CPP_HEAD, '\nint main() { vector<vector<int>> a = {{0,0,0},{1,1,0},{0,0,0}}, b = {{0,1},{1,0}}, c(3, vector<int>(3, 0)), d = {{1}};\n'
                               '    cout << bfs(a) << " " << bfs(b) << " " << bfs(c) << " " << bfs(d) << "\\n"; }\n', '4 -1 4 -1'),
    ('graph', 'tpl2', 'py'): ('from collections import deque\n', '\nprint(bfs([[0,0,0],[1,1,0],[0,0,0]]), bfs([[0,1],[1,0]]), bfs([[0] * 3 for _ in range(3)]), bfs([[1]]))\n', '4 -1 4 -1'),
    ('graph', 'tpl3', 'cpp'): (CPP_HEAD, '\nint main() { vector<vector<int>> e1 = {{0,1},{0,2},{1,3},{2,3}}, e2 = {{0,1},{1,0}};\n'
                               '    for (int x : topo(4, e1)) cout << x << " ";\n    cout << "| " << topo(2, e2).size() << "\\n"; }\n', '0 1 2 3 | 0'),
    ('graph', 'tpl3', 'py'): ('from collections import deque\n', '\nprint(*topo(4, [(0, 1), (0, 2), (1, 3), (2, 3)]), "|", len(topo(2, [(0, 1), (1, 0)])))\n', '0 1 2 3 | 0'),
}
err = []
with tempfile.TemporaryDirectory() as d:
    for (u, part, lang), (pre, post, want) in HARNESS.items():
        code = ((G.get(u) or {}).get(part) or {}).get(lang)
        tag = f'{u} {part} {lang}'
        if not code: err.append(f'{tag}: guide.json 找不到這段程式碼'); continue
        src = pre + code + '\n' + post
        if lang == 'cpp':
            f = pathlib.Path(d)/'a.cpp'; f.write_text(src)
            c = subprocess.run(['g++', '-std=c++17', '-Wall', '-fsanitize=address,undefined', '-o', str(pathlib.Path(d)/'a'), str(f)], capture_output=True, text=True)
            if c.returncode: err.append(f'{tag}: 編譯失敗\n{c.stderr[-800:]}'); continue
            r = subprocess.run([str(pathlib.Path(d)/'a')], capture_output=True, text=True, timeout=20)
        else:
            f = pathlib.Path(d)/'a.py'; f.write_text(src)
            r = subprocess.run([sys.executable, str(f)], capture_output=True, text=True, timeout=20)
        out = r.stdout.strip()
        if r.returncode or out != want: err.append(f'{tag}: 輸出 {out!r}（預期 {want!r}）{r.stderr[-400:]}')
        else: print(f'{tag}: {out}')
if err: print('\n'.join(err)); sys.exit(1)
print('OK')
