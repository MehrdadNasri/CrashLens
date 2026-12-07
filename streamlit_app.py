# crashlens.streamlit.app

import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(
    page_title="Insight into Seattle Crash Data",
    layout="wide"
)

pg = st.navigation([
    st.Page("views/home.py", title="Home")
])

pg.run()