""" Testing script for the function data_filter in the script dashboard_ui.py.

This test module creates artificial dataframes for the purpose of testing the 
data_filter function performance under specific smoke, one-shot, edge case, and 
pattern tests.

Typical usage case: in cloned repository terminal
    python -m pytest test/test_dashboard_ui.py -v -s

Functions
---------
sample_df
    Create a fake dataframe for testing 
sample_button_values
    Create a fake dictionary associated with the dataframe with all True values
false_button_values
    Create a fake dictionary with all False or impossible values
sample_time_df
    Create a fake dictionary with all possible pairs of time range values

test_smoke_data_filter
    Run data_filter with sample_df to ensure data_filter returns no errors
test_one_shot_subset_df
    Choose sample_df as the base df and create filtered df from 
    sample_button_values(0,10) and check if the filtered df is a subset of the base df
test_edgecase_string_parameter_invalid_dataframe
    Run data_filter with string input instead of data frame to test for correctly
    raising TypeError about incorrect parameter type
test_edgecase_no_variables_selected
    Run data_filter with all false categorical and impossible time numeric inputs
    to test for correctly raising UserWarning about false inputs
test_pattern_time_of_day
    Run data_filter with all possible time pairing numeric inputs to ensure correctly
    outputting a real data frame in all real pairings (including one impossible pairing)

Notes
-----
fake dataframes will need to be updated as data_filter incorporates new filter variables
"""

import pandas as pd
import pytest
from crashlens.dashboard_ui import data_filter
from itertools import combinations_with_replacement

def sample_df():
    df = pd.DataFrame({
            "VEHCOUNT": [0,0,1,2,0],
            "PEDCOUNT": [2,1,1,0,0],
            "PEDCYLCOUNT": [0,1,1,1,2],
            "SEVERITYDESC": ["Property Damage Only Collision", "Injury Collision", "Serious Injury Collision", "Fatal Collision", "Fatal Collision"],
            "crash_day": ["Monday","Monday","Sunday","Tuesday","Friday"],
            "crash_time": ["8:00:00 PM", "9:21:22 AM", "5:12:00 AM", "12:00:00 PM", "1:59:32 PM"]})
    return df

def sample_button_values(min_hour, max_hour):
    filter_states = {
        "categorical" : {"road_user": {"All": True},
                         "severity": {"All": True},
                         "day_of_week": {"All": True}},
        "numeric": {"time": list(range(min_hour,max_hour + 1))}        
    }
    return filter_states

def false_button_values():
    filter_states = {
        "categorical": {"road_user": {"All": False},
                        "severity": {"All": False},
                        "day_of_week": {"All": False}},
        "numeric": {"time": list(range(0, 25))}
        }
    return filter_states

def sample_time_df():
    return pd.DataFrame({
        "VEHCOUNT": [1] * 24,
        "PEDCOUNT": [0] * 24,
        "PEDCYLCOUNT": [0] * 24,
        "SEVERITYDESC": ["Injury Collision"] * 24,
        "crash_day": ["Monday"] * 24,
        "crash_time": pd.date_range(
            start="2025-01-01 00:00:00",
            periods=24,
            freq="h"
        ).strftime("%I:%M:%S %p")
    })

def test_smoke_data_filter():
    '''
    author: ellington-chen1
    reviewer: toireasamarie
    category: smoke test
    '''
    df = sample_df()
    data_filter(df,sample_button_values(0,24))
    return

def test_one_shot_subset_df():
    '''
    author: ellington-chen1
    reviewer: toireasamarie
    category: one shot test
    '''
    df = sample_df()
    filtered_df = data_filter(df,sample_button_values(0,10))
    assert len(filtered_df.merge(df)) == len(filtered_df)
    assert len(filtered_df) == 2

    expected_filtered_df = df.iloc[[1, 2]]
    pd.testing.assert_frame_equal(filtered_df, expected_filtered_df)

def test_edgecase_string_parameter_invalid_dataframe():
    '''
        author: ellington-chen1
        reviewer: toireasamarie
        category: edge case test
        '''
    string = "abc"
    with pytest.raises(TypeError) as error:
        data_filter(string, sample_button_values(0,24))
    print("visually check if error return is correct:", error.value)

def test_edgecase_no_variables_selected():
    '''
        author: ellington-chen1
        reviewer: toireasamarie
        category: edge case test
        '''
    df = sample_df()
    with pytest.warns(UserWarning) as warning:
        data_filter(df, false_button_values())
    print(warning[0].message)

time_pairs = list(combinations_with_replacement(range(25), 2))
def test_pattern_time_of_day():
    '''
        author: ellington-chen1
        reviewer: toireasamarie
        category: pattern test
        '''
    df = sample_time_df()

    for min_hour,max_hour in time_pairs:
        filter_states = {
            "categorical": {"road_user": {"All": True},
                            "severity": {"All": True}},
            "numeric": {"time": list(range(min_hour, max_hour + 1))}
        }

        filtered_df = data_filter(df, filter_states)

        if min_hour == 24:
            assert filtered_df.empty
        else:
            assert not filtered_df.empty