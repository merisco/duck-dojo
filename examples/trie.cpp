#include <bits/stdc++.h>
using namespace std;

class Trie {
    struct Node { Node* ch[26] = {}; bool end = false; };
    Node* root = new Node();
    Node* walk(const string& w) {
        Node* p = root;
        for (char c : w) {
            if (!p->ch[c - 'a']) return nullptr;
            p = p->ch[c - 'a'];
        }
        return p;
    }
public:
    void insert(string w) {
        Node* p = root;
        for (char c : w) {
            if (!p->ch[c - 'a']) p->ch[c - 'a'] = new Node();
            p = p->ch[c - 'a'];
        }
        p->end = true;
    }
    bool search(string w) { Node* p = walk(w); return p && p->end; }
    bool startsWith(string w) { return walk(w) != nullptr; }
};

int main() {
    Trie t; t.insert("apple");
    cout << boolalpha << t.search("apple") << " "
         << t.search("app") << " " << t.startsWith("app") << endl;
}