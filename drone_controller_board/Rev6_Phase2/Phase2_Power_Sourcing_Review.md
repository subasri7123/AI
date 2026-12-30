# DRONE_FC Rev 6.0 — Phase 2 Power Architecture Optimization & Component Sourcing Review

> **Status:** `PHASE 2 CORRECTION (REV 2R) — STOPPED FOR APPROVAL BEFORE PHASE 3`  
> **Rule:** **NO `.kicad_sch` or `.kicad_pcb` files were modified.** Rev 5.1 remains archived untouched.  
> **Classification Key:** `VERIFIED` (datasheet / official spec / live distributor page) · `CALCULATED` (derived from documented parameters) · `PROPOSED` (engineering recommendation awaiting approval) · `UNVERIFIED` (requires further datasheet/bench/stock check) · `FAILED` (does not satisfy requirement)

---

## Frozen Requirements (Unchanged)

| Parameter | Frozen Value | Status |
|---|---|---|
| MCU | `STM32H743VIT6` (`LQFP-100`, 480 MHz, 2 MB Flash) | `VERIFIED` |
| Battery Input Range | `2S–6S LiPo` (`6.0–25.2 V` continuous FC operating input) | `VERIFIED` |
| PCB Dimensions | `36.5 × 36.5 mm` outer, `30.5 × 30.5 mm` M3 mounting pattern (4× NPTH 3.2 mm) | `VERIFIED` |
| Regulated Rails | `+5V` peripherals, `+3V3` main logic, **2× independent low-noise IMU LDO branches** | `PROPOSED` |
| Core Sensors | Dual `ICM-42688-P`, `BMP390` barometer, external GPS + Mag (`J11`), `W25Q256` blackbox (verify 4-byte addr) | `PROPOSED` / `UNVERIFIED` |
| Video & I/O | Analog + DJI digital video interfaces (independent), 8 motor/servo outputs (timer/DMA validated) | `PROPOSED` |
| Firmware Targets | Betaflight (primary), INAV, ArduPilot | `VERIFIED` (target scope) |

---

## 1. Revised System Block Diagram (`PROPOSED`)

```mermaid
flowchart LR
    BAT["+VBAT: 2S-6S LiPo (6.0-25.2 V)\n+ SMBJ30A TVS (48.4 V clamp)\n+ >=60 V Rev-Pol Stage (Phase 3)\n+ 50-63 V X7R MLCC Bank"]

    BAT --> U1["U1: +5V Sync Buck\nTI LMR36520ADDAR\n(4.2-65 V, 2.0 A cont)\nNo external catch diode"]
    BAT --> PIT["Q2/Q3 High-Side VTX Switch\n+ LC Filter + Inrush/Current Limit\n-> VBAT_VTX (7.4-25.2 V)"]
    BAT --> ADC["VBAT_ADC Divider -> PC0\n(25.2 V -> 2.86 V max + clamp)"]

    U1 --> OR["USB / +5V Power-OR\n(Low-Vf / Ideal Diode)"]
    USB["J2 USB-C (OTG_FS 12 Mbps)\n+ USBLC6-2SC6 ESD"] --> OR
    OR --> U3["U3: +3V3 Sync Mini-Buck\nTI TLV62569DBVR\n(2.5-5.5 V, 2.0 A, ~95% eff)"]

    U1 --> LDO1["U14: LP5907MFX-3.3\nLow-Noise LDO #1 -> +3V3_IMU1"]
    U1 --> LDO2["U15: LP5907MFX-3.3\nLow-Noise LDO #2 -> +3V3_IMU2"]

    U3 --> MCU["U5: STM32H743VIT6\nLQFP-100 | 480 MHz\n+ 8 MHz XTAL + SWD + BOOT"]
    LDO1 --> IMU1["U7: ICM-42688-P #1\nShared SPI1 + IMU1_CS + INT1"]
    LDO2 --> IMU2["U8: ICM-42688-P #2\nShared SPI1 + IMU2_CS + INT2"]
    LDO1 --> BARO["U9: BMP390 (I2C2, 0x76)"]

    MCU --> OSD["U11: AT7456E Analog OSD\nDedicated SPI2 + 27 MHz XTAL"]
    MCU --> FLASH["U13: W25Q256JVEIQ (32 MB)\nDedicated SPI3 (isolated)"]
    MCU --> CAN["U12: CAN Transceiver\nTJA1042T/3/1J or MCP2542FD-H/SN\n(replaces NRND TJA1051T/3/1J)"]
    MCU --> ESC["J5: 4-in-1 ESC (M1-M4, TLM, CURR, VBAT)"]
    MCU --> AUX["J6: Aux M5-M8 Pads"]

    PIT --> HDVTX["J10: DJI O3 / O4 Pro (6p)\nVBAT_VTX (2S-6S) + UART1 MSP"]
    PIT --> AVTX["J8: Analog VTX (4p)\nVBAT_VTX (7-36 V rated VTX)"]
    J9["J9 Jumper: +5V or VBAT_VTX"] --> CAM["J7: CAM1 (3p) / 5V DJI O4 Lite"]
    U1 --> J9
    U1 --> EXT["J11: GPS+Mag (UART2+I2C1)\nJ12: ELRS (UART6)\nJ13/J14: UART3/7 | J15: I2C1\nJ4: BZ | J19: WS2812B"]
```

