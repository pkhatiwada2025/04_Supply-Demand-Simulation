"""Offline GPS tests. All fetchers are injected; never contact NEDO."""
import csv, io, json, os, math, tempfile, unittest, importlib.util
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
from urllib.parse import urlparse,parse_qs
from urllib.error import URLError, HTTPError
from zipfile import ZipFile
import numpy as np
import pandas as pd
from simulation import DEFAULTS, prepare, compute, signature, metadata
from gps_profiles import GPSSession, request_key, require_profile, validated_profile, error_message
from tools import download_nedo_data as nd, generate_pv_profiles as parser
from report_view import report_sections
from report_pdf import build_pdf
from source_profiles import ROOT, raw_nedo

CAT=b'12442,ASAHIKAWA,01,43.7566666667,142.3716666667,120\n99999,OTHER,01,35,139,10\n'
LAT,LON=43.7566666667,142.3716666667

def fixture(tilt=30,az=0):
    """Synthetic valid responses; orientation values test metadata, not actual irradiance physics."""
    h=io.StringIO();r=io.StringIO();hw=csv.writer(h);rw=csv.writer(r)
    header=['12442','ASAHIKAWA',43,45.4,142,22.3,120.0];hw.writerow(header);rw.writerow(header)
    radiation=[0]*6+[10,30,60,90,120,150,150,120,90,60,30,10]+[0]*6
    for m,d in parser.DAYS:
        for el in range(1,11):hw.writerow([el,m,d,2018]+(radiation if el==1 else [150]*24 if el==5 else [10]*24))
        rw.writerow([az,tilt,m,d,2018]+radiation+[max(radiation),8888,sum(radiation),8888,1])
    return h.getvalue().encode('cp932'),r.getvalue().encode('cp932')

class Replay:
    def __init__(self,pair=None):self.calls=[];self.pair=pair
    def __call__(self,url):
        self.calls.append(url)
        if url.endswith('amedas_point.txt'):return CAT
        q=parse_qs(urlparse(url).query)
        if q['mode']==['0']:return (self.pair or fixture())[0]
        return (self.pair or fixture(int(q['deg1'][0]),int(q['deg2'][0])))[1]

