"""
! NS/
Switched to downloading weather from open-meteo, rather than a credentialed SQL database

-if no weather data in Data/Seattle_City_Crash_Data:
    - run python -m crashlens.weather --crashes *crash csv*
-otherwise, data.py will check if new crashes have been added/updated, and downloads more
weather data if needed.

Weather Models: HRRR (3 km horizontal grid spacing) from 2018-01-01 00 UTC onwards;
before that ERA5 (10-25 km horizontal grid spacing), or for hours where HRRR data is missing.

Columns this code added to the crashes dataset: wx_time_utc, t2m (2-meter temperature; degrees Fahrenheit),
rh (relative humidity; %), precip and precip_6h (inches in the 1 and 6 hours ending at wx_time_utc),
spd and gust (sustain wind speed and instantaneous wind gusts; knots), dir (wind direction; degrees),
wx_source (which model, or none), wx_lat and wx_lon (center of closest model cell),
and wx_dist_km (distance from collision to the model cell center).

AI assistance to debug/improve open-meteo downloading code (I kept getting request limited for downloading too large files), and optimize merging
weather data into crash data (in _nearest: use cKDTree from scipy instead of indexing through the datasets each time for the closest point)

/ NS!

"""

import os
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from scipy.spatial import cKDTree

LOCAL_TZ = "America/Los_Angeles"
HRRR_START = pd.Timestamp("2018-01-01", tz="UTC") # hi resolution data availble for our crashes after 2018
BASELINE_PATH = (Path(__file__).resolve().parents[2] / "Data"
                 / "Seattle_City_Crash_Data" / "crash_weather.csv.gz")
LOCAL_PATH = Path.home() / ".cache" / "crashlens" / "crash_weather_local.csv.gz" # for updating weather with new crashes
DEFAULT_MAX_REQUESTS = 10   # open meteo limits

# model: (download url, (dx, dy) horizontal grid spacing of that model in degrees, and days behind real time)
MODELS = {
    "gfs_hrrr": ("https://historical-forecast-api.open-meteo.com/v1/forecast",
                 (0.027, 0.04), 1),
    "era5_seamless": ("https://archive-api.open-meteo.com/v1/archive", (0.1, 0.1), 6),
}
BATCH = 10                                # points per request
HOUR_BUDGET, MINUTE_BUDGET = 4500, 550    # free tier of open meteo: 5000/hr, 600/min

# renaming vars from open meteo parlance to those we'll put in teh dataset
HOURLY_VARS = {"temperature_2m": "t2m", "relative_humidity_2m": "rh",
               "precipitation": "precip", "wind_speed_10m": "spd",
               "wind_direction_10m": "dir", "wind_gusts_10m": "gust"}
WX_COLUMNS = list(HOURLY_VARS.values()) + ["precip_6h"]
KEY_COLUMNS = ["INCKEY", "INCDTTM", "latitude", "longitude"] # columns I need to find the right weather data, and eventually map back to a particular crash (with INCKEY)
OUT_COLUMNS = ["wx_time_utc", *WX_COLUMNS, "wx_source", "wx_lat", "wx_lon", "wx_dist_km"]
FILE_COLUMNS = KEY_COLUMNS + OUT_COLUMNS

KM_PER_DEG = np.array([111.32 * np.cos(np.deg2rad(47.6)), 110.57])   # (lon, lat) at seattle's lat

# AI disclosure: used AI to debug open-meteo downloading code; it recommended this error class for exceeding maximum requests.
class DailyLimitError(RuntimeError):
    """max request limit from open-meteo"""


def crash_times_utc(crashes):
    """
    this function given crash day/hour into UTC, or ambiguous if they're during fall back

    Parameters
    ----------
    crashes : pandas.DataFrame

    Returns
    -------
    local : pandas.Series
        UTC datetimes
    """

    if "INCDTTM" not in crashes.columns:
        raise ValueError("crashes must have an INCDTTM column")
        
    local = pd.to_datetime(crashes["INCDTTM"], format="%m/%d/%Y %I:%M:%S %p", errors="coerce")
    local = local.dt.tz_localize(LOCAL_TZ, ambiguous="NaT", nonexistent="shift_forward")
    
    return local.dt.tz_convert("UTC").dt.round("h")


def _km(lat, lon):
    """
    This function takes in a PD series of (lat/lon), and computes those from degrees to distance in km

    Parameters
    ----------
    lat : list
    lon : list

    Returns
    -------
    numpy.ndarray
        an nx2 array, where n is the number of lats/lons, with the 'x' and 'y' coordinates converted into km,
        for distance-calculating purposes.
    """
    return np.column_stack([np.asarray(lon, float), np.asarray(lat, float)]) * KM_PER_DEG


# read our currently downloaded weather; merge with newly downloaded data, check if up to date



