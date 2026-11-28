# Delhi-Metro-Route-Finder
Delhi Metro Route Finder using A* Search Algorithm

# Delhi Metro Data (Member 1 - Saniya)

Cleaned Delhi Metro network data for the A* route finder.
Source: Kaggle "Delhi Metro Dataset" (arunjangir245), 285 rows.

## Files
| File | Description |
|---|---|
| `stations.csv` | One row per station per line (graph nodes, lat/lon for the heuristic) |
| `edges.csv` | Consecutive stations on each line, with track distance (`dist_km`) |
| `interchanges.csv` | The 25 interchange hubs and the lines that meet there |
| `coord_overrides.csv` | Coordinates entered by hand for 18 stations |
|  notebook-`delhi_metro_data_cleaning.ipynb` | Cleaning code (Colab notebook has step-by-step notes) |

## Key columns
- `stations.csv`: `station_name`, `line`, `branch` (main / Vaishali / Kirti Nagar), `seq` (order on the line), `dist_km` (cumulative), `lat`, `lon`, `hub`, `is_interchange`, `coord_status` (ok / interpolated / copied_from_other_line / manual).
- `edges.csv`: `from_station`, `to_station`, `line`, `branch`, `dist_km`, `warn` (1 = coordinates look slightly off).

## What was cleaned
- Removed `[Conn: ...]` and `(First/last station)` text from station names.
- Fixed line names (`Voilet` to Violet) and made the two branch labels branches of Blue and Green.
- Grouped interchanges into hubs, including two with different names on each line (Dhaula Kuan / Durgabai Deshmukh South Campus, Noida Sector 51/52).
- Found 44 bad coordinates (placeholders, outside Delhi-NCR, impossible distances): 3 copied from another line, 23 interpolated, 18 looked up in Google Maps.

**Result:** 285 rows, 257 unique stations, 25 interchange hubs, 272 edges.

## Scope and cost function (Step 1)
- **Best route:** least travel time. Time = track distance / average metro speed, plus a penalty of about 5 minutes for each interchange.
- **Features:** source and destination input, station-by-station route, number of stops, number of interchanges, total time, and the line for each segment. Fare is optional.
- **Data provided:** distances between stations (not times), so travel time is calculated from distance. The average speed is set in the cost function by the graph module.

## Notes for the graph module
- Use `(station_name, line)` as nodes. Yamuna Bank and Ashok Park Main appear on both a main line and its branch. They are one station, so no transfer penalty.
- Transfer edges are not included. `graph.py` builds them using the `hub` column in `stations.csv`.
- The heuristic's max speed is calculated from the data (about 72 km/h), which keeps it admissible for all lines, including Airport Express.

## Limitations
Interpolated and manual coordinates are estimates, good enough for a straight-line heuristic. Travel time and fares are not included.



# Graph and Heuristic (Member 2 - Tanmayi Bandaru)

This module (`graph.py`) turns the cleaned data into a weighted graph and provides the heuristic for A* (Steps 3 and 4).

## Graph design
- Each node is a `(station_name, line)` pair, so an interchange has one node per line.
- The graph is an adjacency list: `graph[node] = [(next_node, minutes, line), ...]`.
- Every track section can be travelled in both directions.
- Network size: 259 station names, 283 nodes and 598 directed edges (544 ride, 54 transfer).
- Yamuna Bank and Ashok Park Main join a main line to its branch with no transfer penalty.

## Cost function
- Ride time (minutes) = distance (km) / speed (km/h) × 60.
- Assumed speed: 33 km/h for all lines except Orange (Airport Express), which uses 60 km/h.
- Changing lines costs 5 minutes and is labelled `Transfer`.
- Interchanges are linked using the `hub` column, which also covers stations with two names (Noida Sector 51/52 and Dhaula Kuan).

## Heuristic
- h(n) = haversine distance from n to the destination / maximum effective speed.
- The maximum effective speed is calculated from all edges (about 72 km/h).
- No edge covers straight-line distance faster than this, so the heuristic is admissible and consistent.

## Functions
| Function | Purpose |
|---|---|
| `load_stations()` | Returns the coordinates of each station |
| `build_graph()` | Builds the adjacency list |
| `station_nodes(graph, name)` | Returns all nodes for a station; rejects unknown names |
| `haversine_km(p, q)` | Straight-line distance between two points |
| `make_heuristic(graph, stations, destination)` | Returns h(node) |

