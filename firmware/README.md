# ESP32 firmware: safe commissioning + shared policy
Status: actual TLS commissioning agent plus tested portable core, **not complete production device firmware**. Provisioned Wi-Fi devices can send signed heartbeats/poll and use the qualified signed-OTA path. Never upload expecting production metering, prepaid enforcement, GSM, ESP-NOW/RS485 forwarding or relay operation. No metering/relay pin is actuated; measurement stays unavailable. See [exact provisioning/update steps](../docs/FIRMWARE-UPDATES.md).

Build: `cd firmware && pio run` with PlatformIO 6.1.18 (install in an external venv). Select `-e pole_gateway` etc. Serial: 115200. Native core tests are listed in root README. Target reference: classic dual-core ESP32 DevKit/ESP32-WROOM-32, not ESP8266, ESP32-C3 or an assumed universal ESP32 pinout. C++ Arduino framework runs safety task on core1, network task on core0. Hardware acceleration, TLS, secure boot and flash encryption require actual integrations/configuration, not just two tasks.

## One codebase, six products
| Profile | Metering | Local link | Uplink | Relay |
|---|---|---|---|---|
| transformer | transformer-rated CT + voltage; three-phase design must be specified if applicable | deployment-specific | GSM optional, otherwise engineered gateway | never |
| pole_gateway | two 100A-class CT channels + voltage | ESP-NOW peers | one cellular uplink | optional commissioned Pro |
| pole_device | same pole sensors | ESP-NOW gateway | forwarded | optional commissioned Pro |
| house_full | one room-rated CT + voltage | wired RS485 | Building Hub | mandatory hardware, disabled until commissioned |
| building_hub | no sensors | RS485 master | GSM | never |
| ir_reader | optical meter protocol, not CT | proposed LoRa or GSM fallback | selected after field test | never |

Single-home Pro is a capability variant of pole_gateway/pole_device, not a seventh physical role. A GSM modem is not needed in every unit. Device credentials belong to end devices even when another unit forwards packets. Gateways need per-device queues, acknowledgments and fair scheduling; hub is not a metering unit.

## Proposed pin allocation (not active in code)
For a classic esp32dev board only; physically verify before wiring. ADC1 avoids Wi-Fi/ADC2 conflict.
| Function | Proposed GPIO | Notes |
|---|---|---|
| CT1 | 34 | input-only; isolated conditioned analog, bias and burden per CT SKU |
| CT2 on pole | 35 | same; not needed by house |
| voltage waveform | 32 | ZMPT101B output must be conditioned to ADC-safe range |
| external Hall alert | 33 | voltage-compatible digital output |
| outage sense | 39 | input-only; external bias and isolated power-fail circuit |
| relay OPEN/CLOSE | 25 / 26 | transistor/H-bridge coil driver, never coil directly; reserved inactive |
| auxiliary relay feedback | 27 | isolated contact feedback, not inferred from command |
| modem UART RX/TX | 16 / 17 | classic WROOM reference; conflicts with some PSRAM boards |
| RS485 UART RX/TX/DE | 18 / 19 / 21 | external 3.3V transceiver and terminated bus |
| LED | 23 | series resistor; board-specific |

IR optical UART, LoRa SPI, modem PWRKEY and transformer multiphase ADC are intentionally unassigned until module/board confirmation. Do not connect RS485 and an IR receiver to an overlapping UART. Avoid boot strap pins and GPIO6–11 flash bus. Do not attach mains or unconditioned sensor outputs to ESP32. Qualified electrical design must cover isolation, protection, surge and enclosure; clip-on CT measurement does not make voltage/relay installation safe live work.

## Already implemented
Role capability matrix; calibrated-waveform true power/VA/PF computation; energy integration with explicit gap rejection; voltage bounds 180–250V; five-minute stable restore gate; command expiry/sequence/device/auth policy; commissioning and feedback gate. Host tests cover these. A successful policy decision never changes physical observed state by itself.

## Remaining implementation by dependency
1. Calibrated simultaneous acquisition/phase correction at measured sample rate, RMS over whole mains cycles, clipping/error detection; transformer phase arrangement. CT open-circuit protection and analog calibration are hardware work.
2. Latching-relay nonblocking bounded pulse driver using real coil specs and auxiliary feedback, interlocks/watchdog, protection persistence and reconnection hysteresis. No generic digitalWrite relay assumption.
3. Append-only flash/FRAM journal with CRC, wear budget, bounded queue, power-cut atomicity and durable acknowledgment; preserve energy/sequence across reset. Do not rewrite full EEPROM on every sample.
4. ESP-NOW encrypted provisioned peer addressing/channel management, packet authentication, fragmentation/dedupe/backpressure; RS485 master polling, framed length/address/sequence/payload/CRC, turnaround timing and collision-free slave responses. Gateway transport must never block safety task.
5. Modem adapter per actual SIM800/SIM7000 model, verified carrier band coverage and TLS capability, APN/proxy/cert trust, NITZ confidence and backoff. If modem TLS cannot meet policy, use a verified secure stack/appropriate modem, never disable verification. SMS fallback is notification only, not an unauthenticated control channel.
6. Device provisioning (unique ID/key, trusted peers, calibration, topology) through authenticated installer BLE, encrypted secret storage; trusted clock resync via gateway/hub. Secrets never printed or embedded in shared source.
7. Exact signed ingress/command contract, keyed HMAC constant-time verification of device+arguments+expiry+sequence; durable replay counter before pulse; separate signing keys/directions, rotation; server authorization and user step-up. Portable core's signatureValid argument is a policy test input, NOT cryptography.
8. Optical driver for approved meter model (DLMS/COSEM authorization and protocol framing), additional LoRa hardware and range test or GSM variant. Do not implement a fictional universal IR UART meter.
9. Signed OTA, rollback health checks and chunking for local links; actual secure boot/flash encryption provisioning and key recovery procedure. Disabling serial output is not secret protection.
10. Commission end-to-end backend queues/payment/control protocol in provider sandbox, then electrical bench. Test internet loss, gateway failure, corrupt flash, counter rollback, clock loss, forged/replayed commands, voltage events, feedback mismatch and power interruption mid-write/pulse/OTA. No release before these pass.

