#include <bits/stdc++.h>
using namespace std;

int rob(vector<int>& nums) {
    // prev2 = dp[i-2]，prev1 = dp[i-1]
    int prev2 = 0, prev1 = 0;
    for (int x : nums) {
        int cur = max(prev1, prev2 + x);
        prev2 = prev1;
        prev1 = cur;
    }
    return prev1;
}

int main() {
    vector<int> nums = {2, 7, 9, 3, 1};
    cout << rob(nums) << endl;
}