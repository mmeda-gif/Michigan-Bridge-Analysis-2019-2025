import json
import altair as alt
import folium
import geopandas as gpd
import streamlit as st
from streamlit_folium import st_folium

from bridge_analysis import CHANGE_COLORS, CONDITION_COLORS, HIGH_TRAFFIC, PRIORITY_COLORS
import pandas as pd
from pathlib import Path

st.set_page_config(
    page_title="Michigan Bridge Dashboard",
    page_icon="🌉",
    layout="wide"
)

# Professional portfolio dashboard styling
st.markdown("""
<style>
:root { --navy:#102C46; --teal:#087F8C; --ink:#18334A; }
.stApp { background:#F3F7FA; color:#18334A; }
[data-testid="stHeader"] { background:rgba(243,247,250,.94); }
[data-testid="stSidebar"] { background:linear-gradient(180deg,#09233C 0%,#103C59 100%); }
[data-testid="stSidebar"] * { color:#F4FAFF !important; }
[data-testid="stSidebar"] [data-testid="stMetric"] { background:rgba(255,255,255,.09); }
.block-container { max-width:1550px; padding-top:1.2rem; }
h1,h2,h3 { color:#14344D !important; letter-spacing:-.02em; }
h1 { font-weight:800 !important; }
[data-testid="stMetric"] { background:white; padding:19px 21px; border-radius:15px;
  box-shadow:0 4px 18px rgba(14,45,70,.07); border:1px solid #E3EBF0; }
[data-testid="stMetricLabel"] { color:#496477; font-weight:650; }
[data-testid="stMetricValue"] { color:#102C46; font-weight:800; }
[data-testid="stHorizontalBlock"] > div:nth-child(2) [data-testid="stMetric"] { background:#FCE8EA; border-color:#F5D5D9; }
[data-testid="stHorizontalBlock"] > div:nth-child(3) [data-testid="stMetric"] { background:#E2F5EB; border-color:#CAE9D9; }
[data-testid="stHorizontalBlock"] > div:nth-child(4) [data-testid="stMetric"] { background:#E3F0FF; border-color:#CDDEFA; }
.stTabs [data-baseweb="tab-list"] { background:white; border-radius:12px; padding:6px;
  box-shadow:0 2px 10px rgba(14,45,70,.05); gap:7px; }
.stTabs [data-baseweb="tab"] { border-radius:9px; color:#31536A; font-weight:650; }
.stTabs [aria-selected="true"] { background:#087F8C !important; color:white !important; }
[data-testid="stDataFrame"], [data-testid="stVegaLiteChart"],
[data-testid="stArrowVegaLiteChart"] { border-radius:12px; overflow:hidden; }
.stButton button[kind="primary"], .stDownloadButton button { background:#087F8C;
  color:white; border:0; border-radius:9px; font-weight:650; }
hr { border-color:#DFE8EE; }
.hero { background:linear-gradient(115deg,#0B2A45 0%,#104765 68%,#087F8C 100%);
  color:white; padding:28px 32px; border-radius:18px; margin-bottom:18px;
  box-shadow:0 8px 24px rgba(11,42,69,.12); }
.hero h1 { color:white !important; font-size:2.05rem; margin:0 0 8px; }
.hero p { color:#D5EAF2; margin:0; font-size:1.03rem; }
.section-note { background:#E4F3F5; border-left:4px solid #087F8C;
  padding:13px 17px; border-radius:7px; color:#224D60; }
  /* Make navigation tabs readable */
button[data-baseweb="tab"] {
    color: #243B53 !important;
    font-weight: 600 !important;
    background-color: #E8EEF3 !important;
    border-radius: 8px 8px 0 0;
}

button[data-baseweb="tab"][aria-selected="true"] {
    color: #FFFFFF !important;
    background-color: #087F8C !important;
}

/* Improve chart containers */
[data-testid="stVegaLiteChart"],
[data-testid="stArrowVegaLiteChart"] {
    background-color: #FFFFFF !important;
    border: 1px solid #E3EBF0;
    border-radius: 12px;
    padding: 12px;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>🌉 Michigan Bridge Condition Change Analysis</h1>
  <p>2019–2025 &nbsp;|&nbsp; Michigan highway bridge inventory &nbsp;|&nbsp; FHWA National Bridge Inventory</p>
</div>
""", unsafe_allow_html=True)

