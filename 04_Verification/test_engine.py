import unittest
from engine import *
class Tests(unittest.TestCase):
    def test_pcs(self):
        r=simulate([0,100],[100,0],battery=Battery(100,50,0,1,0,1,1));self.assertEqual(r[0]['charge_kwh'],25);self.assertEqual(r[1]['discharge_kwh'],25)
    def test_efficiency(self):
        r=simulate([0,100],[20,0],battery=Battery(100,100,0,1,0,.95,.95));self.assertAlmostEqual(r[0]['soc_kwh'],19);self.assertAlmostEqual(r[1]['discharge_kwh'],18.05)
    def test_no_battery(self):
        r=simulate([5,2],[1,4],[2,0]);self.assertEqual([x['buy_kwh'] for x in r],[2,0]);self.assertEqual(r[1]['sell_kwh'],2)
    def test_soc_min(self):
        r=simulate([100],[0],battery=Battery(100,200,.3,1,.5,.95,.95));self.assertAlmostEqual(r[0]['discharge_kwh'],19);self.assertAlmostEqual(r[0]['soc_kwh'],30)
    def test_chp(self):self.assertAlmostEqual(sum(flat_chp(40,7200)),288000,places=4)
    def test_invalid(self):
        with self.assertRaises(ValueError):simulate([float('nan')],[0])
        with self.assertRaises(ValueError):check_timestamps(['2026-01-01 00:00','2026-01-01 01:00'])
    def test_hourly(self):self.assertEqual(sum(expand_hourly_energy([3,4])),7)
if __name__=='__main__':unittest.main()
