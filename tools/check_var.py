#!/usr/bin/env python3
"""難度 3「小變化」填空題檢查：python3 tools/check_var.py [-v] [關卡代號]

CASES 每一列：(單元, 題目裡的一段文字, {語言: 測試外框}, 正解的輸出, {語言: {錯誤選項: 輸出}}, 暴力比對)
- 外框的 {code} 換成填好選項的題目程式碼（{code4}、{code8} 是每行多縮排 4、8 格）；輸入用詳解裡舉的例子，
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
LIST = H + ('struct ListNode { int val; ListNode* next; };\n'
            'ListNode* mk(vector<int> a) { ListNode* h = nullptr; for (int i = a.size() - 1; i >= 0; i--) h = new ListNode{a[i], h}; return h; }\n')
PYLIST = ('class L:\n    def __init__(self, val, next=None):\n        self.val, self.next = val, next\n'
          'def mk(a):\n    h = None\n    for x in reversed(a):\n        h = L(x, h)\n    return h\n'
          'def ls(h):\n    a = []\n    while h:\n        a.append(h.val)\n        h = h.next\n    return a\n')
RND = 'import random\nrandom.seed(7)\n'
# 隨機小樹
RTREE = RND + 'def rt(d):\n    return N(random.randint(0, 9), rt(d - 1), rt(d - 1)) if d and random.random() < .75 else None\n'
# 隨機二元搜尋樹（值不重複）；鍵是內容，方便直接列舉
RBST = RND+'def bst(a):\n    t = None\n    for x in a:\n        t = ins(t, x)\n    return t\ndef ins(t, x):\n    if not t: return N(x)\n    if x < t.val: t.left = ins(t.left, x)\n    else: t.right = ins(t.right, x)\n    return t\n'
UFC = H+'vector<int> parent, sz;\nint find(int x) { return parent[x] == x ? x : parent[x] = find(parent[x]); }\nvoid init(int n) { parent.resize(n); iota(parent.begin(), parent.end(), 0); sz.assign(n, 1); }\n'
UFCU = UFC+'bool unite(int a, int b) { a = find(a); b = find(b); if (a == b) return false; parent[b] = a; return true; }\n'
UFP = 'def init(n):\n    global parent, sz\n    parent, sz = list(range(n)), [1] * n\ndef find(x):\n    while parent[x] != x: x = parent[x]\n    return x\n'
UFPU = UFP+'def union(a, b):\n    a, b = find(a), find(b)\n    if a == b: return False\n    parent[b] = a\n    return True\n'
# 慢慢擴散：每個點屬於哪一組（不用併查集）
COMP = 'def comp(n, es):\n    g = list(range(n))\n    for _ in range(n):\n        for a, b in es: g[a] = g[b] = min(g[a], g[b])\n    return g\n'
DJC = H+'using P = pair<int, int>;\nvector<vector<P>> adj;\nvoid e(int a, int b, int w) { adj[a].push_back({b, w}); adj[b].push_back({a, w}); }\n'
DJP = 'import heapq, math\ndef mk(n, es):\n    adj = [[] for _ in range(n)]\n    for a, b, w in es: adj[a].append((b, w)); adj[b].append((a, w))\n    return adj\n'
# 列出每一條不重複走同一點的路，回傳 (邊長清單, 路徑)
PATHS = 'def paths(adj, u, t, seen=()):\n    seen += (u,)\n    if u == t:\n        yield [], list(seen)\n        return\n    for v, w in adj[u]:\n        if v not in seen:\n            for ws, p in paths(adj, v, t, seen): yield [w] + ws, p\ndef rg():\n    n = random.randint(2, 5)\n    return n, [(a, b, random.randint(1, 4)) for a in range(n) for b in range(a) if random.random() < .7]\n'
# 列舉所有子集合；樹狀陣列；KMP（關卡模板）
SUBS = 'def subs(a):\n    a = list(a)\n    return [[x for i, x in enumerate(a) if m >> i & 1] for m in range(1 << len(a))]\n'
BITC = H + ('vector<int> bit;\nvoid add(int i, int x) { for (; i < (int)bit.size(); i += i & -i) bit[i] += x; }\n'
            'int prefix(int i) { int s = 0; for (; i > 0; i -= i & -i) s += bit.at(i); return s; }\n')
BITP = ('bit = [0] * 6\ndef add(i, x):\n    while i < len(bit):\n        bit[i] += x\n        i += i & -i\n'
        'def prefix(i):\n    s = 0\n    while i > 0:\n        s += bit[i]\n        i -= i & -i\n    return s\n')
LPSC = H + ('vector<int> buildLps(string p) { int m = p.size(), k = 0; vector<int> lps(m); for (int i = 1; i < m; i++) { while (k > 0 && p[i] != p[k]) k = lps[k - 1]; if (p[i] == p[k]) k++; lps[i] = k; } return lps; }\n'
            'int kmp(string s, string p) { int m = p.size(), k = 0; auto lps = buildLps(p); for (int i = 0; i < (int)s.size(); i++) { while (k > 0 && s[i] != p[k]) k = lps[k - 1]; if (s[i] == p[k]) k++; if (k == m) return i - m + 1; } return -1; }\n')
LPSP = ('def build_lps(p):\n    lps, k = [0] * len(p), 0\n    for i in range(1, len(p)):\n        while k > 0 and p[i] != p[k]: k = lps[k - 1]\n        if p[i] == p[k]: k += 1\n        lps[i] = k\n    return lps\n'
        'def kmp(s, p):\n    lps, k = build_lps(p), 0\n    for i in range(len(s)):\n        while k > 0 and s[i] != p[k]: k = lps[k - 1]\n        if s[i] == p[k]: k += 1\n        if k == len(p): return i - k + 1\n    return -1\n')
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
 ('hash', '一共有幾組', {
   'cpp': H + 'int f(vector<int> nums, int target) {\n{code}\n}\nint main() { cout << f({1, 3, 3, 1, 3}, 4); }\n',
   'py': 'from collections import Counter\ndef f(nums, target):\n{code4}\nprint(f([1, 3, 3, 1, 3], 4))\n'},
  '6', {'*': {'1': '5', 'cnt[x]': '4', 'cnt[need] + 1': '11'}},
  RND + 'from itertools import combinations\nfor _ in range(400):\n    a = [random.randint(-3, 5) for _ in range(random.randint(0, 9))]\n    t = random.randint(-4, 8)\n    assert f(a, t) == sum(x + y == t for x, y in combinations(a, 2))\n'),
 ('hash', '位置最多差 k', {
   'cpp': H + 'bool f(vector<int> nums, int k) {\nint n = nums.size();\n{code}\n}\nint main() { cout << f({1, 2, 3, 1}, 3) << " " << f({1, 2, 3, 1, 2, 3}, 2) << " " << f({5, 6, 7, 8, 8}, 1); }\n',
   'py': 'def f(nums, k):\n{code4}\nprint(int(f([1, 2, 3, 1], 3)), int(f([1, 2, 3, 1, 2, 3], 2)), int(f([5, 6, 7, 8, 8], 1)))\n'},
  '1 0 1', {'*': {'seen[x]': '1 1 0', 'i': '1 0 0', 'x - seen[x]': '1 1 0'}},
  RND + 'for _ in range(400):\n    a = [random.randint(0, 5) for _ in range(random.randint(0, 9))]\n    k = random.randint(0, 5)\n    assert f(a, k) == any(a[i] == a[j] and j - i <= k for j in range(len(a)) for i in range(j))\n'),
 ('hash', '最長能排出多長的回文', {
   'cpp': H + 'int f(string s) {\nunordered_map<char, int> cnt;\nfor (char ch : s) cnt[ch]++;\n{code}\n}\nint main() { cout << f("abccccdd"); }\n',
   'py': 'from collections import Counter\ndef f(s):\n    cnt = Counter(s)\n{code4}\nprint(f("abccccdd"))\n'},
  '7', {'cpp': {'c': '8', 'c / 2': '4', 'c % 2': '3'}, 'py': {'c': '8', 'c // 2': '4', 'c % 2': '3'}},
  # 真的列出每一種取法和排列（字母不超過 6 個）
  RND + 'from itertools import permutations\nfor _ in range(400):\n    s = "".join(random.choice("abc") for _ in range(random.randint(1, 6)))\n    assert f(s) == max(k for k in range(1, len(s) + 1) if any(p == p[::-1] for p in permutations(s, k)))\n'),
 ('stack', '右邊第一個小於或等於自己', {
   'cpp': H + 'void f(vector<int> prices) {\nint n = prices.size(); vector<int> ans = prices; stack<int> st;\n{code}\nfor (int x : ans) cout << x << " "; }\nint main() { f({8, 4, 4, 2, 3}); }\n',
   'py': 'def f(prices):\n    ans, st = prices[:], []\n{code4}\n    return ans\nprint(*f([8, 4, 4, 2, 3]))\n'},
  '4 0 2 2 3', {'*': {'>': '4 2 2 2 3', '<': '8 4 4 -1 3', '<=': '8 0 4 -1 3'}},
  RND + 'for _ in range(400):\n    a = [random.randint(1, 6) for _ in range(random.randint(0, 9))]\n    assert f(a) == [x - next((y for y in a[i + 1:] if y <= x), 0) for i, x in enumerate(a)]\n'),
 ('stack', '頭尾相接', {
   'cpp': H + 'void f(vector<int> nums) {\nint n = nums.size(); vector<int> ans(n, -1); stack<int> st;\n{code}\nfor (int x : ans) cout << x << " "; }\nint main() { f({1, 2, 1}); }\n',
   'py': 'def f(nums):\n    n = len(nums)\n    ans, st = [-1] * n, []\n{code4}\n    return ans\nprint(*f([1, 2, 1]))\n'},
  '2 -1 2', {'cpp': {'i': '錯誤', 'i / n': '-1 -1 2', 'n - 1': '-1 -1 -1'}, 'py': {'i': '錯誤', 'i // n': '-1 -1 2', 'n - 1': '-1 -1 -1'}},
  RND + 'for _ in range(400):\n    a = [random.randint(0, 6) for _ in range(random.randint(1, 9))]\n    assert f(a) == [next((y for y in a[i + 1:] + a[:i] if y > x), -1) for i, x in enumerate(a)]\n'),
 ('stack', '最少要補幾個括號', {
   'cpp': H + 'int f(string s) {\n{code}\n}\nint main() { cout << f("())(("); }\n',
   'py': 'def f(s):\n{code4}\nprint(f("())(("))\n'},
  '3', {'*': {'ans': '1', 'left': '2', 'ans - left': '-1'}},
  # 區間 DP：s[i:j] 最少補幾個
  RND + 'from functools import lru_cache\n@lru_cache(None)\ndef b(s):\n    if not s: return 0\n    r = 1 + b(s[1:])\n    if s[0] == "(":\n        r = min([r] + [b(s[1:k]) + b(s[k + 1:]) for k in range(1, len(s)) if s[k] == ")"])\n    return r\nfor _ in range(400):\n    s = "".join(random.choice("()") for _ in range(random.randint(0, 9)))\n    assert f(s) == b(s)\n'),
 ('ll', '前半段的最後一個', {
   'cpp': LIST + 'ListNode* f(ListNode* head) {\n{code}\n}\nint main() { cout << f(mk({1, 2, 3, 4}))->val << " " << f(mk({1, 2, 3, 4, 5}))->val; }\n',
   'py': PYLIST + 'def f(head):\n{code4}\nprint(f(mk([1, 2, 3, 4])).val, f(mk([1, 2, 3, 4, 5])).val)\n'},
  '2 3', {'cpp': {'head': '3 3', 'slow->next->next': '2 2', 'nullptr': '1 1'}, 'py': {'head': '3 3', 'slow.next.next': '2 2', 'None': '1 1'}},
  'for n in range(2, 60):\n    a = list(range(n))\n    assert f(mk(a)).val == a[:(n + 1) // 2][-1]\n'),
 ('ll', '倒數第 k 個', {
   'cpp': LIST + 'ListNode* f(ListNode* head, int k) {\nListNode* dummy = new ListNode{0, head};\n{code}\n}\nint main() { for (ListNode* p = f(mk({1, 2, 3, 4, 5}), 2); p; p = p->next) cout << p->val << " "; }\n',
   'py': PYLIST + 'def f(head, k):\n    dummy = L(0, head)\n{code4}\nprint(*ls(f(mk([1, 2, 3, 4, 5]), 2)))\n'},
  '1 2 3 5', {'*': {'k': '1 2 3 4', 'k - 1': '錯誤', 'k + 2': '1 2 4 5'}},
  'for n in range(1, 16):\n    for k in range(1, n + 1):\n        a = list(range(n))\n        assert ls(f(mk(a), k)) == a[:n - k] + a[n - k + 1:]\n'),
 ('ll', '環從哪個節點開始', {
   'cpp': LIST + 'ListNode* f(ListNode* head) {\nListNode *slow = head, *fast = head;\ndo { slow = slow->next; fast = fast->next->next; } while (slow != fast);\n{code}\n}\nint main() { ListNode* h = mk({1, 2, 3, 4}); h->next->next->next->next = h->next; cout << f(h)->val; }\n',
   'py': PYLIST + 'def f(head):\n    slow = fast = head\n    while True:\n        slow, fast = slow.next, fast.next.next\n        if slow is fast: break\n{code4}\ndef ring(n, s):\n    a = [L(i + 1) for i in range(n)]\n    for x, y in zip(a, a[1:]): x.next = y\n    a[-1].next = a[s]\n    return a[0]\nprint(f(ring(4, 1)).val)\n'},
  '2', {'cpp': {'slow': '4', 'head->next': '錯誤', 'slow->next': '錯誤'}, 'py': {'slow': '4', 'head.next': '錯誤', 'slow.next': '錯誤'}},
  'for n in range(1, 25):\n    for s in range(n):\n        assert f(ring(n, s)).val == s + 1\n'),
 ('graph', '這座島有幾格', {
   'cpp': H + 'vector<vector<int>> g = {{1, 0, 0}, {1, 1, 0}, {0, 0, 1}};\nint R = 3, C = 3;\n{code}\nint main() { cout << area(0, 0); }\n',
   'py': 'dirs = ((1, 0), (-1, 0), (0, 1), (0, -1))\ng = [[1, 0, 0], [1, 1, 0], [0, 0, 1]]\nR = C = 3\n{code}\nprint(area(0, 0))\n'},
  '3', {'*': {'0': '0', 'g[r][c]': '0', '4': '12'}},
  # 反覆把相鄰的陸地併進集合，直到不再變大
  RND + 'for _ in range(400):\n    R, C = random.randint(1, 5), random.randint(1, 5)\n    g = [[int(random.random() < .6) for _ in range(C)] for _ in range(R)]\n    land = {(i, j) for i in range(R) for j in range(C) if g[i][j]}\n    i, j = random.randrange(R), random.randrange(C)\n    s = {(i, j)} & land\n    while True:\n        t = {p for p in land if any(abs(p[0] - q[0]) + abs(p[1] - q[1]) <= 1 for q in s)}\n        if t == s: break\n        s = t\n    assert area(i, j) == len(s)\n'),
 ('graph', '所有爛橘子同時往外擴散', {
   'cpp': H + 'int f(vector<vector<int>> g) {\nint R = g.size(), C = g[0].size(), fresh = 0; queue<pair<int, int>> q;\nfor (int r = 0; r < R; r++) for (int c = 0; c < C; c++) { if (g[r][c] == 2) q.push({r, c}); fresh += g[r][c] == 1; }\nauto rot = [&](int r, int c) { int d[5] = {1, 0, -1, 0, 1}; for (int i = 0; i < 4; i++) { int a = r + d[i], b = c + d[i + 1]; if (a >= 0 && b >= 0 && a < R && b < C && g[a][b] == 1) { g[a][b] = 2; fresh--; q.push({a, b}); } } };\n{code}\n}\nint main() { cout << f({{2, 1, 1}, {1, 1, 0}, {0, 1, 1}}); }\n',
   'py': 'from collections import deque\ndef f(g):\n    R, C = len(g), len(g[0])\n    q = deque((r, c) for r in range(R) for c in range(C) if g[r][c] == 2)\n    fresh = sum(row.count(1) for row in g)\n    def rot(r, c):\n        nonlocal fresh\n        for a, b in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):\n            if 0 <= a < R and 0 <= b < C and g[a][b] == 1:\n                g[a][b] = 2\n                fresh -= 1\n                q.append((a, b))\n{code4}\nprint(f([[2, 1, 1], [1, 1, 0], [0, 1, 1]]))\n'},
  '4', {'cpp': {'true': '5', 'fresh == 0': '-1', 'mins < fresh': '-1'}, 'py': {'True': '5', 'fresh == 0': '-1', 'mins < fresh': '-1'}},
  # 不用佇列：每分鐘整張重畫一次，直到不再改變
  RND + 'def b(g):\n    t = 0\n    while True:\n        R, C = len(g), len(g[0])\n        h = [[2 if g[r][c] == 1 and any(0 <= a < R and 0 <= e < C and g[a][e] == 2 for a, e in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))) else g[r][c] for c in range(C)] for r in range(R)]\n        if h == g: return -1 if any(1 in row for row in g) else t\n        g, t = h, t + 1\nfor _ in range(400):\n    C = random.randint(1, 4)\n    g = [[random.choice([0, 1, 1, 1, 2]) for _ in range(C)] for _ in range(random.randint(1, 4))]\n    w = b(g)\n    assert f(g) == w\n'),
 ('graph', '每條邊的兩端都在不同組', {
   'cpp': H + 'vector<vector<int>> adj; vector<int> color;\n{code}\nbool f(vector<vector<int>> a) { adj = a; color.assign(a.size(), -1); return dfs(0, 0); }\nint main() { cout << f({{1, 3}, {0, 2}, {1, 3}, {2, 0}}) << " " << f({{1, 2}, {0, 2}, {0, 1}}); }\n',
   'py': '{code}\ndef f(a):\n    global adj, color\n    adj, color = a, [-1] * len(a)\n    return all(dfs(u, 0) for u in range(len(a)) if color[u] == -1)\nprint(int(f([[1, 3], [0, 2], [1, 3], [2, 0]])), int(f([[1, 2], [0, 2], [0, 1]])))\n'},
  '1 0', {'*': {'c': '0 0', '1': '0 0', 'c + 1': '1 1'}},
  RND + 'for _ in range(400):\n    n = random.randint(1, 7)\n    e = [(i, j) for j in range(n) for i in range(j) if random.random() < .35]\n    a = [[] for _ in range(n)]\n    for i, j in e: a[i].append(j); a[j].append(i)\n    assert f(a) == any(all((m >> i & 1) != (m >> j & 1) for i, j in e) for m in range(1 << n))\n'),
 ('dp2', '一定要連在一起', {
   'cpp': H + 'int f(string a, string b) {\nint m = a.size(), n = b.size(); vector<vector<int>> dp(m + 1, vector<int>(n + 1, 0));\n{code}\n}\nint main() { cout << f("abcde", "abxde") << " " << f("abxcd", "abcd"); }\n',
   'py': 'def f(a, b):\n    m, n = len(a), len(b)\n    dp = [[0] * (n + 1) for _ in range(m + 1)]\n{code4}\nprint(f("abcde", "abxde"), f("abxcd", "abcd"))\n'},
  '2 2', {'*': {'dp[i-1][j]': '2 4', 'dp[i-1][j-1]': '4 2', '1': '3 3'}},
  RND + 'for _ in range(400):\n    a, b = ("".join(random.choice("abc") for _ in range(random.randint(0, 8))) for _ in "12")\n    assert f(a, b) == max([j - i for i in range(len(a)) for j in range(i + 1, len(a) + 1) if a[i:j] in b], default=0)\n'),
 ('dp2', '最少幾步把字串 a 變成 b', {
   'cpp': H + 'int f(string a, string b) {\nint m = a.size(), n = b.size(); vector<vector<int>> dp(m + 1, vector<int>(n + 1, 0));\nfor (int i = 0; i <= m; i++) dp[i][0] = i;\nfor (int j = 0; j <= n; j++) dp[0][j] = j;\n{code}\nreturn dp[m][n]; }\nint main() { cout << f("horse", "ros"); }\n',
   'py': 'def f(a, b):\n    m, n = len(a), len(b)\n    dp = [[i + j if i * j == 0 else 0 for j in range(n + 1)] for i in range(m + 1)]\n{code4}\n    return dp[m][n]\nprint(f("horse", "ros"))\n'},
  '3', {'*': {'dp[i-1][j-1] + 1': '5', 'dp[i-1][j]': '4', '0': '1'}},
  # 真的一步一步改：從 a 出發 BFS，走到 b 要幾步
  RND + 'def b(s, t):\n    seen, cur, d = {s}, {s}, 0\n    while t not in cur:\n        nx = set()\n        for x in cur:\n            for i in range(len(x) + 1):\n                nx |= {x[:i] + ch + x[i:] for ch in "ab"}\n                if i < len(x): nx |= {x[:i] + x[i + 1:]} | {x[:i] + ch + x[i + 1:] for ch in "ab"}\n        cur = {x for x in nx - seen if len(x) <= 5}; seen |= cur; d += 1\n    return d\nfor _ in range(400):\n    s, t = ("".join(random.choice("ab") for _ in range(random.randint(0, 4))) for _ in "12")\n    assert f(s, t) == b(s, t)\n'),
 ('dp2', '全部是 1 的最大正方形', {
   'cpp': H + 'int f(vector<vector<int>> g) {\nint m = g.size(), n = g[0].size(); vector<vector<int>> dp(m + 1, vector<int>(n + 1, 0));\n{code}\n}\nint main() { cout << f({{0, 1}, {1, 1}}) << " " << f({{1, 1, 1}, {1, 1, 1}, {1, 1, 1}}); }\n',
   'py': 'def f(g):\n    m, n = len(g), len(g[0])\n    dp = [[0] * (n + 1) for _ in range(m + 1)]\n{code4}\nprint(f([[0, 1], [1, 1]]), f([[1] * 3] * 3))\n'},
  '1 3', {'*': {'dp[i][j]': '1 1', 'dp[i-1][j]': '2 3', '1': '2 2'}},
  RND + 'for _ in range(400):\n    m, n = random.randint(1, 5), random.randint(1, 5)\n    g = [[int(random.random() < .8) for _ in range(n)] for _ in range(m)]\n    assert f(g) == max([k for k in range(1, min(m, n) + 1) for i in range(m - k + 1) for j in range(n - k + 1) if all(g[i + a][j + b] for a in range(k) for b in range(k))], default=0)\n'),
 ('bs', '最後一個 ≤ target', {
   'cpp': H + 'int f(vector<int> nums, int target) {\n{code}\n}\nint main() { cout << f({1, 3, 3, 5}, 3); }\n',
   'py': 'def f(nums, target):\n{code4}\nprint(f([1, 3, 3, 5], 3))\n'},
  '2', {'*': {'>=': '0', '<': '3', '<=': '-1'}},
  RND + 'for _ in range(400):\n    a = sorted(random.randint(0, 6) for _ in range(random.randint(0, 9)))\n    t = random.randint(-1, 7)\n    assert f(a, t) == max([i for i, x in enumerate(a) if x <= t], default=-1)\n'),
 ('bs', '前面一段被搬到最後面', {
   'cpp': H + 'int f(vector<int> nums) {\n{code}\n}\nint main() { cout << f({1, 2, 3}) << " " << f({2, 3, 4, 5, 1}); }\n',
   'py': 'def f(nums):\n{code4}\nprint(f([1, 2, 3]), f([2, 3, 4, 5, 1]))\n'},
  '1 1', {'*': {'nums[lo]': '3 5', 'nums[0]': '3 1', 'nums[mid+1]': '1 2'}},
  RND + 'for _ in range(400):\n    a = sorted(random.sample(range(-20, 20), random.randint(1, 9)))\n    k = random.randrange(len(a))\n    assert f(a[k:] + a[:k]) == a[0]\n'),
 ('bs', '每段最長可以多長', {
   'cpp': H + 'int f(vector<int> a, int k) {\nint longest = *max_element(a.begin(), a.end());\nauto ok = [&](int x) { int c = 0; for (int v : a) c += v / x; return c >= k; };\n{code}\n}\nint main() { cout << f({5, 7, 9}, 3); }\n',
   'py': 'def f(a, k):\n    longest = max(a)\n    ok = lambda x: sum(v // x for v in a) >= k\n{code4}\nprint(f([5, 7, 9], 3))\n'},
  '5', {'*': {'mid + 1': '6', 'mid - 1': '錯誤', 'hi': '9'}},
  RND + 'for _ in range(400):\n    a = [random.randint(1, 15) for _ in range(random.randint(1, 6))]\n    k = random.randint(1, sum(a))\n    assert f(a, k) == max(x for x in range(1, 16) if sum(v // x for v in a) >= k)\n'),
 ('iv', '最少要準備幾間會議室', {
   'cpp': H + 'int f(vector<vector<int>> iv) {\nvector<int> st, en; for (auto& x : iv) { st.push_back(x[0]); en.push_back(x[1]); }\nsort(st.begin(), st.end()); sort(en.begin(), en.end());\n{code}\n}\nint main() { cout << f({{9, 10}, {9, 12}, {10, 11}}); }\n',
   'py': 'def f(iv):\n    st, en = sorted(x[0] for x in iv), sorted(x[1] for x in iv)\n{code4}\nprint(f([[9, 10], [9, 12], [10, 11]]))\n'},
  '2', {'*': {'<=': '3', '>': '0', '>=': '0'}},
  RND + 'for _ in range(400):\n    a = []\n    for _ in range(random.randint(1, 7)):\n        s = random.randint(0, 9); a.append([s, s + random.randint(1, 5)])\n    assert f(a) == max(sum(s <= t < e for s, e in a) for t in range(15))\n'),
 ('iv', '最少要刪掉幾段', {
   'cpp': H + 'int f(vector<vector<int>> iv) {\n{code}\n}\nint main() { cout << f({{1, 10}, {2, 4}, {3, 9}, {5, 6}}); }\n',
   'py': 'def f(iv):\n{code4}\nprint(f([[1, 10], [2, 4], [3, 9], [5, 6]]))\n'},
  '2', {'*': {'max(end, e)': '3', 'e': '3', 'end': '3'}},
  RND + 'from itertools import combinations\nfor _ in range(400):\n    a = []\n    for _ in range(random.randint(1, 7)):\n        s = random.randint(0, 9); a.append([s, s + random.randint(1, 6)])\n    w = min(len(a) - k for k in range(1, len(a) + 1) for c in combinations(a, k) if all(p[1] <= q[0] or q[1] <= p[0] for p, q in combinations(c, 2)))\n    assert f([x[:] for x in a]) == w\n'),
 ('iv', '插入一段新的 [s, e]', {
   'cpp': H + 'void f(vector<vector<int>> iv, int s, int e) {\nvector<vector<int>> left, right;\n{code}\nleft.push_back({s, e}); for (auto& x : right) left.push_back(x);\nfor (auto& x : left) cout << x[0] << "-" << x[1] << " "; }\nint main() { f({{1, 2}, {3, 5}, {6, 7}, {9, 10}}, 4, 8); }\n',
   'py': 'def f(iv, s, e):\n    left, right = [], []\n{code4}\nprint(*[f"{a}-{b}" for a, b in f([[1, 2], [3, 5], [6, 7], [9, 10]], 4, 8)])\n'},
  '1-2 3-8 9-10', {'*': {'max(s, x[0])': '1-2 6-8 9-10', 'x[0]': '1-2 6-8 9-10', 's + x[0]': '1-2 9-10 13-8'}},
  RND + 'for _ in range(400):\n    p = sorted(random.sample(range(16), random.choice((0, 2, 4, 6))))\n    a = [[p[i], p[i + 1]] for i in range(0, len(p), 2)]\n    s = random.randint(0, 15); e = random.randint(s, 15)\n    on = {t for x, y in a + [[s, e]] for t in range(2 * x, 2 * y + 1)}\n    w = [[t // 2, next(u for u in range(t, 99) if u + 1 not in on) // 2] for t in sorted(on) if t - 1 not in on]\n    assert f(a, s, e) == w\n'),
 ('greedy', '乘積最大', {
   'cpp': H + 'int f(vector<int> nums) {\n{code}\n}\nint main() { cout << f({-1, 2, -1, 1, -3}); }\n',
   'py': 'def f(nums):\n{code4}\nprint(f([-1, 2, -1, 1, -3]))\n'},
  '6', {'*': {'min(x, a)': '2', 'min(x, b)': '3', 'b': '2'}},
  RND + 'from math import prod\nfor _ in range(400):\n    a = [random.randint(-4, 4) for _ in range(random.randint(1, 8))]\n    assert f(a) == max(prod(a[i:j]) for i in range(len(a)) for j in range(i + 1, len(a) + 1))\n'),
 ('greedy', '陣列頭尾相連', {
   'cpp': H + 'int f(vector<int> nums) {\n{code}\n}\nint main() { cout << f({5, -3, 5}) << " " << f({-3, -2, -3}); }\n',
   'py': 'def f(nums):\n{code4}\nprint(f([5, -3, 5]), f([-3, -2, -3]))\n'},
  '10 -2', {'*': {'low': '7 -2', 'best': '7 -2', 'cur': '7 -2'}},
  RND + 'for _ in range(400):\n    a = [random.randint(-6, 6) for _ in range(random.randint(1, 8))]\n    n = len(a)\n    assert f(a) == max(sum((a + a)[i:i + k]) for i in range(n) for k in range(1, n + 1))\n'),
 ('greedy', '最少跳幾次', {
   'cpp': H + 'int f(vector<int> nums) {\nint n = nums.size();\n{code}\n}\nint main() { cout << f({2, 3, 1, 1, 4}) << " " << f({1, 1, 1, 1}); }\n',
   'py': 'def f(nums):\n    n = len(nums)\n{code4}\nprint(f([2, 3, 1, 1, 4]), f([1, 1, 1, 1]))\n'},
  '2 3', {'*': {'i + nums[i]': '3 3', 'far + 1': '2 2', 'i + 1': '4 3'}},
  RND + 'for _ in range(400):\n    a = [random.randint(1, 4) for _ in range(random.randint(1, 10))]\n    n = len(a); d = [0] * n\n    for i in range(n - 2, -1, -1): d[i] = 1 + min(d[i + 1:i + a[i] + 1])\n    assert f(a) == d[0]\n'),
 ('heap', '離 t 最近的 k 個數', {
   'cpp': H + 'void f(vector<int> nums, int t, int k) {\n{code}\nvector<int> r; while (!pq.empty()) { r.push_back(pq.top().second); pq.pop(); }\nsort(r.begin(), r.end()); for (int x : r) cout << x << " "; }\nint main() { f({1, 4, 6, 10}, 5, 2); }\n',
   'py': 'import heapq\ndef f(nums, t, k):\n{code4}\nprint(*sorted(f([1, 4, 6, 10], 5, 2)))\n'},
  '4 6', {'cpp': {'-abs(x - t)': '1 10', 'x - t': '1 4', 't - x': '6 10'}, 'py': {'abs(x - t)': '1 10', 'x - t': '6 10', 't - x': '1 4'}},
  RND + 'for _ in range(400):\n    a = [random.randint(-9, 9) for _ in range(random.randint(1, 9))]\n    t, k = random.randint(-9, 9), random.randint(1, len(a))\n    r = f(a, t, k)\n    assert all(r.count(x) <= a.count(x) for x in r)\n    assert sorted(abs(x - t) for x in r) == sorted(abs(x - t) for x in a)[:k]\n'),
 ('heap', '各自排好序的數字，合成一排', {
   'cpp': H + 'void f(vector<vector<int>> a) {\nvector<int> res; priority_queue<array<int, 3>, vector<array<int, 3>>, greater<array<int, 3>>> pq;\nfor (int r = 0; r < (int)a.size(); r++) if (a[r].size()) pq.push({a[r][0], r, 0});\n{code}\nfor (int x : res) cout << x << " "; }\nint main() { f({{1, 4, 7}, {2, 5}}); }\n',
   'py': 'import heapq\ndef f(a):\n    res, h = [], [(x[0], i, 0) for i, x in enumerate(a) if x]\n    heapq.heapify(h)\n{code4}\n    return res\nprint(*f([[1, 4, 7], [2, 5]]))\n'},
  '1 2 4 5 7', {'*': {'a[i][j]': '1 1 2 2 4', 'a[i][0]': '1 1 1 2 2', 'v + 1': '1 2 2 3 3'}},
  RND + 'for _ in range(400):\n    a = [sorted(random.randint(0, 9) for _ in range(random.randint(0, 5))) for _ in range(random.randint(0, 4))]\n    assert f(a) == sorted(sum(a, []))\n'),
 ('heap', '每次把兩根接成一根', {
   'cpp': H + 'int f(vector<int> v) {\npriority_queue<int, vector<int>, greater<int>> pq(v.begin(), v.end());\n{code}\n}\nint main() { cout << f({1, 2, 3, 4}); }\n',
   'py': 'import heapq\ndef f(v):\n    h = v[:]\n    heapq.heapify(h)\n{code4}\nprint(f([1, 2, 3, 4]))\n'},
  '19', {'*': {'cost': '22', 'max(a, b)': '15', 'b - a': '13'}},
  RND + 'from functools import lru_cache\nfrom itertools import combinations\n@lru_cache(None)\ndef b(t):\n    r = [0] if len(t) < 2 else []\n    for i, j in combinations(range(len(t)), 2):\n        s = t[i] + t[j]\n        r.append(s + b(tuple(sorted([x for k, x in enumerate(t) if k not in (i, j)] + [s]))))\n    return min(r)\nfor _ in range(400):\n    a = [random.randint(1, 5) for _ in range(random.randint(1, 6))]\n    assert f(a) == b(tuple(sorted(a)))\n'),
 ('bt', '所有的排列順序', {
   'cpp': H + 'vector<int> nums = {1, 2, 3}, path; int n = 3, cnt = 0; bool used[9];\nvoid bt() { if ((int)path.size() == n) { cnt++; return; }\n{code}\n}\nint main() { bt(); cout << cnt; }\n',
   'py': 'def f(nums):\n    n, res, path, used = len(nums), [], [], [False] * len(nums)\n    def bt():\n        if len(path) == n:\n            res.append(path[:])\n            return\n{code8}\n    bt()\n    return res\nprint(len(f([1, 2, 3])))\n'},
  '6', {'cpp': {'1': '0', 'path.size()': '1', 'n - 1': '0'}, 'py': {'1': '0', 'len(path)': '1', 'n - 1': '0'}},
  RND + 'from itertools import product\nfor n in range(0, 6):\n    a = random.sample(range(-9, 9), n)\n    assert sorted(f(a)) == sorted(list(p) for p in product(a, repeat=n) if len(set(p)) == n)\n'),
 ('bt', '同一個數可以重複選', {
   'cpp': H + 'vector<int> nums = {2, 3, 5}, path; int n = 3, cnt = 0;\nvoid bt(int start, int left) { if (left == 0) { cnt++; return; } if (left < 0) return;\n{code}\n}\nint main() { bt(0, 8); cout << cnt; }\n',
   'py': 'def f(nums, target):\n    n, res, path = len(nums), [], []\n    def bt(start, left):\n        if left == 0:\n            res.append(path[:])\n            return\n        if left < 0: return\n{code8}\n    bt(0, target)\n    return res\nprint(len(f([2, 3, 5], 8)))\n'},
  '3', {'*': {'i + 1': '1', '0': '6', 'start + 1': '2'}},
  RND + 'from itertools import product\nfor _ in range(400):\n    a = sorted(random.sample(range(1, 9), random.randint(1, 4)))\n    t = random.randint(1, 12)\n    w = sorted(sorted(v for v, c in zip(a, cs) for _ in range(c)) for cs in product(*[range(t // v + 1) for v in a]) if sum(v * c for v, c in zip(a, cs)) == t)\n    assert sorted(f(a, t)) == w\n'),
 ('bt', '內容一樣的選法只留一次', {
   'cpp': H + 'vector<int> nums = {1, 2, 2}, path; int n = 3; vector<vector<int>> res;\nvoid bt(int start) {\n{code}\n}\nint main() { bt(0); cout << res.size(); }\n',
   'py': 'def f(nums):\n    n, res, path = len(nums), [], []\n    def bt(start):\n{code8}\n    bt(0)\n    return res\nprint(len(f([1, 2, 2])))\n'},
  '6', {'*': {'0': '4', 'start + 1': '7', 'n - 1': '8'}},
  RND + 'for _ in range(400):\n    a = sorted(random.randint(0, 3) for _ in range(random.randint(0, 7)))\n    w = sorted({tuple(x for i, x in enumerate(a) if m >> i & 1) for m in range(1 << len(a))})\n    assert sorted(map(tuple, f(a))) == w\n'),
 ('prefix', '整塊長方形', {
   'cpp': H + 'int f(vector<vector<int>> g, int r1, int c1, int r2, int c2) {\nint m = g.size(), n = g[0].size(); vector<vector<int>> P(m + 1, vector<int>(n + 1));\nfor (int i = 0; i < m; i++) for (int j = 0; j < n; j++) P[i+1][j+1] = g[i][j] + P[i][j+1] + P[i+1][j] - P[i][j];\n{code}\n}\nint main() { cout << f({{1, 2, 3}, {4, 5, 6}, {7, 8, 9}}, 1, 1, 2, 2); }\n',
   'py': 'def f(g, r1, c1, r2, c2):\n    m, n = len(g), len(g[0])\n    P = [[0] * (n + 1) for _ in range(m + 1)]\n    for i in range(m):\n        for j in range(n): P[i+1][j+1] = g[i][j] + P[i][j+1] + P[i+1][j] - P[i][j]\n{code4}\nprint(f([[1, 2, 3], [4, 5, 6], [7, 8, 9]], 1, 1, 2, 2))\n'},
  '28', {'*': {'P[r1+1][c1+1]': '39', 'P[r2][c2]': '39', '0': '27'}},
  RND + 'for _ in range(400):\n    m, n = random.randint(1, 5), random.randint(1, 5)\n    g = [[random.randint(-9, 9) for _ in range(n)] for _ in range(m)]\n    a, b = sorted(random.choices(range(m), k=2)); c, d = sorted(random.choices(range(n), k=2))\n    assert f(g, a, c, b, d) == sum(g[i][j] for i in range(a, b + 1) for j in range(c, d + 1))\n'),
 ('prefix', '和是 k 的倍數', {
   'cpp': H + 'int f(vector<int> nums, int k) {\n{code}\n}\nint main() { cout << f({4, 5, 0, -2, -3, 1}, 5); }\n',
   'py': 'from collections import defaultdict\ndef f(nums, k):\n{code4}\nprint(f([4, 5, 0, -2, -3, 1], 5))\n'},
  '7', {'*': {'r - k': '0', 'k - r': '0', '0': '6'}},
  RND + 'for _ in range(400):\n    a = [random.randint(-6, 6) for _ in range(random.randint(0, 9))]\n    k = random.randint(2, 6)\n    assert f(a, k) == sum(sum(a[i:j]) % k == 0 for i in range(len(a)) for j in range(i + 1, len(a) + 1))\n'),
 ('prefix', '0 和 1 一樣多', {
   'cpp': H + 'int f(vector<int> nums) {\nint n = nums.size();\n{code}\n}\nint main() { cout << f({0, 1}) << " " << f({1, 1, 0, 0}); }\n',
   'py': 'def f(nums):\n{code4}\nprint(f([0, 1]), f([1, 1, 0, 0]))\n'},
  '2 4', {'*': {'0': '1 3', '1': '0 2', '-2': '3 5'}},
  RND + 'for _ in range(400):\n    a = [random.randint(0, 1) for _ in range(random.randint(0, 10))]\n    assert f(a) == max([j - i for i in range(len(a)) for j in range(i + 1, len(a) + 1) if 2 * sum(a[i:j]) == j - i], default=0)\n'),
 ('mq', '最大值和最小值最多差 limit', {
   'cpp': H + 'int f(vector<int> nums, int limit) {\nint n = nums.size(); deque<int> mx, mn;\nauto top = [&](deque<int>& q) { return q.empty() ? 0 : nums[q.front()]; };\nauto push = [&](int i) { while (!mx.empty() && nums[mx.back()] <= nums[i]) mx.pop_back(); mx.push_back(i); while (!mn.empty() && nums[mn.back()] >= nums[i]) mn.pop_back(); mn.push_back(i); };\nauto pop = [&](int i) { if (!mx.empty() && mx.front() == i) mx.pop_front(); if (!mn.empty() && mn.front() == i) mn.pop_front(); };\n{code}\n}\nint main() { cout << f({1, 6, 2, 7}, 4); }\n',
   'py': 'from collections import deque\ndef f(nums, limit):\n    n, mx, mn = len(nums), deque(), deque()\n    def top(q): return nums[q[0]] if q else 0\n    def push(i):\n        while mx and nums[mx[-1]] <= nums[i]: mx.pop()\n        mx.append(i)\n        while mn and nums[mn[-1]] >= nums[i]: mn.pop()\n        mn.append(i)\n    def pop(i):\n        if mx and mx[0] == i: mx.popleft()\n        if mn and mn[0] == i: mn.popleft()\n{code4}\nprint(f([1, 6, 2, 7], 4))\n'},
  '2', {'*': {'nums[l]': '3', 'nums[r]': '4', '0': '1'}},
  RND + 'for _ in range(400):\n    a = [random.randint(1, 9) for _ in range(random.randint(0, 9))]\n    k = random.randint(0, 6)\n    assert f(a, k) == max([j - i for i in range(len(a)) for j in range(i + 1, len(a) + 1) if max(a[i:j]) - min(a[i:j]) <= k], default=0)\n'),
 ('mq', '每次往前跳 1～k 格', {
   'cpp': H + 'int f(vector<int> nums, int k) {\nint n = nums.size();\n{code}\n}\nint main() { cout << f({5, -1, -2, -4, 3}, 2); }\n',
   'py': 'from collections import deque\ndef f(nums, k):\n    n = len(nums)\n{code4}\nprint(f([5, -1, -2, -4, 3], 2))\n'},
  '6', {'*': {'i - k + 1': '1', 'i - k - 1': '7', 'i - 1': '1'}},
  RND + 'def b(a, k, i=0):\n    return a[i] + max([b(a, k, j) for j in range(i + 1, min(len(a), i + k + 1))], default=0)\nfor _ in range(400):\n    a = [random.randint(-9, 9) for _ in range(random.randint(1, 9))]\n    k = random.randint(1, 4)\n    assert f(a, k) == b(a, k)\n'),
 ('mq', '和至少 k', {
   'cpp': H + 'int f(vector<int> a, int k) {\nint n = a.size(); vector<int> pre(n + 1); for (int i = 0; i < n; i++) pre[i + 1] = pre[i] + a[i];\ndeque<int> dq; int ans = n + 1;\n{code}\nreturn ans > n ? -1 : ans; }\nint main() { cout << f({2, -1, 3}, 3); }\n',
   'py': 'from collections import deque\ndef f(a, k):\n    n, pre = len(a), [0]\n    for x in a: pre.append(pre[-1] + x)\n    dq, ans = deque(), n + 1\n{code4}\n    return -1 if ans > n else ans\nprint(f([2, -1, 3], 3))\n'},
  '1', {'*': {'<=': '-1', '<': '-1', '==': '3'}},
  RND + 'for _ in range(400):\n    a = [random.randint(-5, 6) for _ in range(random.randint(1, 9))]\n    k = random.randint(1, 12)\n    assert f(a, k) == min([j - i for i in range(len(a)) for j in range(i + 1, len(a) + 1) if sum(a[i:j]) >= k], default=-1)\n'),
 ('bst', '最小的數', {
   'cpp': NODE + 'int f(TreeNode* node, int target) {\n{code}\n}\nint main() { cout << f(N(8, N(3, N(1), N(6)), N(10)), 5); }\n',
   'py': PYNODE + 'def f(node, target):\n{code4}\nprint(f(N(8, N(3, N(1), N(6)), N(10)), 5))\n'},
  '6', {'cpp': {'node->right': '10', 'nullptr': '8', 'node': '錯誤'}, 'py': {'node.right': '10', 'None': '8', 'node': '錯誤'}},
  RBST + 'for _ in range(400):\n    a = random.sample(range(20), random.randint(0, 9))\n    t = random.randint(0, 20)\n    assert f(bst(a), t) == min([x for x in a if x >= t], default=-1)\n'),
 ('bst', '分開的地方', {
   'cpp': NODE + 'int f(TreeNode* node, int p, int q) {\n{code}\n}\nint main() { TreeNode* t = N(6, N(2, N(0), N(4)), N(8, N(7), N(9))); cout << f(t, 2, 8) << " " << f(t, 9, 7); }\n',
   'py': PYNODE + 'def f(node, p, q):\n{code4}\nt = N(6, N(2, N(0), N(4)), N(8, N(7), N(9)))\nprint(f(t, 2, 8), f(t, 9, 7))\n'},
  '6 8', {'*': {'min(p, q)': '2 7', 'p': '2 8', 'q': '6 7'}},
  RBST + 'def path(t, x):\n    if not t: return []\n    if t.val == x: return [x]\n    r = path(t.left, x) or path(t.right, x)\n    return [t.val] + r if r else []\nfor _ in range(400):\n    a = random.sample(range(20), random.randint(2, 9))\n    p, q = random.sample(a, 2); t = bst(a)\n    assert f(t, p, q) == [x for x, y in zip(path(t, p), path(t, q)) if x == y][-1]\n'),
 ('bst', 'lo～hi 之間', {
   'cpp': NODE + '{code}\nint main() { cout << f(N(5, N(2, N(1), N(4)), N(8)), 3, 6); }\n',
   'py': PYNODE + '{code}\nprint(f(N(5, N(2, N(1), N(4)), N(8)), 3, 6))\n'},
  '9', {'cpp': {'go(t->left)': '5', '0': '5', 't->val': '7'}, 'py': {'go(t.left)': '5', '0': '5', 't.val': '7'}},
  RBST + 'for _ in range(400):\n    a = random.sample(range(20), random.randint(0, 9))\n    lo, hi = sorted(random.choices(range(20), k=2))\n    assert f(bst(a), lo, hi) == sum(x for x in a if lo <= x <= hi)\n'),
 ('trie', '可以代表任何一個字母', {
   'cpp': H + 'struct Node { Node* child[26] = {}; bool end = false; };\n{code}\nbool f(vector<string> ws, string q) { Node* root = new Node(); for (string& w : ws) { Node* p = root; for (char c : w) { if (!p->child[c - 97]) p->child[c - 97] = new Node(); p = p->child[c - 97]; } p->end = true; } return dfs(root, q, 0); }\nint main() { for (string q : {"b.d", ".", ".."}) cout << f({"bad", "a"}, q) << " "; }\n',
   'py': '{code}\ndef f(ws, q):\n    root = {}\n    for w in ws:\n        p = root\n        for c in w: p = p.setdefault(c, {})\n        p["$"] = True\n    return dfs(root, q, 0)\nprint(*[int(f(["bad", "a"], q)) for q in ["b.d", ".", ".."]])\n'},
  '1 1 0', {'cpp': {'i': '0 0 0', '0': '0 0 0', 'w.size()': '0 1 1'}, 'py': {'i': '0 0 0', '0': '0 0 0', 'len(w)': '0 1 1'}},
  RND + 'for _ in range(400):\n    ws = ["".join(random.choices("abc", k=random.randint(1, 4))) for _ in range(random.randint(1, 5))]\n    q = "".join(random.choices("abc..", k=random.randint(1, 4)))\n    assert f(ws, q) == any(len(w) == len(q) and all(y in (x, ".") for x, y in zip(w, q)) for w in ws)\n'),
 ('trie', '最短的字根', {
   'cpp': H + 'struct Node { Node* child[26] = {}; bool end = false; };\nstring f(vector<string> ws, string w) { Node* root = new Node(); for (string& x : ws) { Node* p = root; for (char c : x) { if (!p->child[c - 97]) p->child[c - 97] = new Node(); p = p->child[c - 97]; } p->end = true; }\n{code}\n}\nint main() { cout << f({"cat", "catt"}, "cattle"); }\n',
   'py': 'def f(ws, w):\n    root = {}\n    for x in ws:\n        p = root\n        for c in x: p = p.setdefault(c, {})\n        p["$"] = True\n{code4}\nprint(f(["cat", "catt"], "cattle"))\n'},
  'cat', {'cpp': {'i': 'ca', 'i - 1': 'c', 'w.size()': 'cattle'}, 'py': {'i': 'ca', 'i - 1': 'c', 'len(w)': 'cattle'}},
  RND + 'for _ in range(400):\n    ws = ["".join(random.choices("ab", k=random.randint(1, 4))) for _ in range(random.randint(1, 4))]\n    w = "".join(random.choices("ab", k=random.randint(1, 6)))\n    assert f(ws, w) == min([x for x in ws if w.startswith(x)] + [w], key=len)\n'),
 ('trie', '同一個商品再放一次', {
   'cpp': H + 'struct Node { Node* child[26] = {}; int sum = 0; };\nNode* root = new Node(); unordered_map<string, int> old;\nvoid put(string w, int val) {\n{code}\n}\nint q(string p) { Node* x = root; for (char c : p) { x = x->child[c - 97]; if (!x) return 0; } return x->sum; }\nint main() { put("app", 3); put("apple", 2); cout << q("ap") << " "; put("app", 5); cout << q("ap"); }\n',
   'py': 'from collections import defaultdict\nclass Node:\n    def __init__(self): self.child, self.sum = {}, 0\nroot, old = Node(), defaultdict(int)\ndef put(w, val):\n{code4}\ndef q(p):\n    x = root\n    for c in p:\n        if c not in x.child: return 0\n        x = x.child[c]\n    return x.sum\nput("app", 3); put("apple", 2)\na = q("ap"); put("app", 5)\nprint(a, q("ap"))\n'},
  '5 7', {'*': {'val': '5 10', 'val + old[w]': '5 13', 'old[w]': '0 3'}},
  RND + 'for _ in range(400):\n    root, old, d = Node(), defaultdict(int), {}\n    for _ in range(random.randint(1, 8)):\n        w, v = "".join(random.choices("ab", k=random.randint(1, 3))), random.randint(1, 9)\n        put(w, v); d[w] = v\n        p = "".join(random.choices("ab", k=random.randint(1, 3)))\n        assert q(p) == sum(v for w, v in d.items() if w.startswith(p))\n'),
 ('uf', '最少要搬幾條線', {
   'cpp': UFCU + 'int f(int n, vector<vector<int>> edges) {\ninit(n);\n{code}\n}\nint main() { cout << f(6, {{0, 1}, {0, 2}, {0, 3}, {1, 2}, {1, 3}}); }\n',
   'py': UFPU + 'def f(n, edges):\n    init(n)\n{code4}\nprint(f(6, [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3)]))\n'},
  '2', {'*': {'groups': '3', 'n - groups': '3', 'n - 1': '5'}},
  COMP + RND + 'for _ in range(400):\n    n = random.randint(1, 6)\n    es = [(a, b) for a in range(n) for b in range(a) if random.random() < .5]\n    assert f(n, es) == (-1 if len(es) < n - 1 else len(set(comp(n, es))) - 1)\n'),
 ('uf', '最大的一組有幾個人', {
   'cpp': UFC + 'int f(int n, vector<vector<int>> edges) {\ninit(n);\n{code}\n}\nint main() { cout << f(5, {{0, 1}, {0, 2}, {3, 4}, {2, 4}}); }\n',
   'py': UFP + 'def f(n, edges):\n    init(n)\n{code4}\nprint(f(5, [(0, 1), (0, 2), (3, 4), (2, 4)]))\n'},
  '5', {'*': {'1': '4', 'sz[b]': '4', 'sz[ra]': '8'}},
  COMP + RND + 'for _ in range(400):\n    n = random.randint(1, 8)\n    es = [(a, b) for a in range(n) for b in range(a) if random.random() < .25]\n    random.shuffle(es); g = comp(n, es)\n    assert f(n, es) == max(g.count(x) for x in g)\n'),
 ('uf', '全部連通最少花多少', {
   'cpp': UFCU + 'int f(int n, vector<array<int, 3>> edges) {\ninit(n); sort(edges.begin(), edges.end());\n{code}\n}\nint main() { cout << f(3, {{1, 0, 1}, {2, 1, 2}, {4, 0, 2}}); }\n',
   'py': UFPU + 'def f(n, edges):\n    init(n)\n    edges = sorted(edges)\n{code4}\nprint(f(3, [(1, 0, 1), (2, 1, 2), (4, 0, 2)]))\n'},
  '3', {'cpp': {'!unite(u, v)': '4', 'u != v': '7', 'find(u) != v': '7'}, 'py': {'not union(u, v)': '4', 'u != v': '7', 'find(u) != v': '7'}},
  COMP + RND + 'from itertools import combinations\nfor _ in range(400):\n    n = random.randint(1, 5)\n    es = [(random.randint(1, 9), a, b) for a in range(n) for b in range(a) if random.random() < .6 or b == a - 1]\n    assert f(n, es) == min(sum(w for w, _, _ in c) for c in combinations(es, n - 1) if len(set(comp(n, [(a, b) for _, a, b in c]))) == 1)\n'),
 ('dijk', '最累的那一段', {
   'cpp': DJC + 'int f(int n) {\nvector<int> dist(n, INT_MAX); dist[0] = 0; priority_queue<P, vector<P>, greater<P>> pq; pq.push({0, 0});\nwhile (!pq.empty()) { auto [d, u] = pq.top(); pq.pop(); if (d > dist[u]) continue;\n{code}\n}\nreturn dist[n - 1]; }\nint main() { adj.resize(4); e(0, 1, 3); e(1, 3, 2); e(0, 2, 1); e(2, 3, 4); cout << f(4); }\n',
   'py': DJP + 'def f(adj, t):\n    dist, pq = [math.inf] * len(adj), [(0, 0)]\n    dist[0] = 0\n    while pq:\n        d, u = heapq.heappop(pq)\n        if d > dist[u]: continue\n{code8}\n    return dist[t]\nprint(f(mk(4, [(0, 1, 3), (1, 3, 2), (0, 2, 1), (2, 3, 4)]), 3))\n'},
  '3', {'*': {'d + w': '5', 'min(d, w)': '0', 'w': '2'}},
  RND + PATHS + 'for _ in range(400):\n    n, es = rg(); g = mk(n, es)\n    assert f(g, n - 1) == min([max(ws) for ws, _ in paths(g, 0, n - 1)], default=math.inf)\n'),
 ('dijk', '最短的走法有幾種', {
   'cpp': DJC + 'int f(int n) {\nvector<int> dist(n, INT_MAX), ways(n); dist[0] = 0; ways[0] = 1; priority_queue<P, vector<P>, greater<P>> pq; pq.push({0, 0});\nwhile (!pq.empty()) { auto [d, u] = pq.top(); pq.pop(); if (d > dist[u]) continue;\n{code}\n}\nreturn ways[n - 1]; }\nint main() { adj.resize(5); e(0, 1, 1); e(0, 2, 1); e(1, 3, 1); e(2, 3, 1); e(3, 4, 1); e(0, 4, 3); cout << f(5); }\n',
   'py': DJP + 'def f(adj, t):\n    dist, ways, pq = [math.inf] * len(adj), [0] * len(adj), [(0, 0)]\n    dist[0], ways[0] = 0, 1\n    while pq:\n        d, u = heapq.heappop(pq)\n        if d > dist[u]: continue\n{code8}\n    return ways[t]\nprint(f(mk(5, [(0, 1, 1), (0, 2, 1), (1, 3, 1), (2, 3, 1), (3, 4, 1), (0, 4, 3)]), 4))\n'},
  '3', {'*': {'1': '2', 'ways[v]': '2', 'w': '2'}},
  RND + PATHS + 'for _ in range(400):\n    n, es = rg(); g = mk(n, es)\n    r = [sum(ws) for ws, _ in paths(g, 0, n - 1)]\n    assert f(g, n - 1) == (r.count(min(r)) if r else 0)\n'),
 ('dijk', '把最短路徑印出來', {
   'cpp': DJC + 'void f(int n, int src) {\nvector<int> dist(n, INT_MAX), prev(n, -1); dist[src] = 0; priority_queue<P, vector<P>, greater<P>> pq; pq.push({0, src});\nwhile (!pq.empty()) { auto [d, u] = pq.top(); pq.pop(); if (d > dist[u]) continue;\n{code}\n}\nvector<int> p; for (int x = n - 1; x != -1; x = prev.at(x)) { p.push_back(x); if ((int)p.size() > n) abort(); }\nreverse(p.begin(), p.end()); for (int x : p) cout << x << " "; }\nint main() { adj.resize(4); e(0, 1, 4); e(0, 2, 1); e(2, 1, 2); e(1, 3, 1); f(4, 0); }\n',
   'py': DJP + 'def f(adj, src, t):\n    dist, prev, pq = [math.inf] * len(adj), [-1] * len(adj), [(0, src)]\n    dist[src] = 0\n    while pq:\n        d, u = heapq.heappop(pq)\n        if d > dist[u]: continue\n{code8}\n    p = []\n    while t != -1:\n        p.append(t)\n        t = prev[t]\n        assert len(p) <= len(adj)\n    return p[::-1]\nprint(*f(mk(4, [(0, 1, 4), (0, 2, 1), (2, 1, 2), (1, 3, 1)]), 0, 3))\n'},
  '0 2 1 3', {'*': {'v': '錯誤', 'src': '0 3', 'w': '錯誤'}},
  RND + PATHS + 'for _ in range(400):\n    n, es = rg(); g = mk(n, es)\n    r = [(sum(ws), p) for ws, p in paths(g, 0, n - 1)]\n    if r: assert (min(r)[0], f(g, 0, n - 1)) in r\n'),
 ('knap', '剛好裝滿', {
   'cpp': H + 'int f(vector<int> w, vector<int> v, int W) {\nint n = w.size();\n{code}\n}\nint main() { cout << f({2, 3, 4}, {3, 4, 9}, 5); }\n',
   'py': 'def f(w, v, W):\n    n = len(w)\n{code4}\nprint(f([2, 3, 4], [3, 4, 9], 5))\n'},
  '7', {'cpp': {'0': '9', '-1': '8', '1e9': '1000000009'}, 'py': {'0': '9', '-1': '8', '10**9': '1000000009'}},
  RND + SUBS + 'for _ in range(400):\n    n = random.randint(1, 6)\n    w, v, W = [random.randint(1, 6) for _ in range(n)], [random.randint(1, 9) for _ in range(n)], random.randint(1, 12)\n    r, b = f(w, v, W), [sum(v[i] for i in s) for s in subs(range(n)) if sum(w[i] for i in s) == W]\n    assert r == max(b) if b else r < 0\n'),
 ('knap', '重量和體積', {
   'cpp': H + 'int f(vector<pair<int, int>> items, int A, int B) {\nvector<vector<int>> dp(A + 1, vector<int>(B + 1));\n{code}\n}\nint main() { cout << f({{1, 1}, {1, 2}, {2, 2}, {3, 1}}, 4, 4); }\n',
   'py': 'def f(items, A, B):\n    dp = [[0] * (B + 1) for _ in range(A + 1)]\n{code4}\nprint(f([(1, 1), (1, 2), (2, 2), (3, 1)], 4, 4))\n'},
  '2', {'*': {'a': '3', 'a - 1': '3', 'w': '3'}},
  RND + SUBS + 'for _ in range(400):\n    it = [(random.randint(1, 5), random.randint(1, 5)) for _ in range(random.randint(1, 6))]\n    A, B = random.randint(1, 12), random.randint(1, 12)\n    assert f(it, A, B) == max(len(s) for s in subs(it) if sum(x for x, _ in s) <= A and sum(y for _, y in s) <= B)\n'),
 ('knap', '分成兩堆', {
   'cpp': H + 'int f(vector<int> nums) {\nint sum = accumulate(nums.begin(), nums.end(), 0);\n{code}\n}\nint main() { cout << f({1, 6, 3}); }\n',
   'py': 'def f(nums):\n    total = sum(nums)\n{code4}\nprint(f([1, 6, 3]))\n'},
  '2', {'cpp': {'sum - a': '6', 'half - a': '1', 'a': '4'}, 'py': {'total - a': '6', 'half - a': '1', 'a': '4'}},
  RND + SUBS + 'for _ in range(400):\n    a = [random.randint(1, 9) for _ in range(random.randint(1, 7))]\n    assert f(a) == min(abs(sum(a) - 2 * sum(s)) for s in subs(a))\n'),
 ('bit', '都出現 3 次', {
   'cpp': H + 'int f(vector<int> nums) {\n{code}\n}\nint main() { cout << f({6, 6, 3, 6}); }\n',
   'py': 'def f(nums):\n{code4}\nprint(f([6, 6, 3, 6]))\n'},
  '3', {'cpp': {'% 2': '5', '/ 3': '6', '> 0': '7'}, 'py': {'% 2': '5', '// 3': '6', '> 0': '7'}},
  RND + 'for _ in range(400):\n    *t, x = random.sample(range(50), random.randint(1, 5))\n    a = t * 3 + [x]; random.shuffle(a)\n    assert f(a) == [y for y in a if a.count(y) == 1][0]\n'),
 ('bit', '兩個數只出現 1 次', {
   'cpp': H + 'void f(vector<int> nums) {\n{code}\ncout << min(a, b) << " " << max(a, b); }\nint main() { f({1, 2, 1, 3, 2, 5}); }\n',
   'py': 'def f(nums):\n{code4}\n    return sorted([a, b])\nprint(*f([1, 2, 1, 3, 2, 5]))\n'},
  '3 5', {'*': {'x': '0 6', '1': '0 6', 'x >> 1': '0 6'}},
  RND + 'for _ in range(400):\n    p, q, *t = random.sample(range(50), random.randint(2, 6))\n    a = t * 2 + [p, q]; random.shuffle(a)\n    assert f(a) == sorted(y for y in a if a.count(y) == 1)\n'),
 ('bit', '每個數全部 &', {
   'cpp': H + 'int f(int l, int r) {\n{code}\n}\nint main() { cout << f(5, 7); }\n',
   'py': 'def f(l, r):\n{code4}\nprint(f(5, 7))\n'},
  '4', {'*': {'l': '5', 'r + 1': '0', 'r >> 1': '3'}},
  RND + 'from functools import reduce\nfor _ in range(400):\n    l, r = sorted(random.choices(range(130), k=2))\n    assert f(l, r) == reduce(lambda x, y: x & y, range(l, r + 1))\n'),
 ('seg', '區間最大值', {
   'cpp': H + 'vector<int> tr(64);\nvoid build(vector<int>& a, int node, int l, int r) { if (l == r) { tr[node] = a[l]; return; } int m = (l + r) / 2; build(a, 2 * node, l, m); build(a, 2 * node + 1, m + 1, r); tr[node] = max(tr[2 * node], tr[2 * node + 1]); }\n{code}\nint main() { vector<int> a{-5, -3, -8, -2}; build(a, 1, 0, 3); cout << query(1, 0, 3, 0, 2); }\n',
   'py': 'import math\ntr = [0] * 64\ndef build(a, node, l, r):\n    if l == r: tr[node] = a[l]; return\n    m = (l + r) // 2\n    build(a, 2 * node, l, m); build(a, 2 * node + 1, m + 1, r)\n    tr[node] = max(tr[2 * node], tr[2 * node + 1])\n{code}\nbuild([-5, -3, -8, -2], 1, 0, 3)\nprint(query(1, 0, 3, 0, 2))\n'},
  '-3', {'*': {'0': '0', '-1': '-1', 'tr[node]': '-2'}},
  RND + 'for _ in range(400):\n    a = [random.randint(-20, 5) for _ in range(random.randint(1, 9))]\n    n = len(a); build(a, 1, 0, n - 1); x, y = sorted(random.choices(range(n), k=2))\n    assert query(1, 0, n - 1, x, y) == max(a[x:y + 1])\n'),
 ('seg', '整段都加 v', {
   'cpp': BITC + '{code}\nint main() { bit.assign(6, 0); rangeAdd(2, 4, 3); rangeAdd(3, 5, 1); for (int i = 1; i <= 5; i++) cout << get(i) << " "; }\n',
   'py': BITP + '{code}\nrange_add(2, 4, 3); range_add(3, 5, 1)\nprint(*[get(i) for i in range(1, 6)])\n'},
  '0 3 4 4 1', {'*': {'r': '0 3 4 1 0', 'r - 1': '0 3 1 0 0', 'l': '0 0 0 0 0'}},
  RND + 'for _ in range(400):\n    n = random.randint(1, 9); bit[:] = [0] * (n + 1); a = [0] * (n + 1)\n    for _ in range(5):\n        l, r = sorted(random.choices(range(1, n + 1), k=2)); v = random.randint(-9, 9); range_add(l, r, v)\n        for i in range(l, r + 1): a[i] += v\n    assert [get(i) for i in range(1, n + 1)] == a[1:]\n'),
 ('seg', '右邊有幾個數比它小', {
   'cpp': BITC + 'void f(vector<int> nums) {\nint n = nums.size(); bit.assign(10, 0); vector<int> ans(n);\n{code}\nfor (int x : ans) cout << x << " "; }\nint main() { f({3, 1, 3, 2}); }\n',
   'py': BITP + 'def f(nums):\n    n = len(nums); bit[:] = [0] * 10; ans = [0] * n\n{code4}\n    return ans\nprint(*f([3, 1, 3, 2]))\n'},
  '2 0 1 0', {'*': {'nums[i]': '3 0 1 0', 'nums[i] + 1': '3 1 1 0', 'i': '0 0 1 0'}},
  RND + 'for _ in range(400):\n    a = [random.randint(1, 9) for _ in range(random.randint(1, 9))]\n    assert f(a) == [sum(y < x for y in a[i + 1:]) for i, x in enumerate(a)]\n'),
 ('kmp', 'p 在裡面出現 t 次', {
   'cpp': LPSC + 'int f(string p, int t) {\n{code}\n}\nint main() { cout << f("ababa", 3); }\n',
   'py': LPSP + 'def f(p, t):\n{code4}\nprint(f("ababa", 3))\n'},
  '9', {'*': {'m': '15', 'L': '11', 'm - 1': '13'}},
  RND + 'from itertools import product\nfrom functools import lru_cache\n@lru_cache(None)\ndef b(p, t):\n    for n in range(len(p), 10):\n        for s in product("ab", repeat=n):\n            if sum("".join(s).startswith(p, i) for i in range(n)) >= t: return n\nfor _ in range(400):\n    p, t = "".join(random.choices("ab", k=random.randint(1, 3))), random.randint(1, 3)\n    assert f(p, t) == b(p, t)\n'),
 ('kmp', '開頭最長的回文', {
   'cpp': LPSC + 'int f(string s) {\n{code}\n}\nint main() { cout << f("aa") << " " << f("abac"); }\n',
   'py': LPSP + 'def f(s):\n{code4}\nprint(f("aa"), f("abac"))\n'},
  '2 3', {'*': {'""': '3 3', 's': '5 3', 'rev': '5 3'}},
  RND + 'for _ in range(400):\n    s = "".join(random.choices("ab", k=random.randint(1, 10)))\n    assert f(s) == max(k for k in range(1, len(s) + 1) if s[:k] == s[:k][::-1])\n'),
 ('kmp', '開頭幾個字搬到最後面', {
   'cpp': LPSC + 'bool f(string s, string goal) {\n{code}\n}\nint main() { cout << f("abcde", "cdeab") << " " << f("abcde", "abced"); }\n',
   'py': LPSP + 'def f(s, goal):\n{code4}\nprint(int(f("abcde", "cdeab")), int(f("abcde", "abced")))\n'},
  '1 0', {'*': {'s': '0 0', 's + goal': '1 1', 'goal': '1 1'}},
  RND + 'for _ in range(400):\n    s = "".join(random.choices("ab", k=random.randint(1, 5)))\n    g = "".join(random.sample(s, len(s)) if random.random() < .8 else random.choices("ab", k=random.randint(1, 5)))\n    assert f(s, g) == any(s[i:] + s[:i] == g for i in range(len(s)))\n'),
 ('bitdp', '最少要找幾個人', {
   'cpp': H + 'int f(int k, vector<int> people) {\nint full = 1 << k; vector<int> dp(full, 1e9); dp[0] = 0;\n{code}\n}\nint main() { int r = f(3, {3, 6, 2}); cout << (r >= 1e9 ? -1 : r); }\n',
   'py': 'import math\ndef f(k, people):\n    full = 1 << k\n    dp = [math.inf] * full\n    dp[0] = 0\n{code4}\nr = f(3, [3, 6, 2])\nprint(-1 if r == math.inf else r)\n'},
  '2', {'*': {'mask ^ p': '3', 'mask + p': '錯誤', 'p': '-1'}},
  RND + SUBS + 'def o(s):\n    r = 0\n    for x in s: r |= x\n    return r\nfor _ in range(400):\n    k = random.randint(1, 4); ps = [random.randrange(1, 1 << k) for _ in range(random.randint(1, 5))]\n    assert f(k, ps) == min([len(s) for s in subs(ps) if o(s) == (1 << k) - 1], default=math.inf)\n'),
 ('bitdp', '從哪一站出發都可以', {
   'cpp': H + 'int f(vector<vector<int>> d) {\nint n = d.size(), full = 1 << n; vector<vector<int>> dp(full, vector<int>(n, 1e9));\n{code}\nfor (int mask = 0; mask < full; mask++) for (int i = 0; i < n; i++) { if (dp[mask][i] >= 1e9) continue; for (int j = 0; j < n; j++) if (!(mask >> j & 1)) dp[mask | 1 << j][j] = min(dp[mask | 1 << j][j], dp[mask][i] + d[i][j]); }\nreturn *min_element(dp[full - 1].begin(), dp[full - 1].end()); }\nint main() { cout << f({{0, 1, 2}, {1, 0, 9}, {2, 9, 0}}); }\n',
   'py': 'import math\ndef f(d):\n    n = len(d); full = 1 << n\n    dp = [[math.inf] * n for _ in range(full)]\n{code4}\n    for mask in range(full):\n        for i in range(n):\n            for j in range(n):\n                if not mask >> j & 1: dp[mask | 1 << j][j] = min(dp[mask | 1 << j][j], dp[mask][i] + d[i][j])\n    return min(dp[-1])\nprint(f([[0, 1, 2], [1, 0, 9], [2, 9, 0]]))\n'},
  '3', {'*': {'1': '9', 'i': '2', 'full - 1': '0'}},
  RND + 'from itertools import permutations\nfor _ in range(400):\n    n = random.randint(1, 5); d = [[random.randint(1, 9) for _ in range(n)] for _ in range(n)]\n    assert f(d) == min(sum(d[a][b] for a, b in zip(p, p[1:])) for p in permutations(range(n)))\n'),
 ('bitdp', '最多能分出幾組', {
   'cpp': H + 'int f(vector<int> a, int T) {\nint n = a.size(), full = 1 << n; vector<int> dp(full), sum(full);\nfor (int s = 0; s < full; s++) for (int j = 0; j < n; j++) if (s >> j & 1) sum[s] += a[j];\n{code}\n}\nint main() { cout << f({1, 4, 2, 4}, 4); }\n',
   'py': 'def f(a, T):\n    n = len(a); full = 1 << n; dp = [0] * full\n    total = [sum(a[j] for j in range(n) if s >> j & 1) for s in range(full)]\n{code4}\nprint(f([1, 4, 2, 4], 4))\n'},
  '2', {'*': {'s - 1': '3', 's & (s-1)': '1', 's >> 1': '0'}},
  RND + 'def b(a, T):\n    if not a: return 0\n    r, x, rest = b(a[1:], T), a[0], a[1:]\n    for m in range(1 << len(rest)):\n        if x + sum(y for i, y in enumerate(rest) if m >> i & 1) == T: r = max(r, 1 + b([y for i, y in enumerate(rest) if not m >> i & 1], T))\n    return r\nfor _ in range(400):\n    a, T = [random.randint(1, 5) for _ in range(random.randint(1, 6))], random.randint(2, 7)\n    assert f(a, T) == b(a, T)\n'),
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
            ind = lambda n: '\n'.join(' ' * n + l for l in code.split('\n'))
            src = h.replace('{code4}', ind(4)).replace('{code8}', ind(8)).replace('{code}', code)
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
