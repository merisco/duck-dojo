def single_number(nums):
    ans = 0
    for x in nums:
        ans ^= x
    return ans

print(single_number([4, 1, 2, 1, 2]))