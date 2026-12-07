# V0.2 UI guide | 需給シミュレーション

## Design
Smart Solar supplied logo in a white header on a dark navy sidebar. Navy #304675, solar red #ED503C, navigation #101E33, background #F1F5FA, white metric cards. Approximate branding based on supplied references. Japanese primary text with English in 【 】. Internal variable names and original interval CSV schema remain unchanged. Streamlit system controls and raw library errors may still appear in English.

## Pages
- ダッシュボード【Dashboard】: energy indicators, monthly demand supply mix, two selectable-month average clock-slot charts, monthly table.
- 試算条件【Conditions】: report metadata, effective battery/CHP conditions, saved Excel energy results when imported.
- 詳細グラフ【Detailed charts】: selectable start day and interval range (10 days default), operational power / stored energy, demand supply mix, SOC percent.
- 料金・事業収支【Economics】: saved tariff, customer and business reference values only; not live calculations.
- データ出力【Export】: monthly and original 30-minute CSV.

## Chart mapping to Excel 試算概要
| Excel chart | V0.2 page | Unit |
|---|---|---|
| 発電・蓄電池・系統連系状況（時刻別平均） | Dashboard | kW; secondary kWh |
| 需要の供給源構成（時刻別平均） | Dashboard | kW |
| 需要の供給源構成（月別） | Dashboard | kWh |
| 発電・蓄電池・系統連系状況（10日間） | Detailed charts | kW; secondary kWh |
| 需要の供給源構成（10日間） | Detailed charts | kW |
| SOC（Python追加） | Detailed charts | % |

Supply stack = PV direct + CHP direct + discharge + grid import = demand. Export is not a demand source; generation and demand lines are not part of the stack. Power = 2 × 30-minute energy; storage stays kWh. Average profile includes zero generation during downtime. Month filters apply to the average charts only; monthly totals and indicators cover the entire input period. Nonannual input is not extrapolated.

Self-consumption equivalent (non-grid demand supply) = demand − import; includes discharge from initial storage. It is not a certified renewable share. PV/CHP direct supply excludes any battery discharge origin attribution. No source-tracing changes made. Saved finance values never update with new conditions.

## Maintenance
`labels.py` — display names and choices. `ui.py` — CSS, logo and charts. `reporting.py` — aggregation and read-only cached report data. `app.py` — controls and page assembly. `engine.py`, `legacy.py` — existing logic, unchanged. `.streamlit/config.toml` — theme and auto rerun. `test_reporting.py` — presentation tests. See `V0.2_UPDATE_GUIDE.md` for Git workflow and testing.
