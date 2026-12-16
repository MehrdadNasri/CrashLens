""" Dashboard page that performs route finding, data filtering, and route statistics.

This page module primarily contains layout formatting and dataframe generating functions
from source modules that internally specify unit-aesthetics and processing. 

Functions
---------
click_button
    Button that starts off as False and switches boolean state when clicked. Used
    exclusively for the statistics overview pop-up.
route_map
    Generates the interactive map from route_map_interface for which interactive route 
    selection can be performed and returns the associated route-collision dataframe
filter_interface
    Specifies the layout of the data filter settings window and generates an organized
    dictionary for all the user inputs with the interactive features
"""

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
from crashlens.geoprocessing import join_routes_to_crashes

# Load data
df = load_collisions()

if 'clicked' not in st.session_state:
    st.session_state.clicked = False

def click_button():
    """ Return the opposite boolean value of the current state when clicked
    """
    st.session_state.clicked = not st.session_state.clicked

def route_map():
    routes = route_map_interface(api_key=st.secrets["ORS_API_KEY"], height=700)

    if routes is not None:
        st.dataframe(routes.drop(columns="geometry"))
        
    return routes    

def prepare_route_data(df, routes_gdf):
    """Creates a routes_df from the routes that a user selects
    and translates meters to miles and seconds to minutes"""
    routes_df = routes_gdf.drop(columns="geometry").copy()
    routes_df["distance_mi"] = routes_df["distance_m"] / 1609.344
    routes_df["duration_min"] = (routes_df["duration_s"] / 60).round(1)
    incidents_df = join_routes_to_crashes(df, routes_gdf, buffer_m=25)

    return routes_df, incidents_df

#This function would be changed to show the Route Selection on a map (Miguel)
def show_collision_data(incidents_df):
    st.header("Collision Data [Will Update to Route Map Later]")
    st.dataframe(incidents_df, use_container_width=True)

def filter_interface():
    """ 
    Specify the data filtering setting location and structuring of variable placements
    and return outputs of all variable user selection interactions in a combined dictionary

    Returns
    -------
        dict: 
            Nested dictionary separating variable dictionaries by type:

            - categorical: dict
                Contains categorical filter states
                - road_user: dict[str,bool]
                    See dashboard_ui.py function road_user_row
                - severity: dict[str,bool]
                    See dashboard_ui.py function severity_row
                - day_of_week: dict[str,bool]
                    See dashboard_ui.py function day_of_week_row

            - numeric: list
                Contains numeric filter states
                - time: list(int)
                    See dashboard_ui.py function time_row
    """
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

# Display components

st.set_page_config(layout="wide")

st.button("Statistics Overview", on_click=click_button)

if st.session_state.clicked:
    left_col, right_col = adjustable_columns([0.5, 0.5], gap="large", labels = ["Map + Statistics", "Filters"])

    with right_col:
            filter_state = filter_interface()
    
    with left_col:
        routes_gdf = route_map()

        if routes_gdf is None or routes_gdf.empty:
            st.info("Please select an origin and destination.")

        else:
            routes_df, incidents_df = prepare_route_data(df, routes_gdf)
            filtered_df = data_filter(incidents_df, filter_state)

            show_visualizations(routes_df, filtered_df)

else:
    route_map()