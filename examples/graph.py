def num_islands(g):
    R, C = len(g), len(g[0])
    def dfs(r, c):
        if not (0 <= r < R and 0 <= c < C) or g[r][c] != '1':
            return
        g[r][c] = '0'
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            dfs(r + dr, c + dc)
    cnt = 0
    for r in range(R):
        for c in range(C):
            if g[r][c] == '1':
                cnt += 1
                dfs(r, c)
    return cnt

g = [list("11000"), list("11000"), list("00100"), list("00011")]
print(num_islands(g))