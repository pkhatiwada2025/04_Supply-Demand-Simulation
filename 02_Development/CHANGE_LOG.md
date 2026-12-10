# Supply–Demand Simulation — Changelog

This document records significant application changes, improvements and development milestones in reverse chronological order.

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