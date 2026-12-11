import json
from pathlib import Path
import unittest

import pandas as pd

from evaluate import baseline, features, score


class BenchmarkTests(unittest.TestCase):
    def test_features_need_only_booking_inputs(self):
        trip = pd.DataFrame(dict(pickup_datetime=pd.to_datetime(['2016-06-05 13:00']),
                                 pickup_latitude=[40.75], pickup_longitude=[-73.98],
                                 dropoff_latitude=[40.76], dropoff_longitude=[-73.98]))
        x = features(trip)
        self.assertAlmostEqual(x.km.iloc[0], 1.112, places=3)
        self.assertEqual(x.weekday.iloc[0], 6)
        pd.testing.assert_frame_equal(x, features(trip.assign(trip_duration=99)))

    def test_reference_median_and_fallback(self):
        x = pd.DataFrame(dict(km=[1.2,1.3,5], hour=[9,9,8], weekday=[1,2,6]))
        y = pd.Series([100,200,500])
        z = pd.DataFrame(dict(km=[1.1,9], hour=[9,1], weekday=[0,5]))
        self.assertEqual(baseline(x,y,z).tolist(), [150,200])

    def test_five_minutes_is_inclusive(self):
        s = score(pd.DataFrame(dict(error=[0,5,7],reference=[1,2,3])))
        self.assertEqual((s['within5'],s['mae']), (66.67,4))

    def test_published_segments_reconcile(self):
        data = json.loads(Path('metrics.json').read_text())
        total = data['all']
        for groups in (data['distance'], data['all_days']['hourly'],
                       [data['weekdays']['total'],data['weekends']['total']]):
            self.assertEqual(sum(g['n'] for g in groups), total['n'])
            for metric in ('mae','baseline','within5'):
                avg = sum(g[metric]*g['n'] for g in groups)/total['n']
                self.assertAlmostEqual(avg, total[metric], delta=.011)
        self.assertEqual(len(data['all_days']['hourly']), 24)


if __name__ == '__main__':
    unittest.main()
