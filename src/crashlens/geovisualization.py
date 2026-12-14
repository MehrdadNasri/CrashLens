import os
import folium
import pandas as pd
from pathlib import Path
from folium import MacroElement
from folium.plugins import HeatMap
from folium.template import Template
from crashlens.crash_popups import prepare_popup_data

SEATTLE_CENTER = (47.619, -122.331)

HEATMAP_GRADIENT = {
    0.0: "#fff3b0",
    0.2: "#fec44f",
    0.4: "#fe9929",
    0.6: "#ec5228",
    0.8: "#cc204c",
    1.0: "#800026",
}

def create_base_map(tiles="CartoDB positron", zoom=12):
    """Creates base layer using CARTO map"""
    api_key = os.environ["CARTO_API_KEY"]
    styles = {"CartoDB positron": "light_all", "CartoDB dark_matter": "dark_all",}
    style = styles[tiles]
    tile_url = (f"https://a.basemaps.cartocdn.com/{style}/"
                "{z}/{x}/{y}@2x.png"
                f"?key={api_key}")
    
    return folium.Map(location=SEATTLE_CENTER,
                      zoom_start=zoom,
                      tiles=tile_url,
                      attr=('&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>&copy; <a href="https://carto.com/attributions">CARTO</a>'),
                      control_scale=True,
                      zoom_control=True)

def add_collision_heatmap(m, df, radius=12, blur=16):
    """Adds a collision density heatmap layer to the base"""
    locations = (df.groupby(["latitude", "longitude"]).size().reset_index(name="count"))
    heat_data = locations[["latitude", "longitude", "count"]].values.tolist()
    layer = HeatMap(heat_data,
                    radius=radius,
                    blur=blur,
                    min_opacity=0.05,
                    max_zoom=16,
                    gradient=HEATMAP_GRADIENT,
                    name="Collision density")
    
    layer.add_to(m)
    return layer

def add_collision_details(m, df, heatmap, detail_zoom=16,popup_data=None):
    """Displays clickable crash locations starting at zoom level defined by detail_zoom param"""

    layer = MacroElement()

    if popup_data is None:
        popup_data = prepare_popup_data(df)
    # we define the elements of this layer of the map
    layer.popup_data = popup_data
    layer.heatmap = heatmap
    layer.detail_zoom = detail_zoom
    # Java generated using AI, structure of the data it receives comes from crash_popups.py 
    layer._template = Template("""
    {% macro script(this, kwargs) %}

    (function () {

        const map = {{ this._parent.get_name() }};
        const heatmap = {{ this.heatmap.get_name() }};
        const data = {{ this.popup_data | tojson }};
        const locations = data.locations;
        const labels = data.labels;     
        const detailZoom = {{ this.detail_zoom }};
        const points = L.layerGroup();
        const renderer = L.canvas();
        const visible = new Map();

        function updateLayers() {

            if (map.getZoom() < detailZoom) {

                points.clearLayers();
                visible.clear();

                map.removeLayer(points);

                if (!map.hasLayer(heatmap)) {
                    heatmap.addTo(map);
                }

                return;
            }

            map.removeLayer(heatmap);

            if (!map.hasLayer(points)) {
                points.addTo(map);
            }

            const bounds = map.getBounds();

            // Remove points outside the viewport.
            visible.forEach((marker, index) => {
                if (!bounds.contains(marker.getLatLng())) {
                    points.removeLayer(marker);
                    visible.delete(index);
                }
            });

            // Add newly visible collision locations.
            locations.forEach(([lat, lon, records], index) => {

                if (!bounds.contains([lat, lon])) return;
                if (visible.has(index)) return;

                const marker = L.circleMarker([lat, lon], {
                    renderer: renderer,
                    radius: 5,
                    color: "#ffffff",
                    weight: 1.5,
                    fillColor: "#cc204c",
                    fillOpacity: 0.9
                });

                marker.bindPopup(function () {

                    const content = document.createElement("div");

                    const heading = document.createElement("strong");
                    heading.textContent =
                        records.length + " recorded collision(s)";

                    content.appendChild(heading);

                    const list = document.createElement("ul");

                    records.forEach(record => {
                        const item = document.createElement("li");

                        item.textContent = record.map(
                            (value, i) => labels[i] + ": " + value
                        ).join(" | ");

                        list.appendChild(item);
                    });

                    content.appendChild(list);

                    return content;

                }, {
                    maxWidth: 350,
                    maxHeight: 240
                });

                marker.addTo(points);
                visible.set(index, marker);

            });
        }

        map.on("moveend", updateLayers);

        updateLayers();

    })();

    {% endmacro %}
    """)

    layer.add_to(m)

    return layer

# put two previous functions together to create our home screen map with zoom dependent
def create_collision_heatmap(df, detail_zoom=16, popup_data=None):
    """Creates an interactive heatmap of crashes using the two previous functions"""
    m = create_base_map()
    heatmap = add_collision_heatmap(m, df)
    add_collision_details(m, df, heatmap, detail_zoom=detail_zoom,popup_data=popup_data)
    return m


# For route comparison page, use basemap and create_route_layers
def create_route_layers(origin=None, destination=None, routes=None, route_colors=None):
    """Creates map layers for route selection and visualization
    Origin and destination are (latitude, longitude) tuples
    Routes is a GeoDataFrame in EPSG:4326
    """
    layer = folium.FeatureGroup(name="Routes")
    
    # Add endpoint markers
    if origin is not None:
            folium.Marker(location=origin,tooltip="Origin",icon=folium.Icon(color="green")).add_to(layer)
    if destination is not None:
            folium.Marker(location=destination, tooltip="Destination", icon=folium.Icon(color="red")).add_to(layer)
    # add routes as lines of different colors
    if routes is not None:
        for _, route in routes.iterrows():
            # list of coordinate tuples defining the route line
            coordinates = [(lat, lon) for lon, lat in route.geometry.coords]
            # draws line on the map
            folium.PolyLine(locations=coordinates, 
                            color=route_colors[str(route["route_id"])], 
                            weight=5, 
                            opacity=0.85, 
                            tooltip=f"Route {route['route_id']}"
                            ).add_to(layer)
    return layer