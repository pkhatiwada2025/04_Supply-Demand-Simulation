"""Presentation regression checks, no customer data required."""
import unittest
import math
import pandas as pd
from engine import Battery, simulate
from reporting import report_frame, monthly_report, average_profile, power_frame, SUPPLY
from ui import operation_chart, supply_chart, soc_chart

class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.out=pd.DataFrame(simulate([5,10,2,6],[1,15,1,2],[2,0,1,0],Battery(10,10,0,1,.5,.95,.95)))
        self.out.insert(0,'timestamp',pd.date_range('2026-01-31 23:00',periods=4,freq='30min'))
        self.x=report_frame(self.out)
    def test_engine_output_not_modified(self):
        pd.testing.assert_frame_equal(self.x[self.out.columns],self.out)
        self.assertNotIn('self_kwh',self.out.columns)
    def test_supply_reconciles(self):
        for x in [self.x,monthly_report(self.x),average_profile(self.x),power_frame(self.x)]:
            self.assertLess((x[SUPPLY].sum(axis=1)-x.demand_kwh).abs().max(),1e-9)
    def test_power_and_soc_units(self):
        p=power_frame(self.x)
        pd.testing.assert_series_equal(p.demand_kwh,self.x.demand_kwh*2)
        pd.testing.assert_series_equal(p.soc_kwh,self.x.soc_kwh)
        pd.testing.assert_series_equal(p.soc_pct,self.x.soc_pct)
    def test_monthly(self):
        m=monthly_report(self.x)
        self.assertEqual(len(m),2);self.assertAlmostEqual(m.demand_kwh.sum(),self.x.demand_kwh.sum())
        self.assertAlmostEqual(m.soc_kwh.iloc[-1],self.x.soc_kwh.iloc[-1])
        self.assertEqual(m.peak_demand_kw.max(),20)
    def test_demo_regression(self):
        idx=pd.date_range('2026-01-01',periods=17520,freq='30min');h=idx.hour+idx.minute/60
        out=pd.DataFrame(simulate([20+10*(8<=v<18) for v in h],[35*max(0,math.sin(math.pi*(v-6)/12)) for v in h],battery=Battery(120,60,.3,1,.5,.95,.95)))
        self.assertAlmostEqual(out.demand_kwh.sum(),423400,places=1)
        self.assertAlmostEqual(out.generation_kwh.sum(),194908.8,delta=.06)
        self.assertAlmostEqual(out.buy_kwh.sum(),229440.2,delta=.06)
        self.assertAlmostEqual(out.sell_kwh.sum(),0,places=6)
        self.assertAlmostEqual(out.loss_kwh.sum(),973.07,delta=.01)
        self.assertAlmostEqual(out.soc_kwh.iloc[-1],36,places=6)
    def test_chart_construction(self):
        a=average_profile(self.x); m=monthly_report(self.x); p=power_frame(self.x)
        figs=[operation_chart(a,a.index.tolist()),supply_chart(a,a.index.tolist()),supply_chart(m,m.index.strftime('%Y-%m').tolist(),monthly=True),operation_chart(p,p.timestamp,kind='date'),supply_chart(p,p.timestamp,kind='date'),soc_chart(p)]
        for f in figs:self.assertTrue(f.to_json());self.assertGreater(len(f.data),0)
        self.assertEqual(figs[0].layout.yaxis.title.text,'kW');self.assertEqual(figs[0].layout.yaxis2.title.text,'kWh');self.assertEqual(figs[2].layout.yaxis.title.text,'kWh')

if __name__=='__main__':unittest.main()
