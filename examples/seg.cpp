#include <bits/stdc++.h>
using namespace std;

class NumArray {
    int n;
    // tr[node]：[l, r] 這一段的總和
    vector<int> tr;

    void build(vector<int>& a,
               int node, int l, int r) {
        if (l == r) {
            tr[node] = a[l];
            return;
        }
        int m = (l + r) / 2;
        int lc = 2 * node, rc = lc + 1;
        build(a, lc, l, m);
        build(a, rc, m + 1, r);
        tr[node] = tr[lc] + tr[rc];
    }

    void upd(int node, int l, int r,
             int i, int val) {
        if (l == r) {
            tr[node] = val;
            return;
        }
        int m = (l + r) / 2;
        int lc = 2 * node, rc = lc + 1;
        if (i <= m)
            upd(lc, l, m, i, val);
        else
            upd(rc, m + 1, r, i, val);
        tr[node] = tr[lc] + tr[rc];
    }

    int ask(int node, int l, int r,
            int ql, int qr) {
        if (qr < l || r < ql) return 0;
        if (ql <= l && r <= qr)
            return tr[node];
        int m = (l + r) / 2;
        int lc = 2 * node, rc = lc + 1;
        return ask(lc, l, m, ql, qr)
             + ask(rc, m + 1, r, ql, qr);
    }

public:
    NumArray(vector<int>& nums) {
        n = nums.size();
        tr.assign(4 * n, 0);
        build(nums, 1, 0, n - 1);
    }
    void update(int index, int val) {
        upd(1, 0, n - 1, index, val);
    }
    int sumRange(int left, int right) {
        return ask(1, 0, n - 1,
                   left, right);
    }
};

int main() {
    vector<int> nums = {1, 3, 5};
    NumArray obj(nums);
    cout << obj.sumRange(0, 2) << " ";
    obj.update(1, 2);
    cout << obj.sumRange(0, 2) << " ";
    // 只問一部分：[1, 2]、[0, 1]
    cout << obj.sumRange(1, 2) << " ";
    cout << obj.sumRange(0, 1) << endl;
}
