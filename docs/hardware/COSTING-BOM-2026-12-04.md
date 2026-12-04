# SmartClamp hardware costing basis — 4 December 2026

This is a reference parts/cost worksheet derived from `firmware/README.md`, `hardware_config.hpp`, `core.hpp` and the agreed electricity product scope. It is **not an owner-approved production BOM, a certified design, wiring instructions or a supplier quotation**. The old ESP8266 / ZMCT103C / ordinary 5 V relay image is a historical experiment, not the final design. No exact purchase SKU, mains current rating, supply voltage, pin connection or modem carrier is approved by this document.

## Existing working prototype first

The owner confirmed prototype-first on 4 December 2026: NodeMCU/ESP8266, ZMCT103C current module, ordinary relay, the already-used supply/USB lead, breadboard and jumpers. Preserve this tested build while its exact connections/sketch are supplied. It is separate from the ESP32 production-reference quantities below; do not repurchase an entire production BOM merely to connect the first prototype. The broader production families were already listed in the source PRD; exact SKUs/ratings and adapter integration are the outstanding details.

## Product quantities to cost

| Assembly | ESP32 reference | CT channels | Voltage channels | Cellular | Local link | Actuator |
|---|---:|---:|---:|---|---|---|
| House/room Full | 1 | 1 per measured room circuit | 1 | Through hub | RS485 | 1 correctly rated latching relay/contactor assembly, driver and real auxiliary feedback |
| Pole gateway / single-home Pro variant | 1 | 2 | 1 | 1 modem + SIM + antenna | ESP-NOW peers | Optional, only when fitted and qualified |
| Pole satellite | 1 | 2 | 1 | Through gateway | ESP-NOW | Optional, only when fitted and qualified |
| Building hub | 1 | 0 | 0 | 1 modem + SIM + antenna | RS485 master | None |
| Transformer monitor | 1 reference controller | **1 in the current single-phase reference; a three-phase installation needs its actual phase/channel design** | Same phase-design qualification | Deployment-specific gateway/uplink | Not yet selected/integrated | None in the reference role |
| Optical meter reader | 1 reference controller | 0 | 0 | Selected after meter/range field test | Optical meter head; LoRa/cellular fallback is proposed, not integrated | None |

A monitoring-only device omits the switching assembly and must declare that capability honestly. The current firmware `house_full` reference expects a relay; a monitoring-only house variant needs explicit profile/capability review rather than simply removing a component and leaving the old declaration. One pooled data plan does not mean one SIM can physically sit in all devices. Budget one SIM per actual cellular gateway/hub and aggregate its data plan commercially.

## Per-device/common materials

