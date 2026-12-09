def find_circle_num(g):
    n = len(g)
    parent = list(range(n))

    # 找根：路上的人直接改指向根
    def find(x):
        if parent[x] != x:
            parent[x] = find(parent[x])
        return parent[x]

    # 一開始 n 組，合併成功就少一組
    groups = n
    for i in range(n):
        for j in range(i + 1, n):
            if not g[i][j]:
                continue
            ri, rj = find(i), find(j)
            if ri != rj:
                parent[rj] = ri
                groups -= 1
    return groups

a = [[1, 1, 0],
     [1, 1, 0],
     [0, 0, 1]]
b = [[1, 0, 0],
     [0, 1, 0],
     [0, 0, 1]]
# 0-2、1-2、1-3、2-3 相連
c = [[1, 0, 1, 0],
     [0, 1, 1, 1],
     [1, 1, 1, 1],
     [0, 1, 1, 1]]
print(find_circle_num(a),
      find_circle_num(b),
      find_circle_num(c))