def read_weather(*paths):
    """
    read downloaded weather from the given files (default: baseline (in ~/Data), and local (if we've downloaded new weather data)); later files win.

    Parameters
    ----------
    *paths : str or pathlib.Path
        strings or path variables to weather data

    Returns
    -------
    pandas.DataFrame
        INCKEY as before for identifying crashes, date/time, lat/lon, closest UTC hour, weather values, and which model was used.
    """
    paths = paths or (BASELINE_PATH, LOCAL_PATH)
    frames = [pd.read_csv(p, dtype={"INCKEY": "Int64", "INCDTTM": "string", "wx_source": "string", "wx_time_utc": "string"})
              for p in paths if Path(p).exists()]
    if not frames:
        return pd.DataFrame(columns=FILE_COLUMNS).astype({"INCKEY": "Int64"})
    weather = pd.concat(frames, ignore_index=True).drop_duplicates("INCKEY", keep="last")
    weather["wx_time_utc"] = pd.to_datetime(weather["wx_time_utc"], utc=True)
    return weather.reset_index(drop=True)


def _up_to_date(crashes, weather):
    """
    array of true if we got all weather from the CURRENT time/lat/lon. If those have been updated, false.

    Parameters
    ----------
    crashes : pandas.DataFrame
        our up-to-date crashes
    weather : pandas.DataFrame
        our existing weather data

    Returns
    -------
    numpy.ndarray
        array of True/False values for each INCKEY, to see if that weather row's time/date/lat/lon are up to date with crashes.
    """
    m = crashes[KEY_COLUMNS].merge(weather[KEY_COLUMNS], on="INCKEY", how="left",
                                   suffixes=("", "_wx"))
    same = m["INCDTTM"].fillna("").to_numpy(str) == m["INCDTTM_wx"].fillna("").to_numpy(str)
    for c in ("latitude", "longitude"):
        same &= np.isclose(m[c].to_numpy(float), m[c + "_wx"].to_numpy(float), rtol=0, atol=1e-6)
    return same


# download new weather if needed

_recent_calls = []   # count recent requests to stay below the limit; also suggested by AI help for downloading open-meteo data

# AI assist to debug open-meteo download; kept exceeding limits, downloading from the wrong days/models.
def fetch_open_meteo(model, lat, lon, start, end):
    """
    download hourly weather at points (lat, lon) from start to end ('YYYY-MM-DD').
    returns lat, lon (the center of each model cell each point snapped to), time_utc, WX_COLUMNS.

    Parameters
    ----------
    model : str
        era5_seamless or gfs_hrrr depending on our time period
    lat, lon : pandas.Series
        floats
    start, end : str
        'YYYY-MM-DD'

    Returns
    -------
    pandas.DataFrame
        downloaded weather data for the given parameters; each row is a particular model at one hour
    """
    days = (pd.Timestamp(end) - pd.Timestamp(start)).days + 1
    weight = len(lat) * max(1, len(HOURLY_VARS) / 10) * max(1, days / 14)
    while True:   # wait if this request would go over the limit from open-meteo
        now = time.monotonic()
        _recent_calls[:] = [(t, w) for t, w in _recent_calls if now - t < 3600]
        hour = sum(w for _, w in _recent_calls)
        minute = sum(w for t, w in _recent_calls if now - t < 60)
        if not _recent_calls or (hour + weight <= HOUR_BUDGET and minute + weight <= MINUTE_BUDGET):
            break
        time.sleep(5)
    _recent_calls.append((now, weight))

    params = {"latitude": ",".join(f"{v:.4f}" for v in lat),
              "longitude": ",".join(f"{v:.4f}" for v in lon),
              "start_date": start, "end_date": end, "hourly": ",".join(HOURLY_VARS),
              "models": model, "timezone": "GMT", "temperature_unit": "fahrenheit",
              "wind_speed_unit": "kn", "precipitation_unit": "inch"}
    for attempt in range(3):
        try:
            r = requests.get(MODELS[model][0], params=params, timeout=120)
        except requests.RequestException:   # timeout, dropped connection, ...
            if attempt == 2:
                raise
            time.sleep(30 * (attempt + 1))
            continue
        if r.status_code == 200:
            break
        if r.status_code == 429 and "daily" in r.text.lower():
            raise DailyLimitError(r.text[:200])
        if r.status_code not in (429, 500, 502, 503, 504) or attempt == 2:
            raise RuntimeError(f"Open-Meteo error {r.status_code}: {r.text[:200]}")
        time.sleep(30 * (attempt + 1))

    data = r.json()
    frames = []
    for loc in data if isinstance(data, list) else [data]:
        df = pd.DataFrame({col: loc["hourly"][var] for var, col in HOURLY_VARS.items()},
                          dtype="float32")
        df["time_utc"] = pd.to_datetime(loc["hourly"]["time"], utc=True)
        df["lat"], df["lon"] = loc["latitude"], loc["longitude"]
        frames.append(df)
    wx = (pd.concat(frames).drop_duplicates(["lat", "lon", "time_utc"])
          .sort_values(["lat", "lon", "time_utc"]).reset_index(drop=True))
    # if missing any of 6 hours of precipitation data, return nan
    wx["precip_6h"] = (wx.groupby(["lat", "lon"])["precip"]
                       .transform(lambda s: s.rolling(6, min_periods=6).sum()))
    return wx


