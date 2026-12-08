"""Bounded local sample history, without extra cloud requests or HA Recorder queries."""
from datetime import datetime, timedelta, timezone

RETENTION = timedelta(days=9)
TOLERANCE = timedelta(hours=2)
STALE_AFTER = timedelta(hours=24)
MAX_SAMPLES = 3200


def as_utc(value):
    """Return an aware UTC datetime, or None for invalid persisted data."""
    try:
        if isinstance(value, str):
            value = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if isinstance(value, datetime) and value.utcoffset() is not None:
            return value.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError):
        pass
    return None


def valid_level(value):
    return type(value) is int and 0 <= value <= 100


def clean_samples(rows, now):
    if not isinstance(rows, list):
        return []
    by_time = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        stamp = as_utc(row.get('time'))
        level = row.get('battery')
        if stamp is not None and now - RETENTION <= stamp <= now and valid_level(level):
            by_time[stamp] = level
    return [{'time': stamp.isoformat(), 'battery': by_time[stamp]}
            for stamp in sorted(by_time)[-MAX_SAMPLES:]]


def delta(samples, sample_time, level, interval):
    target = sample_time - interval
    candidates = [(as_utc(row['time']), row['battery']) for row in samples]
    candidates = [(stamp, old) for stamp, old in candidates
                  if stamp < sample_time and abs(stamp - target) <= TOLERANCE]
    if not candidates:
        return None
    stamp, old = min(candidates, key=lambda row: (abs(row[0] - target), row[0]))
    return level - old


def enrich_inventory(inventory, history, now):
    """Update history in place; return a new coordinator snapshot.

    Device timestamps and HA observation times are kept in separate series.
    Repeated or regressing device reports never become artificial new samples.
    """
    now = as_utc(now)
    if now is None:
        raise ValueError('UTC clock required')
    result = {}
    for serial, record in inventory.items():
        row = dict(record)
        reported = as_utc(row.get('report_time'))
        valid_report = reported is not None and reported <= now
        basis = 'device_report' if valid_report else ('cloud_observation' if reported is None else 'invalid_report')
        sample_time = reported if valid_report else now if basis == 'cloud_observation' else None
        age = now - reported if valid_report else None
        row.update(last_poll=now, history_basis=basis,
                   report_age=round(age.total_seconds() / 3600, 1) if age is not None else None,
                   freshness=('stale' if age >= STALE_AFTER else 'recent') if age is not None else ('undated' if reported is None else 'invalid_time'),
                   battery_delta_24h=None, battery_delta_7d=None, last_charging=None)
        device_history = history.setdefault(serial, {})
        if not isinstance(device_history, dict):
            device_history = history[serial] = {}
        # Prune both series, even if a device changes from undated to dated.
        for mode in ('device_report', 'cloud_observation'):
            series = device_history.get(mode)
            if not isinstance(series, dict):
                series = device_history[mode] = {}
            series['samples'] = clean_samples(series.get('samples'), now)
            charged = as_utc(series.get('last_charging'))
            series['last_charging'] = charged.isoformat() if charged is not None and charged <= now else None
        if sample_time is not None:
            series = device_history[basis]
            samples = series['samples']
            level = row.get('battery')
            newest = as_utc(samples[-1]['time']) if samples else None
            # A conflicting value at the same report timestamp is not trusted.
            accepted = sample_time >= now - RETENTION and (newest is None or sample_time > newest or
                        (sample_time == newest and valid_level(level) and samples[-1]['battery'] == level))
            if accepted and valid_level(level):
                if newest is None or sample_time > newest:
                    samples.append({'time': sample_time.isoformat(), 'battery': level})
                    series['samples'] = samples = samples[-MAX_SAMPLES:]
                # Compare to the latest report, not to the current wall clock.
                # A stale dated measurement cannot be a current battery balance.
                if age is None or age < STALE_AFTER:
                    row['battery_delta_24h'] = delta(samples, sample_time, level, timedelta(hours=24))
                    row['battery_delta_7d'] = delta(samples, sample_time, level, timedelta(days=7))
            charged = as_utc(series.get('last_charging'))
            if row.get('charging') is True and (charged is None or sample_time > charged):
                # For dated records, use the actual reported time; for SD7, only
                # the time HA observed the cloud flag (not a physical charge time).
                # A conflicting repeated sample must not assert a new charge.
                if newest is None or sample_time > newest or accepted:
                    charged = sample_time
                    series['last_charging'] = charged.isoformat()
            row['last_charging'] = charged
        result[serial] = row
    # Prune inactive devices too, while retaining their last known charging date.
    for serial in set(history) - set(inventory):
        if not isinstance(history[serial], dict):
            del history[serial]
            continue
        for series in history[serial].values():
            if isinstance(series, dict):
                series['samples'] = clean_samples(series.get('samples'), now)
    return result
