import sqlite3
from pathlib import Path
import pandas as pd
import plotly.express as px
from dash import Dash, dcc, html, Input, Output

# ============================================================
# TITLE, OVERVIEW, PIPELINE, RESEARCH QUESTIONS
# ============================================================
# Brain Health Trials Explorer
### How Is Clinical Research on Cognitive Aging Changing?
#
# **Authors:** Ela Gapeyeva and Sofia Reyes Ochoa
# **Course:** HUDM 5001 Programming for Data Science, Teachers College, Columbia University, Fall 2026
#
# We built a data pipeline for our dashboard, which downloaded clinical trial records for Alzheimer's disease, mild cognitive impairment, 
# and Parkinson's disease from the ClinicalTrials.gov API, cleaned them with pandas, and stored them in a SQLite database for the Dash app.
# The Dash dashboard reads brain_trials.db, built by data_pipeline.ipynb. Setup instructions and screenshots are in README.md.
#
# **Pipeline:** ClinicalTrials.gov API → pandas (cleaning) → SQLite database → Dash dashboard
#
# **Research questions**
# 1. How has the number of trials changed over time for each condition?
# 2. Is research shifting from drug trials toward behavioral and other non-drug interventions?
# 3. Which countries run these trials?


# ============================================================
# HOW TO RUN THIS DASHBOARD LOCALLY
# ============================================================
# 1. Install Python 3.9 or newer (https://www.python.org/downloads/).
#
# 2. Put app.py and brain_trials.db in the same folder. brain_trials.db is created by the data pipeline shown above. 
#    If you built it in Google Colab, download it from the Files panel. 
#
# 3. Open a terminal (Mac) or Command Prompt (Windows) and go to that folder:
#        cd path/to/your/folder
#
# 4. (Recommended) Create a virtual environment:
#        Mac/Linux:  python3 -m venv .venv
#        Windows:    python -m venv .venv
#
# 5. Activate it:
#        Mac/Linux:  source .venv/bin/activate
#        Windows:    .venv\Scripts\activate
#
# 6. Install the dependencies (sqlite3 and pathlib come with Python):
#        pip install -r requirements.txt
#
# 7. Start the dashboard:
#        python app.py
#
# 8. Open http://127.0.0.1:8050 in your browser.
#    Press Ctrl+C in the terminal to stop the app.
#
###  Side Note --> Can also be run directly from Google Colab if you run this cell to save app.py file, and run the following in a new cell:
#        !pip install -q dash
#        %run app.py
#
###  This is what the app should look like: 
######## ![Dashboard preview](dashboard.png)
######## ![Dashboard with controls used](controls.png)
# ============================================================


# ============================================================
# DASHBOARD CODE
# ============================================================
DB_PATH = 'brain_trials.db'
conn = sqlite3.connect(DB_PATH)               # connects SQL to 'brain_trials.db'
df = pd.read_sql_query('SELECT*FROM trials', conn)
df_loc = pd.read_sql_query('SELECT*FROM locations', conn)
for col in ['is_drug', 'is_behavioral', 'is_large_study']:
  df[col] = df[col].astype(bool)              # SQLite will save True/False data as 1/0 scores, so this line changes it back to True/False


groups = ['Drug or biological', 'Behavioral', 'Other non-drug']
conditions = sorted(df['condition_group'].unique())
my_colors= dict(zip(conditions, ['green', 'purple', 'royalblue']))

conn = sqlite3.connect(DB_PATH)

# ---------- queries for figures ----------
trials_per_year = pd.read_sql_query("""
SELECT condition_group, start_year, COUNT(DISTINCT nct_id) AS n_trials
FROM trials
WHERE start_year BETWEEN 2010 AND 2026
GROUP BY condition_group, start_year
ORDER BY condition_group, start_year
""", conn)

top6 = pd.read_sql_query("""
SELECT l.country, COUNT(DISTINCT t.nct_id) AS n_trials
FROM trials AS t
JOIN locations AS l ON t.nct_id = l.nct_id
GROUP BY l.country
ORDER BY n_trials DESC
LIMIT 6
""", conn)

bar_data = pd.read_sql_query("""
SELECT l.country, t.condition_group, t.intervention_group, t.start_year,
       COUNT(DISTINCT t.nct_id) AS n_trials
FROM trials AS t
JOIN locations AS l ON t.nct_id = l.nct_id
WHERE UPPER(t.study_type) = 'INTERVENTIONAL'
GROUP BY l.country, t.condition_group, t.intervention_group, t.start_year
""", conn)

