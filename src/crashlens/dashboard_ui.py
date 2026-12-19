""" Dashboard UI components module.

This user interface (UI) module contains UI helper functions and layout builders.

Functions
---------
road_user_row
    Checkbox selection for road user types interface that returns user inputs
severity_row
    Checkbox selection for severity types interface that returns user inputs
day_of_week_row
    Checkbox selection for days of the week interface that returns user inputs
time_row
    Numeric slider for time of day range interface that returns user inputs
data_filter
    Produces a filtered dataframe from the original route-collision dataset based on
    user filter inputs
"""

import warnings

import pandas as pd
import streamlit as st

from crashlens import analyzing_routes as ar
from crashlens import visualizing_route_stats as vr

# User interactive data filter settings

def road_user_row():
    """
    Creates an interface for selective filtering by road user type and returns inputs

    Returns
    -------
        dict [str, bool]: 
            road user type checkbox values:
            - All: All road user types 
            - VEHCOUNT: Car road user type
            - PEDCYLCOUNT: Cyclist/Biker road user type
            - PEDCOUNT: Pedestrian road user type
    """
    with st.container(horizontal = True):
        st.markdown("**Road User**")
        all_road_users = st.checkbox("All", value = True, key="all_road_users")
    with st.container(horizontal = True):
        car = st.checkbox("Car", disabled = all_road_users, value = all_road_users)
        bike = st.checkbox("Bike", disabled = all_road_users, value = all_road_users)
        pedestrian = st.checkbox("Pedestrian", disabled = all_road_users, value = all_road_users)
    states = {
        "All": all_road_users,
        "VEHCOUNT": car,
        "PEDCYLCOUNT": bike,
        "PEDCOUNT": pedestrian
    }

    if not any(states.values()):
            st.warning("Please select at least one road user.")
    
    return states

def severity_row():
    """
    Creates an interface for selective filtering by crash severity type and returns inputs

    Returns
    -------
        dict [str,bool]:
            Road user type checkbox values:
            - All: All severity types 
            - Property Damage Only Collision: Property damage only severity type
            - Injury Collision: Injury severity type
            - Serious Injury Collision: Serious injury severity type
            - Fatal Collision: Fatal severity type
    """
    with st.container(horizontal = True):
        st.markdown("**Crash Severity**")
        all_crash_types = st.checkbox("All", value = True, key="all_crash_types")
    with st.container(horizontal = True):
        property = st.checkbox("Property Damage Only", disabled = all_crash_types, value = all_crash_types)
        injury = st.checkbox("Injury", disabled = all_crash_types, value = all_crash_types)
        serious_injury = st.checkbox("Serious Injury", disabled = all_crash_types, value = all_crash_types)
        fatal = st.checkbox("Fatal", disabled = all_crash_types, value = all_crash_types)
    states = {
        "All": all_crash_types,
        "Property Damage Only Collision": property,
        "Injury Collision": injury,
        "Serious Injury Collision": serious_injury,
        "Fatal Collision": fatal
    }

    if not any(states.values()):
        st.warning("Please select at least one crash severity.")

    return states

def day_of_week_row():
    """ 
    Creates an interface for selective filtering by day of week and returns inputs

    Returns
    -------
        dict [str,bool]: 
            road user type checkbox values:
            - All: All days of week
            - Monday: Monday only
            - Tuesday: Tuesday only
            - Wednesday: Wednesday only
            - Thursday: Thursday only
            - Friday: Friday only
            - Saturday: Saturday only
            - Sunday: Sunday only
    """
    with st.container(horizontal = True):
        st.markdown("**Day of the Week**")
        all_days_of_week = st.checkbox("All", value = True, key = "all_days_of_week")
    with st.container(horizontal = True):
        Monday = st.checkbox("Monday", disabled = all_days_of_week, value = all_days_of_week)
        Tuesday = st.checkbox("Tuesday", disabled = all_days_of_week, value = all_days_of_week)
        Wednesday = st.checkbox("Wednesday", disabled = all_days_of_week, value = all_days_of_week)
        Thursday = st.checkbox("Thursday", disabled = all_days_of_week, value = all_days_of_week)
        Friday = st.checkbox("Friday", disabled = all_days_of_week, value = all_days_of_week)
        Saturday = st.checkbox("Saturday", disabled = all_days_of_week, value = all_days_of_week)
        Sunday = st.checkbox("Sunday", disabled = all_days_of_week, value = all_days_of_week)

    states = {
        "All": all_days_of_week,
        "Monday": Monday,
        "Tuesday": Tuesday,
        "Wednesday": Wednesday,
        "Thursday": Thursday,
        "Friday": Friday,
        "Saturday": Saturday,
        "Sunday": Sunday
    }

    if not any(states.values()):
            st.warning("Please select at least one crash severity.")

    return states


