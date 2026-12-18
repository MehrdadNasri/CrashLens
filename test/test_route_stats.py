import pytest 
import pandas as pd
import numpy as np 
from crashlens import analyzing_routes as ar

routes = ["A", "B"]

def make_sample_routes_df(routes):
    """
    Making a sample Routes dataframe with the 2 route ID's, a distance, 
    and an estimated time"""
    routes_df = pd.DataFrame({
        "route_id": routes,
        "distance_mi": [5.32, 4.32],
        "duration_min": [16, 25]})
    return routes_df

def make_incidents_along_routes_df():
    """Pulling from the crash dataset, making a sample dataframe of sample rows/columns to test functions against.
    Even though some rows are not used in the tests so far, they are kept for future testing purposes
      when we implement more functions."""
    incidents_df = pd.DataFrame({
        "INCKEY": [1177, 44400, 374489, 384757, 44200, 31800],
        "longitude": [-122.334, -122.345, -122.383, -122.304, -122.331, -122.313],
        "latitutde": [47.611, 47.734, 47.560, 47.644, 47.618, 47.658],
        "crash_date": ["2013-03-30", "2005-12-21", "2024-09-03", "2025-02-22", "2005-08-03", "2004-02-17"],
        "crash_time": ["3:23:00 PM", "8:59:00 PM", "11:40:00 AM", "6:23:00 PM", None, "4:21:00 PM"],
        "crash_day": ["Saturday", "Wednesday", "Tuesday", "Saturday", "Wednesday", "Tuesday"],
        "has_time": [True, True, True, True, False, True],
        "COLLISIONTYPE": ["Sideswipe", "Pedestrian", "Parked Car","Head On", "Cycles", "Parked Car"],
        "SEVERITYCODE": [1, 2, 2, 1, 1, 1],
        "SEVERITYDESC": ["Property Damage Only Collision", "Injury Collision", "Injury Collision",
                         "Property Damage Only Collision", "Property Damage Only Collision", "Property Damage Only Collision"],
        "WEATHER": ["Clear", "Overcast", "Other", "Raining", "Clear", "Raining"],
        "ROADCOND": ["Dry", "Wet", "Unknown", "Wet", "Dry", "Wet"],
        "LIGHTCOND": ["Daylight", "Dark - Street Lights On", "Daylight", "Dark - Street Lights On", "Daylight", "Daylight"],
        "PEDCOUNT": [0, 1, 0, 0, 0, 0],
        "PEDCYLCOUNT": [0, 0, 0, 0, 1, 0],
        "VEHCOUNT": [2, 1, 2, 2, 1, 2],
        "INJURIES": [0, 0, 1, 0, 0, 0],
        "SERIOUSINJURIES": [0, 0, 0, 0, 0, 0],
        "FATALITIES": [0, 0, 0, 0, 0, 0],
        "t2m": [65, 49, 64, 52, np.nan, 47],
        "rh": [np.nan, 92.77, 77.97, 96.37, np.nan, 83],
        "spd": [6, 1, 0, 10, np.nan, 1],
        "pcp6": [0, 0, 0, 230, np.nan, 10],
        "route_id": ["A", "A","B","A","B", "B"]
    })
    return incidents_df


def test_smoke():
    """
    author: toireasamarie
    reviewer: Ellington-Chen1
    category: smoke test
    
    Testing that all functions that compare different statistics in our dataset work. """
    routes_df = make_sample_routes_df(routes)
    incidents_df = make_incidents_along_routes_df()

    ar.compare_routes(routes_df, incidents_df)
    ar.compare_categories(routes_df, incidents_df, "WEATHER")
    ar.compare_severity(routes_df, incidents_df)
    ar.compare_casualties(routes_df, incidents_df)
    ar.compare_annual(routes_df, incidents_df)
    ar.compare_monthly(routes_df, incidents_df)
    ar.compare_seasonal(routes_df, incidents_df)
    ar.compare_daily(routes_df, incidents_df)
    return
    
def test_oneshot_compare_routes():
    """
    author: toireasamarie
    reviewer: Ellington-Chen1
    category: one shot test

    Testing the collision counts along each route. 
      There are 3 assigned to Route A, and 3 assigned in Route B,
      so it should return [3,3]"""
    
    routes_df = make_sample_routes_df(routes)
    incidents_df = make_incidents_along_routes_df()
    summary = ar.compare_routes(routes_df, incidents_df)
    assert summary['collision_count'].tolist() == [3,3]
    assert summary['collisions_per_distance_mi'].tolist() == [3/5.32, 3/4.32]
    return 


def test_edge_compare_routes():
    """
    author: toireasamarie
    reviewer: Ellington-Chen1
    category: edge test
    
    This edge case is testing if the compare_routes function generates a ValueError
    when the incidents_df does not have a route_id column present. 
    """
    routes_df = make_sample_routes_df(routes)
    incidents_df = make_incidents_along_routes_df()

    incidents_df = incidents_df.drop(columns=["route_id"])

    with pytest.raises(ValueError, match="incidents_df must contain a route_id column"):
        ar.compare_routes(routes_df, incidents_df)
    return


def test_pattern_collision_count():
    """
    author: toireasamarie
    reviewer: Ellington-Chen1
    category: pattern test
    
    This is a pattern test that uses the known relationship between 
    collision count and collisions per distance when we hold distance constant. 
    As we multiply the number of incidents along a route but keep distance constant, 
    the collisions per distance should increase. 
    """
    def test(multiplier):
        routes_df = make_sample_routes_df(routes)
        incidents_df = make_incidents_along_routes_df()
        first_comparison = ar.compare_routes(routes_df , incidents_df)

        incidents_df = pd.concat([incidents_df] *  multiplier, ignore_index = True)
        incidents_df["INCKEY"] = np.arange(len( incidents_df))
        multiplied_comparison = ar.compare_routes(routes_df, incidents_df)

        assert np.allclose(multiplied_comparison["collision_count"], first_comparison["collision_count"] * multiplier)
        assert np.allclose(multiplied_comparison["collisions_per_distance_mi"], first_comparison["collisions_per_distance_mi"] * multiplier)
        
        return

    for multiplier in range(1, 101, 10):
        test(multiplier)
    return