shift = pd.read_sql_query("""
SELECT condition_group, start_year, intervention_group, COUNT(*) AS n_trials
FROM trials
WHERE UPPER(study_type) = 'INTERVENTIONAL'
  AND start_year BETWEEN 2010 AND 2026
GROUP BY condition_group, start_year, intervention_group
ORDER BY condition_group, start_year
""", conn)
conn.close()

shift['pct'] = (shift['n_trials']
                / shift.groupby(['condition_group', 'start_year'])['n_trials'].transform('sum') * 100)

conn = sqlite3.connect('brain_trials.db')
q_map = """
SELECT l.country, COUNT(DISTINCT t.nct_id) AS n_trials
FROM trials AS t
JOIN locations AS l ON t.nct_id = l.nct_id
GROUP BY l.country
"""
map_df = pd.read_sql_query(q_map, conn)
conn.close()


map_df = (
    df_loc.groupby('country')['nct_id']
          .nunique()
          .reset_index(name='n_trials')
)

fig_map = px.choropleth(
    map_df,
    locations='country',
    locationmode='country names',
    color='n_trials',
    color_continuous_scale='YlGnBu',
    title='Overall Number of Trials by Country',
    projection='natural earth',
    hover_name='country',
    hover_data={'country': False,
                'n_trials': True},
    labels={'n_trials': 'Number of trials'},
    range_color=(0,1000)

)
fig_map.update_layout(coloraxis_colorbar_title='Trials')

# ---------- dashboard ----------

# ---------- settings ----------
min_year = int(trials_per_year["start_year"].min())
max_year = int(trials_per_year["start_year"].max())

NAVY, LIGHT = "#002360", "#F3F6FA"
PAGE = {"display": "grid", "gridTemplateColumns": "280px 1fr", "gridTemplateRows": "auto 1fr auto",
        "gridTemplateAreas": '"header header" "controls main" "footer footer"',
        "gap": "16px", "padding": "16px", "backgroundColor": LIGHT, "fontFamily": "Arial, sans-serif"}
CARD = {"backgroundColor": "white", "borderRadius": "8px", "padding": "16px",
        "boxShadow": "0 1px 4px rgba(0,0,0,0.12)"}
LABEL = {"fontWeight": "bold", "color": NAVY, "marginTop": "16px", "marginBottom": "8px", "display": "block"}

# ---------- layout ----------
header = html.Header(style={**CARD, "gridArea": "header", "backgroundColor": NAVY, "color": "white"},
                     children=[
                         html.H1("Brain Health Trials Explorer", style={"margin": "0"}),
                         html.P("Welcome back! These are trials for Alzheimer's, MCI and Parkinson's from ClinicalTrials.gov, 2010-2026. Select a Condition Group or use the Year Slider to update the views",
                                   style={"margin": "4px 0 0 0"})
                     ])

controls = html.Aside(style={**CARD, "gridArea": "controls"}, children=[
    html.Label("Condition Group", style=LABEL),
    dcc.Dropdown(id="condition_group", options=conditions,
                 value=conditions, multi=True),
    html.Label("Line Chart Shows", style=LABEL),
    dcc.RadioItems(id="trials-radio",
                   options=["Overall Trials", "Drug, Behavioral, Other (%)"],
                   value="Overall Trials"),
    html.Label("Years", style=LABEL),
    dcc.RangeSlider(id="year", min=min_year, max=max_year,
                    marks={y: str(y) for y in range(min_year, max_year + 1)},
                    step=1, value=[min_year, max_year], vertical=True),
])

main = html.Main(style={"gridArea": "main", "display": "flex", "flexDirection": "column", "gap": "16px"}, children=[
    html.Div(id="summary", style={**CARD, "fontSize": "18px", "color": NAVY}),
    html.Div(style={"display": "flex", "flexDirection": "column", "gap": "16px"}, children=[
        html.Div(style=CARD, children=[dcc.Graph(id="fig")]),
        html.Div(style=CARD, children=[dcc.Graph(id="fig_bar")]),
        html.Div(style=CARD, children=[dcc.Graph(id="fig_map", figure=fig_map)]),
    ]),
])