---

## 2. Revised Power-Tree Diagram (`PROPOSED` — Option B)

```mermaid
flowchart TD
    VBAT["+VBAT: 2S-6S LiPo (6.0-25.2 V)\nSMBJ30A (48.4 V clamp @ 12.4 A)\n>=60 V Rev-Polarity FET (Phase 3)\n4x 10 uF 50-63 V X7R MLCC"]

    VBAT --> VTXSW["Q2/Q3 High-Side PIT Switch (PE10)\n+ Soft-start + LC Filter\n-> VBAT_VTX (Protected, Unregulated)"]
    VBAT --> U1["U1: +5V Sync Buck\nTI LMR36520ADDAR\n(4.2-65 V in, 2.0 A cont, ~90% eff)"]
    VBAT --> VDIV["VBAT_ADC Divider -> PC0\n(ADC123_INP10)"]

    VTXSW --> J10["J10: DJI O3 / O4 Air Unit Pro\n(7.4-26.4 V official spec; 10-14 W peak)"]
    VTXSW --> J8["J8: Analog VTX\n(7-36 V wide-input VTX)"]
    VTXSW --> J9B["J9 Pad 3 (VBAT_VTX)"]

    U1 --> OR["Power-OR (U1 +5V vs USB VBUS)"]
    USB["J2 USB-C VBUS (5 V / 0.5-1.0 A)"] --> OR
    OR --> U3["U3: +3V3 Sync Mini-Buck\nTI TLV62569DBVR (2.0 A, ~95% eff)"]

    U1 --> U14["U14: LP5907MFX-3.3 -> +3V3_IMU1\n(U7 ICM-42688-P #1 + U9 BMP390)"]
    U1 --> U15["U15: LP5907MFX-3.3 -> +3V3_IMU2\n(U8 ICM-42688-P #2)"]
    U1 --> PER5["+5V Peripherals:\nJ11 GPS+Mag, J12 ELRS, J13/14 UARTs,\nU11 OSD, U12 CAN VCC, J4 BZ, J19 LEDs"]
    U1 --> J9A["J9 Pad 1 (+5V)\nfor 5 V Cam / DJI O4 Lite (3.7-13.2 V)"]

    U3 --> DIG["+3V3 Logic:\nU5 STM32H743, U13 W25Q256,\nU12 CAN VIO, Pull-ups, SWD"]
```

---

## 3. Option A vs Option B — 9 V Power Converter Comparison

### Verified External Video Peripheral Voltage & Power Requirements (`VERIFIED`)
| Peripheral | Official Input Voltage | Typical / Peak Power | Source / Compatibility Note |
|---|---|---|---|
| **DJI O3 Air Unit** | `7.4–26.4 V` (`2S–6S`) | `~10–14 W` peak (varies w/ RF power & recording) | Direct `2S–6S` LiPo compatible; **does NOT require fixed `9 V`** |
| **DJI O4 Air Unit Pro** | `7.4–26.4 V` (`2S–6S`) | Official manual: **≥ `10 W` BEC** (e.g. `5 V / 2 A`); `~10–14 W` peak | Direct `2S–6S` LiPo compatible |
| **DJI O4 Air Unit (Standard / Lite)** | **`3.7–13.2 V` (`1S–3S` max!)** | `2.85 W` idle · `4.85 W` armed · `5.4 W` recording (`VERIFIED` test) | **DO NOT connect to 4S–6S `VBAT`!** Power from **`+5V`** (via `J9` jumper or dedicated pad; `1.1 A` max @ `5 V`) |
| **High-Power Analog VTX (typical 1–3 W)** | `7–36 V` (`2S–8S`) | Up to `14 W` (at 3 W RF) | Direct `2S–6S` LiPo compatible |
| **Analog FPV Camera (`CAM1`)** | `5 V` or `5–36 V` (model dependent) | `0.5–1.0 W` (`100–200 mA` @ `5 V`) | Powered via `J9` (`+5V` default or `VBAT_VTX` if camera rated) |

> **Important `2S` Behavior (`VERIFIED`):** At `6.0 V` (`2S` depleted), **the flight controller (`+5V`, `+3V3`, `+3V3_IMU1`, `+3V3_IMU2`) remains 100% operational**, while DJI O3 / O4 Pro shuts down per its own `7.4 V` minimum input voltage. Option B **does NOT claim** DJI O3/O4 Pro operates at `6.0 V`.

