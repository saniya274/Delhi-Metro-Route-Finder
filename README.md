# Delhi-Metro-Route-Finder
Delhi Metro Route Finder using A* Search Algorithm

# Delhi Metro Data (Member 1)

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
- Transfer edges are not included. Build them from `interchanges.csv`, linking stations through `hub`.
- Use a max speed of at least 100 km/h in the heuristic, so the Airport Express line stays admissible.

## Limitations
Interpolated and manual coordinates are estimates, good enough for a straight-line heuristic. Travel time and fares are not included.
