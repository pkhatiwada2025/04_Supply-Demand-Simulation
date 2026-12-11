"""V0.3.2 review UX support and data-export tests; no live network."""
import io, json, os, unittest, hashlib, tempfile, importlib.util
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from review_config import user_defaults, visible_methods, enforce_visible, ROOT
from input_methods import REGISTRY
from simulation import compute, prepare, DEFAULTS
from template_exports import excel_template,csv_template
from source_profiles import read_table
from metpv_exports import verification_files,zip_files
from gps_profiles import GPSSession
from test_gps import Replay,fixture,LAT,LON
from review_ui import feedback_url,filename
from profiles import annual_index

class ReviewTests(unittest.TestCase):
    def test_user_defaults_and_hidden_methods(self):
        with patch.dict(os.environ,{'SMARTSOLAR_DEVELOPER':'0','SMARTSOLAR_NEDO_LIVE':'0','SMARTSOLAR_REGIONAL_APPROVED':'0'}):
            s=user_defaults();self.assertEqual(s['chp'],'none');self.assertEqual(DEFAULTS['chp'],'annual');self.assertEqual(compute(s).output.chp_kwh.sum(),0)
            self.assertNotIn('gps',visible_methods('pv'));self.assertNotIn('regional',visible_methods('pv'));self.assertNotIn('site',visible_methods('pv'));self.assertNotIn('schedule',visible_methods('chp'))
            s.update(preset='legacy',pv='gps');self.assertTrue(enforce_visible(s));self.assertEqual(s['preset'],'custom');self.assertEqual(s['pv'],'math')
        with patch.dict(os.environ,{'SMARTSOLAR_DEVELOPER':'1'}):self.assertIn('gps',visible_methods('pv'))
    def test_labels(self):
        for k in ('pv','demand','chp'):
            for m in visible_methods(k):self.assertIn('【',REGISTRY[k][m].label);self.assertTrue(REGISTRY[k][m].available)
        self.assertIn('Regional METPV',REGISTRY['pv']['regional'].label);self.assertIn('Automatic METPV',REGISTRY['pv']['gps'].label)
    def test_excel_roundtrip_all_standard(self):
        for k,method in [('pv','weights'),('pv','irradiation'),('pv','actual'),('pv','hourly'),('demand','normalized'),('demand','actual'),('chp','profile')]:
            for year in (2026,2028):
                unit='kW' if method in ('actual','hourly','profile') else ('W/m²' if method=='irradiation' else 'kWh')
                raw=excel_template(k,method,year,unit);wb=load_workbook(io.BytesIO(raw));ws=wb['Input_Data'];self.assertIn('Instructions',wb.sheetnames)
                self.assertIsNone(ws.cell(2,ws.max_column).value)
                last_col=ws.max_column
                for row in range(2,ws.max_row+1):ws.cell(row,last_col,2)
                buf=io.BytesIO();wb.save(buf);wb.close();s=user_defaults();s.update(year=year);s[k]=method;s[k+'_unit']=unit;s['irradiation_unit']='W/m²'
                x=prepare(s,{k:('test.xlsx',buf.getvalue())}).frame
                self.assertEqual(len(x),len(annual_index(year)))
                expected=s['annual_'+k] if method in ('weights','normalized','irradiation') else len(x) # 2 kW * 0.5 h
                self.assertAlmostEqual(x[k+'_kwh'].sum(),expected,places=5)
    def test_raw_template_roundtrip(self):
        for kind in ('csv','xlsx'):
            if kind=='csv':
                frame=pd.read_csv(io.BytesIO(csv_template('demand','raw',2026)));frame.iloc[:,1:]=4;raw=frame.to_csv(index=False).encode()
            else:
                w=load_workbook(io.BytesIO(excel_template('demand','raw',2026,'kW')));ws=w['Input_Data'];self.assertEqual(ws.max_column,49)
                for row in ws.iter_rows(min_row=2,min_col=2):
                    for cell in row:cell.value=4
                buf=io.BytesIO();w.save(buf);w.close();raw=buf.getvalue()
            s=user_defaults();s.update(demand='raw',demand_unit='kW',demand_sheet='Input_Data' if kind=='xlsx' else '')
            self.assertEqual(prepare(s,{'demand':('test.'+kind,raw)}).frame.demand_kwh.sum(),35040)
        with self.assertRaises(ValueError):excel_template('demand','raw',2028)
    def test_metpv_export_matches_exact_pair_and_snapshot(self):
        pair=fixture();replay=Replay(pair);session=GPSSession();s=user_defaults();s.update(pv='gps',latitude=str(LAT),longitude=str(LON));p=session.acquire(s,fetcher=replay);s['gps_profile_id']=p.token
        r=compute(s,prepared=prepare(s,gps_profile=p));f=verification_files(p,r,True)
        self.assertEqual(f['metpv_original_weather.csv'],pair[0]);self.assertEqual(f['metpv_original_tilted.csv'],pair[1]);self.assertEqual(hashlib.sha256(pair[0]).hexdigest(),p.report['source_sha256']['weather'])
        x=pd.read_csv(io.BytesIO(f['metpv_temperature_adjusted_30min.csv']));w=x.temperature_adjusted_irradiation_proxy_kwh_m2
        np.testing.assert_allclose(w/w.sum(),p.frame.pv_weight,rtol=1e-10,atol=1e-14)
        self.assertAlmostEqual(pd.read_csv(io.BytesIO(f['simulation_pv_30min.csv'])).pv_kwh.sum(),200000)
        self.assertNotIn('metpv_original_weather.csv',verification_files(p,r,False))
        self.assertNotIn('metpv_temperature_adjusted_30min.csv',verification_files(p,r,False))
        self.assertNotIn('simulation_pv_30min.csv',verification_files(p,compute(user_defaults()),True))
        with ZipFile(io.BytesIO(zip_files(f))) as z:self.assertEqual(z.read('metpv_original_weather.csv'),pair[0])
        s.update(annual_pv=300000,capacity=500,year=2028);r2=compute(s,prepared=prepare(s,gps_profile=p));self.assertAlmostEqual(pd.read_csv(io.BytesIO(verification_files(p,r2,True)['simulation_pv_30min.csv'])).pv_kwh.sum(),300000)
        self.assertEqual(len(replay.calls),3);self.assertIs(session.acquire(s,fetcher=replay),p);self.assertEqual(len(replay.calls),3);session.clear_profile();self.assertIsNone(session.active)
    def test_manual_and_feedback(self):
        self.assertTrue((ROOT/'manuals/SmartSolar_User_Manual.pdf').read_bytes().startswith(b'%PDF'))
        self.assertTrue((ROOT/'manuals/Quick_Start_Guide.pdf').read_bytes().startswith(b'%PDF'))
        self.assertIn('pkhatiwada@smartsolar.co.jp',feedback_url());self.assertIn('V0.3.2',feedback_url());r=compute(user_defaults());r.settings['project']='../../bad/file';self.assertNotIn('/',filename(r,'report','pdf'))
    def test_graph_selected_period(self):
        from reporting import power_frame
        from ui import operation_chart,time_navigation
        r=compute(user_defaults());x=r.report;start=pd.Timestamp('2026-01-01');end=start+pd.Timedelta(days=10);p=power_frame(x.loc[(x.timestamp>=start)&(x.timestamp<end)])
        fig=time_navigation(operation_chart(p,p.timestamp,kind='date'),start,end);self.assertEqual(len(fig.data[0].x),480);self.assertEqual(len(r.output),17520)
    def test_review_runtime_allowlist(self):
        spec=importlib.util.spec_from_file_location('builder',ROOT.parent/'02_Development/build_release.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
        with tempfile.TemporaryDirectory() as d:
            with ZipFile(b.build(Path(d)/'review.zip')) as z:
                names=z.namelist();self.assertIn('manuals/SmartSolar_User_Manual.pdf',names);self.assertIn('manuals/Quick_Start_Guide.pdf',names);self.assertIn('review_config.py',names);self.assertNotIn('audit/defined_names.csv',names);self.assertFalse(any(n.endswith('secrets.toml') for n in names));self.assertEqual(json.loads(z.read('PACKAGE_MANIFEST.json'))['version'],'0.3.2')
