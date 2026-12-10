import os
import folium
import pandas as pd
from pathlib import Path
from folium import MacroElement
from folium.plugins import HeatMap
from folium.template import Template
from crashlens.crash_popups import prepare_popup_data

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

def create_collision_map(df, detail_zoom=16, popup_data=None):
    """Create an interactive map of crashes"""
    m = create_base_map()
    heatmap = add_collision_heatmap(m, df)
    add_collision_details(m, df, heatmap, detail_zoom=detail_zoom,popup_data=popup_data)
    return m

def add_collision_details(m, df, heatmap, detail_zoom=16,popup_data=None):
    """Display clickable crash locations at high zoom levels"""

    layer = MacroElement()

    if popup_data is None:
        popup_data = prepare_popup_data(df)

    layer.popup_data = popup_data
    layer.heatmap = heatmap
    layer.detail_zoom = detail_zoom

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