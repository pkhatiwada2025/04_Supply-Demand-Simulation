## Revised milestone sequence after V0.3 integration

| Milestone | Scope | Status |
|---|---|---|
| V0.3a.1 | Basic and GUI baseline | Preserved in Git after user tags |
| V0.3 | Consolidated internal review | Implemented and numerically tested; Windows/browser and approval gates pending |
| V0.4 | Input accuracy and robustness | Historical demand references, measured leap/fiscal-year policy, compare Method A/B, PVsyst-specific formats and independent interval verification |
| V0.5 | CHP scheduling and real operating policies | Rated output, maintenance and monthly shutdowns; peak/export constraints only after engineering review |
| V0.6 | Site-specific PV estimation | Coordinates, orientation, equipment and validated hourly temperature model; authorized weather retrieval |
| V0.7 | Reporting and scenario management | Exact legacy Excel report export, approved PDF format, scenario save/compare; improve existing PDF |
| V0.8 | Economics | JEPX, tariffs, cost, profitability, price-based dispatch only if approved |
| V0.9 | Internal deployment | Access controls, reviewer feedback, authorized hosting and reproducible dependency lock |
| V1.0 | Formal release | Independent engineering validation and approval |

Current priority is user feedback, code understanding and engineering validation, not adding more features. V0.3 advances regional/independent imports, raw demand and candidate METPV preprocessing, interactive graphs and initial PDF. Do not mark these as engineering-approved until the outstanding checks pass. NEDO data redistribution is not confirmed, so default user package excludes candidate profiles.

# V0.3 — current status and instructions (2026-12-10)

**Current operational reference:** [V0.3_MIGRATION_GUIDE.md](V0.3_MIGRATION_GUIDE.md), [V0.3_REQUIREMENTS_AND_DECISIONS.md](V0.3_REQUIREMENTS_AND_DECISIONS.md), [V0.3_ARCHITECTURE.md](V0.3_ARCHITECTURE.md) and [test record](../04_Verification/V0.3_TEST_RESULTS.md). Historical sections below are retained for traceability; old root-level commands and planned dates are superseded by this V0.3 update.

# Supply–Demand Simulation — Development Roadmap

**Smart Solar / EPC Engineering**  
**Document revision:** 1.1 | **Prepared:** 2026-12-08 | **Status:** Proposed, living document  
**Repository:** `04_Supply-Demand-Simulation` | **Current application:** V0.2 (working prototype, under review)  
**Next target:** V0.3a — Basic preliminary simulation (Friday 2026-12-11 demo target); V0.3b — Regional preliminary simulation

> **Current focus:** Preserve V0.2, understand and verify the existing physical calculation engine, then deliver the smallest useful annual-input simulation (V0.3a). Add regional weather and reference demand profiles in V0.3b; do not make them a prerequisite for Friday. Do not implement all future input methods at once. This is a roadmap, not approval of the proposed engineering assumptions or a release of new application code.

## 1. Purpose and development principles

Develop a flexible, reliable, Japanese-first engineering application to evaluate electricity demand, PV, CHP, battery storage and grid transactions with whatever information is available at each project stage. A user with annual values alone should be able to make a preliminary assessment; a user with detailed profiles should be able to make a more representative engineering assessment using the same engine.

- Calculation correctness first; develop the minimum usable GUI alongside each feature. Do not wait for a perfect dashboard or finish every calculation before exposing a small working feature.
- One physical engine, independent input adapters, explicit reporting and a separate financial module. Do not duplicate dispatch equations for different input combinations.
- Preserve Excel compatibility and regression cases; the original specification V1.0 remains a historical reference. Its CHP maintenance, monthly targets, annual hours, validation and graph requirements are not to be lost.
- Clearly distinguish measured, imported, estimated and synthetic inputs. Numerical conservation and test success do not demonstrate real-world predictive accuracy.
- Use Japanese【English】 labels, visible units, sensible defaults and progressive disclosure of advanced settings. No silent fallback, loss deductions or assumptions.
- Each milestone has a demonstrable result, acceptance tests and an internal review gate. A reviewer may test an earlier version while the next is developed. No production/customer use before appropriate approval.
- Keep this file in Git; revise priorities, record decisions and append new ideas in §12. Do not put confidential customer data, credentials or unapproved external datasets in GitHub.

## 2. Current baseline and open decisions

| Component | Baseline at V0.2 | Remaining action |
|---|---|---|
| Environment | Windows, Python 3.13, Streamlit, Git, VS Code, three PCs | Keep setup/development guides current |
| Physical engine | `engine.py`, 30-minute AC energy balance, battery SOC, independent charge/discharge efficiency, PCS limits, direct PV/CHP allocation | Understand and verify independently |
| Input | Synthetic demo, normalized combined CSV/XLSX, saved legacy Excel result; flat CHP approximation | Independent source selection, annual input generators |
| UI and reporting | Smart Solar theme; bilingual interface, five Excel-style graphs plus SOC graph, monthly/interval CSV | Usability review; incremental refinement |
| Previous tests | V0.2 update guide records 7 engine + 6 reporting tests and annual Excel totals matching at displayed precision | Repeat locally, compare all applicable intervals, document discrepancies |
| Financial analysis | Saved legacy workbook values only, not newly calculated | Separate later milestone |

The current local branch, commit and test results must be checked before starting. The V0.2 update package was inspected for this roadmap; the user's current Git working tree has not been accessed. Do not assume that the baseline has already been tagged or merged.

| ID | Pending decision | Suggested starting approach (not approved) |
|---|---|---|
| D-01 | System capacity, capacity correction and effective capacity definitions | Confirm with Mori-san and equipment datasheets; avoid applying DOD twice |
| D-02 | Initial SOC policy | Default to minimum SOC for quick estimates after confirmation; retain advanced manual setting for compatibility; later evaluate cyclic initialization |
| D-03 | Annual-demand reference pattern | Start with flat + one clearly labeled daytime/weekday example; confirm which facility patterns EPC needs |
| D-04 | Annual PV/CHP reference profiles | Daylight-only illustrative PV pattern; flat CHP as an explicit approximation or scheduled profile in later milestone |
| D-05 | Grid charging, export and CHP control | Preserve V0.2 self-consumption dispatch unless requirements change; distinguish source attribution from operational control |
| D-06 | Data licensing, hosting and review access | Company-authorized local files and restricted hosting; confirm permissions before integration |
| D-07 | Regional reference profiles | Pilot Kanto and one contrasting region; confirm station, reference installation, temperature model, permitted redistribution |
| D-08 | Demand profile library | Use approved, anonymized gross-demand projects; group by facility type; validate profiles on held-out projects |
| D-09 | Legacy report export | Inspect template fidelity on copies; choose Excel automation or report-only template after validation |

