#!/usr/bin/env python3
"""排程式碼題（ord）：把正確順序接起來，放進下面的測試外框實際編譯／執行，輸出要和預期一致。
新增其他單元的 ord 題時，要在 HARNESS 補上該單元＋語言的外框與預期輸出。
用法：python3 tools/check_ord.py"""
import json, pathlib, subprocess, sys, tempfile, textwrap
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from sqlrun import run_sql
root = pathlib.Path(__file__).resolve().parent.parent
CPP_HEAD = '#include <bits/stdc++.h>\nusing namespace std;\n'
# SQL 題用的範例資料（LeetCode 595. Big Countries 的 World 表）
WORLD = ("CREATE TABLE World (name TEXT, continent TEXT, area INT, population INT, gdp INT);\n"
         "INSERT INTO World VALUES ('Afghanistan', 'Asia', 652230, 25500100, 20343000000), ('Albania', 'Europe', 28748, 2831741, 12960000000),\n"
         "  ('Algeria', 'Africa', 2381741, 37100000, 188681000000), ('Andorra', 'Europe', 468, 78115, 3712000000), ('Angola', 'Africa', 1246700, 20609294, 100990000000);\n")
# NULL 關卡用的範例資料（LeetCode 584. 尋找用戶推薦人的 Customer 表）
CUSTOMER = ("CREATE TABLE Customer (id INT, name TEXT, referee_id INT);\n"
            "INSERT INTO Customer VALUES (1, 'Will', NULL), (2, 'Jane', NULL), (3, 'Alex', 2), (4, 'Bill', NULL), (5, 'Zack', 1), (6, 'Mark', 2);\n")
# 聚合函數關卡用的範例資料（LeetCode 1173. 即時食物配送 I 的 Delivery 表）
DELIVERY = ("CREATE TABLE Delivery (delivery_id INT, customer_id INT, order_date DATE, customer_pref_delivery_date DATE);\n"
            "INSERT INTO Delivery VALUES (1, 1, '2019-08-01', '2019-08-02'), (2, 5, '2019-08-02', '2019-08-02'), (3, 1, '2019-08-11', '2019-08-11'),\n"
            "  (4, 3, '2019-08-24', '2019-08-26'), (5, 4, '2019-08-21', '2019-08-22'), (6, 2, '2019-08-11', '2019-08-13');\n")
# 分組關卡用的範例資料（LeetCode 596. 超過 5 名學生的課的 Courses 表）
COURSES = ("CREATE TABLE Courses (student TEXT, class TEXT);\n"
           "INSERT INTO Courses VALUES ('A', 'Math'), ('B', 'English'), ('C', 'Math'), ('D', 'Biology'), ('E', 'Math'),\n"
           "  ('F', 'Computer'), ('G', 'Math'), ('H', 'Math'), ('I', 'Math'), ('A', 'English');\n")
# CASE WHEN 關卡用的範例資料（LeetCode 1873. 計算特殊獎金的 Employees 表）
EMPLOYEES = ("CREATE TABLE Employees (employee_id INT, name TEXT, salary INT);\n"
             "INSERT INTO Employees VALUES (2, 'Meir', 3000), (3, 'Michael', 3800), (7, 'Addilyn', 7400), (8, 'Juan', 6100), (9, 'Kannon', 7700);\n")
# JOIN 關卡用的範例資料（LeetCode 175. 組合兩個表的 Person／Address 表）
PERSON = ("CREATE TABLE Person (personId INT, lastName TEXT, firstName TEXT);\n"
          "CREATE TABLE Address (addressId INT, personId INT, city TEXT, state TEXT);\n"
          "INSERT INTO Person VALUES (1, 'Wang', 'Allen'), (2, 'Alice', 'Bob');\n"
          "INSERT INTO Address VALUES (1, 2, 'New York City', 'New York'), (2, 3, 'Leetcode', 'California');\n")
# 子查詢關卡用的範例資料（LeetCode 183. 從不訂購的客戶的 Customers／Orders 表）
CUST183 = ("CREATE TABLE Customers (id INT, name TEXT);\n"
           "CREATE TABLE Orders (id INT, customerId INT);\n"
           "INSERT INTO Customers VALUES (1, 'Joe'), (2, 'Henry'), (3, 'Sam'), (4, 'Max');\n"
           "INSERT INTO Orders VALUES (1, 3), (2, 1);\n")
