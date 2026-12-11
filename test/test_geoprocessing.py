import pytest
import pandas as pd
from crashlens.geoprocessing import filter_collisions

# just checking if the function runs
def test_filter_collisions_smoke():
    """
    author: Miguel Velez
    reviewer: Nick Shepard
    category: smoke test
    """
    df = pd.DataFrame({"PEDCOUNT": [0, 1, 2]})
    filter_collisions(df, "walking")
     
# testing whether filter works as expected
def test_filter_collisions_oneshot():
    """
    author: Miguel Velez
    reviewer: Nick Shepard
    category: one shot test
    """
    df = pd.DataFrame({"PEDCOUNT": [0, 1, 2, 0]})
    result = filter_collisions(df, "walking")
    assert result["PEDCOUNT"].tolist() == [1, 2]


# testing that the right error is raised when someone types in a category we dont have
def test_filter_collisions_edge():
    """
    author: Miguel Velez
    reviewer: Nick Shepard
    category: edge
    """
    df = pd.DataFrame({"PEDCOUNT": [0, 1, 2]})
    with pytest.raises(ValueError):
        filter_collisions(df, "scooter")


# testing whether we get the right number of rows when filtering for walking
def test_filter_collisions_pattern():
    """
    author: Miguel Velez
    reviewer: Nick Shepard
    category: pattern
    """
    for n in [1, 5, 10, 20]:
        df = pd.DataFrame({"PEDCOUNT": [0, 1, 0, 2] * n})
        result = filter_collisions(df, "walking")
        assert len(result) == 2 * n
        assert result["PEDCOUNT"].tolist() == [1, 2] * n