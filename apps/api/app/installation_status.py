"""Read-only, allowlisted bring-up evidence. Never grants commissioning or controls."""
from .db import one

def snapshot(c,device_id):
    manifest=one(c,'SELECT version,channels,calibration_version,updated_at FROM device_channel_manifests WHERE device_id=:id',id=device_id)
    packet=one(c,"""SELECT payload_bytes->'diagnostics' AS diagnostics,received_at,
        received_at BETWEEN now()-interval '180 seconds' AND now() AS recent
        FROM device_inbox WHERE device_id=:id AND payload_bytes->>'kind'='heartbeat'
        ORDER BY received_at DESC,id DESC LIMIT 1""",id=device_id)
    raw=packet['diagnostics'] if packet and isinstance(packet['diagnostics'],dict) else {}
    reported={key:raw.get(key) if type(raw.get(key)) is bool else None for key in
              ('adc_input_verified','calibrated','waveform_valid','contact_feedback','measurements_authorized')}
    rms=raw.get('adc_rms_millicounts')
    reported['adc_rms_counts']=rms/1000 if type(rms) is int and 0<=rms<=1023000 else None
    return {'manifest':dict(manifest) if manifest else None,'reported':reported,
            'received_at':packet['received_at'] if packet else None,'recent':bool(packet and packet['recent']),
            'source':'signed_device_heartbeat','qualification':'Device-reported diagnostics are not independent electrical qualification. Receipt time is server contact time, not the sensor sample time.'}