def time_row():
    """
    Creates an interface for selective filtering by a range of time of day and returns inputs

    Returns
    -------
        list (int):
            Sequential integer list inclusive over the minimum and maximum hour interval selected
    """
    st.markdown("**Time of Day**")
    min_hour, max_hour = st.slider("Time of Day", min_value=0, max_value=24, value=(0, 24), step=1, key = "time_slider", label_visibility="collapsed")
    return list(range(min_hour, max_hour + 1))

def data_filter(df, filter_states):
    """
    Dashboard button/checkbox inputs define data filtering for data table and graphics

    Parameters
    ----------
    df: panda.DataFrame
        Data frame containing crash records combined with weather data.
        Should be assigned using load_collisions in data.py.

    filter_states: Dictionary
        Dictionary output from filter_interface in dashboard.py that contains
        nested dictionaries associated with specific button/checkbox data variables.

    Returns
    -------
    df: panda.DataFrame
        Data frame containin crash records combined with weather data with rows
        filtered by the data with columns containing values associated with 
        checked variable buttons/boxes.

    Raises
    -----
    TypeError
        If the dataframe is not a dataframe type
    ValueError
        If any of the int elements in the list output from time_row is outside the range of 0 to 24 inclusive

    Warns
    -----
    UserWarning
        If any of the categorical types have no data filtering option selected (all bool = False)
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a Polars DataFrame, got {type(df).__name__} instead.")

    filtered_df = df.copy()

    # Categorical data type filtering
    for category, category_states in filter_states["categorical"].items():
        if not any(category_states.values()):
            warnings.warn(f"No options selected for {category}.",UserWarning)
        
        if category_states["All"]:
            continue

        selected = [label for label, state in category_states.items()
                    if state and label != "All"]

        if category == "road_user":
            filtered_df = filtered_df[(filtered_df[selected] > 0).any(axis=1)]

        if category == "severity":
            filtered_df = filtered_df[filtered_df["SEVERITYDESC"].isin(selected)]

        elif category == "day_of_week":
            filtered_df = filtered_df[filtered_df["crash_day"].isin(selected)]
    
    # Numerical data type filtering
    for category, category_states in filter_states["numeric"].items():
        if any(hour < 0 or hour > 24 for hour in category_states):
            raise ValueError("Time inputs must be between 0 and 24.")
        if category == "time":
            hours = pd.to_datetime(filtered_df["crash_time"], format="%I:%M:%S %p",errors="coerce").dt.hour

        filtered_df = filtered_df[hours.isin(category_states)]

    return filtered_df

# Visualization functions 

def display_specified_figure(fig, key):
    """
    Displays a specified Plotly figure on the Streamlit dashboard page or a
    message if no collision data is available.

    Parameters
    ----------
    fig : plotly.graph_objects.Figure or None
        A figure you want to display in the dashboard. If None, a message will show instead. 
    key : str
        The unique identifier used for the Streamlit graph.

    Returns
    -------
    fig : plotly.graph_objects.Figure or None
    None if no data is available. Otherwise returns fiugre. 
    """
    if fig is None:
        st.info("No collision data available.")
    else:
        st.plotly_chart(fig, use_container_width=True, key=key)

def route_overview(routes_df, incidents_df, route_colors):
    """
    This function creates a section on the dashboard that 
    summarizes and compares route statistics.

    It displays the distance and estimated travel time for each route,
    along with figures that compare the total historical collisions and 
    the normalized collisions per mile.

    Parameters
    ----------
    routes_df : pandas.DataFrame
        A dataframe that has route identifiers, distances in miles,
        and estimated travel times in minutes.
    incidents_df : pandas.DataFrame
        A dataframe that has the collision records along each route.
    route_colors : dict
        A dictionary that maps route identifiers to their assigned colors.

    Returns
    -------
    Summary cards for each route and summary figures on streamlit. 
    """
    summary = ar.compare_routes(routes_df, incidents_df)
    st.header("Route Overview")
    if summary.empty:
        st.info("No routes selected.")
        return

    columns = st.columns(len(summary))
    for col, (_, route) in zip(columns, summary.iterrows()):
        with col, st.container(border=True):
            st.subheader(f"Route {route['route_id']}")
            st.metric("Distance", f"{route['distance_mi']:.2f} mi")
            st.metric("Estimated travel time", f"{route['duration_min']} min")

                # st.metric("Historical collisions", f"{route['collision_count']:,}")
                # st.metric("Collisions per mile", f"{route['collisions_per_distance_m']:.2f}")

    collisions_by_route_fig = vr.plot_total_collisions(summary, route_colors)
    collisions_by_distance_m_fig = vr.plot_collisions_per_distance_mi(summary, route_colors)

    display_specified_figure(collisions_by_route_fig, "total_collisions")
    display_specified_figure(collisions_by_distance_m_fig, "collisions_per_distance_mi")



def severity_interface(routes_df, incidents_df, route_colors):
    """
    Creates a section on the dashboard that compares the number of collisions by 
    severity and number of casualties across the selected routes.

    It will display figures that compare collision severity, injuries, serious
    injuries, and fatalities.

    Parameters
    ----------
    routes_df : pandas.DataFrame
        A dataframe that has route identifiers, distances in miles,
        and estimated travel times in minutes.
    incidents_df : pandas.DataFrame
        A dataframe that has the collision records along each route.
    route_colors : dict
        A dictionary that maps route identifiers to their assigned colors.

    Returns
    -------
    Figures with comparisons across levels of severity. 
    """

    st.subheader("Collision Severity and Casualties")
    severity = ar.compare_severity(routes_df, incidents_df)
    casualties = ar.compare_casualties(routes_df, incidents_df)

    severity_fig = vr.plot_severity(severity, route_colors)
    casualties_fig = vr.plot_casualties(casualties, route_colors)

    display_specified_figure(severity_fig, "severity")
    display_specified_figure(casualties_fig, "casualties")

    casualties = casualties.rename(columns={
        "INJURIES": "Injuries",
        "SERIOUSINJURIES": "Serious injuries",
        "FATALITIES": "Fatalities"
    })
    with st.expander("View Casualty Summary"):
        st.dataframe(casualties, use_container_width=True)


def temporal_interface(routes_df, incidents_df, route_colors):
    """
    Creates a section on the dashbaord that comapres collision trends 
    across different temporal metrics for each selected routes.

    It will show figures that comapre collision counts by year,
    month, season, and day of the week.

    Parameters
    ----------
    routes_df : pandas.DataFrame
        A dataframe that has route identifiers, distances in miles,
        and estimated travel times in minutes.
    incidents_df : pandas.DataFrame
        A dataframe that has the collision records along each route.
    route_colors : dict
        A dictionary that maps route identifiers to their assigned colors.

    Returns
    -------
    Figures with temporal comparisons. 
    """

    st.subheader("Temporal Collision Trends")

    annual_trends = ar.compare_annual(routes_df, incidents_df)
    monthly_trends = ar.compare_monthly(routes_df, incidents_df)
    seasonal_trends = ar.compare_seasonal(routes_df, incidents_df)
    daily_trends = ar.compare_daily(routes_df, incidents_df)

    annual_fig = vr.plot_annual_trends(annual_trends, route_colors)
    monthly_fig = vr.plot_monthly_trends(monthly_trends, route_colors)
    seasonal_fig = vr.plot_seasonal_trends(seasonal_trends, route_colors)
    daily_fig = vr.plot_daily_trends(daily_trends, route_colors)

    display_specified_figure(annual_fig, "annual_trends")
    display_specified_figure(monthly_fig, "monthly_trends")
    display_specified_figure(seasonal_fig, "seasonal_trends")
    display_specified_figure(daily_fig, "daily_trends")

def weather_interface(routes_df, incidents_df, route_colors):
    """
    Output weather plots on the site's dashboard under 'statistics overview', for a given 3 routes.

    Parameters
    ----------
    routes_df : pandas.DataFrame
        three route options
    incidents_df : pandas.DataFrame
        collisions/weather data along those routes
    route_colors : dict
        colors for each route

    Returns
    -------
    None
        technichally no returns; calls functions from analyzing_routes.py and visualizing_route_stats.py to display plots.
    """

    st.subheader("Weather Conditions")

    wet = ar.compare_wet_share(routes_df, incidents_df)
    columns = st.columns(len(wet))
    for col, (route, row) in zip(columns, wet.iterrows()):
        with col:  # noqa: SIM117 --> Ruff style suggestion? !NS
            with st.container(border=True):
                st.markdown(f"**Route {route}**")
                if pd.isna(row["wet_share"]):
                    st.metric("Crashes after recent rain", "—")
                    continue
                st.metric("Crashes after recent rain", f"{row['wet_share']:.0%}")
                st.caption(f"{int(row['wet_count'])} of {int(row['with_weather'])} collisions")

    precip_fig = vr.plot_precipitation(ar.compare_precipitation(routes_df, incidents_df), route_colors)
    temp_fig = vr.plot_temperature(ar.compare_temperature(routes_df, incidents_df), route_colors)
    wind_fig = vr.plot_wind(ar.compare_wind(routes_df, incidents_df), route_colors)
    injury_fig = vr.plot_injury_rate_by_wetness(
        ar.compare_injury_rate_by_wetness(routes_df, incidents_df), route_colors)

    display_specified_figure(injury_fig, "injury_rate_by_wetness")
    display_specified_figure(precip_fig, "precipitation")
    display_specified_figure(temp_fig, "temperature")
    display_specified_figure(wind_fig, "wind")

    coverage = ar.weather_coverage(routes_df, incidents_df)
    missing, total = int(coverage["missing_weather"].sum()), int(coverage["collisions"].sum())
    if missing:
        st.caption(f"{missing} of {total} collisions have no weather data (usually no recorded "
                   "crash time) and are left out of these charts.")
