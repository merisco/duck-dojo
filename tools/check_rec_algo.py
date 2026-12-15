#!/usr/bin/env python3
"""演算法辨識模式（src/web.html 的 REC）說明檢查：python3 tools/check_rec_algo.py（-v 印出每一題）

每一列演算法 REC 都要有一筆 CASES，用 case(題名, frag, 解法, 範例, gen, brute, wrong, norm) 登記：
  frag   說明（第 4 欄）裡的關鍵句：一定要原封不動出現在說明裡。說明改了做法，這裡會擋，要重新確認解法還是「照說明寫的」
  解法   照說明的做法寫成的 Python 函式（不是隨便一個會過的解法）
  範例   [((參數…), 答案)]：LeetCode 題目的範例
  gen    產生一組隨機小資料（回傳參數 tuple）；跑 ROUNDS 組，和 brute 比對
  brute  暴力解：越直接越好，不能和解法用同一個想法
  wrong  [(錯誤寫法, 說明)]：說明提到「這樣會錯／會漏掉」的寫法，範例或隨機資料裡至少一組要真的不同
  norm   答案順序不重要時，比對前先整理的函式
  bex    只拿前幾個範例對暴力解（範例太大、暴力解跑不完時才設）
新增演算法的 REC 列時，這裡要補一筆，否則檢查失敗。隨機資料用固定種子，每次結果一樣。
"""
import bisect, copy, heapq, itertools, json, pathlib, random, re, sys
from collections import Counter, OrderedDict, defaultdict, deque
root = pathlib.Path(__file__).resolve().parent.parent
ROUNDS = 400
R = random.Random(20261215)
INF = float('inf')
CASES = {}
def case(name, frag, fn, ex, gen, brute, wrong=(), norm=lambda x: x, bex=9):
    if name in CASES: sys.exit(f'❌ {name}：CASES 重複登記')
    CASES[name] = dict(frag=frag, fn=fn, ex=ex, gen=gen, brute=brute, wrong=list(wrong), norm=norm, bex=bex)

# ---- 產生隨機資料的小工具 ----
ri = R.randint
def arr(lo, hi, a, b): return [ri(a, b) for _ in range(ri(lo, hi))]
def word(lo, hi, abc='abc'): return ''.join(R.choice(abc) for _ in range(ri(lo, hi)))
def subarrays(a): return [a[i:j] for i in range(len(a)) for j in range(i + 1, len(a) + 1)]
def intervals(n, hi, w): return [[s, s + ri(1, w)] for s in (ri(0, hi) for _ in range(ri(1, n)))]
def sort2(x): return sorted(sorted(y) for y in x)

# ---- 雜湊表 ----
def two_sum(nums, t):
    seen = {}
    for i, x in enumerate(nums):
        if t - x in seen: return [seen[t - x], i]
        seen[x] = i
def b_two_sum(nums, t): return next(([i, j] for i, j in itertools.combinations(range(len(nums)), 2) if nums[i] + nums[j] == t), None)
def g_two_sum():   # 題目保證剛好一組答案
    while True:
        a = arr(2, 7, -6, 6); t = ri(-8, 8)
        if sum(a[i] + a[j] == t for i, j in itertools.combinations(range(len(a)), 2)) == 1: return a, t
case('兩數之和', ['把看過的數字存進雜湊表', '「目標 − 它」'], two_sum, [(([2, 7, 11, 15], 9), [0, 1]), (([3, 2, 4], 6), [1, 2]), (([3, 3], 6), [0, 1])], g_two_sum, b_two_sum)

def group_ana(ss):
    d = defaultdict(list)
    for s in ss: d[''.join(sorted(s))].append(s)
    return list(d.values())
def b_group(ss):
    out = []
    for s in ss:
        for g in out:
            if Counter(g[0]) == Counter(s): g.append(s); break
        else: out.append([s])
    return out
case('字母異位詞分組', ['把每個單字排序後當成 key', 'eat、tea 都變成 aet'], group_ana, [((["eat", "tea", "tan", "ate", "nat", "bat"],), [["bat"], ["nat", "tan"], ["ate", "eat", "tea"]]), (([""],), [[""]])],
     lambda: ([word(0, 3) for _ in range(ri(1, 8))],), b_group, norm=sort2)

def longest_consec(nums):
    s = set(nums); best = 0
    for x in s:
        if x - 1 not in s:
            y = x
            while y + 1 in s: y += 1
            best = max(best, y - x + 1)
    return best
def b_consec(nums):
    best = run = 0; prev = None
    for x in sorted(set(nums)):
        run = run + 1 if prev is not None and x == prev + 1 else 1; prev = x; best = max(best, run)
    return best
case('最長連續序列', ['雜湊集合', '「前一個數不存在」的起點'], longest_consec, [(([100, 4, 200, 1, 3, 2],), 4), (([0, 3, 7, 2, 5, 8, 4, 6, 0, 1],), 9)], lambda: (arr(0, 12, -8, 8),), b_consec)

# ---- 前綴和 ----
def sub_sum_k(nums, k):
    cnt = Counter({0: 1}); pre = ans = 0
    for x in nums: pre += x; ans += cnt[pre - k]; cnt[pre] += 1
    return ans
case('和為 K 的子陣列', ['「每個前綴和出現過幾次」', '「目前前綴和 − K」'], sub_sum_k, [(([1, 1, 1], 2), 2), (([1, 2, 3], 3), 2)], lambda: (arr(1, 9, -3, 3), ri(-4, 4)), lambda a, k: sum(sum(s) == k for s in subarrays(a)))

def range_sum(nums, qs):
    pre = [0]
    for x in nums: pre.append(pre[-1] + x)
    return [pre[right + 1] - pre[left] for left, right in qs]
def g_ranges(a): return [sorted((ri(0, len(a) - 1), ri(0, len(a) - 1))) for _ in range(5)]
def g_range_sum(): a = arr(1, 8, -9, 9); return a, g_ranges(a)
case('區域和檢索 - 陣列不可變', ['pre[right + 1] − pre[left]'], range_sum, [(([-2, 0, 3, -5, 2, -1], [(0, 2), (2, 5), (0, 5)]), [1, -1, -3])], g_range_sum, lambda a, q: [sum(a[l:r + 1]) for l, r in q])

def pivot(nums):
    total = sum(nums); left = 0
    for i, x in enumerate(nums):
        if left == total - left - x: return i
        left += x
    return -1
case('尋找陣列的中心索引', ['總和 − left − 自己'], pivot, [(([1, 7, 3, 6, 5, 6],), 3), (([1, 2, 3],), -1), (([2, 1, -1],), 0)], lambda: (arr(1, 7, -3, 3),), lambda a: next((i for i in range(len(a)) if sum(a[:i]) == sum(a[i + 1:])), -1))

# ---- 雙指針 ----
def water(h, short=True):
    l, r, best = 0, len(h) - 1, 0
    while l < r:
        best = max(best, (r - l) * min(h[l], h[r]))
        if (h[l] < h[r]) == short: l += 1
        else: r -= 1
    return best
case('盛最多水的容器', ['左右兩個指針從兩端往內走', '移動比較矮的那根'], water, [(([1, 8, 6, 2, 5, 4, 8, 3, 7],), 49), (([1, 1],), 1)], lambda: (arr(2, 9, 0, 9),),
     lambda h: max((j - i) * min(h[i], h[j]) for i, j in itertools.combinations(range(len(h)), 2)), [(lambda h: water(h, False), '改成移動比較高的那根')])

def three_sum(nums):
    nums.sort(); out = []
    for i in range(len(nums) - 2):
        if i and nums[i] == nums[i - 1]: continue
        l, r = i + 1, len(nums) - 1
        while l < r:
            s = nums[i] + nums[l] + nums[r]
            if s < 0: l += 1
            elif s > 0: r -= 1
            else:
                out.append([nums[i], nums[l], nums[r]]); l += 1
                while l < r and nums[l] == nums[l - 1]: l += 1
    return out
case('三數之和', ['先排序，固定第一個數', '和太小就左指針右移，太大就右指針左移'], three_sum, [(([-1, 0, 1, 2, -1, -4],), [[-1, -1, 2], [-1, 0, 1]]), (([0, 1, 1],), []), (([0, 0, 0],), [[0, 0, 0]])], lambda: (arr(3, 9, -4, 4),),
     lambda a: [list(t) for t in {tuple(sorted(c)) for c in itertools.combinations(a, 3) if sum(c) == 0}], norm=sort2)

def is_pal(s):
    l, r = 0, len(s) - 1
    while l < r:
        if not s[l].isalnum(): l += 1
        elif not s[r].isalnum(): r -= 1
        elif s[l].lower() != s[r].lower(): return False
        else: l += 1; r -= 1
    return True
def b_pal(s): t = [c.lower() for c in s if c.isalnum()]; return t == t[::-1]
case('驗證回文串', ['一個指針從頭、一個從尾'], is_pal, [(("A man, a plan, a canal: Panama",), True), (("race a car",), False), ((" ",), True)], lambda: (word(1, 6, 'aAb, 1'),), b_pal)

def trap(h):
    l, r, lm, rm, ans = 0, len(h) - 1, 0, 0, 0
    while l <= r:
        lm = max(lm, h[l]); rm = max(rm, h[r])
        if lm < rm: ans += lm - h[l]; l += 1
        else: ans += rm - h[r]; r -= 1
    return ans
