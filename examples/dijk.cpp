#include <bits/stdc++.h>
using namespace std;

using P = pair<int, int>;  // {距離, 節點}

int networkDelayTime(
        vector<vector<int>>& times,
        int n, int k) {
    // 建圖：adj[u] 放 {v, w}
    vector<vector<P>> adj(n + 1);
    for (auto& t : times)
        adj[t[0]].push_back(
            {t[1], t[2]});
    vector<int> dist(n + 1, INT_MAX);
    priority_queue<P, vector<P>,
                   greater<P>> pq;
    dist[k] = 0;
    pq.push({0, k});
    while (!pq.empty()) {
        auto [d, u] = pq.top();
        pq.pop();
        // 過期的紀錄：已有更短的，跳過
        if (d > dist[u]) continue;
        for (auto [v, w] : adj[u])
            if (d + w < dist[v]) {
                dist[v] = d + w;
                pq.push({dist[v], v});
            }
    }
    // 最晚收到的那一台；有收不到的就是 -1
    int ans = 0;
    for (int i = 1; i <= n; i++) {
        if (dist[i] == INT_MAX)
            return -1;
        ans = max(ans, dist[i]);
    }
    return ans;
}

int main() {
    vector<vector<int>> a = {
        {2, 1, 1}, {2, 3, 1}, {3, 4, 1}};
    vector<vector<int>> b = {{1, 2, 1}};
    cout << networkDelayTime(a, 4, 2)
         << " "
         << networkDelayTime(b, 2, 2)
         << endl;
}
