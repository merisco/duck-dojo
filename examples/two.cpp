#include <bits/stdc++.h>
using namespace std;

vector<int> twoSum(vector<int>& a, int target) {
    int l = 0, r = a.size() - 1;
    while (l < r) {
        int s = a[l] + a[r];
        if (s == target) return {l + 1, r + 1};
        if (s < target) l++;
        else r--;
    }
    return {};
}

int main() {
    vector<int> a = {2, 7, 11, 15};
    auto r = twoSum(a, 9);
    cout << "[" << r[0] << ", " << r[1] << "]" << endl;
}