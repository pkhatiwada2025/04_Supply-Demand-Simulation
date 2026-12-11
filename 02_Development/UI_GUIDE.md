# V0.3 — current status and instructions (2026-12-10)

**Current operational reference:** [V0.3_MIGRATION_GUIDE.md](V0.3_MIGRATION_GUIDE.md), [V0.3_REQUIREMENTS_AND_DECISIONS.md](V0.3_REQUIREMENTS_AND_DECISIONS.md), [V0.3_ARCHITECTURE.md](V0.3_ARCHITECTURE.md) and [test record](../04_Verification/V0.3_TEST_RESULTS.md). Historical sections below are retained for traceability; old root-level commands and planned dates are superseded by this V0.3 update.

# UI guide — V0.3a

Smart Solar navy (#304675), solar red (#ED503C), navigation navy (#101E33) and light blue-grey background (#F1F5FA). Company logo is the supplied asset; colors are approximate, not a verified brand standard.

## Interface

Japanese-first labels; short English terms for navigation titles, principal sections and primary buttons. Japanese-only field labels and chart legends reduce crowding. Four pages:

- 案件・入力条件: optional project information, simulation preset, independent PV/demand/CHP sources, equipment, preview, Run.
- 試算結果: applied input basis, quick adjustment and Recalculate, five KPI blocks, no-battery comparison and all six graphs.
- 詳細データ・検証: applied settings, internal validation, monthly and interval tables, saved legacy reference information.
- レポート出力: result CSV, monthly CSV, normalized-input CSV and basis JSON. PDF/Excel reporting planned.

## Graph definitions

| Order | Graph | Units |
|---|---|---|
| 1 | Average daily generation / battery / grid | kW and stored energy kWh |
| 2 | Average daily demand supply mix | kW |
| 3 | Monthly demand supply mix | kWh |
| 4 | Detailed operation (default 10 days) | kW and stored energy kWh |
| 5 | Detailed demand supply mix | kW |
| 6 | SOC profile | % |

Average graphs share start/end month. Detailed graphs share date and duration. 30-minute interval energy converts to average power by multiplying by 2; stored energy is not multiplied. Supply mix stack contains PV direct + CHP direct + battery discharge + grid import only. Other generation/export series are lines, not parts of the demand stack. SOC is end-of-interval, limits shown as dotted lines. Monthly totals do not add demand and supply together.

Demand red, PV yellow, CHP teal, import light blue, export grey, charge green, discharge navy, SOC purple. Keep consistent across graphs. Plotly provides hover/zoom and graph image export. Browser visual checks remain necessary.

## Modules

- `app.py`: page workflow, widget state, preview, user controls, result snapshots.
- `input_methods.py`: method registry and presets, release availability and guidance.
- `profiles.py`: profile generation, common input schema, templates, validation.
- `simulation.py`: orchestrates profiles, battery conditions, engine, result snapshot and checks; no Streamlit dependency.
- `engine.py`, `legacy.py`: unchanged original calculation and Excel reader.
- `reporting.py`, `labels.py`: retained V0.2 aggregation, saved reference extraction, labels.
- `ui.py`: theme and charts; update appearance independently from dispatch.
- `test_engine.py`, `test_reporting.py`, `test_v03a.py`: regression and feature checks.

For V0.3b add new validated adapters and their data library to the registry. The common 30-minute engine interface and results page remain the same. Do not mark a method available until its implementation and data are verified. See master roadmap for deferred work.

## V0.3a.1 — presentation refinement

- `ui.py`: `SECTION_COLORS`, `section()` control the input headers; `CSS` controls the sidebar size, navigation and card styling. `COLORS` is the shared palette for plots and PV/CHP dashboard text. PV uses darker ochre for readability; CHP uses teal. `battery_diagram()`, `supply_donut()` and `comparison_html()` create the new visuals.
- `app.py`: `battery_fields()` uses two SOC sliders; initial SOC remains read-only and bounded by the existing calculation policy. Both input and quick-adjustment screens use the same function. `dashboard()` shows the non-grid/grid donut, four-source stacked bar and visible no-battery comparisons when an effective capacity and PCS are positive. `charts()` retains all six charts.
- `input_methods.py`: `PRESET_HELP` explains each preset. Regional weather estimate is still under development; the supported input methods have not changed.
- `report_view.py`: seven report sections based on the legacy `試算概要` sheet. Current results use the last completed run; legacy saved values are separately shown. Financial values are not calculated, and source-attributed battery discharge / renewable share are not claimed.
- `simulation.py`: adds optional facility name, voltage class and reference PV capacity metadata, plus the revision string. The numerical functions are unchanged. The PV capacity entry is descriptive only.
- `test_ui_patch.py`: tests visual data, zero cases, color consistency and report group mapping. These are not browser interaction tests.

## V0.3.1 GPS controls
Coordinates in Project information, weather-based annual PV preset in `input_methods.py`, GPS controls in `app.py::gps_controls`, integer tilt/azimuth and compact compass. `gps_ready` blocks preview/run until exact matching validated reference and local live gate. Explicit fetch only; station, distance, monthly preview, weights download and errors. `gps_profiles.py` handles session profile and validation; `report_view.py` adds GPS rows to existing seven report sections. No change to dispatch or the agreed sidebar/results layout. Actual Streamlit rendering must be verified on Windows.


## V0.3.2
Home is the first page; Japanese/English columns, quick start, manual and references. Normal Inputs: project/year, generation & demand, battery, review/run. Category headings navy/gold/orange/teal/green/purple, lighter subheadings. Automatic METPV coordinates only in its PV section. File methods show CSV and Prepare XLSX / Download XLSX. Results quick controls directly after the five navigation items, then confirmed clear, feedback and review footer. Reports downloads before summary sections. Preserve selected period for all three detailed plots.
