import calendar

import pandas as pd
import plotly.express as px


def get_route_colors(routes_df):
    """
    Creates and assigns each route a color that is used for visualization purposes. 

    Parameters
    ----------
    routes_df : pandas.DataFrame
        Dataframe containing a 'route_id' column identifying each route.

    Returns
    --------
    dict of str to str
        A dictonary that maps route identifiers (like route A, B,C or route 1,2,3) to  color codes.
    """
    colors = ['#1f77b4', '#ff7f0e',  "#5ace5a", "#cb97e9"]
    route_colors = {}
    for i, route in enumerate(routes_df["route_id"]):
        route_colors[str(route)] = colors[i % len(colors)]
    return route_colors

def format_figure(fig):
    """
    Creates and applies the same formatting options to all figures that are plotted using Plotly.

    Parameters
    ----------
    fig : plotly.graph_objects.Figure
        A figure that is in need of formatting. 

    Returns
    -------
    plotly.graph_objects.Figure
        A figure that is formatted with a specified height, legend position, title, and y-axis range that includes zero.
    """
    fig.update_layout(
        height=400,
        legend_title_text="Route",
        legend = {'orientation': "h", 'yanchor': "bottom", 'y': 1.02, 'xanchor': "right", 'x': 1})

    fig.update_yaxes(rangemode="tozero")
    return fig


### ROUTE OVERVIEW FIGURES ###
def plot_total_collisions(summary, route_colors):
    """
    Creates a bar chart which compares the amount of total collisions along routes.

    Parameters
    ----------
    summary : pandas.DataFrame
        The dataframe that contains one row per route and includes the columns
        'route_id' and 'collision_count'.
    route_colors : dict of str to str
        A dictionary that maps route identifiers to color codes.

    Returns
    -------
    plotly.graph_objects.Figure or None
        A bar chart showing the total number of collisions for each
        route, or None if summary is empty.
    """
    if summary.empty:
        return None
    data = summary.copy()
    data["route_id"] = data["route_id"].astype(str)

    fig = px.bar(data, x="route_id", y="collision_count", color="route_id",
                 color_discrete_map=route_colors, title="Total Collisions by Route", text="collision_count")

    fig.update_traces(textposition="outside")
    fig.update_xaxes(title_text="Route")
    fig.update_yaxes(title_text="Number of Collisions")
    fig.update_layout(showlegend=False)
    return format_figure(fig)


def plot_collisions_per_distance_mi(summary, route_colors):
    """
    Creates a bar chart which compares the amount of collisions per mile across routes.

    Parameters
    ----------
    summary : pandas.DataFrame
        The dataframe that contains one row per route and includes the columns
        'route_id' and 'collision_count'.
    route_colors : dict of str to str
        A dictionary that maps route identifiers to color codes.

    Returns
    -------
    plotly.graph_objects.Figure or None
        A bar chart that shows the number of collisions per mile for each
        route, or None if summary is empty.
    """
    if summary.empty:
        return None
    data = summary.copy()
    data["route_id"] = data["route_id"].astype(str)

    fig = px.bar(data, x= "route_id", y="collisions_per_distance_mi", color="route_id",
                 color_discrete_map=route_colors, title="Collisions per Mile")

    fig.update_traces(textposition="outside")
    fig.update_xaxes(title_text="Route")
    fig.update_yaxes(title_text="Collisions per Mile")
    fig.update_layout(showlegend=False)
    return format_figure(fig)

 
def plot_severity(severity, route_colors):
    """
    Creates a grouped bar chart that compares collision severity along routes.

    Parameters
    ----------
    severity : pandas.DataFrame
        A dataframe with by route identifiers as indices and columns with
        collision severity categories with values representing collision counts.
    route_colors : dict of str to str
        A dictionary that maps route identifiers to color codes.

    Returns
    -------
    plotly.graph_objects.Figure or None
        A grouped bar chart that shows the  number of collisions by severity category
        for each route, or None if severity is empty.
    """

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
    """
    Creates a grouped bar chart that shows the number of recorded casualties along routes.

    Parameters
    ----------
    casualties : pandas.DataFrame
        A dataframe with route identifiers as incides, along with columns 'INJURIES',
        'SERIOUSINJURIES', and 'FATALITIES' containing casualty counts.
    route_colors : dict of str to str
        A dictionary that maps route identifiers to color codes.

    Returns
    -------
    plotly.graph_objects.Figure or None
        A grouped bar chart which shows the number of recorded injuries, serious injuries,
        and fatalities for each route, or None if casualties is empty.
    """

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
    """
    Creates a line chart that shows annual collision counts along routes.

    Parameters
    ----------
    annual_trends : pandas.DataFrame
        A dataframe with route identifiers as indices, and columns as
        years with values showing annual collision counts.
    route_colors : dict of str to str
        A dictionary that mpas route identifiers to color codes.

    Returns
    -------
    plotly.graph_objects.Figure or None
        A line graph which shows the annual collision counts for each route in
        chronological order, or None if annual_trends is empty.
    """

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
    """
    Creates a line chart that compares monthly collision counts across routes.

    Parameters
    ----------
    monthly_trends : pandas.DataFrame
        A dataframe with route identifiers as indices, and columns with
        months as integers from 1 to 12 that have values showing monthly collision counts.
    route_colors : dict of str to str
        A dictionary that maps route identifiers to color codes.

    Returns
    -------
    plotly.graph_objects.Figure or None
        A line graph that shows the monthly collision counts along each route,
        with abbreviated month names, or None if monthly_trends is empty.
    """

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
    """
    Creates a grouped bar chart that compars the number of collisions by season along routes. 

    Parameters
    ----------
    seasonal_trends : pandas.DataFrame
        A dataframe with route identifiers as incides, and columns with
        seasons and values showcasing the seasonal collision counts.
    route_colors : dict of str to str
        A dictionary that maps route identifiers to color codes.

    Returns
    -------
    plotly.graph_objects.Figure or None
        A grouped bar chart which shows the seasonal collision counts for each
        route, or None if seasonal_trends is empty.
    """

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
    """
    Creates a grouped bar chart that shows the number of collisions by day of week
    along routes.

    Parameters
    ----------
    daily_trends : pandas.DataFrame
        A dataframe with identifiers as indices, and columns with
        days of the week that hvae values showing collision counts on those days.
    route_colors : dict of str to str
        A dictionary that maps route identifiers to color codes.

    Returns
    -------
    plotly.graph_objects.Figure or None
        A grouped bar chart which shows the collision counts by day of week
        for each route, or None if daily_trends is empty.
    """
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



