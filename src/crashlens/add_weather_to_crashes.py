import argparse
import time
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

"""
attach nearest-station, nearest-hour weather observations to Seattle crashes.
we pick the closest station for which valid values exist, not interpolating any weather values.

you must supply a weather dataset with columns matching the names in 'WX_VARS'.

AI search provided examples of efficent/optimized code for indexing through the large datasets.
"""


LOCAL_TZ = "America/Los_Angeles"
LAT0 = 47.6
KM_PER_DEG_LAT = 110.57
KM_PER_DEG_LON = 111.32 * np.cos(np.deg2rad(LAT0))
K_NEIGHBORS = None
PCP6_TOLERANCE = pd.Timedelta("6h")
PCP6_HOURS = (0, 6, 12, 18)

WX_VARS = ["pcp6", "t2m", "rh", "dir", "spd", "gust"]
GROUPS = {
    "thermo": {"key": "t2m", "vars": ["t2m", "rh"]},
    "wind":   {"key": "spd", "vars": ["spd", "dir", "gust"]},
}

# picked bounds based on prior knowledge of Seattle meteorology
QC_BOUNDS = {
    "t2m":  (0.0, 110.0),
    "rh":   (1.0, 100.0),
    "spd":  (0.0, 60.0),
    "gust": (0.0, 70.0),
    "dir":  (0.0, 360.0),
    "pcp6": (0.0, np.inf),
}

# read from the user's crash dataset, or from the dataset in our repo (it is currently zipped)
def load_crashes(path):
    """read crash data csv and add an id"""
    df = pd.read_csv(path, low_memory=False)
    df["_row"] = np.arange(len(df))
    return df


# times in the original crash dataset come in either pdt or pst depending on the time of year
def crash_times_to_utc(df):
    """
    convert from pdt/pst to utc, then find the nearest hour for looking in the weather dataset.
    add a flag to see if that crash has a time (has_time)
    """
    local_naive = pd.to_datetime(
        df["crash_date"].astype(str) + " " + df["crash_time"].astype(str),
        format="%Y-%m-%d %I:%M:%S %p",
        errors="coerce",
    )
    local = local_naive.dt.tz_localize(
        LOCAL_TZ, ambiguous="NaT", nonexistent="shift_forward"
    )
    df["has_time"] = df["crash_time"].notna()
    df["crash_time_utc"] = local.dt.tz_convert("UTC")
    df["wx_time_utc"] = df["crash_time_utc"].dt.round("h")
    return df


# read from the user's weather dataset, which must be in a format of WX_VARS.
# not posting our weather dataset into the repo for now
def load_weather(path):
    """read the columns in WX_VARS from the weather dataset"""

    dtypes = {v: "float32" for v in WX_VARS + ["lat", "lon"]}
    dtypes["refid"] = "category"
    wx = pd.read_csv(
        path,
        usecols=["refid", "datetime"] + WX_VARS + ["lat", "lon"],
        dtype=dtypes,
    )
    wx["datetime"] = pd.to_datetime(
        wx["datetime"], format="%Y-%m-%d %H:%M:%S", utc=True
    )
    wx = wx.drop_duplicates(subset=["refid", "datetime"], keep="first")
    return wx.reset_index(drop=True)


def qc_weather(wx):
    """use qc bounds to remove implausible values"""

    for var, (lo, hi) in QC_BOUNDS.items():
        bad = (wx[var] < lo) | (wx[var] > hi)
        wx.loc[bad, var] = np.nan
    return wx


def station_table(wx):
    """check if each station ever gives pcp6 values, and sort median lat/lon values."""

    st = wx.groupby("refid", observed=True).agg(
        lat=("lat", "median"),
        lon=("lon", "median"),
        has_pcp6=("pcp6", lambda s: s.notna().any()),
    )
    return st.reset_index()