class GPS(unittest.TestCase):
    def setUp(self):
        self.s=deepcopy(DEFAULTS);self.s.update(preset='gps',pv='gps',latitude=str(LAT),longitude=str(LON));self.session=GPSSession();self.replay=Replay()
    def acquire(self):
        p=self.session.acquire(self.s,fetcher=self.replay);self.s['gps_profile_id']=p.token;return p
    def test_station_and_distance(self):
        stations=nd.parse_stations(CAT);sel=nd.nearest_stations(LAT,LON,stations)[0];self.assertEqual(sel[0].id,'12442');self.assertAlmostEqual(sel[1],0);self.assertGreater(nd.nearest_stations(40,140,stations)[0][1],0)
        with self.assertRaises(ValueError):nd.parse_stations(b'1,Bad,00,nan,139,0')
    def test_default_gate_and_review_marker(self):
        with patch.dict(os.environ,{'SMARTSOLAR_NEDO_LIVE':'0'}),patch.object(nd,'urlopen') as u:
            self.assertFalse(nd.live_enabled());self.assertRaises(PermissionError,nd.fetch,nd.BASE);self.assertRaises(PermissionError,self.session.acquire,self.s);u.assert_not_called()
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'tools'/'download_nedo_data.py';path.parent.mkdir();(Path(d)/'REVIEW_BUILD.json').write_text('{}')
            with patch.object(nd,'__file__',str(path)),patch.dict(os.environ,{'SMARTSOLAR_NEDO_LIVE':'1'}):self.assertFalse(nd.live_enabled())
            (Path(d)/'REVIEW_BUILD.json').unlink()
            with patch.object(nd,'__file__',str(path)),patch.dict(os.environ,{'SMARTSOLAR_NEDO_LIVE':'1'}):self.assertTrue(nd.live_enabled())
    def test_validation_before_fetch(self):
        for field,value in [('latitude',''),('latitude','nan'),('longitude',181),('gps_tilt',90.5),('gps_azimuth',360)]:
            s={**self.s,field:value}
            with self.assertRaises(ValueError):self.session.acquire(s,fetcher=self.replay)
        self.assertEqual(self.replay.calls,[])
    def test_station_distance_limit(self):
        self.s.update(latitude='0',longitude='0')
        with self.assertRaisesRegex(ValueError,'review site suitability'):self.acquire()
        self.assertEqual(len(self.replay.calls),1)
    def test_session_reuse_and_reference_leap(self):
        p=self.acquire();self.assertEqual(len(self.replay.calls),3);self.assertEqual(len(p.frame),17520)
        for year in (2026,2028):
            self.s.update(year=year,annual_pv=98765.5,capacity=200.,demand='facility',facility='学校・教育施設',chp='none')
            # Use actual facility key if label differs from proposed name.
            from demand_patterns import PATTERNS
            self.s['facility']=next(iter(PATTERNS))
            pre=prepare(self.s,gps_profile=p);r=compute(self.s,prepared=pre)
            self.assertEqual(len(r.output),17568 if year==2028 else 17520);self.assertAlmostEqual(r.output.pv_kwh.sum(),98765.5,places=6)
            self.assertTrue(all(abs(x)<=1e-6 for x in r.checks.values()))
            self.assertEqual(pre.basis['pv_details']['simulation_year'],year)
        self.assertIs(self.acquire(),p);self.assertEqual(len(self.replay.calls),3)
        self.assertIsNone(GPSSession().active)
    def test_actual_demand_and_chp_mix(self):
        from profiles import annual_index
        idx=annual_index(2026);p=self.acquire();self.s.update(demand='actual',chp='profile')
        f={k:(k+'.csv',pd.DataFrame({'timestamp':idx,k+'_kwh':v}).to_csv(index=False).encode()) for k,v in [('demand',3.),('chp',1.)]}
        r=compute(self.s,f,prepare(self.s,f,gps_profile=p));self.assertEqual(r.output.demand_kwh.sum(),52560);self.assertEqual(r.output.chp_kwh.sum(),17520)
    def test_orientation_invalidates_and_fetches_only_pair(self):
        old=self.acquire();self.s.update(gps_azimuth=90,gps_tilt=25)
        with self.assertRaises(ValueError):prepare(self.s,gps_profile=old)
        p=self.acquire();self.assertNotEqual(old.token,p.token);self.assertEqual(len(self.replay.calls),5);self.assertEqual(p.report['azimuth'],90)
        self.assertEqual(p.report['inclination'],25)
    def test_failure_never_substitutes(self):
        old=self.acquire();self.s['gps_azimuth']=90
        def fail(url):raise URLError('offline failure')
        with self.assertRaises(URLError):self.session.acquire(self.s,fetcher=fail)
        self.assertIsNone(self.session.active)
        with self.assertRaises(ValueError):prepare(self.s,gps_profile=old)
        self.assertIn('Network',error_message(URLError('offline')));self.assertIn('timeout',error_message(TimeoutError()));self.assertIn('503',error_message(HTTPError('https://example.test',503,'offline',{},None)))
    def test_bad_response_and_wrong_orientation(self):
        h,r=fixture();self.s['gps_azimuth']=90;self.replay=Replay((h,r))
        with self.assertRaisesRegex(ValueError,'orientation'):self.acquire()
        self.replay=Replay((h,b'<html>error</html>'))
        with self.assertRaisesRegex(ValueError,'response'):self.acquire()
    def test_weight_validation_and_no_token(self):
        p=self.acquire();self.s['gps_profile_id']='';self.assertRaises(ValueError,require_profile,self.s,p)
        x=p.frame.copy();x.loc[0,'pv_weight']=-.1
        with self.assertRaises(ValueError):validated_profile(p.key,x,p.report)
        x=p.frame.copy();x.loc[0,'minute']=30
        with self.assertRaises(ValueError):validated_profile(p.key,x,p.report)
    def test_snapshot_reports(self):
        p=self.acquire();r=compute(self.s,prepared=prepare(self.s,gps_profile=p));self.s['gps_tilt']=0
        self.assertNotEqual(r.signature,signature(self.s));self.assertEqual(r.settings['gps_tilt'],30)
        text=str(report_sections(r));self.assertIn('ASAHIKAWA',text);self.assertIn('30° / 0°',text);self.assertIn('Experimental',text);self.assertIn('17520',str(metadata(r)))
        pdf=build_pdf(r);self.assertTrue(pdf.startswith(b'%PDF'));self.assertGreater(len(pdf),100000)
        if os.getenv('GPS_TEST_PDF'):Path(os.environ['GPS_TEST_PDF']).write_bytes(pdf)
    def test_original_captured_pair(self):
        root=os.getenv('NEDO_TEST_RAW')
        if not root:self.skipTest('Set NEDO_TEST_RAW to authorized original source directory')
        d=Path(root)/'hokkaido';h=next(d.glob('hm*.csv'));t=next(d.glob('rm*.csv'));self.replay=Replay((h.read_bytes(),t.read_bytes()));p=self.acquire()
        expected=pd.read_csv(ROOT/'data/pv_profiles/hokkaido.csv').pv_weight.to_numpy();np.testing.assert_allclose(p.frame.pv_weight,expected,atol=1e-14,rtol=1e-12)
        # Existing raw upload uses identical in-memory parser default orientation.
        x,_,_=raw_nedo({'nedo_weather':(h.name,h.read_bytes()),'nedo_tilted':(t.name,t.read_bytes())});np.testing.assert_allclose(x.pv_weight,p.frame.pv_weight,atol=1e-14,rtol=1e-12)
    def test_release_allowlist(self):
        path=ROOT.parent/'02_Development/build_release.py';spec=importlib.util.spec_from_file_location('builder',path);b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
        with tempfile.TemporaryDirectory() as d:
            # Ephemeral test archive, not a delivered user package.
            out=b.build(Path(d)/'test.zip')
            with ZipFile(out) as z:
                names=z.namelist();self.assertIn('gps_profiles.py',names);self.assertIn('tools/download_nedo_data.py',names);self.assertIn('REVIEW_BUILD.json',names)
                self.assertFalse(json.loads(z.read('REVIEW_BUILD.json'))['live_nedo_enabled']);self.assertFalse(any(n.startswith('data/pv_profiles/') and n.endswith('.csv') for n in names));self.assertFalse(any('Personal' in n or 'Verification' in n or 'raw_data' in n for n in names))
                self.assertFalse(json.loads(z.read('PACKAGE_MANIFEST.json'))['live_nedo_enabled'])
            # Approval option only includes allowed regional files, still disables live acquisition.
            approved_files=[ROOT/'data/pv_profiles'/f'{r}.csv' for r in b.REGIONS]+[ROOT/'data/pv_profiles/profile_metadata.json']
            if all(p.is_file() for p in approved_files):
                with ZipFile(b.build(Path(d)/'approved_test.zip',True)) as z:
                    self.assertEqual(sum(n.startswith('data/pv_profiles/') and n.endswith('.csv') for n in z.namelist()),10);self.assertFalse(json.loads(z.read('REVIEW_BUILD.json'))['live_nedo_enabled'])
            else:
                # A sanitized cloud checkout must fail closed when approved profiles are absent.
                with self.assertRaises(FileNotFoundError):b.build(Path(d)/'approved_test.zip',True)

if __name__=='__main__':unittest.main()
