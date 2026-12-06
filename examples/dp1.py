def rob(nums):
    # prev2 = dp[i-2]，prev1 = dp[i-1]
    prev2 = prev1 = 0
    for x in nums:
        cur = max(prev1, prev2 + x)
        prev2, prev1 = prev1, cur
    return prev1

print(rob([2, 7, 9, 3, 1]))