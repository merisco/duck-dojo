#!/usr/bin/env python3
"""SQL 辨識模式（src/web.html 的 REC）解法檢查：python3 tools/check_rec.py

REC 的第 4 欄「為什麼用這個方法」常常直接寫出 SQL（例如 ROUND(100 * AVG(...), 2)），
以前只靠人工跑過。這裡每一列 SQL 的 REC 都要有一筆 CASES：
  frag  說明裡出現的 SQL 片段：一定要原封不動出現在說明裡，也要出現在下面的完整查詢 q 裡（說明改了這裡會擋）
  q     用說明的寫法寫成的完整查詢
  ex    [(建表＋資料, 預期結果), ...]：資料用 LeetCode 題目的範例（必要時再加一組看得出陷阱的），
        預期結果是 LeetCode 的答案，格式同 sqlrun.py：第一行欄名、每列用 " | " 分隔、NULL 寫 NULL；
        小數照 SQLite 顯示（3.50 會寫成 3.5）
  any   True：LeetCode 不要求順序，比對前先把每一列排序
  wrong [(錯誤寫法, 說明)]：說明裡說「這樣寫會錯」的寫法，至少一組範例的結果要和預期不同
用 tools/sqlrun.py（SQLite＋補上的 MySQL 函數）實際執行。新增 SQL 的 REC 列時，這裡要補一筆，否則檢查失敗。
"""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from sqlrun import run_sql
root = pathlib.Path(__file__).resolve().parent.parent

