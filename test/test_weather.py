import pytest
import pandas as pd

from crashlens import weather


# TEST DATA
crashes=pd.DataFrame({
    "INCKEY": [1, 2, 3],
    "INCDTTM": ["1/15/2015 5:29:00 PM",
                "7/4/2019 9:15:00 PM",
                "3/2/2021"],
    "latitude": [47.6062, 47.6553, 47.5301],
    "longitude": [-122.3321, -122.3035, -122.3016],
})

crashes_updated=pd.DataFrame({
    "INCKEY": [1, 2, 3],
    "INCDTTM": ["1/15/2015 5:29:00 PM",
                "7/5/2019 9:15:00 PM",
                "3/2/2021"],
    "latitude": [47.6062, 47.6553, 47.5301],
    "longitude": [-122.3321, -122.3035, -122.3316],
})


# old (non-?)smoke test; check if we correctly add weather data to crash data
def test_add_weather(tmp_path):
    """
    author: shepardwx
    reviewer: Mehrdad
    category: smoke test
    """

    wx = weather.read_weather(tmp_path / "none.csv.gz")
    result = weather.add_weather(crashes, wx)

    # check num rows
    assert len(result) == 3

    # check order of keys
    assert list(result['INCKEY']) == [1,2,3]

    # check for wx variables
    assert 't2m' in result.columns
    assert 'rh' in result.columns

# new smoke test; just check that crash_times_utc runs without an error
def test_smoke_crash_times_utc():
    """
    author: shepardwx
    reviewer:
    category: smoke test
    """
    weather.crash_times_utc(crashes)



# one shot test; check that we convert correctly from pdt/pst to UTC, and don't give a time when local time is missing
def test_crash_times_utc():
    """
    author: shepardwx
    reviewer: Mehrdad
    category: one shot test
    """

    result=weather.crash_times_utc(crashes=crashes)

    assert result[0] == pd.Timestamp("2015-01-16 01:00", tz="UTC")
    assert result[1] == pd.Timestamp("2019-07-05 04:00", tz="UTC")
    assert pd.isna(result[2])

# edge test; see if we get 'False' from _up_to_date when a crash date has been updated.
def test__up_to_date():
    """
    author: shepardwx
    reviewer: Mehrdad
    category: edge test
    """

    result=weather._up_to_date(crashes,crashes_updated)

    assert list(result) == [True,False,False]
    
# pattern test; 
def test__km():
    """
    author: shepardwx
    reviewer: Mehrdad
    category: pattern test
    """

    lats=list(crashes['latitude'])
    lons=list(crashes['longitude'])

    for case_i in range(len(crashes)):
        result = weather._km([lats[case_i],lats[case_i]+1],[lons[case_i],lons[case_i]])
        difference = result[1] - result[0]
        assert list(difference) == pytest.approx([0,110.57])