import pandas as pd
import pytest
import streamlit as st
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
    df = sample_df()
    data_filter(df,sample_button_values(0,24))
    return

def test_oneshot_invalid_dataframe():
    string = "abc"
    with pytest.raises(TypeError) as error:
        data_filter(string, sample_button_values(0,24))
    print("visually check if error return is correct:", error.value)

def test_edgecase_no_variables_selected():
    df = sample_df()
    with pytest.warns(UserWarning) as warning:
        data_filter(df, false_button_values())
    print(warning[0].message)

time_pairs = list(combinations_with_replacement(range(25), 2))
def test_pattern_time_of_day():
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