# DRONE_FC Rev 6.0 — Power Tree, Regulator Topology & Worst-Case Power Budget

> **Phase:** `PHASE 2 — AWAITING APPROVAL`  
> **Operating Input:** **`2S–6S LiPo` (`6.0–25.2 V` continuous; `48.4 V` max TVS clamp)**  
> **Key Mandate:** Zero external catch-diode thermal hazards; regulated `+9V` across full `2S–6S` range; independent low-noise IMU LDOs; efficient `+3V3` logic mini-buck.

---

## 1. Power-Tree Diagram (`PROPOSED`)

```mermaid
flowchart TD
    VBAT["+VBAT: 2S-6S LiPo (6.0-25.2 V)\n+ SMBJ30A TVS (48.4 V clamp @ 12.4 A)\n+ Reverse-Polarity Stage (TBD Phase 3)\n+ 4x 10 uF/50-63 V X7R MLCC Bulk"]

    VBAT --> U1["U1: +5V Synchronous Buck\nTI LMR36520ADDAR (4.2-65 V, 2.0 A cont)\nNo external catch diode"]
    VBAT --> U2["U2: +9V 4-Switch Sync Buck-Boost\nTI LM5176PWPR (4.2-55 V, 60 V abs)\n[Alt: LM5177 85 V abs] — Regulates 9 V on 2S-6S!"]
    VBAT --> ADC["VBAT_ADC Divider -> PC0 (ADC1_IN10)\n(25.2 V -> 2.86 V max + clamp + RC)"]

    USB["J2 USB-C VBUS (5.0 V / 0.5-1.0 A)\n+ USBLC6 ESD + C49/C50"] --> OR["Power-OR (5 V vs USB)"]
    U1 --> OR

    OR --> U3["U3: +3V3 Sync Mini-Buck\nTI TLV62569DBVR (2.5-5.5 V, 2.0 A, ~95% eff)\nReplaces hot AP2112K-3.3!"]

    U1 --> U14["U14: TI LP5907MFX-3.3 (250 mA)\nUltra-low-noise LDO #1 -> +3V3_IMU1"]
    U1 --> U15["U15: TI LP5907MFX-3.3 (250 mA)\nUltra-low-noise LDO #2 -> +3V3_IMU2"]
    U1 --> PER5["+5V External Peripherals:\nGPS (J11), ELRS (J12), UART3/7,\nCAN 5V (U12), OSD dig (U11), BZ, WS2812B"]

    U2 --> PIT["Q2/Q3 High-Side VTX PIT Switch\n(VTX_PWR_EN) -> +9V_VTX"]
    PIT --> VID["J10 DJI O3/O4/O4 Pro (6p)\nJ8 Analog VTX (4p)\nJ7 CAM1 (3p via J9)"]

    U3 --> DIG33["+3V3 Digital Logic:\nSTM32H743 (U5), W25Q256 (U13),\nCAN VIO (U12), Pull-ups, Debug"]
    U14 --> L1LOAD["U7 ICM-42688-P #1 + U9 BMP390"]
    U15 --> L2LOAD["U8 ICM-42688-P #2"]
```

---

## 2. Worst-Case Power Budget (`CALCULATED` — verify final MPNs in Phase 3)

| Rail | Consumer | Typ Current | Max / Peak Current | Power (Max) | Budget Notes |
|---|---|---|---|---|---|
| **`+3V3`** (`U3` `TLV62569DBVR`, `2.0 A`) | `U5` `STM32H743VIT6` (480 MHz active) | `180 mA` | `260 mA` | `0.86 W` | Typical H743 @ 480 MHz w/ peripherals |
| | `U13` `W25Q256JVEIQ` (write/erase peak) | `10 mA` | `30 mA` | `0.10 W` | Burst during blackbox flush |
| | `U12` `TJA1051T/3/1J` `VIO` logic | `2 mA` | `5 mA` | `0.02 W` | Logic side only (`VCC` is on `+5V`) |
| | Pull-ups, LEDs, `SWD`, `I2C1` ext. | `20 mA` | `60 mA` | `0.20 W` | Includes `LD1–LD3` & external mag |
| | **Subtotal `+3V3`** | **`212 mA`** | **`355 mA`** | **`1.17 W`** | **Only `~0.06 W` loss in `TLV62569` (vs `0.60 W` in `AP2112K`!)** |
| **`+3V3_IMU1`** (`U14` `LP5907`) | `U7` `ICM-42688-P` #1 + `U9` `BMP390` | `2.5 mA` | `10 mA` | `0.03 W` | `P_loss = (5.0−3.3)×0.01 = 17 mW` (ice cold!) |
| **`+3V3_IMU2`** (`U15` `LP5907`) | `U8` `ICM-42688-P` #2 | `1.5 mA` | `6 mA` | `0.02 W` | `P_loss = (5.0−3.3)×0.006 = 10 mW` (ice cold!) |
| **`+5V`** (`U1` `LMR36520ADDAR`, `2.0 A`) | Input to `U3` (`3.3 V` @ 95% eff) | `150 mA` | `250 mA` | `1.25 W` | `I_5V ≈ (3.3×0.355)/(5.0×0.95) ≈ 0.25 A` |
| | Input to `U14` + `U15` (IMU LDOs) | `4 mA` | `16 mA` | `0.08 W` | Negligible |
| | `U11` `AT7456E` analog OSD | `65 mA` | `100 mA` | `0.50 W` | Verify exact datasheet `I_CC` in Phase 3 |
| | `U12` `TJA1051T/3/1J` `VCC` (dominant) | `20 mA` | `70 mA` | `0.35 W` | Burst during CAN TX |
| | `J11` GPS + external Mag (M9N/M10) | `40 mA` | `100 mA` | `0.50 W` | External peripheral |
| | `J12` ELRS / CRSF RX | `50 mA` | `150 mA` | `0.75 W` | Peak during telemetry TX |
| | `J13` / `J14` Telemetry / Spare UART | `50 mA` | `200 mA` | `1.00 W` | External telemetry radio |
| | `J4` Active 5 V Buzzer | `0 mA` | `40 mA` | `0.20 W` | Intermittent |
| | `J19` `WS2812B` LED strip (max 8–12 LEDs) | `100 mA` | `600 mA` | `3.00 W` | Larger LED bars must use external BEC |
| | **Subtotal `+5V`** | **`479 mA`** | **`1.53 A`** | **`7.63 W`** | **Leaves `23%` continuous margin on `2.0 A` `LMR36520`!** |
| **`+9V`** (`U2` `LM5176PWPR` 4-sw) | `J10` DJI O3 / O4 / O4 Pro *(or `J8` analog VTX)* | `800 mA` | `1.50 A` | `13.5 W` | Peak at max RF TX power (O3/O4 Pro ~10–14 W) |
| | `J7` Analog Camera (`CAM1`) | `100 mA` | `200 mA` | `1.8 W` | Only populated in analog config |
| | **Subtotal `+9V`** | **`900 mA`** | **`1.70 A`** | **`15.3 W`** | **Design `LM5176` for `2.0 A` cont / `2.5 A` peak** |
| **Total Board (`+VBAT`)** | Combined (`+5V` @ 90%, `+9V` @ 90%) | **`~11.7 W`** | **`~25.5 W` max** | — | **`I_BAT @ 6.0 V (2S)` ≈ `4.25 A` peak!!** |

