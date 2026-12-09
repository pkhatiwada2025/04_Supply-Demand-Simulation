"""V0.3a adapter, orchestration, validation and snapshot tests (no Streamlit)."""
import unittest
from copy import deepcopy
from io import BytesIO
import numpy as np
import pandas as pd
from profiles import annual_index, scale_weights, pv_profile, demand_profile, chp_profile, validate_frame, template_csv, is_full_year
from simulation import DEFAULTS, prepare, compute, make_battery, metadata, signature
from input_methods import missing_methods

class ProfileTests(unittest.TestCase):
    def test_nonleap_and_leap(self):
        for year,n in [(2026,17520),(2028,17568)]:
            idx=annual_index(year);self.assertEqual(len(idx),n)
            self.assertEqual(str(idx[0]),f'{year}-01-01 00:00:00');self.assertEqual(str(idx[-1]),f'{year}-12-31 23:30:00')
            for f,total in [(demand_profile,500000),(pv_profile,200000),(chp_profile,288000)]:
                w=f(idx,total);self.assertTrue(np.isfinite(w).all());self.assertTrue((w>=0).all());self.assertAlmostEqual(w.sum(),total,places=7)
    def test_pv_night(self):
        idx=annual_index(2026);w=pv_profile(idx,200000)
        self.assertTrue((w[(idx.hour<6)|(idx.hour>=18)]==0).all())
    def test_demand_patterns(self):
        idx=annual_index(2026);a=demand_profile(idx,500000);b=demand_profile(idx,500000,'constant')
        self.assertAlmostEqual(a[16]/a[0],1.5);self.assertEqual(b.min(),b.max())
    def test_zero_and_invalid(self):
        self.assertEqual(scale_weights(0,[0,0]).sum(),0)
        for total,weights in [(-1,[1]),(float('nan'),[1]),(1,[0]),(1,[-1]),(1,[float('nan')])]:
            with self.assertRaises(ValueError):scale_weights(total,weights)
    def test_template_and_missing_chp(self):
        x=pd.read_csv(BytesIO(template_csv('combined'))).drop(columns=['chp_kwh']);y=validate_frame(x)
        self.assertEqual(len(y),48);self.assertEqual(y.chp_kwh.sum(),0);self.assertFalse(is_full_year(y))
        for k,n in [('pv_hourly',24),('pv_30min',48),('demand_30min',48),('chp_30min',48)]:
            self.assertEqual(len(pd.read_csv(BytesIO(template_csv(k)))),n)
    def test_invalid_input(self):
        x=pd.read_csv(BytesIO(template_csv('combined')))
        for bad in [x.iloc[0:0],x.drop(index=1),x.drop(columns='pv_kwh'),x.assign(demand_kwh=-1),x.assign(pv_kwh=float('nan')),x.assign(timestamp='2026-01-01 00:00')]:
            with self.assertRaises(ValueError):validate_frame(bad)

class SimulationTests(unittest.TestCase):
    def setUp(self):self.s=deepcopy(DEFAULTS)
    def test_battery_definition(self):
        b,policy=make_battery(self.s)
        self.assertAlmostEqual(b.capacity,412.8);self.assertAlmostEqual(b.capacity*(b.maximum-b.minimum),371.52);self.assertAlmostEqual(b.capacity*b.initial,206.4)
        self.s.update(minimum=60.,maximum=90.);self.assertEqual(make_battery(self.s)[0].initial,.6)
        self.s.update(minimum=0.,maximum=40.);self.assertEqual(make_battery(self.s)[0].initial,.4)
        self.s.update(minimum=80.,maximum=70.)
        with self.assertRaises(ValueError):make_battery(self.s)
    def test_annual_run_and_snapshot(self):
        r=compute(self.s)
        self.assertEqual(len(r.output),17520);self.assertAlmostEqual(r.output.demand_kwh.sum(),500000);self.assertAlmostEqual(r.output.pv_kwh.sum(),200000);self.assertAlmostEqual(r.output.chp_kwh.sum(),288000)
        self.assertTrue(all(abs(v)<1e-6 for v in r.checks.values()));self.assertIsNotNone(r.comparison)
        self.s['capacity']=1000.;self.assertEqual(r.settings['capacity'],430.);self.assertNotEqual(r.signature,signature(self.s));self.assertEqual(metadata(r)['settings']['capacity'],430.)
        r2=compute(self.s);self.assertAlmostEqual(r2.battery.capacity,960.);self.assertNotEqual(r2.signature,r.signature)
    def test_no_battery(self):
        self.s['battery_enabled']=False;r=compute(self.s)
        self.assertEqual(r.battery.capacity,0);self.assertEqual(r.output.charge_kwh.sum(),0);self.assertEqual(r.output.discharge_kwh.sum(),0);self.assertIsNone(r.comparison)
    def test_zero_generation_and_demand(self):
        self.s.update(pv='none',chp='none',annual_demand=0.,battery_enabled=False);r=compute(self.s)
        self.assertEqual(r.output[['generation_kwh','buy_kwh','sell_kwh','demand_kwh']].to_numpy().sum(),0)
    def test_unsupported_is_blocked(self):
        self.s['pv']='regional';self.assertTrue(missing_methods(self.s))
        with self.assertRaises(ValueError):prepare(self.s)
    def test_combined_partial(self):
        self.s['preset']='combined';r=compute(self.s,('sample.csv',template_csv('combined')))
        self.assertEqual(len(r.output),48);self.assertEqual(r.prepared.basis['period'],'入力期間のみ')
        self.s['import_chp']='flat'
        with self.assertRaises(ValueError):prepare(self.s,('sample.csv',template_csv('combined')))
    def test_demo_legacy_baseline(self):
        self.s.update(preset='demo',capacity=120.,factor=100.,pcs=60.,minimum=30.,maximum=100.)
        r=compute(self.s);self.assertAlmostEqual(r.output.buy_kwh.sum(),229440.2,delta=.06);self.assertAlmostEqual(r.output.loss_kwh.sum(),973.07,delta=.01)
    def test_priority_only_attribution(self):
        r=compute(self.s);self.s['allocation']='chp_first';q=compute(self.s)
        for k in ['buy_kwh','sell_kwh','soc_kwh','charge_kwh','discharge_kwh']:pd.testing.assert_series_equal(r.output[k],q.output[k])
        self.assertNotAlmostEqual(r.output.chp_direct_kwh.sum(),q.output.chp_direct_kwh.sum())

if __name__=='__main__':unittest.main()
