import pandas as pd

from crashlens.data import clean_collisions


def test_smoke_data():
    """
        author: Mehrdad
        reviewer: Miguel
        category: smoke test
        justification: Making sure the data cleaning function can be called without errors"""
    raw = pd.DataFrame({
        "INCDTTM": ["01/01/2020 12:00", "02/02/2020 13:30"],
        "x": [1234567, 2345678],
        "y": [7654321, 8765432],
        "INCKEY": [1, 2],
        "SEVERITYCODE": [1, 2],
        "PERSONCOUNT": [1, 2],
        "PEDCOUNT": [0, 1],
        "PEDCYLCOUNT": [0, 0],
        "VEHCOUNT": [1, 2],
        "INJURIES": [0, 1],
        "SERIOUSINJURIES": [0, 0],
        "FATALITIES": [0, 0],
    })
    cleaned = clean_collisions(raw)
    assert cleaned.shape[0] == 2


def test_one_shot_data():
    """
        author: Mehrdad
        reviewer: Miguel
        category: one-shot test
        justification: Making sure the date is parsed correctly and the number of rows is correct"""
    
    raw = pd.DataFrame({
        "INCDTTM": ["01/07/2020 12:00", "02/12/2020 13:30"],
        "x": [1234567, 2345678],
        "y": [7654321, 8765432],
        "INCKEY": [1, 2],
        "SEVERITYCODE": [1, 2],
        "PERSONCOUNT": [1, 2],
        "PEDCOUNT": [0, 1],
        "PEDCYLCOUNT": [0, 0],
        "VEHCOUNT": [1, 2],
        "INJURIES": [0, 1],
        "SERIOUSINJURIES": [0, 0],
        "FATALITIES": [0, 0],
    })
    cleaned = clean_collisions(raw)
    assert cleaned.shape[0] == 2
    assert cleaned.iloc[0]["crash_date"] == pd.Timestamp("2020-01-07")
    assert cleaned.iloc[1]["crash_date"] == pd.Timestamp("2020-02-12")


def test_edge_case_data():
    """
        author: Mehrdad
        reviewer: Miguel
        category: edge case test
        justification: Making sure the cleaning drops the rows with a missing y coordinate and keeps the other rows"""
    raw = pd.DataFrame({
        "INCDTTM": ["01/01/2020 12:00", "02/02/2020 13:30", "03/03/2020 14:35"],
        "x": [1234567, 2345678, 3456789],
        "y": [7654321, 8765432, None],
        "INCKEY": [1, 2, 3],
        "SEVERITYCODE": [1, 2, 3],
        "PERSONCOUNT": [1, 2, 3],
        "PEDCOUNT": [0, 1, 2],
        "PEDCYLCOUNT": [0, 0, 1],
        "VEHCOUNT": [1, 2, 3],
        "INJURIES": [0, 1, 2],
        "SERIOUSINJURIES": [0, 0, 1],
        "FATALITIES": [0, 0, 1],
    })
    cleaned = clean_collisions(raw)
    assert cleaned.shape[0] == 2
    assert cleaned["INCKEY"].tolist() == [1, 2]

def test_pattern_data():
    """
    author: Mehrdad
    reviewer: Miguel
    category: pattern test
    justification: Test that the dates one week apart return the same crash_day across two different years."""
    raw = pd.DataFrame({
        "INCDTTM": ["12/25/2019 12:00", "01/01/2020 12:00", "01/08/2020 12:00"],
        "x": [1234567, 2345678, 3456789],
        "y": [7654321, 8765432, 9876543],
        "INCKEY": [1, 2, 3],
        "SEVERITYCODE": [1, 2, 2],
        "PERSONCOUNT": [1, 2, 2],
        "PEDCOUNT": [0, 1, 0],
        "PEDCYLCOUNT": [0, 0, 1],
        "VEHCOUNT": [1, 2, 1],
        "INJURIES": [0, 1, 1],
        "SERIOUSINJURIES": [0, 0, 1],
        "FATALITIES": [0, 0, 0],
    })
    cleaned = clean_collisions(raw)
    assert cleaned.iloc[0]["crash_day"] == "Wednesday"
    assert cleaned.iloc[1]["crash_day"] == "Wednesday"
    assert cleaned.iloc[2]["crash_day"] == "Wednesday"



