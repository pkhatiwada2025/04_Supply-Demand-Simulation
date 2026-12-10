# V0.3 — current status and instructions (2026-12-10)

**Current operational reference:** [V0.3_MIGRATION_GUIDE.md](V0.3_MIGRATION_GUIDE.md), [V0.3_REQUIREMENTS_AND_DECISIONS.md](V0.3_REQUIREMENTS_AND_DECISIONS.md), [V0.3_ARCHITECTURE.md](V0.3_ARCHITECTURE.md) and [test record](../04_Verification/V0.3_TEST_RESULTS.md). Historical sections below are retained for traceability; old root-level commands and planned dates are superseded by this V0.3 update.

# Supply-Demand Simulation — migration prototype 0.1
2026-12-04 | Internal engineering evaluation only

## Start on Windows (VS Code PowerShell)
Extract this ZIP into a local folder. Open the extracted `simulation_migration` folder in VS Code. Use Python 3.12 or 3.13 for the initial setup (3.14 compatibility not verified).

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```
If Python 3.13 is not installed, use an installed compatible Python version. Browser opens at http://localhost:8501. No paid AI API, no Excel execution, no external server required. Dependency installation requires network/package access. This environment could not install Streamlit; the calculation engine and actual workbook import were tested, and UI source syntax was checked, but the Streamlit UI was not run here.

## First test
Choose `Synthetic demonstration` or `Import existing Excel result` and select the existing Makubetsu CASE4 workbook from the supplied master archive. Keep `Use battery conditions saved in workbook` selected. Expected purchase 263,558.84555 kWh; sale 1,444.39875 kWh. The legacy reader assigns a canonical 2018 Jan–Dec timeline to preserve row order, not actual observed timestamps. Do not use this mapped timeline for real-date tariff matching. Upload normalized data to preserve true dates.

Normalized inputs: `timestamp,demand_kwh,pv_kwh,chp_kwh` (CHP optional). Each row is JST interval start, local naive ISO timestamp, energy in kWh for 30 minutes. No missing, duplicate, unordered or negative values. Short periods allowed; nonannual profile warned. CHP annual-average option is a simplified mode, not a port of the seasonal/maintenance scheduler. The legacy reader supports the supplied corrected v2.02/v1.3 format with explicit SOC settings; use normalized input for other formats. It reads cached values, never evaluates Excel formulas. Annual totals are for the supplied period. For annual average mode, a full-year count is required; verify the actual date coverage.

## Engineering scope
- AC-coupled, generation-following battery, no grid charging, no dispatch optimization, unrestricted grid import/export, no degradation or auxiliary load modeling.
- Battery capacity is the SOC reference. Avoid double-derating nominal capacity and SOC window. The prototype rejects out-of-range initial SOC rather than silently clamping as Excel does.
- Separate charge/discharge efficiencies; set equal to 1 minus legacy common loss rate for parity.
- Direct PV/CHP allocation only; discharged energy not attributed to generation source. Initial stored energy may contribute to load; avoid presenting all battery discharge as renewable self-consumption.
- No tariffs, market costs or ROI yet.

## Files
- `engine.py`: independent calculation engine, timestamp checks, hourly equal split, average CHP.
- `legacy.py`: import saved legacy result with battery parameters.
- `app.py`: Streamlit prototype with annual/period KPIs, monthly chart, 7-day charts, CSV export.
- `test_engine.py`: seven independent unit tests, all passed in the development environment.
- `audit/workbook_inventory.csv`: 142 worksheet records across 23 workbooks including separately supplied PVsyst summary; dimensions, formula tags and cached error counts (not a fresh Excel recalculation).
- `audit/defined_names.csv`: 1,129 defined-name records.
- `audit/formula_examples.csv`: 722 first formula examples per column within first 50 rows of non-result workbooks; not a full formula-by-formula transcription. Shared-formula followers may be omitted.
- `audit/vba/`: extracted source text (UTF-8) and PROJECT metadata, both macro-enabled files. Extracted using Compound File Binary/MS-OVBA decompression, no execution; no independent oletools verification in this environment. Keep proprietary source internal.
- `audit/validation_results.csv`: 12 saved-workbook regression comparisons (11 cases + CHP template), 17,520 intervals each, max absolute deviation across buy/sell/charge/discharge/SOC. PASS tolerance 1e-6 kWh. Cached blank cells treated as zero in regression extraction; no validation of tariff outputs or profile production.
- `MIGRATION_NOTES.md`: mapping, open items and reference sources.

Do not upload customer data or company VBA to a public Git repository or public application host. Keep data and code separate, use a company-approved private repository and approved local/intranet deployment.
