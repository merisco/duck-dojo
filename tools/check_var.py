#!/usr/bin/env python3
"""難度 3「小變化」填空題檢查：python3 tools/check_var.py [-v] [關卡代號]

CASES 每一列：(單元, 題目裡的一段文字, {語言: 測試外框}, 正解的輸出, {語言: {錯誤選項: 輸出}}, 暴力比對)
- 外框的 {code} 換成填好選項的題目程式碼（{code4} 是每行多縮排 4 格）；輸入用詳解裡舉的例子，
  所以「選這個會算出多少」的輸出就是詳解寫的數字。錯誤選項會當掉的寫 '錯誤'（編譯失敗、執行錯誤、跑不完都算）
- 錯誤選項的輸出不能和正解一樣（等於有兩個正解）
- 暴力比對（Python）：接在外框後面、只用正解跑，用隨機小資料和另一種直接列舉的寫法比對，比到不同就 assert 失敗
- 2026-12-17 起新增的演算法難度 3 填空題一定要有一列；改詳解裡的例子時這裡要一起改
- -v 印出每個選項的結果，寫詳解時照實寫"""
import json, os, pathlib, sys
from concurrent.futures import ThreadPoolExecutor
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root/'tools'))
from runcode import run, make_pch
V = '-v' in sys.argv
ONLY = [a for a in sys.argv[1:] if not a.startswith('-')]
H = '#include <bits/stdc++.h>\nusing namespace std;\n'
NODE = H + ('struct TreeNode { int val; TreeNode *left, *right; };\n'
            'TreeNode* N(int v, TreeNode* l = nullptr, TreeNode* r = nullptr) { return new TreeNode{v, l, r}; }\n')