CASES = {
    '大的國家': dict(
        frag=['OR'],
        q="SELECT name, population, area FROM World WHERE area >= 3000000 OR population >= 25000000;",
        ex=[("""CREATE TABLE World (name TEXT, continent TEXT, area INT, population INT, gdp INT);
INSERT INTO World VALUES ('Afghanistan','Asia',652230,25500100,20343000000),('Albania','Europe',28748,2831741,12960000000),
('Algeria','Africa',2381741,37100000,188681000000),('Andorra','Europe',468,78115,3712000000),('Angola','Africa',1246700,20609294,100990000000);""",
             "name | population | area\nAfghanistan | 25500100 | 652230\nAlgeria | 37100000 | 2381741")],
        any=True,
        wrong=[("SELECT name, population, area FROM World WHERE area >= 3000000 AND population >= 25000000;", '「或」寫成 AND')]),
    '可回收且低脂的產品': dict(
        frag=["WHERE low_fats = 'Y' AND recyclable = 'Y'"],
        q="SELECT product_id FROM Products WHERE low_fats = 'Y' AND recyclable = 'Y';",
        ex=[("""CREATE TABLE Products (product_id INT, low_fats TEXT, recyclable TEXT);
INSERT INTO Products VALUES (0,'Y','N'),(1,'Y','Y'),(2,'N','Y'),(3,'Y','Y'),(4,'N','N');""",
             "product_id\n1\n3")],
        any=True),
    '有趣的電影': dict(
        frag=['ORDER BY rating DESC', 'id % 2 = 1'],
        q="SELECT * FROM cinema WHERE id % 2 = 1 AND description <> 'boring' ORDER BY rating DESC;",
        ex=[("""CREATE TABLE cinema (id INT, movie TEXT, description TEXT, rating REAL);
INSERT INTO cinema VALUES (1,'War','great 3D',8.9),(2,'Science','fiction',8.5),(3,'irish','boring',6.2),(4,'Ice song','Fantacy',8.6),(5,'House card','Interesting',9.1);""",
             "id | movie | description | rating\n5 | House card | Interesting | 9.1\n1 | War | great 3D | 8.9")],
        wrong=[("SELECT * FROM cinema WHERE id % 2 = 1 AND description <> 'boring' ORDER BY rating;", '少了 DESC 會由小到大')]),
    '尋找用戶推薦人': dict(
        frag=['referee_id <> 2 OR referee_id IS NULL'],
        q="SELECT name FROM Customer WHERE referee_id <> 2 OR referee_id IS NULL;",
        ex=[("""CREATE TABLE Customer (id INT, name TEXT, referee_id INT);
INSERT INTO Customer VALUES (1,'Will',NULL),(2,'Jane',NULL),(3,'Alex',2),(4,'Bill',NULL),(5,'Zack',1),(6,'Mark',2);""",
             "name\nWill\nJane\nBill\nZack")],
        any=True,
        wrong=[("SELECT name FROM Customer WHERE referee_id <> 2;", '只寫 <> 2 會丟掉 NULL 的人')]),
    '第二高的薪水': dict(
        frag=['SELECT MAX(salary) FROM Employee WHERE salary < (SELECT MAX(salary) FROM Employee)'],
        q="SELECT (SELECT MAX(salary) FROM Employee WHERE salary < (SELECT MAX(salary) FROM Employee)) AS SecondHighestSalary;",
        ex=[("CREATE TABLE Employee (id INT, salary INT);\nINSERT INTO Employee VALUES (1,100),(2,200),(3,300);",
             "SecondHighestSalary\n200"),
            ("CREATE TABLE Employee (id INT, salary INT);\nINSERT INTO Employee VALUES (1,100);",
             "SecondHighestSalary\nNULL")]),
    '即時食物配送 I': dict(
        frag=['ROUND(100 * AVG(order_date = customer_pref_delivery_date), 2)', '33.33'],
        q="SELECT ROUND(100 * AVG(order_date = customer_pref_delivery_date), 2) AS immediate_percentage FROM Delivery;",
        ex=[("""CREATE TABLE Delivery (delivery_id INT, customer_id INT, order_date TEXT, customer_pref_delivery_date TEXT);
INSERT INTO Delivery VALUES (1,1,'2019-08-01','2019-08-02'),(2,5,'2019-08-02','2019-08-02'),(3,1,'2019-08-11','2019-08-11'),
(4,3,'2019-08-24','2019-08-26'),(5,4,'2019-08-21','2019-08-22'),(6,2,'2019-08-11','2019-08-13');""",
             "immediate_percentage\n33.33")]),
    '富有客戶的數量': dict(
        frag=['WHERE amount > 500', 'COUNT(DISTINCT customer_id)'],
        q="SELECT COUNT(DISTINCT customer_id) AS rich_count FROM Store WHERE amount > 500;",
        ex=[("""CREATE TABLE Store (bill_id INT, customer_id INT, amount INT);
INSERT INTO Store VALUES (6,1,549),(8,1,834),(4,2,394),(11,3,657),(13,3,257);""",
             "rich_count\n2")],
        wrong=[("SELECT COUNT(customer_id) AS rich_count FROM Store WHERE amount > 500;", '少了 DISTINCT 會從 2 變 3')]),
    '查找重複的電子郵箱': dict(
        frag=['GROUP BY email', 'HAVING COUNT(*) > 1'],
        q="SELECT email AS Email FROM Person GROUP BY email HAVING COUNT(*) > 1;",
        ex=[("CREATE TABLE Person (id INT, email TEXT);\nINSERT INTO Person VALUES (1,'a@b.com'),(2,'c@d.com'),(3,'a@b.com');",
             "Email\na@b.com")]),
    '超過 5 名學生的課': dict(
        frag=['GROUP BY class', 'HAVING COUNT(*) >= 5'],
        q="SELECT class FROM Courses GROUP BY class HAVING COUNT(*) >= 5;",
        ex=[("""CREATE TABLE Courses (student TEXT, class TEXT);
INSERT INTO Courses VALUES ('A','Math'),('B','English'),('C','Math'),('D','Biology'),('E','Math'),('F','Computer'),('G','Math'),('H','Math'),('I','Math');""",
             "class\nMath")]),
    '計算特殊獎金': dict(
        frag=["CASE WHEN employee_id % 2 = 1 AND name NOT LIKE 'M%' THEN salary ELSE 0 END"],
        q="SELECT employee_id, CASE WHEN employee_id % 2 = 1 AND name NOT LIKE 'M%' THEN salary ELSE 0 END AS bonus FROM Employees ORDER BY employee_id;",
        ex=[("""CREATE TABLE Employees (employee_id INT, name TEXT, salary INT);
INSERT INTO Employees VALUES (2,'Meir',3000),(3,'Michael',3800),(7,'Addilyn',7400),(8,'Juan',6100),(9,'Kannon',7700);""",
             "employee_id | bonus\n2 | 0\n3 | 0\n7 | 7400\n8 | 0\n9 | 7700")]),
    '判斷三角形': dict(
        frag=["CASE WHEN x + y > z AND x + z > y AND y + z > x THEN 'Yes' ELSE 'No' END"],
        q="SELECT x, y, z, CASE WHEN x + y > z AND x + z > y AND y + z > x THEN 'Yes' ELSE 'No' END AS triangle FROM Triangle;",
        ex=[("CREATE TABLE Triangle (x INT, y INT, z INT);\nINSERT INTO Triangle VALUES (13,15,30),(10,20,15);",
             "x | y | z | triangle\n13 | 15 | 30 | No\n10 | 20 | 15 | Yes")],
        any=True),
    '股票的資本損益': dict(
        frag=["SUM(CASE WHEN operation = 'Buy' THEN -price ELSE price END)"],
        q="SELECT stock_name, SUM(CASE WHEN operation = 'Buy' THEN -price ELSE price END) AS capital_gain_loss FROM Stocks GROUP BY stock_name;",
        ex=[("""CREATE TABLE Stocks (stock_name TEXT, operation TEXT, operation_day INT, price INT);
INSERT INTO Stocks VALUES ('Leetcode','Buy',1,1000),('Corona Masks','Buy',2,10),('Leetcode','Sell',5,9000),('Handbags','Buy',17,30000),
('Corona Masks','Sell',3,1010),('Corona Masks','Buy',4,1000),('Corona Masks','Sell',5,500),('Corona Masks','Buy',6,1000),
('Handbags','Sell',29,7000),('Corona Masks','Sell',10,10000);""",
             "stock_name | capital_gain_loss\nCorona Masks | 9500\nLeetcode | 8000\nHandbags | -23000")],
        any=True),
    '組合兩個表': dict(
        frag=['Person LEFT JOIN Address'],
        q="SELECT firstName, lastName, city, state FROM Person LEFT JOIN Address ON Person.personId = Address.personId;",
        ex=[("""CREATE TABLE Person (personId INT, lastName TEXT, firstName TEXT);
CREATE TABLE Address (addressId INT, personId INT, city TEXT, state TEXT);
INSERT INTO Person VALUES (1,'Wang','Allen'),(2,'Alice','Bob');
INSERT INTO Address VALUES (1,2,'New York City','New York'),(2,3,'Leetcode','California');""",
             "firstName | lastName | city | state\nAllen | Wang | NULL | NULL\nBob | Alice | New York City | New York")],
        any=True,
        wrong=[("SELECT firstName, lastName, city, state FROM Person JOIN Address ON Person.personId = Address.personId;", 'INNER JOIN 會丟掉沒地址的人')]),
    '超過經理收入的員工': dict(
        frag=['a.managerId = b.id', 'a.salary > b.salary'],
        q="SELECT a.name AS Employee FROM Employee a JOIN Employee b ON a.managerId = b.id WHERE a.salary > b.salary;",
        ex=[("""CREATE TABLE Employee (id INT, name TEXT, salary INT, managerId INT);
INSERT INTO Employee VALUES (1,'Joe',70000,3),(2,'Henry',80000,4),(3,'Sam',60000,NULL),(4,'Max',90000,NULL);""",
             "Employee\nJoe")]),
    '員工獎金': dict(
        frag=['Employee LEFT JOIN Bonus', 'WHERE bonus < 1000 OR bonus IS NULL'],
        q="SELECT name, bonus FROM Employee LEFT JOIN Bonus ON Employee.empId = Bonus.empId WHERE bonus < 1000 OR bonus IS NULL;",
        ex=[("""CREATE TABLE Employee (empId INT, name TEXT, supervisor INT, salary INT);
CREATE TABLE Bonus (empId INT, bonus INT);
INSERT INTO Employee VALUES (3,'Brad',NULL,4000),(1,'John',3,1000),(2,'Dan',3,2000),(4,'Thomas',3,4000);
INSERT INTO Bonus VALUES (2,500),(4,2000);""",
             "name | bonus\nBrad | NULL\nJohn | NULL\nDan | 500")],
        any=True,
        wrong=[("SELECT name, bonus FROM Employee LEFT JOIN Bonus ON Employee.empId = Bonus.empId WHERE bonus < 1000;", '只寫 bonus < 1000 會丟掉 NULL')]),
    '從不訂購的客戶': dict(
        frag=['WHERE id NOT IN (SELECT customerId FROM Orders)'],
        q="SELECT name AS Customers FROM Customers WHERE id NOT IN (SELECT customerId FROM Orders);",
        ex=[("""CREATE TABLE Customers (id INT, name TEXT);
CREATE TABLE Orders (id INT, customerId INT);
INSERT INTO Customers VALUES (1,'Joe'),(2,'Henry'),(3,'Sam'),(4,'Max');
INSERT INTO Orders VALUES (1,3),(2,1);""",
             "Customers\nHenry\nMax")],
        any=True),
    '分數排名': dict(
        frag=['DENSE_RANK() OVER (ORDER BY score DESC)'],
        q="SELECT score, DENSE_RANK() OVER (ORDER BY score DESC) AS `rank` FROM Scores;",
        ex=[("CREATE TABLE Scores (id INT, score REAL);\nINSERT INTO Scores VALUES (1,3.50),(2,3.65),(3,4.00),(4,3.85),(5,4.00),(6,3.65);",
             "score | rank\n4.0 | 1\n4.0 | 1\n3.85 | 2\n3.65 | 3\n3.65 | 3\n3.5 | 4")],
        wrong=[("SELECT score, RANK() OVER (ORDER BY score DESC) AS `rank` FROM Scores;", 'RANK 會跳號（1、1、3）')]),
    '部門工資最高的員工': dict(
        frag=['RANK() OVER (PARTITION BY departmentId ORDER BY salary DESC)'],
        q="""SELECT d.name AS Department, t.name AS Employee, t.salary AS Salary
FROM (SELECT name, salary, departmentId, RANK() OVER (PARTITION BY departmentId ORDER BY salary DESC) AS r FROM Employee) t
JOIN Department d ON t.departmentId = d.id WHERE t.r = 1;""",
        ex=[("""CREATE TABLE Employee (id INT, name TEXT, salary INT, departmentId INT);
CREATE TABLE Department (id INT, name TEXT);
INSERT INTO Employee VALUES (1,'Joe',70000,1),(2,'Jim',90000,1),(3,'Henry',80000,2),(4,'Sam',60000,2),(5,'Max',90000,1);
INSERT INTO Department VALUES (1,'IT'),(2,'Sales');""",
             "Department | Employee | Salary\nIT | Jim | 90000\nSales | Henry | 80000\nIT | Max | 90000")],
        any=True,
        wrong=[("""SELECT d.name AS Department, t.name AS Employee, t.salary AS Salary
FROM (SELECT name, salary, departmentId, ROW_NUMBER() OVER (PARTITION BY departmentId ORDER BY salary DESC) AS r FROM Employee) t
JOIN Department d ON t.departmentId = d.id WHERE t.r = 1;""", 'ROW_NUMBER 同薪只會留一個')]),
    '上升的溫度': dict(
        frag=['DATEDIFF(w1.recordDate, w2.recordDate) = 1', 'w1.temperature > w2.temperature'],
        q="SELECT w1.id FROM Weather w1 JOIN Weather w2 ON DATEDIFF(w1.recordDate, w2.recordDate) = 1 WHERE w1.temperature > w2.temperature;",
        ex=[("""CREATE TABLE Weather (id INT, recordDate TEXT, temperature INT);
INSERT INTO Weather VALUES (1,'2015-01-01',10),(2,'2015-01-02',25),(3,'2015-01-03',20),(4,'2015-01-04',30);""",
             "id\n2\n4"),
            # 第二組：id 不照日期排（題目說 id 不一定照日期），看得出 id - 1 會錯
            ("""CREATE TABLE Weather (id INT, recordDate TEXT, temperature INT);
INSERT INTO Weather VALUES (1,'2015-01-02',25),(2,'2015-01-01',10),(3,'2015-01-03',30);""",
             "id\n1\n3")],
        any=True,
        wrong=[("SELECT w1.id FROM Weather w1 JOIN Weather w2 ON w1.id - 1 = w2.id WHERE w1.temperature > w2.temperature;", '用 id - 1 當前一天')]),
    '修復表中的名字': dict(
        frag=['CONCAT(UPPER(LEFT(name, 1)), LOWER(SUBSTRING(name, 2)))'],
        q="SELECT user_id, CONCAT(UPPER(LEFT(name, 1)), LOWER(SUBSTRING(name, 2))) AS name FROM Users ORDER BY user_id;",
        ex=[("CREATE TABLE Users (user_id INT, name TEXT);\nINSERT INTO Users VALUES (1,'aLice'),(2,'bOB');",
             "user_id | name\n1 | Alice\n2 | Bob")]),
    '無效的推文': dict(
        frag=['WHERE CHAR_LENGTH(content) > 15'],
        q="SELECT tweet_id FROM Tweets WHERE CHAR_LENGTH(content) > 15;",
        ex=[("CREATE TABLE Tweets (tweet_id INT, content TEXT);\nINSERT INTO Tweets VALUES (1,'Let us Code'),(2,'More than fifteen chars are here!');",
             "tweet_id\n2"),
            # 第二組：14 個中文字（42 位元組），看得出 LENGTH 會算多
            ("CREATE TABLE Tweets (tweet_id INT, content TEXT);\nINSERT INTO Tweets VALUES (1,'今天天氣很好我們去公園散步吧'),(2,'More than fifteen chars are here!');",
             "tweet_id\n2")],
        any=True,
        wrong=[("SELECT tweet_id FROM Tweets WHERE LENGTH(content) > 15;", 'LENGTH 算位元組，中文會算多')]),
    '查詢近30天活躍用戶數': dict(
        frag=["WHERE activity_date BETWEEN DATE_SUB('2019-07-27', INTERVAL 29 DAY) AND '2019-07-27'", 'COUNT(DISTINCT user_id)'],
        q="""SELECT activity_date AS day, COUNT(DISTINCT user_id) AS active_users FROM Activity
WHERE activity_date BETWEEN DATE_SUB('2019-07-27', INTERVAL 29 DAY) AND '2019-07-27' GROUP BY activity_date;""",
        ex=[("""CREATE TABLE Activity (user_id INT, session_id INT, activity_date TEXT, activity_type TEXT);
INSERT INTO Activity VALUES (1,1,'2019-07-20','open_session'),(1,1,'2019-07-20','scroll_down'),(1,1,'2019-07-20','end_session'),
(2,4,'2019-07-20','open_session'),(2,4,'2019-07-21','send_message'),(2,4,'2019-07-21','end_session'),
(3,2,'2019-07-21','open_session'),(3,2,'2019-07-21','send_message'),(3,2,'2019-07-21','end_session'),
(4,3,'2019-06-25','open_session'),(4,3,'2019-06-25','end_session');""",
             "day | active_users\n2019-07-20 | 2\n2019-07-21 | 2"),
            # 第二組：2019-06-27 是往前第 30 天（不算）、06-28 是第 29 天（算），看得出為什麼減 29 不是 30
            ("""CREATE TABLE Activity (user_id INT, session_id INT, activity_date TEXT, activity_type TEXT);
INSERT INTO Activity VALUES (1,1,'2019-06-27','open_session'),(2,2,'2019-06-28','open_session'),(3,3,'2019-07-27','open_session');""",
             "day | active_users\n2019-06-28 | 1\n2019-07-27 | 1")],
        any=True,
        wrong=[("""SELECT activity_date AS day, COUNT(DISTINCT user_id) AS active_users FROM Activity
WHERE activity_date BETWEEN DATE_SUB('2019-07-27', INTERVAL 30 DAY) AND '2019-07-27' GROUP BY activity_date;""", '減 30 天會多算一天'),
               ("""SELECT activity_date AS day, COUNT(user_id) AS active_users FROM Activity
WHERE activity_date BETWEEN DATE_SUB('2019-07-27', INTERVAL 29 DAY) AND '2019-07-27' GROUP BY activity_date;""", '少了 DISTINCT 同一人會重複算')]),
}

