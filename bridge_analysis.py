"""Reproducible Michigan NBI analysis and exports."""
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from shapely.geometry import Point

COMPONENTS = ("Deck", "Super", "Sub", "Culvert")
RATING_CODES = set("0123456789")
CONDITION_COLORS = {"Good": "#29966F", "Fair": "#D9A441", "Poor": "#D94A4A",
                    "No rating": "#64748B"}
CHANGE_COLORS = {"Declined": "#D94A4A", "Improved": "#29966F",
                 "Unchanged": "#2877CF", "No comparable rating": "#64748B"}
PRIORITY_COLORS = {"High": "#D94A4A", "Medium": "#D9A441", "Low": "#29966F",
                   "Needs data review": "#64748B"}
HIGH_TRAFFIC = 5000
BOUNDS = (-91, 41.5, -82, 49)
SOURCE_HASHES = {
    "MI19.txt": "17fa4703837bb167e35e933e69c681fe0921fd1d6f58c9ccdea1c22d51598a62",
    "MI25.geojson": "b8a01d6ef487dca3256727211632ea0cef1918b451f0e81ec8e860b81f518409",
}


def condition_category(rating):
    return pd.cut(rating, [-1, 4, 6, 9], labels=["Poor", "Fair", "Good"]).astype(
        "string"
    ).fillna("No rating")


def add_condition(frame, raw_columns, year):
    raw = frame[raw_columns].astype("string").apply(lambda col: col.str.strip())
    valid = raw.isin(RATING_CODES)
    for component, col in zip(COMPONENTS, raw_columns):
        frame[f"{component}_{year}"] = pd.to_numeric(raw[col].where(valid[col]))
    frame[f"Condition_{year}"] = frame[[f"{c}_{year}" for c in COMPONENTS]].min(axis=1)
    frame[f"Condition_Category_{year}"] = condition_category(frame[f"Condition_{year}"])
    frame[f"Rated_Components_{year}"] = valid.sum(axis=1)
    frame[f"Unexpected_Component_Codes_{year}"] = (
        ~(valid | raw.isin(["N", ""]) | raw.isna())
    ).sum(axis=1)


def decode_coordinate(values, degree_digits):
    parts = values.str.extract(fr"^(\d{{{degree_digits}}})(\d{{2}})(\d{{2}})(\d{{2}})$")
    degrees, minutes, seconds, hundredths = [pd.to_numeric(parts[i]) for i in range(4)]
    decimal = degrees + minutes / 60 + (seconds + hundredths / 100) / 3600
    return decimal.where(minutes.lt(60) & seconds.lt(60))


def inside_michigan_envelope(lon, lat):
    west, south, east, north = BOUNDS
    return lon.between(west, east) & lat.between(south, north)


def clean_traffic(frame, year):
    traffic = pd.to_numeric(frame[f"ADT_{year}_Raw"], errors="coerce")
    count_year = pd.to_numeric(frame[f"Traffic_Year_{year}_Raw"], errors="coerce")
    dated = count_year.between(1900, year) & count_year.mod(1).eq(0)
    frame[f"Traffic_Year_{year}"] = count_year.where(dated)
    frame[f"ADT_{year}"] = traffic.where(dated & traffic.ge(0) & traffic.mod(1).eq(0))


def normalize_ids(frame):
    frame["Bridge_ID"] = frame["Bridge_ID"].astype("string").str.strip()
    if frame["Bridge_ID"].isna().any() or frame["Bridge_ID"].eq("").any():
        raise ValueError("Missing bridge ID. Review the source inventory.")
    if frame["Bridge_ID"].duplicated().any():
        raise ValueError("Duplicate bridge ID after trimming. Review the source inventory.")


