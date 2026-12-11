"""First launch installs dependencies in selected local venv; subsequent launches reuse it."""
from pathlib import Path
import hashlib, subprocess, sys, os
ROOT=Path(__file__).resolve().parent

def main():
    if sys.version_info < (3,10):raise SystemExit('Python 3.10+ required; 3.13 recommended.')
    if sys.prefix==sys.base_prefix:raise SystemExit('Run through START_SIMULATION.bat (virtual environment required).')
    req=ROOT/'requirements.txt'; digest=hashlib.sha256(req.read_bytes()).hexdigest(); marker=Path(sys.prefix)/'.smartsolar_v03_requirements'
    modules='import streamlit,pandas,numpy,plotly,openpyxl,reportlab,matplotlib'
    if not marker.exists() or marker.read_text()!=digest or subprocess.run([sys.executable,'-c',modules]).returncode:
        print('First setup / dependency update. Approved package repository/network may be required.',flush=True)
        subprocess.check_call([sys.executable,'-m','pip','install','-r',str(req)])
        subprocess.check_call([sys.executable,'-m','pip','check'])
        subprocess.check_call([sys.executable,'-c',modules]); marker.write_text(digest)
    print('Open http://127.0.0.1:8501 if browser does not open. Stop with Ctrl+C.',flush=True)
    env=os.environ.copy()
    env.setdefault('SMARTSOLAR_DEVELOPER','1')
    return subprocess.call([sys.executable,'-m','streamlit','run','app.py','--server.address','127.0.0.1','--server.port','8501','--server.headless','false'],cwd=ROOT,env=env)

if __name__=='__main__':
    try:raise SystemExit(main())
    except subprocess.CalledProcessError as exc:raise SystemExit(f'Setup failed: {exc}. Check Python, network and company IT restrictions.')
