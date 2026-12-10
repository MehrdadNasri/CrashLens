import pandas as pd


POPUP_FIELDS = {
    "INCKEY": "Incident ID",
    "crash_date": "Date",
    "INJURIES": "Injuries",
}


def prepare_popup_data(df):
    """Prepare collision information grouped by location"""

    columns = list(POPUP_FIELDS)
    records = df[["latitude", "longitude"] + columns].copy()
    records["crash_date"] = (pd.to_datetime(records["crash_date"]).dt.strftime("%Y-%m-%d"))
    values = records[columns].astype(object)
    values = values.where(values.notna(), "Unknown")
    records["record"] = list(values.itertuples(index=False, name=None))
    locations = (records.groupby(["latitude", "longitude"],sort=False)["record"].agg(list).reset_index())
    
    return {
        "labels": list(POPUP_FIELDS.values()),
        "locations": locations.values.tolist(),
    }