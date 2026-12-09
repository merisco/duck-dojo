def can_partition(nums):
    total = sum(nums)
    # 總和是奇數，不可能分成一樣的兩半
    if total % 2 == 1:
        return False
    half = total // 2
    # dp[c]：能不能挑一些數，和剛好是 c
    dp = [False] * (half + 1)
    # 什麼都不挑，和是 0
    dp[0] = True
    for x in nums:
        # 倒著跑：每個數只能用一次
        for c in range(half, x - 1, -1):
            dp[c] = dp[c] or dp[c - x]
    return dp[half]

print(can_partition([1, 5, 11, 5]),
      can_partition([1, 2, 3, 5]),
      can_partition([2, 6]))
