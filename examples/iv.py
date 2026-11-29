def merge(iv):
    iv.sort()
    res = []
    for s, e in iv:
        if res and s <= res[-1][1]:
            res[-1][1] = max(res[-1][1], e)
        else:
            res.append([s, e])
    return res

print(merge([[1, 3], [2, 6], [8, 10], [15, 18]]))