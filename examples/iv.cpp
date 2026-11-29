#include <bits/stdc++.h>
using namespace std;

vector<vector<int>> merge(vector<vector<int>>& iv) {
    sort(iv.begin(), iv.end());
    vector<vector<int>> res;
    for (auto& x : iv) {
        if (!res.empty() && x[0] <= res.back()[1])
            res.back()[1] = max(res.back()[1], x[1]);
        else res.push_back(x);
    }
    return res;
}

int main() {
    vector<vector<int>> iv = {{1,3}, {2,6}, {8,10}, {15,18}};
    for (auto& x : merge(iv)) cout << "[" << x[0] << "," << x[1] << "] ";
    cout << endl;
}