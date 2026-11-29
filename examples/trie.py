class Trie:
    def __init__(self):
        self.root = {}
    def insert(self, w):
        node = self.root
        for ch in w:
            node = node.setdefault(ch, {})
        node['$'] = True
    def _walk(self, w):
        node = self.root
        for ch in w:
            if ch not in node:
                return None
            node = node[ch]
        return node
    def search(self, w):
        node = self._walk(w)
        return node is not None and '$' in node
    def starts_with(self, w):
        return self._walk(w) is not None

t = Trie(); t.insert("apple")
print(t.search("apple"), t.search("app"), t.starts_with("app"))