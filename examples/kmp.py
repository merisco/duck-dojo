class Solution:
    def strStr(self, haystack, needle):
        s, p = haystack, needle
        m = len(p)
        # lps[i]：p[0..i] 的「開頭 = 結尾」
        # 最長有多長（不能是整段）
        lps = [0] * m
        k = 0
        for i in range(1, m):
            while k > 0 and p[i] != p[k]:
                k = lps[k - 1]
            if p[i] == p[k]:
                k += 1
            lps[i] = k
        # 拿 lps 在 s 裡找 p
        k = 0
        for i in range(len(s)):
            while k > 0 and s[i] != p[k]:
                k = lps[k - 1]
            if s[i] == p[k]:
                k += 1
            if k == m:
                return i - m + 1
        return -1

sol = Solution()
tests = [("sadbutsad", "sad"),
         ("leetcode", "leeto"),
         ("abababc", "ababc"),
         ("abba", "aba")]
for s, p in tests:
    print(sol.strStr(s, p), end=" ")
print()
