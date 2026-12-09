#include <bits/stdc++.h>
using namespace std;

int lcs(string a, string b) {
    int m = a.size(), n = b.size();
    vector<vector<int>> dp(
        m + 1, vector<int>(n + 1, 0));
    for (int i = 1; i <= m; i++)
        for (int j = 1; j <= n; j++) {
            // 左上、上面、左邊
            int diag = dp[i - 1][j - 1];
            int up = dp[i - 1][j];
            int left = dp[i][j - 1];
            if (a[i - 1] == b[j - 1])
                dp[i][j] = diag + 1;
            else
                dp[i][j] = max(up, left);
        }
    return dp[m][n];
}

int main() {
    cout << lcs("abcde", "ace") << " "
         << lcs("aab", "abb") << endl;
}
