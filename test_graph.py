import heapq
from graph import *

stations = load_stations()
graph = build_graph()


def true_cost(destination):
    """Dijkstra backwards from the destination (graph is symmetric)."""
    dist = {n: 0.0 for n in station_nodes(graph, destination)}
    queue = [(0.0, n) for n in dist]
    while queue:
        d, node = heapq.heappop(queue)
        if d > dist[node]:
            continue
        for nxt, cost, _ in graph[node]:
            if d + cost < dist.get(nxt, float("inf")):
                dist[nxt] = d + cost
                heapq.heappush(queue, (d + cost, nxt))
    return dist


# every edge exists in both directions
for a, edges in graph.items():
    for b, cost, line in edges:
        assert (a, cost, line) in graph[b]

# interchange has one node per line
assert set(stations) == {name for name, _ in graph}
assert len(station_nodes(graph, "Yamuna Bank")) == 1   # branch, not a transfer
assert any(l == TRANSFER and n[0] == "Noida Sector 52"
           for n, _, l in graph[("Noida Sector 51", "Aqua")])
assert len(station_nodes(graph, "Rajiv Chowk")) == 2
assert len(station_nodes(graph, "Kashmere Gate")) == 3

for goal in stations:
    h = make_heuristic(graph, stations, goal)
    real = true_cost(goal)
    assert len(real) == len(graph), "network is not fully connected"
    for node, edges in graph.items():
        assert h(node) <= real[node] + 1e-9           # admissible
        for nxt, cost, _ in edges:
            assert h(node) <= cost + h(nxt) + 1e-9    # consistent

try:
    station_nodes(graph, "Rajiv Chock")
    raise AssertionError("misspelling accepted")
except ValueError:
    pass

print(f"All tests passed: {len(stations)} stations, {len(graph)} nodes")