| Item | Quantity basis | Selection still required |
|---|---|---|
| ESP32 controller/module and PCB | 1 per device | Classic ESP32-WROOM-32 / `esp32dev` is the current reference; DevKit for prototypes or a production module/PCB, not both charged twice |
| Split-core CT | One per channel above | Current range, ratio, output type and insulation; SCT-013 family is a candidate, exact SKU not approved. Transformer/industrial CTs may be different |
| CT analog conditioning | One set per CT channel | Correct burden where required, bias/reference, anti-alias filtering, input protection and calibration |
| Isolated voltage sensing and conditioning | One per measured phase | ZMPT101B-type module is a reference candidate, not a qualified production selection; ADC-safe output and phase calibration required |
| Metering AFE / precision ADC | Alternative or upgrade to the direct ADC design | Decide accuracy/class, simultaneous sampling, channels and single/three-phase requirements; no particular IC adapter is implemented |
| Latching relay / contactor | One per fitted switching path | Poles, rated load category, continuous/inrush current, coil type/voltage, endurance and fail behavior. Do not assume an ordinary low-cost relay module suits a whole home |
| Coil driver and protection | One assembly per actuator | Matched transistor/H-bridge arrangement, coil suppression, pulse/interlock/watchdog behavior |
| Auxiliary contact / isolated feedback input | One per actuator | Actual mechanical state feedback; a software acknowledgement is insufficient |
| Isolated mains-to-low-voltage supply | One per mains-powered device | Input range, isolation, creepage/clearance, fusing and thermal/surge qualification |
| Low-voltage regulation/power distribution | As needed per PCB | ESP32 rails, analog reference and modem rail are not automatically the same supply |
| Cellular modem board | One per cellular endpoint | Actual network coverage and RAT: SIM800-family 2G versus suitable LTE-family hardware are not drop-in substitutions; select with the operator |
| SIM/eSIM, holder, cellular antenna and RF pigtail | One set per modem | Some boards integrate these; avoid duplicate cost. Coverage/site installation and recurring data allowance matter |
| RS485 transceiver and bus protection | One per participating node | 3.3 V-compatible interface, isolation/surge needs, address plan; terminal resistors belong at designed bus ends, not indiscriminately at every node |
| RS485 cable, terminals, grounding/bias/termination | Per building/bus length | Actual topology, cable route, endpoint count and installer design |
| ESP-NOW antenna/RF arrangement | Per radio node if required | ESP32 already includes the radio; external antenna/connector is board-dependent. Channel coordination/range and forwarding are unfinished |
| Enclosure-open / magnetic tamper sensor | Per protected enclosure | Reed/Hall/microswitch selection, electrical compatibility and false-positive qualification; reference GPIO name does not qualify a sensor |
| Isolated power-fail detector | Per last-gasp/outage-capable endpoint | Actual isolated detection circuit and timing |
| Hold-up energy / backup supply | If last-gasp/storage-on-failure is required | Sized supercapacitor or protected battery/power-path system. A powerless modem cannot send a final message without energy |
| Persistent storage | MCU flash plus optional external FRAM/flash | Retention target, write wear, persistent counter atomicity, queue size and abrupt-power-cut tests |
| RTC / time backup | Optional for selected offline requirements | Offline clock retention is not itself trusted authenticated time; actual requirement still to be chosen |
| Secure key storage / protection | Production security decision | Secure boot/flash encryption and provisioning; optional secure element requires an adapter, it is not already integrated |
| LED, resistor, setup/service interface | Per enclosure/PCB | Device-state visibility and safe commissioning access |
| PCB, connectors, glands, terminals, wiring, mounting | Per assembly | Rated creepage/clearance, strain relief, fire/thermal/environmental suitability and installation method |
| Fuse/breaker, surge/ESD and input protection | Engineered per installation | Correct ratings/categories and coordination; do not treat this as an optional cosmetic accessory |

## Additional optical-reader parts

Matched IR emitter/receiver or photodiode, optical front end, mechanical alignment head, mounting/magnet where suitable, controller power source and the chosen uplink. The actual utility meter make/model, optical protocol, credentials and permissions are needed. An optical head cannot promise universal access to a meter balance or STS token injection. A LoRa design additionally needs radios/antennas and a gateway; these are not in the current working firmware path.

## Features that need extra hardware or qualification

- **Per-appliance energy:** individual branch CTs, submeter channels or qualified smart plugs. One aggregate clamp cannot reliably identify and rank every appliance. NILM/inference is not a verified substitute in this build.
- **True real power and energy:** calibrated voltage/current samples with correct timing/phase or a qualified metering AFE. `V × I` alone is apparent power, not guaranteed real watts.
- **Three-phase/company loads:** phase-appropriate CTs, voltage channels, metering front end, isolation and rated switching design. Residential and industrial amp limits are not interchangeable.
- **Bypass investigation:** physically qualified upstream/downstream coverage, synchronized counters and protected installations. A mismatch is an investigation signal, not proof of theft. A sensor without a rated actuator cannot disconnect a feeder.
- **No-meter independent prepaid control:** source/custody/utility policy plus qualified room enforcement; an upstream sensor alone is not a replacement utility meter or a bypass-proof payment system.
- **Offline prepaid/schedules:** persistent metrology, qualified driver/feedback, policy storage, clock confidence and tested recovery. Cloud settings alone do not supply these.
- **OTA:** adequate flash/partitions, signed images/manifests, known board/profile, rollback-capable bootloader and physical interruption/recovery testing.
- **Water/gas:** deferred; do not include in electricity launch quantities. Their future sensors/interfaces require their own design.

## Non-BOM costs to include

PCB fabrication/assembly, enclosure tooling, calibration and test labor, certificates/compliance testing, per-device keys/provisioning, secure-flash/programming fixtures, reference power analyzer/true-RMS equipment and controlled load bank, modem/range field trials, installation and qualified electrical labor, cables/mounting, packaging/logistics, returns/spares, SIM/data, SMS/email/push/cloud/storage and replacement/maintenance allowance. Do not put invented supplier prices into the worksheet.

Use `costing-bom-2026-12-04.csv` to enter exact chosen SKU, vendor, quantity, currency, unit cost, assembly/test/installation and recurring costs. The final BOM and wiring must be supplied/approved before production adapters can be completed and physically qualified.
