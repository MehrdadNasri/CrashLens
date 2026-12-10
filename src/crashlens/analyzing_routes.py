import numpy as np
import pandas as pd

# Brainstorming
# * total distance -- miles and m/km 
# * Temporal trends -- season, month, year, day of week, time of day
# * collisions along route 
# * weather -- rain, sunny, etc. 
# * serious injuries vs. property damage etc. 
# * Type of crash/collision
# * collision hot spots on a route

### BASIC FUNCTIONS ###

def compare_routes(routes_df, incidents_df):
    """Returns one summary row per route. 
    Adds to original routes_df by adding the number of incidents occuring and collisions per distance.

    Assuming:
    * routes_df includes Route_ID, Distance, and estimated time
    * incidents_df includes Incident_ID, lat, lon, Route_ID, and other incident data

    TODO:
    * Need to know distance and time units
    * Add unit conversions (km, m, mi, etc.) as well as for time
    * Make sure column names are correct with route selection implementation
    """
    summary = routes_df.copy()

    # Counting the unique incidents within with each route
    counts = incidents_df.groupby("Route_ID")["Incident_ID"].nunique()
    summary["collision_count"] = (summary["Route_ID"].map(counts).fillna(0).astype(int))

    # Calculating collisions per unit distance
    summary["collisions_per_distance"] = (summary["collision_count"] / summary["Distance"])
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

    # Counting collisions per route and by category
    counts = pd.crosstab(incidents["Route_ID"], incidents[category]) #pd.crosstab automatically computes a frequency table

    return counts

def calculate_percentages(counts):
    """This fucnction converts category counts to percentages for each route"""

    totals = counts.sum(axis=1)
    percentages = counts.div(totals.replace(0, np.nan), axis=0) * 100
    return percentages



### SPECIFIC FUNCTIONS FOR DIFFERENT COLUMNS/PURPOSES ###

# Severity 
def compare_severity(routes_df, incidents_df):
    """Returns collision counts by severity for each route"""

    return compare_categories(routes_df, incidents_df, "SEVERITYDESC")

# Casaulties
def compare_casualties(routes_df, incidents_df):
    """Returns total recorded injuries, serious injuries, and fatalities for each route."""
    
    columns = ["INJURIES", "SERIOUSINJURIES", "FATALITIES"]
    incidents = incidents_df.drop_duplicates(subset=["Route_ID", "Incident_ID"]).copy()

    # Summing casualties for each route
    casualties = incidents.groupby("Route_ID")[columns].sum(min_count=1)
    # Including routes with zero collisions
    casualties = casualties.reindex(routes_df["Route_ID"], fill_value=0)

    return casualties

# Collision Type
def compare_collision_types(routes_df, incidents_df):
    """Returns counts by collision type for each route
    ex: rear-end collisions, sideswipes, pedestrian collisions, parked car collisions
    
    """
    return compare_categories(routes_df, incidents_df, "COLLISIONTYPE")

# Types of Junctions
def compare_junction_types(routes_df, incidents_df):
    """Returns collision counts by junction type for each route"""

    return compare_categories(routes_df, incidents_df, "JUNCTIONTYPE")




### TEMPORAL ANALYSIS FUNCTIONS ###

# Annual collisions
def compare_annual(routes_df, incidents_df):
    """Returns annual collision counts for each route."""

    incidents = incidents_df.copy()
    incidents["year"] = pd.to_datetime(incidents["crash_date"]).dt.year
    incidents = incidents.dropna(subset=["year"])
    incidents["year"] = incidents["year"].astype(int)

    counts = compare_categories(routes_df, incidents, "year")

    return counts.sort_index(axis=1)

#Monthly collisions
def compare_monthly(routes_df, incidents_df):
    """Returns collision counts by month of year for each route"""

    incidents = incidents_df.copy()
    incidents["month"] = pd.to_datetime(incidents["crash_date"]).dt.month
    incidents = incidents.dropna(subset=["month"])

    counts = compare_categories(routes_df, incidents, "month")
    counts = counts.reindex(columns=range(1, 13), fill_value=0)

    return counts

#Collisions by season
def compare_seasonal(routes_df, incidents_df):
    """Returns collision counts by meteorological season for each route"""

    incidents = incidents_df.copy()

    incidents["month"] = pd.to_datetime(incidents["crash_date"]).dt.month

    # Defining seasons
    seasons = {1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring", 5: "Spring", 6: "Summer", 
               7: "Summer", 8: "Summer", 9: "Fall", 10: "Fall", 11: "Fall", 12: "Winter"}

    incidents["season"] = incidents["month"].map(seasons)

    counts = compare_categories(routes_df, incidents, "season")
    counts = counts.reindex(columns=["Winter", "Spring", "Summer", "Fall"], fill_value=0)

    return counts

# Day of week trends
def compare_daily(routes_df, incidents_df):
    """Returns collision counts by day of week for each route"""

    incidents = incidents_df.dropna(subset=["crash_day"])

    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    counts = compare_categories(routes_df, incidents, "crash_day")
    counts = counts.reindex(columns=days, fill_value=0)

    return counts


# Time of day collision trends 

### WEATHER & ENVIRONMENT TRENDS ###


### Ped & Cyclist collisions ### 


### Collision hot spots ### 