### Side-by-Side Comparison (`CALCULATED` / `PROPOSED`)
| Metric | **Option A:** Retain `+9V` 4-Switch Buck-Boost (`LM5176`/`LM5177`) | **Option B (Recommended):** Protected `VBAT_VTX` + `+5V` / `J9` Select |
|---|---|---|
| **Max Output Power (Video)** | `15.3 W` (`1.7 A @ 9 V`) | `~14–20 W` (limited only by `Q2/Q3` switch & connector rating) |
| **Input Current @ `6.0 V` (`2S`)** | `15.3 / (6.0 × 0.88) ≈ 2.90 A` (inductor peak **`3.8–4.2 A`**!) | `0 A` for O3/O4 Pro (off below `7.4 V`); `~1.08 A` from `+5V` if O4 Lite @ `5.4 W` |
| **Input Current @ `25.2 V` (`6S`)** | `15.3 / (25.2 × 0.92) ≈ 0.66 A` | `14 W / 25.2 V ≈ 0.56 A` (`~99%` pass-through eff.) |
| **Efficiency (Video Rail)** | `88–92%` | **`~98–99%`** (only `R_DS(on)` + LC filter DCR loss) |
| **Thermal Loss (Video Stage)** | **`1.3–2.1 W`** (`LM5176` + 4 FETs + inductor + Rsense) | **`~0.10–0.25 W`** (`Q2/Q3` switch @ `0.6–2.0 A`) |
| **Protection Required** | `60–85 V` controller + 4× FETs + TVS + rev-pol | `SMBJ30A` TVS + `≥60 V` rev-pol + `Q2/Q3` PIT/soft-start + LC filter + **label `J10`/`J8` as `VBAT_VTX` (`4S–6S` warning for O4 Lite!)** |
| **PCB Area (`B.Cu`)** | **`~180–220 mm²`** (very tight on `36.5 × 36.5 mm`!) | **`~35–45 mm²`** (`Q2/Q3` + LC + passives — **saves ~145–175 mm²!**) |
| **Additional BOM Count** | **`~28–36` parts** (`HTSSOP-28` + 4× MOSFET + inductor + `R_sense` + comp) | **`~8–10` parts** (high-side P-FET/driver + LC + RC soft-start + `J9`) |
| **Manufacturing Complexity** | High (4-switch gate layout, Kelvin sense, loop tuning) | Low (standard FPV FC practice) |
| **Firmware Control** | `VTX_PWR_EN` (`PE10` PINIO) | `VTX_PWR_EN` (`PE10` PINIO) — **identical** |
| **Major Trade-off** | Clean fixed `9 V` even on `2S` (`6–7.3 V`) & protects `9 V`-only legacy VTX | **Unregulated `VBAT_VTX`** — requires verifying VTX/cam voltage rating before plugging in (`O4 Lite` **must** use `+5V`!) |

**Recommendation (`PROPOSED`):** **Adopt Option B.** It eliminates the single largest area, thermal, cost, and layout-risk block on the board, preserves the frozen **`36.5 × 36.5 mm`** outline comfortably, and matches the official `7.4–26.4 V` spec of DJI O3 / O4 Pro and wide-input analog VTXs. *Optional variant note:* If a customer later mandates a fixed `9 V`-only analog VTX, a tiny external 9 V BEC or separate board SKU can be offered without penalizing the base Rev 6.0 FC.

---

