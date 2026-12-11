import numpy as np
import pandas as pd

# ------ Brainstorming (remove this later) ------- 
# * total distance -- miles and m/km ?
# * Temporal trends -- season, month, year, day of week, time of day
# * collisions along route 
# * weather -- rain, sunny, etc. 
# * serious injuries vs. property damage etc. 
# * Type of crash/collision
# * collision hot spots on a route

def compare_routes(routes_df, incidents_df):
    """
    Calculates collision statistics for each route selected. Summarizes 
    the number of unique collisions along a route as well as the number of
    collisions per unit distance for each route.

    Parameters
    ----------
    routes_df: pandas.DataFrame
        DataFrame containing route information, including Route_ID, estimated travel time, and distance of route
    incidents_df: pandas.DataFrame
        DataFrame containing collision information, including Route_ID and Incident_ID.

    Returns
    -------
    pandas.DataFrame
        Copy of routes_df with two additional columns:
        - collision_count: Number of unique collisions per route
        - collisions_per_distance: Number of collisions divided by the route distance

    """
    summary = routes_df.copy()
    counts = incidents_df.groupby("Route_ID")["Incident_ID"].nunique()
    summary["collision_count"] = (summary["Route_ID"].map(counts).fillna(0).astype(int))
    summary["collisions_per_distance"] = (summary["collision_count"] / summary["Distance"].replace(0, np.nan))
    return summary

def compare_categories(routes_df, incidents_df, category):
    """
    Calculates the number of collisions by a specified category for each route.
    Groups unique collisions according to a specified category and calculates
    the frequency of each category for each route.

    Parameters
    ----------
    routes_df: pandas.DataFrame
        DataFrame containing route information, including Route_ID, estimated travel time, and distance of route
    incidents_df: pandas.DataFrame
        DataFrame containing collision information, including Route_ID and Incident_ID
    category: str
        Name of the column in incidents_df used to categorize collisions

    Returns
    -------
    pandas.DataFrame
        Collision counts with Route_ID as the index and values of the specified category as columns

    """
    incidents = incidents_df.drop_duplicates(subset=["Route_ID", "Incident_ID"]).copy()
    counts = pd.crosstab(incidents["Route_ID"], incidents[category]) #pd.crosstab automatically computes a frequency table
    counts = counts.reindex(routes_df["Route_ID"], fill_value=0)
    return counts


def compare_severity(routes_df, incidents_df):
    """
    Calculates the number of collisions by severity for each route.

    Parameters
    ----------
    routes_df: pandas.DataFrame
        DataFrame containing route information, including Route_ID, estimated travel time, and distance of route
    incidents_df: pandas.DataFrame
        DataFrame containing collision information, including Route_ID, Incident_ID, and SEVERITYDESC

    Returns
    -------
    pandas.DataFrame
        Collision counts with Route_ID as the index and collision severity categories as columns
    """
    return compare_categories(routes_df, incidents_df, "SEVERITYDESC")

def compare_casualties(routes_df, incidents_df):
    """
    Calculates the total casualties for each route. Sums the number of injuries, 
    serious injuries, and fatalities associated with each collision along each route.

    Parameters
    ----------
    routes_df: pandas.DataFrame
        DataFrame containing route information, including Route_ID, estimated travel time, and distance of route
    incidents_df: pandas.DataFrame
        DataFrame containing collision information, including Route_ID, Incident_ID, INJURIES, SERIOUSINJURIES,
        and FATALITIES

    Returns
    -------
    pandas.DataFrame
        Total casualty counts with Route_ID as the index and INJURIES, SERIOUSINJURIES, and FATALITIES as columns
    """
    
    columns = ["INJURIES", "SERIOUSINJURIES", "FATALITIES"]
    incidents = incidents_df.drop_duplicates(subset=["Route_ID", "Incident_ID"]).copy()

    casualties = incidents.groupby("Route_ID")[columns].sum(min_count=1)
    casualties = casualties.reindex(routes_df["Route_ID"], fill_value=0)

    return casualties

