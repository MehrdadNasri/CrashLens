 # CrashLens
### Visualizing Traffic Crashes to Improve Public Safety Awareness.
CrashLens is a python application that was designed to visualize and analyze traffic collision data in Seattle, Washington. The package connects records of traffic collision data with geospatial and weather data to help users explore patterns associated with collisions, identify safer alternative routes, and improve public safety awareness. In addition, it is integrated with streamlit to provide a web-based platform for users to explore visualizations and analyses. You can access the website here: [CrashLens](https://crashlens-tmfxscvzm2zj3mai6jhsi2.streamlit.app/dashboard). 

### Intended Audience
* Seattle residents
* Researchers and scientists
* City planners and policymakers

### Installing the Package 
1. Clone the repository
2. Set up the environment by running the environment.yaml file
   * Using Conda:
    ```bash
    conda env create -f environment.yaml
    conda activate crashlens
    ```
3.  Launch streamlit
    * Run the streamlit application from the root directory. 
    ``` bash
    streamlit run streamlit_app.py
    ```
    * This will open an application in your browser that allows you to interact with the visualizations and analyses. 

```bash
git clone https://github.com/MehrdadNasri/CrashLens.git
cd CrashLens

conda env create -f environment.yaml
conda activate crashlens

pip install -e .
```

#### API Key Configuration

Running CrashLens locally requires two API keys:

- [OpenRouteService](https://account.heigit.org/): Used to generate alternative routes.
- [CARTO Basemaps](https://carto.com/basemaps/apikey/): Used to display the basemap.

Create a file named `secrets.toml` inside a `.streamlit/` directory in root and add your API keys as follows:
```toml
ORS_API_KEY = "your-ors-api-key"
CARTO_API_KEY = "your-carto-api-key"
```

The secrets file is excluded from version control through
`.gitignore` and should not be committed to GitHub.

### Data used / Sources
* **Traffic collision data from the Seattle Department of Transportation (SDOT):**
   * Collision records obtained from the [City of Seattle Open Data Portal](https://www.arcgis.com/home/item.html?id=5b98ff2b96b34af5b1e774cd9ec1f202), covering October 2003–October 2026.
   * The original dataset contains 263,077 collision records, of which 254,667 remained after removing records with missing geographic coordinates.
   * Key variables include crash location, date and time, collision type, severity, road user involvement (pedestrians, cyclists, and vehicles), injuries, serious injuries, fatalities, and reported environmental conditions.
   * Date and time information was extracted, and the day of the week was derived from the crash date.
   * Original X and Y coordinates were converted from NAD83(HARN) / Washington North (EPSG:2926, US survey feet) to WGS 84 (EPSG:4326, decimal degrees) for interactive mapping and spatial analysis.
   * The cleaned dataset was saved in Parquet format for efficient loading and processing.
* OpenMeteo gridded weather model data:
   * Crashes pre-2018: era5_seamless model -- 0.1 degree grid spacing (coarse)
   * Crashes 2018-present: gfs_hrrr model -- ~0.03 degree grid spacing (higher resolution)
* [OpenRouteService](https://openrouteservice.org/):
  - Generates alternative routes based on selected endpoints and transportation mode.
  - Provides route geometries, distances, and estimated travel times in GeoJSON format.
* [CARTO](https://carto.com/) and [OpenStreetMap](https://www.openstreetmap.org/):
  - Provide the base map tiles and geographic data for the interactive map

### Example usage
* After installing, run:
   * streamlit run streamlit_app.py
* In the application:
   * To view a heatmap of collisions in Seattle, navigate to the heatmap page.
      * Filter by transportation mode
      * Zoom in/out to see areas of interest and specific collisions.
      * When zoomed in fully, click on a dot to see all the incidents recorded at that site. 
   * To compare routes and analyze route statistics, navigate to the dashboard page.
      * Click on the map twice to select an origin and destination for a route. Press "compare routes." It will automatically create 3 hypothetical routes.
      * To view statistics along those 3 routes, press "Statistics Overview" at the top of the page.
         * Filter by mode of transportation, crash severity, day of week, or time of day.
         * Scroll to view analyses that compare the three routes.

### Contributions
| Team Member| Contributions |
| --- | --- | 
| Nick Shepard | Created download/merging scripts to match gridded weather data to individual crashes, and analyze those data. Responsible for weather.py, test_weather.py, crash_weather.csv.gz, and contributions to data.py and analyzing_routes.py. |
| Ellington Chen | Designed user-interactive data filtering interface and worked on general streamlit interface. Responsible for modules test_dashboard_ui.py, "User interactive data filter settings" section in dashboard_ui.py, and display components and filter_interface in dashboard.py | 
| Mehrdad Nasri | Proposed the initial project idea and contributed to the project design. Collected and preprocessed the crash data, performed data quality checks, and converted coordinates for spatial analysis and visualization. Also worked on the interactive crash popups on the heatmap. Responsible for data.py and test_data.py, with contributions to crash_popups.py and geovisualization.py. |
| Toireasa-Marie O'Rourke | Created functions that analyze and visualize route statistics along routes, and integrated these functions into streamlit. Responsible for the following modules: analyzing_routes.py, visualizing_route_stats.py, as well as the visualization functions in dashboard_ui.py. | 
| Miguel Antonio Velez | Implemented geospatial processing and map visualizations. Responsible for geoprocessing.py, geovisualization.py, route_ui.py with contributions to the heatmap page and dashboard page. | 

### Generative AI Usage
* Weather data: used to debug/optimize code for downloading from the OpenMeteo API
* Analyzing and visualizing routes: used to understand and debug errors associated with adding dependencies and developing the plotting functions. Specifically, it was helpful in understanding how to reformat dataframes to make them more compatible with Plotly Express. For many of the plotting functions in visualizing_route_stats.py, I learned to transpoe the dataframes using .T to allow for collision categories to be displayed along the x-axis, with each route represented by a different colored bar. 
* Dashboard interface and checkbox interaction: AI was used to figure out the best practice for preserving and compartmentalizing the user input-interactions with the streamlit buttons (such as in the [variable]_row functions) which produced the nested dictionary "filter states" used in filter_interface and data_filter.
* Crash popups: used to develop the JavaScript code for displaying crash summaries and individual crash details on the interactive map. The code was refined through multiple prompts and revisions based on our feedback to ensure the desired information was displayed in a clear and organized way. Also used to identify performance bottlenecks and explore ways to reduce the application's loading time.
