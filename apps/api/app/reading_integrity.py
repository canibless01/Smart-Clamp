"""Bounded reading-chain checks. A local, unanchored chain is not metrology proof."""
import hashlib
import hmac
from .db import json_text, rows, reading_since

LIMIT = 100


def summarize(records, scoped, unchained):
    """Records are the newest visible entries, newest first, with one lookahead."""
    has_more = len(records) > LIMIT
    visible = records[:LIMIT]
    errors = 0
    for record in visible:
        previous = record['prev_hash'] or ''
        if not isinstance(previous, str):
            errors += 1
            continue
        expected = hashlib.sha256((previous + '|' + str(record['reading_id']) + '|' + json_text({
            'import_mwh': record['import_mwh'], 'occurred_at_ms': record['occurred_at_ms']
        })).encode()).hexdigest()
        actual = record['chain_hash']
        if not isinstance(actual, str) or len(actual) != 64 or not actual.isascii() or not hmac.compare_digest(actual, expected):
            errors += 1
    broken_links = sum(newer['prev_hash'] != older['chain_hash'] for newer, older in zip(visible, visible[1:]))
    if not visible:
        status = 'no_entries'
    elif errors or (broken_links and not scoped):
        status = 'mismatch'
    elif broken_links:
        # Entries outside the access floor can be interspersed in append order.
        status = 'inconclusive'
    else:
        status = 'consistent'
    return {'status': status, 'checked_entries': len(visible), 'has_more_visible_entries': has_more,
            'limited_access_period': bool(scoped), 'unchained_readings_present': bool(unchained),
            'starts_at_genesis': bool(visible and not has_more and not scoped and visible[-1]['prev_hash'] is None),
            'qualification': 'Only this bounded sample was checked. This chain has no independent head anchor; it cannot prove completeness, detect all deletions or certify measurement accuracy.'}


def reading_integrity(c, actor, dev):
    since = reading_since(c, actor, dev)
    # Restrict before returning anything, including unknown-time records for scoped access.
    entries = rows(c, """SELECT ch.reading_id,ch.chain_hash,ch.prev_hash,r.import_mwh,r.occurred_at_ms
        FROM usage_event_chain ch JOIN readings r ON r.id=ch.reading_id AND r.device_id=ch.device_id
        WHERE ch.device_id=:id AND (CAST(:since AS timestamptz) IS NULL OR
          (r.clock_quality='trusted' AND r.occurred_at_ms>=extract(epoch FROM CAST(:since AS timestamptz))*1000))
        ORDER BY ch.id DESC LIMIT :limit""", id=dev['id'], since=since, limit=LIMIT+1)
    unchained = rows(c, """SELECT r.id FROM readings r WHERE r.device_id=:id
        AND (CAST(:since AS timestamptz) IS NULL OR (r.clock_quality='trusted' AND r.occurred_at_ms>=extract(epoch FROM CAST(:since AS timestamptz))*1000))
        AND NOT EXISTS (SELECT 1 FROM usage_event_chain ch WHERE ch.reading_id=r.id AND ch.device_id=r.device_id)
        LIMIT 1""", id=dev['id'], since=since)
    return summarize(entries, since is not None, bool(unchained))
