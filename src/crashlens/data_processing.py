import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def load_data(file_path):
    """ download a csv or zip file as a dataframe from the repository relative path """
    if not isinstance(file_path,str):
        raise TypeError(f"Expected a string (which should be a filepath), but got {type(filename).__name__}")
    if not file_path.lower().endswith((".csv",".zip")):
        raise ValueError("File must end in .csv or .zip")

    true_path = ROOT / file_path
    if not true_path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}, check pathing and/or filename")
    df = pd.read_csv(true_path)
    return df