footer = html.Footer(style={**CARD, "gridArea": "footer", "textAlign": "center", "color": NAVY}, children=[
    html.P("Teachers College, Columbia University · HUDM 5001 · Final Project", style={"margin": "0"}),
])

app = Dash(__name__, title="Brain Health Trials Explorer")
server = app.server
app.layout = html.Div(style=PAGE, children=[header, controls, main, footer])

# ---------- callbacks ----------

@app.callback(
    Output("summary", "children"),
    Input("year", "value"),
)
def update_summary(year_range):
    start, end = year_range
    ids = df.loc[df["start_year"].between(start, end), "nct_id"].unique()
    countries = df_loc.loc[df_loc["nct_id"].isin(ids), "country"].nunique()
    return f"{len(ids):,} trials in {countries:,} countries, {start}–{end}"

@app.callback(
    Output("fig", "figure"),
    Input("year", "value"),
    Input("condition_group", "value"),
    Input("trials-radio", "value"),
)
def update_line_chart(year_range, selected, shows):
    start, end = year_range
    overall = shows == "Overall Trials"
    source = trials_per_year if overall else shift

    data = source[source["start_year"].between(start, end)
                  & source["condition_group"].isin(selected or [])]
    labels = {"start_year": "Year", "condition_group": "Condition",
              "intervention_group": "Intervention",
              "n_trials": "Number of Trials", "pct": "Percent of trials"}

    if overall:
        chart = px.line(data, x="start_year", y="n_trials", color="condition_group",
                        markers=True, color_discrete_map=my_colors, labels=labels,
                        title="Trials Per Year")
    else:
        chart = px.line(data, x="start_year", y="pct", color="condition_group",
                        facet_col="intervention_group", markers=True,
                        color_discrete_map=my_colors, labels=labels,
                        category_orders={"intervention_group": groups},
                        hover_data={"pct": ":.1f"},
                        title="Intervention Types Over Time (% of Trials)")
        chart.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
        chart.update_yaxes(ticksuffix="%")

    chart.update_traces(marker={"size": 10, "opacity": 0.5})
    return chart

@app.callback(
    Output("fig_bar", "figure"),
    Input("year", "value"),
    Input("condition_group", "value"),
)
def update_bar(year_range, selected):
    start, end = year_range
    data = bar_data[bar_data["country"].isin(top6["country"])
                    & bar_data["start_year"].between(start, end)
                    & bar_data["condition_group"].isin(selected or [])]

    counts = data.groupby(["country", "condition_group", "intervention_group"],
                          as_index=False)["n_trials"].sum()
    counts["pct"] = (counts["n_trials"]
                     / counts.groupby(["country", "condition_group"])["n_trials"].transform("sum") * 100)

    fig_bar = px.bar(counts, x="intervention_group", y="pct", color="condition_group",
                     barmode="group", facet_col="country", facet_col_wrap=3,
                     color_discrete_map=my_colors,
                     category_orders={"intervention_group": groups, "country": list(top6["country"])},
                     text_auto=".1f", hover_data={"pct": ":.1f"},
                     labels={"pct": "Percent of trials", "intervention_group": "Intervention",
                             "condition_group": "Condition", "country": "Country"},
                     title="Intervention Types by Condition (Top 6 Countries)")
    fig_bar.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    fig_bar.update_yaxes(ticksuffix="%")
    return fig_bar

@app.callback(
    Output("fig_map", "figure"),
    Input("year", "value"),
    Input("condition_group", "value"),
)
def update_map(year_range, selected):
    start, end = year_range
    data = df[
        df["start_year"].between(start, end)
        & df["condition_group"].isin(selected or [])
    ]

    map_df = (
        data[["nct_id"]].merge(df_loc, on="nct_id")
            .groupby("country")["nct_id"]
            .nunique()
            .reset_index(name="n_trials")
    )

    fig_map = px.choropleth(
        map_df,
        locations='country',
        locationmode='country names',
        color='n_trials',
        color_continuous_scale='YlGnBu',
        title='Overall Number of Trials by Country',
        projection='natural earth',
        hover_name='country',
        hover_data={'country': False,
                    'n_trials': True},
        labels={'n_trials': 'Number of trials'},
        range_color=(0, 1000)
    )
    fig_map.update_layout(coloraxis_colorbar_title='Trials')
    return fig_map


if __name__ == "__main__":
    app.run(debug=True)