# need to see how far away from the crash site is the station from which we are pulling data
def to_km(lat, lon):
    """find km values for lat/lons"""
    
    lat = np.asarray(lat, dtype=float)
    lon = np.asarray(lon, dtype=float)
    return np.column_stack([lon * KM_PER_DEG_LON, lat * KM_PER_DEG_LAT])


def nearest_station_ranks(crash_lat, crash_lon, stations, k=K_NEIGHBORS):
    """
    give the closest stations for each crash, for crashes with lat/lon
    """

    k = len(stations) if k is None else min(k, len(stations))
    tree = cKDTree(to_km(stations["lat"], stations["lon"]))
    xy = to_km(crash_lat, crash_lon)
    ok = np.isfinite(xy).all(axis=1)

    idx = np.full((len(xy), k), -1, dtype=np.int64)
    dist = np.full((len(xy), k), np.nan)
    d, i = tree.query(xy[ok], k=k)
    if k == 1:
        d, i = d[:, None], i[:, None]
    idx[ok], dist[ok] = i, d
    return idx, dist


def build_lookup(wx, stations, t0):
    """
    lookup table to search quickly through the weather data.
    """
    
    n_st = len(stations)
    st_code = pd.Categorical(wx["refid"], categories=stations["refid"]).codes
    hour = ((wx["datetime"] - t0) // pd.Timedelta("1h")).to_numpy(np.int64)
    keys = hour * n_st + st_code.astype(np.int64)
    order = np.argsort(keys, kind="stable")
    return keys[order], order


def crash_hour_index(times, t0):
    """index times as integers for crash times."""
    h = ((times - t0) // pd.Timedelta("1h"))
    return h.fillna(-1).to_numpy(np.int64)


def fill_from_ranked_stations(crashes, wx, stations, lookup, ranks, t0, group):
    """
    for a crash and a group (of variables; i.e. thermodynamics),
    pick those variables from the nearest station at the nearest hour
    """
    cfg = GROUPS[group]
    keys_sorted, order = lookup
    idx, dist = ranks
    n_st = len(stations)
    n = len(crashes)

    crash_h = crash_hour_index(crashes["wx_time_utc"], t0)
    key_vals = wx[cfg["key"]].to_numpy()

    out = {v: np.full(n, np.nan, dtype="float32") for v in cfg["vars"]}
    src_station = np.full(n, -1, dtype=np.int64)
    src_dist = np.full(n, np.nan)
    unfilled = (crash_h >= 0) & (idx[:, 0] >= 0)

    for r in range(idx.shape[1]):
        if not unfilled.any():
            break
        want = crash_h * n_st + idx[:, r]
        pos = np.searchsorted(keys_sorted, want)
        pos = np.clip(pos, 0, len(keys_sorted) - 1)
        hit = unfilled & (keys_sorted[pos] == want)
        rows = order[pos]                     # rows in wx
        hit &= ~np.isnan(key_vals[rows])
        if not hit.any():
            continue
        for v in cfg["vars"]:
            out[v][hit] = wx[v].to_numpy()[rows[hit]]
        src_station[hit] = idx[hit, r]
        src_dist[hit] = dist[hit, r]
        unfilled &= ~hit

    for v in cfg["vars"]:
        crashes[v] = out[v]
    names = stations["refid"].astype(str).to_numpy()
    crashes[f"wx_{group}_station"] = np.where(
        src_station >= 0, names[np.clip(src_station, 0, None)], None
    )
    crashes[f"wx_{group}_dist_km"] = src_dist
    return crashes


def attach_pcp6(crashes, wx, stations):
    """
    get pcp6 from the nearest station that reports it; usually from KBFI (boeing field), which isn't particularly close
    """
    pst = stations[stations["has_pcp6"]].reset_index(drop=True)
    idx, dist = nearest_station_ranks(crashes["y"], crashes["x"], pst, k=None)
    names = pst["refid"].astype(str).to_numpy()

    right = wx.loc[wx["pcp6"].notna() & wx["datetime"].dt.hour.isin(PCP6_HOURS),
                   ["refid", "datetime", "pcp6"]].copy()
    right["refid"] = right["refid"].astype(str)
    right = right.rename(columns={"datetime": "t_valid"}).sort_values("t_valid")

    n = len(crashes)
    pcp6 = np.full(n, np.nan)
    src = np.full(n, None, dtype=object)
    src_dist = np.full(n, np.nan)
    t_valid = pd.Series(pd.NaT, index=range(n), dtype="datetime64[ns, UTC]")
    t = crashes["crash_time_utc"].reset_index(drop=True)
    unfilled = (t.notna().to_numpy()) & (idx[:, 0] >= 0)

    for r in range(idx.shape[1]):
        if not unfilled.any():
            break
        pos = np.flatnonzero(unfilled)
        left = pd.DataFrame({"pos": pos, "t": t.iloc[pos].to_numpy(),
                             "refid": names[idx[pos, r]]}).sort_values("t")
        m = pd.merge_asof(left, right, left_on="t", right_on="t_valid",
                          by="refid", direction="forward",
                          tolerance=PCP6_TOLERANCE)
        m = m[m["pcp6"].notna()]
        if m.empty:
            continue
        p = m["pos"].to_numpy()
        pcp6[p] = m["pcp6"].to_numpy()
        src[p] = m["refid"].to_numpy()
        src_dist[p] = dist[p, r]
        t_valid.iloc[p] = m["t_valid"].to_numpy()
        unfilled[p] = False

    crashes["pcp6"] = pcp6
    crashes["wx_pcp6_station"] = src
    crashes["wx_pcp6_dist_km"] = src_dist
    crashes["wx_pcp6_valid_utc"] = t_valid.to_numpy()
    return crashes


def summarize(crashes):
    n = len(crashes)
    timed = crashes["has_time"].sum()
    print(f"\nCrashes: {n:,}   with time: {timed:,}   "
          f"with valid UTC time: {crashes['crash_time_utc'].notna().sum():,}")
    for v in ["t2m", "rh", "spd", "dir", "gust", "pcp6"]:
        k = crashes[v].notna().sum()
        print(f"  {v:5s} filled: {k:8,}  ({100*k/n:5.1f}% of all, "
              f"{100*k/max(timed,1):5.1f}% of timed)")
    for g in GROUPS:
        d = crashes[f"wx_{g}_dist_km"]
        print(f"  {g} station distance km: "
              + ", ".join(f"p{q}={d.quantile(q/100):.2f}" for q in (50, 90, 99)))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--crashes", default="Seattle_Crashes_Cleaned.csv")
    ap.add_argument("--wx", default="wx_data_download/wx_data/all_years.csv")
    ap.add_argument("--out", default="Seattle_Crashes_with_wx.csv")
    args = ap.parse_args()

    t_start = time.time()
    print("loading crash data")
    crashes = crash_times_to_utc(load_crashes(args.crashes))

    print("loading weather data")
    wx = qc_weather(load_weather(args.wx))
    stations = station_table(wx)
    print(f"  {len(wx):,} obs from {len(stations)} stations "
          f"({stations['has_pcp6'].sum()} report pcp6)")

    t0 = wx["datetime"].min().floor("D")
    lookup = build_lookup(wx, stations, t0)
    ranks = nearest_station_ranks(crashes["y"], crashes["x"], stations)

    print("Matching ...")
    for g in GROUPS:
        crashes = fill_from_ranked_stations(crashes, wx, stations, lookup,
                                            ranks, t0, g)
    crashes = attach_pcp6(crashes, wx, stations)

    crashes = crashes.sort_values("_row").drop(columns="_row")
    summarize(crashes)

    crashes.to_csv(args.out, index=False)
    print(f"\nWrote {args.out}  ({time.time() - t_start:.0f} s)")


if __name__ == "__main__":
    main()
