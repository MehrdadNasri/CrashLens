import streamlit as st
from crashlens.route_ui import route_map_interface

st.set_page_config(layout="wide")

st.title("Route Map Test")

routes = route_map_interface(api_key=st.secrets["ORS_API_KEY"], height=700)

if routes is not None:
    st.dataframe(routes.drop(columns="geometry"))