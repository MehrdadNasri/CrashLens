MODE_COLUMNS = {
    "walking": "PEDCOUNT",
    "cycling": "PEDCYLCOUNT",
    "driving": "VEHCOUNT",
}

def filter_collisions(df, mode="all"):
    """Filter collisions by transportation mode"""
    if mode == "all":
        return df.copy()
    if mode not in MODE_COLUMNS:
        raise ValueError(f"Unknown transportation mode: {mode}")
    column = MODE_COLUMNS[mode]
    return df.loc[df[column] > 0].copy()