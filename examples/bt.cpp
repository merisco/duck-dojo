#include <bits/stdc++.h>
using namespace std;

vector<vector<int>> res;
vector<int> path;

void bt(vector<int>& nums, int start) {
    res.push_back(path);
    for (int i = start; i < nums.size(); i++) {
        path.push_back(nums[i]);
        bt(nums, i + 1);
        path.pop_back();
    }
}

int main() {
    vector<int> nums = {1, 2, 3};
    bt(nums, 0);
    for (auto& s : res) {
        cout << "[";
        for (int i = 0; i < s.size(); i++) cout << (i ? "," : "") << s[i];
        cout << "] ";
    }
    cout << endl;
}