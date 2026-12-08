class Solution:
    def countArrangement(self, n):
        full = 1 << n
        # dp[mask]：用 mask 裡的數字，
        # 填好前 popcount(mask) 個位置
        # 有幾種排法
        dp = [0] * full
        dp[0] = 1
        for mask in range(full):
            if dp[mask] == 0:
                continue
            # 下一個要填第幾個位置
            done = bin(mask).count("1")
            pos = done + 1
            for k in range(n):
                # 數字 k + 1 記在第 k 位
                x, b = k + 1, 1 << k
                if mask & b:
                    continue
                if x % pos and pos % x:
                    continue
                dp[mask | b] += dp[mask]
        return dp[full - 1]

sol = Solution()
for n in [2, 3, 4, 6, 15]:
    ans = sol.countArrangement(n)
    print(ans, end=" ")
print()
