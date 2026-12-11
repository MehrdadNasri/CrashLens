import streamlit as st
import pandas as pd
import warnings

def road_user_row():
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
        Should be assigned using load_data in data_processing.py.

    filter_states: Dictionary
        Dictionary output from filter_interface in dashboard.py that contains
        nested dictionaries associated with specific button/checkbox data variables.

    Returns
    -------
    df: panda.DataFrame
        Data frame containin crash records combined with weather data with rows
        filtered by the data with columns containing values associated with 
        checked variable buttons/boxes.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a Polars DataFrame, got {type(df).__name__} instead.")

    filtered_df = df.copy()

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
    
    # Numerical filtering
    for category, category_states in filter_states["numeric"].items():
        if any(hour < 0 or hour > 24 for hour in category_states):
            raise ValueError("Time inputs must be between 0 and 24.")
        if category == "time":
            hours = pd.to_datetime(filtered_df["crash_time"], format="%I:%M:%S %p",errors="coerce").dt.hour

        filtered_df = filtered_df[hours.isin(category_states)]

    return filtered_df