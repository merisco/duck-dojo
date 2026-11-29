def is_valid(s):
    match = {')': '(', ']': '[', '}': '{'}
    st = []
    for ch in s:
        if ch not in match:            # 左括號
            st.append(ch)
        elif not st or st.pop() != match[ch]:
            return False
    return not st

print(is_valid("({[]})"), is_valid("(]"))