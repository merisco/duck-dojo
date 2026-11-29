from collections import defaultdict

def length_of_longest_substring(s):
    cnt = defaultdict(int)
    l = best = 0
    for r, ch in enumerate(s):
        cnt[ch] += 1
        while cnt[ch] > 1:
            cnt[s[l]] -= 1
            l += 1
        best = max(best, r - l + 1)
    return best

print(length_of_longest_substring("abcabcbb"))