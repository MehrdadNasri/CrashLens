import numpy as np
import pandas as pd

# ------ Brainstorming ------- 
# * total distance -- miles and m/km ?
# * Temporal trends -- season, month, year, day of week, time of day
# * collisions along route 
# * weather -- rain, sunny, etc. 
# * serious injuries vs. property damage etc. 
# * Type of crash/collision
# * collision hot spots on a route

### BASIC FUNCTIONS ###

def compare_routes(routes_df, incidents_df):
    """Creates a summary row per route that shows the . 
    Adds to original routes_df by adding the number of incidents occuring and collisions per distance.

    Assuming:
    * routes_df includes Route_ID, Distance, and estimated time
    * incidents_df includes Incident_ID, lat, lon, Route_ID, and other incident data

    TODO:
    * Need to know distance and time units
    * Add unit conversions (km, m, mi, etc.) as well as for time
    * Make sure column names are correct with route selection implementation

    Parameters 
    -----------

    Returns 
    --------
    """
    summary = routes_df.copy()
    counts = incidents_df.groupby("Route_ID")["Incident_ID"].nunique()
    summary["collision_count"] = (summary["Route_ID"].map(counts).fillna(0).astype(int))
    summary["collisions_per_distance"] = (summary["collision_count"] / summary["Distance"].replace(0, np.nan))
    return summary

def compare_categories(routes_df, incidents_df, category):
    """Since our dataset has many categories, this function returns collision counts by 
    category for each specified route.

    Assuming:
    * routes_df includes Route_ID
    * incidents_df includes Incident_ID, Route_ID,
    
    Input: 
    * specified category

    Output: counts of collisions within a category
    """
    incidents = incidents_df.drop_duplicates(subset=["Route_ID", "Incident_ID"]).copy()
    counts = pd.crosstab(incidents["Route_ID"], incidents[category]) #pd.crosstab automatically computes a frequency table
    counts = counts.reindex(routes_df["Route_ID"], fill_value=0)
    return counts



def compare_severity(routes_df, incidents_df):
    """ TODO """
    return compare_categories(routes_df, incidents_df, "SEVERITYDESC")

def compare_casualties(routes_df, incidents_df):
    """TODO """
    
    columns = ["INJURIES", "SERIOUSINJURIES", "FATALITIES"]
    incidents = incidents_df.drop_duplicates(subset=["Route_ID", "Incident_ID"]).copy()

    casualties = incidents.groupby("Route_ID")[columns].sum(min_count=1)
    casualties = casualties.reindex(routes_df["Route_ID"], fill_value=0)

    return casualties

def compare_annual(routes_df, incidents_df):
    """TODO """

    incidents = incidents_df.copy()
    incidents["year"] = pd.to_datetime(incidents["crash_date"]).dt.year
    incidents = incidents.dropna( subset=["year"])
    incidents["year"] = incidents["year"].astype(int)

    counts = compare_categories(routes_df, incidents, "year")

    return counts.sort_index(axis=1)

def compare_monthly(routes_df, incidents_df):
    """TODO """

    incidents = incidents_df.copy()
    incidents["month"] = pd.to_datetime(incidents["crash_date"]).dt.month
    incidents = incidents.dropna(subset=["month"])

    counts = compare_categories(routes_df, incidents, "month")
    counts = counts.reindex(columns=range(1, 13), fill_value=0)

    return counts

def compare_seasonal(routes_df, incidents_df):
    """ TODO"""

    incidents = incidents_df.copy()
    incidents["month"] = pd.to_datetime(incidents["crash_date"]).dt.month
    seasons = {1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring", 6: "Summer", 
               7: "Summer", 8: "Summer", 9: "Fall", 10: "Fall", 11: "Fall", 12: "Winter"}

    incidents["season"] = incidents["month"].map(seasons)

    counts = compare_categories(routes_df, incidents, "season")
    counts = counts.reindex(columns=["Winter", "Spring", "Summer", "Fall"], fill_value=0)
    return counts

