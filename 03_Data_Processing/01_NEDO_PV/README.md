# 01_NEDO_PV

Canonical code is `../../01_Application/tools/`. Original source data must stay in approved restricted storage. The demand sample validation totals and source customer files are not copied. NEDO candidate validation/Method A/B profiles are developer-local only; do not distribute or commit without approval.

V0.3.1: canonical GPS acquisition code now in `01_Application/tools/download_nedo_data.py`; the same merged in-memory preprocessing module supports existing raw upload and GPS orientation. Original module README is preserved as historical documentation; its CLI now requires the explicit local authorization flag. Use `02_Development/V0.3.1_GPS_GUIDE.md`. No live or new orientation physics verification performed. Never commit captured HAR files or raw NEDO responses without authorization.
