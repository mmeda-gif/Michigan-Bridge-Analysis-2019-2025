"""Validate exported files and edge cases against the analysis cohort."""
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
from PIL import Image

from bridge_analysis import add_condition, assign_priority, normalize_ids


def verify(root, old, new, matched, unmatched, summary):
    out = root / "outputs"
    assert (len(old), len(new), len(matched)) == (11244, 11397, 11143)
    assert len(unmatched) == len(old) + len(new) - 2 * len(matched)
    assert summary["condition_2019_statewide"] == {"Good": 4304, "Fair": 5723, "Poor": 1217, "No rating": 0}
    assert json.loads((out / "summary.json").read_text()) == summary
    assert summary["fhwa_rating_differences_2025"] == 0
    assert summary["fhwa_category_differences_2025"] == 0
    assert sum(summary["change"].values()) == sum(summary["priority"].values()) == len(matched)
    assert summary["comparable"] == len(matched) - summary["change"]["No comparable rating"]
    assert not matched["Bridge_ID"].duplicated().any()
    fixture = pd.DataFrame(
        [["N", "N", "N", "0"], ["8", "7", "5", "N"], ["N", "", "X", None]],
        columns=list("abcd"),
    )
    add_condition(fixture, list("abcd"), 2025)
    assert fixture["Condition_Category_2025"].tolist() == ["Poor", "Fair", "No rating"]
    assert fixture["Unexpected_Component_Codes_2025"].tolist() == [0, 0, 1]
    assert assign_priority(
        pd.Series(["Poor", "Fair", "Fair", "Fair", "Good", "No rating"]),
        pd.Series([None, 5000, 5001, None, None, 20000]),
    ).tolist() == ["High", "Medium", "High", "Needs data review", "Low", "Needs data review"]
    try:
        normalize_ids(pd.DataFrame({"Bridge_ID": [" 001", "001 "]}))
    except ValueError:
        pass
    else:
        raise AssertionError("Duplicate normalized IDs should fail.")

    def compare(actual, expected):
        pd.testing.assert_frame_equal(
            actual.reset_index(drop=True), expected[actual.columns].reset_index(drop=True),
            check_dtype=False, check_categorical=False
        )

    for name, expected in {
        "Michigan_Bridge_Priority_Analysis.csv": matched,
        "Michigan_Bridge_Analysis_2019_2025.csv": matched.drop(
            columns=["Maintenance_Priority", "High_Traffic_Declining"]
        ),
        "Unmatched_Bridge_IDs.csv": unmatched,
        "Rejected_2025_Coordinates.csv": new.loc[~new["Coordinate_Valid_2025"],
                                                 ["Bridge_ID", "Longitude_2025", "Latitude_2025"]],
    }.items():
        text_columns = {"Bridge_ID": str, "ADT_2019_Raw": str, "Traffic_Year_2019_Raw": str}
        actual = pd.read_csv(out / name, dtype=text_columns, keep_default_na=False, na_values=[""])
        assert set(actual) == set(expected)
        compare(actual, expected)

    for name, layer, expected in [
        ("Michigan_Bridge_Conditions_2025.gpkg", "bridge_conditions", matched),
        ("Michigan_Bridge_Conditions_2025.gpkg", "statewide_2025", new),
        ("Michigan_Bridge_Conditions_2025_Clean.gpkg", "bridge_conditions",
         matched.loc[matched["Coordinate_Valid_2025"]]),
    ]:
        actual = gpd.read_file(out / name, layer=layer)
        assert actual.crs.to_epsg() == 4326
        assert set(actual) == set(expected) | {"geometry"}
        compare(actual.drop(columns="geometry"), expected)
        valid = actual["Coordinate_Valid_2025"]
        assert actual.geometry.notna().equals(valid)
        assert actual.loc[valid].geometry.geom_type.eq("Point").all()
        assert actual.loc[valid].geometry.x.eq(actual.loc[valid, "Longitude_2025"]).all()
        assert actual.loc[valid].geometry.y.eq(actual.loc[valid, "Latitude_2025"]).all()

    aggregates = pd.read_csv(out / "Age_and_Traffic_by_Condition.csv")
    for row in aggregates.itertuples():
        subset = matched.loc[matched["Condition_Category_2025"].eq(row.Condition_Category_2025)]
        for field, count, mean, median in [
            ("Bridge_Age_2025", row.Age_Count, row.Mean_Age_2025, row.Median_Age_2025),
            ("ADT_2025", row.Traffic_Count, row.Mean_ADT_2025, row.Median_ADT_2025),
        ]:
            values = subset[field].dropna()
            assert len(values) == count
            if count:
                assert abs(values.sum() / count - mean) < 1e-8
                assert values.median() == median

    for path in out.glob("*.png"):
        with Image.open(path) as image:
            assert image.width > 1000 and image.height > 700
            image.verify()
    assert len(list(out.glob("*.png"))) == 7
    return "Verified source counts, rating and priority edge cases, all core CSVs, three spatial layers, and seven PNGs."


if __name__ == "__main__":
    from bridge_analysis import compare_inventories, read_inventories, summarize

    root = Path(__file__).resolve().parent
    old, new = read_inventories(root)
    matched, unmatched = compare_inventories(old, new)
    print(verify(root, old, new, matched, unmatched, summarize(old, new, matched, unmatched)))
