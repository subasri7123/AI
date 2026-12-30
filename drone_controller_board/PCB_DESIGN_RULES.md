# DRONE_FC — PCB Design Rules, Placement Constraints & 10-Board Benchmark

> **Purpose:** Permanent engineering rulebook for **DRONE_FC** (`STM32H743VIT6` 30.5 × 30.5 mm flight controller). Every placement, orientation, routing, and DFM update must satisfy every mandatory rule below before fabrication or routing sign-off.

---

## 1. Benchmark of 10+ Commercial & Reference Flight Controllers

| # | Board | MCU / IMU | Storage & Video | Power Architecture | Key Placement Lesson Adopted |
|---|---|---|---|---|---|
| 1 | **[SpeedyBee F405 V5](https://www.speedybee.com/speedybee-f405-v5-55a-stack/)** | STM32F405 / `ICM-42688-P` | 16 MB Flash, `AT7456E` OSD, HD plug | 5 V 2.5 A + 9 V 2.5 A w/ PINIO switch | **Gold perimeter pad strips** on Top, outward-facing JSTs on Bottom edges, East-edge USB-C, no tall electrolytic can, compact `5×5 mm` shielded inductors |
| 2 | **[Matek H743-SLIM V3/V4](https://ardupilot.org/copter/docs/common-matekh743-wing.html)** | `STM32H743VIT6` / Dual `ICM-42688-P` | OSD, Baro, 7 UARTs, CAN | 2–8S, 5 V + 9/12 V BEC | Centered `LQFP-100` MCU, clean dual-IMU quiet zone opposite buck switch nodes, compact `36 × 36 mm` outer envelope |
| 3 | **[Holybro Kakute H7 V1.3/V1.5](https://holybro.com/products/kakute-h7)** | `STM32H743` / `ICM-42688-P` | `AT7456E` OSD, Baro | 2–8S, dual BEC | Clean solder-pad breakout along opposite edges, USB-C accessible from side of frame |
| 4 | **[Diatone Mamba MK4 H743 V2](https://www.defiancerc.com/products/diatone-mamba-mk4-h743-v2-dual-gyro-flight-controller)** | `STM32H743` / Dual `ICM-42688-P` | 128 MB Flash, `SPL06` Baro, OSD, VTX switch | 3–6S, 3.3 V + 5 V 3 A + 9 V 3 A, TVS | Uses **onboard SPI Flash** instead of microSD, onboard TVS protection, dedicated VTX power switch, 8 motor outputs |
| 5 | **[Flywoo Goku H743 Pro](https://ardupilot.org/copter/docs/common-flywoo-h743.html)** | `STM32H743` / Dual `ICM-42688-P` | Plug-and-play DJI O3/O4 HD | 3–6S, dual BEC | Dedicated outward-facing **6-pin HD VTX connector** on perimeter edge |
| 6 | **[Foxeer H743 Dual BEC X8](https://www.foxeer.com/foxeer-h7-mpu6000-fc-8s-dual-bec-barometer-x8-g-503)** | `STM32H743` / Single IMU | Barometer, X8 outputs | 8S HV dual BEC | High-current `VBAT`/buck separation from MCU/sensor analog ground |
| 7 | **[Lumenier LUX H743](https://www.getfpv.com/lumenier-lux-h743-flight-controller-ndaa.html)** | `STM32H743` / 480 MHz | 2 MB Flash / 1 MB RAM | 3–8S, dual BEC | Rigid 4-layer solid reference planes beneath high-speed MCU |
| 8 | **[iFlight BLITZ Wing H743](https://ardupilot.org/copter/docs/common-blitzh743wing.html)** | `STM32H743` / `ICM-42688-P` | `DPS310`, multi-UART, CAN | Multi-rail BEC | Clean peripheral grouping (CAN / I²C / UARTs separated from buck coils) |
| 9 | **DakeFPV H743/F405 30×30** | STM32H743 / F405 | Stack-matched 4-in-1 ESC | Dual BEC | Matched **8-pin JST-SH 4-in-1 ESC** plug orientation on North/rear edge |
| 10 | **[Darkmatter Stack 450](https://thedarkmatter.in/products/stack450)** | STM32 / Multi-firmware | ArduPilot / INAV / Betaflight | 30.5×30.5 stack | Universal 30.5 × 30.5 mm M3 mounting pattern |
| 11 | **[ST AN4938](https://www.st.com/resource/en/application_note/an4938-getting-started-with-stm32h74xig-and-stm32h75xig-mcu-hardware-development-stmicroelectronics.pdf) & [TI SLVAEP5](https://www.ti.com/lit/pdf/slvaep5)** | Official Reference Guides | MCU & Buck EMI Layout | 4-layer `SIG-GND-PWR-SIG` | **Radial/perpendicular decoupling caps** straight into IC pins; inner GND plane directly adjacent to switching/MCU layers |

---

## 2. Mandatory Decoupling Capacitor Orientation & Placement Rules *(CRITICAL)*

> **Rule DEC-1 (Perpendicular / Radial Orientation — Never Broadside!):**
> Every decoupling capacitor MUST be oriented **perpendicular to its IC pin row**, so:
> - **Pad 1 (Power / VDD)** points **straight toward the IC power pin** (shortest possible copper stub, `< 1.5 mm`).
> - **Pad 2 (GND)** points **straight outward** directly to a **dedicated GND via** into the `In1.Cu` solid ground plane.
> - **DO NOT place decoupling capacitors parallel ("broadside") to the IC pin row**, as that increases loop inductance and forces traces to wrap around the pad.

| IC Side | Required Capacitor Rotation | Pad 1 Direction | Pad 2 Direction |
|---|---|---|---|
| **North edge of `U5`** (`C20`, `C21`, `C24–C29`, `FB1`) | **`rot = 90°` (vertical axis)** | South (into `U5` pin) | North (to `GND` via) |
| **South edge of `U5`** (`C33`, `C34`, `C19`, `C14`, `C16`) | **`rot = 90°` (vertical axis)** | North (into `U5` pin) | South (to `GND` via) |
| **West edge of `U5`** (`C36–C40` + sensor caps) | **`rot = 0°` (horizontal axis)** | East (into `U5` / sensor) | West (to `GND` via) |
| **East edge of `U5`** (`C17`, `C22`, `C23`, `C49`, `C50`) | **`rot = 0°` (horizontal axis)** | West (into `U5` / `U3` / `U6`) | East (to `GND` via) |

Additional decoupling rules:
- **Rule DEC-2 (Proximity):** Place every IC's primary `100 nF` MLCC within **`≤ 2.5 mm` pad-to-pad** of its VDD pin (`≤ 1.5 mm` preferred for `U5` `VCAP` `C33`/`C34` and `U7`/`U8` IMUs).
- **Rule DEC-3 (Dedicated Caps Required):**
  - `U5` (`STM32H743VIT6`): 1× `100 nF` per VDD pin pair + `4.7 µF` bulk + `2× 2.2 µF` `VCAP` + `600 Ω` ferrite bead (`FB1`) for `VDDA`
  - `U3` (`AP2112K-3.3`): `10 µF` output (`C17`) right beside `U3` + `FB2` (`600 Ω`) isolating `+3V3_SNS`
  - `J2` (`USB-C`): `100 nF` (`C49`) + `1 µF` (`C50`) on `USB_VBUS` immediately beside `U6`
  - `U13` (`W25Q128`): dedicated `100 nF` (`C51`) beside `VCC` pin 8
  - `U12` (`TJA1051T/3/1J`): dedicated `100 nF` (`C54`) beside `VCC` pin 3
  - `U10` (`BMM150 [DNP]`): dedicated `100 nF` (`C52`) beside `VDD`
  - `NRST` (`SW2`): `10 kΩ` pull-up (`R46`) + `100 nF` debounce (`C53`)
- **Rule DEC-4 (Bulk Cap):** No tall aluminum electrolytic on-board — use low-profile **SMD Tantalum Case-D (`CP_EIA-7343-20`, `47–100 µF / 35 V` low-ESR)** on the board (`C1`), with an optional external `470 µF / 35 V` electrolytic recommended on the XT60 battery pigtail for 6S builds.

---

## 3. Mechanical, Stackup & Zoning Rules

- **Board Outline:** `36.5 × 36.5 mm` outer PCB, `2.8 mm` corner radius, **4× M3 mounting holes (`3.2 mm` drill)** on exact **`30.5 × 30.5 mm`** centers (`(3.0, 3.0)`, `(33.5, 3.0)`, `(3.0, 33.5)`, `(33.5, 33.5)`).
- **Keepout Ring:** Minimum **`2.2 mm` radius** component/copper keepout from each M3 hole center (for silicone grommets & standoff heads).
- **4-Layer Stackup (`1.6 mm` FR4, Matte Black / ENIG Gold / White Silkscreen):**
  - `F.Cu` (Top, 1 oz): MCU, crystal, dual IMUs, barometer, mag [DNP], `U3` LDO, `FB2`, USB-C, corner side switches, LEDs, gold solder pad strips
  - `In1.Cu` (GND, 1 oz): **Continuous unbroken ground reference plane** directly beneath `F.Cu` (no splits!)
  - `In2.Cu` (PWR, 1 oz): `+3V3`, `+3V3_SNS`, `+5V`, `+9V`, `+VBAT` star-routed pours
  - `B.Cu` (Bottom, 1 oz): Dual `TPS54360DDAR` bucks, shielded inductors `L1`/`L2`, compact `SMA`/`SOD-123F` diodes, `AT7456E` OSD, `27 MHz` crystal, `W25Q128` flash, `TJA1051T` CAN, outward-facing JST connectors
- **No-High-di/dt Rule:** Never place switching inductors (`L1`, `L2`) or buck catch diodes (`D2`, `D3`) directly underneath the primary IMU (`U7`) footprint on the opposite layer without the solid `In1.Cu` GND shield between them.

---

## 4. Connector, Switch & Silkscreen Rules

- **Rule CON-1 (100% Outward-Facing):** Every edge-mounted connector (`J2` USB-C, `J5` ESC 8p, `J11` GPS 6p, `J10` DJI HD 6p, `J12` ELRS 4p, `J16` CAN 4p, `J7` CAM1 3p, `J8` VTX 4p) MUST have its **mating cable slot facing straight outward** past/flush with the nearest board edge, verified visually in 3D isometric renders.
- **Rule SW-1 (Corner Side-Actuated Switches):** Never use top-facing vertical buttons inside a stacked drone frame — use **right-angle side-actuated switches facing outward**:
  - `SW1` (`BOOT0`): `SW_SPDT_PCM12` (latched slide/toggle for DFU)
  - `SW2` (`NRST`): `SW_SPST_EVQP7A` (momentary side push)
- **Rule PAD-1 (Named GPIO Pads):** Every exposed solder pad strip must have **human-readable pin names on silkscreen** (`BAT+ GND`, `M5-M8`, `LED`, `BZ`, `3V3|SCL1|SDA1|G`, `3V|DIO|CLK|G`, `5V|TX3|RX3|G`, `5V|TX7|RX7|G`, `5V|CAM|9V`, `TX4/PB9`). Hide overlapping auto-generated `Jxx` designators on production silkscreen.
- **Rule FID-1 (SMT Fiducials):** Minimum **3× asymmetric `1.0 mm` ENIG gold fiducials** (`2.0 mm` mask opening, no paste) on **both `F.Cu` and `B.Cu`**.

---

## 5. Power, Buck EMI & Crystal Rules

- **Rule PWR-1 (3-Regulator Architecture):** `U1` (`TPS54360DDAR`, `+5V / 3.5 A`), `U2` (`TPS54360DDAR`, `+9V / 2 A`), `U3` (`AP2112K-3.3`, `+3V3 / 600 mA`) + `FB2` (`600 Ω`) isolating `+3V3_SNS`. (`U4` removed per Rev 5.0 decision.)
- **Rule PWR-2 (Compact Diodes):** Use `D_SMB` for `D1` (`SMBJ30A` TVS), `D_SMA` for `D2–D4` (`SS36`/`SS54`), and `D_SOD-123F` for `D5` (`SS14` USB-C OR). No oversized `SMC` cans.
- **Rule PWR-3 (Tight Buck Loop):** Keep `CIN` → `U1/U2 VIN` → `SW` → `L1/L2` → `COUT` → `D2/D3` → `GND` as tight as physically possible. Add thermal via stitching under `SOIC-8-EP` exposed pads (`9×` `0.3 mm` vias to `In1.Cu` GND).
- **Rule PWR-4 (Reset/Enable Safety):** Include pull-downs on `BUZZER_EN` (`R47`, `100 kΩ`) and `VTX_PWR_EN` (`R48`, `100 kΩ`) so buzzer and VTX remain safely OFF during MCU reset/DFU.
- **Rule CLK-1 (Crystals):** Place `Y1` (`8 MHz`) + `C22`/`C23` (`20 pF`) immediately beside `U5` `PH0`/`PH1`, and `Y2` (`27 MHz`) immediately beside `U11` (`AT7456E`), with a GND guard ring and **no routing underneath**.

---

## 6. Verification Gates (Must Pass Before Gerber Export)

| Gate | Tool | Target |
|---|---|---|
| Schematic ERC | `kicad-cli sch erc` | `0` errors |
| PCB Courtyard & Hole Collision | `generate_drone_pcb_v5.py` | `0` overlaps |
| Decoupling, Pull-up, Fiducial, EMC | `kicad-happy` (`analyze_schematic`, `analyze_pcb`, `analyze_emc`) | `0` `FD-001`, `0` `DC-001`/`DC-002`, `≥ 85/100` EMC after routing |
| Visual 3D Audit | `kicad-cli pcb render` (Top, Bottom, Iso Top, Iso Bottom) | 100% outward connectors, radial decoupling caps, clean silkscreen |
| DRC (after routing) | `kicad-cli pcb drc` | `0` errors, `0` unconnected nets |