def _nearest(crashes, t, wx):
    """
    get weather at each collision's nearest grid cell in wx, at hour t. Query the wx df to find the closest (in km) model cells.

    Parameters
    ----------
    crashes : pandas.DataFrame
        crashes
    t : pandas.Series
        crash times in utc, rounded to the hour
    wx : pandas.DataFrame
        weather data from fetch_open_meteo()

    Returns
    -------
    m : pandas.DataFrame
        crash ids, columns for the weather variables, lat/lon of the closest model cell, and distance from that cell to the crash.
    """
    cells = wx[["lat", "lon"]].drop_duplicates().reset_index(drop=True)
    dist, i = cKDTree(_km(cells["lat"], cells["lon"])).query(
        _km(crashes["latitude"], crashes["longitude"]))
    keys = pd.DataFrame({"lat": cells["lat"].to_numpy()[i], "lon": cells["lon"].to_numpy()[i],
                         "time_utc": t.to_numpy()})
    m = keys.merge(wx, on=["lat", "lon", "time_utc"], how="left", validate="many_to_one")
    m = m.rename(columns={"lat": "wx_lat", "lon": "wx_lon"}).drop(columns="time_utc")
    m["wx_dist_km"] = dist
    return m


def _rows(crashes, t, source, wx=None):
    """
    Weather-file rows for these crashes.

    Parameters
    ----------
    crashes : pandas.DataFrame
        crashes
    t : pandas.Series
        crash times in utc, rounded to the hour
    source : str
        which model pulled from open-meteo for that collision, or missing
    wx : pandas.DataFrame, optional
        weather from _nearest()

    Returns
    -------
    pandas.DataFrame
        crashes with weather variables, and which model was pulled from open-meteo for each.
    """
    rows = crashes[KEY_COLUMNS].reset_index(drop=True).assign(
        wx_time_utc=t.to_numpy(), wx_source=source)
    if wx is not None:
        rows = pd.concat([rows, wx.reset_index(drop=True)], axis=1)
    return rows.reindex(columns=FILE_COLUMNS)


#  functions for accessing in data.py

