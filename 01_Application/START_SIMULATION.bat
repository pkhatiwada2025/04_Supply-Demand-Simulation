@echo off
setlocal
cd /d "%~dp0"
set "PYEXE=%~dp0.venv\Scripts\python.exe"
if exist "%~dp0..\.venv\Scripts\python.exe" set "PYEXE=%~dp0..\.venv\Scripts\python.exe"
if exist "%PYEXE%" goto launch
where py >nul 2>nul
if errorlevel 1 goto usepython
py -3.13 -m venv ".venv"
if not errorlevel 1 goto localvenv
:usepython
where python >nul 2>nul
if errorlevel 1 goto missing
python -m venv ".venv"
if errorlevel 1 goto fail
:localvenv
set "PYEXE=%~dp0.venv\Scripts\python.exe"
:launch
"%PYEXE%" setup_and_run.py
if errorlevel 1 goto fail
exit /b 0
:missing
echo Python not found. Install company-approved Python 3.13 and try again.
:fail
echo Setup or application failed. Review the messages above. Contact EPC developer if needed.
pause
exit /b 1
