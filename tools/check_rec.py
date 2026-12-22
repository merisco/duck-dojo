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

Excel 的 REC（關卡 xl 開頭）在 XL_CASES 補一筆，用 tools/xlrun.py（LibreOffice）實際計算：
  frag  題目／說明裡出現的文字：一定要原封不動出現在題目（第 3 欄）或說明裡；以 = 開頭的（說明寫出的公式）還必須是下面 f 的其中一個公式
  t     小表格（xlrun.py 的格式：欄標一行、每列一行），用說明裡的例子（2026/1/31、ming@abc.com…）
  f     [(格子, 公式, [往下／往右拉到哪些格子])]：照說明寫的公式；拉的時候用 Translator 依 $ 移動參照，和 Excel 一樣
        （題目說的「另一張表」用同一張表的另一欄代替；TODAY() 換成固定的 TODAY 日期再算）
  want  {格子: 預期顯示}：格式同 check_xl.py（日期 2026/7/31、空字串 ''、溢出結果用「、」接）
  wrong [({格子: 錯誤公式}, 說明)]：說明裡說「這樣寫會錯」的寫法，換掉後照樣往下拉，want 至少要有一格不同
  none  說明裡沒有公式時（例如樞紐分析表）寫原因；這時說明不能出現 =公式
"""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from sqlrun import run_sql
from xlrun import parse, shift, calc_many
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
    '文章瀏覽 I': dict(
        frag=['WHERE author_id = viewer_id', 'ORDER BY id'],
        q="SELECT DISTINCT author_id AS id FROM Views WHERE author_id = viewer_id ORDER BY id;",
        ex=[("""CREATE TABLE Views (article_id INT, author_id INT, viewer_id INT, view_date TEXT);
INSERT INTO Views VALUES (1,3,5,'2019-08-01'),(1,3,6,'2019-08-02'),(2,7,7,'2019-08-01'),(2,7,6,'2019-08-02'),
(4,7,1,'2019-07-22'),(3,4,4,'2019-07-21'),(3,4,4,'2019-07-21');""",
             "id\n4\n7")],
        wrong=[("SELECT author_id AS id FROM Views WHERE author_id = viewer_id ORDER BY id;", '少了 DISTINCT 會出現兩個 4')]),
    '訂單最多的客戶': dict(
        frag=['GROUP BY customer_number', 'ORDER BY COUNT(*) DESC LIMIT 1'],
        q="SELECT customer_number FROM Orders GROUP BY customer_number ORDER BY COUNT(*) DESC LIMIT 1;",
        ex=[("""CREATE TABLE Orders (order_number INT, customer_number INT);
INSERT INTO Orders VALUES (1,1),(2,2),(3,3),(4,3);""",
             "customer_number\n3")],
        wrong=[("SELECT customer_number FROM Orders GROUP BY customer_number ORDER BY COUNT(*) LIMIT 1;", '少了 DESC 會拿到訂單最少的客戶')]),
    '第N高的薪水': dict(
        frag=['SELECT DISTINCT salary FROM Employee ORDER BY salary DESC LIMIT 1 OFFSET 1'],
        q="SELECT (SELECT DISTINCT salary FROM Employee ORDER BY salary DESC LIMIT 1 OFFSET 1) AS nth;",
        ex=[("CREATE TABLE Employee (id INT, salary INT);\nINSERT INTO Employee VALUES (1,100),(2,200),(3,300);", "nth\n200"),
            ("CREATE TABLE Employee (id INT, salary INT);\nINSERT INTO Employee VALUES (1,100);", "nth\nNULL"),
            # 說明說「少了 DISTINCT，300、300、200 的第 2 高會拿到 300」
            ("CREATE TABLE Employee (id INT, salary INT);\nINSERT INTO Employee VALUES (1,300),(2,300),(3,200);", "nth\n200")],
        wrong=[("SELECT (SELECT salary FROM Employee ORDER BY salary DESC LIMIT 1 OFFSET 1) AS nth;", '少了 DISTINCT 會拿到 300'),
               ("SELECT DISTINCT salary AS nth FROM Employee ORDER BY salary DESC LIMIT 1 OFFSET 1;", '沒包外層 SELECT，沒有第 2 高時是空的、不是 NULL')]),
    '尋找用戶推薦人': dict(
        frag=['referee_id <> 2 OR referee_id IS NULL'],
        q="SELECT name FROM Customer WHERE referee_id <> 2 OR referee_id IS NULL;",
        ex=[("""CREATE TABLE Customer (id INT, name TEXT, referee_id INT);
INSERT INTO Customer VALUES (1,'Will',NULL),(2,'Jane',NULL),(3,'Alex',2),(4,'Bill',NULL),(5,'Zack',1),(6,'Mark',2);""",
             "name\nWill\nJane\nBill\nZack")],
        any=True,
        wrong=[("SELECT name FROM Customer WHERE referee_id <> 2;", '只寫 <> 2 會丟掉 NULL 的人')]),
    '排名靠前的旅行者': dict(
        frag=['COALESCE(SUM(r.distance), 0)'],
        q="SELECT u.name, COALESCE(SUM(r.distance), 0) AS travelled_distance FROM Users u LEFT JOIN Rides r ON u.id = r.user_id GROUP BY u.id, u.name ORDER BY travelled_distance DESC, u.name;",
        ex=[("""CREATE TABLE Users (id INT, name TEXT);
CREATE TABLE Rides (id INT, user_id INT, distance INT);
INSERT INTO Users VALUES (1,'Alice'),(2,'Bob'),(3,'Alex'),(4,'Donald'),(7,'Lee'),(13,'Jonathan'),(19,'Elvis');
INSERT INTO Rides VALUES (1,1,120),(2,2,317),(3,3,222),(4,7,100),(5,13,312),(6,19,50),(7,7,120),(8,19,400),(9,7,230);""",
             "name | travelled_distance\nElvis | 450\nLee | 450\nBob | 317\nJonathan | 312\nAlex | 222\nAlice | 120\nDonald | 0")],
        wrong=[("SELECT u.name, SUM(r.distance) AS travelled_distance FROM Users u LEFT JOIN Rides r ON u.id = r.user_id GROUP BY u.id, u.name ORDER BY travelled_distance DESC, u.name;", '少了 COALESCE，沒騎過的 Donald 是 NULL')]),
    '確認率': dict(
        frag=["AVG(c.action = 'confirmed')", "ROUND(COALESCE(AVG(c.action = 'confirmed'), 0), 2)"],
        q="SELECT s.user_id, ROUND(COALESCE(AVG(c.action = 'confirmed'), 0), 2) AS confirmation_rate FROM Signups s LEFT JOIN Confirmations c ON s.user_id = c.user_id GROUP BY s.user_id;",
        ex=[("""CREATE TABLE Signups (user_id INT, time_stamp TEXT);
CREATE TABLE Confirmations (user_id INT, time_stamp TEXT, action TEXT);
INSERT INTO Signups VALUES (3,'2020-03-21 10:16:13'),(7,'2020-01-04 13:57:59'),(2,'2020-07-29 23:09:44'),(6,'2020-12-09 10:39:37');
INSERT INTO Confirmations VALUES (3,'2021-01-06 03:30:46','timeout'),(3,'2021-07-14 14:00:00','timeout'),(7,'2021-06-12 11:57:29','confirmed'),
(7,'2021-06-13 12:58:28','confirmed'),(7,'2021-06-14 13:59:27','confirmed'),(2,'2021-01-22 00:00:00','confirmed'),(2,'2021-02-28 23:59:59','timeout');""",
             "user_id | confirmation_rate\n6 | 0.0\n3 | 0.0\n7 | 1.0\n2 | 0.5")],
        any=True,
        wrong=[("SELECT s.user_id, ROUND(AVG(c.action = 'confirmed'), 2) AS confirmation_rate FROM Signups s LEFT JOIN Confirmations c ON s.user_id = c.user_id GROUP BY s.user_id;", '少了 COALESCE，用戶 6 是 NULL')]),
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
    '上級經理已離職的公司員工': dict(
        frag=['WHERE salary < 30000 AND manager_id NOT IN (SELECT employee_id FROM Employees)', 'ORDER BY employee_id'],
        q="SELECT employee_id FROM Employees WHERE salary < 30000 AND manager_id NOT IN (SELECT employee_id FROM Employees) ORDER BY employee_id;",
        ex=[("""CREATE TABLE Employees (employee_id INT, name TEXT, manager_id INT, salary INT);
