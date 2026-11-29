#include <bits/stdc++.h>
using namespace std;

struct ListNode {
    int val; ListNode* next;
    ListNode(int v) : val(v), next(nullptr) {}
};

ListNode* reverseList(ListNode* head) {
    ListNode* prev = nullptr;
    while (head) {
        ListNode* nxt = head->next;
        head->next = prev;
        prev = head;
        head = nxt;
    }
    return prev;
}

int main() {
    ListNode* head = nullptr;
    for (int v = 5; v >= 1; v--) {         // 建出 1→2→3→4→5
        ListNode* n = new ListNode(v); n->next = head; head = n;
    }
    for (ListNode* p = reverseList(head); p; p = p->next)
        cout << p->val << (p->next ? " → " : "\n");
}