# AI assist to debug how update and add weather integrate with data.py
def update_weather(crashes, target=None, baseline=None,
                   max_requests=DEFAULT_MAX_REQUESTS):
    """
    get weather for crashes that don't have it (or whose time or location
    was updated with this crash download), save it to target (default LOCAL_PATH),
    and return all stored weather we'll need in add_weather(). Crashes are
    grouped by model and month, one or a few requests per group. At most
    max_requests requests (due to open-meteo limits).

    Parameters
    ----------
    crashes : pandas.DataFrame
        crash data
    target : str or pathlib.Path, optional
        path to which to save new weather data
    baseline : str or pathlib.Path, optional
        path to existing wx data
    max_requests : int or None, optional
        request limit for open-meteo

    Returns
    -------
    pandas.DataFrame
        (potentially) updated weather data, if the crash data has changed or we've aquired new crashes (checked by _up_to_date)
    """
    target, baseline = target or LOCAL_PATH, baseline or BASELINE_PATH
    saved = read_weather(target)
    stored = read_weather(baseline, target)
    todo = crashes.loc[~_up_to_date(crashes, stored), KEY_COLUMNS].reset_index(drop=True)
    if todo.empty:
        return stored

    t = crash_times_utc(todo)
    now = pd.Timestamp.now(tz="UTC")
    available = {m: now - pd.Timedelta(days=lag) for m, (_, _, lag) in MODELS.items()}
    model = np.where(t >= HRRR_START, "gfs_hrrr", "era5_seamless")
    ready = (t <= pd.Series(model).map(available)).to_numpy()
    plan = pd.DataFrame({"model": model, "month": t.dt.strftime("%Y-%m")})[ready]
    groups = {k: list(v) for k, v in plan.groupby(["model", "month"]).groups.items()}

    new = [_rows(todo[t.isna()], t[t.isna()], "no_time")]   # nothing to download

    def save():
        """
            save a file with old rows and new rows so far.
        """
        if any(len(f) for f in new):
            out = pd.concat([f for f in [saved, *new] if len(f)], ignore_index=True)
            out = out.drop_duplicates("INCKEY", keep="last")
            Path(target).parent.mkdir(parents=True, exist_ok=True)
            tmp = Path(f"{target}.tmp")
            out.to_csv(tmp, index=False, compression="gzip")
            os.replace(tmp, target)

    n_requests, n_groups, stopped = 0, 0, None
    try:
        while groups:
            (mdl, month), idx = next(iter(groups.items()))
            sub, ts = todo.loc[idx], t.loc[idx]
            dlat, dlon = MODELS[mdl][1]
            points = pd.DataFrame({"lat": (sub["latitude"] / dlat).round() * dlat,
                                   "lon": (sub["longitude"] / dlon).round() * dlon}
                                  ).round(4).drop_duplicates()
            n = -(-len(points) // BATCH)
            if max_requests is not None and n_requests + n > max_requests:
                stopped = "request limit"
                break
            del groups[(mdl, month)]
            
            print(f"{mdl} {month}: {len(sub)} crashes, {n} request(s)")

            m0 = pd.Timestamp(f"{month}-01", tz="UTC")
            start = m0 - pd.Timedelta(days=1)   # a day early, if 6 hr precipitation is crossing midnight
            if mdl == "gfs_hrrr":
                start = max(start, HRRR_START)
            end = min(m0 + pd.offsets.MonthEnd(0), available[mdl])
            wx = pd.concat([fetch_open_meteo(mdl, p["lat"], p["lon"],
                                             f"{start:%Y-%m-%d}", f"{end:%Y-%m-%d}")
                            for p in (points.iloc[b:b + BATCH]
                                      for b in range(0, len(points), BATCH))])
            # points in different batches can snap to the same grid cell
            wx = wx.drop_duplicates(["lat", "lon", "time_utc"])
            n_requests += n

            got = _nearest(sub, ts, wx)
            ok = got["t2m"].notna().to_numpy()
            new.append(_rows(sub[ok], ts[ok], mdl, got[ok]))
            miss = np.asarray(idx)[~ok]
            if mdl == "gfs_hrrr":   # if data is missing in the HRRR time rang e (after 2018), check for coarser ERA5 data
                miss = miss[(t.loc[miss] <= available["era5_seamless"]).to_numpy()]
                if len(miss):
                    groups.setdefault(("era5_seamless", month), []).extend(miss)
            elif len(miss):
                new.append(_rows(todo.loc[miss], t.loc[miss], "missing"))

            n_groups += 1
            if n_groups % 5 == 0:
                save()
    except DailyLimitError:
        stopped = "Open-Meteo daily limit"
    # except Exception as err:   # network trouble must not break loading crashes
    #     stopped = f"error: {err}"
    finally:
        save()

    if stopped:
        left = sum(len(v) for v in groups.values())
        warnings.warn(f"weather update stopped ({stopped}); {left:,} crashes still have "
                      "no weather. run `python -m crashlens.weather` again.",
                      stacklevel=2)
    frames = [f for f in [stored, *new] if len(f)]
    return pd.concat(frames, ignore_index=True).drop_duplicates("INCKEY", keep="last")


def add_weather(crashes, weather=None):
    """
    take our downloaded weather data and merge it with crashes, or nan when we have no weather data.

    Parameters
    ----------
    crashes : pandas.DataFrame
        crash data
    weather : pandas.DataFrame, optional
        weather data, or check for saved weather data with read_weather()

    Returns
    -------
    pandas.DataFrame
        merged df with crash data and weather data
    """
    weather = read_weather() if weather is None else weather

    m = crashes[["INCKEY"]].merge(weather[["INCKEY"] + OUT_COLUMNS], on="INCKEY", how="left")
    ok = _up_to_date(crashes, weather)
    out = crashes.copy()
    for c in OUT_COLUMNS:
        out[c] = m[c].where(ok).to_numpy()
    return out


if __name__ == "__main__":
    """
        only for building our initial weather dataset, or downloading a new initial dataset.
        first build may exceed the daily open-meteo limit, but will save downloaded data -- run it again the next day to complete.
    """
    import argparse

    from crashlens.data import (
        RAW_COLLISIONS_PATH,
        clean_collisions,
        read_raw_collisions,
    )

    ap = argparse.ArgumentParser(description=f"Build {BASELINE_PATH.name}")
    ap.add_argument("--crashes", default=RAW_COLLISIONS_PATH,
                    help="raw City crash CSV or zip (path or URL)")
    args = ap.parse_args()

    crashes = clean_collisions(read_raw_collisions(args.crashes))
    stored = update_weather(crashes, target=BASELINE_PATH, baseline=BASELINE_PATH,
                            max_requests=None)
    print(add_weather(crashes, stored)["wx_source"].value_counts(dropna=False))
