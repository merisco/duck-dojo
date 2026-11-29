class ListNode:
    def __init__(self, val, next=None):
        self.val, self.next = val, next

def reverse_list(head):
    prev = None
    while head:
        head.next, prev, head = prev, head, head.next
    return prev

head = None
for v in range(5, 0, -1):          # 建出 1→2→3→4→5
    head = ListNode(v, head)
out, p = [], reverse_list(head)
while p:
    out.append(str(p.val)); p = p.next
print(" → ".join(out))