## 3. System architecture and data flow

```mermaid
flowchart TD
    D[Demand source: annual, raw, normalized] --> A[Demand adapter]
    P[PV source: annual, PVsyst, NEDO, measured] --> B[PV adapter]
    C[CHP source: none, annual, schedule, profile] --> E[CHP adapter]
    A --> N[Common 30-minute normalization and validation]
    B --> N
    E --> N
    N --> R{Inputs valid?}
    R -->|No| F[Explain errors and correct input]
    F --> N
    R -->|Yes| S[Common physical simulation engine]
    G[Battery, PCS, SOC and allocation settings] --> S
    S --> V[Energy balance and operating limit checks]
    V --> K[KPIs, charts and detailed results]
    K --> X[CSV, Excel, PDF and saved scenarios]
    K --> M[Future financial engine]
    J[JEPX, contracts and tariff assumptions] --> M
    M --> X
```

**Reading order for current code:** `engine.py` → `test_engine.py` → `legacy.py` → `reporting.py` / `test_reporting.py` → `app.py` → `ui.py` / `labels.py`. Add modules only when needed (e.g., profile generators, normalization, project state, PV estimation, finance). Proposed file names and milestones may evolve; no immediate directory restructuring is required.

### 3.1 Common data contract

| Field | Meaning | Rule |
|---|---|---|
| `timestamp` | Local JST interval start | Ordered, unique, contiguous 30-minute intervals |
| `demand_kwh` | Total facility demand | Nonnegative, finite; not simply net grid import when on-site generation exists |
| `pv_kwh` | AC-side PV energy | Nonnegative, finite; correct measurement boundary |
| `chp_kwh` | AC-side CHP electrical energy | Nonnegative, finite; zero only when no CHP is selected |

Use kWh per 30 minutes internally. For plots of average power, multiply interval energy by 2 to obtain kW; SOC energy stays in kWh. For hourly interval energy, split into two equal halves initially and label as an approximation; convert hourly average kW to hourly kWh before splitting. Verify source units, time zone, timestamp start/end convention, missing/duplicate rows, 24:00 notation, simulation year, holidays/weekday alignment and leap days. A non-leap full year has 17,520 intervals; a leap year has 17,568. V0.3 starts with an explicit non-leap reference calendar (2026 proposed). Preserve energy totals when converting, never silently fill missing data with zero or combine different calendars. Legacy canonical 2018 dates are a comparison calendar, not actual observation dates. Record sources, periods, conversion methods, profile version, assumptions and validation warnings.

### 3.2 Input quality and combinations

Input sources are selected independently; no need to build a separate engine or a separate UI for every combination.

| Input | Quick estimate (V0.3) | Profile-based (V0.4–0.5) | Weather-based / future (V0.6+) |
|---|---|---|---|
| Demand | Annual kWh + synthetic or project-derived shape | Normalized 30-min; raw utility data; hourly approximation | Monthly totals, approved facility template library |
| PV | None or annual kWh + synthetic or regional NEDO shape | PVsyst hourly/30-min; normalized or measured generation | Site-specific NEDO-derived shape or modeled annual yield from site/capacity |
| CHP | None or annual kWh + explicit flat approximation | Imported profile; rated kW, hours, scheduled maintenance, monthly targets | Multiple units, heat-led control later |
| Site | Optional project/site description; region required for regional profile | Optional location metadata | GPS/site selection, tilt, azimuth, capacity, climate assumptions |
| Financial | Off | Off | Optional JEPX/tariff module after physical validation |

Examples: raw demand + annual PV + no CHP; annual demand + PVsyst hourly + CHP profile; normalized demand + NEDO PV + scheduled CHP. Every supported combination passes through the same normalizer and engine. Show the source and limitations **per input**, not an unsupported overall accuracy percentage. A weather-based PV estimate is not automatically more accurate than PVsyst or measured data; actual data also has period and metering limitations.

## 4. Development workflow for every milestone

```mermaid
flowchart TD
    A[Select one milestone and acceptance criteria] --> B[Define equations, assumptions and input contract]
    B --> C[Manual example and automated tests]
    C --> D[Implement smallest calculation feature]
    D --> E{Tests and regressions pass?}
    E -->|No| B
    E -->|Yes| F[Integrate minimal bilingual UI]
    F --> G[Check realistic workflow and result presentation]
    G --> H{Internal review gate met?}
    H -->|No| D
    H -->|Yes| I[Document, tag and publish approved review build]
    I --> J[Collect feedback and update roadmap]
    J --> A
```

Keep work small: one feature branch or short task at a time, one clearly defined output, a small test and a brief demonstration. Each milestone may be split into smaller work sessions. Treat dates as review targets, not promises; restrict scope rather than bypass verification.

## 5. Milestones and version sequence

Application versions below are proposed review milestones, not promises of dates or completed functionality. Revision 1.1 supersedes the V0.3a/b labels in revision 1.0: V0.3a now includes baseline verification, basic annual generators and a usable GUI; V0.3b adds regional reference data. V0.3 is the combined preliminary review milestone. Friday 2026-12-11 is a demo target, not a validated engineering release deadline.

```mermaid
flowchart TD
    A[V0.2 - UI baseline] --> B[V0.3a - Verify engine and basic annual-input GUI]
    B --> C[V0.3b - Regional PV and reference demand]
    C --> D[V0.3 - Preliminary review release]
    D --> E[V0.4 - Independent profile imports]
    E --> F[V0.5 - Raw demand and scheduled CHP]
    F --> G[V0.6 - Site-specific NEDO shape and yield]
    G --> H[V0.7 - Reports and scenario comparison]
    H --> I[V0.8 - Financial and JEPX analysis]
    I --> J[V0.9 - Internal pilot and deployment]
    J --> K[V1.0 - Approved standard application]
```

