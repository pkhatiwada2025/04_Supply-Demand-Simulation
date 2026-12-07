@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Missing virtual environment. Follow ENVIRONMENT_SETUP.md.
  pause
  exit /b 1
)
if not exist "app.py" (
  echo app.py not found. Place this file in the repository root.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
if errorlevel 1 pause
