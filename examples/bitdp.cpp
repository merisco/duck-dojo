#include <bits/stdc++.h>
using namespace std;

class Solution {
public:
    int countArrangement(int n) {
        int full = 1 << n;
        // dp[mask]：用 mask 裡的數字，
        // 填好前 popcount(mask) 個位置
        // 有幾種排法
        vector<int> dp(full, 0);
        dp[0] = 1;
        for (int mask = 0; mask < full;
             mask++) {
            if (dp[mask] == 0) continue;
            // 下一個要填第幾個位置
            int pos = 1 +
                __builtin_popcount(mask);
            for (int k = 0; k < n; k++) {
                // 數字 k + 1 記在第 k 位
                int x = k + 1;
                int b = 1 << k;
                if (mask & b) continue;
                if (x % pos && pos % x)
                    continue;
                dp[mask | b] += dp[mask];
            }
        }
        return dp[full - 1];
    }
};

int main() {
    Solution sol;
    for (int n : {2, 3, 4, 6, 15})
        cout << sol.countArrangement(n)
             << " ";
    cout << endl;
}