PYNODE = ('class N:\n    def __init__(self, val, left=None, right=None):\n        self.val, self.left, self.right = val, left, right\n')
RND = 'import random\nrandom.seed(7)\n'
# 隨機小樹
RTREE = RND + 'def rt(d):\n    return N(random.randint(0, 9), rt(d - 1), rt(d - 1)) if d and random.random() < .75 else None\n'
CASES = [
 ('two', '每個數最多留 2 個', {
   'cpp': H + 'int f(vector<int>& nums) {\n{code}\n}\nint main() { vector<int> a = {1, 1, 1, 2, 2, 3}; int k = f(a); for (int i = 0; i < k; i++) cout << a[i] << " "; }\n',
   'py': 'def f(nums):\n{code4}\na = [1, 1, 1, 2, 2, 3]\nprint(*a[:f(a)])\n'},
  '1 1 2 2 3', {'*': {'w - 1': '1 1 2 3', 'i - 2': '1 1 2 3', 'i - 1': '1 1 2 3'}},
  RND + 'for _ in range(400):\n    a = sorted(random.randint(0, 4) for _ in range(random.randint(2, 9)))\n    w = [x for v in sorted(set(a)) for x in [v] * min(2, a.count(v))]\n    k = f(a)\n    assert a[:k] == w\n'),
 ('two', '兩數和小於 target', {
   'cpp': H + 'int f(vector<int> nums, int target) {\n{code}\n}\nint main() { cout << f({1, 2, 3, 4}, 6); }\n',
   'py': 'def f(nums, target):\n{code4}\nprint(f([1, 2, 3, 4], 6))\n'},
  '4', {'*': {'1': '2', 'r - l + 1': '6', 'r': '5'}},
  RND + 'from itertools import combinations\nfor _ in range(400):\n    a = sorted(random.randint(-5, 9) for _ in range(random.randint(0, 8)))\n    t = random.randint(-6, 14)\n    assert f(a, t) == sum(x + y < t for x, y in combinations(a, 2))\n'),
 ('two', '最多可以刪掉 1 個字元', {
   'cpp': H + 'bool pal(string& s, int a, int b) { while (a < b) if (s[a++] != s[b--]) return false; return true; }\nbool f(string s) {\n{code}\n}\nint main() { for (string s : {"abac", "abc", "abca"}) cout << f(s) << " "; }\n',
   'py': 'def pal(s, a, b):\n    return s[a:b + 1] == s[a:b + 1][::-1]\ndef f(s):\n{code4}\nprint(*[int(f(s)) for s in ["abac", "abc", "abca"]])\n'},
  '1 0 1', {'*': {'l + 1, r': '0 0 1', 'l + 1, r - 1': '0 1 1', 'l, r': '0 0 1'}},
  RND + 'for _ in range(400):\n    s = "".join(random.choice("ab" + "c" * (_ % 2)) for _ in range(random.randint(1, 8)))\n    assert f(s) == any(t == t[::-1] for t in [s] + [s[:i] + s[i + 1:] for i in range(len(s))])\n'),
 ('win', '最多 k 種不同字元', {
   'cpp': H + 'int f(string s, int k) {\n{code}\n}\nint main() { cout << f("eceba", 2); }\n',
   'py': 'from collections import defaultdict\ndef f(s, k):\n{code4}\nprint(f("eceba", 2))\n'},
  '3', {'cpp': {'m.size() >= k': '1', 'm[s[r]] > k': '5', 'r - l + 1 > k': '2'}, 'py': {'len(cnt) >= k': '1', 'cnt[ch] > k': '5', 'r - l + 1 > k': '2'}},
  RND + 'for _ in range(400):\n    s = "".join(random.choice("abcd") for _ in range(random.randint(0, 9)))\n    k = random.randint(1, 4)\n    assert f(s, k) == max([j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1) if len(set(s[i:j])) <= k], default=0)\n'),
 ('win', '總和不超過 k 的連續子陣列有幾個', {
   'cpp': H + 'int f(vector<int> nums, int k) {\n{code}\n}\nint main() { cout << f({1, 2, 1, 3}, 3); }\n',
   'py': 'def f(nums, k):\n{code4}\nprint(f([1, 2, 1, 3], 3))\n'},
  '6', {'*': {'1': '4', 'r - l': '2', 'r + 1': '10'}},
  RND + 'for _ in range(400):\n    a = [random.randint(1, 6) for _ in range(random.randint(0, 8))]\n    k = random.randint(0, 15)\n    assert f(a, k) == sum(sum(a[i:j]) <= k for i in range(len(a)) for j in range(i + 1, len(a) + 1))\n'),
 ('win', '剛好 k 種不同數字', {
   'cpp': H + 'int atMost(vector<int>& a, int k) {\nunordered_map<int, int> c; int l = 0, ans = 0;\nfor (int r = 0; r < (int)a.size(); r++) {\nc[a[r]]++;\nwhile ((int)c.size() > k) { if (--c[a[l]] == 0) c.erase(a[l]); l++; }\nans += r - l + 1; }\nreturn ans; }\n{code}\nint main() { vector<int> a = {1, 2, 1, 3}; cout << atMost(a, 2) << " " << atMost(a, 1) << " " << exactly(a, 2); }\n',
   'py': 'def atMost(a, k):\n    c, l, ans = {}, 0, 0\n    for r, x in enumerate(a):\n        c[x] = c.get(x, 0) + 1\n        while len(c) > k:\n            c[a[l]] -= 1\n            if c[a[l]] == 0:\n                del c[a[l]]\n            l += 1\n        ans += r - l + 1\n    return ans\n{code}\na = [1, 2, 1, 3]\nprint(atMost(a, 2), atMost(a, 1), exactly(a, 2))\n'},
  '8 4 4', {'*': {'k': '8 4 0', 'k + 1': '8 4 -2', '0': '8 4 8'}},
  RND + 'for _ in range(400):\n    a = [random.randint(1, 4) for _ in range(random.randint(0, 8))]\n    k = random.randint(1, 4)\n    assert exactly(a, k) == sum(len(set(a[i:j])) == k for i in range(len(a)) for j in range(i + 1, len(a) + 1))\n'),
 ('tree', '最近的葉子', {
   'cpp': NODE + '{code}\nint main() { cout << minDepth(N(1, nullptr, N(2, nullptr, N(3)))) << " " << minDepth(N(1, N(2), N(3, N(4)))); }\n',
   'py': PYNODE + '{code}\nprint(minDepth(N(1, None, N(2, None, N(3)))), minDepth(N(1, N(2), N(3, N(4)))))\n'},
  '3 2', {'*': {'1 + min(L, R)': '1 2', 'L + R': '0 0', '0': '0 0'}},
  RTREE + 'def b(n, d=1):\n    if not n: return 99\n    return d if not n.left and not n.right else min(b(n.left, d + 1), b(n.right, d + 1))\nfor _ in range(400):\n    t = rt(4)\n    assert minDepth(t) == (b(t) if t else 0)\n'),
 ('tree', '二元樹的直徑', {
   'cpp': NODE + '{code}\nint main() { depth(N(1, N(2, N(4), N(5)), N(3, N(6), N(7)))); cout << best; }\n',
   'py': PYNODE + '{code}\ndepth(N(1, N(2, N(4), N(5)), N(3, N(6), N(7))))\nprint(best)\n'},
  '4', {'*': {'L + R + 1': '5', 'max(L, R)': '2', '1 + max(L, R)': '3'}},
  # 列出每個節點的上下左右鄰居，從每個節點走一次，取最遠距離
  RTREE + 'def b(t):\n    g = {}\n    def go(n, p):\n        if n:\n            g.setdefault(n, [])\n            if p: g[n].append(p); g[p].append(n)\n            go(n.left, n); go(n.right, n)\n    go(t, None)\n    def far(n, p): return max([1 + far(m, n) for m in g[n] if m is not p], default=0)\n    return max([far(n, None) for n in g], default=0)\nfor _ in range(400):\n    t = rt(4); best = 0; depth(t)\n    assert best == b(t)\n'),
 ('tree', '每一層最右邊', {
   'cpp': NODE + 'vector<int> f(TreeNode* root) {\nvector<int> ans; queue<TreeNode*> q; if (root) q.push(root);\n{code}\nreturn ans; }\nint main() { for (int x : f(N(1, N(2, nullptr, N(5)), N(3, nullptr, N(4))))) cout << x << " "; }\n',
   'py': 'from collections import deque\n' + PYNODE + 'def f(root):\n    ans, q = [], deque([root] if root else [])\n{code4}\n    return ans\nprint(*f(N(1, N(2, None, N(5)), N(3, None, N(4)))))\n'},
  '1 3 4', {'cpp': {'i == 0': '1 2 5', '!node->right': '5 4', 'q.empty()': '1 4'}, 'py': {'i == 0': '1 2 5', 'not cur.right': '5 4', 'not q': '1 4'}},
  RTREE + 'for _ in range(400):\n    t = rt(4); last = {}\n    def go(n, d):\n        if n: last[d] = n.val; go(n.left, d + 1); go(n.right, d + 1)\n    go(t, 0)\n    assert f(t) == [last[d] for d in sorted(last)]\n'),
 ('dp1', '每一階都要付過路費', {
   'cpp': H + 'int f(vector<int> cost) {\nint n = cost.size();\n{code}\n}\nint main() { cout << f({10, 15, 20}); }\n',
   'py': 'def f(cost):\n    n = len(cost)\n{code4}\nprint(f([10, 15, 20]))\n'},
  '15', {'*': {'cost[i - 1]': '20', 'cost[i]': '錯誤', '0': '0'}},
  RND + 'def b(c, i):\n    return 0 if i >= len(c) else c[i] + min(b(c, i + 1), b(c, i + 2))\nfor _ in range(400):\n    a = [random.randint(0, 9) for _ in range(random.randint(2, 8))]\n    assert f(a) == min(b(a, 0), b(a, 1))\n'),
 ('dp1', '圍成一圈', {
   'cpp': H + 'int rob(vector<int>& a, int x, int y) { int p = 0, q = 0; for (int i = x; i <= y; i++) { int c = max(q, p + a[i]); p = q; q = c; } return q; }\nint f(vector<int> nums) {\n{code}\n}\nint main() { cout << f({2, 3, 2}) << " " << f({1, 4, 1, 4}); }\n',
   'py': 'def rob(a, x, y):\n    p = q = 0\n    for i in range(x, y + 1):\n        p, q = q, max(q, p + a[i])\n    return q\ndef f(nums):\n{code4}\nprint(f([2, 3, 2]), f([1, 4, 1, 4]))\n'},
  '3 8', {'*': {'0, n - 1': '4 8', '1, n - 2': '3 4', '2, n - 1': '3 4'}},
  RND + 'for _ in range(400):\n    a = [random.randint(0, 9) for _ in range(random.randint(2, 8))]\n    n = len(a)\n    assert f(a) == max(sum(a[i] for i in range(n) if m >> i & 1) for m in range(1 << n) if not any(m >> i & 1 and m >> (i + 1) % n & 1 for i in range(n)))\n'),
 ('dp1', '一個比一個大', {
   'cpp': H + 'int maxOf(vector<int>& v) { return *max_element(v.begin(), v.end()); }\nint f(vector<int> nums) {\nint n = nums.size();\n{code}\n}\nint main() { cout << f({1, 2, 3, 0}); }\n',
   'py': 'def f(nums):\n    n = len(nums)\n{code4}\nprint(f([1, 2, 3, 0]))\n'},
  '3', {'*': {'dp[n - 1]': '1', 'dp[n]': '錯誤', 'n': '4'}},
  RND + 'from itertools import combinations\nfor _ in range(400):\n    a = [random.randint(0, 9) for _ in range(random.randint(1, 8))]\n    assert f(a) == max(k for k in range(1, len(a) + 1) for c in combinations(a, k) if all(x < y for x, y in zip(c, c[1:])))\n'),
]
Q = json.loads((root/'questions.json').read_text())
errs, jobs, hit = [], [], set()
for u, key, box, want, wrong, brute in CASES:
    if ONLY and u not in ONLY: continue
    for lang, h in box.items():
        qs = [i for i, q in enumerate(Q) if q[0] == u and q[6] == lang and q[1] == 'fill' and key in q[2]]
        tag = f'{u}.{lang}「{key}」'
        if len(qs) != 1: errs.append(f'{tag}：要剛好對到一題，現在對到 {len(qs)} 題'); continue
        hit.add(qs[0]); q = Q[qs[0]]; w = wrong.get(lang, wrong.get('*'))
        if set(w) != set(q[4][1:]): errs.append(f'{tag}：錯誤選項 {q[4][1:]} 和 CASES 的 {list(w)} 不一樣'); continue
        for k, opt in enumerate(q[4]):
            code = q[3].replace('___', opt)
            src = h.replace('{code4}', '\n'.join('    ' + l for l in code.split('\n'))).replace('{code}', code)
            jobs.append((tag, opt, k == 0, want if k == 0 else w[opt], lang, src))
        if lang == 'py': jobs.append((tag, '（正解和暴力解比對 400 組）', True, want, lang, jobs[-4][5] + brute))