### WEATHER FIGURES ###
def plot_weather_bins(counts, route_colors, title, axis_label):
    """
    helper function for other weather plotting functions, to make a bar graph comparing collisions in the 3 routes under certain conditions.

    Parameters
    ----------
    counts : pandas.DataFrame
        collision counts for each route
    route_colors : dict
        colors for each route
    title : str
        title of this chart
    axis_label : str
        label of x axis

    Returns
    -------
    plotly.graph_objects.Figure or None
        formatted plotly bar graph
    """
    if counts.empty or counts.to_numpy().sum() == 0:
        return None
    data = counts.T.copy()
    data.columns = data.columns.astype(str)
    data.columns.name = "Route"
    data.index.name = axis_label

    fig = px.bar(data, color_discrete_map=route_colors, title=title, barmode="group")

    fig.update_xaxes(title_text=axis_label, categoryorder="array", categoryarray=data.index.tolist())
    fig.update_yaxes(title_text="Number of collisions")
    return format_figure(fig)


def plot_precipitation(precip_counts, route_colors):
    """
    Plot bar graph of collisions in each precipitation bin, for each route.

    Parameters
    ----------
    precip_counts : pandas.DataFrame
        how many collisions in each precip bin for each route
    route_colors : dict
        colors for routes

    Returns
    -------
    plotly.graph_objects.Figure or None
        formatted plotly bar graph
    """
    return plot_weather_bins(precip_counts, route_colors,
                             "Collisions by Precipitation (hour before crash)", "Precipitation")


def plot_temperature(temp_counts, route_colors):
    """
    Plot bar graph of collisions in each temperature bin, for each route.

    Parameters
    ----------
    temp_counts : pandas.DataFrame
        how many collisions in each temperature bin for each route
    route_colors : dict
        colors for routes

    Returns
    -------
    plotly.graph_objects.Figure or None
        formatted plotly bar graph
    """
    return plot_weather_bins(temp_counts, route_colors, "Collisions by Temperature", "Temperature")


def plot_wind(wind_counts, route_colors):
    """
    Plot bar graph of collisions in each wind bin, for each route.

    Parameters
    ----------
    wind_counts : pandas.DataFrame
        how many collisions in each wind bin for each route
    route_colors : dict
        colors for routes

    Returns
    -------
    plotly.graph_objects.Figure or None
        formatted plotly bar graph
    """
    return plot_weather_bins(wind_counts, route_colors, "Collisions by Wind Gusts", "Wind gusts")


def plot_injury_rate_by_wetness(injury_rates, route_colors):
    """
    Plot bar graph of percentages of collisions for each route that had an injury, binned by measurable precip in the prior 6 hours

    Parameters
    ----------
    injury_rates : pandas.DataFrame
        how many collisions had an injury after yes/no measurable precip in prior 6 hours, for each route
    route_colors : dict
        colors for routes

    Returns
    -------
    plotly.graph_objects.Figure or None
        formatted plotly bar graph
    """
    
    if injury_rates.empty or injury_rates[["dry_count", "wet_count"]].to_numpy().sum() == 0:
        return None

    rows = []
    for route, row in injury_rates.iterrows():
        for condition in ["dry", "wet"]:
            rows.append({"Route": str(route),
                         "Condition": "Dry" if condition == "dry" else "Recent rain",
                         "Injury rate": row[f"{condition}_injury_rate"],
                         "Collisions": int(row[f"{condition}_count"])})
    data = pd.DataFrame(rows)
    data["label"] = "n=" + data["Collisions"].astype(str)

    fig = px.bar(data, x="Condition", y="Injury rate", color="Route", color_discrete_map=route_colors,
                 barmode="group", text="label", hover_data={"Collisions": True, "label": False},
                 title="Share of Collisions with an Injury or Worse: Dry vs Recent Rain")

    fig.update_traces(textposition="outside")
    fig.update_xaxes(title_text="Pavement (rain >= 0.01 in within 6 hours)")
    fig.update_yaxes(title_text="Injury or worse", tickformat=".0%")
    return format_figure(fig)
