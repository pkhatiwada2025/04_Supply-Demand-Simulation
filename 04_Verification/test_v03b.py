"""Integration tests using synthetic data and developer-local regional candidates."""
import unittest, math, tempfile, json, os
from copy import deepcopy
from pathlib import Path
from io import BytesIO
import pandas as pd
import numpy as np
from simulation import DEFAULTS,compute,prepare,source_signature,signature,metadata
from profiles import annual_index,scale_weights
from source_profiles import REGION_NAMES, ROOT, calendar_keys, actual_on_year, weights_on_year, independent_profile, input_template, raw_nedo
from demand_patterns import PATTERNS,facility_weights
from tools.process_demand_data import process_file
from ui import operation_chart,time_navigation
from reporting import power_frame
from report_pdf import build_pdf
from openpyxl import Workbook

def upload(x,name='input.csv'):
    return name,x.to_csv(index=False).encode('utf-8-sig')

def raw_frame(year=2026,unit_value=4.):
    days=pd.date_range(f'{year}-01-01',f'{year}-12-31',freq='D')
    return pd.DataFrame([[d.strftime('%Y-%m-%d')]+[unit_value]*48 for d in days],columns=['date']+[f'{h:02d}:{m:02d}' for h in range(24) for m in (0,30)])

def raw_xlsx(year=2026):
    w=Workbook();a=w.active;a.title='Ignore';a.append(['wrong']);a=w.create_sheet('Demand');x=raw_frame(year)
    a.append(x.columns.tolist())
    for row in x.itertuples(index=False,name=None):a.append(row)
    b=BytesIO();w.save(b);w.close();return ('test.xlsx',b.getvalue())