def norm(out, any_order):
    if out is None: return None
    lines = out.split('\n')
    return '\n'.join([lines[0]] + (sorted(lines[1:]) if any_order else lines[1:]))

def main():
    src = (root/'src/web.html').read_text()
    rec = [json.loads(m.group(1)) for m in re.finditer(r'^(\[".*\])(,|\];)$', src[src.index('const REC=['):src.index('const PB=[')], re.M)]
    rec = {r[0]: r for r in rec if r[1].startswith('sql')}
    err = []
    for name in rec:
        if name not in CASES: err.append(f'{name}：SQL 辨識模式題沒有解法檢查，請在 tools/check_rec.py 的 CASES 補一筆')
    for name in CASES:
        if name not in rec: err.append(f'{name}：CASES 裡有、REC 裡找不到（改名了？）')
    for name, c in CASES.items():
        if name not in rec: continue
        why = rec[name][3]
        for f in c['frag']:
            if f not in why: err.append(f'{name}：說明裡找不到「{f}」（說明改了就要更新 CASES）')
            elif re.match(r'[A-Za-z(]', f) and len(f) > 3 and f not in c['q']: err.append(f'{name}：完整查詢裡沒有說明的寫法「{f}」')
        a = c.get('any', False); fails = []
        for i, (setup, want) in enumerate(c['ex'], 1):
            try: got = run_sql(setup + '\n' + c['q'])
            except Exception as ex: err.append(f'{name} 範例 {i}：執行失敗 {ex}'); continue
            if norm(got, a) != norm(want, a): fails.append(f'範例 {i}\n得到\n{got}\n預期\n{want}')
        if fails: err.append(f'{name}：說明的寫法結果不對：' + '\n'.join(fails)); continue
        for wq, why_wrong in c.get('wrong', []):
            outs = [norm(run_sql(s + '\n' + wq), a) for s, _ in c['ex']]
            if all(o == norm(w, a) for o, (_, w) in zip(outs, c['ex'])):
                err.append(f'{name}：錯誤寫法（{why_wrong}）在所有範例都得到正確結果，範例看不出差別')
        print(f'✓ {name}：{len(c["ex"])} 組範例、{len(c.get("wrong", []))} 個錯誤寫法')
    if err:
        print('❌ SQL 辨識模式解法檢查失敗：\n  ' + '\n  '.join(err)); sys.exit(1)
    print(f'SQL 辨識模式 {len(CASES)} 題的解法都用 LeetCode 範例實際執行過')

if __name__ == '__main__': main()
