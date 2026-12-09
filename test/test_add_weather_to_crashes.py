import sys
from pathlib import Path

import numpy as np
import pandas as pd

# make src/ importable whether or not the package is installed
# AI assist to crate tests
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from crashlens import add_weather_to_crashes as aw


def make_crashes():
    # winter (PST, UTC-8), summer (PDT, UTC-7), and date-only crashes
    return pd.DataFrame({
        "_row": [0, 1, 2],
        "crash_date": ["2015-01-15", "2015-07-15", "2015-07-15"],
        "crash_time": ["5:00:00 PM", "11:10:00 AM", np.nan],
        "x": [-122.30, -122.30, -122.30],
        "y": [47.60, 47.60, 47.60],
    })


def make_weather():
    # "near" sits on the crashes but has no t2m in July; "far" is ~5 km away
    # "far" also reports a 6-h pcp6 total at 00Z, after the July crash
    times = pd.to_datetime(["2015-01-16 01:00", "2015-07-15 18:00",
                            "2015-01-16 01:00", "2015-07-15 18:00",
                            "2015-07-16 00:00"], utc=True)
    wx = pd.DataFrame({
        "refid": pd.Categorical(["near", "near", "far", "far", "far"]),
        "datetime": times,
        "t2m":  [40.0, np.nan, 41.0, 70.0, np.nan],
        "rh":   [90.0, np.nan, 91.0, 50.0, np.nan],
        "spd":  [3.0, 4.0, 5.0, 6.0, np.nan],
        "dir":  [180.0, 200.0, 190.0, 210.0, np.nan],
        "gust": [np.nan] * 5,
        "pcp6": [np.nan, np.nan, np.nan, np.nan, 12.0],
        "lat":  [47.60, 47.60, 47.645, 47.645, 47.645],
        "lon":  [-122.30] * 5,
    })
    return wx


def run_matching():
    crashes = aw.crash_times_to_utc(make_crashes())
    wx = make_weather()
    stations = aw.station_table(wx)
    t0 = wx["datetime"].min().floor("D")
    lookup = aw.build_lookup(wx, stations, t0)
    ranks = aw.nearest_station_ranks(crashes["y"], crashes["x"], stations)
    for g in aw.GROUPS:
        crashes = aw.fill_from_ranked_stations(crashes, wx, stations, lookup,
                                               ranks, t0, g)
    return aw.attach_pcp6(crashes, wx, stations)


def test_local_time_converted_to_utc():
    c = aw.crash_times_to_utc(make_crashes())
    assert c["crash_time_utc"][0] == pd.Timestamp("2015-01-16 01:00", tz="UTC")
    assert c["crash_time_utc"][1] == pd.Timestamp("2015-07-15 18:10", tz="UTC")
    assert pd.isna(c["crash_time_utc"][2])


def test_nearest_station_and_fallback():
    c = run_matching()
    # January: nearest station has data
    assert c["wx_thermo_station"][0] == "near" and c["t2m"][0] == 40.0
    # July: nearest has no t2m, so thermo falls back to "far" ...
    assert c["wx_thermo_station"][1] == "far" and c["t2m"][1] == 70.0
    # ... but wind still comes from "near"
    assert c["wx_wind_station"][1] == "near" and c["spd"][1] == 4.0
    # date-only crash gets no weather
    assert np.isnan(c["t2m"][2])


def test_pcp6_from_report_at_or_after_crash():
    c = run_matching()
    assert c["pcp6"][1] == 12.0
    assert c["wx_pcp6_valid_utc"][1] == pd.Timestamp("2015-07-16 00:00", tz="UTC")