| Version | Objective | Demonstrable user outcome | Status |
|---|---|---|---|
| V0.1 | Excel-to-Python migration | Basic physical simulation | Historical prototype |
| V0.2 | Corporate GUI and Excel-style reporting | Existing profiles and sample dashboard | Implemented; under review |
| V0.3a | Basic preliminary simulation | Annual totals, synthetic distributions, battery settings and usable GUI | Friday demo target |
| V0.3b | Regional preliminary simulation | Annual totals with regional NEDO and approved demand templates | Next; optional Friday stretch |
| V0.3 | Combined preliminary review milestone | Both preliminary methods validated for stated assumptions | Planned |
| V0.4 | Independent profile imports | Mix annual values with normalized or PVsyst profiles | Planned |
| V0.5 | Real demand and CHP schedules | Import utility files and generate maintenance-aware CHP | Planned |
| V0.6 | NEDO-based preliminary PV | Estimate site-dependent generation without PVsyst | Planned |
| V0.7 | Reporting and scenario workflow | Download report with graphs and compare equipment cases | Planned |
| V0.8 | Financial layer | Estimate energy costs and business economics with tariffs/JEPX | Planned |
| V0.9 | Controlled internal pilot | Browser access and documented feedback | Planned |
| V1.0 | Approved engineering application | Validated and documented internal standard | Planned |

### V0.3a — Basic preliminary simulation

#### A1. Verify the existing engine (first activity)

**Objective:** understand what the program actually calculates before adding inputs. No major GUI rewrite.

- [ ] Check local branch and status; preserve V0.2 in an annotated Git tag after committing intended files and running tests.
- [ ] Understand `Battery`, `simulate`, `check_timestamps`, `flat_chp`; document AC/DC boundaries, sequence of calculation, initial/final SOC, allocation and units.
- [ ] Hand-calculate short examples: no PV/CHP, no battery, generation surplus, demand deficit, SOC limits, PCS clipping, charging/discharging losses, both CHP allocation priorities and proportional allocation.
- [ ] Repeat baseline tests; verify default synthetic results and two existing Excel workbooks with identical input profiles, battery conditions, allocation and initial SOC.
- [ ] Compare all applicable 30-minute outputs (demand, PV, CHP, purchase, sale, charge, discharge, stored energy, direct attribution where available), and monthly/annual aggregates. Record max/mean absolute difference, mismatch count and first mismatch. Investigate differences rather than silently adjusting formulas to match Excel; verify Excel saved formulas/values and measurement conventions.
- [ ] Confirm or record provisional decisions D-01 and D-02. Preserve original Excel-comparison mode when the new quick mode uses different battery definitions.

**Acceptance:** documented hand calculations match; original tests pass; interval regression evidence is saved with tolerances and explanations; energy conservation, SOC and PCS limits verified. Any unresolved material discrepancy blocks an engineering-reviewed release. Suggested initial absolute test tolerance for full-precision per-interval energy is 1e-6 kWh, subject to source precision and engineering agreement; do not silently round data. No requirement for perfect real-world forecasting here.

**Review output:** one short calculation note + test results + V0.2 baseline. A1 is an internal checkpoint within V0.3a.

#### A2. Generate annual-input profiles

**Objective:** use real user-entered annual totals instead of fixed demo totals, while preserving the physical engine.

- [ ] Create separate annual-to-30-minute generators for demand, PV and CHP (see §6).
- [ ] Provide explicit no-PV/no-CHP and no-battery cases; zero annual energy valid, negatives/missing required values rejected.
- [ ] Use a non-leap reference calendar initially, reproducible templates, documented assumptions and previews.
- [ ] Verify generated interval counts, annual energy conservation and daylight-only PV shape; do not silently replace missing data or impossible CHP rated-power constraints.
- [ ] Add regression tests for mixed zero values, template scaling, invalid inputs, deterministic repeat runs and no-battery comparison.

**Acceptance:** any valid annual target is preserved to agreed numerical precision; generated profiles are inspectable and no invalid profiles reach engine. If reference shape weights sum to zero, reject a positive energy target. Flat CHP is labeled as an approximation and must not exceed rated power if supplied.

#### A3. Integrate basic GUI and review build

**Objective:** a colleague can conduct a preliminary study without Excel or PVsyst.

- [ ] Add annual demand, PV and CHP fields (kWh/year), source template selection and battery controls to a single quick-input page. Keep existing demo/import options available separately.
- [ ] Show effective/usable capacity, DOD and round-trip efficiency separately; retain the validated V0.2 SOC-basis input until the new capacity definition is confirmed. If new definitions are added, show which mode is active.
- [ ] Provide an explicit `計算実行【Run simulation】` action, input validation, and a reset-to-example action. Mark results stale if settings are edited; retain the last run snapshot and do not mix it with edited settings.
- [ ] Reuse V0.2 result cards, charts, tables and CSV; show input totals, source labels, approximation notice, run ID/version and assumptions. Basic no-battery baseline comparison is useful if simple; otherwise defer to V0.7.
- [ ] Ask one EPC reviewer to complete the workflow with sample data without coaching. Record feedback and fix blocking usability problems.

**Acceptance:** user can enter annual totals and run; known calculations remain unchanged for equivalent input; changing battery settings updates results only after rerun; zero/invalid input handled clearly; annual and monthly totals reconcile; chart units and CSV checked; no financial claims; all screens readable on actual office PC. Publish as *社内レビュー版・概算試算用*, not a final design result.

### V0.3b — Regional preliminary simulation

**Objective:** improve the timing of generation and demand while retaining user-entered annual AC energy totals and the same engine. Independent of live network access.

- [ ] Pilot one Kanto station and one contrasting station (Tohoku or Hokkaido); verify METPV-20 station, reference-year type, available meteorological fields, timestamp convention, units, licensing and redistribution permission. Do not require all regions for the pilot.
- [ ] Preserve original authorized weather data separately from processed profiles. Use documented reference tilt/azimuth, irradiance transposition where needed, module/cell temperature model and temperature coefficient; avoid applying tilt correction twice if plane-of-array radiation is already supplied. Use a reference PV model with nonnegative outputs and zero night output; document model limitations (snow, shading, clipping, etc.).
- [ ] Convert hourly energy to two equal half-hour amounts as a first approximation. Normalize nonnegative generation weights to sum to 1.0 for the reference year. Scale to entered annual AC kWh; do not subtract temperature or system losses again from that annual target. Test annual conservation, hourly split conservation and seasonal/daylight shape.
- [ ] Use approximately five authorized past project gross-demand profiles as a pilot, not a representative nationwide dataset. Inspect units, outages, net imports, calendar, weekday/holiday patterns and missing values. Group by facility type when possible; normalize each annual shape separately before equal-weight averaging (or use documented weights), align weekday/season patterns, retain individual templates and version/provenance. Avoid averaging away peaks and variance; compare averaged vs. individual templates and test held-out projects. No raw customer data in GitHub; assess anonymization/aggregation and permission before distributing derived profiles.
- [ ] Allow separate selection of PV region and demand profile type. Annual CHP remains explicitly flat; add actual/scheduled profiles in later increments. A regional PV template does not require regional demand data: allow synthetic demand or authorized example-derived demand independently.
- [ ] Display per-source method, region/station, reference assumptions, profile version and warnings. If a template is missing or unavailable, block the chosen method and offer an explicit alternative; do not silently substitute synthetic data.
- [ ] Test two regions with identical annual inputs, confirm both annual totals and differences in monthly/daily profiles; verify that same normalized data gives unchanged engine results. Compare with representative PVsyst or measured cases before claiming improved predictive accuracy. Test at least one held-out demand case against estimated supply metrics.

