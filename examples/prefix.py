from collections import defaultdict

def subarray_sum(nums, k):
    # 前綴和 -> 出現次數
    cnt = defaultdict(int)
    cnt[0] = 1
    total = ans = 0
    for x in nums:
        total += x
        ans += cnt[total - k]
        cnt[total] += 1
    return ans

print(subarray_sum([1, 1, 1], 2))
