# Drone Flight Controller (`DRONE_FC`) — Industrial Schematic Checklist (Rev 3.0)

This checklist defines the mandatory **professionalism, visual readability, color coding, root block diagram, and 100% datasheet verification** standards that every schematic sheet must pass before release to PCB layout.

---

## 1. Root Page (`DRONE_FC.kicad_sch`) — Visual System Architecture
- [x] **Real System Block Diagram** (not just a grid of empty text boxes):
  - Shows every major subsystem block (Battery Input → Bucks → LDOs, MCU, Dual IMUs, Baro, Mag [DNP], Dual-Cam Mux, AT7456E OSD, VTX PIT Switch, DJI O3/O4 HD VTX, 4-in-1 ESC, Aux M5–M8, GPS+Mag, RC RX, DroneCAN, microSD, Flash [DNP], USB-C, SWD, Buzzer, WS2812B).
  - **Directional signal & power arrows** connecting every block with protocol/rail labels (`+VBAT`, `+5V`, `+9V`, `+9V_VTX`, `+3V3`, `+3V3_SNS`, `SPI1/2/3`, `I2C1/2`, `FDCAN1`, `SDMMC1`, `UART1–7`, `DShot/PWM`).
  - Color-coded blocks matching the symbol colors used inside the child sheets.
- [x] **Hierarchical Sheet Links** cleanly arranged below/beside the block diagram with exact non-truncated titles.
- [x] **Power Budget Summary Table** (Rail, Voltage, Max Current, Regulator, Loads).
- [x] **Revision & Sign-off Summary** (Rev 3.0, Form Factor `30.5 × 30.5 mm`, Datasheet verification status).

---

## 2. Layout, Spacing & Zero-Overlap Standards (All Sheets)
- [x] **Strict Left-to-Right Signal Flow:** Inputs on the LEFT → Processing/Regulation in the CENTER → Outputs/Load on the RIGHT.
- [x] **No Unnecessary Empty Gaps:** Tight, balanced page utilization (A3 landscape `420 × 297 mm` or **A4/A3 sized to fit cleanly without dead deserts of whitespace**). Every section box wraps its circuit neatly with consistent `5–8 mm` margins.
- [x] **Zero Overlapping Text:** Every `Reference`, `Value`, pin name, pin number, wire, global label, and formula note has clear breathing room. Checked **visually page-by-page** on the exported PDF.
- [x] **Consistent Grid & Orthogonal Wiring:** Every pin, wire, junction, and power symbol snapped to `1.27 mm` / `2.54 mm` grid; strictly horizontal/vertical wires only; explicit junction dots at every T-junction.
- [x] **Readable Typography:** Bold section titles, clear `Reference` (bold) + `Value` separation, minimum `1.0 mm` readable font on pin names and labels.
- [x] **Inline Engineering Notes:** Feedback equations, I2C addresses, jumper states, connector pinouts, and DNP notes right beside the circuit they explain — clear even to a non-specialist reviewer.

---

## 3. Cohesive Color-Coded Symbol Palette
Subtle, high-contrast engineering colors so any reviewer can instantly identify subsystem roles:

| Subsystem | Border / Stroke Color (RGB) | Fill Color (RGB) | Used On |
| :--- | :--- | :--- | :--- |
| **Power & Regulators** | `#B45309` `(180, 83, 9)` (Warm Amber) | `#FEF3C7` `(254, 243, 199)` (Soft Cream) | `TPS54360DDAR`, `TPS54231DRG4`, `AP2112K-3.3`, `AO3401A` PIT Switch |
| **MCU (`STM32H743VIT6`)** | `#1E40AF` `(30, 64, 175)` (Deep Blue) | `#DBEAFE` `(219, 234, 254)` (Soft Sky) | `U5A`, `U5B`, `U5C`, `U5D` |
| **Sensors (IMU/Baro/Mag)** | `#0F766E` `(15, 118, 110)` (Teal) | `#CCFBF1` `(204, 251, 241)` (Soft Mint) | `ICM-42688-P` (×2), `BMP388`, `BMM150 [DNP]` |
| **Video & OSD** | `#6D28D9` `(109, 40, 217)` (Indigo) | `#EDE9FE` `(237, 233, 254)` (Soft Lavender) | `AT7456E`, `TS5A3159` Dual-Cam Switch |
| **Comms & Storage** | `#0369A1` `(3, 105, 161)` (Steel Blue) | `#E0F2FE` `(224, 242, 254)` (Soft Ice) | `TJA1051T/3/1J`, `USBLC6-2SC6`, `W25Q128 [DNP]` |
| **Connectors / Ports** | `#475569` `(71, 85, 105)` (Slate) | `#F1F5F9` `(241, 245, 249)` (Light Slate) | All named connectors (`J1–J20`) |
| **DNP / Optional Parts** | `#B91C1C` `(185, 28, 28)` (Crimson) | `#FEE2E2` `(254, 226, 226)` (Pale Rose) | `U10` (`BMM150`), `U13` (`W25Q128`) + KiCad red `X` |

---

## 4. 100% Datasheet Verification Checklist (Real Physical Pin Numbers!)
Every IC below must have **real datasheet physical pin numbers** (NOT sequential dummy numbers!), verified electrical ratings, and correct application components:

| Sheet | Part / MPN | Package | Agent Assigned | Key Datasheet Checks | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Sheet 2 (Power) | `TPS54360DDAR` | HSOIC-8 (PowerPAD) | **Agent-Power** | Pins 1–8 + 9(EP), `Vref=0.8V`, `EN` threshold, `RT` for 600kHz, `COMP` RC, `BOOT` cap, `L1` & catch diode | ✓ PASS |
| Sheet 2 (Power) | `TPS54231DRG4` | SOIC-8 | **Agent-Power** | Pins 1–8, `Vref=0.8V`, `SS` cap, `COMP` RC, `BOOT` cap, `L2` & catch diode, max Vin `28V` | ✓ PASS |
| Sheet 2 (Power) | `AP2112K-3.3` | SOT-23-5 | **Agent-Power** | Pins 1(VIN), 2(GND), 3(EN), 4(NC), 5(VOUT), max Vin `6V`, 600mA | ✓ PASS |
| Sheet 3–4 (MCU) | `STM32H743VIT6` | **LQFP-100** | **Agent-MCU** | **Exact LQFP-100 physical pin numbers** for every single `PAx/PBx/PCx/PDx/PEx/PHx`, `VCAP1/2`, `VDDA`, `VREF+`, `BOOT0`, `NRST`, AF mapping for `SPI1/2/3`, `I2C1/2`, `FDCAN1`, `SDMMC1`, `UART1/2/3/4/6/7`, `TIM3/4/5` | ✓ PASS |
| Sheet 3 (MCU) | `USBLC6-2SC6` | SOT-23-6 | **Agent-MCU** | Pins 1–6 exact mapping (`I/O1`, `GND`, `I/O2`, `I/O2`, `VBUS`, `I/O1`) | ✓ PASS |
| Sheet 5 (Sensors) | `ICM-42688-P` | LGA-14 | **Agent-Sensors-Video** | Exact LGA-14 pin numbers (SPI mode: `SCLK`, `SDI`, `SDO`, `CS`, `INT1`, `VDD`, `VDDIO`, `GND`, `RESV`) | ✓ PASS |
| Sheet 5 (Sensors) | `BMP388` | LGA-10 | **Agent-Sensors-Video** | Exact LGA-10 pin numbers (`VDDIO`, `SCK`, `VSS`, `SDI`, `SDO`, `CSB`, `INT`, `VSS`, `VSS`, `VDD`) | ✓ PASS |
| Sheet 5 (Sensors) | `BMM150` [DNP] | WLCSP-12 | **Agent-Sensors-Video** | Exact WLCSP-12 ball names/numbers for I2C mode (`PS`, `CSB`, `SCK`, `SDI`, `SDO`, `VDD`, `VDDIO`, `GND`) | ✓ PASS |
| Sheet 7 (Video) | `AT7456E` | TSSOP-28 | **Agent-Sensors-Video** | Exact TSSOP-28 pins (`SCLK`, `SDIN`, `SDOUT`, `CS`, `XIN`, `XOUT`, `VIN`, `VOUT`, `SAG`, `DVDD/AVDD/PVDD`, `DGND/AGND`) | ✓ PASS |
| Sheet 7 (Video) | `TS5A3159DBVR` | SOT-23-6 | **Agent-Sensors-Video** | Exact SOT-23-6 pins (`1=NO`, `2=GND`, `3=NC`, `4=COM`, `5=V+`, `6=IN`) | ✓ PASS |
| Sheet 7 (Video) | `AO3401A` / `2N7002` | SOT-23 | **Agent-Sensors-Video** | Exact SOT-23 pins (`1=G`, `2=S`, `3=D`) | ✓ PASS |
| Sheet 8 (Comms) | `TJA1051T/3/1J` | SOIC-8 | **Agent-Comms-ESC** | Exact SOIC-8 pins (`1=TXD`, `2=GND`, `3=VCC`, `4=RXD`, `5=VIO`, `6=CANL`, `7=CANH`, `8=S`) | ✓ PASS |
| Sheet 8 (Comms) | `W25Q128JVSIQ` [DNP] | SOIC-8 | **Agent-Comms-ESC** | Exact SOIC-8 pins (`1=/CS`, `2=DO`, `3=/WP`, `4=GND`, `5=DI`, `6=CLK`, `7=/HOLD`, `8=VCC`) | ✓ PASS |
| Sheet 6 & 8 | Standard Connectors | JST-SH / JST-GH | **Agent-Comms-ESC** | Exact DJI O3/O4 6-pin JST-GH, GPS+Mag 6-pin JST-GH, 4-in-1 ESC 8-pin JST-SH, DroneCAN 4-pin JST-GH pinouts | ✓ PASS |

---

## 5. Multi-Agent Execution Plan

| Agent Role | Scope | Output Verification File |
| :--- | :--- | :--- |
| **Agent-Power** | Sheet 2 (`power.kicad_sch`) — Bucks, LDOs, TVS, ADC | `verification/power_verified.json` |
| **Agent-MCU** | Sheets 3 & 4 (`mcu_core`, `mcu_io`) — `STM32H743VIT6` LQFP-100 & `USBLC6-2SC6` | `verification/mcu_verified.json` |
| **Agent-Sensors-Video** | Sheets 5 & 7 (`sensors`, `video_osd`) — IMUs, Baro, Mag, OSD, Dual-Cam Mux, PIT Switch | `verification/sensors_video_verified.json` |
| **Agent-Comms-ESC** | Sheets 6 & 8 (`motor_esc`, `ports_comm`) — DroneCAN, Flash, microSD, Standard Pinouts | `verification/comms_esc_verified.json` |
| **Coordinator (Lead)** | Root visual block diagram, Rev 3.0 color-coded generator, ERC=0, PDF visual review, GitHub push | All `.kicad_sch`, PDF, BOM, README |
