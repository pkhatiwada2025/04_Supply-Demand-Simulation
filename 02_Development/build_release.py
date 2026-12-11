"""Build a user-only ZIP by allowlist. Candidate weather files are excluded by default."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import argparse, json
ROOT=Path(__file__).resolve().parents[1]; APP=ROOT/'01_Application'
RUNTIME=['app.py','engine.py','legacy.py','reporting.py','profiles.py','input_methods.py','simulation.py','labels.py','ui.py','report_view.py','report_pdf.py','demand_patterns.py','source_profiles.py','gps_profiles.py','setup_and_run.py','requirements.txt','START_SIMULATION.bat','USER_GUIDE.html','RELEASE_NOTES.txt','.streamlit/config.toml','assets/sms_logo2.webp','tools/__init__.py','tools/process_demand_data.py','tools/generate_pv_profiles.py','tools/download_nedo_data.py','templates/demand_input_template.csv','data/pv_profiles/README.md','data/demand_profiles/README.md','samples/synthetic_combined_2026.csv','review_config.py','review_ui.py','template_exports.py','metpv_exports.py','manuals/SmartSolar_User_Manual.pdf','manuals/Quick_Start_Guide.pdf']
REGIONS=['hokkaido','tohoku','kanto','chubu','hokuriku','kansai','chugoku','shikoku','kyushu','okinawa']

def build(output, include_approved_profiles=False):
    files=list(RUNTIME)
    if include_approved_profiles:files+=['data/pv_profiles/'+r+'.csv' for r in REGIONS]+['data/pv_profiles/profile_metadata.json']
    if any(not (APP/f).is_file() for f in files):raise FileNotFoundError('Required runtime file missing: '+str([f for f in files if not (APP/f).is_file()]))
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists():raise FileExistsError('Release already exists; choose a new filename, do not overwrite a delivered version.')
    with ZipFile(output,'w',ZIP_DEFLATED) as z:
        for f in files:z.write(APP/f,f)
        z.writestr('REVIEW_BUILD.json',json.dumps({'live_nedo_enabled':False,'reason':'Offline review only; experimental live access disabled.'},indent=2))
        z.writestr('PACKAGE_MANIFEST.json',json.dumps({'version':'0.3.2','live_nedo_enabled':False,'approved_profiles_included':include_approved_profiles,'files':files+['REVIEW_BUILD.json','PACKAGE_MANIFEST.json']},indent=2))
    return output

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=ROOT/'05_Releases/SmartSolar_Simulation_V0.3.2_Review.zip');p.add_argument('--include-approved-profiles',action='store_true',help='Use ONLY after explicit company and NEDO redistribution approval. Not an approval check.')
    a=p.parse_args();print(build(a.output,a.include_approved_profiles))