OUTPUTS = Path(__file__).resolve().parent / "outputs"
DATA_FILE = OUTPUTS / "Michigan_Bridge_Priority_Analysis.csv"
MAP_FILE = OUTPUTS / "Michigan_Bridge_Conditions_2025_Clean.gpkg"
SUMMARY_FILE = OUTPUTS / "summary.json"

if not all(path.is_file() for path in (DATA_FILE, MAP_FILE, SUMMARY_FILE)):
    st.error("Analysis files are missing. Run the notebook to regenerate the outputs.")
    st.stop()


@st.cache_data
def load_data(csv_version, map_version, summary_version):
    records = pd.read_csv(DATA_FILE, dtype={"Bridge_ID": str})
    points = gpd.read_file(MAP_FILE, layer="bridge_conditions")
    summary = json.loads(SUMMARY_FILE.read_text(encoding="utf-8"))
    return records, points, summary


def bridge_map(points, height=550):
    view = folium.Map(location=[44.5, -85.5], zoom_start=6,
                      tiles="OpenStreetMap", prefer_canvas=True)
    if not points.empty:
        folium.GeoJson(
            points[["Bridge_ID", "Change_Category", "geometry"]],
            marker=folium.CircleMarker(radius=4, weight=1, fill=True, fill_opacity=.8),
            style_function=lambda f: {
                "color": CHANGE_COLORS[f["properties"]["Change_Category"]],
                "fillColor": CHANGE_COLORS[f["properties"]["Change_Category"]],
            },
            tooltip=folium.GeoJsonTooltip(fields=["Bridge_ID", "Change_Category"],
                                          aliases=["Bridge ID", "Rating change"]),
        ).add_to(view)
    legend = "<br>".join(f'<span style="color:{color}">●</span> {label}'
                         for label, color in CHANGE_COLORS.items())
    view.get_root().html.add_child(folium.Element(
        '<div style="position:fixed; bottom:30px; left:25px; z-index:9999; padding:12px; '
        'background:white; color:#102C46; border-radius:6px; box-shadow:0 2px 10px #789;">'
        f'<b>Bridge condition change</b><br>{legend}</div>'
    ))
    return view


df, mapped, results = load_data(*(p.stat().st_mtime_ns for p in (DATA_FILE, MAP_FILE, SUMMARY_FILE)))
total_bridges = results["matched"]
declined, improved, unchanged = (results["change"][category] for category in list(CHANGE_COLORS)[:3])
unknown = results["change"]["No comparable rating"]

# Branded navigation and project context
with st.sidebar:
    st.markdown("## 🌉 Michigan Bridge Analysis")
    st.caption("TRANSPORTATION INFRASTRUCTURE  2019–2025")
    st.divider()
    st.markdown("### Dashboard guide")
    st.markdown("**Overview** · Statewide results")
    st.markdown("**Interactive Map** · Explore bridge locations")
    st.markdown("**Condition Analysis** · Ratings and transitions")
    st.markdown("**Traffic & Priority** · Exposure and age")
    st.markdown("**Downloads** · Export bridge records")
    st.divider()
    st.metric("Bridges analyzed", f"{total_bridges:,}")
    st.caption("Source: FHWA National Bridge Inventory")
    st.caption("Exploratory analysis; not an engineering safety assessment.")

# Dashboard navigation tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Overview",
    "Interactive Map",
    "Condition Analysis",
    "Traffic & Priority",
    "Downloads"
])

