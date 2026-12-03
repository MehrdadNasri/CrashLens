import os
import folium
from folium.plugins import HeatMap

SEATTLE_CENTER = (47.619, -122.331)

def create_base_map(tiles="CartoDB positron", zoom=12):
    """Create a high-resolution interactive basemap"""
    api_key = os.environ["CARTO_API_KEY"]
    styles = {"CartoDB positron": "light_all", "CartoDB dark_matter": "dark_all",}
    style = styles[tiles]
    tile_url = (
        f"https://a.basemaps.cartocdn.com/{style}/"
        "{z}/{x}/{y}@2x.png"
        f"?key={api_key}"
    )
    return folium.Map(
        location=SEATTLE_CENTER,
        zoom_start=zoom,
        tiles=tile_url,
        attr=('&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>&copy; <a href="https://carto.com/attributions">CARTO</a>'),
        control_scale=True,
        zoom_control=True,
    )

HEATMAP_GRADIENT = {
    0.0: "#fff3b0",
    0.2: "#fec44f",
    0.4: "#fe9929",
    0.6: "#ec5228",
    0.8: "#cc204c",
    1.0: "#800026",
}

def add_collision_heatmap(m, df, radius=12, blur=16):
    """Add a collision density layer to an existing map"""
    locations = (df.groupby(["latitude", "longitude"]).size().reset_index(name="count"))
    heat_data = locations[["latitude", "longitude", "count"]].values.tolist()
    layer = HeatMap(
        heat_data,
        radius=radius,
        blur=blur,
        min_opacity=0.05,
        max_zoom=16,
        gradient=HEATMAP_GRADIENT,
        name="Collision density",
    )
    layer.add_to(m)
    return layer

def create_collision_map(df):
    """Create an interactive map of historical collisions"""
    m = create_base_map()
    add_collision_heatmap(m, df)
    return m