case('接雨水', ['左右指針各記住自己那邊看過的最高柱', '比較矮的那一邊'], trap, [(([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1],), 6), (([4, 2, 0, 3, 2, 5],), 9)], lambda: (arr(1, 10, 0, 6),), lambda h: sum(min(max(h[:i + 1]), max(h[i:])) - h[i] for i in range(len(h))))

# ---- 滑動窗口 ----
def longest_unique(s):
    win = set(); l = best = 0
    for r, c in enumerate(s):
        while c in win: win.remove(s[l]); l += 1
        win.add(c); best = max(best, r - l + 1)
    return best
case('無重複字元的最長子字串', ['右邊界一直往右擴', '遇到重複字元就把左邊界往右縮'], longest_unique, [(("abcabcbb",), 3), (("bbbbb",), 1), (("pwwkew",), 3)], lambda: (word(0, 10, 'abcd'),), lambda s: max([len(t) for t in subarrays(s) if len(set(t)) == len(t)] or [0]))

def min_window(s, t):
    need = Counter(t); miss = len(t); l = 0; best = ''
    for r, c in enumerate(s):
        miss -= need[c] > 0; need[c] -= 1
        while miss == 0:
            if not best or r - l + 1 < len(best): best = s[l:r + 1]
            need[s[l]] += 1; miss += need[s[l]] > 0; l += 1
    return best
case('最小覆蓋子字串', ['擴張到窗口包含全部字元，再縮左邊界找最短'], min_window, [(("ADOBECODEBANC", "ABC"), "BANC"), (("a", "a"), "a"), (("a", "aa"), "")], lambda: (word(1, 9), word(1, 3)),
     lambda s, t: min([x for x in subarrays(s) if not Counter(t) - Counter(x)] or [''], key=len))

def ones_k(a, k):
    l = zero = best = 0
    for r, x in enumerate(a):
        zero += x == 0
        while zero > k: zero -= a[l] == 0; l += 1
        best = max(best, r - l + 1)
    return best
case('最大連續 1 的個數 III', ['0 的數量不超過 k 就往右擴，超過就縮左邊界'], ones_k, [(([1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 0], 2), 6), (([0, 0, 1, 1, 0, 0, 1, 1, 1, 0, 1, 1, 0, 0, 0, 1, 1, 1, 1], 3), 10)], lambda: (arr(1, 11, 0, 1), ri(0, 4)), lambda a, k: max([len(s) for s in subarrays(a) if s.count(0) <= k] or [0]))

# ---- 堆疊 ----
def valid_paren(s):
    st = []
    for c in s:
        if c in '([{': st.append(c)
        elif not st or st.pop() + c not in ('()', '[]', '{}'): return False
    return not st
def b_paren(s):
    while True:
        t = s.replace('()', '').replace('[]', '').replace('{}', '')
        if t == s: return not s
        s = t
case('有效的括號', ['遇到左括號就放進堆疊', '堆疊頂端是不是對應的左括號'], valid_paren, [(("()",), True), (("()[]{}",), True), (("(]",), False), (("([])",), True)], lambda: (word(1, 6, '()[]') if ri(0, 2) else word(1, 4, '()'),), b_paren)

def temps(t):
    ans = [0] * len(t); st = []
    for i, x in enumerate(t):
        while st and t[st[-1]] < x: j = st.pop(); ans[j] = i - j
        st.append(i)
    return ans
case('每日溫度', ['「還沒等到更暖的日子」', '新的一天比頂端暖，就一路彈出'], temps, [(([73, 74, 75, 71, 69, 72, 76, 73],), [1, 1, 4, 2, 1, 1, 0, 0]), (([30, 60, 90],), [1, 1, 0])], lambda: (arr(1, 9, 30, 36),),
     lambda t: [next((j - i for j in range(i + 1, len(t)) if t[j] > t[i]), 0) for i in range(len(t))])

def hist(h):
    st = []; best = 0
    for i, x in enumerate(h + [0]):
        while st and h[st[-1]] >= x:
            top = h[st.pop()]; best = max(best, top * (i - (st[-1] if st else -1) - 1))
        st.append(i)
    return best
case('柱狀圖中最大的矩形', ['遞增的單調堆疊', '遇到比較矮的柱子就彈出'], hist, [(([2, 1, 5, 6, 2, 3],), 10), (([2, 4],), 4)], lambda: (arr(1, 9, 0, 6),), lambda h: max(min(s) * len(s) for s in subarrays(h)))

# ---- 單調佇列 ----
def slide_max(a, k):
    q = deque(); out = []
    for i, x in enumerate(a):
        while q and a[q[-1]] < x: q.pop()
        q.append(i)
        if q[0] <= i - k: q.popleft()
        if i >= k - 1: out.append(a[q[0]])
    return out
def g_slide(): a = arr(1, 10, -5, 5); return a, ri(1, len(a))
case('滑動窗口最大值', ['雙端佇列存索引、值由大到小', '先從尾端彈掉比它小的，隊頭過期就從前面彈掉'], slide_max, [(([1, 3, -1, -3, 5, 3, 6, 7], 3), [3, 3, 5, 5, 6, 7]), (([1], 1), [1])], g_slide, lambda a, k: [max(a[i:i + k]) for i in range(len(a) - k + 1)])

def diff_limit(a, lim):
    hi, lo = deque(), deque(); l = best = 0
    for r, x in enumerate(a):
        while hi and a[hi[-1]] < x: hi.pop()
        while lo and a[lo[-1]] > x: lo.pop()
        hi.append(r); lo.append(r)
        while a[hi[0]] - a[lo[0]] > lim:
            l += 1
            if hi[0] < l: hi.popleft()
            if lo[0] < l: lo.popleft()
        best = max(best, r - l + 1)
    return best
case('絕對差不超過限制的最長連續子陣列', ['滑動窗口＋兩個單調佇列', '最大 − 最小 > limit 就把左邊界右移'], diff_limit, [(([8, 2, 4, 7], 4), 2), (([10, 1, 2, 4, 7, 2], 5), 4), (([4, 2, 2, 2, 4, 4, 2, 2], 0), 3)], lambda: (arr(1, 10, 1, 9), ri(0, 6)), lambda a, k: max(len(s) for s in subarrays(a) if max(s) - min(s) <= k))

def jump6(a, k):
    dp = [a[0]] + [0] * (len(a) - 1); q = deque([0])
    for i in range(1, len(a)):
        if q[0] < i - k: q.popleft()
        dp[i] = a[i] + dp[q[0]]
        while q and dp[q[-1]] <= dp[i]: q.pop()
        q.append(i)
    return dp[-1]
def jump6_greedy(a, k):   # 每次跳到範圍內分數最高的格子
    i = 0; s = a[0]
    while i < len(a) - 1: i = max(range(i + 1, min(len(a), i + k + 1)), key=lambda j: a[j]); s += a[i]
    return s
def b_jump6(a, k):   # 中間每一格踩或不踩全部試，相鄰兩次最多差 k
    n = len(a); best = -INF
    for m in range(1 << max(n - 2, 0)):
        p = sorted({0, n - 1} | {i + 1 for i in range(n - 2) if m >> i & 1})
        if all(y - x <= k for x, y in zip(p, p[1:])): best = max(best, sum(a[i] for i in p))
    return best
case('跳躍遊戲 VI', ['這格的分數 ＋ 前 k 格裡最大的 dp', '用單調佇列存 dp，隊頭就是最大的', '直接跳到 2 只有 2 分，先踩 1 再到 2 有 3 分'], jump6,
     [(([1, -1, -2, 4, -7, 3], 2), 7), (([10, -5, -2, 4, 0, 3], 3), 17), (([1, -5, -20, 4, -1, 3, -6, -3], 2), 0), (([0, 1, 2], 2), 3)], lambda: (arr(1, 9, -9, 9), ri(1, 4)), b_jump6, [(jump6_greedy, '每次都跳到分數最高的格子')])
assert jump6_greedy([0, 1, 2], 2) == 2   # 說明寫的反例

# ---- 二分搜尋 ----
def search_rot(a, t):
    l, r = 0, len(a) - 1
    while l <= r:
        m = (l + r) // 2
        if a[m] == t: return m
        if a[l] <= a[m]:
            if a[l] <= t < a[m]: r = m - 1
            else: l = m + 1
        elif a[m] < t <= a[r]: l = m + 1
        else: r = m - 1
    return -1
def g_rot(): a = sorted(R.sample(range(15), ri(1, 9))); k = ri(0, len(a) - 1); return a[k:] + a[:k], ri(0, 15)
case('搜尋旋轉排序陣列', ['至少有一半是排好序的', '判斷目標在不在那一半'], search_rot, [(([4, 5, 6, 7, 0, 1, 2], 0), 4), (([4, 5, 6, 7, 0, 1, 2], 3), -1), (([1], 0), -1)], g_rot, lambda a, t: a.index(t) if t in a else -1)

