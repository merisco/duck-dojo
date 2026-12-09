#include <bits/stdc++.h>
using namespace std;

bool canPartition(vector<int>& nums) {
    int sum = 0;
    for (int x : nums) sum += x;
    // 總和是奇數，不可能分成一樣的兩半
    if (sum % 2 == 1) return false;
    int half = sum / 2;
    // dp[c]：能不能挑一些數，和剛好是 c
    vector<bool> dp(half + 1, false);
    // 什麼都不挑，和是 0
    dp[0] = true;
    for (int x : nums)
        // 倒著跑：每個數只能用一次
        for (int c = half; c >= x; c--)
            dp[c] = dp[c] || dp[c - x];
    return dp[half];
}

int main() {
    vector<int> a = {1, 5, 11, 5};
    vector<int> b = {1, 2, 3, 5};
    vector<int> c = {2, 6};
    cout << boolalpha
         << canPartition(a) << " "
         << canPartition(b) << " "
         << canPartition(c) << endl;
}