**Acceptance:** pilot can be run offline from versioned authorized profiles; target energy conserved; provenance and limitations visible; no material regression; user can distinguish assumed vs. weather-informed input. National coverage is later expansion, not a pilot gate. If data are not ready, show method as under development.

**V0.3 review milestone:** both A and B workflows meet their gates, with existing combined/legacy import preserved. Friday can demonstrate A alone, or B pilot if verified. Do not label incomplete testing as engineering approval.

### V0.4 — Independent profile imports

**Objective:** support annual values mixed with imported profiles without requiring a combined input workbook.

- [ ] V0.4a: independent normalized CSV/XLSX import for each source; preview mapping and units; keep combined input/legacy path as compatibility options.
- [ ] V0.4b: PVsyst hourly AC generation import; inspect actual example export formats and headers, timestamp/units and generation boundary before finalizing parser. Preserve hourly energy when splitting into 30 minutes. Also support actual 30-minute PV/CHP profiles.
- [ ] Align datasets on an explicitly chosen study calendar; confirm how different-year profiles, weekday patterns and leap day should be handled; reject ambiguous timestamps rather than guessing.
- [ ] Display per-source status and source labels. Test annual PV + imported demand, imported PV + annual CHP, no CHP and all normalized inputs.

**Acceptance:** original combined import produces identical output when imported separately with identical data/settings; mixed input passes; hourly conversion preserves energy; incomplete or misaligned data generates actionable errors; review on at least one actual anonymized PVsyst export and one normalized demand file.

### V0.5 — Raw demand and scheduled CHP

**Objective:** reduce data preparation effort and migrate the earlier Excel CHP generator.

- [ ] V0.5a: map raw demand CSV/XLSX formats, date/time columns and units; distinguish facility demand from net purchased electricity; preview/approve transformations; downloadable normalized input.
- [ ] V0.5b: migrate CHP rated output, target annual operation hours/generation, monthly allocation, maintenance shutdowns and seasonal profile; preserve the earlier Excel functionality, including 40 kW × 7,200 h = 288,000 kWh reference case.
- [ ] Resolve conflicts between maintenance, monthly targets and rated output; explain infeasibility and report actual versus requested values. Avoid silently moving maintenance across months; test 10/11/12 shutdown cases and month boundaries.
- [ ] Later: monthly demand scaling or facility reference pattern library if feedback justifies it.

**Acceptance:** supported raw formats normalize correctly with reproducible totals; CHP on/off profile respects target hours, rated output, shutdowns, monthly/annual checks and leap-year rules; compare with original CHP generator; manual review with sample profiles. Release independently once stable.

### V0.6 — NEDO integration in two increments

**Objective:** extend the V0.3b fixed regional library to site-specific weather inputs and selectable installation conditions, distinguishing annual-yield scaling from absolute site-yield estimation.

- [ ] V0.6a: extend the regional pilot with a downloaded METPV-20 hourly reference dataset; select site/station, data type/reference year, orientation/tilt as supported. Derive daylight PV shape and scale to a user-entered annual (or monthly) generation target. Temperature correction can affect the shape if used; do not reduce an already specified annual target twice.
- [ ] V0.6b: estimate absolute AC generation from PV DC capacity (kWp), inverter AC rating (kW), GPS/selected station, tilt, azimuth, irradiance, module temperature model and temperature coefficient, documented system losses and clipping. Consider `pvlib` after reviewing its model/inputs; no duplicate loss assumptions. Use either supplied plane-of-array radiation or a validated transposition method, not both.
- [ ] Confirm what temperature/weather fields are available in downloaded data and units; handle unavailable fields with explicit documented alternatives or block the model. Map/site link is convenience only; confirm resolved coordinates and station. Check azimuth convention, timezone and typical-weather calendar; record data version and provenance. Use manual downloads before investigating authorized automatic retrieval/caching.
- [ ] Compare annual yield and monthly/day profiles against representative PVsyst cases; quantify differences with agreed acceptance criteria; test seasonal behavior, zero/night generation, capacity, clipping and temperature response. Never imply equivalence to a site-specific bankable PVsyst report.

**Acceptance:** V0.6a preserves the entered annual target and uses weather-informed timing; V0.6b independently estimates annual yield and passes engineering review. Both produce validated 30-minute data. The UI explains each approach separately and labels modeled results.