for i, q in enumerate(Q):
    if not ONLY and i not in hit and len(q) > 8 and q[7] == 3 and q[1] == 'fill' and q[6] in ('cpp', 'py') and q[8] >= '2026-12-17':
        errs.append(f'{q[0]}.{q[6]}「{q[2][:20]}」：難度 3 填空題要在 tools/check_var.py 的 CASES 補一列')
make_pch()
with ThreadPoolExecutor(max_workers=max(2, os.cpu_count() or 2)) as ex: res = list(ex.map(lambda j: run(j[4], j[5]), jobs))
for (tag, opt, right, want, lang, _), (st, got) in zip(jobs, res):
    if V: print(f'  {tag} 填「{opt}」→ {st}: {got}')
    if (right and st != 'ok') or (got != want if st == 'ok' else want != '錯誤'):
        errs.append(f'{tag} 填「{opt}」：執行結果 {st} {got!r}，應該是 {want!r}')
for u, key, box, want, wrong, _ in CASES:
    for w in wrong.values():
        for o, r in w.items():
            if r == want: errs.append(f'{u}「{key}」：錯誤選項「{o}」和正解輸出一樣，等於有兩個正解')
if errs:
    print('❌ 難度 3 變化題檢查失敗：'); [print('  -', e) for e in errs]; sys.exit(1)
print(f'難度 3 變化題：{len(hit)} 題、{len(jobs)} 次實際執行，正解通過暴力比對，每個錯誤選項的結果都和詳解一致')
