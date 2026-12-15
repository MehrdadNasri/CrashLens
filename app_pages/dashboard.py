import streamlit as st
from streamlit_adjustable_columns import adjustable_columns
from pathlib import Path

from crashlens.data import load_collisions

from crashlens.route_ui import route_map_interface

from crashlens.dashboard_ui import data_filter
from crashlens.dashboard_ui import road_user_row
from crashlens.dashboard_ui import severity_row
from crashlens.dashboard_ui import time_row
from crashlens.dashboard_ui import day_of_week_row

from crashlens.dashboard_ui import route_overview
from crashlens.dashboard_ui import temporal_interface
from crashlens.dashboard_ui import severity_interface
from crashlens.dashboard_ui import weather_interface

from crashlens import analyzing_routes as ar
from crashlens import visualizing_route_stats as vr 


df = load_collisions()


##### REMOVE THE FOLLOWING CODE ONCE GET THE ROUTE ID INFORMATION #####
# The following code creates temporary route IDs and randomly assigns them to crashes in the dataset
import numpy as np
import pandas as pd 

incidents_df = df.copy()
random_number_generator = np.random.default_rng(42)
routes = ["A", "B", "C"]

#creating a temporary routes_df 
routes_df = pd.DataFrame({
    "Route_ID": routes,
    "Distance": random_number_generator.uniform(3, 6, size=len(routes)).round(2),
    "estimated time": random_number_generator.integers(15, 30, size=len(routes))
})

#this randomly selects 500 collisions from the incidents_df and assigning some collisiosn to the 3 routes 
incidents_df = incidents_df.sample(n=500, random_state=42).copy()
incidents_df = incidents_df.rename(columns={"INCKEY": "Incident_ID", "longitude": "lon", "latitude": "lat"})
incidents_df["Route_ID"] = random_number_generator.choice(routes, size=len(incidents_df), p=[0.5, 0.3, 0.2])
incidents_df = incidents_df.reset_index(drop=True)

##### END OF TEMPORARY CODE TO REMOVE/REPLACE ##### 


st.set_page_config(layout="wide")

if 'clicked' not in st.session_state:
    st.session_state.clicked = False

def click_button():
    st.session_state.clicked = not st.session_state.clicked

def route_map():
    routes = route_map_interface(api_key=st.secrets["ORS_API_KEY"], height=700)

    if routes is not None:
        st.dataframe(routes.drop(columns="geometry"))

#This function would be changed to show the Route Selection on a map (Miguel)
def show_collision_data(incidents_df):
    st.header("Collision Data [Will Update to Route Map Later]")
    st.dataframe(incidents_df, use_container_width=True)

def filter_interface():
    st.header("Data Settings")

    road_user_state = road_user_row()
    st.divider()
    severity_state = severity_row()
    st.divider()
    day_of_week_state = day_of_week_row()
    st.divider()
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


def show_visualizations(routes_df, incidents_df):
    if routes_df.empty:
        st.info("Please select routes to begin comparing collisions")
        return
    route_colors = vr.get_route_colors(routes_df)
    route_overview(routes_df, incidents_df, route_colors)
    if incidents_df.empty:
        st.info("No collisions match the selected filters.")
    st.divider()

    severity_tab, temporal_tab, weather_tab = st.tabs([
        "Severity and Casualties",
        "Temporal Trends",
        "Weather"])

    with severity_tab:
        severity_interface(routes_df, incidents_df, route_colors)

    with temporal_tab:
        temporal_interface(routes_df,incidents_df, route_colors)

    with weather_tab:
        weather_interface(routes_df, incidents_df, route_colors)

    with st.expander("View Downloadable Collision Data"):
        show_collision_data(incidents_df)
        st.download_button(
            label="Download Collision Data",
            data=incidents_df.to_csv(index=False),
            file_name="route_collisions.csv",
            mime="text/csv")

if st.session_state.clicked:
    left_col, right_col = adjustable_columns([0.5, 0.5], gap="large", labels = ["Map + Statistics", "Filters"])

    with right_col:
            filter_state = filter_interface()
    
    with left_col:
        filtered_df = data_filter(incidents_df, filter_state)
        route_map()

        show_visualizations(routes_df, filtered_df)

else:
    route_map()