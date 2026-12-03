from pathlib import Path

import streamlit as st
from streamlit_folium import st_folium

from crashlens.geoprocessing import load_collisions, filter_collisions
from crashlens.visualization import create_collision_map

DATA_PATH = (Path(__file__).resolve().parents[1] / "src/crashlens/Seattle_Crashes_Cleaned.csv")

st.set_page_config(page_title="CrashLens", layout="wide")

@st.cache_data
def get_data():
    return load_collisions(DATA_PATH)

st.title("CrashLens")
st.caption("Explore historical traffic collisions in Seattle.")

df = get_data()

mode = st.radio("Transportation mode", ["All", "Walking", "Cycling", "Driving"], horizontal=True,)
filtered = filter_collisions(df, mode.lower())
st.metric("Mapped collisions", f"{len(filtered):,}")
m = create_collision_map(filtered)
st_folium(m, use_container_width=True, height=650, returned_objects=[], key="collision_map")
st.caption("Historical reported collision density, not collision risk.")