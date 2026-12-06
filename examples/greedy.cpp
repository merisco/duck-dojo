#include <bits/stdc++.h>
using namespace std;

int maxSubArray(vector<int>& nums) {
    int cur = nums[0], best = nums[0];
    int n = nums.size();
    for (int i = 1; i < n; i++) {
        int x = nums[i];
        cur = max(x, cur + x);
        best = max(best, cur);
    }
    return best;
}

int main() {
    vector<int> nums = {-2, 1, -3, 4,
                        -1, 2, 1, -5, 4};
    cout << maxSubArray(nums) << endl;
}