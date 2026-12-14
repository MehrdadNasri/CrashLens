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
    """Gets alternative routes from OpenRouteService.
    Origin and destination are (longitude, latitude) tuples"""
    
    if mode not in ORS_ROUTING_PROFILES:
        raise ValueError(f"Unknown routing mode: {mode}")
    
    # set API request to timeout if takes too long
    client = openrouteservice.Client(key=api_key, timeout=30, retry_over_query_limit=False)
    return client.directions(
        coordinates=[origin, destination],
        profile=ORS_ROUTING_PROFILES[mode],
        format="geojson",
        units="m",                  # meters
        instructions=False,         # wont be using navigation instructions for now
        alternative_routes={
            "target_count": 3,      # how many alternative routes we want
            "share_factor": 0.8,    # how much the alternatives overlap
            "weight_factor": 1.5    # how much worse alternatives can be than best route
        }
    )

def get_routes(origin, destination, mode, api_key):
    """Converts ORS GeoJSON response into GeoDataFrame"""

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
    """Joins crash data with routes using a spatial buffer.
    Returns the original crash data plus route_id. An incident 
    can be in multiple rows if it belongs to more than one route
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
    """Filters collisions by transportation mode"""
    if mode == "all":
        return df.copy()
    if mode not in MODE_COLUMNS:
        raise ValueError(f"Unknown transportation mode: {mode}")
    column = MODE_COLUMNS[mode]
    return df.loc[df[column] > 0].copy()