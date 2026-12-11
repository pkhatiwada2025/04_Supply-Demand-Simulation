# SMART SOLAR Supply–Demand Simulation | V0.3.2
2026-12-11 — Internal review and feedback only. **Dummy data only** on external cloud; no confidential customer or company project data. Not approved for final design.

## Start locally (Windows)
From the repository root, use the existing venv and install only if necessary:
```powershell
.\.venv\Scripts\python.exe -m pip install -r 01_Application\requirements.txt
.\.venv\Scripts\python.exe 04_Verification\run_tests.py
.\START_SIMULATION.bat
```
The root launcher forwards to `01_Application/START_SIMULATION.bat`. The local app binds 127.0.0.1. Python 3.13 recommended.

## Review and deployment
- [Bilingual user manual](01_Application/manuals/SmartSolar_User_Manual.pdf)
- [Update, privacy and deployment guide](02_Development/V0.3.2_UPDATE_GUIDE.md)
- [Changelog](02_Development/CHANGE_LOG.md)
- [Verification records](04_Verification/V0.3.2_TEST_RESULTS.md)

The Streamlit entrypoint remains `01_Application/app.py`. Use a private authorized repository, private app and invited viewers; do not distribute a Python source ZIP if source confidentiality is required. Regional METPV and automatic access/exports require separate authorization. JEPX/tariffs and formal engineering validation are future work.
