
import numpy as np
import pandas as pd
import plotly.express as px
import calendar

def get_route_colors(routes_df):
    """TODO"""
    colors = ['#1f77b4', '#ff7f0e',  "#5ace5a", "#cb97e9"]
    route_colors = {}
    for i, route in enumerate(routes_df["Route_ID"]):
        route_colors[str(route)] = colors[i % len(colors)]
    return route_colors

def format_figure(fig):
    """TODO """
    fig.update_layout(
        height=400,
        legend_title_text="Route",
        legend = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))

    fig.update_yaxes(rangemode="tozero")
    return fig


### ROUTE OVERVIEW FIGURES ###
def plot_total_collisions(summary, route_colors):
    """TODO"""

    if summary.empty:
        return None
    data = summary.copy()
    data["Route_ID"] = data["Route_ID"].astype(str)

    fig = px.bar(data, x="Route_ID", y="collision_count", color="Route_ID",
                 color_discrete_map=route_colors, title="Total Collisions by Route", text="collision_count")

    fig.update_traces(textposition="outside")
    fig.update_xaxes(title_text="Route")
    fig.update_yaxes(title_text="Number of collisions")
    fig.update_layout(showlegend=False)
    return format_figure(fig)


def plot_collisions_per_distance(summary, route_colors):
    """TODO"""

    if summary.empty:
        return None
    data = summary.copy()
    data["Route_ID"] = data["Route_ID"].astype(str)

    fig = px.bar(data, x= "Route_ID", y="collisions_per_distance", color="Route_ID",
                 color_discrete_map=route_colors, title="Collisions per Mile")

    fig.update_traces(textposition="outside")
    fig.update_xaxes(title_text="Route")
    fig.update_yaxes(title_text="Collisions per distance")
    fig.update_layout(showlegend=False)
    return format_figure(fig)

 
def plot_severity(severity, route_colors):
    """TODO"""

    if severity.empty:
        return None
    
    data = severity.T.copy()
    data.columns = data.columns.astype(str)
    data.columns.name = "Route"
    data.index.name = "Severity"

    fig = px.bar(data, color_discrete_map=route_colors,
                 title = "Collisions by Severity", barmode="group")

    fig.update_xaxes(title_text="Collision severity")
    fig.update_yaxes(title_text="Number of collisions")
    return format_figure(fig)


def plot_casualties(casualties, route_colors):
    """TODO"""

    if casualties.empty:
        return None

    data = casualties.T.copy()
    data.columns = data.columns.astype(str)
    data.columns.name = "Route"
    data.index.name = "Casualty type"

    data = data.rename(index= {
        "INJURIES": "Injuries",
        "SERIOUSINJURIES": "Serious injuries",
        "FATALITIES": "Fatalities" })

    fig = px.bar( data, color_discrete_map=route_colors, 
                 title="Recorded Casualties by Route", barmode="group")

    fig.update_xaxes(title_text = "Casualty type")
    fig.update_yaxes(title_text ="Number of people")
    return format_figure(fig)


def plot_annual_trends(annual_trends, route_colors):
    """TODO"""

    if annual_trends.empty:
        return None

    data = annual_trends.T.copy()
    data.columns = data.columns.astype(str)
    data.columns.name = "Route"
    data.index.name ="Year "

    data.index = data.index.astype(int)
    data = data.sort_index()

    fig = px.line( data, color_discrete_map=route_colors,
                  title="Annual Collision Trends", markers=True)

    fig.update_xaxes(title_text="Year", tickformat="d")
    fig.update_yaxes( title_text="Number of collisions", rangemode="tozero" )
    return format_figure(fig)


def plot_monthly_trends(monthly_trends, route_colors):
    """TODO"""

    if monthly_trends.empty:
        return None

    data = monthly_trends.T.copy()
    data.columns =data.columns.astype(str)
    data.columns.name = "Route"
    data.index.name = "Month"

    month_names = {}
    for month in range(1, 13):
        month_names[month] =calendar.month_abbr[month]

    data = data.rename(index=month_names)

    fig = px.line(data, color_discrete_map=route_colors, 
                  title="Monthly Collision Trends", markers=True)

    fig.update_xaxes(title_text="Month", type="category", categoryorder="array",
                     categoryarray=data.index.tolist())

    fig.update_yaxes(title_text="Number of collisions", rangemode="tozero")
    return format_figure(fig)


def plot_seasonal_trends(seasonal_trends, route_colors):
    """TODO"""

    if seasonal_trends.empty:
        return None
    data = seasonal_trends.T.copy()
    data.columns = data.columns.astype(str)
    data.columns.name = "Route"
    data.index.name = "Season"

    fig = px.bar(data, color_discrete_map=route_colors, 
                 title="Seasonal Collision Trends", barmode="group")

    fig.update_xaxes(title_text="Season", categoryorder="array", categoryarray=data.index.tolist())
    fig.update_yaxes(title_text="Number of collisions")
    return format_figure(fig)


def plot_daily_trends(daily_trends, route_colors):
    """TODO"""

    if daily_trends.empty:
        return None
    data = daily_trends.T.copy()
    data.columns = data.columns.astype(str)
    data.columns.name = "Route"
    data.index.name = "Day of week"

    fig = px.bar(data, color_discrete_map=route_colors,
                 title="Collisions by Day of Week", barmode="group")

    fig.update_xaxes(title_text="Day of week", categoryorder="array", categoryarray=data.index.tolist())
    fig.update_yaxes(title_text="Number of collisions")
    return format_figure(fig)