INSERT INTO Employees VALUES (3,'Mila',9,60301),(12,'Antonella',NULL,31000),(13,'Emery',NULL,67084),
(1,'Kalel',11,21241),(9,'Mikaela',NULL,50937),(11,'Joziah',6,28485);""",
             "employee_id\n11"),
            # 說明說「沒有經理的人 NOT IN 會自動排除」：加一位沒有經理、薪水很低的 Neo，結果仍只有 11
            ("""CREATE TABLE Employees (employee_id INT, name TEXT, manager_id INT, salary INT);
INSERT INTO Employees VALUES (3,'Mila',9,60301),(12,'Antonella',NULL,31000),(13,'Emery',NULL,67084),
(1,'Kalel',11,21241),(9,'Mikaela',NULL,50937),(11,'Joziah',6,28485),(20,'Neo',NULL,1000);""",
             "employee_id\n11")]),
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
    '部門工資前三高的所有員工': dict(
        frag=['DENSE_RANK() OVER (PARTITION BY departmentId ORDER BY salary DESC)'],
        q="""SELECT d.name AS Department, t.name AS Employee, t.salary AS Salary
FROM (SELECT name, salary, departmentId, DENSE_RANK() OVER (PARTITION BY departmentId ORDER BY salary DESC) AS r FROM Employee) t
JOIN Department d ON t.departmentId = d.id WHERE t.r <= 3;""",
        ex=[("""CREATE TABLE Employee (id INT, name TEXT, salary INT, departmentId INT);
CREATE TABLE Department (id INT, name TEXT);
INSERT INTO Employee VALUES (1,'Joe',85000,1),(2,'Henry',80000,2),(3,'Sam',60000,2),(4,'Max',90000,1),(5,'Janet',69000,1),(6,'Randy',85000,1),(7,'Will',70000,1);
INSERT INTO Department VALUES (1,'IT'),(2,'Sales');""",
             "Department | Employee | Salary\nIT | Max | 90000\nIT | Joe | 85000\nIT | Randy | 85000\nIT | Will | 70000\nSales | Henry | 80000\nSales | Sam | 60000")],
        any=True,
        wrong=[("""SELECT d.name AS Department, t.name AS Employee, t.salary AS Salary
FROM (SELECT name, salary, departmentId, RANK() OVER (PARTITION BY departmentId ORDER BY salary DESC) AS r FROM Employee) t
JOIN Department d ON t.departmentId = d.id WHERE t.r <= 3;""", 'RANK 跳號（1、2、2、4），第三種薪水的 Will 被漏掉')]),
    '連續出現的數字': dict(
        frag=['LAG(num, 1) OVER (ORDER BY id)', 'LAG(num, 2) OVER (ORDER BY id)', 'num = p1 AND num = p2'],
        q="""SELECT DISTINCT num AS ConsecutiveNums
FROM (SELECT num, LAG(num, 1) OVER (ORDER BY id) AS p1, LAG(num, 2) OVER (ORDER BY id) AS p2 FROM Logs) t
WHERE num = p1 AND num = p2;""",
        ex=[("""CREATE TABLE Logs (id INT, num INT);
INSERT INTO Logs VALUES (1,1),(2,1),(3,1),(4,2),(5,1),(6,2),(7,2);""",
             "ConsecutiveNums\n1"),
            # 說明說「連續四次會被找到兩次」：加一組 3 連續出現四次，看得出少了 DISTINCT 會錯
            ("""CREATE TABLE Logs (id INT, num INT);
INSERT INTO Logs VALUES (1,3),(2,3),(3,3),(4,3),(5,1),(6,2),(7,2);""",
             "ConsecutiveNums\n3")],
        any=True,
        wrong=[("""SELECT num AS ConsecutiveNums
FROM (SELECT num, LAG(num, 1) OVER (ORDER BY id) AS p1, LAG(num, 2) OVER (ORDER BY id) AS p2 FROM Logs) t
WHERE num = p1 AND num = p2;""", '少了 DISTINCT，連續四次的 3 出現兩次')]),
    '餐館營業額變化增長': dict(
        frag=['GROUP BY visited_on', 'OVER (ORDER BY visited_on ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)',
              'DATE_ADD(MIN(visited_on), INTERVAL 6 DAY)', '940', '840'],
        q="""WITH d AS (SELECT visited_on, SUM(amount) AS total FROM Customer GROUP BY visited_on),
