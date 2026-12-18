import streamlit as st
from crashlens.data import load_collisions
from crashlens.geoprocessing import filter_collisions
from crashlens.crash_popups import prepare_popup_data
from crashlens.geovisualization import create_collision_heatmap

st.set_page_config(page_title="CrashLens", layout="wide")
# got this suggestion by AI for the formating we wanted
st.markdown(
    """
    <style>
        .block-container {
            max-width: 1800px;
            padding-top: 2rem;
            padding-bottom: 2rem;
        }
    </style>
    """,
    unsafe_allow_html=True
)

@st.cache_data(ttl=86400)
def get_data():
    return load_collisions(add_weather=False)

@st.cache_data(ttl=86400, max_entries=4)
def get_map_html(mode):
    df = get_data()
    filtered = filter_collisions(df, mode)
    popup_data = prepare_popup_data(filtered)
    coordinates = filtered[["latitude", "longitude"]]
    m = create_collision_heatmap(coordinates, popup_data=popup_data)
    html = m.get_root().render()

    return html, len(filtered)

st.title("CrashLens")
st.caption("Explore historical traffic collisions in Seattle")

left, right = st.columns([3, 1])
with left:
    mode = st.radio("Transportation mode",["All", "Walking", "Cycling", "Driving"], horizontal=True)
html, n_collisions = get_map_html(mode.lower())
with right:
    st.metric("Mapped crashes", f"{n_collisions:,}")

st.iframe(html, width="stretch", height=750)