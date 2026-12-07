import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "Data/Seattle_City_Crash_Data"

def load_data(filename):
    """ download a csv or zip file as a dataframe from the filename """
    if not isinstance(filename,str):
        raise TypeError(f"Expected a string, but got {type(filename).__name__}")
    if not filename.lower().endswith((".csv",".zip")):
        raise ValueError("File must end in .csv or .zip")
    
    file_path = DATA_DIR / filename
    if not file_path.is_file():
        raise FileNotFoundError(f"File not found in Data folder: {filename}, check pathing and/or filename")
    df = pd.read_csv(file_path)
    return df