def koko_ok(p, h, k): return sum((x + k - 1) // k for x in p) <= h
def koko(p, h):
    l, r = 1, max(p)
    while l < r:
        m = (l + r) // 2
        if koko_ok(p, h, m): r = m
        else: l = m + 1
    return l
def g_koko(): p = arr(1, 6, 1, 30); return p, len(p) + ri(0, 8)
case('愛吃香蕉的珂珂', ['對「速度」做二分搜尋', '能不能在 h 小時內吃完'], koko, [(([3, 6, 7, 11], 8), 4), (([30, 11, 23, 4, 20], 5), 30), (([30, 11, 23, 4, 20], 6), 23)], g_koko, lambda p, h: next(k for k in itertools.count(1) if koko_ok(p, h, k)),
     [(lambda p, h: -(-sum(p) // h), '直接用總根數 ÷ 小時數（沒考慮一小時只能吃同一堆）')])

def peak(a):
    l, r = 0, len(a) - 1
    while l < r:
        m = (l + r) // 2
        if a[m] < a[m + 1]: l = m + 1
        else: r = m
    return (l == 0 or a[l] > a[l - 1]) and (l == len(a) - 1 or a[l] > a[l + 1])
def g_peak():
    a = [ri(0, 9)]
    for _ in range(ri(0, 8)): a.append(R.choice([x for x in range(10) if x != a[-1]]))
    return (a,)
case('尋找峰值', ['比較 mid 和 mid+1', '往上坡的方向一定有峰值'], peak, [(([1, 2, 3, 1],), True), (([1, 2, 1, 3, 5, 6, 4],), True)], g_peak, lambda a: True)   # 任何一個峰值都算對，所以直接檢查回傳的位置是不是峰值

# ---- 鏈結串列 ----
class Node:
    def __init__(self, v): self.v, self.next = v, None
def build(vals, pos=-1):
    ns = [Node(v) for v in vals]
    for a, b in zip(ns, ns[1:]): a.next = b
    if pos >= 0: ns[-1].next = ns[pos]
    return ns[0] if ns else None
def rev_list(vals):
    prev, cur = None, build(vals)
    while cur: cur.next, prev, cur = prev, cur, cur.next
    out = []
    while prev: out.append(prev.v); prev = prev.next
    return out
case('反轉鏈結串列', ['next 改指回前一個節點', 'prev、cur 兩個指標'], rev_list, [(([1, 2, 3, 4, 5],), [5, 4, 3, 2, 1]), (([],), [])], lambda: (arr(0, 7, 0, 9),), lambda a: a[::-1])

def has_cycle(vals, pos):
    slow = fast = build(vals, pos)
    while fast and fast.next:
        slow, fast = slow.next, fast.next.next
        if slow is fast: return True
    return False
def g_cycle(): a = arr(1, 7, 0, 3); return a, ri(-1, len(a) - 1)
case('環狀鏈結串列', ['慢的一次走一步、快的一次走兩步'], has_cycle, [(([3, 2, 0, -4], 1), True), (([1, 2], 0), True), (([1], -1), False)], g_cycle, lambda a, pos: pos >= 0)

def lru(cap, ops):
    """雙向鏈結串列（最近用的放前面）＋雜湊表"""
    class D:
        def __init__(s, k=0, v=0): s.k, s.v, s.p, s.n = k, v, None, None
    head, tail = D(), D(); head.n, tail.p = tail, head; mp = {}; out = []
    def cut(x): x.p.n, x.n.p = x.n, x.p
    def front(x): x.p, x.n = head, head.n; head.n.p = x; head.n = x
    for op in ops:
        x = mp.get(op[0])
        if len(op) == 1:
            if x: cut(x); front(x)
            out.append(x.v if x else -1)
        else:
            if x: cut(x)
            elif len(mp) == cap: old = tail.p; cut(old); del mp[old.k]
            mp[op[0]] = y = D(*op); front(y)
    return out
def b_lru(cap, ops):
    use = []; out = []   # 由舊到新的 (key, value)
    for op in ops:
        hit = [p for p in use if p[0] == op[0]]
        if len(op) == 1: out.append(hit[0][1] if hit else -1)
        if hit: use.remove(hit[0])
        if len(op) == 2: use.append(op)
        elif hit: use.append(hit[0])
        use = use[-cap:]
    return out
case('LRU 快取', ['雙向鏈結串列記錄使用順序（最近用的放前面）', '雜湊表用 O(1) 找到節點'], lru, [((2, [(1, 1), (2, 2), (1,), (3, 3), (2,), (4, 4), (1,), (3,), (4,)]), [1, -1, -1, 3, 4])],
     lambda: (ri(1, 3), [(ri(1, 5),) if ri(0, 1) else (ri(1, 5), ri(0, 99)) for _ in range(15)]), b_lru)

# ---- 二元樹：節點是 (值, 左, 右) ----
def rtree(n, vals=None):
    vals = vals if vals is not None else R.sample(range(50), n)
    if not n: return None
    k = ri(0, n - 1); return (vals[0], rtree(k, vals[1:k + 1]), rtree(n - 1 - k, vals[k + 1:]))
def bst_of(vals):
    if not vals: return None
    k = ri(0, len(vals) - 1); return (vals[k], bst_of(vals[:k]), bst_of(vals[k + 1:]))
def lv(*a):   # LeetCode 的層序寫法 → 樹
    it = iter(a); nodes = [[next(it), None, None]]; q = deque(nodes)
    while q:
        x = q.popleft()
        for s in (1, 2):
            v = next(it, None)
            if v is not None: x[s] = [v, None, None]; q.append(x[s])
    return nodes[0]
def paths(t, pre=()): return [] if not t else [pre + (t[0],)] + paths(t[1], pre + (t[0],)) + paths(t[2], pre + (t[0],))   # 每個節點：根到它的路

def level(t):
    out = []; q = deque([t] if t else [])
    while q:
        out.append([x[0] for x in q])
        for _ in range(len(q)):
            x = q.popleft(); q.extend(c for c in x[1:] if c)
    return out
def b_level(t): d = defaultdict(list); [d[len(p)].append(p[-1]) for p in paths(t)]; return [d[k] for k in sorted(d)]
case('二元樹的層序遍歷', ['用佇列做 BFS', '一整層的節點'], level, [((lv(3, 9, 20, None, None, 15, 7),), [[3], [9, 20], [15, 7]]), ((None,), [])], lambda: (rtree(ri(0, 9)),), b_level)

def lca(t, p, q):
    if not t or t[0] in (p, q): return t and t[0]
    l, r = lca(t[1], p, q), lca(t[2], p, q)
    return t[0] if l is not None and r is not None else l if l is not None else r
def b_lca(t, p, q):
    a = next(x for x in paths(t) if x[-1] == p); b = next(x for x in paths(t) if x[-1] == q)
    return [x for x, y in zip(a, b) if x == y][-1]
def pick2(t): return R.sample([p[-1] for p in paths(t)], 2)
def g_lca(): t = rtree(ri(2, 9)); return (t, *pick2(t))
T236 = lv(3, 5, 1, 6, 2, 0, 8, None, None, 7, 4)
case('二元樹的最近公共祖先', ['遞迴問左右子樹有沒有找到目標', '兩邊都找到時，目前這個節點就是答案'], lca, [((T236, 5, 1), 3), ((T236, 5, 4), 5)], g_lca, b_lca)

def depth(t): return 1 + max(depth(t[1]), depth(t[2])) if t else 0
def diameter(t):
    best = 0
    def d(x):
        nonlocal best
        if not x: return 0
        l, r = d(x[1]), d(x[2]); best = max(best, l + r); return 1 + max(l, r)
    d(t); return best
def b_diam(t):
    ps = paths(t)
    return max(len(a) + len(b) - 2 * sum(x == y for x, y in zip(a, b)) for a in ps for b in ps)
case('二元樹的直徑', ['「左邊深度 + 右邊深度」', '只算根節點會漏掉'], diameter, [((lv(1, 2, 3, 4, 5),), 3), ((lv(1, 2),), 1)], lambda: (rtree(ri(1, 10)),), b_diam, [(lambda t: depth(t[1]) + depth(t[2]), '只算經過根節點的路')])

# ---- 二元搜尋樹 ----
def inorder(t): return inorder(t[1]) + [t[0]] + inorder(t[2]) if t else []
def is_bst(t, lo=-INF, hi=INF): return not t or (lo < t[0] < hi and is_bst(t[1], lo, t[0]) and is_bst(t[2], t[0], hi))
def b_bst(t): v = inorder(t); return all(a < b for a, b in zip(v, v[1:]))
def only_child(t): return not t or ((not t[1] or t[1][0] < t[0]) and (not t[2] or t[2][0] > t[0]) and only_child(t[1]) and only_child(t[2]))
def g_bst():
    v = sorted(arr(1, 6, 0, 12))
    if ri(0, 1) and len(v) > 1: i, j = R.sample(range(len(v)), 2); v[i], v[j] = v[j], v[i]
    return (bst_of(v),)
case('驗證二元搜尋樹', ['「允許的最小值和最大值」', '往左上界變成自己、往右下界變成自己'], is_bst, [((lv(2, 1, 3),), True), ((lv(5, 1, 4, None, None, 3, 6),), False)], g_bst, b_bst, [(only_child, '只比自己和直接的左右小孩')])

def kth(t, k):
    st = []
    while True:
        while t: st.append(t); t = t[1]
        t = st.pop(); k -= 1
        if not k: return t[0]
        t = t[2]
def g_kth(): v = sorted(R.sample(range(40), ri(1, 9))); return bst_of(v), ri(1, len(v))
case('二元搜尋樹中第 K 小的元素', ['中序遍歷（左 → 根 → 右）剛好由小到大', '走到第 k 個就是答案'], kth, [((lv(3, 1, 4, None, 2), 1), 1), ((lv(5, 3, 6, 2, 4, None, None, 1), 3), 3)], g_kth, lambda t, k: sorted(p[-1] for p in paths(t))[k - 1])

def lca_bst(t, p, q):
    while True:
        if p < t[0] and q < t[0]: t = t[1]
        elif p > t[0] and q > t[0]: t = t[2]
        else: return t[0]
def g_lca_bst(): t = bst_of(sorted(R.sample(range(40), ri(2, 9)))); return (t, *pick2(t))
T235 = lv(6, 2, 8, 0, 4, 7, 9, None, None, 3, 5)
case('二元搜尋樹的最近公共祖先', ['都比目前節點小就往左、都比較大就往右', '一大一小（或等於自己）'], lca_bst, [((T235, 2, 8), 6), ((T235, 2, 4), 2)], g_lca_bst, b_lca)

# ---- 字典樹 ----
def trie_add(t, w):
    for c in w: t = t.setdefault(c, {})
    t['$'] = 1
def trie_go(t, w):
    for c in w:
        if c not in t: return None
        t = t[c]
    return t
def trie_ops(ops):
    t = {}; out = []
    for op, w in ops:
        if op == 'insert': trie_add(t, w); out.append(None)
        else: x = trie_go(t, w); out.append(x is not None and (op == 'startsWith' or '$' in x))
    return out
def b_trie(ops):
    ws = []; out = []
    for op, w in ops:
        if op == 'insert': ws.append(w); out.append(None)
        else: out.append(w in ws if op == 'search' else any(x.startswith(w) for x in ws))
    return out
case('實作字典樹', ['每個節點代表一個字元', '相同字首的單字共用同一條路徑'], trie_ops, [(([('insert', 'apple'), ('search', 'apple'), ('search', 'app'), ('startsWith', 'app'), ('insert', 'app'), ('search', 'app')],), [None, True, False, True, None, True])],
     lambda: ([(R.choice(['insert', 'search', 'startsWith']), word(1, 3, 'ab')) for _ in range(12)],), b_trie)

def suggest(products, typed):
    t = {}; out = []
    for p in products: trie_add(t, p)
    def walk(x, pre, res):
        if '$' in x: res.append(pre)
        for c in sorted(k for k in x if k != '$'):
            if len(res) < 3: walk(x[c], pre + c, res)
        return res
    for i in range(1, len(typed) + 1):
        x = trie_go(t, typed[:i]); out.append(walk(x, typed[:i], []) if x is not None else [])
    return out
case('搜尋推薦系統', ['把商品名稱放進字典樹', '沿著打過的字首走下去'], suggest,
     [((["mobile", "mouse", "moneypot", "monitor", "mousepad"], "mouse"), [["mobile", "moneypot", "monitor"], ["mobile", "moneypot", "monitor"], ["mouse", "mousepad"], ["mouse", "mousepad"], ["mouse", "mousepad"]]), ((["havana"], "havana"), [["havana"]] * 6)],
     lambda: (list({word(1, 4, 'ab') for _ in range(ri(1, 9))}), word(1, 4, 'ab')), lambda p, s: [sorted(x for x in p if x.startswith(s[:i]))[:3] for i in range(1, len(s) + 1)])

def replace_words(roots, sent, shortest=True):
    T = {}
    for w in roots:
        node = T
        for c in w: node = node.setdefault(c, {})
        node['#'] = True
    def one(w):
        node = T; hit = w
        for i, c in enumerate(w):
            if c not in node: break
            node = node[c]
            if '#' in node:
                hit = w[:i + 1]
                if shortest: break
        return hit
    return ' '.join(map(one, sent.split()))
case('單字替換', ['第一次碰到「字根結尾」的記號就停', '走到一半沒路了，就保留原本的單字', 'cattle 走到 t 就停，換成 cat'], replace_words,
     [((["cat", "bat", "rat"], "the cattle was rattled by the battery"), "the cat was rat by the bat"), ((["a", "b", "c"], "aadsfasf absbs bbab cadsfafs"), "a a b c")],
     lambda: ([word(1, 4, 'ab') for _ in range(ri(1, 4))], ' '.join(word(1, 6, 'ab') for _ in range(ri(1, 5)))),
     lambda d, s: ' '.join(min([r for r in d if w.startswith(r)] + [w], key=len) for w in s.split()), [(lambda d, s: replace_words(d, s, False), '沒有停在第一個字根（換成最長的）')])

# ---- 堆積 ----
def kth_large(a, k):
    h = []
    for x in a:
        heapq.heappush(h, x)
        if len(h) > k: heapq.heappop(h)
    return h[0]
def g_kl(): a = arr(1, 9, -9, 9); return a, ri(1, len(a))
case('陣列中的第 K 個最大元素', ['大小為 k 的最小堆積，堆頂就是第 k 大'], kth_large, [(([3, 2, 1, 5, 6, 4], 2), 5), (([3, 2, 3, 1, 2, 4, 5, 5, 6], 4), 4)], g_kl, lambda a, k: sorted(a)[-k])

def medians(a):
    small, big, out = [], [], []   # small 存負數當最大堆積
    for x in a:
        heapq.heappush(big, -heapq.heappushpop(small, -x))
        if len(big) > len(small): heapq.heappush(small, -heapq.heappop(big))
        out.append(-small[0] if len(small) > len(big) else (big[0] - small[0]) / 2)
    return out
def b_med(a):
    out = []
    for i in range(1, len(a) + 1): s = sorted(a[:i]); out.append((s[(i - 1) // 2] + s[i // 2]) / 2)
    return out
case('資料流的中位數', ['一個最大堆積放較小的一半、一個最小堆積放較大的一半', '中位數就在兩個堆頂'], medians, [(([1, 2, 3],), [1, 1.5, 2])], lambda: (arr(1, 10, -9, 9),), b_med)

def top_k(a, k):
    h = []
    for x, c in Counter(a).items():
        heapq.heappush(h, (c, x))
        if len(h) > k: heapq.heappop(h)
    return [x for _, x in h]
def g_topk():   # 題目保證答案唯一：每個數的出現次數都不同
    cs = R.sample(range(1, 7), ri(1, 4)); a = [v for v, c in zip(R.sample(range(-9, 9), len(cs)), cs) for _ in range(c)]; R.shuffle(a); return a, ri(1, len(cs))
case('前 K 個高頻元素', ['先用雜湊表算次數', '大小為 k 的最小堆積'], top_k, [(([1, 1, 1, 2, 2, 3], 2), [1, 2]), (([1], 1), [1])], g_topk, lambda a, k: sorted(set(a), key=a.count)[-k:], norm=sorted)

# ---- 回溯 ----
def subsets(a):
    out, cur = [], []
    def go(i):
        if i == len(a): out.append(cur[:]); return
        go(i + 1); cur.append(a[i]); go(i + 1); cur.pop()
    go(0); return out
case('子集', ['每個數字都「選或不選」', '再撤銷選擇'], subsets, [(([1, 2, 3],), [[], [1], [2], [1, 2], [3], [1, 3], [2, 3], [1, 2, 3]]), (([0],), [[], [0]])], lambda: (R.sample(range(9), ri(1, 5)),), lambda a: [list(c) for k in range(len(a) + 1) for c in itertools.combinations(a, k)], norm=sort2)

def permute(a):
    out, cur, used = [], [], [False] * len(a)
    def go():
        if len(cur) == len(a): out.append(cur[:]); return
        for i, x in enumerate(a):
            if not used[i]: used[i] = True; cur.append(x); go(); cur.pop(); used[i] = False
    go(); return out
case('全排列', ['每一格從還沒用過的數字裡挑一個', '撤銷、回頭試下一個'], permute, [(([1, 2, 3],), [[1, 2, 3], [1, 3, 2], [2, 1, 3], [2, 3, 1], [3, 1, 2], [3, 2, 1]]), (([0, 1],), [[0, 1], [1, 0]])], lambda: (R.sample(range(9), ri(1, 4)),), lambda a: [list(p) for p in itertools.permutations(a)], norm=sorted)

def queens(n):
    out, cur = [], []   # cur[r] = 第 r 列的皇后放在哪一欄
    def go():
        if len(cur) == n: out.append(cur[:]); return
        for c in range(n):
            if all(c != x and abs(c - x) != len(cur) - r for r, x in enumerate(cur)): cur.append(c); go(); cur.pop()
    go(); return out
case('N 皇后', ['一列一列放皇后', '會互相攻擊就不往下走（剪枝）'], queens, [((4,), [[1, 3, 0, 2], [2, 0, 3, 1]]), ((1,), [[0]])], lambda: (ri(1, 6),),
     lambda n: [list(p) for p in itertools.permutations(range(n)) if len({r + c for r, c in enumerate(p)}) == len({r - c for r, c in enumerate(p)}) == n], norm=sorted)

# ---- 圖論 ----
D4 = ((0, 1), (1, 0), (0, -1), (-1, 0))
def near(g, r, c): return [(r + a, c + b) for a, b in D4 if 0 <= r + a < len(g) and 0 <= c + b < len(g[0])]
def grid(m, n, vals): w = ri(1, n); return [[R.choice(vals) for _ in range(w)] for _ in range(ri(1, m))]
def islands(g):
    cnt = 0
    def dfs(r, c):
        g[r][c] = '0'
        for a, b in near(g, r, c):
            if g[a][b] == '1': dfs(a, b)
    for r in range(len(g)):
        for c in range(len(g[0])):
            if g[r][c] == '1': dfs(r, c); cnt += 1
    return cnt
def b_comps(nodes, linked):   # 一直合併有相連的組，直到不能再合併
    gs = [{x} for x in nodes]
    while True:
        for a, b in itertools.combinations(gs, 2):
            if any(linked(x, y) for x in a for y in b): gs.remove(a); gs.remove(b); gs.append(a | b); break
        else: return gs
def b_islands(g):
    cells = [(r, c) for r in range(len(g)) for c in range(len(g[0])) if g[r][c] == '1']
    return len(b_comps(cells, lambda x, y: abs(x[0] - y[0]) + abs(x[1] - y[1]) == 1))
case('島嶼數量', ['遇到還沒走過的陸地', '把整座島都標記起來，島數加一'], islands, [(([list('11110'), list('11010'), list('11000'), list('00000')],), 1), (([list('11000'), list('11000'), list('00100'), list('00011')],), 3)], lambda: (grid(4, 4, '01'),), b_islands)

def can_finish(n, pre):
    nxt = defaultdict(list); deg = [0] * n
    for a, b in pre: nxt[b].append(a); deg[a] += 1
    q = deque(i for i in range(n) if not deg[i]); done = 0
    while q:
        x = q.popleft(); done += 1
        for y in nxt[x]:
            deg[y] -= 1
            if not deg[y]: q.append(y)
    return done == n
def g_course(): n = ri(1, 5); return n, [[ri(0, n - 1), ri(0, n - 1)] for _ in range(ri(0, 5))]
case('課程表', ['先修課 → 後面的課', '用拓撲排序'], can_finish, [((2, [[1, 0]]), True), ((2, [[1, 0], [0, 1]]), False)], g_course, lambda n, pre: any(all(p.index(b) < p.index(a) for a, b in pre) for p in itertools.permutations(range(n))))

def rotting(g):
    q = deque((r, c) for r in range(len(g)) for c in range(len(g[0])) if g[r][c] == 2); t = 0
    fresh = sum(row.count(1) for row in g)
    while q and fresh:
        t += 1
        for _ in range(len(q)):
            for a, b in near(g, *q.popleft()):
                if g[a][b] == 1: g[a][b] = 2; fresh -= 1; q.append((a, b))
    return -1 if fresh else t
def b_rot(g):
    t = 0
    while any(1 in row for row in g):
        new = [[2 if v == 1 and any(g[a][b] == 2 for a, b in near(g, r, c)) else v for c, v in enumerate(row)] for r, row in enumerate(g)]
        if new == g: return -1
        g = new; t += 1
    return t
case('腐爛的橘子', ['所有爛橘子同時放進佇列做 BFS', '往外擴一層就是過了一分鐘'], rotting, [(([[2, 1, 1], [1, 1, 0], [0, 1, 1]],), 4), (([[2, 1, 1], [0, 1, 1], [1, 0, 1]],), -1), (([[0, 2]],), 0)], lambda: (grid(4, 4, [0, 1, 1, 1, 2]),), b_rot)

# ---- 最短路徑 ----
def net_delay(times, n, k):
    g = defaultdict(list); dist = {}; h = [(0, k)]
    for u, v, w in times: g[u].append((v, w))
    while h:
        d, u = heapq.heappop(h)
        if u in dist: continue
        dist[u] = d
        for v, w in g[u]: heapq.heappush(h, (d + w, v))
    return max(dist.values()) if len(dist) == n else -1
def b_net(times, n, k):
    d = [0 if i + 1 == k else INF for i in range(n)]
    for _ in range(n):
        for u, v, w in times: d[v - 1] = min(d[v - 1], d[u - 1] + w)
    return max(d) if max(d) < INF else -1
def g_net():
    n = ri(1, 5); es = [(u, v) for u in range(1, n + 1) for v in range(1, n + 1) if u != v]
    return [[u, v, ri(1, 9)] for u, v in R.sample(es, ri(len(es) // 3, len(es)))], n, ri(1, n)
case('網路延遲時間', ['用 Dijkstra 求起點到每台電腦的最短時間', '答案是其中最大的那個'], net_delay, [(([[2, 1, 1], [2, 3, 1], [3, 4, 1]], 4, 2), 2), (([[1, 2, 1]], 2, 1), 1), (([[1, 2, 1]], 2, 2), -1)], g_net, b_net)

def effort(g):
    end = (len(g) - 1, len(g[0]) - 1); h = [(0, 0, 0)]; seen = set()
    while h:
        e, r, c = heapq.heappop(h)
        if (r, c) == end: return e
        if (r, c) in seen: continue
        seen.add((r, c))
        for a, b in near(g, r, c): heapq.heappush(h, (max(e, abs(g[a][b] - g[r][c])), a, b))
def b_effort(g):   # 花費上限從 0 開始試，走得到終點就是答案
    for lim in itertools.count():
        seen = {(0, 0)}; todo = [(0, 0)]
        while todo:
            r, c = todo.pop()
            for a, b in near(g, r, c):
                if (a, b) not in seen and abs(g[a][b] - g[r][c]) <= lim: seen.add((a, b)); todo.append((a, b))
        if (len(g) - 1, len(g[0]) - 1) in seen: return lim
case('最小體力消耗路徑', ['max(目前花費, 高度差)', '第一次拿出終點就是答案'], effort, [(([[1, 2, 2], [3, 8, 2], [5, 3, 5]],), 2), (([[1, 2, 3], [3, 8, 4], [5, 3, 5]],), 1), (([[1, 2, 1, 1, 1], [1, 2, 1, 2, 1], [1, 2, 1, 2, 1], [1, 2, 1, 2, 1], [1, 1, 1, 2, 1]],), 0)], lambda: (grid(4, 4, range(1, 10)),), b_effort)

def max_prob(n, edges, p, s, e):
    g = defaultdict(list)
    for (a, b), w in zip(edges, p): g[a].append((b, w)); g[b].append((a, w))
    h = [(-1.0, s)]; seen = set()
    while h:
        q, u = heapq.heappop(h)
        if u == e: return -q
        if u in seen: continue
        seen.add(u)
        for v, w in g[u]:
            if v not in seen: heapq.heappush(h, (q * w, v))
    return 0.0
def fewest_prob(n, edges, p, s, e):   # 先求最少幾條邊，再取這種路裡機率最高的
    w = {}
    for (a, b), x in zip(edges, p): w[a, b] = w[b, a] = x
    cur = {s: 1.0}; seen = {s}
    while cur:
        if e in cur: return cur[e]
        nxt = {}
        for (a, b), x in w.items():
            if a in cur and b not in seen: nxt[b] = max(nxt.get(b, 0), cur[a] * x)
        seen |= set(nxt); cur = nxt
    return 0.0
def b_prob(n, edges, p, s, e):   # 列出所有不重複經過節點的路
    w = {}
    for (a, b), x in zip(edges, p): w[a, b] = w[b, a] = x
    mid = [x for x in range(n) if x not in (s, e)]; best = 0.0
    for k in range(len(mid) + 1):
        for m in itertools.permutations(mid, k):
            path = [s, *m, e]; q = 1.0
            for a, b in zip(path, path[1:]): q *= w.get((a, b), 0)
            best = max(best, q)
    return best
def g_prob():
    n = ri(2, 5); es = [list(c) for c in itertools.combinations(range(n), 2) if ri(0, 2)]
    s, e = R.sample(range(n), 2); return n, es, [ri(0, 10) / 10 for _ in es], s, e
case('機率最大的路徑', ['目前機率「最大」的節點', '目前機率 × 這條邊的機率', '第一次拿出終點就是答案', '直達是 0.2，繞一站是 0.5 × 0.5 = 0.25'], max_prob,
     [((3, [[0, 1], [1, 2], [0, 2]], [0.5, 0.5, 0.2], 0, 2), 0.25), ((3, [[0, 1], [1, 2], [0, 2]], [0.5, 0.5, 0.3], 0, 2), 0.3), ((3, [[0, 1]], [0.5], 0, 2), 0.0)], g_prob, b_prob, [(fewest_prob, '只看邊最少的路')], norm=lambda x: round(x, 9))

# ---- 併查集 ----
class DSU:
    def __init__(s, xs): s.p = {x: x for x in xs}
    def find(s, x):
        while s.p[x] != x: s.p[x] = s.p[s.p[x]]; x = s.p[x]
        return x
    def union(s, a, b):
        a, b = s.find(a), s.find(b); s.p[b] = a; return a != b
def provinces(m):
    n = len(m); d = DSU(range(n)); groups = n
    for i in range(n):
        for j in range(i):
            if m[i][j] and d.union(i, j): groups -= 1
    return groups
def g_prov():
    n = ri(1, 6); m = [[int(i == j) for j in range(n)] for i in range(n)]
    for i, j in itertools.combinations(range(n), 2): m[i][j] = m[j][i] = int(ri(0, 3) == 0)
    return (m,)
case('省份數量', ['每一對相連的城市就合併', '（原本不同組）組數就減 1'], provinces, [(([[1, 1, 0], [1, 1, 0], [0, 0, 1]],), 2), (([[1, 0, 0], [0, 1, 0], [0, 0, 1]],), 3)], g_prov, lambda m: len(b_comps(range(len(m)), lambda x, y: m[x][y])))

def redundant(es):
    d = DSU(range(1, len(es) + 1))
    for a, b in es:
        if not d.union(a, b): return [a, b]
def b_redundant(es):   # 題目：有多個答案時回傳最後面的那條
    for i in range(len(es) - 1, -1, -1):
        rest = [set(e) for j, e in enumerate(es) if j != i]
        if len(b_comps(range(1, len(es) + 1), lambda x, y: {x, y} in rest)) == 1: return es[i]
def g_redundant():
    n = ri(3, 7); es = [[ri(1, i - 1), i] for i in range(2, n + 1)]
    es.append(R.choice([[a, b] for a, b in itertools.combinations(range(1, n + 1), 2) if [a, b] not in es])); R.shuffle(es); return (es,)
case('冗餘連接', ['兩端早就在同一組的邊，加上它就會形成環'], redundant, [(([[1, 2], [1, 3], [2, 3]],), [2, 3]), (([[1, 2], [2, 3], [3, 4], [1, 4], [1, 5]],), [1, 4])], g_redundant, b_redundant)

def equations(eqs):
    d = DSU('abcdefghijklmnopqrstuvwxyz')
    for e in eqs:
        if e[1] == '=': d.union(e[0], e[3])
    return all(d.find(e[0]) != d.find(e[3]) for e in eqs if e[1] == '!')
def eq_in_order(eqs):
    d = DSU('abcdefghijklmnopqrstuvwxyz')
    for e in eqs:
        if e[1] == '=': d.union(e[0], e[3])
        elif d.find(e[0]) == d.find(e[3]): return False
    return True
def b_equations(eqs):   # 每個變數的值全部試過
    vs = sorted({c for e in eqs for c in (e[0], e[3])})
    return any(all((v[e[0]] == v[e[3]]) == (e[1] == '=') for e in eqs) for p in itertools.product(range(len(vs)), repeat=len(vs)) for v in [dict(zip(vs, p))])
case('等式方程的可滿足性', ['先把所有 == 的兩邊合併成同一組，再檢查每個 !=', '例如 a!=c、a==b、b==c'], equations,
     [((["a==b", "b!=a"],), False), ((["b==a", "a==b"],), True), ((["a==b", "b==c", "a==c"],), True), ((["a==b", "b!=c", "c==a"],), False), ((["c==c", "b==d", "x!=z"],), True), ((["a!=c", "a==b", "b==c"],), False)],
     lambda: ([R.choice('abcd') + R.choice(['==', '==', '!=']) + R.choice('abcd') for _ in range(ri(1, 5))],), b_equations, [(eq_in_order, '照順序邊合併邊檢查，沒有先處理完 ==')])

# ---- 區間 ----
def merge_iv(iv):
    out = []
    for s, e in sorted(iv):
        if out and s <= out[-1][1]: out[-1][1] = max(out[-1][1], e)
        else: out.append([s, e])
    return out
def b_merge(iv):
    iv = [x[:] for x in iv]
    while True:
        for a, b in itertools.combinations(iv, 2):
            if a[0] <= b[1] and b[0] <= a[1]: iv.remove(a); iv.remove(b); iv.append([min(a[0], b[0]), max(a[1], b[1])]); break
        else: return sorted(iv)
case('合併區間', ['先依起點排序', '重疊就把結尾延長'], merge_iv, [(([[1, 3], [2, 6], [8, 10], [15, 18]],), [[1, 6], [8, 10], [15, 18]]), (([[1, 4], [4, 5]],), [[1, 5]])], lambda: (intervals(6, 15, 5),), b_merge)

def erase_iv(iv):
    end = -INF; keep = 0
    for s, e in sorted(iv, key=lambda x: x[1]):
        if s >= end: end = e; keep += 1
    return len(iv) - keep
def b_erase(iv): return next(len(iv) - k for k in range(len(iv), -1, -1) if any(all(a[1] <= b[0] or b[1] <= a[0] for a, b in itertools.combinations(c, 2)) for c in itertools.combinations(iv, k)))
case('無重疊區間', ['依結尾排序，每次留下結尾最早的區間'], erase_iv, [(([[1, 2], [2, 3], [3, 4], [1, 3]],), 1), (([[1, 2], [1, 2], [1, 2]],), 2), (([[1, 2], [2, 3]],), 0)], lambda: (intervals(6, 10, 5),), b_erase)

def arrows(iv):
    x = -INF; n = 0
    for s, e in sorted(iv, key=lambda p: p[1]):
        if s > x: x = e; n += 1
    return n
def b_arrows(iv):
    ends = sorted({e for _, e in iv})
    return next(k for k in range(1, len(iv) + 1) if any(all(any(s <= x <= e for x in c) for s, e in iv) for c in itertools.combinations(ends, min(k, len(ends)))))
case('用最少數量的箭引爆氣球', ['依結尾排序', '起點「大於」上一箭位置的氣球才補一箭', '[1,6]、[2,8]、[7,12]、[10,16]：射在 6 和 12，共 2 箭'], arrows, [(([[10, 16], [2, 8], [1, 6], [7, 12]],), 2), (([[1, 2], [3, 4], [5, 6], [7, 8]],), 4), (([[1, 2], [2, 3], [3, 4], [4, 5]],), 2)], lambda: (intervals(6, 12, 5),), b_arrows)

# ---- 貪心 ----
def jump(a):
    far = 0
    for i, x in enumerate(a):
        if i > far: return False
        far = max(far, i + x)
    return True
def b_jump(a):
    ok = {0}
    for i in range(len(a)):
        if i in ok: ok |= set(range(i, i + a[i] + 1))
    return len(a) - 1 in ok
case('跳躍遊戲', ['「目前最遠能到哪」', '走到的位置超過最遠距離，就代表到不了'], jump, [(([2, 3, 1, 1, 4],), True), (([3, 2, 1, 0, 4],), False)], lambda: (arr(1, 8, 0, 3),), b_jump)

def b_stock2(p):
    def go(i, hold): return 0 if i == len(p) else max(go(i + 1, hold), p[i] + go(i + 1, 0) if hold else go(i + 1, 1) - p[i])
    return go(0, 0)
case('買賣股票的最佳時機 II', ['只要明天比今天貴，就把這段價差賺起來', '共 7'], lambda p: sum(max(b - a, 0) for a, b in zip(p, p[1:])), [(([7, 1, 5, 3, 6, 4],), 7), (([1, 2, 3, 4, 5],), 4), (([7, 6, 4, 3, 1],), 0)], lambda: (arr(1, 8, 0, 9),), b_stock2)

def gas(g, c, check=True):
    start = tank = 0
    for i in range(len(g)):
        tank += g[i] - c[i]
        if tank < 0: start = i + 1; tank = 0
    return -1 if check and sum(g) < sum(c) else start
def gas_all(g, c):
    n = len(g); return [s for s in range(n) if all(sum(g[(s + j) % n] - c[(s + j) % n] for j in range(k + 1)) >= 0 for k in range(n))]
def g_gas():   # 題目保證有解時答案唯一
    while True:
        n = ri(1, 6); a = [ri(0, 6) for _ in range(n)], [ri(0, 6) for _ in range(n)]
        if len(gas_all(*a)) <= 1: return a
case('加油站', ['油量一變成負的', '直接從下一站重新當起點', '總加油量比總耗油量少'], gas, [(([1, 2, 3, 4, 5], [3, 4, 5, 1, 2]), 3), (([2, 3, 4], [3, 4, 3]), -1)], g_gas, lambda g, c: (gas_all(g, c) or [-1])[0], [(lambda g, c: gas(g, c, False), '沒有檢查總油量夠不夠')])

# ---- 一維 DP ----
def climb(n):
    dp = [1, 1]
    for i in range(2, n + 1): dp.append(dp[i - 1] + dp[i - 2])
    return dp[n]
case('爬樓梯', ['dp[i] = dp[i−1] + dp[i−2]'], climb, [((2,), 2), ((3,), 3)], lambda: (ri(1, 10),), lambda n: sum(sum(p) == n for k in range(n + 1) for p in itertools.product((1, 2), repeat=k)))

def coin(cs, amt):
    dp = [0] + [INF] * amt
    for x in range(1, amt + 1): dp[x] = min([dp[x - c] + 1 for c in cs if c <= x] + [INF])
    return dp[amt] if dp[amt] < INF else -1
def b_coin(cs, amt): return next((k for k in range(amt + 1) if any(sum(c) == amt for c in itertools.combinations_with_replacement(cs, k))), -1)
case('零錢兌換', ['dp[x] = 湊出金額 x 的最少枚數', 'dp[x−c] + 1'], coin, [(([1, 2, 5], 11), 3), (([2], 3), -1), (([1], 0), 0)], lambda: (R.sample(range(1, 8), ri(1, 3)), ri(0, 10)), b_coin)

def rob(a):
    dp = [0, 0]
    for x in a: dp.append(max(dp[-1], dp[-2] + x))
    return dp[-1]
def b_rob(a): return max(sum(x for i, x in enumerate(a) if m >> i & 1) for m in range(1 << len(a)) if not m & m >> 1)
case('打家劫舍', ['dp[i] = max(dp[i−1], dp[i−2] + 這間的錢)'], rob, [(([1, 2, 3, 1],), 4), (([2, 7, 9, 3, 1],), 12)], lambda: (arr(1, 8, 0, 9),), b_rob)

# ---- 二維 DP ----
def lcs(a, b):
    dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i, x in enumerate(a, 1):
        for j, y in enumerate(b, 1): dp[i][j] = dp[i - 1][j - 1] + 1 if x == y else max(dp[i - 1][j], dp[i][j - 1])
    return dp[-1][-1]
def subseqs(s): return {''.join(c) for k in range(len(s) + 1) for c in itertools.combinations(s, k)}
case('最長公共子序列', ['字元相同就是左上 +1，不同就取左邊或上面比較大的'], lcs, [(("abcde", "ace"), 3), (("abc", "abc"), 3), (("abc", "def"), 0)], lambda: (word(1, 7), word(1, 7)), lambda a, b: max(map(len, subseqs(a) & subseqs(b))))

def edit(a, b):
    dp = [[i + j if not i * j else 0 for j in range(len(b) + 1)] for i in range(len(a) + 1)]
    for i, x in enumerate(a, 1):
        for j, y in enumerate(b, 1): dp[i][j] = dp[i - 1][j - 1] if x == y else 1 + min(dp[i][j - 1], dp[i - 1][j], dp[i - 1][j - 1])
    return dp[-1][-1]
def b_edit(a, b):   # 從 a 開始，每一步試所有改法，看幾步走到 b
    now = {a}; n = 0; abc = sorted(set(a + b)); cap = max(len(a), len(b))
    while b not in now:
        now |= {s[:i] + c + s[i + k:] for s in now for i in range(len(s) + 1) for c in abc + [''] for k in (0, 1)}; now = {s for s in now if len(s) <= cap}; n += 1
    return n
case('編輯距離', ['前 i 個字元變成前 j 個字元的最少步數', '插入、刪除、替換三種情況取最小'], edit, [(("horse", "ros"), 3), (("intention", "execution"), 5)], lambda: (word(0, 4, 'ab'), word(0, 4, 'ab')), b_edit, bex=1)

def uniq(m, n):
    dp = [[1] * n for _ in range(m)]
    for i in range(1, m):
        for j in range(1, n): dp[i][j] = dp[i - 1][j] + dp[i][j - 1]
    return dp[-1][-1]
def b_uniq(m, n): return 1 if m == 1 and n == 1 else (b_uniq(m - 1, n) if m > 1 else 0) + (b_uniq(m, n - 1) if n > 1 else 0)
case('不同路徑', ['dp[i][j] = dp[i−1][j] + dp[i][j−1]'], uniq, [((3, 7), 28), ((3, 2), 3)], lambda: (ri(1, 6), ri(1, 6)), b_uniq)

# ---- 背包 DP ----
def can_split(a, rev=True):
    s = sum(a)
    if s % 2: return False
    dp = [True] + [False] * (s // 2)
    for x in a:
        for c in (range(s // 2, x - 1, -1) if rev else range(x, s // 2 + 1)): dp[c] = dp[c] or dp[c - x]
    return dp[-1]
def sums(a): return [sum(x for i, x in enumerate(a) if m >> i & 1) for m in range(1 << len(a))]
case('分割等和子集', ['「能不能湊出 c」，容量倒著跑', 'dp[總和 / 2]'], can_split, [(([1, 5, 11, 5],), True), (([1, 2, 3, 5],), False)], lambda: (arr(1, 7, 1, 9),), lambda a: any(2 * s == sum(a) for s in sums(a)), [(lambda a: can_split(a, False), '容量正著跑，同一個數被用很多次')])

def target_sum(a, t, check=True):
    s = sum(a)
    if check and ((s + t) % 2 or abs(t) > s): return 0
    cap = max((s + t) // 2, 0); dp = [1] + [0] * cap
    for x in a:
        for c in range(cap, x - 1, -1): dp[c] += dp[c - x]
    return dp[cap]
case('目標和', ['(總和 + target) / 2', '容量倒著跑', '不是整數'], target_sum, [(([1, 1, 1, 1, 1], 3), 5), (([1], 1), 1)], lambda: (arr(1, 6, 0, 4), ri(-10, 10)), lambda a, t: sum(sum(x * y for x, y in zip(a, g)) == t for g in itertools.product((1, -1), repeat=len(a))), [(lambda a, t: target_sum(a, t, False), '沒有檢查 (總和 + target) / 2 是不是整數')])

def last_stone(a):
    half = sum(a) // 2; dp = [0] * (half + 1)
    for x in a:
        for c in range(half, x - 1, -1): dp[c] = max(dp[c], dp[c - x] + x)
    return sum(a) - 2 * dp[half]
def stone_greedy(a):
    a = sorted(a)
    while len(a) > 1: x, y = a.pop(), a.pop(); a = sorted(a + ([x - y] if x > y else []))
    return a[0] if a else 0
def b_stone(a):   # 真的把每一種互撞順序都試過
    memo = {}
    def go(t):
        if len(t) < 2: return t[0] if t else 0
        if t not in memo: memo[t] = min(go(tuple(sorted([t[k] for k in range(len(t)) if k not in (i, j)] + ([abs(t[i] - t[j])] if t[i] != t[j] else [])))) for i, j in itertools.combinations(range(len(t)), 2))
        return memo[t]
    return go(tuple(sorted(a)))
case('最後一塊石頭的重量 II', ['分成兩堆，讓兩堆的總重差最小', '總和 − 2 × best', '23 − 22 = 1', '31、26、33、21、40 會剩 9，正解是 5'], last_stone, [(([2, 7, 4, 1, 8, 1],), 1), (([31, 26, 33, 21, 40],), 5)], lambda: (arr(1, 6, 1, 12),), b_stone, [(stone_greedy, '每次都撞最重的兩顆')])
assert stone_greedy([31, 26, 33, 21, 40]) == 9   # 說明寫「會剩 9」

# ---- 位元運算 ----
def single(a):
    x = 0
    for v in a: x ^= v
    return x
def g_single(): v = R.sample(range(-20, 20), ri(1, 5)); a = v + v[1:]; R.shuffle(a); return (a,)
case('只出現一次的數字', ['a ^ a = 0、a ^ 0 = a', '全部 XOR 起來'], single, [(([2, 2, 1],), 1), (([4, 1, 2, 1, 2],), 4)], g_single, lambda a: next(x for x in a if a.count(x) == 1))

def count_bits(n):
    dp = [0] * (n + 1)
    for i in range(1, n + 1): dp[i] = dp[i >> 1] + (i & 1)
    return dp
case('位元計數', ['(i >> 1) 的 1 的個數 + (i & 1)'], count_bits, [((2,), [0, 1, 1]), ((5,), [0, 1, 1, 2, 1, 2])], lambda: (ri(0, 200),), lambda n: [bin(i).count('1') for i in range(n + 1)])

def add_bits(a, b, trace=None):
    M = 0xffffffff; a &= M; b &= M   # 說明：Python 要自己限制在 32 位元
    while b:
        a, b = a ^ b, (a & b) << 1 & M
        if trace is not None: trace.append((a, b))
    return a if a < 1 << 31 else ~(a ^ M)
case('兩整數之和', ['a ^ b', '(a & b) << 1', '直到進位變成 0', '3 和 5：先得到 6 和進位 2，再得到 4 和進位 4，再得到 0 和進位 8，最後是 8'], add_bits, [((1, 2), 3), ((-2, 3), 1), ((3, 5), 8)], lambda: (ri(-1000, 1000), ri(-1000, 1000)), lambda a, b: a + b, [(lambda a, b: a ^ b, '只做 XOR、沒有處理進位')])
_t = []; add_bits(3, 5, _t); assert _t == [(6, 2), (4, 4), (0, 8), (8, 0)]   # 說明寫的每一步

# ---- 線段樹 ----
def seg_sum(a, ops):
    n = len(a); t = [0] * (4 * n); out = []
    def upd(o, l, r, i, v):
        if l == r: t[o] = v; return
        m = (l + r) // 2
        upd(2 * o, l, m, i, v) if i <= m else upd(2 * o + 1, m + 1, r, i, v)
        t[o] = t[2 * o] + t[2 * o + 1]
    def ask(o, l, r, x, y):
        if y < l or r < x: return 0
        if x <= l and r <= y: return t[o]
        m = (l + r) // 2; return ask(2 * o, l, m, x, y) + ask(2 * o + 1, m + 1, r, x, y)
    for i, v in enumerate(a): upd(1, 0, n - 1, i, v)
    for op, x, y in ops:
        if op == 'u': upd(1, 0, n - 1, x, y)
        else: out.append(ask(1, 0, n - 1, x, y))
    return out
def b_seg(a, ops):
    out = []
    for op, x, y in ops:
        if op == 'u': a[x] = y
        else: out.append(sum(a[x:y + 1]))
    return out
def g_seg(): a = arr(1, 9, -9, 9); return a, [('u', ri(0, len(a) - 1), ri(-9, 9)) if ri(0, 1) else ('q', *g_ranges(a)[0]) for _ in range(10)]
case('區域和檢索 - 陣列可修改', ['每個節點存一段的總和', '修改只走從根到葉子那一條路'], seg_sum, [(([1, 3, 5], [('q', 0, 2), ('u', 1, 2), ('q', 0, 2)]), [9, 8])], g_seg, b_seg)

def count_smaller(a):
    rank = {v: i for i, v in enumerate(sorted(set(a)), 1)}; t = [0] * (len(rank) + 1); out = []
    for x in reversed(a):
        i = rank[x] - 1; s = 0
        while i: s += t[i]; i -= i & -i
        out.append(s); i = rank[x]
        while i < len(t): t[i] += 1; i += i & -i
    return out[::-1]
case('計算右側小於當前元素的個數', ['從右往左掃', '先查「比它小的值總共出現幾次」，再把它自己加進去'], count_smaller, [(([5, 2, 6, 1],), [2, 1, 1, 0]), (([-1],), [0]), (([-1, -1],), [0, 0])], lambda: (arr(1, 10, -6, 6),), lambda a: [sum(y < x for y in a[i + 1:]) for i, x in enumerate(a)])

def lis2(a, k, lim=True):
    M = max(a); t = [0] * (4 * M)
    def ask(o, l, r, x, y):
        if y < l or r < x: return 0
        if x <= l and r <= y: return t[o]
        m = (l + r) // 2; return max(ask(2 * o, l, m, x, y), ask(2 * o + 1, m + 1, r, x, y))
    def upd(o, l, r, i, v):
        if l == r: t[o] = v; return
        m = (l + r) // 2
        upd(2 * o, l, m, i, v) if i <= m else upd(2 * o + 1, m + 1, r, i, v)
        t[o] = max(t[2 * o], t[2 * o + 1])
    for x in a: upd(1, 1, M, x, ask(1, 1, M, x - k if lim else 1, x - 1) + 1)
    return t[1]
case('最長遞增子序列 II', ['查 x − k 到 x − 1 這一段的最大值再加 1', '再更新回位置 x'], lis2,
     [(([4, 2, 1, 4, 3, 4, 5, 8, 15], 3), 5), (([7, 4, 5, 1, 8, 12, 4, 7], 5), 4), (([1, 5], 1), 1)], lambda: (arr(1, 9, 1, 12), ri(1, 5)),
     lambda a, k: max(len(c) for n in range(1, len(a) + 1) for c in itertools.combinations(a, n) if all(0 < y - x <= k for x, y in zip(c, c[1:]))), [(lambda a, k: lis2(a, k, False), '沒管相鄰兩個最多差 k')])

# ---- 字串匹配 ----
def lps(p):
    t = [0] * len(p); k = 0
    for i in range(1, len(p)):
        while k and p[i] != p[k]: k = t[k - 1]
        k += p[i] == p[k]; t[i] = k
    return t
def kmp(h, n):
    t = lps(n); k = 0
    for i, c in enumerate(h):
        while k and c != n[k]: k = t[k - 1]
        k += c == n[k]
        if k == len(n): return i - k + 1
    return -1
case('找出字串中第一個匹配項的下標', ['先算 needle 的 lps 表', 'haystack 的指針不回頭', '只讓 needle 退到 lps 記的位置'], kmp, [(("sadbutsad", "sad"), 0), (("leetcode", "leeto"), -1)], lambda: (word(1, 12, 'ab'), word(1, 4, 'ab')), lambda h, n: next((i for i in range(len(h)) if h[i:i + len(n)] == n), -1))

def repeated(s): L = lps(s)[-1]; return L > 0 and len(s) % (len(s) - L) == 0
case('重複的子字串', ['L > 0 而且長度 n 能被 n − L 整除'], repeated, [(("abab",), True), (("aba",), False), (("abcabcabcabc",), True)], lambda: (word(1, 4, 'ab') * ri(1, 3),), lambda s: any(len(s) % k == 0 and s[:k] * (len(s) // k) == s for k in range(1, len(s))))

case('最長快樂前綴', ['最後一格 L 就是「開頭 = 結尾」的最長長度', '答案是前 L 個字', '0、0、1、2、3、4'], lambda s: s[:lps(s)[-1]], [(("level",), "l"), (("ababab",), "abab")],
     lambda: (word(1, 10, 'ab'),), lambda s: next((s[:n] for n in range(len(s) - 1, 0, -1) if s.startswith(s[-n:])), ''))
assert lps('ababab') == [0, 0, 1, 2, 3, 4]   # 說明寫的 lps 表

# ---- 狀態壓縮 DP ----
def beautiful(n):
    dp = [1] + [0] * ((1 << n) - 1)
    for mask in range(1 << n):
        pos = bin(mask).count('1') + 1
        for x in range(1, n + 1):
            if not mask >> (x - 1) & 1 and (x % pos == 0 or pos % x == 0): dp[mask | 1 << (x - 1)] += dp[mask]
    return dp[-1]
case('優美的排列', ['dp[mask]', '每次把還沒用的數放到下一個位置'], beautiful, [((2,), 2), ((1,), 1)], lambda: (ri(1, 6),), lambda n: sum(all(x % i == 0 or i % x == 0 for i, x in enumerate(p, 1)) for p in itertools.permutations(range(1, n + 1))))

def min_xor(a, b):
    n = len(a); dp = [0] + [INF] * ((1 << n) - 1)
    for mask in range((1 << n) - 1):
        i = bin(mask).count('1')
        for j in range(n):
            if not mask >> j & 1: dp[mask | (1 << j)] = min(dp[mask | (1 << j)], dp[mask] + (a[i] ^ b[j]))
    return dp[-1]
def g_xor(): n = ri(1, 5); return [ri(0, 15) for _ in range(n)], [ri(0, 15) for _ in range(n)]
case('兩個陣列最小的異或值之和', ['nums1[popcount(mask)]', 'dp[mask | (1 << j)] 取最小'], min_xor, [(([1, 2], [2, 3]), 2), (([1, 0, 3], [5, 3, 4]), 8)], g_xor, lambda a, b: min(sum(x ^ y for x, y in zip(a, p)) for p in itertools.permutations(b)))

def k_subsets(a, k):
    if sum(a) % k: return False
    goal = sum(a) // k; dp = [0] + [-1] * ((1 << len(a)) - 1)   # dp[mask] = 目前這堆裝了多少；-1 = 走不到
    for mask in range(1 << len(a)):
        if dp[mask] < 0: continue
        for j, x in enumerate(a):
            if not mask >> j & 1 and dp[mask] + x <= goal: dp[mask | 1 << j] = (dp[mask] + x) % goal
    return dp[-1] == 0
def k_fill(a, k):   # 每次隨便湊滿一堆（第一個找到的組合）就拿走，不回頭
    if sum(a) % k: return False
    goal = sum(a) // k; a = list(a)
    while a:
        c = next((c for n in range(len(a), 0, -1) for c in itertools.combinations(a, n) if sum(c) == goal), None)
        if not c: return False
        for x in c: a.remove(x)
    return True
def b_k_subsets(a, k): return any(len({sum(x for x, g in zip(a, gs) if g == i) for i in range(k)}) == 1 for gs in itertools.product(range(k), repeat=len(a)))
def g_k_subsets():
    k = ri(1, 3); a = arr(k, 7, 1, 5)
    if ri(0, 1) and sum(a) % k: a[0] += k - sum(a) % k   # 一半的資料調成除得盡，才有機會是 true
    return a, k
case('劃分為 k 個相等的子集', ['總和不能被 k 整除就不行', '目前這堆放得下才放，剛好裝滿就換下一堆', '1、1、2、2、3、3 分 3 堆，先拿 1、1、2，剩下的 2、3、3 就分不開了'], k_subsets,
     [(([4, 3, 2, 3, 5, 2, 1], 4), True), (([1, 2, 3, 4], 3), False), (([1, 1, 2, 2, 3, 3], 3), True)], g_k_subsets, b_k_subsets, [(k_fill, '隨便先湊滿一堆就拿走')])
assert not k_fill([1, 1, 2, 2, 3, 3], 3) and not b_k_subsets([2, 3, 3], 2)   # 說明寫的反例


def main():
    src = (root/'src/web.html').read_text()
    rec = [json.loads(m.group(1)) for m in re.finditer(r'^(\[".*\])(,|\];)$', src[src.index('const REC=['):src.index('const PB=[')], re.M)]
    rec = {r[0]: r for r in rec if not r[1].startswith(('sql', 'xl'))}
    err = []
    for name in rec:
        if name not in CASES: err.append(f'{name}：演算法辨識模式題沒有解法檢查，請在 tools/check_rec_algo.py 補一筆 case(...)')
    for name in CASES:
        if name not in rec: err.append(f'{name}：CASES 裡有、REC 裡找不到（改名了？）')
    nwrong = 0
    for name, c in CASES.items():
        if name not in rec: continue
        for f in c['frag']:
            if f not in rec[name][3]: err.append(f'{name}：說明裡找不到「{f}」（說明改了就要重新確認解法，並更新 frag）')
        norm = c['norm']; run = lambda f, a: norm(f(*copy.deepcopy(a)))   # 解法可能會改到傳進去的陣列
        try:
            tests = [(a, norm(w)) for a, w in c['ex']]
            bad = [(a, run(c['brute'], a), w, '暴力解') for a, w in tests[:c['bex']] if run(c['brute'], a) != w]
            tests += [(a, run(c['brute'], a)) for a in (c['gen']() for _ in range(ROUNDS))]
            bad += [(a, g, w, '說明的做法') for a, w in tests for g in [run(c['fn'], a)] if g != w]
            if bad: a, g, w, who = bad[0]; err.append(f'{name}：{who}結果不對（{len(bad)} 組），例如輸入 {a} 得到 {g}、預期 {w}'); continue
            for f, why in c['wrong']:
                nwrong += 1
                if all(run(f, a) == w for a, w in tests): err.append(f'{name}：錯誤寫法（{why}）每一組都得到正確結果，看不出差別')
        except Exception as ex: err.append(f'{name}：執行失敗 {type(ex).__name__} {ex}'); continue
        if '-v' in sys.argv: print(f'✓ {name}：{len(c["ex"])} 組範例、{ROUNDS} 組隨機、{len(c["wrong"])} 個錯誤寫法')
    if err: print('❌ 演算法辨識模式解法檢查失敗：\n  ' + '\n  '.join(err)); sys.exit(1)
    print(f'演算法辨識模式 {len(CASES)} 題說明的做法都用 LeetCode 範例＋每題 {ROUNDS} 組隨機資料和暴力解比對過，{nwrong} 個錯誤寫法也確認真的會錯')

if __name__ == '__main__': main()
