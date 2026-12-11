import streamlit as st
from pathlib import Path

from crashlens.data_processing import load_data
from crashlens.dashboard_ui import data_filter
from crashlens.dashboard_ui import road_user_row
from crashlens.dashboard_ui import severity_row
from crashlens.dashboard_ui import time_row
from crashlens.dashboard_ui import day_of_week_row

ROOT = Path(__file__).resolve().parents[1]

df = load_data(str(ROOT/"Data/Seattle_City_Crash_Data/Seattle_Crashes_with_weather.zip"))

###

st.set_page_config(layout="wide")

if 'clicked' not in st.session_state:
    st.session_state.clicked = False

def click_button():
    st.session_state.clicked = not st.session_state.clicked

def main_interface(df):
    st.header("Main Interface")
    st.dataframe(df, use_container_width=True)

def filter_interface():
    st.header("Data Settings")

    road_user_state = road_user_row()
    st.divider()
    severity_state = severity_row()
    st.divider()
    day_of_week_state = day_of_week_row()
    st.divider()
    st.markdown("**Time of Day**")
    time_state = time_row()
    #st.slider("",0,24,(9,17))

    return {
        "categorical": {"road_user": road_user_state,
                        "severity": severity_state,
                        "day_of_week": day_of_week_state},
        "numeric": {"time": time_state}
        #"weather": weather_row(),
    }

st.button("Statistics Overview", on_click=click_button)

if st.session_state.clicked:
    left_col, right_col = st.columns([0.5, 0.5], gap="large")

    with right_col:
            filter_state = filter_interface()
    
    with left_col:
        filtered_df = data_filter(df,filter_state)
        main_interface(filtered_df)

else:
    main_interface(df)