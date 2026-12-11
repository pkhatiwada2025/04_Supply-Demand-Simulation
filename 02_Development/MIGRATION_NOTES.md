# Migration backlog and engineering specification — 0.1

## Architecture (confirmed)
Header 試算リスト row 7 selects v2.02 xlsx, row 9 master xlsm. Scenario columns A:BB, result fields BD:BT and additional blocks. Master reference calculation writes OutBox需要データ, OutBox発電データ, OutBoxJEPXデータ to 参照データ C/D/E15:17534. VBA recalculates 参照データ → 月次ベース展開 → 参照データ, copies named ranges to 試算メイン and tariff sheets, recalculates regional assumptions, main, tariff, summary, then SaveCopyAs and saves source workbooks. Master update loops over model headers. Master JEPX VBA hard-codes spot_2021 and destination InData (E87602); fuel adjustment VBA copies 燃料費調整単価 D6:... to In最新. Replace fixed positions with schema-driven imports.

## Function migration matrix
| Legacy function | Python destination | Status |
|---|---|---|
| Header scenario execution, list update | scenario service / catalog / batch runner | design |
| 48-column demand flattening | demand adapter; date and unit checks | next |
| Reference profile selection and annual scaling | profile service | next |
| Monthly expansion including meter reading | period-aware profile service | next |
| NEDO smoothing/temperature correction | solar adapter with legacy compatibility and energy-preserving mode | next |
| v2.02 and v1.3 physical flow | engine.py | tested |
| Existing result input | legacy.py | CASE4 tested |
| CHP annual average | engine.py | tested |
| CHP seasonal/maintenance/continuous/dispersed modes | CHP scheduler | next |
| Monthly aggregation / time series / CSV | app.py | source prepared; UI runtime untested |
| PV/CHP direct allocation | engine.py | implemented, dedicated legacy attribution comparison pending |
| JEPX, bilateral procurement and fuel adjustment | price adapters and cache | design |
| Three-tier/time-of-use/contract demand/wheeling/tax | tariff service | pending detailed parity |
| Scenario comparisons, economics and reports | reporting service | future |

## Input and reference specs
- Demand: customer/date/48 values (kWh per interval). Legacy 365-day Jan–Dec order; leap day omitted. New raw data should retain actual dates and period, with an explicit 365-day compatibility mode and native leap-year mode.
- PV: measured or PVsyst AC energy series (hourly or half-hourly). Hourly energy equal split preserves totals but estimates intra-hour shape; document timestamp labeling. Monthly/annual targets combined with NEDO shape require normalization. Do not apply PV losses twice to PVsyst AC output.
- NEDO METPV-20 sample has one station header then 365 daily rows, metadata A:E, hourly columns F:AC. Existing conversion uses neighboring hour weights: 1st half H*(2*prev+next)/(3*(prev+next)), 2nd H*(prev+2*next)/(3*(prev+next)); IFERROR→0, first/last hourly slots are hardcoded zero in template, intermediate half-hour values rounded to 0.1. Need explicit guard for nonzero edge hours and isolated peaks. Temperature factor 1 + (-0.35)*(monthly air temperature+18.4-25)/100 with coefficient and temperature rise editable. Validate on raw files before releasing automated conversion; do not interpret raw profile values as real kWh until normalized/calibrated.
- MONSOLA-20 monthly average temperature: manual PDF extraction currently. Automate table parsing only with schema/value checks, station/mesh provenance.
- CHP: rated kW, annual equivalent hours, mode, seasonal kWh, maintenance settings and intervals, monthly stop pattern and seed. v1.2 contains annual average mode and operation/stop mode; maintenance-only vs maintenance + monthly stops; continuous vs distributed. Current cached default 40 kW, 7200 h, 288000 kWh, 3 maintenance periods, maintenance-only 1560 h. Preserve actual selected mode, test 0–12 maintenance events, crossing month/year boundaries, leap years, rounding and infeasible targets. Do not silently reinterpret 0 maintenance as 7200 hours: legacy mode semantics must be verified.
- Battery: capacity basis, PCS kW, SOC min/max/initial, eta charge/discharge. Report initial/end stored energy and losses. No grid charging in first release.
- Market: delivery date, slot 1–48, system and nine area prices JPY/kWh; explicit period independent of demand or weather year. Missing prices not zero. Master old historic price/fee data must not be assumed current. Bilateral prices from approved internal data only.
- Tariffs: utility, voltage, menu ID, effective dates, basic charge, tiers/time bands, fuel adjustment, renewable levy, tax, contract power/power factor, sale price; retain historical version for reproducibility.

