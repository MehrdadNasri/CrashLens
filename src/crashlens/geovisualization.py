"""Builds interactive Folium map for CrashLens. Creates CARTO
base maps, crash heatmap layer, zoom dependent incident
details, and map layer for endpoints and alternative routes
"""

import os
import folium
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
    """Creates a CARTO base map centered on Seattle

    Parameters
    ----------
    tiles : str, default="CartoDB positron"
        Basemap style: "CartoDB positron" or "CartoDB dark_matter"
    zoom : int, default=12
        Initial map zoom level

    Returns
    -------
    folium.Map
        Map centered on Seattle with CARTO tiles and zoom and scale controls
    """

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
    """Adds a collision density heatmap layer to a Folium map

    Parameters
    ----------
    m : folium.Map
        Map that heatmap gets added to
    df : pandas.DataFrame
        Collision data with latitude and longitude columns in decimal degrees
    radius : int, default=12
        Heatmap point radius in pixels
    blur : int, default=16
        Heatmap blur radius in pixels

    Returns
    -------
    folium.plugins.HeatMap
        Heatmap layer attached to m, with weights equal to the number of
        indicents at each unique coordinate pair
    """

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
    """Displays clickable crash locations starting at zoom level defined by detail_zoom param

    Parameters
    ----------
    m : folium.Map
        Map that details get added to
    df : pandas.DataFrame
        Collision data. When popup_data is None, needs to have the columns
        required by prepare_popup_data
    heatmap : folium.plugins.HeatMap
        heatmap layer displayed below the detail zoom threshold
    detail_zoom : int, default=16
        Zoom level for displaying individual collision points
    popup_data : dict or None, default=None
        Labels and grouped location records. If None, data
        created from df using prepare_popup_data

    Returns
    -------
    folium.MacroElement
        Attached layer containing JavaScript that switches between the
        heatmap and clickable points
    """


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

                    // Create the main popup container
                    const content = document.createElement("div");

                    content.style.width = "280px";
                    content.style.fontFamily = "Arial";
                    content.style.fontSize = "13px";
                    content.style.color = "#333333";

                    // Keep the buttons in place while the crash details change.
                    content.style.display = "flex";
                    content.style.flexDirection = "column";
                    const multiple = records.length > 1;
                    const totals = locations[index].slice(3);
                    const hasSummary = totals.length === 5;
                    content.style.maxHeight = multiple ? "min(300px, 65vh)" : "min(220px, 65vh)";

                    if (multiple) {
                        content.style.height = hasSummary ? "min(300px, 65vh)" : "min(270px, 65vh)";

                        // Build the location summary once. Only the individual crash changes pages.
                        const summary = document.createElement("div");
                        summary.style.cssText = "flex-shrink:0; border-bottom:1px solid #ddd; padding-bottom:10px; margin-bottom:10px;";

                        const heading = document.createElement("strong");
                        heading.textContent = records.length + " crashes at this location";
                        heading.style.color = "#243B55";
                        summary.appendChild(heading);

                        const stats = document.createElement("div");
                        stats.style.cssText = "display:flex; justify-content:space-around; margin:9px 0 4px; text-align:center;";

                        function addStat(label, value) {
                            const item = document.createElement("div");
                            const number = document.createElement("strong");
                            number.style.cssText = "display:block; font-size:18px; color:#243B55;";
                            number.textContent = value;
                            const caption = document.createElement("span");
                            caption.style.cssText = "font-size:12px; color:#555;";
                            caption.textContent = label;
                            item.append(number, caption);
                            stats.appendChild(item);
                        }

                        if (hasSummary) {
                            const [injuries, serious, fatalities, pedestrians, cyclists] = totals;
                            addStat("Injuries", injuries);
                            addStat("Serious injuries", serious);
                            addStat("Fatalities", fatalities);
                            summary.appendChild(stats);

                            const involvement = document.createElement("div");
                            involvement.style.cssText = "font-size:12px; text-align:center; margin-top:8px;";
                            involvement.textContent = pedestrians + " pedestrian-involved | " + cyclists + " cyclist-involved";
                            summary.appendChild(involvement);
                        } else {
                            // Older five-field records contain only these two outcome counts.
                            function total(field) {
                                if (records.some(row => !Number.isFinite(row[field]))) return "Unknown";
                                return records.reduce((sum, row) => sum + row[field], 0);
                            }
                            addStat("Injuries", total(3));
                            addStat("Fatalities", total(4));
                            summary.appendChild(stats);
                        }

                        content.appendChild(summary);
                    }

                    const details = document.createElement("div");
                    details.style.minHeight = "0";
                    details.style.flex = "1 1 auto";
                    details.style.overflowY = "auto";
                    details.style.overscrollBehavior = "contain";
                    details.style.paddingRight = "5px";
                    content.appendChild(details);

                    let current = 0;
                    const previous = document.createElement("button");
                    const next = document.createElement("button");
                    const page = document.createElement("span");

                    if (records.length > 1) {
                        const navigation = document.createElement("div");
                        navigation.style.display = "flex";
                        navigation.style.justifyContent = "space-between";
                        navigation.style.alignItems = "center";
                        navigation.style.flexShrink = "0";
                        navigation.style.paddingTop = "10px";
                        navigation.style.borderTop = "1px solid #dddddd";

                        previous.type = "button";
                        next.type = "button";
                        previous.textContent = "Previous";
                        next.textContent = "Next";
                        page.setAttribute("aria-live", "polite");

                        previous.onclick = function () {
                            current--;
                            showCrash();
                        };

                        next.onclick = function () {
                            current++;
                            showCrash();
                        };

                        navigation.append(previous, page, next);
                        content.appendChild(navigation);
                    }

                    function showCrash() {
                        details.replaceChildren();
                        details.scrollTop = 0;
                        page.textContent = (current + 1) + " of " + records.length;
                        previous.disabled = current === 0;
                        next.disabled = current === records.length - 1;

                        const record = records[current];

                        if (!multiple) {
                            const count = document.createElement("div");
                            count.textContent = "1 recorded crash at this location";
                            count.style.color = "#666666";
                            count.style.marginBottom = "10px";
                            details.appendChild(count);
                        }

                        const title = document.createElement("div");
                        title.textContent = record[0] === "Unknown" ? "Crash type unavailable" : record[0];
                        title.style.fontSize = "16px";
                        title.style.fontWeight = "bold";
                        title.style.color = "#243B55";
                        details.appendChild(title);

                        const date = document.createElement("div");
                        date.textContent = record[1] === "Unknown" ? "Date unavailable" : record[1];
                        date.style.color = "#666666";
                        date.style.margin = "4px 0 10px";
                        details.appendChild(date);

                        if (multiple) {
                            const outcome = document.createElement("div");
                            const injuries = record[3] + (record[3] === 1 ? " injury" : " injuries");
                            const fatalities = record[4] + (record[4] === 1 ? " fatality" : " fatalities");
                            outcome.textContent = record[2] + " | " + injuries + " | " + fatalities;
                            outcome.style.fontSize = "12px";
                            details.appendChild(outcome);
                            return;
                        }

                        // Use the remaining popup fields for the table.
                        const table = document.createElement("table");
                        table.style.width = "100%";
                        table.style.borderCollapse = "collapse";

                        for (let i = 2; i < record.length; i++) {
                            const row = table.insertRow();
                            const label = row.insertCell(0);
                            const value = row.insertCell(1);

                            label.textContent = labels[i];
                            value.textContent = record[i];
                            label.style.padding = "5px 0";
                            value.style.padding = "5px 0";
                            value.style.textAlign = "right";
                            value.style.fontWeight = "bold";
                            row.style.borderBottom = "1px solid #eeeeee";

                            if (labels[i] === "Severity") {
                                if (record[i] === "Fatal") value.style.color = "#B22222";
                                if (record[i] === "Serious injury") value.style.color = "#C45100";
                            }
                        }

                        details.appendChild(table);
                    }

                    showCrash();
                    return content;
                }, {
                    maxWidth: 320,
                    maxHeight: 420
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

    """Create a folium feature group for endpoint markers and routes

    Parameters
    ----------
    origin, destination : tuple of float or None, default=None
        Selected endpoints as (latitude, longitude)
    routes : geopandas.GeoDataFrame or None, default=None
        Alternative routes with route_id and LineString geometry columns in EPSG:4326
    route_colors : dict or None, default=None
        Mapping from string route IDs to line colors

    Returns
    -------
    folium.FeatureGroup
        Group of endpoints and colored route polylines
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