class IntegrationTests(unittest.TestCase):
    def setUp(self):self.s=deepcopy(DEFAULTS)
    def test_facilities_and_years(self):
        for year in (2026,2028):
            idx=annual_index(year)
            for f,(hourly,w) in PATTERNS.items():
                self.s.update(demand='facility',facility=f,year=year);p=prepare(self.s)
                self.assertAlmostEqual(p.frame.demand_kwh.sum(),500000,places=6)
                weights=facility_weights(idx,f);self.assertAlmostEqual(weights[idx.dayofweek==5].mean()/weights[idx.dayofweek==0].mean(),w)
    def test_regional_all_and_leap(self):
        if not (ROOT/'data/pv_profiles/kanto.csv').exists():self.skipTest('Developer-only candidate profiles not installed')
        for region in REGION_NAMES:
            for year in (2026,2028):
                self.s.update(pv='regional',region=region,year=year);r=compute(self.s)
                self.assertEqual(len(r.output),len(annual_index(year)));self.assertAlmostEqual(r.output.pv_kwh.sum(),200000,places=6)
                self.assertTrue(all(abs(v)<1e-6 for v in r.checks.values()))
                if year==2028:
                    p=r.prepared.frame; v=p.pv_kwh.to_numpy();n=59*48
                    np.testing.assert_allclose(v[n:n+48],(v[n-48:n]+v[n+48:n+96])/2,atol=1e-10)
    def test_region_required(self):
        self.s['pv']='regional';self.s['region']='未指定'
        with self.assertRaises(ValueError):prepare(self.s)
    def test_actual_and_normalized_mixed(self):
        idx=annual_index(2026); p=pd.DataFrame(calendar_keys(idx),columns=['month','day','hour','minute']);p['pv_weight']=np.where((idx.hour>=6)&(idx.hour<18),1,0)
        d=pd.DataFrame({'timestamp':idx,'demand_kw':12.});c=pd.DataFrame({'timestamp':idx,'chp_kwh':3.})
        self.s.update(pv='weights',demand='actual',demand_unit='kW',chp='profile')
        r=compute(self.s,{'pv':upload(p),'demand':upload(d),'chp':upload(c)})
        self.assertAlmostEqual(r.output.pv_kwh.sum(),200000);self.assertAlmostEqual(r.output.demand_kwh.sum(),12*8760);self.assertAlmostEqual(r.output.chp_kwh.sum(),3*17520)
    def test_actual_pv_hourly(self):
        idx=annual_index(2026)[::2];self.s.update(pv='hourly',pv_unit='kWh')
        r=compute(self.s,{'pv':upload(pd.DataFrame({'timestamp':idx,'pv_kwh':7.}))});self.assertAlmostEqual(r.output.pv_kwh.sum(),7*8760);self.assertEqual(r.output.pv_kwh.iloc[0],3.5)
    def test_irradiation_and_demand_weights(self):
        idx=annual_index(2026);x=pd.DataFrame(calendar_keys(idx),columns=['month','day','hour','minute']);x['irradiation']=np.where(idx.hour>=12,800.,0.);x['demand_weight']=1
        self.s.update(pv='irradiation',irradiation_unit='W/m²',demand='normalized');r=compute(self.s,{'pv':upload(x),'demand':upload(x)})
        self.assertAlmostEqual(r.output.pv_kwh.sum(),200000);self.assertAlmostEqual(r.output.demand_kwh.sum(),500000)
    def test_raw_csv_units_and_cache(self):
        self.s.update(demand='raw',demand_unit='kW');f={'demand':upload(raw_frame())};cache={};p=prepare(self.s,f,cache)
        self.assertEqual(p.frame.demand_kwh.sum(),2*17520);self.assertEqual(p.basis['demand_details']['source_kwh'],2*17520)
        self.s['capacity']=800.;self.assertEqual(len(cache),1);r=compute(self.s,f,prepared=p);self.assertEqual(len(cache),1);self.assertEqual(r.battery.capacity,768.)
        self.s['annual_pv']=300000; q=prepare(self.s,f,cache);self.assertEqual(len(cache),1);self.assertAlmostEqual(q.frame.pv_kwh.sum(),300000)
    def test_raw_xlsx_sheet(self):
        self.s.update(demand='raw',demand_sheet='Demand');p=prepare(self.s,{'demand':raw_xlsx()});self.assertEqual(p.frame.demand_kwh.sum(),4*17520)
        self.s['demand_sheet']='';
        with self.assertRaises(ValueError):prepare(self.s,{'demand':raw_xlsx()})
    def test_raw_remap_and_leap_rejection(self):
        self.s.update(demand='raw');f={'demand':upload(raw_frame(2025))}
        with self.assertRaises(ValueError):prepare(self.s,f)
        self.s['allow_remap']=True;p=prepare(self.s,f);self.assertEqual(p.frame.demand_kwh.sum(),4*17520);self.assertEqual(p.basis['demand_details']['remapped_to_year'],2026)
        self.s['year']=2028
        with self.assertRaises(ValueError):prepare(self.s,f)
        with self.assertRaises(ValueError):prepare(self.s,{'demand':upload(raw_frame(2028))})
    def test_actual_leap_and_invalid(self):
        idx=annual_index(2028);x=pd.DataFrame({'timestamp':idx,'demand_kwh':1.});self.s.update(demand='actual',year=2028)
        self.assertEqual(prepare(self.s,{'demand':upload(x)}).frame.demand_kwh.sum(),17568)
        for bad in [x.drop(index=3),x.assign(demand_kwh=-1),x.assign(demand_kwh=float('inf')),x.assign(demand_kwh=float('nan')),x.assign(timestamp=x.timestamp.iloc[0])]:
            with self.assertRaises(ValueError):prepare(self.s,{'demand':upload(bad)})
    def test_no_silent_actual_calendar_remap(self):
        idx=annual_index(2026); x=pd.DataFrame({'timestamp':annual_index(2025),'demand_kwh':1.});
        with self.assertRaises(ValueError):actual_on_year(x,idx,'demand_kwh')
        self.assertEqual(actual_on_year(x,idx,'demand_kwh',remap=True).sum(),17520)
        x.timestamp+=pd.Timedelta(seconds=1)
        with self.assertRaises(ValueError):actual_on_year(x,idx,'demand_kwh',remap=True)
    def test_invalid_raw_data(self):
        x=raw_frame(); self.s.update(demand='raw')
        for y in [x.drop(index=3),pd.concat([x,x.iloc[:1]],ignore_index=True),x.assign(**{'00:00':-1}),x.assign(**{'00:00':float('inf')}),x.assign(**{'00:00':None})]:
            with self.assertRaises(ValueError):prepare(self.s,{'demand':upload(y)})
    def test_actual_source_signature_and_snapshot(self):
        idx=annual_index(2026);x=pd.DataFrame({'timestamp':idx,'demand_kwh':1.});self.s['demand']='actual';f={'demand':upload(x)}
        r=compute(self.s,f);old=source_signature(self.s,f);self.s['capacity']=800.;self.assertEqual(old,source_signature(self.s,f));self.assertNotEqual(r.signature,signature(self.s,f));self.assertEqual(r.settings['capacity'],430.)
        x.demand_kwh=2.;self.assertNotEqual(old,source_signature(self.s,{'demand':upload(x)}))
    def test_graph_full_year(self):
        r=compute(self.s);x=power_frame(r.report);fig=time_navigation(operation_chart(x,x.timestamp,'date'),'2026-01-01','2026-01-11');self.assertEqual(len(fig.data[0].x),17520);self.assertTrue(fig.layout.xaxis.rangeslider.visible)
    def test_pdf_and_exports(self):
        r=compute(self.s);p=build_pdf(r);self.assertTrue(p.startswith(b'%PDF'));self.assertGreater(len(p),100000);self.assertEqual(len(pd.read_csv(BytesIO(r.output.to_csv(index=False).encode()))),17520);self.assertEqual(len(r.monthly),12);json.dumps(metadata(r),ensure_ascii=False)
    def test_raw_nedo_all(self):
        # Original data stay outside Git and review package; optional test source via env.
        root=os.getenv('NEDO_TEST_RAW');
        if not root:self.skipTest('Set NEDO_TEST_RAW to authorized original source directory')
        for label,region in REGION_NAMES.items():
            d=Path(root)/region;w=next(d.glob('hm*.csv'));t=next(d.glob('rm*.csv'))
            files={'nedo_weather':(w.name,w.read_bytes()),'nedo_tilted':(t.name,t.read_bytes())};self.s.update(pv='nedo_raw',region=label);p=prepare(self.s,files,{})
            self.assertAlmostEqual(p.frame.pv_kwh.sum(),200000,places=6)
            expected=pd.read_csv(ROOT/'data/pv_profiles'/f'{region}.csv').pv_weight.to_numpy()*200000
            np.testing.assert_allclose(p.frame.pv_kwh,expected,atol=1e-9,rtol=1e-10)
    def test_templates(self):
        for k,method,n in [('pv','weights',17520),('demand','actual',17520),('chp','profile',17520),('pv','hourly',8760)]:
            self.assertEqual(len(pd.read_csv(BytesIO(input_template(k,method,2026)))),n)

if __name__=='__main__':unittest.main()
