import pandas as pd

POPUP_FIELDS = {
    "COLLISIONTYPE": "Crash type",
    "crash_date": "Date",
    "SEVERITYDESC": "Severity",
    "INJURIES": "Injuries",
    "FATALITIES": "Fatalities",
}

def prepare_popup_data(df):
    """Prepare collision information for pupups."""

    columns = list(POPUP_FIELDS)
    records = df[["latitude", "longitude"] + columns].copy()
    #Simplify collision type and severity descriptions for better readability in popups
    records["COLLISIONTYPE"] = records["COLLISIONTYPE"].replace({
        "Rear Ended": "Rear-end collision",
        "Pedestrian": "Pedestrian collision",
        "Cycles": "Cyclist collision",
        "Angles": "Angle collision",
        "Head On": "Head-on collision",
        "Parked Car": "Parked vehicle collision",
        "Left Turn": "Left-turn collision",
        "Right Turn": "Right-turn collision",
        "Sideswipe": "Sideswipe collision",
        "Other": "Other collision"
})
    records["SEVERITYDESC"] = records["SEVERITYDESC"].replace({
        "Property Damage Only Collision": "Property damage only",
        "Injury Collision": "Injury",
        "Serious Injury Collision": "Serious injury",
        "Fatal Collision": "Fatal"
})
    # Show the most recent crash dates first on pop ups
    records = records.sort_values("crash_date", ascending=False)
    records["crash_date"] = (pd.to_datetime(records["crash_date"]).dt.strftime("%b %d, %Y"))
    values = records[columns].astype(object)
    values = values.where(values.notna(), "Unknown")
    records["record"] = list(values.itertuples(index=False, name=None))
    locations = (records.groupby(["latitude", "longitude"],sort=False)["record"].agg(list).reset_index())


    # Calculate crash statistics at each location
    summary = summarize_crashes_popups(df)

    # Add the summary information to each location
    locations = locations.join(summary, on=["latitude", "longitude"])
    
    return {
        "labels": list(POPUP_FIELDS.values()),
        "locations": locations.values.tolist(),
    }


def summarize_crashes_popups(df):
    """Calculate crash statistics for a group of collisions (We will use this for popup summaries)."""

    #Select columns used for crash summaries
    Popup_fields = df[["latitude", "longitude", "INJURIES", "SERIOUSINJURIES", "FATALITIES"]].copy()
    
    #Identify pedestrian and cyclist involved crashes
    Popup_fields["pedestrians"] = df["PEDCOUNT"] > 0
    Popup_fields["cyclists"] = df["PEDCYLCOUNT"] > 0


    #Calculate crash statistics at each location
    summary = Popup_fields.groupby(["latitude", "longitude"]).sum()

    return summary