## 4. Final Recommended Power Topology (`PROPOSED`)
- **Input Stage:** `+VBAT` (`6.0–25.2 V`, `2S–6S`) → **`SMBJ30A`** TVS (`48.4 V` max clamp @ `12.4 A`) → **`≥ 60 V` reverse-polarity P-FET / ideal diode** *(Phase 3 MPN; `SS54` `40 V` permanently rejected!)* → **`4× 10 µF / 50–63 V` X7R MLCC bank** (onboard) + optional external `470–1000 µF` pigtail capacitor.
- **`+5V` Main Peripheral Rail (`U1`):** **`TI LMR36520ADDAR`** (`4.2–65 V` in, `70 V` transient, `2.0 A` cont synchronous buck, integrated FETs — **no external catch diode**).
- **`+3V3` Main Logic Rail (`U3`):** **`TI TLV62569DBVR`** (`2.5–5.5 V` in, `2.0 A` synchronous mini-buck, `~95%` eff). **Comparison vs LDO:** At `355 mA` max, `AP2112K-3.3` LDO dissipates `(5.0 − 3.3) × 0.355 = 0.60 W` (`ΔT ≈ +100–120 °C` in `SOT-23-5` → **unacceptable**), whereas `TLV62569` dissipates only **`~0.06 W`** (`ΔT ≈ +10 °C` → **clear winner**).
- **Independent IMU LDOs (`U14`, `U15`):** **2× `TI LP5907MFX-3.3/NOPB`** (`250 mA` ultra-low-noise, high-PSRR `SOT-23-5` LDOs) fed from **`+5V`** for maximum headroom and PSRR (`U14` → `U7` `ICM-42688-P` #1 + `U9` `BMP390`; `U15` → `U8` `ICM-42688-P` #2).
- **Protected Video Rail (`VBAT_VTX`):** `Q2/Q3` high-side `PIT` switch (`PE10`, `100 kΩ` pull-down) + LC filter + soft-start → **`J10`** (`DJI O3/O4 Pro`) & **`J8`** (wide-input analog VTX). **`J9`** selects `+5V` (default, safe for `5 V` cameras / `DJI O4 Lite`) or `VBAT_VTX`.

---

## 5. Complete Revised Power Budget (`CALCULATED` — Option B)

| Rail | Load | Typ Current | Max / Peak Current | Max Power | Notes |
|---|---|---|---|---|---|
| **`+3V3`** (`U3` `TLV62569`, `2.0 A`) | `U5` `STM32H743VIT6` (480 MHz) | `180 mA` | `260 mA` | `0.86 W` | Active w/ peripherals |
| | `U13` `W25Q256` flash (write/erase) | `10 mA` | `30 mA` | `0.10 W` | Burst flush |
| | `U12` CAN transceiver `VIO` | `2 mA` | `5 mA` | `0.02 W` | Logic side only |
| | Pull-ups, LEDs, SWD, ext. mag | `20 mA` | `60 mA` | `0.20 W` | Includes `LD1–LD3` |
| | **Subtotal `+3V3`** | **`212 mA`** | **`355 mA`** | **`1.17 W`** | `U3` loss **`~0.06 W`** (`95%` eff) |
| **`+3V3_IMU1`** (`U14` `LP5907`) | `U7` `ICM-42688-P` #1 + `U9` `BMP390` | `2.5 mA` | `10 mA` | `0.03 W` | `P_loss = 17 mW` |
| **`+3V3_IMU2`** (`U15` `LP5907`) | `U8` `ICM-42688-P` #2 | `1.5 mA` | `6 mA` | `0.02 W` | `P_loss = 10 mW` |
| **`+5V`** (`U1` `LMR36520`, `2.0 A`) | Input to `U3` (`3.3 V` @ 95% eff) | `150 mA` | `250 mA` | `1.25 W` | Internal |
| | Input to `U14` + `U15` (IMU LDOs) | `4 mA` | `16 mA` | `0.08 W` | Internal |
| | `U11` `AT7456E` analog OSD | `65 mA` | `100 mA` | `0.50 W` | Internal (`UNVERIFIED` DS `I_CC`) |
| | `U12` CAN `VCC` (dominant TX) | `20 mA` | `70 mA` | `0.35 W` | Internal |
| | `J11` GPS + ext. Mag | `40 mA` | `100 mA` | `0.50 W` | External |
| | `J12` ELRS / CRSF RX | `50 mA` | `150 mA` | `0.75 W` | External |
| | `J13` / `J14` Telemetry / Spare UART | `50 mA` | `200 mA` | `1.00 W` | External (non-simultaneous typ) |
| | `J4` Active 5 V Buzzer | `0 mA` | `40 mA` | `0.20 W` | Intermittent |
| | `J19` `WS2812B` LEDs (≤ 8–12 LEDs) | `100 mA` | `600 mA` | `3.00 W` | External (larger bars → ext. BEC) |
| | `J7` / `J9` `5 V` Cam *(only if no O4 Lite)* | `100 mA` | `200 mA` | `1.00 W` | Mutually exclusive w/ heavy LEDs |
| | **Subtotal `+5V` (All-Max Simultaneous)** | **`579 mA`** | **`1.73 A`** | **`8.63 W`** | **`13.5%` headroom** (`23%` w/o `5 V` cam); **do NOT attach `DJI O4 Lite` (`1.1 A`!) + full LED strip simultaneously!** |
| **`VBAT_VTX`** (`Q2/Q3` pass-through) | `J10` DJI O3/O4 Pro *(or `J8` Analog VTX)* | `0.5–0.8 A` | `~1.0–1.5 A` | `14 W` | Direct `VBAT` (off `<7.4 V` for DJI) |

---

## 6. Worst-Case Calculations (`CALCULATED`)

| Check | Formula / Basis | Result | Status |
|---|---|---|---|
| `U1` (`LMR36520`) `I_IN` @ `6.0 V` (`2S`), `1.73 A @ 5 V` | `8.63 W / (6.0 V × 0.89)` | **`1.62 A`** continuous | `CALCULATED` |
| `U1` (`LMR36520`) `I_IN` @ `25.2 V` (`6S`), `1.73 A @ 5 V` | `8.63 W / (25.2 V × 0.90)` | **`0.38 A`** continuous | `CALCULATED` |
| `U1` (`LMR36520`) Power Dissipation @ `25.2 V` | `8.63 W × (1/0.90 − 1)` | **`0.96 W`** (manage w/ EP thermal vias!) | `CALCULATED` |
| `U3` (`TLV62569`) Power Dissipation @ `5.0 V → 3.3 V, 0.355 A` | `1.17 W × (1/0.95 − 1)` | **`~0.06 W`** (`ΔT ≈ +10 °C`) | `CALCULATED` |
| `U3` `V_IN` Transient Safety | `U3` abs max = `6.0 V` | `U1` `+5V` output must never overshoot `>5.5 V` during load dump → Phase 3 TVS/clamp check | `CALCULATED` |
| `VBAT` TVS Clamp vs `U1` | `SMBJ30A` `V_C(max) = 48.4 V @ 12.4 A` vs `LMR36520` `65 V` (`70 V` trans) | **`+16.6 V` margin** (`PASS`) | `VERIFIED` |
| `VBAT` TVS Clamp vs `C_IN` | `50 V` MLCC has only `1.6 V` margin at `48.4 V` clamp | **Prefer `63 V` or `100 V` X7R MLCCs** in Phase 3 | `PROPOSED` |
| `VBAT` Rev-Polarity `SS54` (`40 V`) | `40 V < 48.4 V` clamp | **`FAILED` — replaced by `≥ 60 V` P-FET / ideal diode** | `FAILED` (fixed) |

---

## 7. Revised Component Shortlist (`PROPOSED` / `VERIFIED`)

- **Core MCU:** `STM32H743VIT6` (`LQFP-100`) — `VERIFIED`
- **`+5V` Buck (`U1`):** `LMR36520ADDAR` (`HSOIC-8 EP`) — `VERIFIED`
- **`+3V3` Mini-Buck (`U3`):** `TLV62569DBVR` (`SOT-23-5`) — `VERIFIED` (TI datasheet; verify distributor SKU)
- **IMU LDOs (`U14`, `U15`):** `2× LP5907MFX-3.3/NOPB` (`SOT-23-5`) — `VERIFIED`
- **IMUs (`U7`, `U8`):** `2× ICM-42688-P` (`LGA-14`) — `VERIFIED` (existing design; **stock risk on LC!**)
- **Barometer (`U9`):** `BMP390` (`LGA-10`, fallback `BMP388` which IS in stock on LC!) — `PROPOSED`
- **Blackbox Flash (`U13`):** `W25Q256JVEIQ` (`WSON-8 8×6 mm`, fallback `W25Q128JVSSIQ`) — `PROPOSED` / `UNVERIFIED`
- **Analog OSD (`U11`):** `AT7456E` (`HTSSOP-28-EP`) — `UNVERIFIED`
- **CAN Transceiver (`U12`):** **Replace `TJA1051T/3/1J` (`NRND`!)** with **`TJA1042T/3/1J`** or **`MCP2542FD-H/SN`** (`SOIC-8`) — `PROPOSED`
- **USB ESD (`U6`):** `USBLC6-2SC6` (`SOT-23-6`) — `VERIFIED`
- **Input TVS (`D1`):** `SMBJ30A` (`SMB / DO-214AA`) — `VERIFIED`
- **Removed:** `U2` (`LM5176PWPR` 9 V 4-switch buck-boost + 4× MOSFETs + inductor + `R_sense`) — **eliminated by Option B!**

---

## 8. Lion Circuits Sourcing Report (`VERIFIED` Live Check — Dec 2026)

> **Upstream Sourcing Disclosure:** Lion Circuits **"Global stock · 7–10 days"** typically aggregates inventory from upstream global authorized distributors (which may include DigiKey/Mouser upstream). No direct DigiKey or Mouser purchase links are recommended below. Fallback hierarchy: **Lion Circuits → Element14 → Arrow → Avnet → RS Components → other authorized India distributors**.

| Ref | Exact MPN | Mfg | Package | LC Part No | Lifecycle | Lion Circuits Stock & Lead Time | Unit Price (1+, excl GST) | Source URL / Fallback |
|---|---|---|---|---|---|---|---|---|
| `U5` | **`STM32H743VIT6`** | STMicro | `LQFP-100` | `LCPN10000028` | Active | **944** Global (7–10 d) | `₹1,515.71` (`₹1,090.50` @100+) | [LionCircuits](https://www.lioncircuits.com/parts/STM32H743VIT6) |
| `U1` | **`LMR36520ADDAR`** | TI | `HSOIC-8 EP` | `LCPN10066352` | Active | **3,808** Global (7–10 d) | `₹160.39` (`₹99.78` @100+) | [LionCircuits](https://www.lioncircuits.com/parts/LMR36520ADDAR) |
| `U14`/`U15` | **`LP5907MFX-3.3/NOPB`** | TI | `SOT-23-5` | `LCPN10016373` | Active | **210,000** Global (7–10 d) | `₹80.51` (`₹15.45` @50+) | [LionCircuits](https://www.lioncircuits.com/parts/LP5907MFX-3.3%2FNOPB) |
| `U12` *(old)* | **`TJA1051T/3/1J`** | NXP | `SOIC-8` | `LCPN10005454` | **`NRND`!** | 134,162 Global (7–10 d) | `₹74.92` (`₹45.05` @100+) | [LionCircuits](https://www.lioncircuits.com/parts/TJA1051T%2F3%2F1J) — **avoid for new design** |
| `U12` *(alt 1)* | **`TJA1042T/3/1J`** | NXP | `SOIC-8` | — | Verify Active | Global (7–10 d) | `₹64.49` | Listed alt on LC `TJA1051T/3/1J` page |
| `U12` *(alt 2)* | **`MCP2542FD-H/SN`** | Microchip | `SOIC-8` | — | Verify Active | Global (7–10 d) | `₹120.53` | Listed alt on LC `TJA1051T/3/1J` page |
| `D1` | **`SMBJ30A`** | Littelfuse | `SMB` | `LCPN10006054` | Active | **23,995** Global (7–10 d) | `₹72.47` (`₹14.54` @50+) | [LionCircuits](https://www.lioncircuits.com/parts/SMBJ30A) |
| `U6` | **`USBLC6-2SC6`** | STMicro | `SOT-23-6` | — | Active | In stock Global | `₹65.87` | [LionCircuits](https://www.lioncircuits.com/parts/USBLC6-2SC6) |
| `U7`/`U8` | **`ICM-42688-P`** | TDK | `LGA-14` | — | Active | **OUT OF STOCK** on LC | `₹609.24` (ref) | [LionCircuits](https://www.lioncircuits.com/parts/ICM-42688-P) → **Fallback: Element14 / Arrow / Avnet / Robu** |
| `U9` *(pref)* | **`BMP390`** | Bosch | `LGA-10` | — | Active | **IC not listed** (only eval board) | — | **Fallback: Element14 / RS / Arrow** (or use `BMP388`) |
| `U9` *(alt)* | **`BMP388`** | Bosch | `LGA-10` | — | Active | **IN STOCK** on LC | `₹942.13` | [LionCircuits](https://www.lioncircuits.com/parts/BMP388) |
| `U13` | **`W25Q256JVEIQ`** | Winbond | `WSON-8` | — | Active | Bare IC not found in LC search | — | **Fallback: Element14 / Arrow / Avnet / RS** (same for `W25Q128JVSSIQ`) |
| `U3` | **`TLV62569DBVR`** | TI | `SOT-23-5` | — | Active | Not indexed in LC search | — | Check LC BOM tool directly → **Fallback: Element14 / RS / Avnet** |
| `U11` | **`AT7456E`** | Zhongkewei | `HTSSOP-28-EP` | — | `UNVERIFIED` | Not checked on LC | — | Verify authorized distributor in Phase 3 |

> **Key Sourcing Risk Finding:** **`TJA1051T/3/1J` is flagged `NRND` (Not Recommended for New Designs)** on Lion Circuits! Switching to **`TJA1042T/3/1J`** (`₹64.49`, cheaper!) or **`MCP2542FD-H/SN`** (`₹120.53`, CAN FD) eliminates immediate obsolescence risk.

---

## 9. Revised SPI Peripheral & CS Allocation (`PROPOSED` — Shared `SPI1`)

| Bus | Connected Devices | Pins (LQFP-100) | Mode / Clock | Bandwidth & Latency Analysis | Status |
|---|---|---|---|---|---|
| **`SPI1`** *(Shared Dual-IMU)* | **`U7` `ICM-42688-P` #1** (`IMU1_CS`, `PC4` `EXTI4`) + **`U8` `ICM-42688-P` #2** (`IMU2_CS`, `PC5` `EXTI5`) | `PA5` (`SCK`), `PA6` (`MISO`), `PD7` (`MOSI`) + 2× independent CS | Mode 0/3 · up to `24 MHz` (`20 MHz` nominal) | 14-byte burst @ `20 MHz` = **`5.6 µs`/IMU** → at `8 kHz` (`125 µs`), **`4.5%` each / `~9%` combined!** Clean MISO tri-state when `CS=HIGH` | **`PROPOSED`** |
| **`SPI2`** *(Dedicated OSD)* | `U11` `AT7456E` Analog OSD (`PB12` `OSD_CS`) | `PB13` (`SCK`), `PB14` (`MISO`), `PB15` (`MOSI`) | Mode 0 · ≤ `10 MHz` | Completely isolated from IMUs | **`VERIFIED`** |
| **`SPI3`** *(Dedicated Flash)* | `U13` `W25Q256JVEIQ` 32 MB (`PD15` `FLASH_CS`) | **`PB3` (`SCK`), `PB4` (`MISO`), `PB5` (`MOSI`)** *(fixes prior Excel typo `PC10–12`!)* | Mode 0/3 · up to `50+ MHz` | **100% isolated from IMUs** — zero blackbox stall risk | **`VERIFIED`** |
| **`SPI4`** *(Freed!)* | *None* — **`PE12`/`PE13`/`PE14` freed** | `PE12`, `PE13`, `PE14` | — | Reserved for expansion / future variant | **`PROPOSED`** |

> **Dual-IMU Independence Preserved:** Both `ICM-42688-P` sensors retain **independent `LP5907` LDOs**, **independent local decoupling**, **independent `CS` signals**, and **independent `EXTI` interrupts** (`PC4`, `PC5`). Only the `SCK`/`MISO`/`MOSI` lines are shared.

---

## 10. Revised MCU Pin Allocation Summary (`STM32H743VIT6` LQFP-100)

| Subsystem | Pins | AF / Signal | Change vs Initial Phase 2 |
|---|---|---|---|
| **IMU #1 + IMU #2** | `PA5`, `PA6`, `PD7` + `IMU1_CS` + `IMU2_CS` + `PC4` (`INT1`), `PC5` (`INT2`) | `AF5 (SPI1)` + `GPIO_OUT` + `EXTI4/5` | **Shared `SPI1`** (exact `IMU1_CS`/`IMU2_CS` GPIOs to lock in Phase 3) |
| **Freed Expansion** | `PE12`, `PE13`, `PE14`, `PE11` *(old `CAM_SW`)*, `PC10–12`, `PD2` | `GPIO / Spare` | Freed `SPI4` + unused `CAM_SW` |
| **Analog OSD (`U11`)** | `PB12` (`CS`), `PB13`, `PB14`, `PB15` | `AF5 (SPI2)` | Unchanged |
| **Blackbox Flash (`U13`)** | `PD15` (`CS`), **`PB3`, `PB4`, `PB5`** | `AF6/AF7 (SPI3)` | Fixed typo in `Timer_DMA_Conflicts` (`PC10–12` → `PB3–5`) |
| **Barometer (`U9`)** | `PB10` (`SCL`), `PB11` (`SDA`) | `AF4 (I2C2)` | Unchanged |
| **Ext. Mag + Exp (`J11`/`J15`)** | `PB6` (`SCL`), `PB7` (`SDA`) | `AF4 (I2C1)` | Unchanged |
| **DroneCAN (`U12`)** | `PD0` (`RX`), `PD1` (`TX`) | `AF9 (FDCAN1)` | Transceiver updated from `TJA1051T/3/1J` (`NRND`) |
| **Motors `M1–M8`** | `PB0/PB1` (`TIM3_CH3/4`), `PA0–PA3` (`TIM5_CH1–4`), `PD12/PD13` (`TIM4_CH1/2`) | `AF2` | Unchanged (DMA streams to lock in Phase 3) |
| **USB-C (`J2`)** | `PA11` (`DM`), `PA12` (`DP`) | `AF10 (OTG_FS)` | Unchanged (`12 Mbps` FS only) |
| **VTX PIT Switch** | `PE10` | `GPIO_OUT` | Controls `Q2/Q3` switching **`VBAT_VTX`** |
| **ADC Monitoring** | `PC0` (`VBAT`), `PC1` (`CURR`) | `ADC123_INP10/11` | Unchanged |

---

## 11. Revised Connector Pinout (Changes Only — Option B)

| Connector | Function | Change from Initial Phase 2 | Safety Note |
|---|---|---|---|
| **`J8`** | `ANALOG_VTX` (4p) | Pin 1: **`+9V_VTX` → `VBAT_VTX`** (`Q2/Q3` PIT-switched) | Only connect wide-input VTX (`7–36 V`)! |
| **`J9`** | `CAM_PWR_SEL` (3p jumper) | Pad 1: **`+5V`** (default), Pad 2: `CAM_PWR`, Pad 3: **`VBAT_VTX`** | Set to `+5V` for `5 V` cameras / `DJI O4 Lite`! |
| **`J10`** | `DJI_O3_HD_VTX` (6p) | Pin 1: **`+9V_VTX` → `VBAT_VTX`** (`Q2/Q3` PIT-switched) | Safe for `DJI O3` & `O4 Pro` (`7.4–26.4 V`). **Silkscreen warning: NOT for `O4 Lite` on 4S–6S!** |
| *All others* | `J1–J7`, `J11–J16`, `J19`, `J21` | **Unchanged** | See [Connector_Pinout.xlsx](Connector_Pinout.xlsx) |

---

## 12. Revised Three-Firmware Compatibility Matrix (Deltas Only)

| Subsystem | Betaflight (4.5+) | INAV (7.x/8.x+) | ArduPilot (4.5+) | Status |
|---|---|---|---|---|
| **Shared `SPI1` Dual `ICM-42688-P`** | **Full** (`GYRO_1_SPI_INSTANCE = SPI1`, `GYRO_2_SPI_INSTANCE = SPI1` w/ separate CS/EXTI) | **Full** (separate CS pins) | **Full** (ChibiOS `SPIDEV` handles shared bus w/ mutex/CS) | **`VERIFIED`** (standard dual-IMU pattern) |
| **`VBAT_VTX` PIT Switch (`PE10`)** | **Full** (`PINIO 1`) | **Full** (`PINIO`) | **Full** (`RELAY`/`GPIO`) | **`VERIFIED`** |
| **CAN (`TJA1042T/3/1J` / `MCP2542FD-H/SN`)** | Limited/unused | Limited | **Full** (DroneCAN; drop-in 3.3 V VIO) | **`PROPOSED`** |
| **`BMP390` (or `BMP388` fallback)** | **Full** (`BMP388` driver) | **Full** (verify chip ID) | **Full** (`BMP388` driver) | **`VERIFIED`** |
| **`W25Q256JVEIQ` (32 MB, `SPI3`)** | Verify `0xEF4019` 4-byte addr | Verify 4-byte addr | Verify DataFlash over SPI | **`UNVERIFIED`** (`W25Q128` fallback) |

---

## 13. PCB Area Comparison (`36.5 × 36.5 mm` Outline Preserved) (`CALCULATED`)

| Block | Initial Phase 2 (Option A: `LM5176` 9 V) | **Optimized Phase 2R (Option B: `VBAT_VTX`)** | Area Delta |
|---|---|---|---|
| `+5V` Buck (`LMR36520` + inductor + caps) | `~85 mm²` | `~85 mm²` | `0 mm²` |
| **`+9V` 4-Switch Buck-Boost (`LM5176` + 4× FET + L + Rsense)** | **`~180–220 mm²`** | **`0 mm²` (REMOVED)** | **`−180 to −220 mm²`** |
| **`VBAT_VTX` Switch (`Q2/Q3` + LC + soft-start + `J9`)** | `~25 mm²` | `~40 mm²` | `+15 mm²` |
| `+3V3` Mini-Buck (`TLV62569` + tiny `1–2.2 µH` + caps) | `~30 mm²` | `~30 mm²` | `0 mm²` |
| 2× IMU LDOs (`LP5907` + local caps) | `~35 mm²` | `~35 mm²` | `0 mm²` |
| Input Protection (`SMBJ30A` + `≥60 V` rev-pol + MLCC bank) | `~80 mm²` | `~80 mm²` | `0 mm²` |
| **Total Power & Protection Area** | **`~435–475 mm²`** *(~33–36% of one side!)* | **`~270 mm²`** *(~20% of one side!)* | **`−165 to −205 mm²` SAVED!** |

**Result:** **No board enlargement needed** — `36.5 × 36.5 mm` (`30.5 × 30.5 mm` M3) easily accommodates Option B with generous ground return copper, sensor keepout around `U7`/`U8`/`U9`, and thermal vias under `U1`.

---

## 14. Updated Engineering Risk Register

| ID | Risk | Severity | Mitigation | Status |
|---|---|---|---|---|
| `R-01` | ~~`LM5176` PCB area on `36.5 × 36.5 mm`~~ | ~~HIGH~~ | **Resolved by Option B** (saves `~165–205 mm²`) | **`CLOSED` (if Option B approved)** |
| `R-02` | `W25Q256` 4-byte addressing across BF / INAV / AP | MEDIUM | Bench-verify JEDEC `0xEF4019`; keep `W25Q128JVSSIQ` fallback | **`UNVERIFIED`** |
| `R-03` | **`TJA1051T/3/1J` flagged `NRND` on Lion Circuits** | **HIGH** | Replace with **`TJA1042T/3/1J`** (`₹64.49`) or **`MCP2542FD-H/SN`** (`₹120.53`) | **`OPEN — Phase 2R Gate`** |
| `R-04` | `ICM-42688-P`, `BMP390`, `W25Q256`, `TLV62569` LC stock gaps | **HIGH** | Procure via Element14 / Arrow / Avnet / RS India; keep `BMP388` (`₹942.13` in stock on LC) as fallback | **`OPEN — Phase 3`** |
| `R-05` | User plugs **`DJI O4 Lite` (`3.7–13.2 V` max)** into `J10` (`VBAT_VTX`) on `4S–6S` | **HIGH** | Bold silkscreen warning (`VBAT_VTX 2S-6S! NO O4 LITE!`); document `+5V` supply option | **`OPEN — Phase 3/4`** |
| `R-06` | `U1` (`LMR36520` `2.0 A`) overload if long LED strip + O4 Lite + peripherals run together | MEDIUM | Document max simultaneous `+5V` load (`≤ 1.7 A` w/o O4 Lite; recommend ext. 5 V BEC for heavy LEDs) | **`OPEN — Phase 3`** |
| `R-07` | `SMBJ30A` `48.4 V` clamp vs `50 V` MLCCs & rev-pol stage | **HIGH** | Select `63 V`/`100 V` X7R MLCCs + `≥60 V` rev-pol P-FET/ideal diode in Phase 3 | **`OPEN — Phase 3`** |
| `R-08` | `AT7456E` exact datasheet & authorized India sourcing | MEDIUM | Verify before locking Phase 3 BOM | **`UNVERIFIED`** |
| `R-09` | `SPI3` typo (`PC10–12` vs `PB3–5`) in old `Timer_DMA_Conflicts` sheet | LOW | Fixed in this review; sync `.xlsx` after Gate approval | **`FIXED`** |

---

## 15. List of Changes from Approved Phase 1 Architecture

1. **Removed `9 V` 4-switch synchronous buck-boost (`U2` `LM5176`/`LM5177`)** *(pending approval)* → replaced by **protected, PIT-switched `VBAT_VTX`** feeding `J10` (`DJI O3/O4 Pro`, official `7.4–26.4 V`) and `J8` (wide-input analog VTX), plus `J9` jumper selecting `+5V` (default) vs `VBAT_VTX`.
2. **Changed dual-IMU SPI allocation** *(pending approval)* from **2 separate buses (`SPI1` + `SPI4`)** to **shared `SPI1`** (`U7` + `U8` with independent `CS`, `EXTI`, decoupling, and `LP5907` LDOs). `SPI2` (`AT7456E`) and `SPI3` (`W25Q256`) remain **100% isolated**.
3. **Flagged `TJA1051T/3/1J` as `NRND`** (live Lion Circuits finding) → recommended **`TJA1042T/3/1J`** or **`MCP2542FD-H/SN`**.
4. **Locked `U1` (`LMR36520ADDAR`) & `U14`/`U15` (`LP5907MFX-3.3/NOPB`)** with live-verified Lion Circuits stock/pricing and documented sourcing gaps for `ICM-42688-P`, `BMP390`, `W25Q256`, and `TLV62569`.
5. **Corrected `SPI3` documentation mismatch** (`PB3`/`PB4`/`PB5` vs `PC10`/`PC11`/`PC12`) and freed unused `PE11` (`CAM_SW`) + `PE12–14` (`SPI4`).

---

> **PHASE 2 CORRECTION GATE — STOPPED.** Awaiting explicit user approval before modifying any `.xlsx` sheets or starting **Phase 3 (Hierarchical KiCad Schematics & BOM)**.