with tab1:
    st.subheader("Statewide Bridge Condition Overview")
    st.caption("Matched bridge records from the 2019 and 2025 inventories")
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("🌉 Total Bridges", f"{total_bridges:,}")
    col2.metric("↘ Declined", f"{declined:,}", f"{declined / total_bridges:.1%} of matched records", delta_color="off")
    col3.metric("↗ Improved", f"{improved:,}", f"{improved / total_bridges:.1%} of matched records", delta_color="off")
    col4.metric("↔ Unchanged", f"{unchanged:,}", f"{unchanged / total_bridges:.1%} of matched records", delta_color="off")

    st.caption(f"{unknown:,} matched records lack comparable ratings. The inventories contain "
               f"{results['inventory_2019']:,} records in 2019 and {results['inventory_2025']:,} in 2025.")
    st.divider()

    st.subheader("Bridge Condition Changes")

    change_chart = pd.DataFrame({
        "Category": list(CHANGE_COLORS),
        "Bridges": [results["change"][label] for label in CHANGE_COLORS]
    })

    chart = alt.Chart(change_chart).mark_bar(
        cornerRadiusEnd=5
    ).encode(
        x=alt.X("Bridges:Q", title="Number of Bridges"),
        y=alt.Y("Category:N", title=None,
                sort=list(CHANGE_COLORS)),
        color=alt.Color(
            "Category:N",
            scale=alt.Scale(
                domain=list(CHANGE_COLORS),
                range=list(CHANGE_COLORS.values())
            ),
            legend=None
        ),
        tooltip=["Category", "Bridges"]
    ).properties(height=240)

    st.altair_chart(chart, width="stretch")
    st.markdown(
        f'<div class="section-note"><b>Key takeaway:</b> '
        f'{unchanged / total_bridges:.1%} of matched bridges were unchanged, '
        f'{declined / total_bridges:.1%} declined and '
        f'{improved / total_bridges:.1%} improved.</div>',
        unsafe_allow_html=True,
    )
    # Bridge condition summary for 2025
    st.divider()

    st.subheader("Michigan Bridge Conditions in 2025")

    condition_counts = pd.Series(results["condition_2025_statewide"]).reindex(CONDITION_COLORS)

    condition_chart = pd.DataFrame({
        "Condition": condition_counts.index,
        "Bridges": condition_counts.values
    })

    chart_2025 = alt.Chart(condition_chart).mark_bar(
        cornerRadiusEnd=5
    ).encode(
        x=alt.X("Condition:N", sort=list(CONDITION_COLORS),
                title="Bridge Condition",
                axis=alt.Axis(labelAngle=0)),
        y=alt.Y("Bridges:Q", title="Number of Bridges"),
        color=alt.Color(
            "Condition:N",
            scale=alt.Scale(
                domain=list(CONDITION_COLORS),
                range=list(CONDITION_COLORS.values())
            ),
            legend=None
        ),
        tooltip=["Condition", "Bridges"]
    ).properties(height=300)

    st.altair_chart(chart_2025, width="stretch")

    st.caption(
        f"All {results['inventory_2025']:,} records in the 2025 Michigan inventory, including bridges without a 2019 match."
    )

with tab2:
    st.subheader("Explore Bridge Records")
    st.subheader("Maintenance Priority Filter")

    priority_options = list(PRIORITY_COLORS)
    selected_priorities = st.multiselect(
        "Select maintenance priority:",
        options=priority_options,
        default=priority_options
    )
    selected_changes = st.multiselect(
        "Select bridge condition changes:",
        options=list(CHANGE_COLORS),
        default=list(CHANGE_COLORS),
        key="shared_condition_filter"
    )
    priority_filtered = df[
        df["Maintenance_Priority"].isin(selected_priorities)
        & df["Change_Category"].isin(selected_changes)
    ].copy()

    st.write(
        "Bridges matching priority selection:",
        len(priority_filtered)
    )

    st.dataframe(
        priority_filtered,
        width="stretch",
        hide_index=True
    )

    st.caption(
        "Source: FHWA National Bridge Inventory (2019 and 2025). "
        "Maintenance priorities are exploratory, not official safety assessments."
    )


    st.divider()
    st.subheader("Interactive Michigan Bridge Map")
    filtered_map = mapped.loc[mapped["Bridge_ID"].isin(priority_filtered["Bridge_ID"])]
    st.caption(f"{len(filtered_map):,} mapped of {len(priority_filtered):,} selected records. "
               "Records with rejected coordinates remain in the table.")
    st_folium(bridge_map(filtered_map), height=550, use_container_width=True,
              returned_objects=[], key="change_map")

