def lcs(a, b):
    m, n = len(a), len(b)
    dp = [[0] * (n + 1)
          for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            # 左上、上面、左邊
            diag = dp[i - 1][j - 1]
            up = dp[i - 1][j]
            left = dp[i][j - 1]
            if a[i - 1] == b[j - 1]:
                dp[i][j] = diag + 1
            else:
                dp[i][j] = max(up, left)
    return dp[m][n]

print(lcs("abcde", "ace"),
      lcs("aab", "abb"))
