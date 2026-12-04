# First SmartClamp: existing prototype first, production target separately

Owner confirmed on 4 December 2026: start with the working ESP8266/NodeMCU + ZMCT103C + ordinary relay prototype; keep the ESP32/SCT-013/ZMPT101B/latching-relay production target supportable too. Exact tested connections are being supplied by the owner. Do not mix the two boards’ pin maps or coil behavior.

## What stays the same

The website uses logical channels and a common authenticated message contract, not user-configured Blynk virtual pins. Board-specific firmware reads the sensor, supplies measurements to that contract and handles its own actuator type. ESP8266 is not yet a supported build target in this repository; the present PlatformIO targets are ESP32. A working older Blynk prototype does not mean the newly written ESP32 entry point contains the old sensor driver. The original working `.ino` is not in the current repository/history available here; use it to preserve tested pin mapping, sampling and calibration rather than guessing.

## Factory/installer steps

1. **Keep the tested prototype.** Record exact board, current input, relay input/active level, power connections and working sketch/calibration. The earlier image has conflicting pin labels. No additional production parts need be purchased merely to identify this existing prototype.
2. **Prepare the cloud.** Apply/check migrations through 056. Configure and run Auth, the API/proxy and worker with their actual private runtime settings. A demo browser page alone does not run those services. Real payment providers are not needed merely to prove the first signed-current telemetry round trip.
3. **Create an individual identity.** The existing `tools/provision_device.py` registers one factory ESP32 device, separate telemetry/command keys and a private bundle; it does not commission hardware. The ESP8266 port must retain the same identity contract while declaring its actual board/capabilities. Never put server/database/merchant secrets on a device or compile one shared fleet secret into firmware.
4. **Issue an owner claim code.** The existing staff claim-code endpoint creates a one-time private code for that device. The printed public serial/device ID is separate from this claim secret. Put the claim secret in protected packaging/QR; do not expose the device signing keys. Current code is a high-entropy claim string, not a short guessable six-digit PIN.
5. **Provision network and flash.** Give the device the correct API origin, CA trust and network details. Wi-Fi is sufficient for the first prototype. GSM/APN and RS485/ESP-NOW are separate production topology integrations. Upload the selected board’s firmware and private per-device configuration; an ESP32 binary is not an ESP8266 binary.
6. **Connect sensor firmware.** Port the proven current-reading loop to signed telemetry; calibration/quality must be explicit. If only the ZMCT current sensor is fitted, current may be available while voltage, real watts and energy remain unknown. Do not insert an assumed mains voltage or pretend apparent power is measured real watts. Retain the tested ordinary-relay driver for this prototype; the latching production relay needs its own driver/feedback path.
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