w AS (SELECT visited_on,
  SUM(total) OVER (ORDER BY visited_on ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS amount,
  ROUND(AVG(total) OVER (ORDER BY visited_on ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2) AS average_amount FROM d)
SELECT * FROM w WHERE visited_on >= (SELECT DATE_ADD(MIN(visited_on), INTERVAL 6 DAY) FROM Customer) ORDER BY visited_on;""",
        # LeetCode 範例：1/10 有兩位客人（130＋150），看得出沒先 GROUP BY 會錯
        ex=[("""CREATE TABLE Customer (customer_id INT, name TEXT, visited_on TEXT, amount INT);
INSERT INTO Customer VALUES (1,'Jhon','2019-01-01',100),(2,'Daniel','2019-01-02',110),(3,'Jade','2019-01-03',120),(4,'Khaled','2019-01-04',130),
(5,'Winston','2019-01-05',110),(6,'Elvis','2019-01-06',140),(7,'Anna','2019-01-07',150),(8,'Maria','2019-01-08',80),(9,'Jaze','2019-01-09',110),
(1,'Jhon','2019-01-10',130),(3,'Jade','2019-01-10',150);""",
             "visited_on | amount | average_amount\n2019-01-07 | 860 | 122.86\n2019-01-08 | 840 | 120.0\n2019-01-09 | 840 | 120.0\n2019-01-10 | 1000 | 142.86")],
        wrong=[("""WITH d AS (SELECT visited_on, SUM(amount) AS total FROM Customer GROUP BY visited_on),
w AS (SELECT visited_on,
  SUM(total) OVER (ORDER BY visited_on) AS amount,
  ROUND(AVG(total) OVER (ORDER BY visited_on), 2) AS average_amount FROM d)
SELECT * FROM w WHERE visited_on >= (SELECT DATE_ADD(MIN(visited_on), INTERVAL 6 DAY) FROM Customer) ORDER BY visited_on;""",
                '少了 ROWS BETWEEN 是從第一天累加，第 8 天變成 940'),
               ("""WITH d AS (SELECT visited_on, amount AS total FROM Customer),
w AS (SELECT visited_on,
  SUM(total) OVER (ORDER BY visited_on ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS amount,
  ROUND(AVG(total) OVER (ORDER BY visited_on ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2) AS average_amount FROM d)
SELECT * FROM w WHERE visited_on >= (SELECT DATE_ADD(MIN(visited_on), INTERVAL 6 DAY) FROM Customer) ORDER BY visited_on;""",
                '沒先 GROUP BY，1/10 的兩位客人變成兩列'),
               ("""WITH d AS (SELECT visited_on, SUM(amount) AS total FROM Customer GROUP BY visited_on),
w AS (SELECT visited_on,
  SUM(total) OVER (ORDER BY visited_on ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS amount,
  ROUND(AVG(total) OVER (ORDER BY visited_on ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2) AS average_amount FROM d)
SELECT * FROM w ORDER BY visited_on;""", '外層沒過濾，前 6 天不滿 7 天也被輸出')]),
    '最後一個能進入巴士的人': dict(
        frag=['SUM(weight) OVER (ORDER BY turn)', '<= 1000', 'ORDER BY turn DESC LIMIT 1', '675'],
        q="""SELECT person_name FROM (SELECT person_name, turn, SUM(weight) OVER (ORDER BY turn) AS total FROM Queue) t
WHERE total <= 1000 ORDER BY turn DESC LIMIT 1;""",
        # LeetCode 範例：照 turn 累計 250、600、1000、1200、1375、1875，John Cena 剛好 1000
        ex=[("""CREATE TABLE Queue (person_id INT, person_name TEXT, weight INT, turn INT);
INSERT INTO Queue VALUES (5,'Alice',250,1),(4,'Bob',175,5),(3,'Alex',350,2),(6,'John Cena',400,3),(1,'Winston',500,6),(2,'Marie',200,4);""",
             "person_name\nJohn Cena")],
        wrong=[("""SELECT person_name FROM (SELECT person_name, turn, SUM(weight) OVER (ORDER BY turn ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS total FROM Queue) t
WHERE total <= 1000 ORDER BY turn DESC LIMIT 1;""", '加了 ROWS BETWEEN 1 PRECEDING 只加自己和前一位，Winston 只有 675'),
               ("""SELECT person_name FROM (SELECT person_name, turn, SUM(weight) OVER (ORDER BY turn) AS total FROM Queue) t
WHERE total < 1000 ORDER BY turn DESC LIMIT 1;""", '寫成 < 1000 漏掉剛好 1000 的 John Cena')]),
    '遊戲玩法分析 IV': dict(
        frag=['MIN(event_date) AS first_day', 'DATE_ADD(f.first_day, INTERVAL 1 DAY)', 'ROUND(AVG(a.player_id IS NOT NULL), 2)', '1/3 = 0.33'],
        q="""WITH f AS (SELECT player_id, MIN(event_date) AS first_day FROM Activity GROUP BY player_id)
SELECT ROUND(AVG(a.player_id IS NOT NULL), 2) AS fraction FROM f
LEFT JOIN Activity a ON a.player_id = f.player_id AND a.event_date = DATE_ADD(f.first_day, INTERVAL 1 DAY);""",
        # LeetCode 範例：只有 1 號玩家第一天 3/1 的隔天 3/2 有登入 → 1/3
        ex=[("""CREATE TABLE Activity (player_id INT, device_id INT, event_date TEXT, games_played INT);
INSERT INTO Activity VALUES (1,2,'2016-03-01',5),(1,2,'2016-03-02',6),(2,3,'2017-06-25',1),(3,1,'2016-03-02',0),(3,4,'2018-07-03',5);""",
             "fraction\n0.33"),
            # 說明說「3/1 第一次登入、3/5、3/6 才連續登入的不該算」：1 號就是這種，只有 2 號算 → 0.5
            ("""CREATE TABLE Activity (player_id INT, device_id INT, event_date TEXT, games_played INT);
INSERT INTO Activity VALUES (1,1,'2016-03-01',1),(1,1,'2016-03-05',1),(1,1,'2016-03-06',1),(2,1,'2016-03-01',1),(2,1,'2016-03-02',1);""",
             "fraction\n0.5")],
        wrong=[("""SELECT ROUND(AVG(EXISTS (SELECT 1 FROM Activity a1 JOIN Activity a2 ON a1.player_id = a2.player_id
  AND DATEDIFF(a2.event_date, a1.event_date) = 1 WHERE a1.player_id = p.player_id)), 2) AS fraction
FROM (SELECT DISTINCT player_id FROM Activity) p;""", '任兩天相鄰就算，第二組的 1 號也被算進去，變成 1.0'),
               ("""WITH f AS (SELECT player_id, MIN(event_date) AS first_day FROM Activity GROUP BY player_id)
SELECT ROUND(AVG(a.player_id IS NOT NULL), 2) AS fraction FROM f
JOIN Activity a ON a.player_id = f.player_id AND a.event_date = DATE_ADD(f.first_day, INTERVAL 1 DAY);""", '寫成 JOIN，隔天沒來的玩家消失，比例變 1.0')]),
    '銷售分析 III': dict(
        frag=['Product JOIN Sales', "HAVING MIN(sale_date) >= '2019-01-01' AND MAX(sale_date) <= '2019-03-31'"],
        q="""SELECT Product.product_id, product_name FROM Product JOIN Sales ON Product.product_id = Sales.product_id
GROUP BY Product.product_id, product_name HAVING MIN(sale_date) >= '2019-01-01' AND MAX(sale_date) <= '2019-03-31';""",
        # LeetCode 範例：G4 在 2 月和 6 月都賣過、iPhone 只在 5 月賣過 → 只有 S8
        ex=[("""CREATE TABLE Product (product_id INT, product_name TEXT, unit_price INT);
CREATE TABLE Sales (seller_id INT, product_id INT, buyer_id INT, sale_date TEXT, quantity INT, price INT);
INSERT INTO Product VALUES (1,'S8',1000),(2,'G4',800),(3,'iPhone',1400);
INSERT INTO Sales VALUES (1,1,1,'2019-01-21',2,2000),(1,2,2,'2019-02-17',1,800),(2,2,3,'2019-06-02',1,800),(3,3,4,'2019-05-13',2,2800);""",
             "product_id | product_name\n1 | S8"),
            # 第二組：A 剛好在 1/1 和 3/31 賣（頭尾都算）、B 在 2018/12/31 也賣過（不算）、C 從沒賣過（不算）
            ("""CREATE TABLE Product (product_id INT, product_name TEXT, unit_price INT);
CREATE TABLE Sales (seller_id INT, product_id INT, buyer_id INT, sale_date TEXT, quantity INT, price INT);
INSERT INTO Product VALUES (1,'A',10),(2,'B',10),(3,'C',10);
INSERT INTO Sales VALUES (1,1,1,'2019-01-01',1,10),(1,1,2,'2019-03-31',1,10),(1,2,1,'2018-12-31',1,10),(1,2,1,'2019-02-01',1,10);""",
             "product_id | product_name\n1 | A")],
        any=True,
        wrong=[("""SELECT DISTINCT Product.product_id, product_name FROM Product JOIN Sales ON Product.product_id = Sales.product_id
WHERE sale_date BETWEEN '2019-01-01' AND '2019-03-31';""", '只用 WHERE 篩日期，6 月也賣過的 G4 被算進來'),
               ("""SELECT Product.product_id, product_name FROM Product JOIN Sales ON Product.product_id = Sales.product_id
WHERE sale_date BETWEEN '2019-01-01' AND '2019-03-31' GROUP BY Product.product_id, product_name
HAVING MIN(sale_date) >= '2019-01-01' AND MAX(sale_date) <= '2019-03-31';""", '先 WHERE 再 HAVING 也沒用：6 月那筆分組前就不見了')]),
    '按分類統計薪水': dict(
        frag=["SELECT 'Low Salary' AS category, COUNT(*) AS accounts_count FROM Accounts WHERE income < 20000", 'UNION ALL'],
        q="""SELECT 'Low Salary' AS category, COUNT(*) AS accounts_count FROM Accounts WHERE income < 20000
UNION ALL SELECT 'Average Salary', COUNT(*) FROM Accounts WHERE income BETWEEN 20000 AND 50000
UNION ALL SELECT 'High Salary', COUNT(*) FROM Accounts WHERE income > 50000;""",
        ex=[("""CREATE TABLE Accounts (account_id INT, income INT);
INSERT INTO Accounts VALUES (3,108939),(2,12747),(8,87709),(6,91796);""",
             "category | accounts_count\nLow Salary | 1\nAverage Salary | 0\nHigh Salary | 3"),
            # 剛好 20000 和 50000 都算中級
            ("""CREATE TABLE Accounts (account_id INT, income INT);
INSERT INTO Accounts VALUES (1,19999),(2,20000),(3,50000),(4,50001);""",
             "category | accounts_count\nLow Salary | 1\nAverage Salary | 2\nHigh Salary | 1")],
        any=True,
        wrong=[("""SELECT CASE WHEN income < 20000 THEN 'Low Salary' WHEN income > 50000 THEN 'High Salary' ELSE 'Average Salary' END AS category,
COUNT(*) AS accounts_count FROM Accounts GROUP BY category;""", '只寫 CASE WHEN 再 GROUP BY，沒有帳戶的 Average Salary 整列不見')]),
    '學生們參加各科測驗的次數': dict(
        # 完整查詢用別名 s、b，所以 CROSS JOIN 前後的表名分開比對（說明寫 Students CROSS JOIN Subjects）
        frag=['CROSS JOIN Subjects', 'LEFT JOIN Examinations', 'COUNT(e.student_id)'],
        q="""SELECT s.student_id, s.student_name, b.subject_name, COUNT(e.student_id) AS attended_exams
FROM Students s CROSS JOIN Subjects b
LEFT JOIN Examinations e ON e.student_id = s.student_id AND e.subject_name = b.subject_name
GROUP BY s.student_id, s.student_name, b.subject_name ORDER BY s.student_id, b.subject_name;""",
        # LeetCode 範例：Alex 一科都沒考、Bob 沒考 Physics，都要顯示 0
        ex=[("""CREATE TABLE Students (student_id INT, student_name TEXT);
CREATE TABLE Subjects (subject_name TEXT);
CREATE TABLE Examinations (student_id INT, subject_name TEXT);
INSERT INTO Students VALUES (1,'Alice'),(2,'Bob'),(13,'John'),(6,'Alex');
INSERT INTO Subjects VALUES ('Math'),('Physics'),('Programming');
INSERT INTO Examinations VALUES (1,'Math'),(1,'Physics'),(1,'Programming'),(2,'Programming'),(1,'Physics'),(1,'Math'),
(13,'Math'),(13,'Programming'),(13,'Physics'),(2,'Math'),(1,'Math');""",
             """student_id | student_name | subject_name | attended_exams
1 | Alice | Math | 3
1 | Alice | Physics | 2
1 | Alice | Programming | 1
2 | Bob | Math | 1
2 | Bob | Physics | 0
2 | Bob | Programming | 1
6 | Alex | Math | 0
6 | Alex | Physics | 0
6 | Alex | Programming | 0
13 | John | Math | 1
13 | John | Physics | 1
13 | John | Programming | 1""")],
        wrong=[("""SELECT s.student_id, s.student_name, e.subject_name, COUNT(e.student_id) AS attended_exams
FROM Students s LEFT JOIN Examinations e ON e.student_id = s.student_id
GROUP BY s.student_id, s.student_name, e.subject_name ORDER BY s.student_id, e.subject_name;""", '少了 CROSS JOIN，沒考過的組合（Bob Physics）整列不見'),
               ("""SELECT s.student_id, s.student_name, b.subject_name, COUNT(*) AS attended_exams
FROM Students s CROSS JOIN Subjects b
LEFT JOIN Examinations e ON e.student_id = s.student_id AND e.subject_name = b.subject_name
GROUP BY s.student_id, s.student_name, b.subject_name ORDER BY s.student_id, b.subject_name;""", 'COUNT(*) 把沒考過的 0 數成 1'),
               ("""SELECT s.student_id, s.student_name, b.subject_name, COUNT(e.student_id) AS attended_exams
FROM Students s CROSS JOIN Subjects b
LEFT JOIN Examinations e ON e.student_id = s.student_id
GROUP BY s.student_id, s.student_name, b.subject_name ORDER BY s.student_id, b.subject_name;""", 'ON 只比學生、沒比科目，每一科都數到全部考試')]),
    '指定日期的產品價格': dict(
        frag=["SELECT product_id, MAX(change_date) FROM Products WHERE change_date <= '2019-08-16' GROUP BY product_id",
              'WHERE (product_id, change_date) IN (', 'UNION ALL',
              "SELECT product_id, 10 AS price FROM Products GROUP BY product_id HAVING MIN(change_date) > '2019-08-16'"],
        q="""SELECT product_id, new_price AS price FROM Products
WHERE (product_id, change_date) IN (SELECT product_id, MAX(change_date) FROM Products WHERE change_date <= '2019-08-16' GROUP BY product_id)
UNION ALL
SELECT product_id, 10 AS price FROM Products GROUP BY product_id HAVING MIN(change_date) > '2019-08-16';""",
        # LeetCode 範例：1 號當天改成 35、2 號 8/17 才改所以是 8/14 的 50、3 號 8/18 才第一次改所以是 10
        ex=[("""CREATE TABLE Products (product_id INT, new_price INT, change_date TEXT);
INSERT INTO Products VALUES (1,20,'2019-08-14'),(2,50,'2019-08-14'),(1,30,'2019-08-15'),(1,35,'2019-08-16'),(2,65,'2019-08-17'),(3,20,'2019-08-18');""",
             "product_id | price\n2 | 50\n1 | 35\n3 | 10"),
            # 說明說「降過價的產品會拿到以前的高價」：1 號從 80 降到 40；2 號只在當天改過一次
            ("""CREATE TABLE Products (product_id INT, new_price INT, change_date TEXT);
INSERT INTO Products VALUES (1,80,'2019-08-10'),(1,40,'2019-08-15'),(2,25,'2019-08-16'),(3,99,'2019-08-17');""",
             "product_id | price\n1 | 40\n2 | 25\n3 | 10")],
        any=True,
        wrong=[("""SELECT product_id, new_price AS price FROM Products
WHERE (product_id, change_date) IN (SELECT product_id, MAX(change_date) FROM Products WHERE change_date < '2019-08-16' GROUP BY product_id)
UNION ALL
SELECT product_id, 10 AS price FROM Products GROUP BY product_id HAVING MIN(change_date) >= '2019-08-16';""", '寫成 < 漏掉當天改價，1 號變 30'),
               ("""SELECT product_id, MAX(new_price) AS price FROM Products WHERE change_date <= '2019-08-16' GROUP BY product_id
UNION ALL
SELECT product_id, 10 AS price FROM Products GROUP BY product_id HAVING MIN(change_date) > '2019-08-16';""", '取 MAX(new_price)，第二組的 1 號拿到 80'),
               ("""SELECT product_id, new_price AS price FROM Products
WHERE (product_id, change_date) IN (SELECT product_id, MAX(change_date) FROM Products WHERE change_date <= '2019-08-16' GROUP BY product_id);""", '少了 UNION ALL，3 號不見')]),
    '至少有 5 名直接下屬的經理': dict(
        frag=['SELECT managerId FROM Employee GROUP BY managerId HAVING COUNT(*) >= 5', 'WHERE id IN (', '101'],
        q="SELECT name FROM Employee WHERE id IN (SELECT managerId FROM Employee GROUP BY managerId HAVING COUNT(*) >= 5);",
        # LeetCode 範例：John 剛好 5 位下屬
        ex=[("""CREATE TABLE Employee (id INT, name TEXT, department TEXT, managerId INT);
INSERT INTO Employee VALUES (101,'John','A',NULL),(102,'Dan','A',101),(103,'James','A',101),(104,'Amy','A',101),(105,'Anne','A',101),(106,'Ron','B',101);""",
             "name\nJohn"),
            # 自加：Amy 有 6 位下屬、Dan 只有 4 位；另有 5 位的主管 999 不在表裡（不該輸出）；兩位沒有主管
            ("""CREATE TABLE Employee (id INT, name TEXT, department TEXT, managerId INT);
INSERT INTO Employee VALUES (1,'Amy','A',NULL),(2,'Dan','A',NULL),
(11,'a1','A',1),(12,'a2','A',1),(13,'a3','A',1),(14,'a4','A',1),(15,'a5','A',1),(16,'a6','A',1),
(21,'d1','B',2),(22,'d2','B',2),(23,'d3','B',2),(24,'d4','B',2),
(31,'x1','C',999),(32,'x2','C',999),(33,'x3','C',999),(34,'x4','C',999),(35,'x5','C',999);""",
             "name\nAmy")],
        any=True,
        wrong=[("SELECT name FROM Employee WHERE id IN (SELECT managerId FROM Employee GROUP BY managerId HAVING COUNT(*) > 5);", '寫成 > 5，範例的 John 剛好 5 位、查不到'),
               ("SELECT managerId FROM Employee GROUP BY managerId HAVING COUNT(*) >= 5;", '只寫子查詢，輸出的是 101 不是 John')]),
    '即時食物配送 II': dict(
        frag=['SELECT customer_id, MIN(order_date) FROM Delivery GROUP BY customer_id', 'WHERE (customer_id, order_date) IN (',
              'ROUND(100 * AVG(order_date = customer_pref_delivery_date), 2)', '42.86'],
        q="""SELECT ROUND(100 * AVG(order_date = customer_pref_delivery_date), 2) AS immediate_percentage FROM Delivery
WHERE (customer_id, order_date) IN (SELECT customer_id, MIN(order_date) FROM Delivery GROUP BY customer_id);""",
        # LeetCode 範例：首次訂單是 1、2、5、7 號，其中 2、7 號是即時 → 50
        ex=[("""CREATE TABLE Delivery (delivery_id INT, customer_id INT, order_date TEXT, customer_pref_delivery_date TEXT);
INSERT INTO Delivery VALUES (1,1,'2019-08-01','2019-08-02'),(2,2,'2019-08-02','2019-08-02'),(3,1,'2019-08-11','2019-08-12'),
(4,3,'2019-08-24','2019-08-24'),(5,3,'2019-08-21','2019-08-22'),(6,2,'2019-08-11','2019-08-13'),(7,4,'2019-08-09','2019-08-09');""",
             "immediate_percentage\n50.0")],
        wrong=[("SELECT ROUND(100 * AVG(order_date = customer_pref_delivery_date), 2) AS immediate_percentage FROM Delivery;", '算全部 7 筆，得到 42.86'),
               ("""SELECT ROUND(100 * AVG(order_date = customer_pref_delivery_date), 2) AS immediate_percentage FROM Delivery
WHERE order_date IN (SELECT MIN(order_date) FROM Delivery);""", '不分客戶，只剩 8/1 那 1 筆、得到 0')]),
    '換座位': dict(
        frag=['WHEN id % 2 = 1 AND id = (SELECT COUNT(*) FROM Seat) THEN id', 'id + 1', 'id - 1', 'ORDER BY id'],
        q="""SELECT CASE WHEN id % 2 = 1 AND id = (SELECT COUNT(*) FROM Seat) THEN id
WHEN id % 2 = 1 THEN id + 1 ELSE id - 1 END AS id, student FROM Seat ORDER BY id;""",
        ex=[("""CREATE TABLE Seat (id INT, student TEXT);
INSERT INTO Seat VALUES (1,'Abbot'),(2,'Doris'),(3,'Emerson'),(4,'Green'),(5,'Jeames');""",
             "id | student\n1 | Doris\n2 | Abbot\n3 | Green\n4 | Emerson\n5 | Jeames"),
            # 人數是雙數：每一對都要換
            ("""CREATE TABLE Seat (id INT, student TEXT);
INSERT INTO Seat VALUES (1,'A'),(2,'B'),(3,'C'),(4,'D');""",
             "id | student\n1 | B\n2 | A\n3 | D\n4 | C")],
        wrong=[("SELECT CASE WHEN id % 2 = 1 THEN id + 1 ELSE id - 1 END AS id, student FROM Seat ORDER BY id;", '少了最後一位的條件，Jeames 跑到 6 號'),
               ("""SELECT CASE WHEN id % 2 = 1 THEN id + 1 WHEN id % 2 = 1 AND id = (SELECT COUNT(*) FROM Seat) THEN id
ELSE id - 1 END AS id, student FROM Seat ORDER BY id;""", '條件放在後面永遠輪不到，Jeames 一樣跑到 6 號')]),
    '好友申請 II：誰有最多的好友': dict(
        frag=['SELECT requester_id AS id FROM RequestAccepted UNION ALL SELECT accepter_id FROM RequestAccepted', 'COUNT(*)', 'ORDER BY num DESC LIMIT 1'],
        q="""SELECT id, COUNT(*) AS num FROM (SELECT requester_id AS id FROM RequestAccepted UNION ALL SELECT accepter_id FROM RequestAccepted) t
GROUP BY id ORDER BY num DESC LIMIT 1;""",
        # LeetCode 範例：3 號和 1、2、4 都是好友
        ex=[("""CREATE TABLE RequestAccepted (requester_id INT, accepter_id INT, accept_date TEXT);
INSERT INTO RequestAccepted VALUES (1,2,'2016-06-03'),(1,3,'2016-06-08'),(2,3,'2016-06-08'),(3,4,'2016-06-09');""",
             "id | num\n3 | 3")],
        wrong=[("""SELECT requester_id AS id, COUNT(*) AS num FROM RequestAccepted GROUP BY requester_id ORDER BY num DESC LIMIT 1;""", '只數 requester_id，得到 1 號 2 位'),
               ("""SELECT id, COUNT(*) AS num FROM (SELECT requester_id AS id FROM RequestAccepted UNION SELECT accepter_id FROM RequestAccepted) t
GROUP BY id ORDER BY num DESC LIMIT 1;""", '寫成 UNION，每個人都只剩 1')]),
    '患某種疾病的患者': dict(
        frag=["WHERE conditions LIKE 'DIAB1%' OR conditions LIKE '% DIAB1%'"],
        q="SELECT patient_id, patient_name, conditions FROM Patients WHERE conditions LIKE 'DIAB1%' OR conditions LIKE '% DIAB1%';",
        ex=[("""CREATE TABLE Patients (patient_id INT, patient_name TEXT, conditions TEXT);
INSERT INTO Patients VALUES (1,'Daniel','YFEV COUGH'),(2,'Alice',''),(3,'Bob','DIAB100 MYOP'),(4,'George','ACNE DIAB100'),(5,'Alain','DIAB201');""",
             "patient_id | patient_name | conditions\n3 | Bob | DIAB100 MYOP\n4 | George | ACNE DIAB100"),
            # 說明說「'%DIAB1%' 會把 SADIAB100 也算進來」：加一位 Eve，看得出只寫 '%DIAB1%' 會錯
            ("""CREATE TABLE Patients (patient_id INT, patient_name TEXT, conditions TEXT);
INSERT INTO Patients VALUES (3,'Bob','DIAB100 MYOP'),(4,'George','ACNE DIAB100'),(6,'Eve','SADIAB100');""",
             "patient_id | patient_name | conditions\n3 | Bob | DIAB100 MYOP\n4 | George | ACNE DIAB100")],
        any=True,
        wrong=[("SELECT patient_id, patient_name, conditions FROM Patients WHERE conditions LIKE '%DIAB1%';", "'%DIAB1%' 會抓到 SADIAB100")]),
    '合作過至少三次的演員和導演': dict(
        frag=['GROUP BY actor_id, director_id', 'HAVING COUNT(*) >= 3'],
        q="SELECT actor_id, director_id FROM ActorDirector GROUP BY actor_id, director_id HAVING COUNT(*) >= 3;",
        ex=[("""CREATE TABLE ActorDirector (actor_id INT, director_id INT, timestamp INT);
INSERT INTO ActorDirector VALUES (1,1,0),(1,1,1),(1,1,2),(1,2,3),(1,2,4),(2,1,5),(2,1,6);""",
             "actor_id | director_id\n1 | 1"),
            # 說明說「只依 actor_id 分組，2 次＋2 次變成 4 次」：演員 2 和兩位導演各合作 2 次，不該出現
            ("""CREATE TABLE ActorDirector (actor_id INT, director_id INT, timestamp INT);
INSERT INTO ActorDirector VALUES (1,1,0),(1,1,1),(1,1,2),(2,1,3),(2,1,4),(2,2,5),(2,2,6);""",
             "actor_id | director_id\n1 | 1")],
        any=True,
        wrong=[("SELECT actor_id, MIN(director_id) AS director_id FROM ActorDirector GROUP BY actor_id HAVING COUNT(*) >= 3;", '只依 actor_id 分組，演員 2 的 2＋2 次被加成 4 次')]),
    '按日期分組銷售產品': dict(
        frag=['GROUP BY sell_date', "GROUP_CONCAT(DISTINCT product ORDER BY product SEPARATOR ',')", 'COUNT(DISTINCT product)'],
        q="""SELECT sell_date, COUNT(DISTINCT product) AS num_sold,
GROUP_CONCAT(DISTINCT product ORDER BY product SEPARATOR ',') AS products
FROM Activities GROUP BY sell_date ORDER BY sell_date;""",
        ex=[("""CREATE TABLE Activities (sell_date TEXT, product TEXT);
INSERT INTO Activities VALUES ('2020-05-30','Headphone'),('2020-06-01','Pencil'),('2020-06-02','Mask'),
('2020-05-30','Basketball'),('2020-06-01','Bible'),('2020-06-02','Mask'),('2020-05-30','T-Shirt');""",
             "sell_date | num_sold | products\n2020-05-30 | 3 | Basketball,Headphone,T-Shirt\n2020-06-01 | 2 | Bible,Pencil\n2020-06-02 | 1 | Mask")],
        wrong=[("""SELECT sell_date, COUNT(product) AS num_sold, GROUP_CONCAT(product ORDER BY product SEPARATOR ',') AS products
FROM Activities GROUP BY sell_date ORDER BY sell_date;""", '少了 DISTINCT：6/2 變成 2 | Mask,Mask')]),
    '買下所有產品的客戶': dict(
        frag=['GROUP BY customer_id', 'HAVING COUNT(DISTINCT product_key) = (SELECT COUNT(*) FROM Product)'],
        q="SELECT customer_id FROM Customer GROUP BY customer_id HAVING COUNT(DISTINCT product_key) = (SELECT COUNT(*) FROM Product);",
        ex=[("""CREATE TABLE Customer (customer_id INT, product_key INT);
CREATE TABLE Product (product_key INT);
INSERT INTO Customer VALUES (1,5),(2,6),(3,5),(3,6),(1,6);
INSERT INTO Product VALUES (5),(6);""",
             "customer_id\n1\n3"),
            # 說明說「同一個產品買兩次會被算成兩種」：客戶 2 買了兩次 6 號，不該出現
            ("""CREATE TABLE Customer (customer_id INT, product_key INT);
CREATE TABLE Product (product_key INT);
INSERT INTO Customer VALUES (1,5),(2,6),(3,5),(3,6),(1,6),(2,6);
INSERT INTO Product VALUES (5),(6);""",
             "customer_id\n1\n3")],
        any=True,
        wrong=[("SELECT customer_id FROM Customer GROUP BY customer_id HAVING COUNT(product_key) = (SELECT COUNT(*) FROM Product);", '少了 DISTINCT，客戶 2 買兩次 6 號被當成買齊')]),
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

TODAY = 'DATE(2026,12,14)'   # 說明裡的 TODAY() 用固定日期計算，結果才不會每天不同
ORDERS = """  | A    | B      | C
1 | 地區 | 品項   | 金額
2 | 北區 | tea    | 30
3 | 南區 | coffee | 80
4 | 北區 | cake   | 120
5 | 東區 | tea    | 50
6 | 北區 | coffee | 100"""

XL_CASES = {
    '整欄價格換成台幣': dict(
        frag=['=A3*$B$1', '#VALUE!'],
        t="""  | A    | B
1 | 匯率 | 30
2 | 美元 | 台幣
3 | 10   |
4 | 5    |
5 | 2.5  |""",
        f=[('B3', '=A3*$B$1', ['B4', 'B5'])],
        want={'B3': '300', 'B4': '150', 'B5': '75'},
        # 沒鎖：B4 變成 =A4*B2，B2 是「台幣」兩個字 → #VALUE!
        wrong=[({'B3': '=A3*B1'}, '沒加 $ 拉到下一列會乘 B2')]),
    '做一張九九乘法表': dict(
        frag=['=$A2*B$1'],
        t='  | A | B | C | D | E | F | G | H | I | J\n1 |   | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9\n' + '\n'.join(f'{i + 1} | {i}' for i in range(1, 10)),
        f=[('B2', '=$A2*B$1', [f'{c}{r}' for c in 'BCDEFGHIJ' for r in range(2, 11) if f'{c}{r}' != 'B2'])],
        want={f'{c}{r}': str((ord(c) - 65) * (r - 1)) for c in 'BCDEFGHIJ' for r in range(2, 11)},
        wrong=[({'B2': '=A2*B1'}, '沒加 $ 往右、往下拉都會跑掉'), ({'B2': '=$A$2*B$1'}, 'A2 整個鎖住，每一列都乘 1')]),
    '算出每天的累計業績': dict(
        frag=['=SUM($B$2:B2)', '=SUM($B$2:B4)', '=SUM(B2:B2)', '=SUM($B$2:$B$2)', '（30、80、100）', '每列都是 30'],
        # D、E 欄是說明提到的兩種錯誤寫法；F4 是「拉到 C4 變成」的公式，要和 C4 一樣
        t="""  | A    | B    | C
1 | 日期 | 業績 | 累計
2 | 12/1 | 30   |
3 | 12/2 | 50   |
4 | 12/3 | 20   |""",
        f=[('C2', '=SUM($B$2:B2)', ['C3', 'C4']), ('D2', '=SUM(B2:B2)', ['D3', 'D4']), ('E2', '=SUM($B$2:$B$2)', ['E3', 'E4']), ('F4', '=SUM($B$2:B4)', [])],
        want={'C2': '30', 'C3': '80', 'C4': '100', 'D2': '30', 'D3': '50', 'D4': '20', 'E2': '30', 'E3': '30', 'E4': '30', 'F4': '100'},
        wrong=[({'C2': '=SUM(B2:B2)'}, '兩邊都沒鎖，每列只剩當天'), ({'C2': '=SUM($B$2:$B$2)'}, '兩邊都鎖，每列都是第 1 天')]),
    '業績達標才發獎金': dict(
        frag=['=IF(B2>=100,"獎金","")', '100（含）以上'],
        t="""  | A    | B
1 | 姓名 | 業績
2 | 小明 | 120
3 | 小美 | 100
4 | 小華 | 99""",
        f=[('C2', '=IF(B2>=100,"獎金","")', ['C3', 'C4'])],
        want={'C2': '獎金', 'C3': '獎金', 'C4': ''}),
    '分數換成 A／B／C 等級': dict(
        frag=['=IFS(B2>=90,"A",B2>=80,"B",TRUE,"C")', 'IF 裡面再包 IF', '從高分寫到低分'],
        t="""  | A    | B
1 | 姓名 | 分數
2 | 小明 | 95
3 | 小美 | 85
4 | 小華 | 70
5 | 小強 | 90
6 | 小玉 | 80""",
        f=[('C2', '=IFS(B2>=90,"A",B2>=80,"B",TRUE,"C")', ['C3', 'C4', 'C5', 'C6']),
           ('D2', '=IF(B2>=90,"A",IF(B2>=80,"B","C"))', ['D3', 'D4', 'D5', 'D6'])],
        want={**{f'C{r}': v for r, v in zip(range(2, 7), 'ABCAB')}, **{f'D{r}': v for r, v in zip(range(2, 7), 'ABCAB')}},
        wrong=[({'C2': '=IFS(B2>=80,"B",B2>=90,"A",TRUE,"C")'}, '從低分寫起，95 分會先符合 >=80 變成 B')]),
    '過期又還沒完成才標逾期': dict(
        frag=['=IF(AND(B2<TODAY(),C2=""),"逾期","")', '用 < 不用 <=', '只寫 B2<TODAY()'],
        # TODAY = 2026/12/14：第 4 列期限剛好是今天、第 5 列還沒到、第 3 列過期但已完成
        t="""  | A    | B          | C          | D
1 | 工作 | 期限       | 完成日     | 狀態
2 | 報價 | 2026/12/10 |            |
3 | 合約 | 2026/12/10 | 2026/12/9  |
4 | 簡報 | 2026/12/14 |            |
5 | 結案 | 2026/12/20 |            |
6 | 測試 | 2026/12/20 | 2026/12/11 |""",
        f=[('D2', '=IF(AND(B2<TODAY(),C2=""),"逾期","")', ['D3', 'D4', 'D5', 'D6'])],
        want={'D2': '逾期', 'D3': '', 'D4': '', 'D5': '', 'D6': ''},
        wrong=[({'D2': '=IF(B2<TODAY(),"逾期","")'}, '只看期限，已完成的也標逾期'),
               ({'D2': '=IF(OR(B2<TODAY(),C2=""),"逾期","")'}, 'AND 寫成 OR，還沒到期的也標逾期'),
               ({'D2': '=IF(AND(B2<=TODAY(),C2=""),"逾期","")'}, '<= 會把今天到期的也標逾期')]),
    '從 Email 取出帳號': dict(
        frag=['=LEFT(A2,FIND("@",A2)-1)', 'ming@abc.com', '（ming）'],
        t="""  | A
1 | Email
2 | ming@abc.com
3 | mei.li@x.org""",
        f=[('B2', '=LEFT(A2,FIND("@",A2)-1)', ['B3'])],
        want={'B2': 'ming', 'B3': 'mei.li'},
        wrong=[({'B2': '=LEFT(A2,FIND("@",A2))'}, '少了 -1 會連 @ 一起取')]),
    '把姓和名接成全名': dict(
        frag=['=A2&B2', '=A2&" "&B2', '王小明'],
        t="""  | A  | B
1 | 姓 | 名
2 | 王 | 小明""",
        f=[('C2', '=A2&B2', []), ('D2', '=A2&" "&B2', [])],
        want={'C2': '王小明', 'D2': '王 小明'}),
    '電話中間三碼遮起來': dict(
        frag=['=LEFT(A2,5)&"***"&RIGHT(A2,4)', '0912-***-678', '左邊取 5 個字（0912-）、右邊取 4 個字（-678）'],
        t="""  | A
1 | 電話
2 | 0912-345-678
3 | 0933-111-222""",
        f=[('B2', '=LEFT(A2,5)&"***"&RIGHT(A2,4)', ['B3']), ('C2', '=LEFT(A2,5)', []), ('D2', '=RIGHT(A2,4)', [])],
        want={'B2': '0912-***-678', 'B3': '0933-***-222', 'C2': '0912-', 'D2': '-678'},
        wrong=[({'B2': '=LEFT(A2,4)&"***"&RIGHT(A2,3)'}, '沒把 - 算進去，會少掉兩個 -')]),
    '數北區有幾筆、賣了多少': dict(
        frag=['=COUNTIF(A:A,"北區")', '=SUMIF(A:A,"北區",C:C)', '參照報表上的地區格'],
        # 報表放在 E 欄（北區、南區、東區），F～I 是說明的兩種寫法
        t="""  | A    | B      | C    | D | E
1 | 地區 | 品項   | 金額 |   | 報表
2 | 北區 | tea    | 30   |   | 北區
3 | 南區 | coffee | 80   |   | 南區
4 | 北區 | cake   | 120  |   | 東區
5 | 東區 | tea    | 50   |   |
6 | 北區 | coffee | 100  |   |""",
        f=[('F2', '=COUNTIF(A:A,"北區")', []), ('G2', '=SUMIF(A:A,"北區",C:C)', []),
           ('H2', '=COUNTIF(A:A,E2)', ['H3', 'H4']), ('I2', '=SUMIF(A:A,E2,C:C)', ['I3', 'I4'])],
        want={'F2': '3', 'G2': '250', 'H2': '3', 'H3': '1', 'H4': '1', 'I2': '250', 'I3': '80', 'I4': '50'},
        wrong=[({'H2': '=COUNTIF(A:A,"北區")', 'I2': '=SUMIF(A:A,"北區",C:C)'}, '條件寫死「北區」往下拉，每一區都算成北區')]),
    '北區而且 100 元以上有幾筆': dict(
        frag=['=COUNTIFS(A:A,"北區",C:C,">=100")'],
        t=ORDERS,
        f=[('E2', '=COUNTIFS(A:A,"北區",C:C,">=100")', [])],
        want={'E2': '2'},
        wrong=[({'E2': '=COUNTIF(A:A,"北區")'}, '只有一個條件會把 30 元那筆也算進來'),
               ({'E2': '=COUNTIFS(A:A,"北區",C:C,">100")'}, '> 會漏掉剛好 100 元')]),
    '找出重複登記的 Email': dict(
        frag=['=COUNTIF(A:A,A2)', 'A2:A6 又沒加 $', '重複的會少算成 1'],
        t="""  | A
1 | Email
2 | amy@x.com
3 | ben@x.com
4 | amy@x.com
5 | cat@x.com
6 | ben@x.com""",
        f=[('B2', '=COUNTIF(A:A,A2)', ['B3', 'B4', 'B5', 'B6'])],
        want={'B2': '2', 'B3': '2', 'B4': '2', 'B5': '1', 'B6': '2'},
        # 沒加 $：B4 變成 =COUNTIF(A4:A8,A4)，上面那筆 amy 被擠出範圍 → 1
        wrong=[({'B2': '=COUNTIF(A2:A6,A2)'}, '範圍沒加 $ 往下拉，後面那筆重複的只數到 1')]),
    '用員工編號帶出部門': dict(
        frag=['XLOOKUP(編號, 人事表的編號欄, 部門欄)', 'VLOOKUP(編號, 人事表範圍, 3, FALSE)'],
        t="""  | A    | B      | C    | D | E
1 | 編號 | 姓名   | 部門 |   | 出勤編號
2 | E001 | 王小明 | 業務 |   | E003
3 | E002 | 李美   | 財務 |   | E001
4 | E003 | 陳大   | 研發 |   |""",
        f=[('F2', '=XLOOKUP(E2,$A$2:$A$4,$C$2:$C$4)', ['F3']), ('G2', '=VLOOKUP(E2,$A$2:$C$4,3,FALSE)', ['G3'])],
        want={'F2': '研發', 'F3': '業務', 'G2': '研發', 'G3': '業務'}),
    '兩份名單比對誰沒報名': dict(
        frag=['#N/A', 'IFNA', '「沒報名」'],
        t="""  | A    | B | C | D
1 | 全班 |   |   | 已報名
2 | Amy  |   |   | Cat
3 | Ben  |   |   | Amy
4 | Cat  |   |   |""",
        f=[('B2', '=IFNA(XLOOKUP(A2,$D$2:$D$3,$D$2:$D$3),"沒報名")', ['B3', 'B4'])],
        want={'B2': 'Amy', 'B3': '沒報名', 'B4': 'Cat'},
        wrong=[({'B2': '=XLOOKUP(A2,$D$2:$D$3,$D$2:$D$3)'}, '沒包 IFNA，Ben 會顯示 #N/A')]),
    '依訂單金額帶出運費': dict(
        frag=['=VLOOKUP(B2,$E$2:$F$4,2,TRUE)', '滿 0 元運費 100、滿 500 元運費 60、滿 1000 元運費 0', '例如 750 元', '也就是 500，運費 60'],
        t="""  | A    | B    | C    | D | E    | F
1 | 訂單 | 金額 | 運費 |   | 滿額 | 運費
2 | 1    | 750  |      |   | 0    | 100
3 | 2    | 499  |      |   | 500  | 60
4 | 3    | 500  |      |   | 1000 | 0
5 | 4    | 2300 |      |   |      |""",
        f=[('C2', '=VLOOKUP(B2,$E$2:$F$4,2,TRUE)', ['C3', 'C4', 'C5'])],
        want={'C2': '60', 'C3': '100', 'C4': '60', 'C5': '0'},
        wrong=[({'C2': '=VLOOKUP(B2,$E$2:$F$4,2,FALSE)'}, 'FALSE 找不到剛好 750，顯示 #N/A')]),
    '合約加 6 個月的到期日': dict(
        frag=['=EDATE(A2,6)', '2026/1/31', '1/31 加 1 個月是 2/28', '2026/1/31 加 180 天是 7/30，不是 7/31'],
        t="""  | A
1 | 簽約日
2 | 2026/1/31""",
        f=[('B2', '=EDATE(A2,6)', []), ('C2', '=EDATE(A2,1)', []), ('D2', '=A2+180', [])],
        want={'B2': '2026/7/31', 'C2': '2026/2/28', 'D2': '2026/7/30'},
        wrong=[({'B2': '=A2+180'}, '加 180 天不是剛好 6 個月')]),
    '算年資滿幾年': dict(
        frag=['=DATEDIF(A2,TODAY(),"y")', '直接相減得到的是天數'],
        # TODAY = 2026/12/14：2025/12/14 剛好滿 1 年、2025/12/15 還差一天
        t="""  | A
1 | 到職日
2 | 2020/3/1
3 | 2025/12/14
4 | 2025/12/15""",
        f=[('B2', '=DATEDIF(A2,TODAY(),"y")', ['B3', 'B4']), ('C2', '=TODAY()-A2', [])],
        want={'B2': '6', 'B3': '1', 'B4': '0', 'C2': '2479'},
        wrong=[({'B2': '=TODAY()-A2'}, '直接相減是天數')]),
    '5 個工作天內要回覆客戶': dict(
        frag=['=WORKDAY(A2,5)', '=WORKDAY(A2,5,$D$2:$D$5)', '2026/12/3 的期限是 2026/12/10', '變成 12/8', '46366'],
        # 2026/12/3 星期四；2026/12/21 星期一，中間的 12/25（星期五）列在假日欄；F2 用 N() 看 12/10 的日期序號
        t="""  | A          | B | C | D
1 | 收件日     |   |   | 國定假日
2 | 2026/12/3  |   |   | 2026/12/25
3 | 2026/12/21 |   |   |""",
        f=[('B2', '=WORKDAY(A2,5)', ['B3']), ('C2', '=WORKDAY(A2,5,$D$2:$D$5)', ['C3']), ('E2', '=A2+5', []), ('F2', '=N(B2)', [])],
        want={'B2': '2026/12/10', 'B3': '2026/12/28', 'C2': '2026/12/10', 'C3': '2026/12/29', 'E2': '2026/12/8', 'F2': '46366'},
        wrong=[({'B2': '=A2+5'}, '直接 +5 會把週六日也算進去'),
               ({'C2': '=WORKDAY(A2,5)'}, '沒給假日範圍，12/25 會被當成工作天')]),
    '地區 × 品項的業績交叉表': dict(none='說明的是樞紐分析表的操作（拖欄位），沒有公式'),
    '每月業績、還能只看某位業務': dict(none='說明的是樞紐分析表的操作（拖欄位、群組、篩選），沒有公式'),
    '看到合計就想知道是哪幾筆': dict(none='說明的是樞紐分析表的操作（在合計上點兩下看明細），沒有公式'),
    '撈出北區的所有訂單': dict(
        frag=['=FILTER(A2:C100,A2:A100="北區")'],
        t=ORDERS,
        f=[('E2', '=FILTER(A2:C100,A2:A100="北區")', [])],
        want={'E2': '北區 tea 30、北區 cake 120、北區 coffee 100'}),
    '不及格名單，分數低的排前面': dict(
        frag=['=SORT(FILTER(A2:B7,B2:B7<60),2,1)', '把 1 改成 -1', '用 < 不用 <=', '#CALC!', '"沒有"'],
        # Cat 剛好 60 分（及格）；不及格的順序故意和表格順序、姓名順序都不同
        t="""  | A    | B
1 | 姓名 | 分數
2 | Amy  | 55
3 | Ben  | 82
4 | Cat  | 60
5 | Dan  | 38
6 | Eve  | 47
7 | Finn | 91""",
        # J2、M2：沒有人不到 30 分時的 #CALC! 與第三個引數
        f=[('D2', '=SORT(FILTER(A2:B7,B2:B7<60),2,1)', []), ('G2', '=SORT(FILTER(A2:B7,B2:B7<60),2,-1)', []),
           ('J2', '=SORT(FILTER(A2:B7,B2:B7<30),2,1)', []), ('M2', '=FILTER(A2:B7,B2:B7<30,"沒有")', [])],
        want={'D2': 'Dan 38、Eve 47、Amy 55', 'G2': 'Amy 55、Eve 47、Dan 38', 'J2': '#CALC!', 'M2': '沒有'},
        wrong=[({'D2': '=FILTER(A2:B7,B2:B7<60)'}, '只有 FILTER，照原本表格的順序'),
               ({'D2': '=SORT(FILTER(A2:B7,B2:B7<60))'}, '沒寫依第 2 欄，會照姓名排'),
               ({'D2': '=SORT(FILTER(A2:B7,B2:B7<=60),2,1)'}, '<= 會把剛好 60 分的人也列進來')]),
    '列出不重複的客戶名單': dict(
        frag=['=UNIQUE(B2:B100)', '多出一個 0', '=UNIQUE(FILTER(B2:B100,B2:B100<>""))'],
        t="""  | A    | B
1 | 訂單 | 客戶
2 | 1    | Amy
3 | 2    | Ben
4 | 3    | Amy
5 | 4    | Cat""",
        # B6:B100 還沒填，UNIQUE 會把空白格當成一個值，顯示 0（Excel 也一樣）
        f=[('D2', '=UNIQUE(B2:B100)', []), ('E2', '=UNIQUE(FILTER(B2:B100,B2:B100<>""))', [])],
        want={'D2': 'Amy、Ben、Cat、0', 'E2': 'Amy、Ben、Cat'}),
}

def xl_sheet(c, over=None):
    grid, _ = parse(c['t'])
    cells = dict(grid)
    for cell, fml, to in c['f']:
        fml = (over or {}).get(cell, fml).replace('TODAY()', TODAY)
        cells[cell] = fml
        for d in to: cells[d] = shift(fml, cell, d)
    return cells

def check_xl(rec, err):
    for name in rec:
        if name not in XL_CASES: err.append(f'{name}：Excel 辨識模式題沒有公式檢查，請在 tools/check_rec.py 的 XL_CASES 補一筆')
    for name in XL_CASES:
        if name not in rec: err.append(f'{name}：XL_CASES 裡有、REC 裡找不到（改名了？）')
    jobs = []   # (名稱, 說明, 要比的格子)；一次交給 LibreOffice 算完
    sheets = []
    for name, c in XL_CASES.items():
        if name not in rec: continue
        why = rec[name][3]; both = rec[name][2] + '\n' + why   # frag 可以在題目（第 3 欄）或說明（第 4 欄）
        if 'none' in c:
            if re.search(r'=[A-Z]', why): err.append(f'{name}：標成沒有公式，但說明裡有公式，請補 f／want')
            else: print(f'✓ {name}：沒有公式（{c["none"]}）')
            continue
        fs = [f for _, f, _ in c['f']]
        for f in c['frag']:
            if f not in both: err.append(f'{name}：題目與說明裡找不到「{f}」（說明改了就要更新 XL_CASES）')
            elif f.startswith('=') and f not in why: err.append(f'{name}：說明裡找不到公式「{f}」')
            elif f.startswith('=') and f not in fs: err.append(f'{name}：說明寫的公式「{f}」沒有在 f 裡實際計算')
        for m in re.finditer(r'=[A-Z]+[0-9(&$*]', why):   # 說明裡每個看起來是公式的地方，都要被某個 frag 蓋到
            if not any(why.find(f) <= m.start() + 1 < why.find(f) + len(f) for f in c['frag'] if f in why):
                err.append(f'{name}：說明裡的公式「{why[m.start():m.start() + 30]}…」沒有列進 frag 實際計算')
        jobs.append((name, None)); sheets.append(xl_sheet(c))
        for over, why_wrong in c.get('wrong', []):
            jobs.append((name, why_wrong)); sheets.append(xl_sheet(c, over))
    if not sheets: return
    try: res = calc_many(sheets)
    except Exception as ex: err.append(f'Excel 辨識模式公式計算失敗：{ex}'); return
    ok = {}
    for (name, why_wrong), r in zip(jobs, res):
        want = XL_CASES[name]['want']
        diff = [f'{k} 得到 {r.get(k)!r}、預期 {v!r}' for k, v in want.items() if r.get(k) != v]
        if why_wrong is None:
            ok[name] = not diff
            if diff: err.append(f'{name}：說明的公式結果不對：' + '；'.join(diff[:5]))
        elif ok.get(name) and not diff:
            err.append(f'{name}：錯誤寫法（{why_wrong}）算出來和正解一樣，表格看不出差別')
    for name, good in ok.items():
        if good: print(f'✓ {name}：{len(XL_CASES[name]["want"])} 格、{len(XL_CASES[name].get("wrong", []))} 個錯誤寫法')

def norm(out, any_order):
    if out is None: return None
    lines = out.split('\n')
    return '\n'.join([lines[0]] + (sorted(lines[1:]) if any_order else lines[1:]))

def main():
    src = (root/'src/web.html').read_text()
    rec = [json.loads(m.group(1)) for m in re.finditer(r'^(\[".*\])(,|\];)$', src[src.index('const REC=['):src.index('const PB=[')], re.M)]
    xrec = {r[0]: r for r in rec if r[1].startswith('xl')}
    rec = {r[0]: r for r in rec if r[1].startswith('sql')}
    err = []
    only_xl = sys.argv[1:] == ['xl']   # python3 tools/check_rec.py xl：只檢查 Excel
    if only_xl: rec = {}
    for name in rec if not only_xl else []:
        if name not in CASES: err.append(f'{name}：SQL 辨識模式題沒有解法檢查，請在 tools/check_rec.py 的 CASES 補一筆')
    for name in CASES if not only_xl else []:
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
    check_xl(xrec, err)
    if err:
        print('❌ 辨識模式解法檢查失敗：\n  ' + '\n  '.join(err)); sys.exit(1)
    if not only_xl: print(f'SQL 辨識模式 {len(CASES)} 題的解法都用 LeetCode 範例實際執行過')
    print(f'Excel 辨識模式 {len(XL_CASES)} 題說明裡的公式都用 LibreOffice 實際算過')

if __name__ == '__main__': main()
