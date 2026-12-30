# DRONE_FC Rev 6.0 — Phase 1: Requirements, Baseline Audit & Gap Analysis

> **Document Status:** `PHASE 1 — AWAITING APPROVAL` (Do NOT begin Phase 2 or modify PCB/schematic until approved)  
> **Baseline Inspected:** `DRONE_FC` Rev 4.0 schematic / Rev 5.1 PCB (`subasri7123/AI/drone_controller_board`)  
> **Target:** Production-oriented `36.5 × 36.5 mm` (`30.5 × 30.5 mm` M3 mounting) `STM32H743VIT6` flight controller for 5″–7″ FPV platforms  
> **Primary Firmware:** Betaflight (`PROPOSED`) | **Secondary:** INAV, ArduPilot (`PROPOSED`)

---

## Status Legend
- **`VERIFIED`**: Supported by a manufacturer datasheet, official manual, or inspected project file.
- **`CALCULATED`**: Derived mathematically from documented electrical parameters.
- **`PROPOSED`**: Engineering recommendation awaiting approval.
- **`UNVERIFIED`**: Requires further datasheet/firmware check or physical bench test.
- **`FAILED`**: Violates an electrical, thermal, mechanical, or documentation requirement.

---

## 1. Existing Baseline Inventory & Revision Drift (`FAILED`)

Inspection of `/home/antigravity/subasri7123/AI/drone_controller_board/` uncovered **major revision drift** across the three core design files:

| Artifact | Actual Revision | Key Drift Observed | Status |
|---|---|---|---|
| `DRONE_FC.kicad_sch` (8 sheets) + `DRONE_FC.net` | **Rev 4.0** | Still contains removed parts `J18` (microSD), `J20` (`CAM2`), `U14` (`TS5A3159`), `U4` (2nd LDO). Missing `FB2`, `C49–C54`, `R46–R48`, `J21`, `FID1–FID6`. | **`FAILED`** |
| `BOM_drone_fc.csv` | **Rev 2.0 / 3.0** | Lists **`U2 = TPS54231DRG4` (28 V max!)**, `U4` populated, `U14` populated, `U13` `[DNP]`, `D3 = SS34` (40 V), `D4 = SS14` (1 A). Only `21/72` unique parts have MPNs in schematic (`kicad-happy` `SS-001`). | **`FAILED`** |
| `DRONE_FC.kicad_pcb` + `generate_drone_pcb_v5.py` | **Rev 5.1** | Unrouted placement only (`143` footprints, `128` nets, `0` overlaps). Missing `DEC-1` radial decoupling orientation on N/S of `U5`, `J11` 3D slot faces inward, overlapping `Jxx` silkscreen refs. | **`FAILED`** |
| `erc_drone_fc.rpt` | **Rev 4.0** | `0` errors, **`302` warnings**, and **4 ERC checks suppressed** (`global label once`, `4-way junction`, `SPICE model`, `footprint filter mismatch`). | **`UNVERIFIED`** |
| `PCB_DESIGN_RULES.md` | **Rev 5.1** | Up to date (10+ FC benchmark, `DEC-1` rule, stackup, verification gates). | **`VERIFIED`** |

> **Root cause:** Iterative PCB script updates (`generate_drone_pcb_v5.py`) bypassed schematic capture, breaking single-source-of-truth synchronization. **Rev 6.0 will strictly lock schematic → netlist → BOM → PCB.**

---

## 2. Verified Manufacturer Component Facts