> **CRITICAL `2S` CALCULATION (`CALCULATED`):** At `V_IN = 6.0 V` (`2S` depleted) delivering `1.7 A @ 9 V` (`15.3 W`), `U2` input current is **`I_IN = 15.3 / (6.0 × 0.88) ≈ 2.90 A`**, and **switch/inductor peak current hits `~3.8–4.2 A`!** `LM5176` external MOSFETs and inductor MUST be rated for **`I_sat ≥ 6 A` and `I_rms ≥ 4.5 A`** in Phase 3!

---

## 3. Regulator Topology Comparison & Shortlist Decision

| Rail | Candidate | `V_IN` Range | Abs Max | Topology | Result |
|---|---|---|---|---|---|
| **`U1` (+5 V)** | **`LMR36520ADDAR`** | `4.2–65 V` | `70 V` trans | **Synchronous Buck** (`2.0 A`) | **PRIMARY** — eliminates catch diode, `+21.6 V` clamp margin |
| `U1` alt | `TPS54360DDAR` | `4.5–60 V` | `65 V` | Async Buck (`3.5 A`) | Fallback only (requires big `SMB`/`SMC` catch diode) |
| **`U2` (+9 V)** | **`LM5176PWPR`** | `4.2–55 V` | `60 V` | **4-Switch Sync Buck-Boost** | **PRIMARY** — true `2S–6S → 9 V`, `11.6 V` clamp margin |
| `U2` alt | **`LM5177`** | `3.5–60 V` | `85 V` | 4-Switch Sync Buck-Boost | **ALT** — huge `+36.6 V` clamp margin (verify stock/footprint) |
| `U2` rejected | ~~`TPS55288`~~ | `2.7–36 V` | `36 V` | Integrated 4-switch | **REJECTED** — destroyed by `SMBJ30A` `48.4 V` clamp! |
| **`U3` (+3.3 V)** | **`TLV62569DBVR`** | `2.5–5.5 V` | `6 V` | **Synchronous Mini-Buck** (`2.0 A`) | **PRIMARY** — `95%` eff, `~0.06 W` loss |
| **`U14`/`U15`** | **`LP5907MFX-3.3`** | `2.2–5.5 V` | `6 V` | **Ultra-Low-Noise LDO** (`250 mA`) | **PRIMARY** — independent IMU1 & IMU2 rails from `+5V` |

---

## 4. Open Electrical Checks for Phase 3
1. **Reverse-Polarity Protection:** Select `≥ 60 V`-rated P-FET or ideal diode controller (do **not** use `SS54` `40 V`!).
2. **`LM5176` Board Area Study:** Verify `LM5176PWPR` (`HTSSOP-28`) + 4× compact `3×3 mm` MOSFETs + inductor fit cleanly on `B.Cu` inside `36.5 × 36.5 mm` — if tight, evaluate expanding outer PCB to **`40 × 40 mm`** (preserving **`30.5 × 30.5 mm`** M3 mounting holes!).
3. **Input MLCC Derating:** Confirm `63 V` or `100 V` MLCCs vs `50 V` under `48.4 V` TVS clamp.
4. **Power-OR (`U1` vs `USB-C`):** Replace lossy `SS14` with low-`Vf` `60 V` Schottky or ideal-diode switch so `U3` (`+3V3`) receives full `≥ 4.6 V` from USB-C without brownout.
