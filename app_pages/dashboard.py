import streamlit as st
from pathlib import Path

from src.crashlens.data_processing import load_data

df = load_data("Seattle_Crashes_with_weather.zip")

###

st.set_page_config(layout="wide")

if 'clicked' not in st.session_state:
    st.session_state.clicked = False

def click_button():
    st.session_state.clicked = not st.session_state.clicked

def main_interface(df):
    st.header("Main Interface")
    st.dataframe(df, use_container_width=True)

def statistics_interface():
    st.header("Statistics Overview")
    st.write("Controls, notes, or chat go here.")

st.button("Statistics Overview", on_click=click_button)

if st.session_state.clicked:
    left_col, right_col = st.columns([0.5, 0.5], gap="large")

    with left_col:
        main_interface(df)

    with right_col:
        statistics_interface()

else:
    main_interface(df)