#!/usr/bin/env python3
"""時間複雜度難度 3 題（給一段程式選複雜度）：實際計數確認正解。用法：python3 tools/check_cx.py [-v]

每題在 CASES 有一列：在題目程式碼的哪幾行前面插入計數（steps），用什麼輸入、跑哪些 n。
把題目程式碼原封不動放進測試外框（加上計數行），用 g++（ASan）／python3 實際執行，
量出每個 n 的步數，再看 steps / f(n) 在 f = n、n log n、n² 哪一個最接近常數：
  - 正解（選項第一個）對應的 f 必須最平（最大／最小 ≤ 1.2）
  - 其他兩種成長方式都必須明顯不平（> 1.3），題目才不會模稜兩可
之後新增時間複雜度難度 3 且有程式碼的題目，沒在 CASES 補一列會擋。"""
import json, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from runcode import run, make_pch
root = pathlib.Path(__file__).resolve().parent.parent
V = '-v' in sys.argv

MODEL = {'O(n)': ('n', lambda n: n), 'O(n log n)': ('n log n', lambda n: n * math.log2(n)), 'O(n²)': ('n²', lambda n: n * n)}

# (題目開頭, 語言): (插入計數的位置：[(那一行包含的字, 計數敘述)], 準備輸入, n 的清單)
LIN = [1000, 2000, 4000, 8000, 16000, 32000, 64000]
SQ = [250, 500, 1000, 2000]
CASES = {
    ('for 裡面還有 while', 'cpp'): ([('seen[s[r]]++', 'steps++;'), ('seen[s[l]]--', 'steps++;')],
        'string s; for (int i = 0; i < n; i++) s += char(\'a\' + rand() % 3);\nunordered_map<char, int> seen;', LIN),
    ('for 裡面還有 while', 'py'): ([('seen[s[r]] += 1', 'steps += 1'), ('seen[s[l]] -= 1', 'steps += 1')],
        's = "".join(random.choice("abc") for _ in range(n))\nseen = collections.defaultdict(int)', LIN),
    ('內層的 j 每次乘 2', 'cpp'): ([('cnt++', 'steps++;')], '', LIN),
    ('內層的 j 每次乘 2', 'py'): ([('cnt += 1', 'steps += 1')], '', LIN),
    # count／in 每次都把 seen 整個比過一遍（數字都不一樣時不會提早找到），比較次數就是 seen 的長度
    ('nums 的 n 個數都不一樣', 'cpp'): ([('if (!count(', 'steps += seen.size();')],
        'vector<int> nums(n); iota(nums.begin(), nums.end(), 0); shuffle(nums.begin(), nums.end(), mt19937(n));', SQ),
    ('nums 的 n 個數都不一樣', 'py'): ([('if x not in seen', 'steps += len(seen)')],
        'nums = list(range(n)); random.shuffle(nums)', SQ),
}

CPP = '''#include <bits/stdc++.h>
using namespace std;
long long steps = 0;
long long go(int n) {
    steps = 0;
%s
%s
    return steps;
}
int main() { srand(1); for (int n : {%s}) cout << n << ' ' << go(n) << '\\n'; }
'''
PY = '''import random, collections
random.seed(1)
steps = 0
def go(n):
    global steps
    steps = 0
%s
%s
    return steps
for n in [%s]:
    print(n, go(n))
'''

def instrument(code, marks):
    out, used = [], set()
    for ln in code.split('\n'):
        for k, (key, stmt) in enumerate(marks):
            if key in ln:
                out.append(ln[:len(ln) - len(ln.lstrip())] + stmt); used.add(k)
        out.append(ln)
    return '\n'.join(out), [m[0] for k, m in enumerate(marks) if k not in used]

ind = lambda s: '\n'.join('    ' + l for l in s.split('\n')) if s else ''
qs = json.loads((root/'questions.json').read_text())
todo = [q for q in qs if q[0] == 'cx' and q[3] and len(q) > 7 and q[7] == 3]
make_pch()
err, done = [], set()
for q in todo:
    tag = f'{q[6]}「{q[2][:24]}」'
    key = next((k for k in CASES if q[2].startswith(k[0]) and q[6] == k[1]), None)
    if not key: err.append(f'{tag}：tools/check_cx.py 的 CASES 沒有這題'); continue
    done.add(key)
    if q[4][0] not in MODEL: err.append(f'{tag}：正解 {q[4][0]} 不是 O(n)／O(n log n)／O(n²)，check_cx.py 量不出來'); continue
    marks, setup, ns = CASES[key]
    body, miss = instrument(q[3], marks)
    if miss: err.append(f'{tag}：程式碼裡找不到要插計數的那一行 {miss}'); continue
    src = (CPP if q[6] == 'cpp' else PY) % (ind(setup), ind(body), ', '.join(map(str, ns)))
    st, out = run(q[6], src)
    if st != 'ok': err.append(f'{tag}：執行失敗（{st}）{out}'); continue
    cnt = {int(a): int(b) for a, b in (l.split() for l in out.split('\n'))}
    spread = {}
    for name, (lab, f) in MODEL.items():
        r = [cnt[n] / f(n) for n in ns]
        spread[name] = max(r) / min(r)
    best = min(spread, key=spread.get)
    line = '、'.join(f'{n}:{cnt[n]}' for n in ns)
    if V: print(f'{tag}\n  步數 {line}\n  ' + '、'.join(f'steps/{MODEL[m][0]} 最大÷最小 {s:.2f}' for m, s in spread.items()))
    if best != q[4][0] or spread[q[4][0]] > 1.2:
        err.append(f'{tag}：正解寫 {q[4][0]}，但實際計數最接近 {best}（{line}）')
    for m, s in spread.items():
        if m != q[4][0] and s <= 1.3: err.append(f'{tag}：{m} 也幾乎一樣平（{s:.2f}），題目會模稜兩可')
for k in CASES:
    if k not in done: err.append(f'CASES 有 {k} 但題庫找不到這題（題目改名了？）')
if err: print('❌ 時間複雜度計數：\n  ' + '\n  '.join(err)); sys.exit(1)
print(f'時間複雜度難度 3：{len(todo)} 題實際計數，正解的成長方式都對（steps / f(n) 最大÷最小 ≤ 1.2，其他兩種 > 1.3）')