def compare_annual(routes_df, incidents_df):
    """
    Calculates the number of collisions by year for each route.

    Parameters
    ----------
    routes_df: pandas.DataFrame
            DataFrame containing route information, including Route_ID, estimated travel time, and distance of route
    incidents_df: pandas.DataFrame
            DataFrame containing collision information, including Route_ID, Incident_ID, and crash_date

    Returns
    -------
    pandas.DataFrame
        Annual collision counts with Route_ID as the index and observed calendar years as columns in ascending order.
    """

    incidents = incidents_df.copy()
    incidents["year"] = pd.to_datetime(incidents["crash_date"]).dt.year
    incidents = incidents.dropna( subset=["year"])
    incidents["year"] = incidents["year"].astype(int)

    counts = compare_categories(routes_df, incidents, "year")

    return counts.sort_index(axis=1)

def compare_monthly(routes_df, incidents_df):
    """Calculates the number of collisions by month for each route.
     Parameters
    ----------
    routes_df: pandas.DataFrame
            DataFrame containing route information, including Route_ID, estimated travel time, and distance of route
    incidents_df: pandas.DataFrame
           DataFrame containing collision information, including Route_ID, Incident_ID, and crash_date
    
    Returns
    -------
    pandas.DataFrame
        Annual collision counts with Route_ID as the index and months as integers as columns, ex:
        (January = 1, December =12)
    """

    incidents = incidents_df.copy()
    incidents["month"] = pd.to_datetime(incidents["crash_date"]).dt.month
    incidents = incidents.dropna(subset=["month"])

    counts = compare_categories(routes_df, incidents, "month")
    counts = counts.reindex(columns=range(1, 13), fill_value=0)

    return counts

def compare_seasonal(routes_df, incidents_df):
    """
    Calculates the number of collisions by season for each route.

    Parameters
    ----------
    routes_df: pandas.DataFrame
            DataFrame containing route information, including Route_ID, estimated travel time, and distance of route
        incidents_df: pandas.DataFrame
           DataFrame containing collision information, including Route_ID, Incident_ID, and crash_date
    
    Returns
    -------
    pandas.DataFrame
        Seasonal collision counts with Route_ID as the index and Winter, Spring, Summer, and Fall as columns

    Notes
    -----
    Seasons are defined as follows:

    - Winter: December, January, February
    - Spring: March, April, May
    - Summer: June, July,  August
    - Fall: September, October, November

    """
    incidents = incidents_df.copy()
    incidents["month"] = pd.to_datetime(incidents["crash_date"]).dt.month
    seasons = {1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring", 6: "Summer", 
               7: "Summer", 8: "Summer", 9: "Fall", 10: "Fall", 11: "Fall", 12: "Winter"}

    incidents["season"] = incidents["month"].map(seasons)

    counts = compare_categories(routes_df, incidents, "season")
    counts = counts.reindex(columns=["Winter", "Spring", "Summer", "Fall"], fill_value=0)
    return counts

def compare_daily(routes_df, incidents_df):
    """
    Calculates the number of colllisions by the day of the week for each route.

    Parameters
    ----------
    routes_df: pandas.DataFrame
            DataFrame containing route information, including Route_ID, estimated travel time, and distance of route
        incidents_df: pandas.DataFrame
           DataFrame containing collision information, including Route_ID, Incident_ID, and crash_day. 
           The crash_day column must contain the full weekday name for each day.    

    Returns
    -------
    pandas.DataFrame
        Collision counts with Route_ID as the index and days of the week from Monday through Sunday as columns.

    """

    incidents = incidents_df.dropna(subset=["crash_day"])
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    counts = compare_categories(routes_df, incidents, "crash_day")
    counts = counts.reindex(columns=days, fill_value=0)
    return counts


# Time of day collision trends 
# def compare_hourly(routes_df, incidents_df):

# Weather and environment trends