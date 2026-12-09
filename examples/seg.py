class NumArray:
    def __init__(self, nums):
        n = len(nums)
        self.n = n
        # tr[node]：[l, r] 這一段的總和
        self.tr = [0] * (4 * n)
        self._build(nums, 1, 0, n - 1)

    def _build(self, a, node, l, r):
        if l == r:
            self.tr[node] = a[l]
            return
        m = (l + r) // 2
        lc, rc = 2 * node, 2 * node + 1
        self._build(a, lc, l, m)
        self._build(a, rc, m + 1, r)
        self.tr[node] = (self.tr[lc]
                         + self.tr[rc])

    def _upd(self, node, l, r, i, val):
        if l == r:
            self.tr[node] = val
            return
        m = (l + r) // 2
        lc, rc = 2 * node, 2 * node + 1
        if i <= m:
            self._upd(lc, l, m, i, val)
        else:
            self._upd(rc, m + 1, r,
                      i, val)
        self.tr[node] = (self.tr[lc]
                         + self.tr[rc])

    def _ask(self, node, l, r, ql, qr):
        if qr < l or r < ql:
            return 0
        if ql <= l and r <= qr:
            return self.tr[node]
        m = (l + r) // 2
        lc, rc = 2 * node, 2 * node + 1
        s = self._ask(lc, l, m, ql, qr)
        s += self._ask(rc, m + 1, r,
                       ql, qr)
        return s

    def update(self, index, val):
        n = self.n
        self._upd(1, 0, n - 1,
                  index, val)

    def sumRange(self, left, right):
        n = self.n
        return self._ask(1, 0, n - 1,
                         left, right)

obj = NumArray([1, 3, 5])
print(obj.sumRange(0, 2), end=" ")
obj.update(1, 2)
print(obj.sumRange(0, 2), end=" ")
# 只問一部分：[1, 2]、[0, 1]
print(obj.sumRange(1, 2), end=" ")
print(obj.sumRange(0, 1))
