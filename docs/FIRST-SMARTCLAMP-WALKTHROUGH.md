# First SmartClamp: existing prototype first, production target separately

Owner confirmed on 4 December 2026: start with the working ESP8266/NodeMCU + ZMCT103C + ordinary relay prototype; keep the ESP32/SCT-013/ZMPT101B/latching-relay production target supportable too. Confirmed low-voltage mapping: ZMCT103C OUT→A0, relay IN→D1 (GPIO5), 5V supply/common GND; switched contacts remain unused. ADC input range and calibration still require verification. Do not mix the two boards’ pin maps or coil behavior.

## What stays the same

The website uses logical channels and a common authenticated message contract, not user-configured Blynk virtual pins. Board-specific firmware reads the sensor, supplies measurements to that contract and handles its own actuator type. The `prototype_nodemcu` PlatformIO environment now builds the ESP8266 sampler/transport separately; production environments remain ESP32. A working older Blynk prototype does not qualify the new production sensor/actuator adapters. Calibration remains measured, never copied from the old placeholder factor.

## Factory/installer steps

1. **Keep the tested prototype.** Record exact board, current input, relay input/active level, power connections and working sketch/calibration. Use the confirmed A0/D1 mapping above, not the conflicting older image. No additional production parts need be purchased merely to identify this existing prototype.
2. **Prepare the cloud.** Apply/check migrations through 056. Configure and run Auth, the API/proxy and worker with their actual private runtime settings. A demo browser page alone does not run those services. Real payment providers are not needed merely to prove the first signed-current telemetry round trip.
3. **Create an individual identity.** The existing `tools/provision_device.py` registers one factory device (`--board esp32dev` or `--board nodemcuv2`), separate telemetry/command keys and a private bundle; it does not commission hardware. The NodeMCU target uses the same signed identity contract and explicitly declines ESP32 OTA. Never put server/database/merchant secrets on a device or compile one shared fleet secret into firmware.
4. **Issue an owner claim code.** The existing staff claim-code endpoint creates a one-time private code for that device. The printed public serial/device ID is separate from this claim secret. Put the claim secret in protected packaging/QR; do not expose the device signing keys. Current code is a high-entropy claim string, not a short guessable six-digit PIN.
5. **Provision network and flash.** Give the device the correct API origin, CA trust and network details. Wi-Fi is sufficient for the first prototype. GSM/APN and RS485/ESP-NOW are separate production topology integrations. Upload the selected board’s firmware and private per-device configuration; an ESP32 binary is not an ESP8266 binary.
6. **Connect sensor firmware.** The NodeMCU sampler now feeds the signed transport; ADC verification, calibration and server commissioning permission are still required. If only the ZMCT current sensor is fitted, current may be available while voltage, real watts and energy remain unknown. Do not insert an assumed mains voltage or pretend apparent power is measured real watts. Retain the tested ordinary-relay driver for this prototype; the latching production relay needs its own driver/feedback path.
7. **Prove actual operation.** Validate real sensor readings, signed timestamps/sequences, offline retry/recovery and the driver/feedback. Commission only the tested capability. Present ESP32 firmware rejects physical actions and reports uncalibrated data until this integration is completed; changing a Boolean qualification flag is not a substitute.

## Customer experience

1. Sign up/log in and complete the required profile/consent.
2. For the first home device, open `/devices/link` and enter/scan the one-time code. It assigns the registered device to the account. In shared housing the landlord assigns the room device and the tenant joins that room; a tenant is not given ownership of someone else’s hardware by knowing its public ID.
3. The already-provisioned device connects through Wi-Fi or the selected gateway. Entering a code does not supply network credentials or make an unpowered device online. The site shows linking, installation and online state separately.
4. Sensor readings arrive automatically in the authorised dashboard; the customer never maps V0/V1 pins. Missing channels stay grey/—. Monitoring-only hardware shows no unsupported power switch.
5. A power action is authorised, recorded pending and sent to the device. Only its signed genuine feedback confirms the reported state. GPIO output state and actual contact/mains state are different; without a real feedback path the UI must not claim verified physical switching.
6. Test power loss, network loss, device restart, duplicate/replayed messages and another account’s denied access before calling the device connected end to end.

## Existing prototype versus production additions

The prototype cost baseline is one NodeMCU/ESP8266 board, one ZMCT103C current-sensor module, one ordinary relay module, the existing suitable supply/USB lead, breadboard and jumpers. Their exact tested ratings, ADC conditioning, active level and wiring still need to be read from the owner’s build; this document supplies no new wiring instructions. Production additionally selects the voltage front end, CT ranges, latching driver/auxiliary feedback, qualified supply/protection/enclosure, modem/uplink/bus and retention/hold-up according to the reference BOM. Some support parts are already integrated into purchased modules and must not be charged twice.

## First NodeMCU build

Use `--board nodemcuv2 --profile house_full` with the provisioning tool. Prepare the private device.json using tools/prepare_firmware_config.py. From firmware/, build `pio run -e prototype_nodemcu` and the initial filesystem image with `pio run -e prototype_nodemcu -t buildfs`. Flash only the confirmed board/port and matching filesystem; never overwrite an operational device filesystem containing queued evidence. Network config needs actual API origin/CA/Wi-Fi, and prototype settings default to sensing/output disabled until verified. There is no Blynk token in this build. Start by verifying signed heartbeats; this is not a household relay-control acceptance test.

## Declared channels

The NodeMCU queues a signed config manifest for current_a (A, with explicit local calibration status) and heartbeat before generating new telemetry. It declares no measured voltage, real power, cumulative energy or observed relay state. The existing dashboard uses this declaration to choose voltage/current instruments. A declaration describes channels; it never grants commissioning, electrical qualification or control permissions.

`channel_manifest_version` defaults to 1 in the private configuration. Increase it whenever changing the declaration or its calibration reference; the server rejects conflicting content at the same version. Repeating the same declaration after a restart is accepted. Queued declarations retain their original signed contents. Do not overwrite operational LittleFS merely to change this value: field configuration delivery remains a separate unfinished workflow.

## Installer setup evidence

Open an assigned work order under `/portal/jobs/<id>` and use Device setup evidence. It shows the latest accepted signed heartbeat receipt time, allowlisted reported ADC/calibration/waveform/contact-feedback/measurement-permission flags, raw RMS and the stored channel declaration. Unknown is not false or zero; older reports are labelled last recorded and lose the active light. The API checks work-order scope before reading diagnostics and never returns the full packet, network password or customer finance data. Refresh loads new committed evidence. This view does not commission a device, approve a calibration or authorise relay actuation.

Raw ADC RMS travels as integer `diagnostics.adc_rms_millicounts` (1,000 = one ADC count), because SC1 signed messages forbid floats. The operator API converts valid integer values to display counts. Signed transport proves the sender identity; it does not independently prove sensor accuracy.
