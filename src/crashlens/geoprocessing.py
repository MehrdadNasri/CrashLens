"""Geospatial processing for collision data and alternative routes.
Functions implemented for transportation mode filtering, OpenRouteService route requests, 
and spatial joins between collision locations and route geometries
"""

import pandas as pd
import geopandas as gpd
import openrouteservice
from shapely.geometry import shape

ORS_ROUTING_PROFILES = {
    "walking": "foot-walking",
    "cycling": "cycling-regular",
    "driving": "driving-car"
}

MODE_COLUMNS = {
    "walking": "PEDCOUNT",
    "cycling": "PEDCYLCOUNT",
    "driving": "VEHCOUNT"
}

def request_routes(origin, destination, mode, api_key):
    """API request for alternative routes from OpenRouteService

    Parameters
    ----------
    origin, destination : tuple of float
        Start and end coordinates in (longitude, latitude) order.
    mode : str
        Transportation mode: "walking", "cycling", or "driving".
    api_key : str
        OpenRouteService API key.
    
    Returns
    -------
    dict
        GeoJSON response with route geometries, distance and estimated travel time. 
        Requests up to three routes, with distance in meters.
    """

    if mode not in ORS_ROUTING_PROFILES:
        raise ValueError(f"Unknown routing mode: {mode}")
    
    # set API request to timeout if takes too long
    client = openrouteservice.Client(key=api_key, timeout=30, retry_over_query_limit=False)
    return client.directions(coordinates=[origin, destination],
                             profile=ORS_ROUTING_PROFILES[mode],
                             format="geojson",
                             units="m",                  # meters
                             instructions=False,         # wont be using navigation instructions for now
                             alternative_routes={
                                "target_count": 3,      # how many alternative routes we want
                                "share_factor": 0.8,    # how much the alternatives overlap
                                "weight_factor": 1.5    # how much worse alternatives can be than best route
                                })

def get_routes(origin, destination, mode, api_key):
    """Converts ORS GeoJSON response into GeoDataFrame

        Parameters
        ----------
        origin, destination : tuple of float
            Start and end coordinates in (longitude, latitude) order.
        mode : str
            Transportation mode: "walking", "cycling", or "driving".
        api_key : str
            OpenRouteService API key

        Returns
        -------
        geopandas.GeoDataFrame
            One row per route, with columns route_id, mode,
            distance_m, duration_s, and geometry in EPSG:4326
        """

    response = request_routes(origin, destination, mode, api_key)
    # building the gdf structure
    rows = []
    for route_id, feature in enumerate(response["features"], start=1):
        summary = feature["properties"]["summary"]
        rows.append({
            "route_id": route_id,
            "mode": mode,
            "distance_m": summary["distance"],
            "duration_s": summary["duration"],
            "geometry": shape(feature["geometry"]),
        })

    if not rows:
        raise ValueError("No routes returned by ORS.")

    return gpd.GeoDataFrame(rows, geometry="geometry", crs="EPSG:4326")


def join_routes_to_crashes(df, routes_gdf, buffer_m=25):
    """Spatial join of crash data with routes using spatial buffer

    Parameters
    ----------
    df : pandas.DataFrame
        Crash data containing latitude and longitude columns
    routes_gdf : geopandas.GeoDataFrame
        Routes with route_id and geometry columns
    buffer_m : float, default=25
        Distance in meters used to build a buffer around the line of each route

    Returns
    -------
    pandas.DataFrame
        Matches crash data with a route_id column. A collision can
        have multiple rows now if it intersects with mutliple routes
    """

    if buffer_m <= 0:
        raise ValueError("Buffer distance must be positive")

    # convert collision coordinates into point geometries
    crashes_gdf = gpd.GeoDataFrame(df.copy(), 
                                   geometry=gpd.points_from_xy(df["longitude"],df["latitude"]), 
                                   crs="EPSG:4326") 

    # project datasets into a CRS measured in meters
    crashes_projected = crashes_gdf.to_crs("EPSG:32610")
    routes_projected = routes_gdf.to_crs("EPSG:32610")
    
    # build buffer to route geometry
    corridors = routes_projected[["route_id", "geometry"]].copy()
    corridors["geometry"] = corridors.geometry.buffer(buffer_m)
    
    # spatial inner join of crashes_projected <- corridors, so columns of
    # crashes are kept but only matched rows remain can have multiple 
    # incident_id per row if incident belongs to more than one route
    matched = gpd.sjoin(crashes_projected, corridors, how="inner", predicate="intersects")
    
    # output a dataframe with the original crash columns + route_id
    matched = matched.drop(columns=["geometry", "index_right"])
    return pd.DataFrame(matched).reset_index(drop=True)


def filter_collisions(df, mode="all"):
    """Filters collisions by transportation mode

    Parameters
    ----------
    df : pandas.DataFrame
        Collision records containing the relevant count column (PEDCOUNT,
        PEDCYLCOUNT, or VEHCOUNT).
    mode : str, default="all"
        "walking", "cycling", "driving", or "all". A specific mode keeps
        collisions whose corresponding count is greater than zero.

    Returns
    -------
    pandas.DataFrame
        Copy of the filtered collision records.

    Raises
    ------
    ValueError
        If mode is not supported.
    """

    if mode == "all":
        return df.copy()
    if mode not in MODE_COLUMNS:
        raise ValueError(f"Unknown transportation mode: {mode}")
    column = MODE_COLUMNS[mode]
    return df.loc[df[column] > 0].copy()