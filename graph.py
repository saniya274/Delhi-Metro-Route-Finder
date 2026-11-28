"""Graph and heuristic for the Delhi Metro route finder.

A node is a (station, line) tuple.
graph[node] = [(neighbour_node, cost_in_minutes, line), ...]
"""
import csv
import math
from pathlib import Path

TRANSFER_MIN = 5.0
TRANSFER = "Transfer"
AVG_SPEED_KMH = 33.0                 # assumed average, including halts
LINE_SPEED_KMH = {"Orange": 60.0}    # assumed: Airport Express is faster
DATA_DIR = Path(__file__).parent / "data"


def _rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def load_stations(path=DATA_DIR / "stations.csv"):
    """Return {station_name: (lat, lon)}."""
    return {r["station_name"]: (float(r["lat"]), float(r["lon"]))
            for r in _rows(path)}


def build_graph(data_dir=DATA_DIR, transfer_min=TRANSFER_MIN):
    """Build the adjacency list. Every track section runs both ways."""
    graph = {}

    for r in _rows(data_dir / "edges.csv"):
        line = r["line"]
        a, b = (r["from_station"], line), (r["to_station"], line)
        speed = LINE_SPEED_KMH.get(line, AVG_SPEED_KMH)
        cost = float(r["dist_km"]) / speed * 60
        graph.setdefault(a, []).append((b, cost, line))
        graph.setdefault(b, []).append((a, cost, line))

    # Interchanges: connect the different lines that share a hub
    hubs = {}
    for r in _rows(data_dir / "stations.csv"):
        hubs.setdefault(r["hub"], set()).add((r["station_name"], r["line"]))
    for nodes in hubs.values():
        for x in sorted(nodes):
            for y in sorted(nodes):
                if x[1] != y[1]:
                    graph[x].append((y, transfer_min, TRANSFER))
    return graph


def station_nodes(graph, station):
    """All (station, line) nodes for a station name."""
    nodes = sorted(n for n in graph if n[0] == station)
    if not nodes:
        raise ValueError(f"Unknown station: {station}")
    return nodes


def haversine_km(p, q):
    """Straight-line distance between two (lat, lon) points in km."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*p, *q))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def max_speed_km_per_min(graph, stations):
    """Fastest straight-line speed over any edge, transfers included."""
    return max(haversine_km(stations[a[0]], stations[b[0]]) / cost
               for a, edges in graph.items()
               for b, cost, _ in edges)


def make_heuristic(graph, stations, destination):
    """Return h(node): optimistic minutes from node to destination."""
    station_nodes(graph, destination)  # validates the name
    speed = max_speed_km_per_min(graph, stations)
    goal = stations[destination]

    def h(node):
        return haversine_km(stations[node[0]], goal) / speed

    return h
