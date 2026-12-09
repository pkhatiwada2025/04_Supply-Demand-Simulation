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