References (public sources, checked 2026-12-08): [NEDO solar radiation database (MONSOLA-20 and METPV-20)](https://www.nedo.go.jp/seika_hyoka/ZZFF_100041.html); [METPV-20 viewer](https://domessolar.infop.nedo.go.jp/appww/metpv.html); [location search](https://domessolar.infop.nedo.go.jp/appww/metpv_map.html). MONSOLA-20 monthly values alone do not provide a 30-minute generation profile. Check data access/licensing before automating downloads or redistributing data.

### V0.7 — Reporting, saved scenarios and comparison

**Objective:** easily review, reproduce and communicate results.

- [ ] V0.7a: downloadable PDF with Smart Solar logo, project information, input settings/sources, annual/monthly KPIs, five Excel-style graphs plus SOC, limitations and validation; Excel workbook with inputs, monthly totals, detailed intervals; retain CSV. Early basic report export may be pulled forward if users need it. Provide browser print-to-PDF as a convenience only; build a dedicated report from a frozen result snapshot for reproducible charts, pagination and Japanese fonts. Add a separate legacy Excel export using a clean template copy and mapped input/result cells. Prefer an isolated report-only workbook or verified native Excel automation for fidelity where installed and authorized; never overwrite originals or rerun legacy macros silently. Test recalculation, charts, formulas, print layout and financial fields. openpyxl may lose unsupported shapes and cannot calculate formulas; do not assume a round-trip is lossless. Native Excel automation is a Windows/local option, not the default for a multiuser server.
- [ ] V0.7b: save/load scenario settings and profiles or authorized references with version and validation metadata; ensure results can be regenerated, protect customer data. Compare no-battery case, PV capacity, BESS capacity, PCS rating and SOC range using consistent demand and assumptions.
- [ ] Add stable color mapping, clear KPI definitions/denominators and optional energy flow visualization. Do not claim renewable energy ratio or source-specific self-consumption without tracking battery energy origin. Baselines must use identical input periods and generation unless intentionally varied.

**Acceptance:** report and dashboard totals match the same frozen run; charts readable in exported report; saved scenario round-trip reproduces inputs/results; comparisons use like-for-like conditions. Japanese fonts, units and privacy checked. Financial sections remain explicitly unavailable or separate saved legacy references.

### V0.8 — Financial and JEPX layer

**Objective:** add economic estimates after the physical energy results are reliable. JEPX is the Japan Electric Power Exchange (not JPEX).

- [ ] V0.8a: implement simple user-entered purchase/sale unit prices and clearly defined basic tariff costs; test manual bill examples.
- [ ] V0.8b: import JEPX 30-minute spot price data, select applicable region/area and calendar; join by exact interval, report missing prices, record data year. Compute energy charges/revenue separately from physical dispatch.
- [ ] V0.8c: migrate approved contract/demand charges, power factor adjustments, fuel adjustments, levies, taxes, CHP fuel/heat economics and business profitability as requirements are confirmed. Compare against legacy Excel finance examples with valid saved results. Do not treat spot price as a complete retail tariff.
- [ ] Later optional: market-price-driven operation is a new dispatch/control strategy, not merely a tariff calculation; validate separately.

**Acceptance:** simple and detailed calculations reproduce hand examples and valid legacy references; no unsupported tariff assumptions, date mismatches or silent missing values; financial calculation can be toggled off and never modifies physical results unless a future explicit dispatch strategy is chosen.

Reference: [JEPX day-ahead market data](https://www.jepx.jp/en/electricpower/market-data/spot/) and [trading overview](https://www.jepx.jp/electricpower/outline/) (30-minute products; checked 2026-12-08).

### V0.9 — Controlled internal pilot and deployment

**Objective:** let authorized EPC reviewers access a tested build through a browser without installing Python.

- [ ] Review builds from V0.3 onward can be shown locally, distributed through an authorized repo/package, or hosted privately when company IT approves; do not wait for V0.9 to collect feedback. V0.9 formalizes the multi-user pilot.
- [ ] Confirm IT approval, hosting, access control/authentication, confidential data handling, session separation, storage/retention, dependencies and rollback. Use an isolated tagged review build, not the active developer branch.
- [ ] Test multiple sessions, uploads, performance, error messages, user manual and reporting; log feedback, fix blocking defects, document residual limitations.

**Acceptance:** approved access path, reviewer workflow, data protection, reproducible installation, versioned releases, tested rollback and acceptance checklist. No public hosting of company/customer information without authorization.

### V1.0 — Approved standard application

**Objective:** a stable and reviewed internal engineering tool. Complete agreed functional requirements, technical validation and user documentation; establish owner, support and change process. Obtain company/engineering approval for intended use. Archive test evidence, reference scenarios and release notes; publish approved tag. Future optional functionality (multiple CHP, fuel/heat recovery, CO2, advanced dispatch, optimization) remains in backlog unless specifically approved for release.

## 6. V0.3 detailed specification — start here

### 6.1 Minimum inputs and assumptions

| Field (Japanese【English】) | Type | Initial behavior |
|---|---|---|
| 年間需要電力量【Annual demand】 | kWh/year | User entered, nonnegative |
| 需要パターン【Demand profile】 | Select | Flat or illustrative daytime/weekday pattern; V0.3b approved project-derived profiles; show preview |
| 年間PV発電量【Annual PV generation】 | kWh/year | User entered AC energy; 0 = no PV |
| PV発電パターン【PV profile】 | Select | V0.3a daylight-only synthetic shape; V0.3b regional NEDO shape |
| 年間CHP発電量【Annual CHP generation】 | kWh/year | User entered AC electrical energy; 0 = no CHP |
| CHP発電パターン【CHP profile】 | Select | Explicit annual-average flat output initially; optional rated kW check; scheduling later |
| 蓄電池・PCS条件【Battery and PCS】 | kWh, kW, % | Existing validated settings or approved new capacity model; no battery toggle |
| 直接供給配分【Direct supply allocation】 | Select | Preserve existing proportional/PV-first/CHP-first attribution |
| 試算年【Reference year】 | Year | 2026 fixed non-leap calendar initially (not actual observations) |

**Illustrative first review case:** annual demand 500,000 kWh; PV 200,000 kWh; CHP 288,000 kWh; battery system capacity 430 kWh, capacity factor 96%, min/max SOC 10/100%, PCS 100 kW, charge/discharge efficiency 95% each (unapproved battery assumptions; use only after D-01 confirmation or keep original SOC-basis settings). Include a no-battery case. These are test inputs, not calculated results or recommended equipment sizing.

### 6.2 Annual totals to half-hour profiles

Given nonnegative reference weights `w[i]` and annual target `E`, calculate:

`energy_kwh[i] = E * w[i] / sum(w)`

For an explicitly absent source or zero target, generate all zeros. For a positive target require a positive finite weight sum. Demand template may be flat or a simple daytime/weekday weighting. PV weights must be zero at night; a daylight sinusoid is sufficient for the first synthetic case but does not represent weather, seasonality, tilt, clipping or local sunrise/sunset. CHP flat weights represent an average, not an operating schedule. For 288,000 kWh/year and 8,760 h, the flat equivalent power is about 32.88 kW (16.44 kWh per half hour); it is **not** a 40 kW unit operating exactly 7,200 hours. Migrate true on/off scheduling in V0.5. If a user supplies rated power, reject impossible totals and profiles rather than silently clipping/scaling.

Profile generators should not contain battery logic. Preview typical day and monthly totals, and display a warning: `概算試算：推定プロファイルを使用しています。設計確定用ではありません。` Changing battery settings must not change the generated demand/PV/CHP inputs. No numerical accuracy band should be assigned without supporting validation.

### 6.2a Regional reference profile files and method routing

Suggested library layout (not implemented):

```text
data/reference_profiles/
  manifest.csv
  pv/kanto_station_reference_v1.csv
  pv/tohoku_station_reference_v1.csv
  demand/daytime_reference_v1.csv
```

Each normalized CSV contains reference interval start and dimensionless weight; optional month/day/time and diagnostic columns. Manifest records ID, version, source, station, region, source period/reference calendar, units, processing assumptions, validation and permissions. Keep authorized original hourly data outside public Git unless distribution is explicitly permitted; store reproducible preprocessing procedures. No actual source files have been prepared here.

Select region by climate relevance, not geographic midpoint. Candidate regions: Hokkaido, Tohoku, Kanto, Chubu, Hokuriku, Kansai, Chugoku, Shikoku, Kyushu, Okinawa. Reference station examples require verification; start with two. If absolute PV capacity/site details are supplied later, the full model should estimate generation rather than force the annual target unless target-scaling mode is explicitly selected.

### 6.3 Battery capacity model (pending confirmation)

Proposed definitions, following the discussion with Mori-san:

- `effective_capacity = system_capacity * capacity_factor`
- `operating_DOD = SOC_max - SOC_min` (fractions)
- `usable_capacity = effective_capacity * operating_DOD`
- `min_energy = effective_capacity * SOC_min`; `max_energy = effective_capacity * SOC_max`
- Existing engine should receive **effective capacity as the SOC reference**, not usable capacity if SOC limits are also applied. Confirm whether rated/effective manufacturer capacity already contains reserve, and whether capacity factor means accessible capacity, SOH or another correction. Never double-deduct.
- At 430 kWh × 96% = 412.8 kWh effective; 10–100% gives 90% DOD and 371.52 kWh usable. This is an illustrative interpretation, not an approved setting. The handwritten note also mentions 80% DOD; confirm intended bounds.
- Charge and discharge efficiencies are separate from capacity factor. Round-trip efficiency is their product; do not apply it as each one-way efficiency. For AC PCS 100 kW, each 30-minute transfer limit is 50 kWh at that boundary; battery-side limits, if applicable, need separate definitions.
- Initial SOC is still required internally. Hide manual input in normal quick mode only after a policy is documented (propose start at minimum SOC); legacy comparison must retain saved initial SOC. Show applied start/end SOC and inventory change. Later test repeated-profile cyclic initialization and verify convergence or report failure.
- Existing `allocation` changes PV/CHP direct attribution, not total dispatch. Actual CHP priority for operation/curtailment is a future control requirement.

### 6.4 Verification cases and minimum outputs

| Test | Expected behavior |
|---|---|
| No PV, no CHP, no battery | Grid import equals demand; no export |
| PV/CHP with no battery | Direct supply=min(demand,generation); remaining deficit/import or surplus/export |
| All annual targets zero | Zero energy totals; undefined ratios shown as N/A, not division errors |
| Annual target scaling | Sum of generated profile equals annual input; 17,520 valid intervals |
| Battery charge/discharge limit | PCS kW × 0.5 h, SOC boundaries and efficiency obeyed |
| Repeat simulation | Identical data/settings produce identical outputs |
| Changed input without rerun | Existing results clearly stale; no mismatched export |
| Excel legacy regression | Equivalent profiles, conditions and allocation reproduce agreed baseline |

Minimum displayed outputs: annual demand, PV/CHP generation, purchase, sale, direct supply, charge/discharge, loss, final SOC, peak 30-minute average grid import, non-grid supply ratio, validation status; monthly demand-supply mix, average daily charts, ten-day operation/supply mix, SOC chart and CSV. Demand supply mix = PV direct + CHP direct + battery discharge + grid purchase. Distinguish power (kW) and energy (kWh). Annual storage conservation accounts for change in inventory, not just losses.

## 7. GUI development standards and proposed workflow

Keep the Smart Solar corporate theme and logo from V0.2. V0.3 needs only a modest reorganization; do not develop seven empty pages or rebuild the frontend.

```text
+----------------------+----------------------------------------------+
| SMART SOLAR          | Quick estimate / V0.3 review build            |
|                      | Project / input quality / last run status    |
| 01 Input & settings  |----------------------------------------------|
| 02 Results           | Annual demand  [kWh/year] [profile selector]  |
| 03 Export           | Annual PV      [kWh/year] [profile selector]  |
|                      | Annual CHP     [kWh/year] [profile selector]  |
| Advanced / legacy    | Battery and PCS [expand detailed settings]    |
|                      | [Preview inputs] [Run simulation]             |
|                      | Warning: estimated profiles, not design data  |
+----------------------+----------------------------------------------+
```

- **Input page:** one main path with required inputs first; show annual fields, profile type, units, battery toggle and settings; expand advanced parameters on demand. Use brief tooltips and meaningful validation errors, not untranslated stack traces. Show actual normalized input previews before run.
- **Results page:** start with four prominent cards (demand, generation, grid import, grid export), generation breakdown and non-grid coverage; then monthly chart; tabs for average daily, detailed period, battery and validation. Avoid showing all technical tables and charts at once. Show applicable period, settings, sources and version from the last completed run.
- **Export page:** V0.3 retain CSV; later PDF/Excel and saved scenario. Clearly separate saved legacy financial reference from new calculated data. Hide/disable unimplemented finance rather than implying it works.
- **Future navigation:** grow only when needed into Project → Input data → System settings → Review/run → Results → Economics → Reports. Source selectors reveal relevant fields; avoid forcing PVsyst/NEDO inputs when not used.
- **Consistency:** Japanese【English】 for labels, same color for a quantity across plots, readable units on every axis, demand stack reconciles to demand, sensible decimal precision, responsive widths, clearly labeled estimated or measured inputs. Maintain line/legend distinctions beyond color for accessibility.
- **Run state:** preserve edits across pages, store an immutable result snapshot after successful run, mark stale on input change, prevent exporting stale results as current. Show recoverable error if validation fails.
- **Review gate:** one colleague should be able to enter values, understand assumptions, run simulation, locate key results and export data without developer guidance. Gather specific feedback; defer nonblocking visual polish to later increments.

### 7.1 Guided source selection (incremental implementation)

Simulation type is a preset, not a separate calculation engine or a guaranteed accuracy grade. The independent data source selectors determine processing. Permit custom mixed inputs; derive data requirements from the chosen adapters rather than enumerating every permutation.

| Preset | Default PV | Default demand | Default CHP | Release |
|---|---|---|---|---|
| 簡易概算試算【Basic estimate】 | Annual + synthetic | Annual + synthetic | Annual average/none | V0.3a |
| 地域別概算試算【Regional estimate】 | Annual + regional NEDO | Annual + reference or synthetic | Annual average/none | V0.3b |
| 実データ試算【Profile-based】 | PVsyst hourly / 30-min or measured | Normalized/raw actual | Imported/annual/none | V0.4–0.5 |
| 地点別気象試算【Site-specific weather estimate】 | Site NEDO shape with annual target or absolute yield | Any supported demand | Any supported CHP | V0.6 |
| カスタム試算【Custom mixed inputs】 | Any supported | Any supported | Any supported | As adapters become available |
| 既存Excel取込【Legacy import】 | Existing combined Excel | Existing combined Excel | Existing combined Excel | V0.2 baseline |

```mermaid
flowchart TD
    P[Project metadata and simulation preset] --> S[Independent PV / demand / CHP methods]
    S --> C{All selected adapters implemented?}
    C -->|No| H[Show under development and explicit supported alternative]
    H --> S
    C -->|Yes| F[Reveal only required fields and files]
    F --> G[Battery and operating settings]
    G --> V{Input validation and preview pass?}
    V -->|No| F
    V -->|Yes| R[Run common engine]
    R --> K[Results and export frozen run]
```

PV options: none, annual + synthetic/region/site shape, hourly or normalized 30-min AC data, future site capacity/yield estimate. Demand: annual + synthetic or approved template, monthly later, raw/hourly/normalized 30-min. CHP: none, annual average, normalized 30-min, rated output/hours + maintenance schedule. Site: optional metadata in basic/import modes; region required for regional PV; station or confirmed GPS and tilt/azimuth/model inputs for site mode. Keep JEPX area separate from weather region. Project name/ID, location, author, scenario and date appear in report; fields optional unless needed for calculation. A map link is convenience, not a validated coordinate until confirmed.

UI: sequential sections with a clear current step, progress and back/edit controls. Preset suggests source choices; changing a choice updates guidance and marks affected downstream values stale. Show unavailable methods with planned version and a usable alternative; prevent running unsupported combinations. For Friday, one simple input page with ordered sections is enough; do not implement a complex wizard yet. Use bilingual labels, per-source status, explicit Run, input preview, summary first, detailed tabs, and safe export of the last run.

## 8. Standard milestone verification and release checklist

Copy this checklist for each release. Do not mark an item complete without evidence.

- [ ] Requirements and assumptions recorded; reviewer/owner and intended use identified.
- [ ] Hand calculations and automated tests pass; legacy compatibility verified where applicable.
- [ ] Data validation, balance, SOC/PCS constraints and applicable monthly/annual results checked.
- [ ] GUI tested in actual browser on office PC; Japanese/English text, input errors, units and exports checked.
- [ ] Input provenance, approximations, known limitations and version shown in app and release notes.
- [ ] Reviewer feedback captured; blocking issues resolved or release restricted appropriately.
- [ ] `README.md` / guide / roadmap updated; dependencies installed and `pip check` passes.
- [ ] Git diff reviewed; no customer files, `.venv`, secrets or unauthorized data staged.
- [ ] Versioned commit/tag, approved review deployment and rollback path verified; sync other PCs.

Follow `ENVIRONMENT_SETUP.md`, `DEVELOPMENT_GUIDE.md`, and `V0.2_UPDATE_GUIDE.md` for detailed commands. Keep a clean baseline and a small feature branch; e.g. after verifying V0.2, tag `v0.2` if not already present, then branch `feature/v0.3-annual-inputs`. Use actual repository branch/tag names; never overwrite an existing tag or force push. A local demo is acceptable for early reviews. Separate review builds from the actively changing development branch when hosting.

## 9. Progress tracker — immediate work only

| Task ID | Task | Evidence / completion criteria | Status |
|---|---|---|---|
| M03-01 | Preserve V0.2 | Clean commit, baseline tag and test log | Not started / verify |
| M03-02 | Understand `engine.py` | Calculation sequence and manual examples | Next |
| M03-03 | Validate baseline | Both Excel interval comparisons and difference log | Planned |
| M03-04 | Confirm battery model | Decision record for capacity, DOD and initial SOC | Planned |
| M03-05 | Annual demand generator | Annual conservation and pattern tests | Planned |
| M03-06 | Annual PV generator | Daylight weights and annual conservation tests | Planned |
| M03-07 | Annual CHP generator | Flat approximation, capacity and energy tests | Planned |
| M03-08 | Integrate GUI | Independent annual fields, explicit run, result snapshot | Planned |
| M03-09 | Internal review | User completes quick estimate and submits feedback | Planned |
| M03-10 | Release V0.3a | Tests, docs, tag, review build and sync | Planned |
| M03-11 | Pilot regional PV library | Authorized station data, processed weights, provenance and tests | Planned V0.3b |
| M03-12 | Pilot reference demand library | Approved project templates, held-out checks, confidentiality | Planned V0.3b |
| M03-13 | Regional GUI and combined review | Independent source selection, no silent fallback, release evidence | Planned V0.3b |

### 9.1 Friday demonstration plan (2026-12-11)

| Date | Main deliverable | Stop/decision rule |
|---|---|---|
| Wed 12-09 | A1 baseline checks and A2 annual profile generators; use existing engine and tests | If material engine issue remains, resolve it before expanding features |
| Thu 12-10 | A3 annual-input GUI, input preview, results, CSV; manual browser test | Freeze basic demo by end of day if tests pass; regional work only if data and time permit |
| Fri 12-11 | Demonstrate annual-input flow, no-battery vs battery, changed assumptions, graph results and future menu | Show regional method as planned unless validated; do not present a nonworking option as implemented |

Suggested demonstration inputs: 500,000 kWh demand, 200,000 kWh PV, 288,000 kWh CHP (annual average); approved or existing V0.2 battery settings. Run no battery then a battery case with identical generation/demand. Show annual totals, monthly graph, detailed graph and CSV. Label synthetic profiles, capacity assumptions, initial SOC and finance not implemented. If regional profile pilot passes, show one comparison with unchanged annual energy. No promise of finished features by Friday. Record reviewer feedback and next decision.

## 10. Document and repository organization

Store this file in the existing repository root (same folder as `app.py`):

```text
04_Supply-Demand-Simulation/
  DEVELOPMENT_ROADMAP.md       # this living plan
  README.md                    # application overview and current usage
  ENVIRONMENT_SETUP.md         # installation and environment
  DEVELOPMENT_GUIDE.md         # Git, VS Code and routine work
  MIGRATION_NOTES.md           # historical Excel migration
  UI_GUIDE.md                  # implemented UI and chart definitions
  V0.2_UPDATE_GUIDE.md          # historical installation/review guide
  app.py, engine.py, legacy.py # existing code and other modules
```

Retain the original Requirements & Development Specification V1.0 as historical reference. A revised formal specification V2.0 can be approved once the new requirements and key engineering decisions are confirmed; this roadmap is an evolving development plan, not a replacement for that specification. Use `00` project management chat for milestones/decisions, `01` migration chat for legacy research, `02` development chat for logic and implementation, `03` technical support for tools. Track implementation in this repository, not in chat alone.

## 11. Decision log and revision history

| Date | Decision / change | Status / evidence |
|---|---|---|
| 2026-12-07 | Mori-san discussion: consider PV estimates without PVsyst and capacity/DOD definitions | Reported by user; exact handwritten capacity and SOC policy need confirmation |
| 2026-12-08 | User requests quick annual-input simulation as first usable release; flexible mixed inputs and incremental releases | User direction |
| 2026-12-08 | Initial proposal: V0.3a verification, V0.3b profile generation; superseded by revision 1.1 | Historical |
| 2026-12-08 | User proposes regional NEDO data, past-project demand patterns, sequential independent selectors and legacy report export | User idea; staged implementation proposed in revision 1.1 |

| Document revision | Date | Change |
|---|---|---|
| 1.0 | 2026-12-08 | Initial living roadmap; includes milestone gates, flowcharts, V0.3 scope, GUI standards and backlog |
| 1.1 | 2026-12-08 | Move basic annual-input release to V0.3a and regional profile library to V0.3b; guided source presets, legacy Excel export, Friday demonstration plan |

Reference basis: Requirements & Development Specification V1.0 (Excel CHP scope); V0.2 update guide and supplied engine; project discussions on 2026-12-07/08. Previous test claims are historical evidence, not tests rerun for this document. Revision 1.1 is a new copy of the roadmap; no application code or original file modified. No NEDO data or customer demand profiles downloaded or validated for this revision. Exact versions, profile assumptions and acceptance thresholds are proposed unless explicitly agreed. Mermaid diagrams are included for GitHub rendering; plain-text workflow and tables remain usable without diagram rendering.

Additional reference: [openpyxl 3.1 tutorial](https://openpyxl.readthedocs.io/en/3.1/tutorial.html) (unsupported workbook shapes may be lost when saving).

## 12. New ideas and feedback (append here)

Add new ideas at the bottom. Keep them here until evaluated; do not automatically expand the active milestone. Once approved, assign a milestone and update the decision log, requirements and acceptance criteria.

| Idea ID | Date | Idea / user need | Benefit | Proposed milestone | Status / decision |
|---|---|---|---|---|---|
| I-001 | 2026-12-08 | Monthly demand/PV totals and reference facility templates | Better preliminary patterns | V0.5–0.6+ | Backlog |
| I-002 | 2026-12-08 | PV/BESS/PCS sizing scenario comparison | Rapid design alternatives | V0.7 | Proposed |
| I-003 | 2026-12-08 | Multiple CHP units, fuel and heat recovery, CO2 | More complete CHP assessment | After core scope / finance | Backlog |
| I-004 | 2026-12-08 | Export limits, grid charging, peak shaving, market dispatch | Alternative operational controls | Future | Backlog; new dispatch model |
| I-005 | 2026-12-08 | Offline regional NEDO and project-derived demand profiles | Weather-informed and facility-informed quick estimate | V0.3b | Proposed; data permissions and validation pending |
| I-006 | 2026-12-08 | Guided presets, independent selectors, unavailable-method guidance | Clear workflow and mixed input support | V0.3a onward | Proposed |
| I-007 | 2026-12-08 | Export existing Excel report format with graphs | Preserve legacy reporting workflow | V0.7a | Proposed; fidelity test required |

### New idea template

- **ID / date:**
- **Idea or feedback:**
- **Who needs it / use case:**
- **Expected benefit:**
- **Data and engineering assumptions required:**
- **Proposed milestone:**
- **Decision / status:** New / Under review / Approved / Deferred / Completed
- **Acceptance criteria (when approved):**


## Revision 1.3 — V0.3.1 GPS integration (2026-12-10)

This is the current implementation/acceptance overlay; prior sections above are historical plans. V0.3.1 consolidates the delivered V0.3 independent input methods, regional candidates, raw demand/METPV processing, facility patterns, interactive sidebar, six charts and PDF/CSV reporting. GPS weather distribution added experimentally, disabled by default. The independent preprocessing code now supports both byte streams and requested orientation. User distribution is intentionally not generated until developer acceptance. Keep JEPX deferred until the physical model and input data are reviewed.

| Milestone | Current focus |
|---|---|
| V0.3.1 | Integrated developer candidate; local browser/Windows acceptance, authorized live GPS check and release gates outstanding |
| V0.4 | Independent engineering validation, code understanding, actual input accuracy and reviewer feedback |
| V0.5 | Advanced CHP scheduling and battery operating constraints |
| V0.6 | Full site-specific annual yield estimation, approved historical demand profiles |
| V0.7 | JEPX and tariff/financial modeling (after energy validation) |
| V0.8 | Advanced scenario comparison and exact legacy Excel output |
| V0.9 | Company-approved deployment/access controls |
| V1.0 | Formally reviewed and approved engineering tool |

Version sequence after V0.3 remains provisional. GPS scales user-defined annual PV; it does not estimate absolute annual yield. See `V0.3.1_GPS_GUIDE.md` and `04_Verification/V0.3.1_TEST_RESULTS.md` for release gates. No live request performed. The V0.3.1 developer package supersedes the earlier package for the pending single migration; previous V0.3a.1 should be tagged and preserved.


## V0.3.2 review refinement (2026-12-11)
V0.3.1 developer reports local launch, selected-period optimization and first successful METPV live acquisition. V0.3.2 adds bilingual review UX, templates, reproducible preprocessing exports, manual and deployment safeguards. Await local/cloud acceptance, access approvals and engineering validation. Freeze major features and prioritize independent calculation verification/user feedback before V0.4–V0.8 roadmap (JEPX remains planned).
