import importlib.util
import json
from pathlib import Path
from datetime import datetime
import unittest

spec = importlib.util.spec_from_file_location('parser', Path(__file__).parents[1] / 'custom_components/ezviz_monitor/parser.py')
parser = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parser)


def fixture(name, level, stamp='', status=0, source=0, kind=3):
    return {'deviceInfos': {'name': name}, 'STATUS': {'powerRemaining':level,'powerStatus':status},
            'optionals':{'BatteryDetails':json.dumps([{'chargingType':source,'remain':level,'status':status,'reportTime':stamp,'type':kind,'capacity':0}])}}


class TestParser(unittest.TestCase):
    def test_user_sample(self):
        data = parser.parse_inventory({'A':fixture('Visio entrée',95,'2026-12-08T12:42:22.000+01:00'), 'B':fixture('SD7',94,kind=1)})
        self.assertEqual(data['A']['battery'],95)
        self.assertEqual(data['A']['prefix'],'ezviz_ep3x_pro')
        self.assertEqual(data['A']['report_time'],datetime.fromisoformat('2026-12-08T12:42:22+01:00'))
        self.assertEqual(data['A']['charge_state'],'not_charging')
        self.assertIs(data['A']['charging'],False)
        self.assertEqual(data['A']['source'],'power_adapter')
        self.assertEqual(data['B']['battery'],94)
        self.assertEqual(data['B']['prefix'],'ezviz_sd7')
        self.assertIsNone(data['B']['report_time'])
    def test_charging_solar(self):
        result=parser.parse_inventory({'A':fixture('SD7',67,status=1,source=1)})['A']
        self.assertIs(result['charging'],True)
        self.assertEqual(result['source'],'solar')
    def test_full(self):
        result=parser.parse_inventory({'A':fixture('SD7',100,status=2)})['A']
        self.assertEqual(result['charge_state'],'full')
        self.assertIs(result['charging'],False)
    def test_fault_unknown_charging(self):
        self.assertIsNone(parser.parse_inventory({'A':fixture('SD7',20,status=4)})['A']['charging'])
    def test_missing_no_fake_zero(self):
        self.assertEqual(parser.parse_inventory({'A':{'deviceInfos':{'name':'SD7'}}}),{})
        result=parser.parse_inventory({'A':fixture('SD7',None,status=0)})['A']
        self.assertIsNone(result['battery'])
    def test_real_zero(self):
        self.assertEqual(parser.parse_inventory({'A':fixture('SD7',0)})['A']['battery'],0)
    def test_bad_values(self):
        result=parser.parse_inventory({'A':fixture('SD7',101,status=9,source=5)})['A']
        for k in ('battery','charging','charge_state','source','report_time'):
            self.assertIsNone(result[k])
    def test_missing_timestamp(self):
        result=parser.parse_inventory({'A':fixture('SD7',90,'2026-12-08T12:00:00')})['A']
        self.assertIsNone(result['report_time'])
    def test_inconsistent_timestamp(self):
        raw=fixture('SD7',90,'2026-12-08T12:00:00+01:00')
        raw['STATUS']['powerRemaining']=91
        self.assertIsNone(parser.parse_inventory({'A':raw})['A']['report_time'])
    def test_multiple_batteries(self):
        raw=fixture('SD7',90)
        raw['optionals']['BatteryDetails']=[{'remain':90,'reportTime':'2026-12-08T12:00:00+01:00'},{'remain':80}]
        self.assertIsNone(parser.parse_inventory({'A':raw})['A']['report_time'])
    def test_wifi(self):
        raw=fixture('SD7',90)
        raw['STATUS'].update(wifiSignal=88,wifiSsid='Cudy-Entree')
        result=parser.parse_inventory({'A':raw})['A']
        self.assertEqual(result['wifi_signal'],88)
        self.assertEqual(result['wifi_ssid'],'Cudy-Entree')
    def test_wifi_section_actual_key(self):
        raw=fixture('Visio entrée',95)
        raw['WIFI']={'signal':'88','ssid':'Cudy-Entree'}
        result=parser.parse_inventory({'A':raw})['A']
        self.assertEqual(result['wifi_signal'],88)
        self.assertEqual(result['wifi_ssid'],'Cudy-Entree')
    def test_wifi_generic_signal_not_used(self):
        raw=fixture('SD7',94)
        raw['STATUS']['signal']=88
        self.assertIsNone(parser.parse_inventory({'A':raw})['A']['wifi_signal'])
    def test_wifi_zero(self):
        raw=fixture('SD7',94)
        raw['WIFI']={'signal':0,'ssid':'wifi'}
        self.assertEqual(parser.parse_inventory({'A':raw})['A']['wifi_signal'],0)
    def test_wifi_invalid(self):
        raw=fixture('SD7',94)
        raw['WIFI']={'signal':200,'ssid':'wifi'}
        self.assertIsNone(parser.parse_inventory({'A':raw})['A']['wifi_signal'])
    def test_malformed_json(self):
        raw=fixture('SD7',90)
        raw['optionals']['BatteryDetails']='[broken'
        self.assertEqual(parser.parse_inventory({'A':raw})['A']['battery'],90)
    def test_inventory_type(self):
        with self.assertRaises(ValueError):
            parser.parse_inventory([])

if __name__ == '__main__': unittest.main()
