from collections import deque

def max_sliding_window(nums, k):
    # 存索引，對應的值由大到小
    dq = deque()
    ans = []
    for i, x in enumerate(nums):
        # 比 x 小的，再也當不了最大值
        while dq and nums[dq[-1]] <= x:
            dq.pop()
        dq.append(i)
        # 隊頭已經滑出窗口
        if dq[0] <= i - k:
            dq.popleft()
        if i >= k - 1:
            ans.append(nums[dq[0]])
    return ans

nums = [1, 3, -1, -3, 5, 3, 6, 7]
print(max_sliding_window(nums, 3))
# 遞減：隊頭會滑出窗口
b = [9, 8, 7, 1]
print(max_sliding_window(b, 2))
