import pandas as pd
from pyproj import Transformer
from crashlens import weather

# The City's online crash data download.
SEATTLE_COLLISIONS_URL = (
    "https://data-seattlecitygis.opendata.arcgis.com/api/download/v1/items/5b98ff2b96b34af5b1e774cd9ec1f202/csv?layers=0"
)

#The columns we don't need for our analysis.
UNUSED_COLUMNS = [
    "OBJECTID", "SE_ANNO_CAD_DATA", "COLDETKEY", "REPORTNO",
    "INTKEY", "EXCEPTRSNCODE", "EXCEPTRSNDESC", "INCDATE",
    "DIAGRAMLINK", "REPORTLINK", "PEDROWNOTGRNT", "SDOTCOLNUM",
    "SPEEDING", "SEGLANEKEY", "CROSSWALKKEY", "HITPARKEDCAR",
    "SPDCASENO", "Added date", "Modified date",
    "Added by User", "Modified by",
    "SHAREDMICROMOBILITYCD", "SHAREDMICROMOBILITYDESC",
    "ADDR_SEGINTKEY", "ALLEY",
]

INTEGER_COLUMNS = [
    "INCKEY", "SEVERITYCODE", "PERSONCOUNT", "PEDCOUNT",
    "PEDCYLCOUNT", "VEHCOUNT", "INJURIES", "SERIOUSINJURIES",
    "FATALITIES",
]

def clean_collisions(raw):
    """Clean the crash data so it can be used on the map."""

    # 1. Drop unused columns. Skip any that are missing from the download.
    df = raw.drop(columns=UNUSED_COLUMNS, errors="ignore")

    # 2. Split the date and time. Also get the day of the week from the date. 
    parts = df["INCDTTM"].str.split(n=1)
    df["crash_date"] = pd.to_datetime(parts.str[0], format="%m/%d/%Y")
    df["crash_time"] = parts.str[1].astype("string")
    df["crash_day"] = df["crash_date"].dt.day_name()

    # 3. Turn IDs and counts into whole numbers.
    for column in INTEGER_COLUMNS:
        if column in df.columns:
            df[column] = df[column].astype("Int64")

    # 4. Turn the coordinates into numbers.
    df["x"] = pd.to_numeric(df["x"])
    df["y"] = pd.to_numeric(df["y"])
    df = df.dropna(subset=["x", "y"]).copy()

    # 5. Convert Seattle's original x and y to longitude and latitude.
    converter = Transformer.from_crs("EPSG:2926", "EPSG:4326", always_xy=True)
    longitude, latitude = converter.transform(
        df["x"].to_numpy(dtype=float),
        df["y"].to_numpy(dtype=float),
    )

    df["longitude"] = longitude
    df["latitude"] = latitude

    # 6. Keep valid coordinates and drop the original x and y columns.
    valid_longitude = df["longitude"].between(-180, 180)
    valid_latitude = df["latitude"].between(-90, 90)
    df = df[valid_longitude & valid_latitude]

    return df.drop(columns=["x", "y"]).reset_index(drop=True)


def load_collisions(path=SEATTLE_COLLISIONS_URL, add_weather=True,
                    update_weather=True,
                    max_weather_requests=weather.DEFAULT_MAX_REQUESTS):
    """
    Read the City CSV and return the cleaned crash data.
    
    Added bools add_weather and update_weather, to check for weather data for new crashes,
    and then merge with the cleaned data. !NS
    """
    raw = pd.read_csv(path, dtype="string")
    crashes = clean_collisions(raw)

    if not add_weather:
        return crashes

    if update_weather:
        stored = weather.update_weather(crashes, max_requests=max_weather_requests)
    else:
        stored = None
    return weather.add_weather(crashes, stored)
