#include <bits/stdc++.h>
using namespace std;

struct TreeNode {
    int val; TreeNode *left, *right;
    TreeNode(int v)
        : val(v), left(nullptr),
          right(nullptr) {}
};

// lo < node->val < hi 才合法
bool valid(TreeNode* node,
           long lo, long hi) {
    if (!node) return true;
    if (node->val <= lo ||
        node->val >= hi)
        return false;
    // 往左：上界變成自己
    // 往右：下界變成自己
    return valid(node->left,
                 lo, node->val) &&
           valid(node->right,
                 node->val, hi);
}

bool isValidBST(TreeNode* root) {
    return valid(root,
                 LONG_MIN, LONG_MAX);
}

int main() {
    //   2
    //  1 3
    TreeNode* a = new TreeNode(2);
    a->left = new TreeNode(1);
    a->right = new TreeNode(3);
    //   5
    //  1 4
    //   3 6
    TreeNode* b = new TreeNode(5);
    b->left = new TreeNode(1);
    b->right = new TreeNode(4);
    b->right->left = new TreeNode(3);
    b->right->right = new TreeNode(6);
    cout << boolalpha
         << isValidBST(a) << " "
         << isValidBST(b) << endl;
}