with tab3:
    # Compare bridge condition categories in 2019 and 2025
    st.divider()

    st.subheader("Bridge Conditions: 2019 vs 2025")

    comparison = (
        df.loc[df["Condition_Change"].notna(), ["Condition_Category_2019", "Condition_Category_2025"]]
        .rename(columns={"Condition_Category_2019": "2019", "Condition_Category_2025": "2025"})
    )
    st.caption(f"{len(comparison):,} matched bridges with valid condition scores in both years.")
    condition_comparison = pd.DataFrame({
        year: comparison[year].value_counts().reindex(["Good", "Fair", "Poor"], fill_value=0)
        for year in ["2019", "2025"]
    })

    comparison_chart_data = (
        condition_comparison
        .rename_axis("Condition")
        .reset_index()
        .melt(
            id_vars="Condition",
            var_name="Year",
            value_name="Bridges"
        )
        .fillna({"Bridges": 0})
    )

    base = alt.Chart(comparison_chart_data).encode(
        x=alt.X(
            "Condition:N",
            sort=list(CONDITION_COLORS),
            title="Bridge Condition",
            axis=alt.Axis(labelAngle=0)
        ),
        xOffset=alt.XOffset(
            "Year:N",
            sort=["2019", "2025"]
        ),
        y=alt.Y(
            "Bridges:Q",
            title="Number of Bridges",
            scale=alt.Scale(zero=True)
        ),
        color=alt.Color(
            "Year:N",
            scale=alt.Scale(
                domain=["2019", "2025"],
                range=["#2877CF", "#087F8C"]
            ),
            legend=alt.Legend(
                orient="top",
                title=None
            )
        )
    )

    bars = base.mark_bar(
        cornerRadiusTopLeft=4,
        cornerRadiusTopRight=4
    ).encode(
        tooltip=["Condition", "Year", "Bridges"]
    )

    labels = base.mark_text(
        dy=-10,
        fontSize=12,
        fontWeight="bold"
    ).encode(
        text=alt.Text("Bridges:Q", format=",.0f"),
        color=alt.value("#12344D")
    )

    final_chart = (bars + labels).properties(
        height=380
    )

    st.altair_chart(final_chart, width="stretch")

    # Bridge condition transition analysis
    st.divider()

    st.subheader("Bridge Condition Transitions: 2019–2025")

    # Compare condition categories for the same bridges
    transition_table = pd.crosstab(
        comparison["2019"],
        comparison["2025"]
    )

    # Arrange categories in a consistent order
    condition_order = ["Good", "Fair", "Poor"]

    transition_table = transition_table.reindex(
        index=condition_order,
        columns=condition_order,
        fill_value=0
    )

     # Display color-coded transition matrix
    def style_transition(data):
        styles = pd.DataFrame(
            "", index=data.index, columns=data.columns
        )

        for i in range(len(data.index)):
            for j in range(len(data.columns)):
                if i == j:
                    styles.iloc[i, j] = "background-color: #DBEAFE; color: #1D4ED8; font-weight: bold"
                elif j > i:
                    styles.iloc[i, j] = "background-color: #FEE2E2; color: #B91C1C; font-weight: bold"
                else:
                    styles.iloc[i, j] = "background-color: #DCFCE7; color: #15803D; font-weight: bold"

        return styles
    st.write(
    "Explore how bridges moved between Good, Fair, "
    "and Poor condition categories over the six-year period."
    )
    st.dataframe(
        transition_table.style.apply(
            style_transition, axis=None
        ).format("{:,.0f}"),
        width="stretch"
    )

    st.markdown(
        "🟢 Improved category | "
        "🔵 Same category | "
        "🔴 Declined category"
    )    
    st.caption(
    "Rows represent bridge condition in 2019, "
    "while columns represent bridge condition in 2025. "
    "Only bridges with valid ratings in both years are included. "
    "Bridges remaining in the same condition category may still "
    "have experienced changes in their numerical condition ratings."
    )
    # Identify bridges with the greatest condition decline
    st.divider()

    st.subheader("Bridges with the Greatest Condition Decline")

    declining_bridges = df.loc[df["Change_Category"].eq("Declined")].sort_values(
        ["Condition_Change", "Bridge_ID"]
    )

    # Select useful fields for the report
    decline_columns = [
        "Bridge_ID",
        "Condition_2019",
        "Condition_2025",
        "Condition_Change",
        "Year_Built_2025",
        "ADT_2025",
        "Traffic_Year_2025",
    ]

    st.dataframe(
        declining_bridges[decline_columns].head(20),
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "The table shows the 20 bridges with the largest "
        "decreases in condition ratings between 2019 and 2025. "
        "Results are intended for exploratory analysis."
    )

