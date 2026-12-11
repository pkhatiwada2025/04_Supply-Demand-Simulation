# V0.3 — current status and instructions (2026-12-10)

**Current operational reference:** [V0.3_MIGRATION_GUIDE.md](V0.3_MIGRATION_GUIDE.md), [V0.3_REQUIREMENTS_AND_DECISIONS.md](V0.3_REQUIREMENTS_AND_DECISIONS.md), [V0.3_ARCHITECTURE.md](V0.3_ARCHITECTURE.md) and [test record](../04_Verification/V0.3_TEST_RESULTS.md). Historical sections below are retained for traceability; old root-level commands and planned dates are superseded by this V0.3 update.

# Supply–Demand Simulation — Environment Setup

Version 1.0 | Windows | Prototype 0.1 | 2026-12-05

## 1. Prerequisites
Install Python 3.13 (https://www.python.org/downloads/), Git (https://git-scm.com/downloads), VS Code (https://code.visualstudio.com/) and the Microsoft Python extension in VS Code. Use company-approved installation procedures and authorized GitHub access.

## 2. Clone the repository (new computer only)
Copy the actual HTTPS clone URL from GitHub's Code menu. Open PowerShell in your preferred parent folder and run:

```powershell
git clone <repository-HTTPS-URL>
cd 04_Supply-Demand-Simulation
```
Replace the placeholder including angle brackets with the actual URL. If already cloned, open the existing repository instead. Current reference location: `D:\Pramod\00_MyCodes\04_Supply-Demand-Simulation`. Other computers may use different paths.

## 3. Create the local environment
From the repository root (containing app.py and requirements.txt):

```powershell
py -3.13 --version
git --version
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```
Do not copy the virtual environment between computers. Activation is optional because the commands explicitly select its interpreter.

## 4. Configure VS Code
Open the repository with File > Open Folder (or `code .` if available). Install the Microsoft Python extension. Press Ctrl+Shift+P, choose Python: Select Interpreter, and select `.venv\Scripts\python.exe` in the repository. If not listed, choose Enter interpreter path and browse to it. Open a new terminal. Verify the selected interpreter using the VS Code status bar or by running a Python file that prints sys.executable.

## 5. Test and launch
```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```
Check that tests actually run and pass. Open http://localhost:8501 if the browser does not open automatically. Select Synthetic demonstration and confirm that results appear. Stop with Ctrl+C. Successful startup does not establish engineering calculation accuracy.

## 6. Git hygiene and reproducibility
Check `.gitignore` includes `.venv/`, `__pycache__/`, `*.pyc`, and `.streamlit/secrets.toml`. Do not overwrite existing rules. Do not commit confidential customer data, credentials or proprietary workbooks without authorization.

```powershell
git status --short
git check-ignore .venv/ __pycache__/
git ls-files .venv __pycache__
.\.venv\Scripts\python.exe -m pip freeze
```
The ls-files command should return no tracked environment/cache files. Review any exceptions before changing Git tracking. Record the tested Python patch version and dependency versions. If requirements.txt is not pinned, consider a reviewed requirements-lock.txt from the clean, tested environment; use the same approved dependency versions on each computer. Do not replace requirements.txt blindly.

## 7. Routine work across computers
Before starting work, check status and pull committed changes:
```powershell
git status
git pull --ff-only
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```
Reinstall dependencies when requirements change. Run tests after updates. At the end of work, review `git status` and `git diff`, stage only intended files, commit, and push. Resolve local changes or conflicts before pulling; do not force overwrite. Use approved private repositories and company data policies.

## 8. Setup acceptance checklist
- [ ] Python 3.13 and Git available
- [ ] Repository cloned and correct folder opened
- [ ] Local .venv created and dependencies installed
- [ ] pip check passes
- [ ] VS Code interpreter selected
- [ ] Unit tests discovered and passed
- [ ] Synthetic demonstration launches
- [ ] Git exclusions verified
- [ ] Dependency versions recorded

## Troubleshooting
- requirements.txt not found: run `Get-Location` and `Get-ChildItem`; move to the repository root.
- Python version missing: run `py --list` and install the required version if absent.
- Streamlit not found: install requirements with the project interpreter.
- PowerShell activation blocked: use explicit interpreter commands above; no execution-policy change is required.
- Port 8501 busy: stop the existing instance or append `--server.port 8502` and open the corresponding localhost URL.

## Scope and open items
This guide is based on the observed folder structure and reported successful startup. The actual clone URL, dependency pins, existing README instructions and test output have not been inspected. Engineering validation against the legacy Excel system remains a separate task. The monthly chart in the initial screenshot appears to have an unusual date range and negative axis; investigate during validation rather than treating it as a setup failure.

## Current V0.3.1 layout (supersedes earlier root-level commands)
Install from `01_Application\requirements.txt`, run `04_Verification\run_tests.py`, launch root `START_SIMULATION.bat`. GPS adds no external dependency. For authorized developer-only live tests, use `V0.3.1_GPS_GUIDE.md`; default disabled. Windows dependencies and browser acceptance remain to be checked. Never put the opt-in flag in persistent config, shared files or a user distribution.


## V0.3.2
No additional Python dependencies. Local START_SIMULATION.bat uses local development mode. Cloud launches 01_Application/app.py from the repository root; leave server address unrestricted there, keep local app loopback configuration. Set permission flags through approved Streamlit Secrets, never Git. See V0.3.2_UPDATE_GUIDE.md for deployment and private access.
