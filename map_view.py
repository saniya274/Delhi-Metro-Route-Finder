import pandas as pd
import pydeck as pdk
from ui_theme import get_line_color, hex_to_rgb

CARTO_DARK_STYLE = "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json"


def _find_station_row(df: pd.DataFrame, st_name: str, line_name: str | None = None):
    if line_name:
        match = df[(df["station_name"] == st_name) & (df["line"] == line_name)]
        if not match.empty:
            return match.iloc[0]
    match = df[df["station_name"] == st_name]
    return match.iloc[0] if not match.empty else None


def _build_network_line_paths(df: pd.DataFrame) -> list[dict]:
    """Soft highlighter-style lines across each (line, branch) ordered by seq."""
    valid = df.dropna(subset=["lat", "lon"]).sort_values(["line", "branch", "seq"])
    line_features = []

    for (line_name, branch_name), grp in valid.groupby(["line", "branch"], sort=False):
        coords = []
        for _, row in grp.iterrows():
            pt = [float(row["lon"]), float(row["lat"])]
            if not coords or coords[-1] != pt:
                coords.append(pt)

        if len(coords) >= 2:
            rc = hex_to_rgb(get_line_color(str(line_name)))
            line_features.append(
                {
                    "path": coords,
                    "r": rc[0],
                    "g": rc[1],
                    "b": rc[2],
                    "a": 110,  # translucent highlighter feel
                    "line": str(line_name),
                    "branch": str(branch_name),
                }
            )

    return line_features



def build_route_map(
    df: pd.DataFrame,
    path: list[tuple[str, str]],
    selected_src: str | None = None,
    selected_dst: str | None = None,
) -> pdk.Deck:
    has_route = bool(path) and len(path) >= 2
    layers = []

    # 1. Soft highlighter network lines
    network_lines = _build_network_line_paths(df)
    if network_lines:
        layers.append(
            pdk.Layer(
                "PathLayer",
                data=pd.DataFrame(network_lines),
                get_path="path",
                get_color=["r", "g", "b", "a"],
                width_scale=8,
                width_min_pixels=2,
                pickable=True,
            )
        )

    # 2. Subtle station dots
    all_stations = df[["station_name", "line", "lat", "lon"]].dropna(subset=["lat", "lon"]).copy()
    rgbs = all_stations["line"].map(lambda l: hex_to_rgb(get_line_color(str(l))))
    all_stations["r"] = rgbs.map(lambda c: c[0] if isinstance(c, (list, tuple)) and len(c) >= 3 else 148)
    all_stations["g"] = rgbs.map(lambda c: c[1] if isinstance(c, (list, tuple)) and len(c) >= 3 else 163)
    all_stations["b"] = rgbs.map(lambda c: c[2] if isinstance(c, (list, tuple)) and len(c) >= 3 else 184)
    all_stations["a"] = 100 if has_route else 165

    layers.append(
        pdk.Layer(
            "ScatterplotLayer",
            data=all_stations,
            get_position=["lon", "lat"],
            get_fill_color=["r", "g", "b", "a"],
            get_radius=120,
            radius_min_pixels=3,
            radius_max_pixels=6,
            pickable=True,
        )
    )

    # 3. Highlight selected From / To stations clearly
    selected_rows = []
    if selected_src:
        r_src = _find_station_row(df, selected_src)
        if r_src is not None:
            selected_rows.append(
                {
                    "station_name": f"FROM: {selected_src}",
                    "line": str(r_src["line"]),
                    "branch": "Selected Source",
                    "lon": float(r_src["lon"]),
                    "lat": float(r_src["lat"]),
                    "r": 0,
                    "g": 255,
                    "b": 140,
                    "a": 255,
                }
            )
    if selected_dst:
        r_dst = _find_station_row(df, selected_dst)
        if r_dst is not None:
            selected_rows.append(
                {
                    "station_name": f"TO: {selected_dst}",
                    "line": str(r_dst["line"]),
                    "branch": "Selected Destination",
                    "lon": float(r_dst["lon"]),
                    "lat": float(r_dst["lat"]),
                    "r": 255,
                    "g": 64,
                    "b": 129,
                    "a": 255,
                }
            )

    if selected_rows:
        layers.append(
            pdk.Layer(
                "ScatterplotLayer",
                data=pd.DataFrame(selected_rows),
                get_position=["lon", "lat"],
                get_fill_color=["r", "g", "b", "a"],
                get_line_color=[255, 255, 255, 255],
                line_width_min_pixels=2,
                stroked=True,
                get_radius=360,
                radius_min_pixels=7,
                radius_max_pixels=14,
                pickable=True,
            )
        )

    # 4. Active route PathLayer + Start-to-End ArcLayer (when path is provided)
    path_coords: list[list[float]] = []
    if path:
        for st_name, line_name in path:
            row = _find_station_row(df, st_name, line_name)
            if row is not None:
                coord = [float(row["lon"]), float(row["lat"])]
                if not path_coords or path_coords[-1] != coord:
                    path_coords.append(coord)

    if len(path_coords) >= 2:
        segment_rows = []
        valid_steps = []
        for st_name, line_name in path:
            row = _find_station_row(df, st_name, line_name)
            if row is not None:
                coord = [float(row["lon"]), float(row["lat"])]
                if not valid_steps or valid_steps[-1]["coord"] != coord:
                    valid_steps.append(
                        {"name": st_name, "line": str(line_name), "coord": coord}
                    )

        for i in range(len(valid_steps) - 1):
            s1, s2 = valid_steps[i], valid_steps[i + 1]
            seg_line = s2["line"] if s1["line"] == "Transfer" else s1["line"]
            rc = hex_to_rgb(get_line_color(seg_line))
            segment_rows.append(
                {
                    "path": [s1["coord"], s2["coord"]],
                    "r": rc[0],
                    "g": rc[1],
                    "b": rc[2],
                    "a": 255,
                    "line": seg_line,
                    "branch": f"{s1['name']} -> {s2['name']}",
                }
            )

        if segment_rows:
            seg_df = pd.DataFrame(segment_rows)
            # Dark border underneath so the highlighted route stands out cleanly
            layers.append(
                pdk.Layer(
                    "PathLayer",
                    data=seg_df,
                    get_path="path",
                    get_color=[15, 23, 42, 235],
                    width_scale=22,
                    width_min_pixels=8,
                    cap_rounded=True,
                    joint_rounded=True,
                )
            )
            # Line-colored highlighted path on top
            layers.append(
                pdk.Layer(
                    "PathLayer",
                    data=seg_df,
                    get_path="path",
                    get_color=["r", "g", "b", "a"],
                    width_scale=15,
                    width_min_pixels=5,
                    cap_rounded=True,
                    joint_rounded=True,
                    pickable=True,
                )
            )
        center_lon = sum(pt[0] for pt in path_coords) / len(path_coords)
        center_lat = sum(pt[1] for pt in path_coords) / len(path_coords)
        zoom = 11.2
    else:
        center_lon, center_lat, zoom = 77.2090, 28.6139, 10.5

    return pdk.Deck(
        map_style=CARTO_DARK_STYLE,
        layers=layers,
        initial_view_state=pdk.ViewState(
            latitude=center_lat,
            longitude=center_lon,
            zoom=zoom,
            pitch=25,
        ),
        tooltip=True
    )