The owner clarified that existing hardware uses an unspecified generic ESP32, and GSM variants are not built. A photo and old Blynk sketch can inform the board mapping, but cannot replace a confirmed wiring diagram/BOM or measured calibration. Virtual pins are Blynk concepts; the replacement uses authenticated physical telemetry and command records. No Blynk token belongs in this foundation.

## Revision2 reference extensions
include/runtime.hpp now encodes the outage/recovery lifecycle, durable event/command adapter boundaries, independent OFF-reason set, safe preboot intent recovery and feedback checks. include/crypto.hpp implements protocol-v1 HMAC-SHA256 envelope signatures with mbedTLS on Arduino/OpenSSL for host tests; both Python and C++ verify the same public test vector. include/hardware_config.hpp centralizes proposed pins and calibration placeholders; HardwareQualified remains false. Read HARDWARE-CONFIG.md, ../docs/POWER-LOSS.md and ../contracts/device-protocol.md before adapting hardware. Run all native/contract suites with bash tools/verify.sh from repository root. No physical adapter completion or target compilation is implied by these additions.

## Continuation implementation

`include/cloud_agent.hpp` implements private LittleFS configuration, TLS CA validation, HMAC heartbeats/poll, signed time, immutable retry records and exact durable ACK deletion. Commands are explicitly rejected as hardware-unqualified. Its signed OTA path checks pinned RSA manifests, compatibility, image SHA-256, staged ACK, reboot intent and running-image health; production rollout still requires qualification. `include/link_frames.hpp` implements bounded RS485 framing/CRC and radio fragmentation/reassembly with conflict, timeout and capacity handling. It is not an ESP-NOW radio or UART polling HAL. `include/latching_driver.hpp` implements non-blocking interlocked pulse/cooldown/feedback/fault logic against a `CoilIO` contract. A qualified GPIO/independent watchdog circuit remains required; it is not wired into the entrypoint.

The native wire suite compiles the same ArduinoJson/HMAC/RSA helpers used by the ESP32, against independent Python fixtures. Run `python tools/test_firmware_wire.py` after `pio run -e house_full`. Host tests do not prove the ESP32 has operated these interfaces physically.

## Durable automation policy foundation

`include/automation_policy.hpp` implements signed-policy acceptance boundaries for daily/monthly energy budgets, a dated extra daily allowance and weekly allowed-supply windows in Africa/Lagos (UTC+1). Its atomic store preserves counters, baselines, calendar periods and policy sequence across reboot. Edits do not reset spent energy. At day/month boundaries it carries the last durable counter forward; an unobserved increment is conservatively attributed to the new period rather than forgiven. Unknown time/counter, rollback or storage failure blocks readiness. Restrictions only modify Budget/Schedule bits; manual, wallet, protection, maintenance and utility restrictions survive. Schedules do not clear a manual OFF.

This is a tested portable engine, not an executable production feature yet. The signed cloud configuration/step-up UI, policy and trigger receipts, qualified store/counter/clock adapters, and integration into the actual actuator application remain to be completed. It must not be advertised as installed device enforcement or proof of physical switching. The commissioning agent remains electrically inert.

## NodeMCU signed channel declaration

The separate prototype_nodemcu target queues a versioned signed current/heartbeat manifest before new telemetry. It does not declare V/W/kWh or physical relay feedback. Local calibration is not cloud qualification. Measurements still require recent signed commissioning permission and a fresh calibrated sample. `channel_manifest_version` is a positive integer in the private config; bump it when declaration/calibration content changes. Production ESP32 hardware adapter integration remains unfinished.

## Canonical message compatibility

SC1 uses sorted compact JSON with ASCII escapes and integer numeric units. The shared firmware encoder now supports valid UTF-8 text using the same Unicode escapes as Python; floating-point values, invalid UTF-8, oversized payloads and identity mismatches cannot be signed. Receivers reject noncanonical or duplicate-key JSON even when its HMAC is valid. Enqueue refuses an empty signing result. C++/Python wire tests include Unicode keys, Nigerian text, emoji and all ASCII control values. Previously stored invalid packets are not silently rewritten or deleted; any pre-release journal recovery needs explicit evidence-preserving handling.
