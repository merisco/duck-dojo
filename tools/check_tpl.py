#!/usr/bin/env python3
"""演算法教學的進階段落（guide.json 的 tpl2／tpl3）：把 C++／Python 程式碼接上下面的測試外框，實際編譯（g++ 加 ASan／UBSan）／執行，
輸出要和預期一致。新增或修改有外框的進階段落時，要在 HARNESS 補上或更新外框與預期輸出（教學步驟裡寫的數字要和這裡一致）。
用法：python3 tools/check_tpl.py"""
import json, pathlib, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parent.parent
G = json.loads((root/'guide.json').read_text())
CPP_HEAD = '#include <bits/stdc++.h>\nusing namespace std;\n'
TREE_CPP = CPP_HEAD + 'struct TreeNode { int val; TreeNode *left, *right;\n    TreeNode(int v, TreeNode* l = nullptr, TreeNode* r = nullptr) : val(v), left(l), right(r) {} };\n'
TREE_PY = 'import math\nclass TreeNode:\n    def __init__(self, val, left=None, right=None):\n        self.val, self.left, self.right = val, left, right\n'
# (關卡, 段落, 語言): (程式碼前面, 程式碼後面, 預期輸出[, 選項])
# 選項 indent：程式碼是函式裡的片段，整段縮排幾格再接進外框
# 選項 split／mid：程式碼從 split 那一行開始是「要放進 main 的敘述」，前面放全域、中間插入 mid、後面縮排 4 格
HARNESS = {
    ('graph', 'tpl2', 'cpp'): (CPP_HEAD, '\nint main() { vector<vector<int>> a = {{0,0,0},{1,1,0},{0,0,0}}, b = {{0,1},{1,0}}, c(3, vector<int>(3, 0)), d = {{1}};\n'
                               '    cout << bfs(a) << " " << bfs(b) << " " << bfs(c) << " " << bfs(d) << "\\n"; }\n', '4 -1 4 -1'),
    ('graph', 'tpl2', 'py'): ('from collections import deque\n', '\nprint(bfs([[0,0,0],[1,1,0],[0,0,0]]), bfs([[0,1],[1,0]]), bfs([[0] * 3 for _ in range(3)]), bfs([[1]]))\n', '4 -1 4 -1'),
    ('graph', 'tpl3', 'cpp'): (CPP_HEAD, '\nint main() { vector<vector<int>> e1 = {{0,1},{0,2},{1,3},{2,3}}, e2 = {{0,1},{1,0}};\n'
                               '    for (int x : topo(4, e1)) cout << x << " ";\n    cout << "| " << topo(2, e2).size() << "\\n"; }\n', '0 1 2 3 | 0'),
    ('graph', 'tpl3', 'py'): ('from collections import deque\n', '\nprint(*topo(4, [(0, 1), (0, 2), (1, 3), (2, 3)]), "|", len(topo(2, [(0, 1), (1, 0)])))\n', '0 1 2 3 | 0'),
    # 前綴和＋雜湊表：教學的 [1, 2, 3]、k = 3 → 2；[1, 1, 1]、k = 2 → 2；有負數 [1, -1, 0]、k = 0 → 3
    ('prefix', 'tpl2', 'cpp'): (CPP_HEAD + 'int subarraySum(vector<int> nums, int k) {\n', '    return ans;\n}\nint main() { cout << subarraySum({1, 2, 3}, 3) << " " << subarraySum({1, 1, 1}, 2) << " " << subarraySum({1, -1, 0}, 0) << "\\n"; }\n', '2 2 3', {'indent': 4}),
    ('prefix', 'tpl2', 'py'): ('from collections import defaultdict\ndef subarray_sum(nums, k):\n', '    return ans\nprint(subarray_sum([1, 2, 3], 3), subarray_sum([1, 1, 1], 2), subarray_sum([1, -1, 0], 0))\n', '2 2 3', {'indent': 4}),
    # 找邊界：[1, 3, 3, 5] 找 3 → 1（教學範例）、找 4 → 3、找 6 → 4（全部都比較小）、找 0 → 0；[1, 3, 3, 3, 5] 找 4 → 4（hi = mid − 1 會錯成 3）
    ('bs', 'tpl2', 'cpp'): (CPP_HEAD + 'int firstGe(vector<int> nums, int target) {\n', '}\nint main() { vector<int> a = {1, 3, 3, 5};\n    cout << firstGe(a, 3) << " " << firstGe(a, 4) << " " << firstGe(a, 6) << " " << firstGe(a, 0) << " " << firstGe({1, 3, 3, 3, 5}, 4) << "\\n"; }\n', '1 3 4 0 4', {'indent': 4}),
    ('bs', 'tpl2', 'py'): ('def first_ge(nums, target):\n', 'a = [1, 3, 3, 5]\nprint(first_ge(a, 3), first_ge(a, 4), first_ge(a, 6), first_ge(a, 0), first_ge([1, 3, 3, 3, 5], 4))\n', '1 3 4 0 4', {'indent': 4}),
    # 驗證 BST：教學的 5(4, 6(3, 7)) 不是 → 0；2(1, 3) 是 → 1；值相同 2(2, 3)、2(1, 2) 都不是 → 0（上下界都要用 <= / >=）
    ('bst', 'tpl2', 'cpp'): (TREE_CPP, '\nint main() { TreeNode a3(3), a7(7), a6(6, &a3, &a7), a4(4), t1(5, &a4, &a6);\n'
                             '    TreeNode b1(1), b3(3), t2(2, &b1, &b3), c2(2), c3(3), t3(2, &c2, &c3), d1(1), d2(2), t4(2, &d1, &d2);\n'
                             '    cout << valid(&t1, LONG_MIN, LONG_MAX) << " " << valid(&t2, LONG_MIN, LONG_MAX) << " " << valid(&t3, LONG_MIN, LONG_MAX) << " " << valid(&t4, LONG_MIN, LONG_MAX) << "\\n"; }\n', '0 1 0 0'),
    ('bst', 'tpl2', 'py'): (TREE_PY, '\nT = TreeNode\nts = [T(5, T(4), T(6, T(3), T(7))), T(2, T(1), T(3)), T(2, T(2), T(3)), T(2, T(1), T(2))]\nprint(*[int(valid(t, -math.inf, math.inf)) for t in ts])\n', '0 1 0 0'),
    # 按大小合併：教學的 5 人、union(0,1)(1,2)(3,4)(2,0) → 2 組，0 那組有 3 人
    ('uf', 'tpl2', 'cpp'): (CPP_HEAD + 'int n = 5;\nvector<vector<int>> edges = {{0, 1}, {1, 2}, {3, 4}, {2, 0}};\nint find(int x);\n',
                            '    cout << groups << " " << sz[find(0)] << "\\n";\n}\n', '2 3',
                            {'split': '// 一開始 n 組', 'mid': 'int find(int x) { return parent[x] == x ? x : parent[x] = find(parent[x]); }\nint main() {\n    parent.resize(n); iota(parent.begin(), parent.end(), 0); sz.assign(n, 1);\n'}),
    ('uf', 'tpl2', 'py'): ('n = 5\nedges = [(0, 1), (1, 2), (3, 4), (2, 0)]\nparent = list(range(n))\n', '\nprint(groups, size[find(0)])\n', '2 3'),
    # 網格 Dijkstra：教學的兩道 9 的牆 → 11；只有一格 [[5]] → 5；[[1, 2], [3, 4]] → 7
    ('dijk', 'tpl2', 'cpp'): (CPP_HEAD, '\nint main() { vector<vector<int>> a = {{1,9,1,1,1},{1,9,1,9,1},{1,1,1,9,1}}, b = {{5}}, c = {{1,2},{3,4}};\n'
                              '    cout << minCost(a) << " " << minCost(b) << " " << minCost(c) << "\\n"; }\n', '11 5 7'),
    ('dijk', 'tpl2', 'py'): ('import heapq, math\n', '\nprint(min_cost([[1,9,1,1,1],[1,9,1,9,1],[1,1,1,9,1]]), min_cost([[5]]), min_cost([[1, 2], [3, 4]]))\n', '11 5 7'),
    # 完全背包：教學的 [1, 2, 5] 湊 5 → 4；只有 2 湊 3 → 0；湊 0 → 1
    ('knap', 'tpl2', 'cpp'): (CPP_HEAD, '\nint main() { vector<int> a = {1, 2, 5}, b = {2}, c = {7};\n    cout << change(5, a) << " " << change(3, b) << " " << change(0, c) << "\\n"; }\n', '4 0 1'),
    ('knap', 'tpl2', 'py'): ('', '\nprint(change(5, [1, 2, 5]), change(3, [2]), change(0, [7]))\n', '4 0 1'),
    # 樹狀陣列：教學的 a = [1, 3, 5, 7] → bit = 1 4 5 16、prefix(3) = 9、a[2..4] = 15；a[2] 加 7 後 a[2..4] = 22
    ('seg', 'tpl2', 'cpp'): (CPP_HEAD + 'int n = 4;\n', '\nint main() { bit.assign(n + 1, 0); int a[] = {1, 3, 5, 7};\n    for (int i = 1; i <= n; i++) add(i, a[i - 1]);\n'
                             '    for (int i = 1; i <= n; i++) cout << bit[i] << " ";\n    cout << "| " << prefix(3) << " " << rangeSum(2, 4);\n    add(2, 7);\n    cout << " | " << rangeSum(2, 4) << "\\n"; }\n', '1 4 5 16 | 9 15 | 22'),
    ('seg', 'tpl2', 'py'): ('n = 4\n', '\nfor i, x in enumerate([1, 3, 5, 7], 1):\n    add(i, x)\nprint(*bit[1:], "|", prefix(3), range_sum(2, 4), end=" | ")\nadd(2, 7)\nprint(range_sum(2, 4))\n', '1 4 5 16 | 9 15 | 22'),
    # 重複的子字串（用教學 kmp 模板的 buildLps）：abcabcabc 是、abcab 不是、aaaa 是、ab 不是
    ('kmp', 'tpl2', 'cpp'): (CPP_HEAD + G['kmp']['cpp'] + '\n', '\nint main() { for (string s : {"abcabcabc", "abcab", "aaaa", "ab"}) cout << repeated(s) << " ";\n    cout << "\\n"; }\n', '1 0 1 0'),
    ('kmp', 'tpl2', 'py'): (G['kmp']['py'] + '\n', '\nprint(*[int(repeated(s)) for s in ["abcabcabc", "abcab", "aaaa", "ab"]])\n', '1 0 1 0'),
    # 每個點都走到的最短路：教學的 4 點 → 6；2 點 → 3；只有 1 點 → 0
    ('bitdp', 'tpl2', 'cpp'): (CPP_HEAD, '\nint main() { vector<vector<int>> a = {{0,1,4,6},{1,0,2,5},{4,2,0,3},{6,5,3,0}}, b = {{0,3},{3,0}}, c = {{0}};\n'
                               '    cout << tsp(a) << " " << tsp(b) << " " << tsp(c) << "\\n"; }\n', '6 3 0'),
    ('bitdp', 'tpl2', 'py'): ('', '\nprint(tsp([[0,1,4,6],[1,0,2,5],[4,2,0,3],[6,5,3,0]]), tsp([[0, 3], [3, 0]]), tsp([[0]]))\n', '6 3 0'),
}
# 演算法關卡的進階段落都要有外框（SQL／Excel 的 tpl2 由 check_sql／check_xl 處理）
for u, v in G.items():
    for part in ('tpl2', 'tpl3'):
        for lang in ('cpp', 'py'):
            if (v.get(part) or {}).get(lang) and (u, part, lang) not in HARNESS:
                print(f'{u} {part} {lang}: 沒有測試外框，請在 tools/check_tpl.py 的 HARNESS 補上'); sys.exit(1)
err = []
with tempfile.TemporaryDirectory() as d:
    for (u, part, lang), (pre, post, want, *opt) in HARNESS.items():
        opt = opt[0] if opt else {}
        code = ((G.get(u) or {}).get(part) or {}).get(lang)
        tag = f'{u} {part} {lang}'
        if not code: err.append(f'{tag}: guide.json 找不到這段程式碼'); continue
        ind = lambda c, k: '\n'.join((' ' * k + x) if x.strip() else x for x in c.split('\n'))
        if 'split' in opt:
            i = code.find(opt['split'])
            if i < 0: err.append(f'{tag}: 找不到切開的位置 {opt["split"]!r}'); continue
            src = pre + code[:i] + '\n' + opt['mid'] + ind(code[i:], 4) + '\n' + post
        else:
            src = pre + ind(code, opt.get('indent', 0)) + '\n' + post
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
