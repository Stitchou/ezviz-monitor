import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('history', Path(__file__).parents[1] / 'custom_components/ezviz_monitor/history.py')
history = importlib.util.module_from_spec(spec)
spec.loader.exec_module(history)

BASE = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.storage = {}

    def poll(self, at, level=95, stamp=True, charging=False, serial='A'):
        report = at if stamp is True else stamp if stamp is not False else None
        return history.enrich_inventory({serial: {'battery': level, 'report_time': report, 'charging': charging}}, self.storage, at)[serial]

    def test_initial_unknown_deltas(self):
        r = self.poll(BASE)
        self.assertIsNone(r['battery_delta_24h'])
        self.assertIsNone(r['battery_delta_7d'])
        self.assertIsNone(r['last_charging'])
        self.assertEqual(r['freshness'], 'recent')
        self.assertEqual(r['report_age'], 0)
        self.assertEqual(r['last_poll'], BASE)

    def test_daily_delta(self):
        self.poll(BASE, 94)
        r = self.poll(BASE + timedelta(hours=24), 96)
        self.assertEqual(r['battery_delta_24h'], 2)
        self.assertIsNone(r['battery_delta_7d'])

    def test_weekly_delta(self):
        self.poll(BASE, 94)
        r = self.poll(BASE + timedelta(days=7), 91)
        self.assertEqual(r['battery_delta_7d'], -3)

    def test_zero_real_delta(self):
        self.poll(BASE, 0)
        self.assertEqual(self.poll(BASE+timedelta(days=1),0)['battery_delta_24h'], 0)

    def test_sparse_missing_baseline(self):
        self.poll(BASE)
        self.assertIsNone(self.poll(BASE+timedelta(hours=19))['battery_delta_24h'])

    def test_tolerance(self):
        self.poll(BASE, 92)
        self.assertEqual(self.poll(BASE+timedelta(hours=25), 95)['battery_delta_24h'], 3)

    def test_duplicate_report_not_new(self):
        self.poll(BASE, charging=True)
        r=self.poll(BASE+timedelta(hours=6), stamp=BASE, charging=True)
        self.assertEqual(len(self.storage['A']['device_report']['samples']),1)
        self.assertEqual(r['last_charging'], BASE)
        self.assertEqual(r['report_age'],6)
        self.assertIsNone(r['battery_delta_24h'])

    def test_stale_report(self):
        self.poll(BASE)
        r=self.poll(BASE+timedelta(days=1), stamp=BASE)
        self.assertEqual(r['freshness'],'stale')
        self.assertIsNone(r['battery_delta_24h'])

    def test_undated_sd7_cloud_observations(self):
        self.poll(BASE,94,stamp=False)
        r=self.poll(BASE+timedelta(days=1),93,stamp=False)
        self.assertEqual(r['history_basis'],'cloud_observation')
        self.assertEqual(r['freshness'],'undated')
        self.assertIsNone(r['report_age'])
        self.assertEqual(r['battery_delta_24h'],-1)

    def test_no_mixing_timestamp_bases(self):
        self.poll(BASE,94,stamp=False)
        r=self.poll(BASE+timedelta(days=1),95)
        self.assertIsNone(r['battery_delta_24h'])
        self.assertEqual(r['history_basis'],'device_report')

    def test_last_charge_persistence(self):
        self.poll(BASE,charging=True)
        self.storage=json.loads(json.dumps(self.storage))
        r=self.poll(BASE+timedelta(hours=1))
        self.assertEqual(r['last_charging'],BASE)

    def test_last_charge_older_than_history(self):
        self.poll(BASE, charging=True)
        r=self.poll(BASE+timedelta(days=30))
        self.assertEqual(r['last_charging'],BASE)
        self.assertEqual(len(self.storage['A']['device_report']['samples']),1)

    def test_undated_charge_time_is_observation(self):
        r=self.poll(BASE,stamp=False,charging=True)
        self.assertEqual(r['last_charging'],BASE)
        self.assertEqual(r['history_basis'],'cloud_observation')

    def test_future_timestamp_invalid(self):
        r=self.poll(BASE,stamp=BASE+timedelta(hours=1),charging=True)
        self.assertEqual(r['freshness'],'invalid_time')
        self.assertIsNone(r['last_charging'])
        self.assertIsNone(r['report_age'])

    def test_regression_not_new(self):
        self.poll(BASE)
        r=self.poll(BASE+timedelta(hours=1),stamp=BASE-timedelta(hours=1),level=99,charging=True)
        self.assertIsNone(r['last_charging'])
        self.assertEqual(len(self.storage['A']['device_report']['samples']),1)

    def test_conflicting_repeat_not_new(self):
        self.poll(BASE)
        r=self.poll(BASE+timedelta(hours=1),stamp=BASE,level=99,charging=True)
        self.assertIsNone(r['last_charging'])
        self.assertEqual(len(self.storage['A']['device_report']['samples']),1)

    def test_missing_level(self):
        self.poll(BASE,level=None)
        self.assertEqual(self.storage['A']['device_report']['samples'],[])

    def test_separate_devices(self):
        self.poll(BASE,90,serial='A')
        self.poll(BASE,94,serial='B')
        r=self.poll(BASE+timedelta(days=1),95,serial='B')
        self.assertEqual(r['battery_delta_24h'],1)
        self.assertEqual(len(self.storage['A']['device_report']['samples']),1)

    def test_invalid_stored_sample(self):
        self.storage={'A': {'device_report': {'samples':[None, {'time':'bad','battery':95}, {'time':BASE.isoformat(),'battery':True}], 'last_charging':'bad'}}}
        r=self.poll(BASE+timedelta(days=1))
        self.assertIsNone(r['battery_delta_24h'])
        self.assertIsNone(r['last_charging'])

    def test_sample_bound(self):
        points=[{'time': (BASE+timedelta(seconds=i)).isoformat(),'battery':95} for i in range(history.MAX_SAMPLES+100)]
        cleaned=history.clean_samples(points,BASE+timedelta(hours=2))
        self.assertEqual(len(cleaned),history.MAX_SAMPLES)
        self.assertEqual(cleaned[-1],points[-1])

    def test_pruning_inactive(self):
        self.poll(BASE,serial='A')
        self.poll(BASE+timedelta(days=10),serial='B')
        self.assertEqual(self.storage['A']['device_report']['samples'],[])

if __name__ == '__main__': unittest.main()
