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


### Ped & Cyclist collisions ### 


### Collision hot spots ### 