## Usage
```python
from graph import *

stations = load_stations()
graph = build_graph()
starts = station_nodes(graph, "Rajiv Chowk")
goals = station_nodes(graph, "Mandi House")
h = make_heuristic(graph, stations, "Mandi House")
```
A* should start from all start nodes at cost 0 and stop at any goal node.

## Testing
Run `python test_graph.py`. It checks two-way edges, interchanges, network connectivity, rejection of a misspelled name, and that the heuristic is admissible and consistent for every destination.

## Limitations
- Speeds and transfer time are estimates, not official timings.
- Waiting time at the starting station is not included.
- Some coordinates are estimated, which can affect how efficient the heuristic is.
  

# Search Algorithms (Member 3 - Sharvi)

This module (`astar.py`) finds routes on the graph from `graph.py` using A*, Dijkstra and BFS, and compares them (Steps 5 and 6).

## Algorithms
- **A\*** uses f(n) = g(n) + h(n), with h from `make_heuristic` (haversine distance / max speed). Because h is admissible and consistent, A* returns the least-time route.
- **Dijkstra** runs the same code as A* with h = 0, so the comparison is fair.
- **BFS** finds the route with the fewest edges and ignores travel time. It is included only for comparison and is not optimal for time.
- Search starts from **all** nodes of the source station at cost 0 and stops at **any** node of the destination station.
- A closed set is used, which is safe because the heuristic is consistent.
- A counter is used as a heap tie-breaker so `heapq` never compares nodes when f values are equal.

## Functions
| Function | Purpose |
|---|---|
| `find_route(graph, stations, source, destination, algo="astar")` | Main entry point. `algo` is `"astar"`, `"dijkstra"` or `"bfs"` |
| `_best_first(graph, starts, goals, h)` | Generic A* (Dijkstra when h = 0) |
| `_bfs(graph, starts, goals)` | Breadth-first search |
| `_build_result(...)` | Rebuilds the path and computes the summary |

## Usage
```python
from graph import *
from astar import find_route

stations = load_stations()
graph = build_graph()
result = find_route(graph, stations, "Rajiv Chowk", "Mandi House")

if result["found"]:
    print(result["total_time_min"], result["stops"], result["interchanges"])
    for a, b, line, minutes in result["segments"]:
        print(f"{a[0]} -> {b[0]} [{line}] {minutes:.1f} min")
```
An unknown or misspelled station name raises an error from `station_nodes`, so the UI should wrap the call in `try/except`.

## Result dictionary
| Key | Meaning |
|---|---|
| `found` | `True` if a route exists |
| `path` | List of `(station, line)` nodes from source to destination |
| `segments` | List of `(from_node, to_node, line, minutes)`; `line` is `"Transfer"` for a line change |
| `total_time_min` | Total time in minutes, including transfer penalties |
| `stops` | Number of station-to-station rides |
| `interchanges` | Number of line changes |
| `nodes_explored` | Nodes expanded by the search |
| `runtime_ms` | Search time in milliseconds |

If `found` is `False`, only `nodes_explored` and `runtime_ms` are present.

## Comparison results
Tested on 102 station pairs (2 fixed pairs and 100 random pairs, seed 42). Runtime is the average of 10 runs per pair. Full data is in `comparison_results.csv` and the chart is `nodes_explored.png`.

| Metric | A* | Dijkstra | BFS |
|---|---|---|---|
| Avg nodes explored | 100.7 | 142.3 | 141.7 |
| Avg runtime (ms) | 0.98 | 0.21 | 0.08 |

- A* and Dijkstra gave the same travel time on all 102 routes, which confirms A* is optimal.
- A* explores about **29% fewer nodes** than Dijkstra.
- BFS gave a slower route on about **24.5%** of pairs, because it minimizes edges, not minutes.
- On this small graph (283 nodes), A* is not faster in runtime. The haversine calculation at each node costs more than the nodes it saves. The benefit would grow on larger networks.

## Limitations
- Runtime differences are small (under 1 ms), so they are sensitive to the machine.
- Times depend on Member 2's assumed speeds and the 5-minute transfer penalty, not official DMRC timings.
- Waiting time at the starting station is not included.
