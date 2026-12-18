import numpy as np
import pandas as pd

# ------ Brainstorming (remove this later) ------- 
# * total distance_m -- miles and m/km ?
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
    collisions per unit distance_m for each route.

    Parameters
    ----------
    routes_df: pandas.DataFrame
        DataFrame containing route information, including route_id, estimated travel time, and distance_m of route
    incidents_df: pandas.DataFrame
        DataFrame containing collision information, including route_id and INCKEY.

    Returns
    -------
    pandas.DataFrame
        Copy of routes_df with two additional columns:
        - collision_count: Number of unique collisions per route
        - collisions_per_distance_m: Number of collisions divided by the route distance_m

    """ 
    if "route_id" not in routes_df.columns:
        raise ValueError("routes_df must contain a route_id column")
    if "route_id" not in incidents_df.columns:
        raise ValueError("incidents_df must contain a route_id column")
    
    summary = routes_df.copy()
    counts = incidents_df.groupby("route_id")["INCKEY"].nunique()
    summary["collision_count"] = (summary["route_id"].map(counts).fillna(0).astype(int))
    summary["collisions_per_distance_mi"] = (summary["collision_count"] / summary["distance_mi"].replace(0, np.nan))
    return summary

def compare_categories(routes_df, incidents_df, category):
    """
    Calculates the number of collisions by a specified category for each route.
    Groups unique collisions according to a specified category and calculates
    the frequency of each category for each route.

    Parameters
    ----------
    routes_df: pandas.DataFrame
        DataFrame containing route information, including route_id, estimated travel time, and distance_m of route
    incidents_df: pandas.DataFrame
        DataFrame containing collision information, including route_id and INCKEY
    category: str
        Name of the column in incidents_df used to categorize collisions

    Returns
    -------
    pandas.DataFrame
        Collision counts with route_id as the index and values of the specified category as columns

    """
    incidents = incidents_df.drop_duplicates(subset=["route_id", "INCKEY"]).copy()
    counts = pd.crosstab(incidents["route_id"], incidents[category]) #pd.crosstab automatically computes a frequency table
    counts = counts.reindex(routes_df["route_id"], fill_value=0)
    return counts


def compare_severity(routes_df, incidents_df):
    """
    Calculates the number of collisions by severity for each route.

    Parameters
    ----------
    routes_df: pandas.DataFrame
        DataFrame containing route information, including route_id, estimated travel time, and distance_m of route
    incidents_df: pandas.DataFrame
        DataFrame containing collision information, including route_id, INCKEY, and SEVERITYDESC

    Returns
    -------
    pandas.DataFrame
        Collision counts with route_id as the index and collision severity categories as columns
    """
    return compare_categories(routes_df, incidents_df, "SEVERITYDESC")

def compare_casualties(routes_df, incidents_df):
    """
    Calculates the total casualties for each route. Sums the number of injuries, 
    serious injuries, and fatalities associated with each collision along each route.

    Parameters
    ----------
    routes_df: pandas.DataFrame
        DataFrame containing route information, including route_id, estimated travel time, and distance_m of route
    incidents_df: pandas.DataFrame
        DataFrame containing collision information, including route_id, INCKEY, INJURIES, SERIOUSINJURIES,
        and FATALITIES

    Returns
    -------
    pandas.DataFrame
        Total casualty counts with route_id as the index and INJURIES, SERIOUSINJURIES, and FATALITIES as columns
    """
    
    columns = ["INJURIES", "SERIOUSINJURIES", "FATALITIES"]
    incidents = incidents_df.drop_duplicates(subset=["route_id", "INCKEY"]).copy()

    casualties = incidents.groupby("route_id")[columns].sum(min_count=1)
    casualties = casualties.reindex(routes_df["route_id"], fill_value=0)

    return casualties

def compare_annual(routes_df, incidents_df):
    """
    Calculates the number of collisions by year for each route.

    Parameters
    ----------
    routes_df: pandas.DataFrame
            DataFrame containing route information, including route_id, estimated travel time, and distance_m of route
    incidents_df: pandas.DataFrame
            DataFrame containing collision information, including route_id, INCKEY, and crash_date

    Returns
    -------
    pandas.DataFrame
        Annual collision counts with route_id as the index and observed calendar years as columns in ascending order.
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
            DataFrame containing route information, including route_id, estimated travel time, and distance_m of route
    incidents_df: pandas.DataFrame
           DataFrame containing collision information, including route_id, INCKEY, and crash_date
    
    Returns
    -------
    pandas.DataFrame
        Annual collision counts with route_id as the index and months as integers as columns, ex:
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
            DataFrame containing route information, including route_id, estimated travel time, and distance_m of route
        incidents_df: pandas.DataFrame
           DataFrame containing collision information, including route_id, INCKEY, and crash_date
    
    Returns
    -------
    pandas.DataFrame
        Seasonal collision counts with route_id as the index and Winter, Spring, Summer, and Fall as columns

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
            DataFrame containing route information, including route_id, estimated travel time, and distance_m of route
        incidents_df: pandas.DataFrame
           DataFrame containing collision information, including route_id, INCKEY, and crash_day. 
           The crash_day column must contain the full weekday name for each day.    

    Returns
    -------
    pandas.DataFrame
        Collision counts with route_id as the index and days of the week from Monday through Sunday as columns.

    """

    incidents = incidents_df.dropna(subset=["crash_day"])
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    counts = compare_categories(routes_df, incidents, "crash_day")
    counts = counts.reindex(columns=days, fill_value=0)
    return counts


# Time of day collision trends 
# def compare_hourly(routes_df, incidents_df):

### WEATHER & ENVIRONMENT TRENDS ###

WET_THRESHOLD_IN = 0.01
INJURY_SEVERITIES = ["Injury Collision", "Serious Injury Collision", "Fatal Collision"]

PRECIP_LABELS = ["Dry (<0.01 in)", "Light (0.01-0.05 in)", "Moderate (0.05-0.10 in)", "Heavy (>=0.10 in)"]
TEMP_LABELS = ["Freezing (<=32°F)", "Cold (32-40°F)", "Cool (40-55°F)", "Mild (55-70°F)", "Warm (>70°F)"]
WIND_LABELS = ["Calm (gusts <15 kt)", "Breezy (15-25 kt)", "Windy (gusts >=25 kt)"]


def add_weather_bins(incidents_df):
    """
    Separate incidents into bins based on meteorology.

    Parameters
    ----------
    incidents_df : pandas.DataFrame
        collison/weather data

    Returns
    -------
    pandas.DataFrame
        same df, sorted into bins for each meteorological threshold
    """
    df = incidents_df.copy()
    df["precip_bin"] = pd.cut(df["precip"], [-np.inf, WET_THRESHOLD_IN, 0.05, 0.10, np.inf],
                              labels=PRECIP_LABELS, right=False)
    df["temp_bin"] = pd.cut(df["t2m"], [-np.inf, 32, 40, 55, 70, np.inf], labels=TEMP_LABELS)
    df["wind_bin"] = pd.cut(df["gust"], [-np.inf, 15, 25, np.inf], labels=WIND_LABELS, right=False)
    df["wet_recent"] = (df["precip_6h"] >= WET_THRESHOLD_IN).astype("boolean").where(df["precip_6h"].notna())
    return df


def compare_bins(routes_df, incidents_df, column, labels):
    """
    For a certain meterological variable, count how many incidents in those 3 routes fell into each bin

    Parameters
    ----------
    routes_df : pandas.DataFrame
        3 route options
    incidents_df : pandas.DataFrame
        collison/weather data
    column : str
        meteorological variable
    labels : list of str
        qualitative labels + thresholds for that variable

    Returns
    -------
    pandas.DataFrame
        counts of how many incidents in each route fell into each bin, for that weather variable
    """
    incidents = add_weather_bins(incidents_df).dropna(subset=[column])
    incidents[column] = incidents[column].astype(str)
    counts = compare_categories(routes_df, incidents, column)
    return counts.reindex(columns=labels, fill_value=0)


def compare_precipitation(routes_df, incidents_df):
    """
    Bin incidents by precipitation thresholds

    Parameters
    ----------
    routes_df : pandas.DataFrame
        3 route options
    incidents_df : pandas.DataFrame
        collison/weather data

    Returns
    -------
    pandas.DataFrame
        counts of how many incidents in each route fell into which precipitation bin
    """
    return compare_bins(routes_df, incidents_df, "precip_bin", PRECIP_LABELS)


def compare_temperature(routes_df, incidents_df):
    """
    Bin incidents by temperature thresholds

    Parameters
    ----------
    routes_df : pandas.DataFrame
        3 route options
    incidents_df : pandas.DataFrame
        collison/weather data

    Returns
    -------
    pandas.DataFrame
        counts of how many incidents in each route fell into which temperature bin
    """
    return compare_bins(routes_df, incidents_df, "temp_bin", TEMP_LABELS)


def compare_wind(routes_df, incidents_df):
    """
    Bin incidents by wind thresholds

    Parameters
    ----------
    routes_df : pandas.DataFrame
        3 route options
    incidents_df : pandas.DataFrame
        collison/weather data

    Returns
    -------
    pandas.DataFrame
        counts of how many incidents in each route fell into which wind bin
    """
    return compare_bins(routes_df, incidents_df, "wind_bin", WIND_LABELS)


def compare_wet_share(routes_df, incidents_df):
    """
    Calculate fraction of incidents before which rain recently fell (measurable rain in the prior 6 hours).

    Parameters
    ----------
    routes_df : pandas.DataFrame
        3 route options
    incidents_df : pandas.DataFrame
        collison/weather data

    Returns
    -------
    summary : pandas.DataFrame
        how many, and what fraction of crashes for each route had at least 0.01 inches of rain in the prior 6 hours
    """
    incidents = add_weather_bins(incidents_df).drop_duplicates(subset=["route_id", "INCKEY"])
    incidents = incidents.dropna(subset=["wet_recent"])
    grouped = incidents.groupby("route_id")["wet_recent"]
    summary = pd.DataFrame({"with_weather": grouped.size(), "wet_count": grouped.sum()})
    summary = summary.reindex(routes_df["route_id"], fill_value=0).astype(int)
    summary["wet_share"] = summary["wet_count"] / summary["with_weather"].replace(0, np.nan)
    return summary


def compare_injury_rate_by_wetness(routes_df, incidents_df):
    """
    Count dry and wet conditions for each route, and count injuries for each condition.

    Parameters
    ----------
    routes_df : pandas.DataFrame
        3 route options
    incidents_df : pandas.DataFrame
        collison/weather data

    Returns
    -------
    result : pandas.DataFrame
        how many injuries occurred after dry or wet conditions, for each of the 3 routes
    """
    incidents = add_weather_bins(incidents_df).drop_duplicates(subset=["route_id", "INCKEY"])
    incidents = incidents.dropna(subset=["wet_recent"])
    incidents["injury"] = incidents["SEVERITYDESC"].isin(INJURY_SEVERITIES)
    incidents["condition"] = np.where(incidents["wet_recent"].astype(bool), "wet", "dry")

    grouped = incidents.groupby(["route_id", "condition"])["injury"]
    counts = grouped.size().unstack(fill_value=0).reindex(columns=["dry", "wet"], fill_value=0)
    rates = grouped.mean().unstack().reindex(columns=["dry", "wet"])

    result = pd.DataFrame({
        "dry_count": counts["dry"], "dry_injury_rate": rates["dry"],
        "wet_count": counts["wet"], "wet_injury_rate": rates["wet"]})
    result = result.reindex(routes_df["route_id"])
    result[["dry_count", "wet_count"]] = result[["dry_count", "wet_count"]].fillna(0).astype(int)
    return result


def weather_coverage(routes_df, incidents_df):
    """
    Count how many collisions in each of the 3 routes have missing weather data.

    Parameters
    ----------
    routes_df : pandas.DataFrame
        3 route options
    incidents_df : pandas.DataFrame
        collison/weather data

    Returns
    -------
    pandas.DataFrame
        number of collisions with missing weather (no model data, or no incident time) in those 3 routes.
    """
    incidents = incidents_df.drop_duplicates(subset=["route_id", "INCKEY"])
    grouped = incidents.assign(missing=incidents["t2m"].isna()).groupby("route_id")["missing"]
    coverage = pd.DataFrame({"collisions": grouped.size(), "missing_weather": grouped.sum()})
    return coverage.reindex(routes_df["route_id"], fill_value=0).astype(int)


### Ped & Cyclist collisions ### 


### Collision hot spots ### 
