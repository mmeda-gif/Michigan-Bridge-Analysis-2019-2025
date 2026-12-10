"""Exercise the Streamlit app with the delivered data and filter widgets."""
import json
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

root = Path(__file__).resolve().parent
summary = json.loads((root / "outputs/summary.json").read_text())
records = pd.read_csv(root / "outputs/Michigan_Bridge_Priority_Analysis.csv", dtype={"Bridge_ID": str})
app = AppTest.from_file(str(root / "app.py"), default_timeout=60).run()
assert not app.exception, list(app.exception)
assert not app.error, list(app.error)
assert [tab.label for tab in app.tabs] == [
    "Overview", "Interactive Map", "Condition Analysis", "Traffic & Priority", "Downloads"
]
metrics = {metric.label: metric.value for metric in app.metric}
for label, expected in {
    "🌉 Total Bridges": f"{summary['matched']:,}",
    "↘ Declined": f"{summary['change']['Declined']:,}",
    "↗ Improved": f"{summary['change']['Improved']:,}",
    "↔ Unchanged": f"{summary['change']['Unchanged']:,}",
    "High-Traffic Bridges with Declining Conditions": str(summary["high_traffic_declining"]),
}.items():
    assert metrics[label] == expected, metrics

assert len(app.get("download_button")) == 5
assert any(len(table.value) == summary["matched"] for table in app.dataframe)
transition = app.tabs[2].dataframe[0].value
assert transition.to_numpy().sum() == summary["comparable"]

app.multiselect[0].set_value(["High"])
app.multiselect[1].set_value(["Declined"])
app.multiselect[2].set_value(["High (5,001–20,000)"])
app.run()
assert not app.exception, list(app.exception)
selected = records.loc[records["Maintenance_Priority"].eq("High") & records["Change_Category"].eq("Declined")]
assert set(app.tabs[1].dataframe[0].value["Bridge_ID"]) == set(selected["Bridge_ID"])
assert any(f"{selected['Coordinate_Valid_2025'].sum():,} mapped of {len(selected):,}" in item.value
           for item in app.tabs[1].caption)
traffic = app.tabs[3].dataframe[0].value
assert len(traffic) > 0 and traffic["ADT_2025"].between(5001, 20000).all()

for widget in app.multiselect:
    widget.set_value([])
app.run()
assert not app.exception, list(app.exception)
assert app.tabs[1].dataframe[0].value.empty
assert app.tabs[3].dataframe[0].value.empty
print("Passed: five tabs, metrics, transitions, five download controls, priority/change/traffic filters and empty selections.")