## Reference acquisition strategy (checked 2026-12-04)
NEDO official portal https://www.nedo.go.jp/seika_hyoka/ZZFF_100041.html (current link to viewer, METPV/MONSOLA); https://www.nedo.go.jp/qinf/copyright.html (general rights: contact NEDO before commercial-purpose reproduction of protected works; downloaded data also subject to terms). No documented stable public API established; use operator-downloaded files and automatic parsing first; confirm terms and permission before unattended/bulk acquisition or redistribution. Avoid assuming archived viewer URL remains valid.
JEPX https://www.jepx.jp/electricpower/market-data/spot/ and https://www.jepx.jp/disclaimer/ — 30-minute data and fiscal-year download controls, attribution required; stable machine endpoint not verified; approved low-rate on-demand download with manual fallback after terms check. Validate encoding/header schema, date/slot, duplicates, gaps, historical revisions and area mapping.
JMA https://www.data.jma.go.jp/risk/obsdl/ — CSV and quality flags; official warning against excessive automated access; manual download/cache or approved bulk source. Not an automatic replacement for MONSOLA climate normals.
NASA POWER https://power.larc.nasa.gov/docs/services/api/temporal/hourly/ — free API candidate, UTC vs local solar time matters; not interchangeable with METPV average-year model; validate bias and PV transposition before use.
Tariff/fuel adjustment: official utility rate schedules (PDF/HTML/CSV varies), reviewed updates by tariff owner; no universal feed assumed. Contract data private. Never scrape customer portals without authorization.
Cache design: raw immutable files under data/raw/provider/version, normalized data under data/processed; metadata source URL, retrieved UTC, coverage, station/mesh/area, unit, orientation, SHA256, parser version, approval/revision. Use SQLite catalog and Parquet/CSV; retain prior versions and scenario references. No live retrieval implemented in prototype.

## Validation gates
1. Regression against saved 12 workbooks, 5 interval outputs, tolerance 1e-6 kWh (done). Record input hashes, source file, engine version and residuals. Compare aggregates, peak, direct attribution and actual dates separately.
2. Re-run Excel baseline independently with unchanged inputs, compare profile generation and monthly/annual totals. Existing cached results are not independent physics verification.
3. Unit tests: zero PV/battery, full/empty SOC, efficiency asymmetry, no charge/discharge simultaneously, conservation incl. loss and SOC change, invalid/missing data. Add leap-year and dispatch tests.
4. CHP tests: 40kW x 7200h, exact slot budget, maintenance nonoverlap, months 1–12, event crossing, seed repeatability and mode-specific expected hours.
5. Tariff tests: compare each monthly fee line, 0.03 JPY/kWh legacy market adjustment interpretation, tax/rounding, JEPX period and area, contract power/power factor. Cached #N/A in unused tariff lookup paths may be expected when no menu; distinguish disabled from broken.
6. UAT: EPC engineer reproduces Makubetsu and Takinoue from raw inputs; verify elapsed user time, exported results, failure messages and data provenance before production.

## Proposed milestones
P0: run local prototype, demonstrate import, review capacity basis and metrics. P1: demand adapters, direct PVsyst time series, NEDO conversion and annual/monthly scaling. P2: CHP scheduler and batch scenario comparison; match all upstream profiles. P3: approved reference cache and tariffs. P4: internal deployment, auth, backups, reports, operational acceptance. Existing approved computer can host prototype at zero additional software license cost; hosting/network/security/support costs depend on company arrangements. Streamlit is open source Apache 2.0; do not use public hosting for private customer data.

## Known unresolved issues
- Raw customer demand folder is empty, but saved profiles and master demand data are sufficient to build/test. Need representative original utility demand export to certify import mapping.
- Separately supplied Makubetsu PVsyst workbook is a monthly/annual summary, not an hourly export. Excel sum 107.27 MWh, PDF annual 107.29 MWh (20 kWh difference, likely rounding of displayed monthly values). Existing CASE4 uses 107.27 MWh. Need original hourly E_Grid export to validate direct import and confirm chosen generation target.
- Formula inventory is broad but not a full dependency graph or audited tariff migration. VBA source read-only extraction not checked against compiled p-code; no macros executed. Earlier requirements specification battery status obsolete; keep historical file unchanged.
- No new production approval implied. The existing corrected outputs should be preserved as regression fixtures.


## V0.3.2 overlay
Use the exact repository-relative paths in the overlay manifest. No new source layout migration, no source deletions required. Backup before applying and keep `.git` and `.venv`. Repository hygiene is separate: untrack restricted audit/VBA, personal/reference and unapproved weather files only after local backup; previous history may still expose material.
