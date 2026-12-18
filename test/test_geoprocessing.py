import pytest
import pandas as pd
import geopandas as gpd
from shapely.geometry import LineString
from crashlens.geoprocessing import filter_collisions
from crashlens.geoprocessing import join_routes_to_crashes

# just checking if the function runs
def test_filter_collisions_smoke():
    """
    author: Miguel Velez
    reviewer: Nick Shepard
    category: smoke test
    """
    df = pd.DataFrame({"PEDCOUNT": [0, 1, 2]})
    filter_collisions(df, "walking")
     
# testing whether filter works as expected
def test_filter_collisions_oneshot():
    """
    author: Miguel Velez
    reviewer: Nick Shepard
    category: one shot test
    """
    df = pd.DataFrame({"PEDCOUNT": [0, 1, 2, 0]})
    result = filter_collisions(df, "walking")
    assert result["PEDCOUNT"].tolist() == [1, 2]


# testing that the right error is raised when someone types in a category we dont have
def test_filter_collisions_edge():
    """
    author: Miguel Velez
    reviewer: Nick Shepard
    category: edge
    """
    df = pd.DataFrame({"PEDCOUNT": [0, 1, 2]})
    with pytest.raises(ValueError):
        filter_collisions(df, "scooter")


# testing whether we get the right number of rows when filtering for walking
def test_filter_collisions_pattern():
    """
    author: Miguel Velez
    reviewer: Nick Shepard
    category: pattern
    """
    for n in [1, 5, 10, 20]:
        df = pd.DataFrame({"PEDCOUNT": [0, 1, 0, 2] * n})
        result = filter_collisions(df, "walking")
        assert len(result) == 2 * n
        assert result["PEDCOUNT"].tolist() == [1, 2] * n

def test_join_routes_to_crashes():
    '''One shot test of joining GeoDataframe line to crash dataframe
    Two colisions and one line, should get only one route id in the intersection'''
    df = pd.DataFrame({
        "latitude": [47.61, 47.65],
        "longitude": [-122.33, -122.35]
    })

    routes = gpd.GeoDataFrame(
        {"route_id": [1]},
        geometry=[LineString([(-122.33, 47.61), (-122.32, 47.61)])],
        crs="EPSG:4326"
    )

    result = join_routes_to_crashes(df, routes)

    assert len(result) == 1
    assert result["route_id"].tolist() == [1]