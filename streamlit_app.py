# crashlens.streamlit.app

import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Insight into Seattle Crash Data",
    layout="wide"
)

pg = st.navigation([
    st.Page("app_pages/home.py", title="Home"),
    st.Page("app_pages/dashboard.py", title="Dashboard"),
    st.Page("app_pages/heatmap_demo.py", title = "Heatmap"),
    st.Page("app_pages/route_map_demo.py", title="Routemap")
])

pg.run()