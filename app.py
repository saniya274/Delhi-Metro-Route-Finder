from pathlib import Path
import pandas as pd
import streamlit as st

from astar import find_route
from graph import build_graph, load_stations


from map_view import build_route_map
from ui_theme import get_line_color, inject_theme_css, line_badge_html

st.set_page_config(page_title="Delhi Metro Route Finder | A*", page_icon="🚇", layout="wide")
inject_theme_css()

DEFAULT_CSV_PATH = Path(__file__).parent / "data" / "stations.csv"

# Optional coordinate overrides without editing Member 1's CSV:
# {station_id: {"lat": ..., "lon": ...}}
COORD_OVERRIDES: dict[int, dict[str, float]] = {}


@st.cache_data
def load_stations_df(csv_source) -> pd.DataFrame:
    df = pd.read_csv(csv_source)
    df["station_id"] = df["station_id"].astype(int)
    df["station_name"] = df["station_name"].astype(str).str.strip()
    df["line"] = df["line"].astype(str).str.strip()
    df["branch"] = df["branch"].astype(str).str.strip()
    df["seq"] = df["seq"].astype(int)
    df["dist_km"] = df["dist_km"].astype(float)
    df["lat"] = df["lat"].astype(float)
    df["lon"] = df["lon"].astype(float)
    df["is_interchange"] = df["is_interchange"].astype(int)

    for sid, coords in COORD_OVERRIDES.items():
        mask = df["station_id"] == sid
        if mask.any():
            if "lat" in coords:
                df.loc[mask, "lat"] = float(coords["lat"])
            if "lon" in coords:
                df.loc[mask, "lon"] = float(coords["lon"])
            df.loc[mask, "coord_status"] = "override"
    return df


@st.cache_resource
def get_metro_backend(data_dir_str: str):
    data_path = Path(data_dir_str)
    graph = build_graph(data_dir=data_path)
    stations = load_stations(data_path / "stations.csv")
    return graph, stations


def run_route_search(source: str, destination: str) -> dict:
    if source == destination:
        return {
            "status": "same_station",
            "message": "Source and destination are identical. Choose two different stations.",
        }

    graph, stations = get_metro_backend(str(DEFAULT_CSV_PATH.parent))
    raw = find_route(graph, stations, source, destination)
    if not raw or not raw.get("found", False):
        return {
            "status": "not_found",
            "message": f"No route found between {source} and {destination}.",
        }
    return {"status": "ok", **raw}

def swap_stations() -> None:
    st.session_state["src_station"], st.session_state["dst_station"] = (
        st.session_state["dst_station"],
        st.session_state["src_station"],
    )


# ==============================================================================
# UI LAYOUT
# ==============================================================================
st.markdown(
    """
    <div class="hero-banner">
        <h2>🚇 Delhi Metro Route Finder</h2>
        <p>A* Shortest-Time Pathfinding • 285-Station Network UI</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- ADDED RIGHT HERE: File uploader fallback if stations.csv is not in data/ ---
if DEFAULT_CSV_PATH.exists():
    df = load_stations_df(str(DEFAULT_CSV_PATH))
else:
    st.warning(f"Dataset not found at `{DEFAULT_CSV_PATH}`. Upload Member 1's CSV below to test locally:")
    uploaded_csv = st.file_uploader("Upload stations CSV", type=["csv"])
    if uploaded_csv is None:
        st.stop()
    df = load_stations_df(uploaded_csv)
# -------------------------------------------------------------------------------

unique_stations = sorted(df["station_name"].unique().tolist())

default_src = "Kashmere Gate" if "Kashmere Gate" in unique_stations else unique_stations[0]
default_dst = "Dwarka Sector 21" if "Dwarka Sector 21" in unique_stations else unique_stations[-1]

if "src_station" not in st.session_state:
    st.session_state["src_station"] = default_src
if "dst_station" not in st.session_state:
    st.session_state["dst_station"] = default_dst

c_src, c_swap, c_dst = st.columns([5, 1, 5], vertical_alignment="bottom")
with c_src:
    source_station = st.selectbox("From Station", unique_stations, key="src_station")
with c_swap:
    st.button("⇄", help="Swap source and destination", use_container_width=True, on_click=swap_stations)
with c_dst:
    dest_station = st.selectbox("To Station", unique_stations, key="dst_station")

find_clicked = st.button("Find Best Route", type="primary", use_container_width=True)

tab_route, tab_network = st.tabs(["🧭 Route Finder & Map", "🗺️ Full 285-Station Network"])

with tab_route:

    if find_clicked:
        
        if not source_station or not dest_station:
            st.warning("Please select both source and destination stations.")
        else:
            outcome = run_route_search(source_station, dest_station)
        if outcome["status"] in ("same_station","not found"):
            st.warning(outcome["message"])
        elif outcome["status"] == "pending_backend":
            st.info(outcome["message"])
        else:
            st.divider()
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Est. Time", f"{outcome.get('total_time_min', '—')} min")
            m2.metric("Stops", outcome.get("stops", "—"))
            raw_ic = outcome.get("interchanges", 0)
            ic_count = len(raw_ic) if isinstance(raw_ic, (list, tuple, set)) else raw_ic
            m3.metric("Interchanges", ic_count)
            m4.metric("Nodes Explored", outcome.get("nodes_explored", "—"))

            left_col, right_col = st.columns([1.05, 1.15], gap="large")
            path = outcome.get("path", [])

            with left_col:
                st.markdown("#### 📍 Journey Timeline")
                for idx, (st_name, line_name) in enumerate(path):
                    if idx > 0 and path[idx - 1][0] == st_name and path[idx - 1][1] != line_name:
                        st.markdown(
                            f"<div class='transfer-banner'>🔄 Interchange at <b>{st_name}</b>: "
                            f"{path[idx - 1][1]} → {line_name}</div>",
                            unsafe_allow_html=True,
                        )
                    dot_color = get_line_color(line_name)
                    tag = " • Start" if idx == 0 else (" • Destination" if idx == len(path) - 1 else "")
                    st.markdown(
                        f"<div class='timeline-item'>"
                        f"<div class='timeline-left'>"
                        f"<span class='station-dot' style='background:{dot_color};'></span>"
                        f"<div><b>{idx + 1}. {st_name}</b><span style='color:#94a3b8;font-size:0.8rem;'>{tag}</span></div>"
                        f"</div>"
                        f"{line_badge_html(line_name)}"
                        f"</div>",
                        unsafe_allow_html=True,
                    )

            with right_col:
                st.markdown("#### 🛰️ Route Map")
                st.pydeck_chart(build_route_map(df, path), use_container_width=True)

with tab_network:
    st.pydeck_chart(build_route_map(df, []), use_container_width=True)
    st.markdown(
        "Official DMRC reference: "
        "[DMRC Network Map](https://delhimetrorail.com/network_map) • "
        "[DMRC / NMRC / NCRTC Map PDF](https://delhimetrorail.com/static/media/DMRC-NMRC-and-NCRTC-MAP-10.09.2026.165037e4.pdf)"
    )