with tab4:
    # Traffic volume filter
    st.divider()

    st.subheader("Explore Bridges by Traffic Volume")

    st.caption("Traffic is from the carried highway feature in the 2025 inventory. "
               "The count year can predate the inventory year.")
    traffic_filter_df = df.loc[df["ADT_2025"].notna()].copy()

    # Define traffic categories
    traffic_filter_df["Traffic_Category"] = pd.cut(
        traffic_filter_df["ADT_2025"],
        bins=[-1, 1000, 5000, 20000, float("inf")],
        labels=[
            "Low (0–1,000)",
            "Moderate (1,001–5,000)",
            "High (5,001–20,000)",
            "Very High (Over 20,000)"
        ]
    )

    # Interactive traffic category filter
    selected_traffic = st.multiselect(
        "Select average daily traffic category:",
        options=list(traffic_filter_df["Traffic_Category"].cat.categories),
        default=list(traffic_filter_df["Traffic_Category"].cat.categories)
    )

    # Filter bridge records
    filtered_traffic = traffic_filter_df[
        traffic_filter_df["Traffic_Category"].isin(selected_traffic)
    ]

    st.write(
        "Bridges matching traffic selection:",
        len(filtered_traffic)
    )

    # Display selected bridge records
    st.dataframe(
        filtered_traffic[
            [
                "Bridge_ID",
                "ADT_2025",
                "Traffic_Year_2025",
                "Traffic_Category",
                "Condition_2019",
                "Condition_2025",
                "Condition_Change",
                "Change_Category"
            ]
        ],
        hide_index=True,
        width="stretch"
    )
    # High-traffic bridges with declining conditions
    st.divider()

    st.subheader("High-Traffic Bridges with Declining Conditions")

    high_traffic_declining = df.loc[df["High_Traffic_Declining"]].sort_values(
        ["Condition_Change", "ADT_2025", "Bridge_ID"], ascending=[True, False, True]
    )

    # Display number of bridges identified
    st.metric(
        "High-Traffic Bridges with Declining Conditions",
        len(high_traffic_declining)
    )

    # Display bridge records
    st.dataframe(
        high_traffic_declining[
            [
                "Bridge_ID",
                "ADT_2025",
                "Traffic_Year_2025",
                "Condition_2019",
                "Condition_2025",
                "Condition_Change",
                "Condition_Category_2025"
            ]
        ],
        hide_index=True,
        width="stretch"
    )

    st.caption(
        "This exploratory screening identifies bridges with "
        "daily traffic above 5,000 vehicles in the 2025 inventory and "
        "declining condition ratings between 2019 and 2025. "
        "It is not an official engineering risk assessment."
    )
    st.subheader("Maintenance Priority")
    st.write(f"High: Poor, or Fair with more than {HIGH_TRAFFIC:,} vehicles/day. "
             f"Medium: Fair with up to {HIGH_TRAFFIC:,} vehicles/day. Low: Good. "
             "Needs data review: Fair with unavailable traffic or no condition rating.")
    priority_chart = pd.Series(results["priority"]).rename_axis("Priority").reset_index(name="Bridges")
    st.altair_chart(alt.Chart(priority_chart).mark_bar(cornerRadiusEnd=5).encode(
        x="Bridges:Q", y=alt.Y("Priority:N", sort=list(PRIORITY_COLORS)),
        color=alt.Color("Priority:N", scale=alt.Scale(domain=list(PRIORITY_COLORS),
                                                       range=list(PRIORITY_COLORS.values())), legend=None),
        tooltip=["Priority", "Bridges"],
    ), width="stretch")

    st.divider()
    st.subheader("High-Traffic Bridge Deterioration Map")
    traffic_points = mapped.loc[mapped["Bridge_ID"].isin(high_traffic_declining["Bridge_ID"])]
    st.caption(f"{len(traffic_points):,} mapped of {len(high_traffic_declining):,} records.")
    st_folium(bridge_map(traffic_points), height=550, use_container_width=True,
              returned_objects=[], key="traffic_map")

    st.divider()
    st.subheader("Bridge Age Distribution in 2025")
    valid_ages = df.loc[df["Bridge_Age_2025"].notna()].copy()

    # Group bridges by age
    age_bins = [-1, 20, 40, 60, 80, 100, float("inf")]
    age_labels = [
        "0–20 years",
        "21–40 years",
        "41–60 years",
        "61–80 years",
        "81–100 years",
        "Over 100 years"
    ]

    valid_ages["Age_Group"] = pd.cut(
        valid_ages["Bridge_Age_2025"],
        bins=age_bins,
        labels=age_labels,
        include_lowest=True
    )

    age_counts = valid_ages["Age_Group"].value_counts().sort_index()

    age_chart_data = age_counts.reset_index()
    age_chart_data.columns = ["Age_Group", "Bridge_Count"]

    age_base = alt.Chart(age_chart_data).encode(
        x=alt.X(
            "Age_Group:N",
            sort=age_labels,
            title="Bridge Age Group",
            axis=alt.Axis(labelAngle=0)
        ),
        y=alt.Y(
            "Bridge_Count:Q",
            title="Number of Bridges",
            scale=alt.Scale(zero=True)
        )
    )

    age_bars = age_base.mark_bar(
        color="#087F8C",
        cornerRadiusTopLeft=5,
        cornerRadiusTopRight=5,
        size=65
    ).encode(
        tooltip=["Age_Group", "Bridge_Count"]
    )

    age_text = age_base.mark_text(
        dy=-10,
        fontSize=13,
        fontWeight="bold",
        color="#123B56"
    ).encode(
        text=alt.Text("Bridge_Count:Q", format=",")
    )

    age_chart = (age_bars + age_text).properties(
        height=380
    )

    st.altair_chart(age_chart, width="stretch")

    st.caption(
        "Bridge ages are estimated for 2025 using the "
        "year-built information from the 2025 bridge inventory."
    )

    
    # Traffic volume analysis
    st.divider()

    st.subheader("Average Daily Traffic by Bridge Condition")

    traffic_data = traffic_filter_df

    # Calculate average daily traffic by bridge condition
    avg_traffic = (
        traffic_data.groupby("Condition_Category_2025")["ADT_2025"]
        .mean()
        .reindex(["Good", "Fair", "Poor"])
    )

    traffic_chart_data = avg_traffic.rename_axis(
        "Condition"
    ).reset_index(name="Average_Traffic")

    traffic_base = alt.Chart(traffic_chart_data).encode(
        x=alt.X(
            "Condition:N",
            sort=list(CONDITION_COLORS),
            title="Bridge Condition",
            axis=alt.Axis(labelAngle=0)
        ),
        y=alt.Y(
            "Average_Traffic:Q",
            title="Average Daily Vehicles"
        )
    )

    traffic_bars = traffic_base.mark_bar(
        cornerRadiusTopLeft=5,
        cornerRadiusTopRight=5,
        size=100
    ).encode(
        color=alt.Color(
            "Condition:N",
            scale=alt.Scale(
                domain=["Good", "Fair", "Poor"],
                range=["#26936F", "#D5A23F", "#D64545"]
            ),
            legend=None
        ),
        tooltip=[
            alt.Tooltip("Condition:N"),
            alt.Tooltip("Average_Traffic:Q", format=",.1f")
        ]
    )

    traffic_labels = traffic_base.mark_text(
        dy=-10,
        fontSize=13,
        fontWeight="bold",
        color="#123B56"
    ).encode(
        text=alt.Text("Average_Traffic:Q", format=",.1f")
    )

    traffic_chart = (
        traffic_bars + traffic_labels
    ).properties(height=380)

    st.altair_chart(traffic_chart, width="stretch")

    st.caption(
        "Average daily traffic is based on 2025 inventory data, "
        "grouped by bridge condition in 2025."
    )

