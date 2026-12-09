#include <bits/stdc++.h>
using namespace std;

vector<int> maxSlidingWindow(
        vector<int>& nums, int k) {
    // 存索引，對應的值由大到小
    deque<int> dq;
    vector<int> ans;
    int n = nums.size();
    for (int i = 0; i < n; i++) {
        int x = nums[i];
        // 比 x 小的，再也當不了最大值
        while (!dq.empty() &&
               nums[dq.back()] <= x)
            dq.pop_back();
        dq.push_back(i);
        // 隊頭已經滑出窗口
        if (dq.front() <= i - k)
            dq.pop_front();
        // 窗口還沒滿 k 個，先不記
        if (i < k - 1) continue;
        ans.push_back(nums[dq.front()]);
    }
    return ans;
}

int main() {
    auto show = [](vector<int> ans) {
        string sep = "";
        for (int x : ans) {
            cout << sep << x;
            sep = " ";
        }
        cout << endl;
    };
    vector<int> a = {1, 3, -1, -3,
                     5, 3, 6, 7};
    show(maxSlidingWindow(a, 3));
    // 遞減：隊頭會滑出窗口
    vector<int> b = {9, 8, 7, 1};
    show(maxSlidingWindow(b, 2));
}