| Ref | Component | Verified Key Ratings | Source | Status |
|---|---|---|---|---|
| `D1` | **Littelfuse `SMBJ30A`** | `V_RWM = 30 V`, `V_BR = 33.3–36.8 V`, **`V_C(max) = 48.4 V @ 12.4 A`**, `600 W` peak | [Littelfuse SMBJ30A](https://www.littelfuse.com/products/overvoltage-protection/tvs-diodes/surface-mount/smbj/smbj30a) | **`VERIFIED`** |
| `U1`, `U2` | **TI `TPS54360DDAR`** | `4.5–60 V` op (`65 V` abs max), `3.5 A` cont / `4.5 A` min peak, `92 mΩ` HS FET, `0.8 V ±1%` Vref, `100 kHz–2.5 MHz`, **asynchronous**, HSOIC-8 PowerPAD | [TI TPS54360](https://www.ti.com/product/TPS54360/part-details/TPS54360DDAR) | **`VERIFIED`** |
| `U9` | **Bosch `BMP388`** | LGA-10, `±8 Pa` (`±0.5 m` typ relative accuracy) | [Bosch BMP388 DS](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp388-ds001.pdf) | **`VERIFIED`** |
| *Alt `U9`* | **Bosch `BMP390`** | LGA-10, **`±3 Pa` (`±0.25 m` typ relative accuracy, `0.02 Pa` RMS noise)** | [Bosch BMP390 DS](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp390-ds002.pdf) | **`VERIFIED`** |
| `J10` | **DJI O3 / O4 Pro / O4** | O3 & O4 Pro: `7.4–26.4 V` (2S–6S). **Standard O4 Air Unit: `3.7–13.2 V` (max 3S)** — regulated **`9 V`** supports ALL variants safely! | [DJI O3 Manual](https://dl.djicdn.com/downloads/DJI_O3_Air_Unit/20221123/DJI_O3_Air_Unit_User_Manual_v1.0_EN.pdf) | **`VERIFIED`** |
| `U5` | **ST `STM32H743VIT6`** | LQFP-100, 480 MHz Cortex-M7, 2 MB Flash, 1 MB RAM | [ST AN4938](https://www.st.com/resource/en/application_note/an4938-getting-started-with-stm32h74xig-and-stm32h75xig-mcu-hardware-development-stmicroelectronics.pdf) | **`VERIFIED`** |

---

## 3. Comprehensive Engineering Gap Analysis (Rev 5.1 → Rev 6.0)

### 3.1 Critical Electrical & Thermal Hazards (`FAILED`)
1. **`ISS-01` — `C1` (`35 V` Tantalum) Overvoltage / Derating Failure (`FAILED`):**
   - `SMBJ30A` clamps up to **`48.4 V`**. A `35 V` tantalum capacitor has **0% margin** under clamping AND fails standard 50% tantalum voltage derating even at steady **6S LiPo (`25.2 V > 17.5 V`)**!
   - Also `C1`'s netlist value (`470 µF / 35 V`) cannot physically fit in `CP_EIA-7343-20` Case-D.
   - **Rev 6.0 Fix (`PROPOSED`):** Replace onboard bulk `C1` with **`50 V`-rated MLCC bank (`2–4× 10 µF / 50 V 1206` X7R)** (derated appropriately) + optional external `470–1000 µF / 35–50 V` low-ESR electrolytic on the XT60 pigtail.
2. **`ISS-02` — `D4` (`SS54`) Voltage Rating Hazard (`FAILED`):**
   - `SS54` is rated **`40 V` max** — BELOW the `SMBJ30A` clamp voltage of **`48.4 V`**!
   - **Rev 6.0 Fix (`PROPOSED`):** Use `60 V` Schottky (or remove series diode on `VBAT` if feeding bucks directly, keeping `SMBJ30A` + ideal diode / P-FET reverse polarity if required).
3. **`ISS-03` — `U1` (`TPS54360DDAR` Async Buck) Catch Diode Thermal Overload (`CALCULATED` / `FAILED`):**
   - At `V_IN = 25.2 V → V_OUT = 5.0 V`, duty cycle `D ≈ 0.21`. At `3.5 A` continuous load, the catch diode `D2` conducts `79%` of the period: `I_D,avg ≈ 2.77 A`, `P_D2 ≈ 2.77 A × 0.60 V ≈ 1.66 W` (`CALCULATED`).
   - In a small **`D_SMA`** package (`Rθ_JA ≈ 75–90 °C/W` on dense copper), `1.66 W` causes **`> 125 °C` temperature rise** → **thermal failure!**
   - **Rev 6.0 Fix (`PROPOSED`):** Either (a) switch `U1`/`U2` to **60 V-capable synchronous bucks** (no external catch diode — drastically smaller & cooler), OR (b) derate `U1` continuous rating to **`2.0–2.5 A`** with a **`60 V / 5 A` `SMB`/`SMC` catch diode** and dedicated thermal copper.
4. **`ISS-04` — `2S` LiPo Headroom on `+9V` Buck (`FAILED`):**
   - A `2S` LiPo (`6.0–8.4 V`) is **below `9.0 V`**. `U2` cannot output regulated `9 V` on `2S`.
   - **Rev 6.0 Fix (`PROPOSED`):** Explicitly specify **`3S–6S` (`10.0–25.2 V`)** for regulated `+9V` output (still `2S`-operable for MCU/5 V logic only).
5. **`ISS-05` — Potential `SPI3` Bus Conflict (`U8` IMU2 vs `U13` Flash) (`UNVERIFIED` / High Risk):**
   - `BOM_drone_fc.csv` mentions `SPI3` for **both** `U8` (`ICM-42688-P` #2) and `U13` (`W25Q128` flash). Sharing an SPI bus between a gyro and NOR flash **stalls gyro sampling during blackbox writes**.
   - **Rev 6.0 Fix (`PROPOSED`):** Assign **3 independent SPI buses** (`SPI1` = IMU1 `U7`, `SPI4` = IMU2 `U8`, `SPI2` = OSD `U11`, `SPI3` = Flash `U13`), verified directly against `STM32H743VIT6` LQFP-100 alternate functions in Phase 2!
6. **`ISS-06` — `U1` / `U2` Compensation Network (`FS-001`) (`UNVERIFIED`):**
   - `kicad-happy` flagged missing compensation cap on `U1`/`U2` `COMP` pins — verify `C5`/`C12` + `R4`/`R9` RC compensation topology directly against TI `TPS54360` datasheet eqs. in Phase 3.

### 3.2 Mechanical, Placement & Documentation Gaps
7. **`ISS-07` — `DEC-1` Decoupling Capacitor Orientation (`FAILED`):** North & South `U5` decoupling caps (`C20–C29`, `C33–C34`, `C19`, `C14`, `C16`) are rotated `0°` (broadside) instead of `90°` (perpendicular/radial to pin rows).
8. **`ISS-08` — `J11` (`JST_GH6`) 3D Model Orientation (`FAILED`):** Mating slot visually faces inward in `DRONE_FC_Rev5_1_3D_Iso_Bottom.png`.
9. **`ISS-09` — Overlapping Silkscreen (`FAILED`):** Auto-generated `Jxx` designators overlap pin-name labels (`BAT+ GND`, `M5-M8`, `3V|DIO|CLK|G`, etc.).
10. **`ISS-10` — Missing Battery Current-Sensing / ADC Divider Audit (`UNVERIFIED`):** Verify `VBAT` divider ratio (`25.2 V → ≤ 3.0 V` into `STM32H743` 3.3 V ADC) + Schottky/Zener clamp + `CURR` input RC filter for `4-in-1 ESC` analog current sensor.
11. **`ISS-11` — Missing `CAN` ESD Protection & Optional CMC (`PROPOSED`):** Add dedicated CAN ESD array (e.g., `PESD2CAN` / `NUP2105L` — to be verified in Phase 2) right at `J16`.
12. **`ISS-12` — Unchecked ERC Warnings & Missing MPNs (`FAILED`):** `302` ERC warnings unreviewed; 4 ERC checks disabled; only `21/72` unique parts have verified MPNs.
13. **`ISS-13` — `U10` (`BMM150`) Onboard Magnetometer Magnetic Compatibility (`PROPOSED`):** With dual buck inductors on `B.Cu` inside `36.5 × 36.5 mm`, onboard magnetometer accuracy is compromised. Recommend keeping **external GPS+Mag on `J11`** as primary and either keeping `U10` DNP or removing it cleanly to save space & quiet routing.
14. **`ISS-14` — `W25Q128` (16 MB) vs `W25Q256` / `W25N01GV` (128 MB) (`PROPOSED`):** Evaluate `W25Q128JVSIQ` (16 MB — fine for 10–15 min Betaflight logs) vs pin-compatible `W25Q256` (32 MB) in Phase 2.
15. **`ISS-15` — Missing `DRONE_FC` Folder Restructuring (`PROPOSED`):** Current flat directory mixes Rev 3.1/4.0/5.0/5.1 artifacts. Restructure cleanly into `01_Requirements/` … `12_Revision_History/` for Rev 6.0 (keeping Rev 5.1 archived).

---

## 4. Preliminary Power Budget (`CALCULATED` / `UNVERIFIED` — finalize in Phase 2)

| Rail | Source | Load Consumers | Typical Current | Max Continuous Design Target | Notes |
|---|---|---|---|---|---|
| `+VBAT` | `3S–6S LiPo` (`10.0–25.2 V`) | `U1`, `U2`, `VBAT` divider, `J5` pass-through | — | — | `2S` unsupported for regulated `+9V` |
| **`+5V`** | `U1` (5 V buck) | `U3` (3.3 V LDO), GPS, ELRS RX, `AT7456E` dig, buzzer, `WS2812B` LEDs, telemetry | `~0.6–1.0 A` | **`2.5 A` cont** *(3.0 A peak)* | `WS2812B` strips dominate peak load |
| **`+9V`** | `U2` (9 V buck) | `Q3` PIT switch → `J10` DJI O3/O4 / `J8` analog VTX + `J7` cam | `~0.8–1.5 A` | **`2.0 A` cont** *(2.5 A peak)* | Safe for DJI O3, O4, O4 Pro, Vista |
| **`+3V3`** | `U3` (`AP2112K-3.3`, `600 mA`) | `U5` `STM32H743` (`~180–220 mA`), `U13` Flash (`~25 mA`), `U12` CAN VIO (`~5 mA`), pull-ups, `FB2` | `~250 mA` | **`450 mA` cont** *(600 mA IC max)* | Verify `U3` thermal drop: `(5.0 − 3.3) × 0.35 A = 0.60 W` (`CALCULATED`!) |
| **`+3V3_SNS`** | `FB2` (`600 Ω`) from `+3V3` | `U7` + `U8` (`ICM-42688-P` ×2), `U9` (`BMP390`/`BMP388`), opt. `U10` | `~10 mA` | **`50 mA` cont** | Negligible drop across `FB2` DCR |

> **Thermal note (`CALCULATED`):** At `350 mA` total `+3V3` load, `AP2112K-3.3` (`SOT-23-5`, `Rθ_JA ≈ 180–250 °C/W`) dissipates **`0.60 W` → `+108 to +150 °C` rise!** Check `STM32H743` worst-case current + `W25Q128` write peak in Phase 2 — may require a larger `SOT-223` / `DFN` LDO or high-efficiency 3.3 V mini-buck!

---

## 5. Recommended Rev 6.0 System Block Diagram (`PROPOSED`)

```mermaid
flowchart LR
    BAT["Battery 3S-6S LiPo (10.0-25.2 V)\n+ TVS + 50 V MLCC Bulk"] --> U1["U1: +5V Buck (2.5-3A)\n(Eval Sync Buck vs TPS54360)"]
    BAT --> U2["U2: +9V Buck (2.0A)\n(Eval Sync Buck vs TPS54360)"]
    BAT --> VBAT_ADC["VBAT Divider + Clamp -> ADC"]
    U1 --> OR["USB/5V Ideal-OR"]
    USB["USB-C (J2) + USBLC6 ESD\n+ VBUS Caps"] --> OR
    OR --> U3["U3: +3V3 Reg (Eval SOT-223/Buck)"]
    U3 --> MCU["U5: STM32H743VIT6 (480 MHz)\n+ 8 MHz XTAL + SWD + BOOT/NRST"]
    U3 --> FB2["FB2 Filter (+3V3_SNS)"]
    FB2 --> SNS["U7 ICM-42688-P (SPI1)\nU8 ICM-42688-P (SPI4)\nU9 BMP390/BMP388 (I2C2)"]
    MCU --> OSD["U11 AT7456E OSD (SPI2)\n+ 27 MHz XTAL"]
    MCU --> FLASH["U13 W25Q128/256 (SPI3)"]
    MCU --> CAN["U12 TJA1051T/3 (FDCAN1)\n+ ESD + 120R"]
    MCU --> ESC["J5 4-in-1 ESC (M1-M4 + TLM + CURR)\n+ J6 M5-M8 Pads"]
    U2 --> PIT["Q2/Q3 PIT Switch (+9V_VTX)"]
    PIT --> VTX["J10 DJI O3/O4 (6p)\nJ8 Analog VTX + J7 CAM1"]
    U1 --> PERIPH["J11 GPS+Mag | J12 ELRS\nJ13 UART3 | J14 UART7 | LED | BZ"]
```

---

## 6. Phase 1 Gate — Open Decisions Required Before Phase 2

Please confirm your preferences on these **6 key architectural decisions** so I can freeze Phase 1 and proceed to **Phase 2 (System Architecture, Power Tree, MCU Pinout & Firmware Matrix)**:

1. **Battery Operating Range:** Lock **`3S–6S LiPo` (`10.0–25.2 V`)** as the official spec (required for regulated `+9V` buck)? Or keep `2S–6S` with `+9V` marked unavailable on `2S`?
2. **Buck Regulators (`U1`/`U2`):** Upgrade from asynchronous `TPS54360DDAR` + `SMA` diode (thermal risk at 3 A!) to **60 V synchronous bucks** (e.g., evaluate TI `LMR36520` / `LMR36015` / `MP4576` in Phase 2), **or** keep `TPS54360DDAR` with derated `2.0–2.5 A` + `SMB`/`SMC` catch diodes?
3. **3.3 V Regulator (`U3`):** Evaluate upgrading `AP2112K-3.3` (`SOT-23-5` thermal limit!) to a **lower-`Rθ_JA` `SOT-223` LDO** (e.g., `AMS1117`/`MCP1826`/`AZ1117`) or **3.3 V mini-buck**?
4. **Barometer (`U9`):** Upgrade **`BMP388` → `BMP390`** (`±0.25 m` vs `±0.5 m` accuracy, same LGA-10 footprint — verify Betaflight/ArduPilot driver support in Phase 2)?
5. **Onboard Magnetometer (`U10` `BMM150`):** **Remove completely** (rely on external GPS+Mag on `J11` for clean magnetic accuracy & more routing space), or keep DNP footprint?
6. **Blackbox Flash (`U13`):** Keep **`W25Q128` (16 MB)** or upgrade to **`W25Q256` (32 MB)**?
7. **Primary Firmware Target:** Lock **Betaflight** as primary target (with INAV & ArduPilot evaluated secondary), as stated in Section 10?

> **Status:** `PHASE 1 COMPLETE — STOPPED AT GATE`. No schematic or PCB files were modified. Awaiting your approval to begin **Phase 2**.
