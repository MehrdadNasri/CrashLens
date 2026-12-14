import streamlit as st
from streamlit_folium import st_folium

from crashlens.geoprocessing import get_routes
from crashlens.geovisualization import create_base_map, create_route_layers
from crashlens.visualizing_route_stats import get_route_colors


def initialize_route_state():
    # initializes route selection variables
    defaults = {
        "route_origin": None,
        "route_destination": None,
        "routes_gdf": None,
        "route_map_version": 0,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def clear_route_selection():
    # clears points and routes
    st.session_state.route_origin = None
    st.session_state.route_destination = None
    st.session_state.routes_gdf = None
    #
    st.session_state.route_map_version += 1


def clear_calculated_routes():
    # when transportation mode filter changes we just want to clear the routes, not the points
    st.session_state.routes_gdf = None


def handle_map_click(map_key):
    # two map clicks get saved as origin then destination
    map_data = st.session_state.get(map_key, {})
    clicked = map_data.get("last_clicked")

    if clicked is None:
        return

    point = (clicked["lat"], clicked["lng"])
    # first check if route_origin is defined yet, then assign as first click
    if st.session_state.route_origin is None:
        st.session_state.route_origin = point
    # if route_origin exists then check if destination exists
    elif st.session_state.route_destination is None:
        if point != st.session_state.route_origin: # dont count clicking on the same spot
            st.session_state.route_destination = point

def route_map_interface(api_key, height=600):
    #displays interactive routes
    initialize_route_state()

    st.subheader("Route Selection")

    mode = st.radio("Transportation mode",
                    ["Walking", "Cycling", "Driving"],
                    horizontal=True,
                    key="route_mode",
                    on_change=clear_calculated_routes).lower()

    origin = st.session_state.route_origin
    destination = st.session_state.route_destination

    if origin is None:
        st.info("Click on the map to select your origin.")
    elif destination is None:
        st.info("Click on the map to select your destination.")
    else:
        st.caption("Origin and destination selected.")

    # keeps the space of the map available while loading for the buttons to stay in place
    map_container = st.container()

    col1, col2 = st.columns(2)
    # clear button on the right below the map, clear_route_selection increments the map version
    with col1:
        st.button("Clear endspoints", on_click=clear_route_selection, use_container_width=True)
    # compare routes button on the left below the map
    with col2:
        compare = st.button("Compare routes",
                            disabled=(origin is None or destination is None), # boolean 
                            use_container_width=True,
                            type="primary")

    # get routes only when requested
    if compare:
        st.session_state.routes_gdf = None
        
        with st.spinner("Finding alternative routes..."): # loading wheel
            try:
                # we reverse the (lat,lon) tuples to (lon,lat) for ORS
                st.session_state.routes_gdf = get_routes(origin[::-1], destination[::-1], mode,api_key)
            except Exception as e:
                st.error(f"Failed to get routes from ORS: {e}")

    routes = st.session_state.routes_gdf

    # if no routes, we leave it empty
    route_colors = {}

    if routes is not None:
        # route color function from visualizing_route_stats.py() where they use Route_ID
        route_colors = get_route_colors(routes.rename(columns={"route_id": "Route_ID"}))

    # Create base CARTO map
    m = create_base_map()
    # create layer of possible routes from ORC 
    layers = create_route_layers(origin=origin, destination=destination, routes=routes, route_colors=route_colors)

    map_key = f"route_map_{st.session_state.route_map_version}"

    with map_container:
        st_folium(m,
                  key=map_key,
                  height=height,
                  use_container_width=True,
                  feature_group_to_add=layers, # dynamically supplied routes and markers
                  returned_objects=["last_clicked"], # only the last click data is returned to python
                  on_change=lambda: handle_map_click(map_key) # what changes on the last click change, expects no params so we wrap in a lambda function
                  )

    return routes