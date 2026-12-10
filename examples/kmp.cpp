#include <bits/stdc++.h>
using namespace std;

class Solution {
public:
    int strStr(string haystack,
               string needle) {
        string& s = haystack;
        string& p = needle;
        int n = s.size(), m = p.size();
        // lps[i]：p[0..i] 的「開頭 = 結尾」
        // 最長有多長（不能是整段）
        vector<int> lps(m, 0);
        int k = 0;
        for (int i = 1; i < m; i++) {
            while (k > 0 && p[i] != p[k])
                k = lps[k - 1];
            if (p[i] == p[k]) k++;
            lps[i] = k;
        }
        // 拿 lps 在 s 裡找 p
        k = 0;
        for (int i = 0; i < n; i++) {
            while (k > 0 && s[i] != p[k])
                k = lps[k - 1];
            if (s[i] == p[k]) k++;
            if (k == m) return i - m + 1;
        }
        return -1;
    }
};

int main() {
    Solution sol;
    vector<pair<string, string>> tests
        = {{"sadbutsad", "sad"},
           {"leetcode", "leeto"},
           {"abababc", "ababc"},
           {"abba", "aba"}};
    for (auto& [s, p] : tests)
        cout << sol.strStr(s, p) << " ";
    cout << endl;
}
