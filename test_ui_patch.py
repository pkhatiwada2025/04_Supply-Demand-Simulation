import unittest
from copy import deepcopy
from engine import Battery
from simulation import DEFAULTS,compute,make_battery
from ui import COLORS,battery_diagram,supply_donut,comparison_html
from report_view import report_sections

class PresentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=compute(deepcopy(DEFAULTS))
    def test_battery_visual(self):
        b,_=make_battery(DEFAULTS)
        svg=battery_diagram(b)
        self.assertIn('DOD 90%',svg); self.assertIn('初期SOC 50%',svg)
        self.assertIn('初期SOC 70%',battery_diagram(Battery(100,50,.7,.9,.7)))
    def test_donut(self):
        fig=supply_donut(75,25); self.assertEqual(list(fig.data[0].values),[75,25]);self.assertIn('75.0%',fig.layout.annotations[0].text)
        self.assertIsNone(supply_donut(0,0));self.assertEqual(list(supply_donut(100,0).data[0].values),[100,0])
    def test_comparison(self):
        html=comparison_html([('Grid import',100,25,'kWh'),('Zero',0,0,'kW'),('Increase',10,20,'kWh')]);self.assertIn('width:25.000000%',html);self.assertIn('基準値0',html);self.assertIn('増加',html)
    def test_consistent_colors(self):
        self.assertEqual(COLORS['pv_kwh'],COLORS['pv_direct_kwh']); self.assertEqual(COLORS['chp_kwh'],COLORS['chp_direct_kwh'])
    def test_seven_report_groups(self):
        groups=report_sections(self.r);self.assertEqual(len(groups),7);self.assertTrue(all(rows for _,rows in groups));self.assertTrue(all('未計算' in val for _,rows in groups[4:] for _,val in rows));self.assertTrue(any('500,000.00' in v for _,v in groups[3][1]));self.assertTrue(any('371.52' in v for _,v in groups[2][1]))
    def test_zero_report(self):
        s=deepcopy(DEFAULTS);s.update(annual_pv=0.,annual_chp=0.,annual_demand=0.,battery_enabled=False);r=compute(s);groups=report_sections(r);self.assertTrue(any('対象外' in v for _,v in groups[3][1]));self.assertIsNone(r.comparison)

if __name__=='__main__':unittest.main()
