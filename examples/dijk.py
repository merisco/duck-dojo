import heapq
import math

def network_delay_time(times, n, k):
    # 建圖：adj[u] 放 (v, w)
    adj = [[] for _ in range(n + 1)]
    for u, v, w in times:
        adj[u].append((v, w))
    dist = [math.inf] * (n + 1)
    dist[k] = 0
    pq = [(0, k)]  # (距離, 節點)
    while pq:
        d, u = heapq.heappop(pq)
        # 過期的紀錄：已有更短的，跳過
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            if d + w < dist[v]:
                dist[v] = d + w
                heapq.heappush(
                    pq, (dist[v], v))
    # 最晚收到的那一台；有收不到的就是 -1
    ans = max(dist[1:])
    return -1 if ans == math.inf else ans

a = [[2, 1, 1], [2, 3, 1], [3, 4, 1]]
b = [[1, 2, 1]]
print(network_delay_time(a, 4, 2),
      network_delay_time(b, 2, 2))