def compare_daily(routes_df, incidents_df):
    """ TODO
    This function creates 
    Input: 

    Output: Returns collision counts by day of week for each route"""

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
    """TODO"""
    df = incidents_df.copy()
    df["precip_bin"] = pd.cut(df["precip"], [-np.inf, WET_THRESHOLD_IN, 0.05, 0.10, np.inf],
                              labels=PRECIP_LABELS, right=False)
    df["temp_bin"] = pd.cut(df["t2m"], [-np.inf, 32, 40, 55, 70, np.inf], labels=TEMP_LABELS)
    df["wind_bin"] = pd.cut(df["gust"], [-np.inf, 15, 25, np.inf], labels=WIND_LABELS, right=False)
    df["wet_recent"] = (df["precip_6h"] >= WET_THRESHOLD_IN).astype("boolean").where(df["precip_6h"].notna())
    return df


def compare_bins(routes_df, incidents_df, column, labels):
    incidents = add_weather_bins(incidents_df).dropna(subset=[column])
    incidents[column] = incidents[column].astype(str)
    counts = compare_categories(routes_df, incidents, column)
    return counts.reindex(columns=labels, fill_value=0)


def compare_precipitation(routes_df, incidents_df):
    return compare_bins(routes_df, incidents_df, "precip_bin", PRECIP_LABELS)


def compare_temperature(routes_df, incidents_df):
    return compare_bins(routes_df, incidents_df, "temp_bin", TEMP_LABELS)


def compare_wind(routes_df, incidents_df):
    return compare_bins(routes_df, incidents_df, "wind_bin", WIND_LABELS)


def compare_wet_share(routes_df, incidents_df):
    incidents = add_weather_bins(incidents_df).drop_duplicates(subset=["Route_ID", "Incident_ID"])
    incidents = incidents.dropna(subset=["wet_recent"])
    grouped = incidents.groupby("Route_ID")["wet_recent"]
    summary = pd.DataFrame({"with_weather": grouped.size(), "wet_count": grouped.sum()})
    summary = summary.reindex(routes_df["Route_ID"], fill_value=0).astype(int)
    summary["wet_share"] = summary["wet_count"] / summary["with_weather"].replace(0, np.nan)
    return summary


def compare_injury_rate_by_wetness(routes_df, incidents_df):
    incidents = add_weather_bins(incidents_df).drop_duplicates(subset=["Route_ID", "Incident_ID"])
    incidents = incidents.dropna(subset=["wet_recent"])
    incidents["injury"] = incidents["SEVERITYDESC"].isin(INJURY_SEVERITIES)
    incidents["condition"] = np.where(incidents["wet_recent"].astype(bool), "wet", "dry")

    grouped = incidents.groupby(["Route_ID", "condition"])["injury"]
    counts = grouped.size().unstack(fill_value=0).reindex(columns=["dry", "wet"], fill_value=0)
    rates = grouped.mean().unstack().reindex(columns=["dry", "wet"])

    result = pd.DataFrame({
        "dry_count": counts["dry"], "dry_injury_rate": rates["dry"],
        "wet_count": counts["wet"], "wet_injury_rate": rates["wet"]})
    result = result.reindex(routes_df["Route_ID"])
    result[["dry_count", "wet_count"]] = result[["dry_count", "wet_count"]].fillna(0).astype(int)
    return result


def weather_coverage(routes_df, incidents_df):
    incidents = incidents_df.drop_duplicates(subset=["Route_ID", "Incident_ID"])
    grouped = incidents.assign(missing=incidents["t2m"].isna()).groupby("Route_ID")["missing"]
    coverage = pd.DataFrame({"collisions": grouped.size(), "missing_weather": grouped.sum()})
    return coverage.reindex(routes_df["Route_ID"], fill_value=0).astype(int)


### Ped & Cyclist collisions ### 


### Collision hot spots ### 