# 視窗函數關卡用的範例資料（LeetCode 184. 部門工資最高的員工的 Employee／Department 表）
EMP184 = ("CREATE TABLE Employee (id INT, name TEXT, salary INT, departmentId INT);\n"
          "CREATE TABLE Department (id INT, name TEXT);\n"
          "INSERT INTO Employee VALUES (1, 'Joe', 70000, 1), (2, 'Jim', 90000, 1), (3, 'Henry', 80000, 2), (4, 'Sam', 60000, 2), (5, 'Max', 90000, 1);\n"
          "INSERT INTO Department VALUES (1, 'IT'), (2, 'Sales');\n")
# 日期與字串關卡用的範例資料（LeetCode 197. 上升的溫度的 Weather 表；日期用 MySQL 的寫法，DATEDIFF 由 sqlrun.py 照 MySQL 規則計算）
WEATHER = ("CREATE TABLE Weather (id INT, recordDate DATE, temperature INT);\n"
           "INSERT INTO Weather VALUES (1, '2015-01-01', 10), (2, '2015-01-02', 25), (3, '2015-01-03', 20), (4, '2015-01-04', 30);\n")
HARNESS = {
 ('sqlsel', 'sql'): (WORLD + '{code}\n', 'name\nAlgeria'),
 ('sqlord', 'sql'): (WORLD + '{code}\n', 'name\nAlgeria\nAfghanistan'),
 ('sqlnull', 'sql'): (CUSTOMER + '{code}\n', 'name\nWill\nJane\nBill\nZack'),
 ('sqlagg', 'sql'): (DELIVERY + '{code}\n', 'orders | customers\n5 | 4'),
 ('sqlgrp', 'sql'): (COURSES + '{code}\n', 'class\nMath'),
 ('sqlcase', 'sql'): (EMPLOYEES + '{code}\n', 'employee_id | bonus\n2 | 0\n3 | 0\n7 | 7400\n8 | 0\n9 | 7700'),
 ('sqljoin', 'sql'): (PERSON + '{code}\n', 'firstName | lastName | city | state\nAllen | Wang | NULL | NULL\nBob | Alice | New York City | New York'),
 ('sqlsub', 'sql'): (CUST183 + '{code}\n', 'Customers\nHenry\nMax'),
 ('sqlwin', 'sql'): (EMP184 + '{code}\n', 'Department | Employee | Salary\nIT | Jim | 90000\nIT | Max | 90000\nSales | Henry | 80000', '不比順序'),
 ('sqldate', 'sql'): (WEATHER + '{code}\n', 'id\n2\n4', '不比順序'),
 ('prefix', 'cpp'): (CPP_HEAD + 'long long f(vector<int>& nums, int l, int r) {\n{code}\n}\n'
                     'int main() { vector<int> a = {3, 1, 4, 1, 5}; cout << f(a, 1, 3) << " " << f(a, 0, 4) << " " << f(a, 2, 2) << endl; }\n', '6 14 4'),
 ('prefix', 'py'): ('def f(nums, l, r):\n{code4}\na = [3, 1, 4, 1, 5]\nprint(f(a, 1, 3), f(a, 0, 4), f(a, 2, 2))\n', '6 14 4'),
 ('mq', 'cpp'): (CPP_HEAD + 'vector<int> f(vector<int> nums, int k) {\nint n = nums.size();\ndeque<int> dq;\nvector<int> ans;\n{code}\nreturn ans;\n}\n'
                 'void p(vector<int> v) { for (int x : v) cout << x << " "; cout << "| "; }\n'
                 'int main() { p(f({1, 3, -1, -3, 5, 3, 6, 7}, 3)); p(f({9, 8, 7, 1, 2}, 2)); p(f({4, 2}, 1)); cout << endl; }\n', '3 3 5 5 6 7 | 9 8 7 2 | 4 2 |'),
 ('mq', 'py'): ('from collections import deque\ndef f(nums, k):\n{code4}\nprint(f([1, 3, -1, -3, 5, 3, 6, 7], 3), f([9, 8, 7, 1, 2], 2), f([4, 2], 1))\n', '[3, 3, 5, 5, 6, 7] [9, 8, 7, 2] [4, 2]'),
 ('bst', 'cpp'): (CPP_HEAD + 'struct TreeNode { int val; TreeNode *left, *right; TreeNode(int v) : val(v), left(nullptr), right(nullptr) {} };\n{code}\n'
                  'TreeNode* N(int v, TreeNode* l = nullptr, TreeNode* r = nullptr) { TreeNode* t = new TreeNode(v); t->left = l; t->right = r; return t; }\n'
                  'bool ok(TreeNode* t) { return valid(t, LONG_MIN, LONG_MAX); }\n'
                  'int main() { cout << ok(N(2, N(1), N(3))) << ok(N(5, N(4), N(6, N(3), N(7)))) << ok(N(5, N(6))) << ok(N(INT_MIN)) << ok(N(2, N(2))) << ok(nullptr) << endl; }\n', '100101'),
 ('bst', 'py'): ('class TreeNode:\n    def __init__(self, val):\n        self.val, self.left, self.right = val, None, None\n{code}\n'
                 'def ino(n):\n    return ino(n.left) + [n.val] + ino(n.right) if n else []\n'
                 'r = None\nfor x in [5, 3, 8, 1, 4]:\n    r = insert(r, x)\nprint(ino(r), r.val, r.left.right.val, insert(None, 7).val)\n', '[1, 3, 4, 5, 8] 5 4 7'),
 # 雙指針：[2, 7, 11, 15] 找 9 → 0 1；[1, 2, 3, 4, 6] 找 6 → 1 3（要先縮右邊再縮左邊）；[1, 2] 找 5 → 空的（先移指針再檢查「剛好」會回傳錯的位置）
 ('two', 'cpp'): (CPP_HEAD + 'vector<int> f(vector<int> nums, int target) {\n{code}\n}\n'
                  'void p(vector<int> v) { cout << "["; for (int x : v) cout << x << " "; cout << "] "; }\n'
                  'int main() { p(f({2, 7, 11, 15}, 9)); p(f({1, 2, 3, 4, 6}, 6)); p(f({1, 2}, 5)); cout << endl; }\n', '[0 1 ] [1 3 ] []'),
 ('two', 'py'): ('def f(nums, target):\n{code4}\nprint(f([2, 7, 11, 15], 9), f([1, 2, 3, 4, 6], 6), f([1, 2], 5))\n', '[0, 1] [1, 3] []'),
 # 滑動窗口：最長不重複子字串，"abba" 要靠 while 縮左邊；best 放在 while 前面會多算
 ('win', 'cpp'): (CPP_HEAD + 'int f(string s) {\n{code}\n}\n'
                  'int main() { cout << f("abcabcbb") << f("bbbbb") << f("pwwkew") << f("") << f("abba") << f("dvdf") << endl; }\n', '313023'),
 ('win', 'py'): ('from collections import defaultdict\ndef f(s):\n{code4}\nprint(f("abcabcbb"), f("bbbbb"), f("pwwkew"), f(""), f("abba"), f("dvdf"))\n', '3 1 3 0 2 3'),
 # 單調堆疊：每天要等幾天才會更暖；[5, 5, 4] 一樣溫度不算更暖
 ('stack', 'cpp'): (CPP_HEAD + 'vector<int> f(vector<int> t) {\n    int n = t.size();\n    vector<int> ans(n, 0);\n    stack<int> st;\n{code4}\n    return ans;\n}\n'
                    'void p(vector<int> v) { for (int x : v) cout << x << " "; cout << "| "; }\n'
                    'int main() { p(f({73, 74, 75, 71, 69, 72, 76, 73})); p(f({30, 60, 90})); p(f({5, 5, 4})); cout << endl; }\n', '1 1 4 2 1 1 0 0 | 1 1 0 | 0 0 0 |'),
 ('stack', 'py'): ('def f(t):\n    n = len(t)\n{code4}\nprint(f([73, 74, 75, 71, 69, 72, 76, 73]), f([30, 60, 90]), f([5, 5, 4]))\n', '[1, 1, 4, 2, 1, 1, 0, 0] [1, 1, 0] [0, 0, 0]'),
 # 二元樹最大深度：[3, 9, 20, null, null, 15, 7] → 3、只有根 → 1、空樹 → 0、往左歪的 4 層 → 4
 ('tree', 'cpp'): (CPP_HEAD + 'struct TreeNode { int val; TreeNode *left, *right; TreeNode(int v) : val(v), left(nullptr), right(nullptr) {} };\n{code}\n'
                   'TreeNode* N(int v, TreeNode* l = nullptr, TreeNode* r = nullptr) { TreeNode* t = new TreeNode(v); t->left = l; t->right = r; return t; }\n'
                   'int main() { cout << depth(N(3, N(9), N(20, N(15), N(7)))) << depth(N(1)) << depth(nullptr) << depth(N(1, N(2, N(3, N(4))))) << endl; }\n', '3104'),
 ('tree', 'py'): ('class TreeNode:\n    def __init__(self, val, left=None, right=None):\n        self.val, self.left, self.right = val, left, right\n{code}\n'
                  'N = TreeNode\nprint(depth(N(3, N(9), N(20, N(15), N(7)))), depth(N(1)), depth(None), depth(N(1, N(2, N(3, N(4))))))\n', '3 1 0 4'),
 # 一維 DP：爬樓梯 n = 1, 2, 3, 5, 10 → 1 2 3 8 89
 ('dp1', 'cpp'): (CPP_HEAD + 'int f(int n) {\n{code}\n}\n'
                  'int main() { cout << f(1) << " " << f(2) << " " << f(3) << " " << f(5) << " " << f(10) << endl; }\n', '1 2 3 8 89'),
 ('dp1', 'py'): ('def f(n):\n{code4}\nprint(f(1), f(2), f(3), f(5), f(10))\n', '1 2 3 8 89'),
 # 雜湊表：兩數之和；[3, 2, 4] 找 6 → 1 2（先登記自己再查會回傳 0 0）、[3, 3] 找 6 → 0 1、找不到 → 空的
 ('hash', 'cpp'): (CPP_HEAD + 'vector<int> f(vector<int> nums, int target) {\n{code}\n}\n'
                   'void p(vector<int> v) { cout << "["; for (int x : v) cout << x << " "; cout << "] "; }\n'
                   'int main() { p(f({2, 7, 11, 15}, 9)); p(f({3, 2, 4}, 6)); p(f({3, 3}, 6)); p(f({1, 2}, 7)); cout << endl; }\n', '[0 1 ] [1 2 ] [0 1 ] []'),
 ('hash', 'py'): ('def f(nums, target):\n{code4}\nprint(f([2, 7, 11, 15], 9), f([3, 2, 4], 6), f([3, 3], 6), f([1, 2], 7))\n', '[0, 1] [1, 2] [0, 1] []'),
 # 字典樹：C++ 排 insert（search 已寫好）、Python 排 search（insert 已寫好）；插入 apple、app 後查 app ap apple b appl
 ('trie', 'cpp'): (CPP_HEAD + 'struct Node {\n    Node* child[26] = {};\n    bool end = false;\n};\n{code}\n'
                   'bool search(Node* root, string w) { Node* node = root; for (char c : w) { node = node->child[c - \'a\']; if (!node) return false; } return node->end; }\n'
                   'int main() { Node* r = new Node(); insert(r, "apple"); insert(r, "app");\n'
                   '    for (string w : {"app", "ap", "apple", "b", "appl"}) cout << search(r, w); cout << endl; }\n', '10100'),
 ('trie', 'py'): ('root = {}\ndef insert(w):\n    node = root\n    for ch in w:\n        node = node.setdefault(ch, {})\n    node["$"] = True\n{code}\n'
                  'insert("apple")\ninsert("app")\nprint(*[search(w) for w in ["app", "ap", "apple", "b", "appl", ""]])\n', 'True False True False False False'),
 # 堆積：第 k 大；[3, 2, 1, 5, 6, 4] k=2 → 5、[3, 2, 3, 1, 2, 4, 5, 5, 6] k=4 → 4、[1] k=1 → 1
 ('heap', 'cpp'): (CPP_HEAD + 'int f(vector<int> nums, int k) {\n{code}\n}\n'
                   'int main() { cout << f({3, 2, 1, 5, 6, 4}, 2) << " " << f({3, 2, 3, 1, 2, 4, 5, 5, 6}, 4) << " " << f({1}, 1) << endl; }\n', '5 4 1'),
 ('heap', 'py'): ('import heapq\ndef f(nums, k):\n{code4}\nprint(f([3, 2, 1, 5, 6, 4], 2), f([3, 2, 3, 1, 2, 4, 5, 5, 6], 4), f([1], 1))\n', '5 4 1'),
 # 區間：合併重疊區間；碰到邊也算重疊、被包住的區間終點要取 max、沒排序的輸入
 ('iv', 'cpp'): (CPP_HEAD + 'vector<vector<int>> f(vector<vector<int>> iv) {\n{code}\nreturn res;\n}\n'
                 'void p(vector<vector<int>> v) { for (auto& x : v) cout << "[" << x[0] << "," << x[1] << "]"; cout << " "; }\n'
                 'int main() { p(f({{1, 3}, {2, 6}, {8, 10}, {15, 18}})); p(f({{1, 4}, {4, 5}})); p(f({{1, 4}, {2, 3}})); p(f({{4, 5}, {1, 2}})); cout << endl; }\n',
                 '[1,6][8,10][15,18] [1,5] [1,4] [1,2][4,5]'),
 ('iv', 'py'): ('def f(iv):\n{code4}\nprint(f([[1, 3], [2, 6], [8, 10], [15, 18]]), f([[1, 4], [4, 5]]), f([[1, 4], [2, 3]]), f([[4, 5], [1, 2]]))\n',
                '[[1, 6], [8, 10], [15, 18]] [[1, 5]] [[1, 4]] [[1, 2], [4, 5]]'),
 # 貪心：最大子陣列和；[5, 4, -1, 7, 8] 先更新 best 會得到 15、全負數要回傳 -1
 ('greedy', 'cpp'): (CPP_HEAD + 'int f(vector<int> nums) {\n{code}\n}\n'
                     'int main() { cout << f({-2, 1, -3, 4, -1, 2, 1, -5, 4}) << " " << f({1}) << " " << f({5, 4, -1, 7, 8}) << " " << f({-3, -1, -2}) << endl; }\n', '6 1 23 -1'),
 ('greedy', 'py'): ('def f(nums):\n{code4}\nprint(f([-2, 1, -3, 4, -1, 2, 1, -5, 4]), f([1]), f([5, 4, -1, 7, 8]), f([-3, -1, -2]))\n', '6 1 23 -1'),
 # 二維 DP：最長公共子序列
 ('dp2', 'cpp'): (CPP_HEAD + 'int f(string a, string b) {\n    int m = a.size(), n = b.size();\n{code4}\n}\n'
                  'int main() { cout << f("abcde", "ace") << f("abc", "def") << f("abc", "abc") << f("bl", "yby") << f("", "a") << endl; }\n', '30310'),
 ('dp2', 'py'): ('def f(a, b):\n    m, n = len(a), len(b)\n{code4}\nprint(f("abcde", "ace"), f("abc", "def"), f("abc", "abc"), f("bl", "yby"), f("", "a"))\n', '3 0 3 1 0'),
 # 位元運算：兩數二進位有幾位不一樣
 ('bit', 'cpp'): (CPP_HEAD + 'int f(int x, int y) {\n{code}\n}\n'
                  'int main() { cout << f(1, 4) << f(3, 1) << f(0, 0) << f(7, 0) << f(255, 0) << endl; }\n', '21038'),
 ('bit', 'py'): ('def f(x, y):\n{code4}\nprint(f(1, 4), f(3, 1), f(0, 0), f(7, 0), f(255, 0))\n', '2 1 0 3 8'),
 ('bs', 'cpp'): (CPP_HEAD + 'int f(vector<int>& nums, int target) {\n{code}\n}\n'
                 'int main() { vector<int> a = {1, 3, 3, 5}; cout << f(a, 3) << " " << f(a, 4) << " " << f(a, 9) << endl; }\n', '1 3 4'),
 ('bs', 'py'): ('def f(nums, target):\n{code4}\nprint(f([1, 3, 3, 5], 3), f([1, 3, 3, 5], 4), f([1, 3, 3, 5], 9))\n', '1 3 4'),
 ('ll', 'cpp'): (CPP_HEAD + 'struct ListNode { int val; ListNode* next; ListNode(int v) : val(v), next(nullptr) {} };\n'
                 'ListNode* rev(ListNode* head) {\n{code}\n}\n'
                 'int main() { ListNode* h = nullptr; for (int v = 4; v >= 1; v--) { ListNode* n = new ListNode(v); n->next = h; h = n; }\n'
                 '  for (ListNode* p = rev(h); p; p = p->next) cout << p->val << " "; cout << endl; }\n', '4 3 2 1'),
 ('ll', 'py'): ('class ListNode:\n    def __init__(self, v, nxt=None):\n        self.val, self.next = v, nxt\n'
                'def rev(head):\n{code4}\nh = ListNode(1, ListNode(2, ListNode(3, ListNode(4))))\np = rev(h)\nout = []\n'
                'while p:\n    out.append(p.val)\n    p = p.next\nprint(*out)\n', '4 3 2 1'),
 ('graph', 'cpp'): (CPP_HEAD + 'int main() { vector<vector<int>> adj = {{1, 2}, {0, 3}, {0}, {1}, {}}; int start = 0;\n'
                    '  vector<bool> seen(adj.size());\n{code}\n  for (bool s : seen) cout << s << " "; cout << endl; }\n', '1 1 1 1 0'),
 ('graph', 'py'): ('from collections import deque\ndef bfs(adj, start):\n{code4}\n    return seen\n'
                   'print(sorted(bfs({0: [1, 2], 1: [0, 3], 2: [0], 3: [1], 4: []}, 0)))\n', '[0, 1, 2, 3]'),
 ('bt', 'cpp'): (CPP_HEAD + 'vector<vector<int>> res;\nvector<int> path;\n{code}\n'
                 'int main() { vector<int> nums = {1, 2, 3}; bt(nums, 0); cout << res.size() << ":";\n'
                 '  for (auto& s : res) { cout << " ["; for (int x : s) cout << x; cout << "]"; } cout << endl; }\n',
                 '8: [] [1] [12] [123] [13] [2] [23] [3]'),
 ('bt', 'py'): ('nums = [1, 2, 3]\nres, path = [], []\n{code}\nbt(0)\nprint(len(res), res)\n',
                '8 [[], [1], [1, 2], [1, 2, 3], [1, 3], [2], [2, 3], [3]]'),
 # 併查集：合併 (0,1) (1,2) (3,4) (2,0)，最後一條形成環要回傳 false；C++ 是按大小合併，另外驗證 0 那組的人數
 ('uf', 'cpp'): (CPP_HEAD + 'vector<int> parent, sz;\nint find(int x) { if (parent[x] != x) parent[x] = find(parent[x]); return parent[x]; }\n{code}\n'
                 'int main() { int n = 5; parent.resize(n); iota(parent.begin(), parent.end(), 0); sz.assign(n, 1); int g = n;\n'
                 '  for (auto [a, b] : vector<pair<int, int>>{{0, 1}, {1, 2}, {3, 4}, {2, 0}}) { bool r = unite(a, b); cout << r; g -= r; }\n'
                 '  cout << " " << g << " " << sz[find(2)] << " " << (find(0) == find(2)) << (find(0) == find(3)) << endl; }\n', '1110 2 3 10'),
 ('uf', 'py'): ('parent = list(range(5))\ndef find(x):\n    if parent[x] != x:\n        parent[x] = find(parent[x])\n    return parent[x]\n{code}\n'
                'print([union(a, b) for a, b in [(0, 1), (1, 2), (3, 4), (2, 0)]], find(0) == find(2), find(0) == find(3))\n',
                '[True, True, True, False] True False'),
 # 最短路徑：有向圖 0→1(4) 0→2(1) 2→1(2) 1→3(1) 2→3(5)，從 0 出發，dist 要是 0 3 1 4（到 1 要繞 0→2→1、會有過期紀錄被跳過）
 ('dijk', 'cpp'): (CPP_HEAD + 'using P = pair<int, int>;\nint main() { vector<vector<P>> adj(4); int e[][3] = {{0,1,4},{0,2,1},{2,1,2},{1,3,1},{2,3,5}};\n'
                   '  for (auto& x : e) adj[x[0]].push_back({x[1], x[2]});\n  vector<int> dist(4, INT_MAX); priority_queue<P, vector<P>, greater<P>> pq;\n'
                   '  dist[0] = 0; pq.push({0, 0});\n{code}\n  for (int x : dist) cout << x << " "; cout << endl; }\n', '0 3 1 4'),
 ('dijk', 'py'): ('import heapq, math\nadj = [[] for _ in range(4)]\nfor u, v, w in [(0, 1, 4), (0, 2, 1), (2, 1, 2), (1, 3, 1), (2, 3, 5)]:\n    adj[u].append((v, w))\n'
                  'dist = [math.inf] * 4\ndist[0] = 0\npq = [(0, 0)]\n{code}\nprint(dist)\n', '[0, 3, 1, 4]'),
 # 背包 DP：0/1 背包，重量 1 3 4、價值 15 20 30、容量 4 → 35（容量正著跑會錯成 60）；兩樣 (3,5) 容量 4 → 5（下界寫錯會讀到負索引得 15）
 ('knap', 'cpp'): (CPP_HEAD + 'int knap(vector<int> w, vector<int> v, int W) {\n    int n = w.size();\n{code4}\n}\n'
                   'int main() { cout << knap({1, 3, 4}, {15, 20, 30}, 4) << " " << knap({3, 3}, {5, 5}, 4) << " " << knap({4}, {9}, 4) << endl; }\n', '35 5 9'),
 ('knap', 'py'): ('{code}\nprint(knapsack([1, 3, 4], [15, 20, 30], 4), knapsack([3, 3], [5, 5], 4), knapsack([4], [9], 4))\n', '35 5 9'),
 # 線段樹：[1, 3, 5, 7] 把 a[1] 改成 10 → 根 23、[0, 1] = 11、[1, 3] = 22；再把 a[3] 改成 0 → [2, 3] = 5（C++ 排 update 的函式本體、Python 排 build）
 ('seg', 'cpp'): (CPP_HEAD + 'vector<int> tr;\nvoid build(vector<int>& a, int node, int l, int r) {\n    if (l == r) { tr[node] = a[l]; return; }\n'
                  '    int m = (l + r) / 2; build(a, 2 * node, l, m); build(a, 2 * node + 1, m + 1, r); tr[node] = tr[2 * node] + tr[2 * node + 1];\n}\n'
                  'int query(int node, int l, int r, int ql, int qr) {\n    if (qr < l || r < ql) return 0;\n    if (ql <= l && r <= qr) return tr[node];\n'
                  '    int m = (l + r) / 2; return query(2 * node, l, m, ql, qr) + query(2 * node + 1, m + 1, r, ql, qr);\n}\n'
                  'void update(int node, int l, int r, int i, int val) {\n{code4}\n}\n'
                  'int main() { vector<int> a = {1, 3, 5, 7}; tr.assign(16, 0); build(a, 1, 0, 3); update(1, 0, 3, 1, 10);\n'
                  '    cout << tr[1] << " " << query(1, 0, 3, 0, 1) << " " << query(1, 0, 3, 1, 3) << " "; update(1, 0, 3, 3, 0); cout << query(1, 0, 3, 2, 3) << endl; }\n', '23 11 22 5'),
 ('seg', 'py'): ('tr = [0] * 16\n{code}\nbuild([1, 3, 5, 7], 1, 0, 3)\nprint(*tr[1:8], end=" | ")\ntr = [0] * 24\nbuild([2, 4, 6, 8, 10, 12], 1, 0, 5)\nprint(tr[1])\n', '16 4 12 1 3 5 7 | 42'),
 # 字串匹配：C++ 排 kmp 的比對本體（buildLps 已寫好）；Python 排 build_lps，再用三個字串確認表是對的
 ('kmp', 'cpp'): (CPP_HEAD + 'vector<int> buildLps(const string& p) {\n    int m = p.size();\n    vector<int> lps(m, 0);\n    int k = 0;\n'
                  '    for (int i = 1; i < m; i++) {\n        while (k > 0 && p[i] != p[k]) k = lps[k - 1];\n        if (p[i] == p[k]) k++;\n        lps[i] = k;\n    }\n    return lps;\n}\n'
                  'int kmp(const string& s, const string& p) {\n    int n = s.size(), m = p.size();\n{code4}\n}\n'
                  'int main() { cout << kmp("abababc", "ababc") << " " << kmp("leetcode", "leeto") << " " << kmp("aaaab", "aab") << " " << kmp("sadbutsad", "sad") << endl; }\n', '2 -1 2 0'),
 ('kmp', 'py'): ('{code}\nprint(*build_lps("ababc"), "|", *build_lps("aabaaab"), "|", *build_lps("aaab"))\n', '0 0 1 2 0 | 0 1 0 1 2 2 3 | 0 1 2 0'),
 # 狀態壓縮 DP：C++／Python 都排工作分配的主迴圈（n、full、dp 已寫好），三組成本表（第三組最佳解要用到 mask = 6 這種後面的狀態）
 ('bitdp', 'cpp'): (CPP_HEAD + 'int assign(vector<vector<int>>& c) {\n    int n = c.size(), full = 1 << n;\n    vector<int> dp(full, INT_MAX);\n    dp[0] = 0;\n{code4}\n}\n'
                    'int main() { vector<vector<int>> a = {{9, 2, 7}, {6, 4, 3}, {5, 8, 1}}, b = {{4, 1, 3, 9}, {2, 0, 5, 7}, {3, 2, 2, 1}, {8, 6, 4, 3}}, e = {{9, 9, 1}, {9, 1, 9}, {1, 9, 9}};\n'
                    '    cout << assign(a) << " " << assign(b) << " " << assign(e) << endl; }\n', '9 8 3'),
 ('bitdp', 'py'): ('def assign(c):\n    n = len(c)\n    dp = [float("inf")] * (1 << n)\n    dp[0] = 0\n{code4}\n'
                   'print(assign([[9, 2, 7], [6, 4, 3], [5, 8, 1]]), assign([[4, 1, 3, 9], [2, 0, 5, 7], [3, 2, 2, 1], [8, 6, 4, 3]]), assign([[9, 9, 1], [9, 1, 9], [1, 9, 9]]))\n', '9 8 3'),
}
qs = [q for q in json.loads((root/'questions.json').read_text()) if q[1] == 'ord']
err = []
with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d)
    for i, q in enumerate(qs):
        key = (q[0], q[6]); tag = f'{q[0]}/{q[6]} {q[2]}'
        if key not in HARNESS: err.append(f'{tag}: tools/check_ord.py 沒有這個單元＋語言的測試外框'); continue
        tpl, want, *opt = HARNESS[key]
        # 第三個欄位寫「不比順序」：題目沒有 ORDER BY（LeetCode 也不要求順序），只比欄名和每一列，不比列的先後
        anyorder = lambda t: t.split('\n')[:1] + sorted(t.split('\n')[1:]) if opt == ['不比順序'] else t
        code = '\n'.join(q[4])
        src = tpl.replace('{code4}', textwrap.indent(code, '    ')).replace('{code}', code)
        if q[6] == 'sql':
            try: got = run_sql(src)
            except Exception as ex: err.append(f'{tag}: SQL 執行失敗 {ex}'); continue
            if anyorder(got) != anyorder(want): err.append(f'{tag}: 執行結果 {got!r}，預期 {want!r}')
            else: print(f'✓ {tag} → {got!r}')
            continue
        if q[6] == 'cpp':
            (d/f'{i}.cpp').write_text(src)
            r = subprocess.run(['g++', '-std=c++17', '-o', str(d/f'{i}'), str(d/f'{i}.cpp')], capture_output=True, text=True)
            if r.returncode: err.append(f'{tag}: 編譯失敗\n{r.stderr[-800:]}'); continue
            r = subprocess.run([str(d/f'{i}')], capture_output=True, text=True, timeout=10)
        else:
            (d/f'{i}.py').write_text(src)
            r = subprocess.run(['python3', str(d/f'{i}.py')], capture_output=True, text=True, timeout=10)
        got = r.stdout.strip()
        if r.returncode or got != want: err.append(f'{tag}: 執行結果 {got!r}，預期 {want!r}\n{r.stderr[-500:]}')
        else: print(f'✓ {tag} → {got}')
if err:
    print('\n'.join(err)); sys.exit(1)
print(f'ord OK（{len(qs)} 題）')
