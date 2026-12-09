# crashlens.streamlit.app

import streamlit as st
from streamlit_folium import st_folium
import pandas as pd
import numpy as np
import os
from pathlib import Path

from crashlens.geoprocessing import load_collisions, filter_collisions
from crashlens.visualization import create_collision_map

""" st.set_page_config(
    page_title="Insight into Seattle Crash Data",
    layout="wide"
)

pg = st.navigation([
    st.Page("views/home.py", title="Home")
])

pg.run() """

if not os.getenv("CARTO_API_KEY"):
    os.environ["CARTO_API_KEY"] = st.secrets["CARTO_API_KEY"]

DATA_PATH = (Path(__file__).resolve().parents[1] / "src/crashlens/Seattle_Crashes_Cleaned.csv")

st.set_page_config(page_title="CrashLens", layout="wide", initial_sidebar_state="collapsed")
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1rem;
            padding-bottom: 0rem;
            padding-left: 1rem;
            padding-right: 1rem;
            max-width: 100%;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

@st.cache_data
def get_data():
    return load_collisions(DATA_PATH)

st.title("CrashLens")
st.caption("Explore historical traffic collisions in Seattle.")

df = get_data()

mode = st.radio("Transportation mode", ["All", "Walking", "Cycling", "Driving"], horizontal=True,)
filtered = filter_collisions(df, mode.lower())
st.metric("Mapped crashes", f"{len(filtered):,}")
m = create_collision_map(filtered)
st_folium(m, use_container_width=True, height=850, returned_objects=[], key="collision_map")
st.caption("Historical reported crash density, not risk.")