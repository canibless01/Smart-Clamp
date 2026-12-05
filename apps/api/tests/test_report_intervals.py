"""Report aggregates never promote untrusted or overlapping data into measured totals."""
import unittest
from app.report_intervals import aggregate_fields, summarize_readings


class ReportIntervals(unittest.TestCase):
    def reading(self, start, end, amount=10, **extra):
        return {'id': str(end), 'accounting_quality': 'measured', 'quality': 'valid',
                'clock_quality': 'trusted', 'interval_start_ms': start,
                'occurred_at_ms': end, 'consumed_mwh': amount, **extra}

    def test_empty_zero_and_adjacent(self):
        self.assertIsNone(summarize_readings([], 0, 100)['measured_consumption_mwh'])
        zero = summarize_readings([self.reading(0, 20, 0)], 0, 100)
        self.assertEqual((zero['measured_consumption_mwh'], zero['counter_interval_ms'], zero['consumption_status']), (0, 20, 'measured_intervals_only'))
        adjacent = summarize_readings([self.reading(20, 40, 3), self.reading(0, 20, 2)], 0, 100)
        self.assertEqual((adjacent['measured_consumption_mwh'], adjacent['counter_interval_ms']), (5, 40))

    def test_nested_overlap_is_unavailable_even_when_total_duration_is_short(self):
        # Checking only adjacent end times misses the last interval inside the first.
        records = [self.reading(0, 50), self.reading(10, 20), self.reading(30, 40)]
        result = summarize_readings(records, 0, 1000)
        self.assertEqual(result['consumption_status'], 'overlapping_intervals')
        self.assertIsNone(result['measured_consumption_mwh'])
        self.assertIsNone(result['counter_interval_ms'])
        self.assertEqual(result['eligible_intervals'], 3)
        self.assertIsNone(aggregate_fields(2, 20, 101, False, 100)['counter_interval_ms'])

    def test_untrusted_invalid_and_crossing_intervals_do_not_count(self):
        records = [self.reading(0, 10, clock_quality='estimated'),
                   self.reading(10, 20, quality='invalid'),
                   self.reading(20, 30, accounting_quality='unavailable'),
                   self.reading(-1, 40), self.reading(50, 100)]
        result = summarize_readings(records, 0, 100)
        self.assertEqual(result['eligible_intervals'], 0)
        self.assertEqual(result['consumption_status'], 'unavailable')
        self.assertIsNone(result['measured_consumption_mwh'])
        self.assertEqual(result['counter_interval_ms'], 0)


if __name__ == '__main__':
    unittest.main()
