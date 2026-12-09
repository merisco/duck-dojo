#include <bits/stdc++.h>
using namespace std;

vector<int> parent;

// 找根：路上的人直接改指向根
int find(int x) {
    if (parent[x] != x)
        parent[x] = find(parent[x]);
    return parent[x];
}

// 合併：已經同一組就回傳 false
bool unite(int a, int b) {
    int ra = find(a), rb = find(b);
    if (ra == rb) return false;
    parent[rb] = ra;
    return true;
}

int findCircleNum(
        vector<vector<int>>& g) {
    int n = g.size();
    parent.resize(n);
    iota(parent.begin(),
         parent.end(), 0);
    // 一開始 n 組，合併成功就少一組
    int groups = n;
    for (int i = 0; i < n; i++)
        for (int j = i + 1; j < n; j++)
            if (g[i][j] && unite(i, j))
                groups--;
    return groups;
}

int main() {
    vector<vector<int>> a = {
        {1, 1, 0},
        {1, 1, 0},
        {0, 0, 1}};
    vector<vector<int>> b = {
        {1, 0, 0},
        {0, 1, 0},
        {0, 0, 1}};
    // 0-2、1-2、1-3、2-3 相連
    vector<vector<int>> c = {
        {1, 0, 1, 0},
        {0, 1, 1, 1},
        {1, 1, 1, 1},
        {0, 1, 1, 1}};
    cout << findCircleNum(a) << " "
         << findCircleNum(b) << " "
         << findCircleNum(c) << endl;
}
