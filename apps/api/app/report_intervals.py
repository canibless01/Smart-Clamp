"""Conservative aggregation of measured report intervals; no gap filling."""


def aggregate_fields(count, energy, covered, overlapping, period_ms):
    """Format aggregates consistently for manual and scheduled signed reports."""
    conflict = bool(overlapping) or (covered is not None and covered > period_ms)
    return {
        'measured_consumption_mwh': None if conflict or not count else int(energy),
        'counter_interval_ms': None if conflict else int(covered or 0),
        'consumption_status': 'overlapping_intervals' if conflict else 'measured_intervals_only' if count else 'unavailable',
        'eligible_intervals': count,
    }


def summarize_readings(readings, start_ms, end_ms):
    eligible = [r for r in readings if r['accounting_quality'] == 'measured'
                and r['quality'] == 'valid' and r['clock_quality'] == 'trusted'
                and r['interval_start_ms'] is not None
                and start_ms <= r['interval_start_ms'] < r['occurred_at_ms'] < end_ms]
    eligible.sort(key=lambda r: (r['interval_start_ms'], r['occurred_at_ms'], str(r['id'])))
    prior_end = None
    overlap = False
    for row in eligible:
        if prior_end is not None and row['interval_start_ms'] < prior_end:
            overlap = True
        prior_end = max(prior_end, row['occurred_at_ms']) if prior_end is not None else row['occurred_at_ms']
    return aggregate_fields(len(eligible), sum(r['consumed_mwh'] for r in eligible),
                            sum(r['occurred_at_ms'] - r['interval_start_ms'] for r in eligible),
                            overlap, end_ms - start_ms)
