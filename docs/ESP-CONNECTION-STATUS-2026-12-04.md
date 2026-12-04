# What connects the website to the ESP — 4 December 2026

## Plain answer

There is an implemented communication contract and a real Wi-Fi/TLS commissioning agent, not just a graphical UI. **There is not yet complete production metering/relay firmware. Flashing the current build does not produce a working end-to-end SmartClamp.** The physical adapter integration remains major code and bench work, not an environment-variable step. No physical ESP/sensor/relay acceptance has been performed here.

## Equivalent of Blynk virtual pins

The site uses named datastreams, not Blynk `V0`/`V1` numbers. `contracts/datastreams.json` maps logical channels to the API/storage/widgets. These logical names are distinct from physical GPIO numbers.

| Logical channel | Meaning/source | Current boundary |
|---|---|---|
| `voltage_v` | `voltage_mv / 1000`, calibrated sensor/metrology | Backend/widget implemented; production sensor adapter not instantiated |
| `current_a` | `current_ma / 1000`, calibrated CT/metrology | Same boundary |
| `power_w` | `real_power_mw / 1000`, real metrology | Must not fabricate real watts from apparent power |
| `energy_kwh_cum` | `import_mwh / 1000000`, persistent cumulative energy | Cloud accounting/policy logic exists; physical persistent metrology unqualified |
| `relay_cmd` | Authenticated resident action → signed bounded command | Backend path and firmware verification exist; current firmware rejects actuation as hardware-unqualified |
| `relay_state_obs` | Signed receipt plus genuine auxiliary contact feedback | Receipt/backend/UI path exists; physical feedback adapter absent |
| `heartbeat`, `fw_version` | Device identity/connectivity/firmware record | Provisioned commissioning agent sends signed heartbeat/poll over Wi-Fi/TLS |
| `status_flags`, `outage_record` | Signed device signal/event | Backend exists; physical sensing/last-gasp integration unqualified |
| `ota_state` | Signed firmware offer/download/receipt | Agent path exists, gated by actual OTA qualification/rollback conditions; physical acceptance pending |
| Limits, schedules, budget and RSSI registry entries | Declared named configuration channels | Several entries explicitly have `available:false`; cloud APIs/reference policy logic do not mean the current board enforces them |

## Actual chain

Qualified sensor/ADC/AFE → calibrated sample/persistent counter → signed envelope with device/key identity and replay sequence → API inbox validation/storage → worker/accounting → authenticated live UI. User action → ownership/capability/authorization checks → signed command → device verification → real actuator driver → physical auxiliary feedback → signed receipt → UI confirmed state. The gateway must forward the original signed device identity, not pretend all rooms are one device.

`apps/api/app/datastreams.py`, `live_devices.py`, `prepaid.py`, `automation.py` and `firmware.py` implement server-side contracts. `firmware/include/cloud_agent.hpp` implements Wi-Fi/TLS provisioning, signed heartbeat/poll, durable retries and gated OTA. It deliberately emits `hardware_unqualified` for actuation/prepaid/automation. `firmware/src/main.cpp` does not instantiate production sensing/actuation/GSM/local-link adapters; the safety task refuses actuation. `hardware_config.hpp` has `HardwareQualified=false` and zero/unset calibration.

Host/native and C++/Python wire tests exercise policy, HMAC/signatures, replay, driver state machines and protocol compatibility. Compiling six ESP profiles is not proof of current sensor acquisition, modem connectivity, a working local bus or physical switching.

## What is still needed

Exact board/module, CT SKUs/output ratios, voltage front end/AFE, calibration method, mains/current/phase ratings, latching actuator coil and auxiliary feedback circuitry, power supply/hold-up/storage, modem model/operator/APN, RS485/ESP-NOW topology, pin map and optical meter protocol. Then implement/instantiate those adapters, validate non-blocking safety and recovery, provision per-device keys/CA/origin, complete commissioning and physically test the complete telemetry → UI → command → feedback chain.

The pin allocation and 75 ms/2 s coil timings are reference constants, not qualified wiring/driver settings. The legacy standalone `Protection` helper contains bench voltage/restore constants; it is not an approved site-specific protection configuration. Installation settings must stay within independently qualified electrical ratings. Never activate hardware merely by changing `HardwareQualified` to true.

## Site versus device credentials

The ESP needs its own device ID, separate telemetry/command keys, profile/config epochs, trusted CA/API origin and selected network credentials. It must not receive the Supabase database password, service-role key, merchant secret or OTA private signing key. The website does not connect a browser directly to a mains GPIO. SQL applies schema; the running API/workers and completed firmware are separate requirements.

## Added NodeMCU bench target

`prototype_nodemcu` now builds separately for the owner-confirmed A0/D1 prototype. It samples actual ADC windows, requires explicit input-voltage verification and measured calibration before amperage, and uses the common signed protocol. It never fabricates voltage/power/energy/contact feedback. Optional bounded low-voltage GPIO bench pulses remain unconfirmed physical state. This does not finish the ESP32 production HAL. See deployment/REAL-ACCOUNT-PILOT-2026-12-04.md.
