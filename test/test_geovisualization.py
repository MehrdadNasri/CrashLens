import folium
import pandas as pd
from crashlens.geovisualization import add_collision_heatmap
from crashlens.geovisualization import create_route_layers


def test_add_collision_heatmap():
    ''' One shot test: two incidents at one coordinate should
    create heatmap layer with weight of 2 at that point'''
    m = folium.Map()

    df = pd.DataFrame({
        "latitude": [47.61, 47.61],
        "longitude": [-122.33, -122.33]
    })

    layer = add_collision_heatmap(m, df)

    assert len(layer.data) == 1
    assert layer.data[0][2] == 2


def test_create_route_layers():
    '''Origin and destination should create two marker objects inside our Folium feature group.
    '''
    origin = (47.61, -122.33)
    destination = (47.62, -122.32)
    layer = create_route_layers(origin=origin, destination=destination)
    assert layer.get_bounds() == [[47.61, -122.33],[47.62, -122.32]]