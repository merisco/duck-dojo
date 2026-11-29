#include <bits/stdc++.h>
using namespace std;

bool isValid(string s) {
    unordered_map<char, char> match = {{')', '('}, {']', '['}, {'}', '{'}};
    stack<char> st;
    for (char ch : s) {
        if (!match.count(ch)) st.push(ch);       // 左括號
        else {
            if (st.empty() || st.top() != match[ch]) return false;
            st.pop();
        }
    }
    return st.empty();
}

int main() {
    cout << boolalpha << isValid("({[]})") << " " << isValid("(]") << endl;
}