def read_inventories(root):
    source = root / "Data"
    for name, expected in SOURCE_HASHES.items():
        if hashlib.sha256((source / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"{name} does not match the verified FHWA snapshot.")
    raw19 = pd.read_csv(source / "MI19.txt", dtype=str, keep_default_na=False)
    if not (raw19["STATE_CODE_001"].eq("26") & raw19["RECORD_TYPE_005A"].eq("1")).all():
        raise ValueError("Unexpected state or non-carried record in 2019 inventory.")
    cols19 = {
        "STRUCTURE_NUMBER_008": "Bridge_ID", "YEAR_BUILT_027": "Year_Built_2019",
        "ADT_029": "ADT_2019_Raw", "YEAR_ADT_030": "Traffic_Year_2019_Raw",
    }
    old = raw19[list(cols19)].rename(columns=cols19).copy()
    rating19 = ["DECK_COND_058", "SUPERSTRUCTURE_COND_059", "SUBSTRUCTURE_COND_060",
                "CULVERT_COND_062"]
    old[rating19] = raw19[rating19]
    add_condition(old, rating19, 2019)
    old = old.drop(columns=rating19)
    old["Year_Built_2019"] = pd.to_numeric(old["Year_Built_2019"], errors="coerce")
    old["Year_Built_2019"] = old["Year_Built_2019"].where(old["Year_Built_2019"].between(1800, 2019))
    old["Latitude_2019"] = decode_coordinate(raw19["LAT_016"].str.strip(), 2)
    old["Longitude_2019"] = -decode_coordinate(raw19["LONG_017"].str.strip(), 3)
    old["Coordinate_Valid_2019"] = inside_michigan_envelope(old["Longitude_2019"], old["Latitude_2019"])
    clean_traffic(old, 2019)

    features = json.loads((source / "MI25.geojson").read_text(encoding="utf-8"))["features"]
    rows = []
    for feature in features:
        p = feature["properties"]
        if p["BL01"] != 26 or p["DATA_YEAR"] != "6/15/2025":
            raise ValueError("Unexpected state or snapshot date in 2025 inventory.")
        carried = [f for f in p["Features"] if f["BF01"].startswith("H") and f["BF02"] == "C"]
        if len(carried) != 1:
            raise ValueError(f"Expected one carried highway feature for {p['BID01']}.")
        road = carried[0]
        geometry = feature.get("geometry") or {}
        coords = geometry.get("coordinates", [])
        lon, lat = coords[:2] if geometry.get("type") == "Point" and len(coords) >= 2 else (None, None)
        rows.append({
            "Bridge_ID": p["BID01"], "Year_Built_2025": p.get("BW01"),
            "Longitude_2025": lon, "Latitude_2025": lat,
            "Reported_Longitude_2025": p.get("BL06"), "Reported_Latitude_2025": p.get("BL05"),
            "ADT_2025_Raw": road.get("BH09"), "Traffic_Year_2025_Raw": road.get("BH11"),
            "FHWA_Condition_2025": p.get("BC13"), "FHWA_Category_2025": p.get("BC12"),
            **{f"BC0{i}": p.get(f"BC0{i}") for i in range(1, 5)},
        })
    new = pd.DataFrame(rows)
    rating25 = ["BC01", "BC02", "BC03", "BC04"]
    add_condition(new, rating25, 2025)
    new = new.drop(columns=rating25)
    new["FHWA_Condition_2025"] = pd.to_numeric(new["FHWA_Condition_2025"], errors="coerce")
    new["FHWA_Category_2025"] = new["FHWA_Category_2025"].map({"G": "Good", "F": "Fair", "P": "Poor"})
    new["Coordinate_Valid_2025"] = (
        inside_michigan_envelope(new["Longitude_2025"], new["Latitude_2025"])
        & np.isclose(new["Longitude_2025"], new["Reported_Longitude_2025"], rtol=0, atol=1e-6)
        & np.isclose(new["Latitude_2025"], new["Reported_Latitude_2025"], rtol=0, atol=1e-6)
    )
    new["Year_Built_2025"] = pd.to_numeric(new["Year_Built_2025"], errors="coerce")
    new["Year_Built_2025"] = new["Year_Built_2025"].where(new["Year_Built_2025"].between(1800, 2025))
    new["Bridge_Age_2025"] = 2025 - new["Year_Built_2025"]
    clean_traffic(new, 2025)
    normalize_ids(old)
    normalize_ids(new)
    return old, new


def assign_priority(condition, traffic):
    return np.select(
        [condition.eq("Poor").to_numpy(dtype=bool), (condition.eq("Fair") & traffic.gt(HIGH_TRAFFIC)).to_numpy(dtype=bool, na_value=False),
         (condition.eq("Fair") & traffic.notna()).to_numpy(dtype=bool), condition.eq("Good").to_numpy(dtype=bool)],
        ["High", "High", "Medium", "Low"], default="Needs data review",
    )


def compare_inventories(old, new):
    combined = old.merge(new, on="Bridge_ID", how="outer", validate="one_to_one", indicator=True)
    matched = combined.loc[combined["_merge"].eq("both")].drop(columns="_merge").copy()
    for year in (2019, 2025):
        matched[f"Coordinate_Valid_{year}"] = matched[f"Coordinate_Valid_{year}"].astype(bool)
    for component in (*COMPONENTS, "Condition"):
        matched[f"{component}_Change"] = matched[f"{component}_2025"] - matched[f"{component}_2019"]
    change = matched["Condition_Change"]
    matched["Change_Category"] = np.select(
        [change.lt(0).to_numpy(dtype=bool, na_value=False), change.gt(0).to_numpy(dtype=bool, na_value=False), change.eq(0).to_numpy(dtype=bool, na_value=False)],
        list(CHANGE_COLORS)[:3], default="No comparable rating",
    )
    matched["Maintenance_Priority"] = assign_priority(
        matched["Condition_Category_2025"], matched["ADT_2025"]
    )
    matched["High_Traffic_Declining"] = (
        matched["ADT_2025"].gt(HIGH_TRAFFIC).fillna(False) & change.lt(0).fillna(False)
    )
    unmatched = combined.loc[combined["_merge"].ne("both"), ["Bridge_ID", "_merge"]].copy()
    unmatched["Inventory"] = unmatched.pop("_merge").map({"left_only": "2019 only", "right_only": "2025 only"})
    return matched, unmatched


def spatial(frame):
    points = [
        Point(lon, lat) if valid else None
        for lon, lat, valid in zip(frame["Longitude_2025"], frame["Latitude_2025"],
                                   frame["Coordinate_Valid_2025"])
    ]
    return gpd.GeoDataFrame(frame.copy(), geometry=points, crs="EPSG:4326")


def count(frame, column, colors):
    return frame[column].value_counts().reindex(colors, fill_value=0)


def summarize(old, new, matched, unmatched):
    located = matched.loc[matched["Coordinate_Valid_2025"]]
    return {
        "inventory_2019": len(old), "inventory_2025": len(new), "matched": len(matched),
        "comparable": int(matched["Condition_Change"].notna().sum()),
        "unmatched": {year: int((unmatched["Inventory"] == year).sum())
                      for year in ["2019 only", "2025 only"]},
        "invalid_coordinates_2019": int((~old["Coordinate_Valid_2019"]).sum()),
        "invalid_coordinates_2025": int((~new["Coordinate_Valid_2025"]).sum()),
        "matched_mappable": len(located),
        "change": count(matched, "Change_Category", CHANGE_COLORS).to_dict(),
        "mapped_change": count(located, "Change_Category", CHANGE_COLORS).to_dict(),
        "condition_2019_statewide": count(old, "Condition_Category_2019", CONDITION_COLORS).to_dict(),
        "condition_2019_matched": count(matched, "Condition_Category_2019", CONDITION_COLORS).to_dict(),
        "condition_2025_matched": count(matched, "Condition_Category_2025", CONDITION_COLORS).to_dict(),
        "condition_2025_statewide": count(new, "Condition_Category_2025", CONDITION_COLORS).to_dict(),
        "priority": count(matched, "Maintenance_Priority", PRIORITY_COLORS).to_dict(),
        "valid_traffic_2019_matched": int(matched["ADT_2019"].notna().sum()),
        "valid_traffic_2025_matched": int(matched["ADT_2025"].notna().sum()),
        "valid_age_2025_matched": int(matched["Bridge_Age_2025"].notna().sum()),
        "high_traffic_declining": int(matched["High_Traffic_Declining"].sum()),
        "fhwa_rating_differences_2025": int(new["Condition_2025"].ne(new["FHWA_Condition_2025"]).sum()),
        "fhwa_category_differences_2025": int(new["Condition_Category_2025"].ne(new["FHWA_Category_2025"]).sum()),
    }


def draw_bar(series, colors, title, ylabel, subtitle, path, decimals=0):
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(series.index, series, color=[colors[label] for label in series.index])
    labels = [f"{v:,.{decimals}f}" if pd.notna(v) else "No data" for v in series]
    ax.bar_label(bars, labels=labels, padding=4, color="#102C46")
    ax.margins(y=.15)
    ax.set_ylabel(ylabel)
    ax.set_title(title, loc="left", pad=26, color="#102C46", fontweight="bold", fontsize=15)
    ax.text(0, 1.015, subtitle, transform=ax.transAxes, color="#4B6476", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=.2)
    fig.savefig(path, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def draw_map(frame, column, colors, title, path):
    located = frame.loc[frame["Coordinate_Valid_2025"]]
    fig, ax = plt.subplots(figsize=(10, 9))
    for label in colors:
        subset = located.loc[located[column].eq(label)]
        ax.scatter(subset["Longitude_2025"], subset["Latitude_2025"], s=7, alpha=.65,
                   c=colors[label], label=f"{label} ({len(subset):,})", linewidths=0)
    ax.legend(loc="upper right", markerscale=2, framealpha=.95)
    ax.set(xlim=(BOUNDS[0], BOUNDS[2]), ylim=(BOUNDS[1], BOUNDS[3]),
           xlabel="Longitude (°)", ylabel="Latitude (°)")
    ax.set_aspect(1 / np.cos(np.deg2rad(45)))
    ax.set_facecolor("#F3F7FA")
    ax.grid(alpha=.2)
    ax.set_title(title, loc="left", fontweight="bold", color="#102C46", pad=25)
    ax.text(0, 1.015, f"FHWA NBI • {len(located):,} mapped of {len(frame):,} records",
            transform=ax.transAxes, fontsize=9, color="#4B6476")
    fig.savefig(path, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def export_results(root, new, matched, unmatched, summary):
    out = root / "outputs"
    out.mkdir(exist_ok=True)
    analysis = matched.drop(columns=["Maintenance_Priority", "High_Traffic_Declining"])
    analysis.to_csv(out / "Michigan_Bridge_Analysis_2019_2025.csv", index=False)
    matched.to_csv(out / "Michigan_Bridge_Priority_Analysis.csv", index=False)
    unmatched.to_csv(out / "Unmatched_Bridge_IDs.csv", index=False)
    rejects = new.loc[~new["Coordinate_Valid_2025"],
                      ["Bridge_ID", "Longitude_2025", "Latitude_2025"]]
    rejects.to_csv(out / "Rejected_2025_Coordinates.csv", index=False)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    all_points = spatial(matched)
    clean = all_points.loc[all_points.geometry.notna()]
    full_file = out / "Michigan_Bridge_Conditions_2025.gpkg"
    clean_file = out / "Michigan_Bridge_Conditions_2025_Clean.gpkg"
    for file in [full_file, clean_file]:
        file.unlink(missing_ok=True)
    all_points.to_file(full_file, layer="bridge_conditions", driver="GPKG", geometry_type="Point")
    spatial(new).to_file(full_file, layer="statewide_2025", driver="GPKG", geometry_type="Point")
    clean.to_file(clean_file, layer="bridge_conditions", driver="GPKG", geometry_type="Point")

    draw_map(new, "Condition_Category_2025", CONDITION_COLORS,
             "Michigan bridge conditions in 2025 · statewide inventory",
             out / "Michigan_Bridge_Conditions_2025.png")
    draw_map(matched, "Condition_Category_2025", CONDITION_COLORS,
             "Michigan bridge conditions in 2025 · matched records",
             out / "Michigan_Bridge_Conditions_2025_Clean.png")
    draw_map(matched, "Change_Category", CHANGE_COLORS, "Michigan bridge condition change · 2019–2025",
             out / "Michigan_Bridge_Condition_Changes_2019_2025.png")
    subtitle = f"Matched inventory cohort • {len(matched):,} records"
    draw_bar(count(matched, "Change_Category", CHANGE_COLORS), CHANGE_COLORS,
             "Bridge rating changes, 2019–2025", "Bridges", subtitle,
             out / "bridge_condition_changes_2019_2025.png")
    draw_bar(count(matched, "Maintenance_Priority", PRIORITY_COLORS), PRIORITY_COLORS,
             "Exploratory maintenance screening", "Bridges", subtitle,
             out / "Michigan_Bridge_Maintenance_Priorities.png")
    groups = matched.groupby("Condition_Category_2025")
    for field, name, title, axis in [
        ("Bridge_Age_2025", "Bridge_Age_by_Condition_2025.png", "Mean bridge age by 2025 condition", "Years"),
        ("ADT_2025", "Bridge_Traffic_by_Condition.png", "Mean daily traffic by 2025 condition", "Vehicles per day"),
    ]:
        stats = groups[field].agg(["mean", "count"]).reindex(CONDITION_COLORS)
        stats = stats.loc[stats["count"].fillna(0).gt(0)]
        draw_bar(stats["mean"], CONDITION_COLORS, title, axis,
                 f"Matched records with valid data • n = {int(stats['count'].sum()):,}",
                 out / name, decimals=1)
    groups.agg(
        Age_Count=("Bridge_Age_2025", "count"),
        Mean_Age_2025=("Bridge_Age_2025", "mean"),
        Median_Age_2025=("Bridge_Age_2025", "median"),
        Traffic_Count=("ADT_2025", "count"),
        Mean_ADT_2025=("ADT_2025", "mean"),
        Median_ADT_2025=("ADT_2025", "median"),
    ).to_csv(out / "Age_and_Traffic_by_Condition.csv")
