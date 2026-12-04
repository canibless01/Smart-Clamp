import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from prepare_firmware_config import prepare
class FirmwareConfig(unittest.TestCase):
 def inputs(self):
  return ({'device_id':'qa-device','board':'nodemcuv2','profile':'house_full','telemetry_key_hex':'11'*32,'command_key_hex':'22'*32}, {'api_origin':'https://api.example.com','wifi_ssid':'qa','wifi_password':'','tls_ca_pem':'-----BEGIN CERTIFICATE-----\nqa'})
 def test_prototype_defaults_do_not_assert_calibration_or_enable_outputs(self):
  c=prepare(*self.inputs());self.assertFalse(c['prototype']['adc_input_verified']);self.assertFalse(c['prototype']['bench_output_enabled']);self.assertIsNone(c['prototype']['amperes_per_adc_rms']);self.assertFalse(c['commissioned']);self.assertFalse(c['ota_qualified'])
 def test_identity_and_hardware_qualification_cannot_be_overridden(self):
  for patch in ({'board':'esp32dev'},{'command_key_hex':'33'*32},{'ota_qualified':True}):
   b,n=self.inputs()
   with self.assertRaises(ValueError):prepare(b,{**n,**patch})
 def test_invalid_calibration_and_unbounded_pulses_are_rejected(self):
  for p in ({'amperes_per_adc_rms':0},{'current_limit_a':float('nan')},{'bench_pulse_ms':1001},{'bench_pulse_ms':True},{'adc_input_verified':1},{'unknown':True}):
   b,n=self.inputs()
   with self.assertRaises(ValueError):prepare(b,{**n,'prototype':p})
 def test_prototype_profile_and_api_origin_are_restricted(self):
  b,n=self.inputs()
  with self.assertRaises(ValueError):prepare({**b,'profile':'transformer'},n)
  with self.assertRaises(ValueError):prepare(b,{**n,'api_origin':'https://api.example.com/api/v1'})

 def test_channel_manifest_version_is_explicit_and_bounded(self):
  b,n=self.inputs();self.assertEqual(prepare(b,n)['channel_manifest_version'],1)
  self.assertEqual(prepare(b,{**n,'channel_manifest_version':2})['channel_manifest_version'],2)
  for version in (0,-1,True,1.5,2147483648):
   with self.assertRaises(ValueError):prepare(b,{**n,'channel_manifest_version':version})
