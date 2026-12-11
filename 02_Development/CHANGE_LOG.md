# Supply–Demand Simulation — Changelog

This document records significant application changes, improvements and development milestones in reverse chronological order.

## V0.3.2 — Documentation revision 1 — 2026-12-11

- Updated the full bilingual manual with the application logo and user-supplied results screenshot; added a one-page bilingual flowchart PDF.
- Added Home download for Quick Start; included it in offline releases.
- Corrected sidebar contrast for light buttons and warnings; retained confirmation behavior and calculation logic.
- Requires local/cloud visual acceptance after applying the patch.

## V0.3.2 — 2026-12-11 — Internal Review & User Experience

- Added bilingual Home, Quick Start, downloadable 17-page bilingual manual, references, feedback and dummy-data security notices.
- Simplified independent input workflow; legacy/combined/demo retained under explicit developer configuration. Normal UI defaults CHP off; historical regression defaults preserved.
- Unified METPV terminology, category/subheading colors and sidebar arrangement. Preserved conditional coordinates and selected-period chart rendering.
- Added on-demand native XLSX/CSV templates, session-scoped METPV verification exports (permission-gated originals/intermediates), snapshot-specific reports, calculation duration and energy benefit indicators.
- Added explicit deployment flags, minimal toolbar, safe review settings, confirmed reset, updated release allowlist and source-access guidance.
- Physical engine unchanged. Local browser/cloud acceptance, hosting authorization, access/redistribution permissions and independent engineering verification remain required.

## V0.3.1 — 2026-12-10

### Added
- GPS-based automatic NEDO data acquisition (experimental).
- Ten regional NEDO PV profiles.
- Facility-specific demand profiles.
- Raw demand and METPV-20 data preprocessing.
- Independent PV, demand and CHP input methods.
- Landscape A4 PDF reporting.
- Automatic user release package builder.

### Improved
- Persistent sidebar with automatic and manual recalculation.
- GUI styling and bilingual guidance.
- Interactive graph navigation.
- Results-page performance by limiting detailed graph data to the selected display period.

### Changed
- Reorganized application and development folders.
- Separated development files from distributable application files.
- Relocated GPS coordinate inputs to the PV generation section,
  displaying them only when the GPS-based method is selected.

### Verification
- Application successfully launched on the developer's computer.
- Graph performance improvement confirmed locally.
- Existing physical calculation engine preserved.

### Pending
- Independent engineering calculation verification.
- Sequential source code understanding.
- Live GPS-based NEDO acquisition verification.
- Internal user review and distribution package preparation.