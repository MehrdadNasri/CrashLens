""" Main entry point for the CrashLens Streamlit Interface. Specifies page modules and layout.
"""

import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Insight into Seattle Crash Data",
    layout="wide"
)

pg = st.navigation([
    st.Page("app_pages/home.py", title="Home"),
    st.Page("app_pages/dashboard.py", title="Dashboard"),
    st.Page("app_pages/heatmap_demo.py", title = "Heatmap")
])

pg.run()