"""Exercise 2. Tutorial reference: github.com/dataprofessor/population-dashboard"""
from pathlib import Path
import altair as alt
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="US Population Dashboard", layout="wide",
                   initial_sidebar_state="expanded")
st.markdown("""
<style>
[data-testid="stMetric"] {background:#383838;padding:18px 10px;border-radius:4px;}
[data-testid="stMetricLabel"], [data-testid="stMetricDelta"] {justify-content:center;}
[data-testid="stMetricValue"] {text-align:center;}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data():
    """Match each area with its own prior year, including DC and Puerto Rico."""
    frame = pd.read_csv(Path(__file__).parent / "data" / "population.csv")
    frame = frame.sort_values(["states_code", "year"])
    frame["change"] = frame.groupby("states_code")["population"].diff()
    return frame


def ring(label, percentage, color):
    """Use the share of all 52 areas exceeding the tutorial threshold."""
    st.markdown(f"**{label}**")
    values = pd.DataFrame({"share": [percentage, 100 - percentage],
                           "color": [color, "#363636"], "order": [0, 1]})
    arcs = alt.Chart(values).mark_arc(innerRadius=49, outerRadius=61).encode(
        theta=alt.Theta("share:Q", stack=True),
        color=alt.Color("color:N", scale=None, legend=None),
        order="order:Q",
    )
    text = alt.Chart(pd.DataFrame({"label": [f"{percentage}%"]})).mark_text(
        fontSize=26, fontWeight="bold", color=color
    ).encode(text="label:N")
    st.altair_chart((arcs + text).properties(height=140), use_container_width=True)


data = load_data()
themes = ["blues", "cividis", "greens", "inferno", "magma", "plasma",
          "reds", "rainbow", "turbo", "viridis"]
with st.sidebar:
    st.title("🏂 US Population Dashboard")
    years = sorted(data.year.unique(), reverse=True)
    year = st.selectbox("Select a year", years, index=years.index(2017))
    theme = st.selectbox("Select a color theme", themes, index=2)

current = data[data.year == year].sort_values("population", ascending=False)
left, middle, right = st.columns([1.5, 4.5, 2], gap="medium")

with left:
    st.subheader("Gains/Losses")
    if current.change.isna().all():
        st.info("2010 is the first year. Select 2011 or later for annual changes.")
    else:
        for index in [current.change.idxmax(), current.change.idxmin()]:
            area = current.loc[index]
            st.metric(area.states, f"{area.population / 1e6:.1f} M",
                      f"{area.change / 1000:+.0f} K")
        st.subheader("States Migration")
        ring("Inbound", round(100 * (current.change > 50000).mean()), "#24b977")
        ring("Outbound", round(100 * (current.change < -50000).mean()), "#fa6572")

with middle:
    st.subheader("Total Population")
    figure = px.choropleth(
        current, locations="states_code", locationmode="USA-states", scope="usa",
        color="population", color_continuous_scale=theme, hover_name="states",
        hover_data={"states_code": False, "population": ":,"},
        labels={"population": "Population"}, range_color=(0, current.population.max())
    )
    figure.update_geos(bgcolor="rgba(0,0,0,0)", showlakes=False)
    figure.update_layout(height=380, margin=dict(l=0, r=0, t=0, b=0),
                         coloraxis_colorbar=dict(thickness=14, len=0.8))
    st.plotly_chart(figure, use_container_width=True)
    # The heatmap retains the entire decade when the map year changes.
    heat = alt.Chart(data).mark_rect(stroke="#151515", strokeWidth=0.35).encode(
        x=alt.X("states:N", title=None, axis=alt.Axis(labelAngle=-90, labelOverlap=False)),
        y=alt.Y("year:O", title="Year", sort="ascending"),
        color=alt.Color("population:Q", scale=alt.Scale(scheme=theme), legend=None),
        tooltip=[alt.Tooltip("states:N", title="Area"), alt.Tooltip("year:O", title="Year"),
                 alt.Tooltip("population:Q", title="Population", format=",")]
    ).properties(height=245)
    st.altair_chart(heat, use_container_width=True)

with right:
    st.subheader("Top States")
    st.dataframe(current[["states", "population"]], hide_index=True, height=480,
                 use_container_width=True, column_config={
                     "states": "State",
                     "population": st.column_config.ProgressColumn(
                         "Population", min_value=0, max_value=int(current.population.max()),
                         format="%d")
                 })
    with st.expander("About"):
        st.write("Estimates cover the 50 states, Washington, DC and Puerto Rico. "
                 "The cards show the largest increase and decrease from the previous year. "
                 "K means thousand and M means million.")
        st.write("The tutorial labels annual gains above 50,000 as inbound and losses "
                 "above 50,000 as outbound. These changes include births and deaths, "
                 "so they cannot measure migration alone.")
        st.markdown("[Census estimates via Data Professor](https://github.com/dataprofessor/population-dashboard)")
