
import streamlit as st

LINE_COLORS = {
    "Red": "#E53935",
    "Yellow": "#EAB308",
    "Blue": "#1E88E5",
    "Green": "#2E7D32",
    "Rapid Metro": "#00897B",
    "Violet": "#8E24AA",
    "Magenta": "#D81B60",
    "Pink": "#EC407A",
    "Aqua": "#00ACC1",
    "Gray": "#607D8B",
    "Orange": "#FB8C00",
}


def get_line_color(line_name: str) -> str:
    return LINE_COLORS.get(line_name, "#475569")


def hex_to_rgb(hex_color: str) -> list[int]:
    hex_color = hex_color.lstrip("#")
    return [int(hex_color[i : i + 2], 16) for i in (0, 2, 4)]


def line_badge_html(line_name: str) -> str:
    color = get_line_color(line_name)
    return f"<span class='line-pill' style='background:{color};'>{line_name}</span>"


def inject_theme_css() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            max-width: 1180px;
        }
        .hero-banner {
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 55%, #0d9488 100%);
            color: #f8fafc;
            padding: 1.35rem 1.6rem;
            border-radius: 16px;
            border: 1px solid rgba(255, 255, 255, 0.08);
            margin-bottom: 1.2rem;
        }
        .hero-banner h2 { margin: 0; font-size: 1.65rem; }
        .hero-banner p { margin: 0.3rem 0 0 0; color: #cbd5e1; font-size: 0.92rem; }

        .timeline-item {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0.72rem 1rem;
            margin-bottom: 0.45rem;
            border-radius: 12px;
            background: rgba(30, 41, 59, 0.72);
            border: 1px solid rgba(148, 163, 184, 0.18);
            color: #f1f5f9;
        }
        .timeline-left {
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }
        .station-dot {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            flex-shrink: 0;
            box-shadow: 0 0 0 3px rgba(255,255,255,0.12);
        }
        .transfer-banner {
            padding: 0.55rem 0.95rem;
            margin: 0.35rem 0 0.65rem 1.2rem;
            border-left: 3px dashed #f59e0b;
            background: rgba(245, 158, 11, 0.12);
            border-radius: 0 10px 10px 0;
            color: #fcd34d;
            font-size: 0.86rem;
            font-weight: 500;
        }
        .line-pill {
            color: #ffffff;
            font-size: 0.76rem;
            font-weight: 700;
            padding: 0.22rem 0.7rem;
            border-radius: 999px;
            letter-spacing: 0.02em;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )