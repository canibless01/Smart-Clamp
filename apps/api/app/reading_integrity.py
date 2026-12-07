"""Bounded reading-chain checks. A local, unanchored chain is not metrology proof."""
import hashlib
import hmac
import base64,json
from .db import json_text, rows, one, reading_since, uuid_string, DomainError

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
    # The lookahead checks the link across page boundaries without exposing its content.
    broken_links = sum(newer['prev_hash'] != older['chain_hash'] for newer, older in zip(visible, records[1:LIMIT+1]))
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


def reading_integrity(c, actor, dev, cursor=None):
    since = reading_since(c, actor, dev);did=str(dev['id']);anchor_id=None;before_id=None;anchor_ref=None
    if cursor is not None:
        try:
            if not cursor or len(cursor)>1024:raise ValueError()
            data=json.loads(base64.b64decode(cursor+'='*(-len(cursor)%4),altchars=b'-_',validate=True))
            if set(data)!={'device','anchor','before'} or data['device']!=did:raise ValueError()
            anchor_ref=uuid_string(data['anchor']);before_ref=uuid_string(data['before'])
        except (ValueError,TypeError,UnicodeError,DomainError,KeyError):
            raise DomainError('invalid_cursor','This chain page reference is invalid or belongs to another device.')
        # A cursor is not authority: both references must remain inside the current access floor.
        references=rows(c,"""SELECT ch.id,ch.reading_id FROM usage_event_chain ch
          JOIN readings r ON r.id=ch.reading_id AND r.device_id=ch.device_id
          WHERE ch.device_id=:id AND ch.reading_id IN (CAST(:anchor AS uuid),CAST(:before AS uuid))
          AND (CAST(:since AS timestamptz) IS NULL OR (r.clock_quality='trusted' AND r.occurred_at_ms>=extract(epoch FROM CAST(:since AS timestamptz))*1000))""",id=dev['id'],anchor=anchor_ref,before=before_ref,since=since)
        positions={str(r['reading_id']):r['id'] for r in references}
        anchor_id=positions.get(str(anchor_ref));before_id=positions.get(str(before_ref))
        if anchor_id is None or before_id is None or before_id>anchor_id:raise DomainError('invalid_cursor','This chain page is no longer available within your access period.',404)
    entries = rows(c, """SELECT ch.id,ch.reading_id,ch.chain_hash,ch.prev_hash,r.import_mwh,r.occurred_at_ms
        FROM usage_event_chain ch JOIN readings r ON r.id=ch.reading_id AND r.device_id=ch.device_id
        WHERE ch.device_id=:id AND (CAST(:since AS timestamptz) IS NULL OR
          (r.clock_quality='trusted' AND r.occurred_at_ms>=extract(epoch FROM CAST(:since AS timestamptz))*1000))
        AND (CAST(:anchor AS bigint) IS NULL OR ch.id<=:anchor)
        AND (CAST(:before AS bigint) IS NULL OR ch.id<:before)
        ORDER BY ch.id DESC LIMIT :limit""", id=dev['id'], since=since, anchor=anchor_id,before=before_id,limit=LIMIT+1)
    unchained = rows(c, """SELECT r.id FROM readings r WHERE r.device_id=:id
        AND (CAST(:since AS timestamptz) IS NULL OR (r.clock_quality='trusted' AND r.occurred_at_ms>=extract(epoch FROM CAST(:since AS timestamptz))*1000))
        AND NOT EXISTS (SELECT 1 FROM usage_event_chain ch WHERE ch.reading_id=r.id AND ch.device_id=r.device_id)
        LIMIT 1""", id=dev['id'], since=since)
    result=summarize(entries, since is not None, bool(unchained));next_cursor=None
    if len(entries)>LIMIT:
        payload={'device':did,'anchor':str(anchor_ref or entries[0]['reading_id']),'before':str(entries[LIMIT-1]['reading_id'])}
        next_cursor=base64.urlsafe_b64encode(json.dumps(payload,separators=(',',':')).encode()).decode().rstrip('=')
    result['next_cursor']=next_cursor
    result['qualification']='Only this page was checked, not the entire chain. The chain has no independent head anchor; it cannot prove completeness, detect all deletions or certify measurement accuracy.'
    return result