with tab5:
    # Download bridge condition summary
    st.divider()

    st.subheader("Download Bridge Condition Summary")

    summary_report = (
        df["Change_Category"]
        .value_counts()
        .reindex(CHANGE_COLORS, fill_value=0)
        .rename_axis("Condition_Change")
        .reset_index(name="Number_of_Bridges")
    )

    summary_report["Percentage"] = (
        summary_report["Number_of_Bridges"] / len(df) * 100
    ).round(2)

    st.dataframe(summary_report, hide_index=True)

    st.download_button(
        label="Download Bridge Condition Summary (CSV)",
        data=summary_report.to_csv(index=False).encode("utf-8"),
        file_name="Michigan_Bridge_Condition_Summary_2019_2025.csv",
        mime="text/csv"
    )

     # Download high-traffic bridges with declining conditions
    st.divider()

    st.subheader("Download High-Traffic Bridge Records")

    st.write(
        "Download the records of bridges with daily traffic in the 2025 "
        "inventory above 5,000 vehicles and declining condition "
        "ratings between 2019 and 2025."
    )

    # Select useful fields for the CSV export
    export_columns = [
        "Bridge_ID",
        "ADT_2025",
        "Traffic_Year_2025",
        "Condition_2019",
        "Condition_2025",
        "Condition_Change",
        "Change_Category",
        "Maintenance_Priority"
    ]

    export_df = high_traffic_declining[export_columns].copy()

    # Convert the table to CSV
    export_csv = export_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Download High-Traffic Declining Bridges (CSV)",
        data=export_csv,
        file_name="Michigan_High_Traffic_Declining_Bridges.csv",
        mime="text/csv"
    )

    st.caption(
        "These records are provided for exploratory infrastructure "
        "screening and do not represent an official safety assessment."
    )   

    st.subheader("Download Analysis Files")
    st.download_button("Download All Matched Records (CSV)", DATA_FILE.read_bytes(), DATA_FILE.name, "text/csv")
    st.download_button("Download Mappable Matched Records (GeoPackage)", MAP_FILE.read_bytes(),
                       MAP_FILE.name, "application/geopackage+sqlite3")
    st.caption("The filtered download reflects the Interactive Map tab filters and includes records without mapped points.")
    csv_data = priority_filtered.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Download Filtered Bridge Records (CSV)",
        data=csv_data,
        file_name="Michigan_Filtered_Bridge_Records.csv",
        mime="text/csv"
    )

