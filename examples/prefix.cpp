#include <bits/stdc++.h>
using namespace std;

int subarraySum(vector<int>& nums,
                int k) {
    // 前綴和 → 出現過幾次
    unordered_map<int, int> cnt;
    cnt[0] = 1;
    int sum = 0, ans = 0;
    for (int x : nums) {
        sum += x;
        if (cnt.count(sum - k))
            ans += cnt[sum - k];
        cnt[sum]++;
    }
    return ans;
}

int main() {
    vector<int> nums = {1, 1, 1};
    cout << subarraySum(nums, 2) << endl;
}
