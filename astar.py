import heapq, time
from itertools import count
from collections import deque
from graph import station_nodes, make_heuristic

def _best_first(graph, starts, goals, h):
    """Generic A*. With h = 0 it is Dijkstra."""
    tie = count()                       # tie-breaker so heap never compares nodes
    g = {s: 0.0 for s in starts}
    came_from = {}                      # node -> (previous_node, line, cost)
    heap = [(h(s), next(tie), s) for s in starts]
    heapq.heapify(heap)
    closed = set()
    explored = 0

    while heap:
        f, _, cur = heapq.heappop(heap)
        if cur in closed:
            continue                    # stale heap entry
        if cur in goals:
            return cur, g, came_from, explored
        closed.add(cur)
        explored += 1
        for nxt, cost, line in graph[cur]:
            ng = g[cur] + cost
            if ng < g.get(nxt, float("inf")):
                g[nxt] = ng
                came_from[nxt] = (cur, line, cost)
                heapq.heappush(heap, (ng + h(nxt), next(tie), nxt))
    return None, g, came_from, explored


def _bfs(graph, starts, goals):
    """Fewest edges, ignores time. Used only for comparison."""
    came_from = {}
    seen = set(starts)
    q = deque(starts)
    explored = 0
    while q:
        cur = q.popleft()
        if cur in goals:
            return cur, came_from, explored
        explored += 1
        for nxt, cost, line in graph[cur]:
            if nxt not in seen:
                seen.add(nxt)
                came_from[nxt] = (cur, line, cost)
                q.append(nxt)
    return None, came_from, explored


def _build_result(goal, came_from, explored, runtime):
    if goal is None:
        return {"found": False, "nodes_explored": explored, "runtime_ms": runtime * 1000}
    path, segments = [goal], []
    node = goal
    while node in came_from:
        prev, line, cost = came_from[node]
        segments.append((prev, node, line, cost))
        path.append(prev)
        node = prev
    path.reverse(); segments.reverse()
    total = sum(s[3] for s in segments)
    transfers = sum(1 for s in segments if s[2] == "Transfer")
    rides = len(segments) - transfers
    return {
        "found": True,
        "path": path,                  # list of (station, line)
        "segments": segments,          # (from_node, to_node, line, minutes)
        "total_time_min": round(total, 2),
        "stops": rides,                # station-to-station hops
        "interchanges": transfers,
        "nodes_explored": explored,
        "runtime_ms": runtime * 1000,
    }


def find_route(graph, stations, source, destination, algo="astar"):
    starts = station_nodes(graph, source)        # raises on unknown names
    goals = set(station_nodes(graph, destination))
    t0 = time.perf_counter()
    if algo == "bfs":
        goal, came_from, explored = _bfs(graph, starts, goals)
    else:
        h = make_heuristic(graph, stations, destination) if algo == "astar" else (lambda n: 0)
        goal, _, came_from, explored = _best_first(graph, starts, goals, h)
    runtime = time.perf_counter() - t0
    return _build_result(goal, came_from, explored, runtime)
