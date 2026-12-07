class TreeNode:
    def __init__(self, val,
                 left=None, right=None):
        self.val = val
        self.left = left
        self.right = right

def is_valid_bst(root):
    # lo < node.val < hi 才合法
    def valid(node, lo, hi):
        if not node:
            return True
        if not (lo < node.val < hi):
            return False
        # 往左：上界變成自己
        # 往右：下界變成自己
        v = node.val
        L = valid(node.left, lo, v)
        R = valid(node.right, v, hi)
        return L and R
    inf = float('inf')
    return valid(root, -inf, inf)

#   2
#  1 3
a = TreeNode(2, TreeNode(1),
             TreeNode(3))
#   5
#  1 4
#   3 6
sub = TreeNode(4, TreeNode(3),
               TreeNode(6))
b = TreeNode(5, TreeNode(1), sub)
print(is_valid_bst(a),
      is_valid_bst(b))
