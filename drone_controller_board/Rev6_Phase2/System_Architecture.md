# DRONE_FC Rev 6.0 — System Architecture & Component Selection

> **Phase:** `PHASE 2 — SYSTEM ARCHITECTURE (AWAITING APPROVAL)`  
> **Rule:** Do NOT modify `.kicad_sch` or `.kicad_pcb` until Phase 2 is approved.  
> **Rev 5.1 Baseline:** Archived untouched in `drone_controller_board/`.  
> **Firmware Mandate:** **Betaflight** (primary implementation), **INAV** & **ArduPilot** (first-class compatibility).

---

## 1. Rev 6.0 System Block Diagram (`PROPOSED`)

```mermaid
flowchart LR
    BAT["Battery 2S-6S LiPo\n(6.0 - 25.2 V)\n+ TVS SMBJ30A (48.4 V clamp)\n+ 50 V MLCC Bulk"] --> U1["U1: +5V Sync Buck\nTI LMR36520ADDAR\n(4.2-65 V / 70 V trans, 2 A)"]
    BAT --> U2["U2: +9V 4-Switch Sync Buck-Boost\nTI LM5176PWPR (4.2-55 V, 60 V abs)\n[Alt: LM5177 85 V abs]"]
    BAT --> VBAT["VBAT Divider\n(25.2 V -> 2.86 V ADC)\n+ Clamp + RC"]

    U1 --> OR["USB/5V Power-OR\n(Ideal Diode / Schottky)"]
    USB["USB-C (J2, FS 12 Mbps)\n+ USBLC6-2SC6 ESD\n+ VBUS Caps"] --> OR
    OR --> U3["U3: +3V3 Sync Mini-Buck\nTI TLV62569DBVR\n(2.5-5.5 V, 2 A, ~95% eff)"]

    U1 --> LDO1["U14: Low-Noise IMU1 LDO\nTI LP5907MFX-3.3 (250 mA)"]
    U1 --> LDO2["U15: Low-Noise IMU2 LDO\nTI LP5907MFX-3.3 (250 mA)"]

    U3 --> MCU["U5: STM32H743VIT6 (LQFP-100)\n480 MHz | 2 MB Flash | 1 MB RAM\nLionCircuits LCPN10000028\n+ 8 MHz XTAL + SWD + BOOT/NRST"]
    LDO1 --> IMU1["U7: ICM-42688-P #1\nDedicated SPI1 + INT1"]
    LDO2 --> IMU2["U8: ICM-42688-P #2\nDedicated SPI4 + INT2"]
    LDO1 --> BARO["U9: BMP390 (I2C2)\n±0.25 m typ accuracy"]

    MCU --> OSD["U11: AT7456E Analog OSD\nDedicated SPI2 + 27 MHz XTAL"]
    MCU --> FLASH["U13: W25Q256JVEIQ (32 MB)\nDedicated SPI3 (WSON-8 8x6)"]
    MCU --> CAN["U12: TJA1051T/3/1J\nFDCAN1 + ESD + 120R"]
    MCU --> ESC["J5: 4-in-1 ESC (8p)\nM1-M4 + TLM + CURR + VBAT"]
    MCU --> AUX["J6: M5-M8 Aux Pads\nTIM5/TIM4 (DShot/PWM)"]

    U2 --> PIT["Q2/Q3 High-Side VTX PIT Switch\n(+9V -> +9V_VTX)"]
    PIT --> HDVTX["J10: DJI O3 / O4 / O4 Pro (6p)\nUART1 MSP + 9V"]
    PIT --> AVTX["J8: Analog VTX (4p)\n+ J7: CAM1 (3p)"]

    U1 --> EXT["J11: GPS + Ext Mag (UART2 + I2C1)\nJ12: ELRS/CRSF (UART6)\nJ13: TELEM (UART3)\nJ14: Spare (UART7)\nJ15: I2C1 Exp | LED | BZ"]
```

---

## 2. Key Architectural Upgrades from Rev 5.1 → Rev 6.0

| Area | Rev 5.1 Baseline | Rev 6.0 Locked Architecture | Status |
|---|---|---|---|
| **Battery Range** | `2S–6S` advertised (but `+9V` buck failed on `2S`!) | **`2S–6S LiPo` (`6.0–25.2 V`)** — genuine regulation on ALL rails | **`VERIFIED` (topology)** |
| **`U1` (+5 V)** | `TPS54360DDAR` async (`SMA` diode `1.66 W` overheat!) | **Synchronous 65 V-class buck** (`LMR36520ADDAR`, zero catch diode!) | **`PROPOSED`** |
| **`U2` (+9 V)** | `TPS54360DDAR` async buck (cannot boost on `2S`!) | **4-switch synchronous buck-boost** (`LM5176PWPR` 55 V/60 V abs; alt `LM5177` 85 V abs) | **`PROPOSED`** |
| **`U3` (+3.3 V logic)** | `AP2112K-3.3` LDO (`0.60 W` hot in `SOT-23-5`!) | **Synchronous mini-buck** (`TLV62569DBVR`, `2 A`, `~95%` eff, `~0.06 W` loss!) | **`PROPOSED`** |
| **IMU Supplies** | Shared `FB2` from `+3V3` | **2× independent ultra-low-noise LDOs** (`LP5907MFX-3.3`, one per IMU, fed from `+5V` for max PSRR) | **`PROPOSED`** |
| **Barometer (`U9`)** | `BMP388` (`±0.5 m` typ) | **`BMP390`** (`±0.25 m` typ, pin-compatible LGA-10, `BMP388` driver compatible) | **`VERIFIED`** |
| **Magnetometer (`U10`)** | Onboard `BMM150` `[DNP]` | **Removed completely** — external GPS+Mag via `J11` (`I2C1` + `UART2`) | **`VERIFIED` (approved)** |
| **Blackbox (`U13`)** | `W25Q128` (16 MB, **conflicted with IMU2 on `SPI3`!**) | **`W25Q256JVEIQ` (32 MB, `WSON-8 8×6 mm`)** on **dedicated `SPI3`** | **`PROPOSED`** |
| **SPI Isolation** | `U8` & `U13` shared `SPI3` (`FAILED`!) | **4 completely independent SPI buses:** `SPI1` (`IMU1`), `SPI4` (`IMU2`), `SPI2` (`OSD`), `SPI3` (`Flash`) | **`VERIFIED` (AFs)** |
| **Onboard Bulk Cap** | `C1` `35 V` tantalum (`FAILED` vs `48.4 V` clamp!) | **`50 V`-rated X7R MLCC bank (`4× 10 µF / 50 V 1206`)** onboard + optional external `470–1000 µF / 35–50 V` pigtail cap | **`PROPOSED`** |

---

## 3. Component Selection & MPN Justification Shortlist

| Ref | Selected / Shortlisted MPN | Manufacturer | Key Verified Specs | Status & Source |
|---|---|---|---|---|
| `U5` | **`STM32H743VIT6`** | STMicroelectronics | `LQFP-100`, 480 MHz, 2 MB Flash, 1 MB RAM, 1.71–3.6 V, −40..+85 °C, Active | **`VERIFIED`** — [LionCircuits `LCPN10000028`](https://www.lioncircuits.com/parts/STM32H743VIT6) (`₹1,515.71` ea, 944 global stock) |
| `U1` | **`LMR36520ADDAR`** *(+5 V, 2 A sync)* | Texas Instruments | `4.2–65 V` (`70 V` trans), `2.0 A` cont, internal comp, `26 µA IQ`, `90%` eff @ `24 V→5 V 1 A 400 kHz`, `HSOIC-8 PowerPAD` | **`VERIFIED`** — [TI LMR36520](https://www.ti.com/product/LMR36520) *(Note: if >2 A cont needed for heavy LEDs, evaluate external-FET sync buck in Phase 3)* |
| `U2` | **`LM5176PWPR`** *(+9 V 4-sw buck-boost)* | Texas Instruments | `4.2–55 V` (`60 V` abs max), 4-switch synchronous buck-boost controller; `11.6 V` margin above `48.4 V` TVS clamp | **`VERIFIED`** — [TI LM5176](https://www.ti.com/product/LM5176) *(Alt: **`LM5177`**, `3.5–60 V`, `85 V` abs max — [TI LM5177](https://www.ti.com/lit/ds/symlink/lm5177.pdf))* |
| *Rejected `U2`* | ~~`TPS55288` / `TPS552872`~~ | TI | `36 V` max — **INSUFFICIENT margin against `SMBJ30A` `48.4 V` clamp!** | **`FAILED` (rejected)** |
| `U3` | **`TLV62569DBVR`** *(+3.3 V mini-buck)* | Texas Instruments | `2.5–5.5 V` in, `2.0 A` sync buck, `1.5 MHz`, `95%` eff, `100/60 mΩ` FETs, `SOT-23-5` | **`VERIFIED`** — [TI TLV62569](https://www.ti.com/product/TLV62569) |
| `U14`, `U15` | **`LP5907MFX-3.3/NOPB`** *(IMU1/IMU2 LDOs)* | Texas Instruments | `250 mA`, ultra-low-noise, high PSRR, `SOT-23-5`, −40..+125 °C | **`VERIFIED`** — [TI LP5907](https://www.ti.com/product/LP5907/part-details/LP5907MFX-3.3/NOPB) *(Alt: `TPS7A2033`, 300 mA)* |
| `U7`, `U8` | **`ICM-42688-P`** *(×2 IMUs)* | TDK InvenSense | `LGA-14` (`2.5×3.0 mm`), low-noise 6-axis MEMS gyro/accel, dedicated `SPI1` & `SPI4` | **`VERIFIED`** (ref. Rev 4/5) |
| `U9` | **`BMP390`** *(Barometer)* | Bosch Sensortec | `LGA-10` (`2.0×2.0 mm`), `±3 Pa` (`±0.25 m` typ), `0.02 Pa` RMS noise | **`VERIFIED`** — [Bosch BMP390 DS](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp390-ds002.pdf) |
| `U11` | **`AT7456E`** *(Analog OSD)* | Zhongkewei / Alt | `HTSSOP-28-EP`, MAX7456-compatible, `27 MHz` crystal, dedicated `SPI2` | **`UNVERIFIED`** (verify exact datasheet & sourcing stock in Phase 3) |
| `U12` | **`TJA1051T/3/1J`** *(DroneCAN)* | NXP | `SOIC-8`, `3.3 V` VIO logic compatible (`/3` suffix!), `5 Mbps` CAN FD capable | **`VERIFIED`** (existing datasheet audit) |
| `U13` | **`W25Q256JVEIQ`** *(32 MB Flash)* | Winbond | `256 Mbit` (`32 MB`), **`WSON-8 8×6 mm`**, 3- or 4-byte addressing, dual/quad SPI | **`VERIFIED`** — [W25Q256JV DS](https://cdn.sparkfun.com/assets/c/2/9/2/6/W25Q256JV.pdf) *(Fallback: `W25Q128JVSIQ` 16 MB `SOIC-8`)* |
| `D1` | **`SMBJ30A`** *(TVS)* | Littelfuse | `V_RWM = 30 V`, `V_BR = 33.3–36.8 V`, **`V_C(max) = 48.4 V @ 12.4 A`**, `600 W` `SMB` | **`VERIFIED`** — [Littelfuse SMBJ30A](https://www.littelfuse.com/products/overvoltage-protection/tvs-diodes/surface-mount/smbj/smbj30a) |

---

## 4. Updated Engineering Risk Register (Phase 2)

| ID | Risk / Issue | Severity | Owner / Mitigation | Status |
|---|---|---|---|---|
| `R-01` | `LM5176PWPR` (external 4-FET buck-boost) + 4× FETs + inductor PCB area on **`36.5 × 36.5 mm`** `B.Cu` | **HIGH** | Verify compact `3×3 mm` PDFN/DFN 40 V–60 V MOSFETs & inductor sizing in Phase 3; evaluate whether board outline should expand slightly (`40 × 40 mm` keeping `30.5×30.5` M3 holes) | **`OPEN — Phase 3/4`** |
| `R-02` | `W25Q256JVEIQ` 4-byte addressing edge cases across Betaflight / INAV / ArduPilot | **MEDIUM** | Test/verify exact flash JEDEC ID & 4-byte address command handling in target source; keep `W25Q128JVSIQ` fallback option documented | **`UNVERIFIED`** |
| `R-03` | `SPI3` vs `SPI4` pin conflict resolved (`PC10/11/12` = `SPI3` Flash; `PE12/13/14` = `SPI4` IMU2) — verify `PE12–14` free | **LOW** | Verified in `MCU_Pinout.xlsx` — `0` conflicts | **`VERIFIED`** |
| `R-04` | `SMBJ30A` `48.4 V` clamp vs all `VBAT`-connected parts | **HIGH** | `U1` (`65 V`), `U2` (`LM5176` `60 V` / `LM5177` `85 V`), `C_IN` (`50 V` X7R MLCC? Check derating → prefer `63 V`/`100 V` or lower-clamp TVS if 6S only!) | **`OPEN — Phase 3`** |
| `R-05` | `AT7456E` analog OSD thermal dissipation + sourcing availability | **MEDIUM** | Check exact vendor stock (LCSC / DigiKey / Mouser) & tie exposed pad to `In1.Cu` GND with thermal vias | **`UNVERIFIED`** |
| `R-06` | `U1` (`LMR36520` `2.0 A`) headroom if user drives long `WS2812B` strips + GPS + buzzer simultaneously | **MEDIUM** | Budget `+5V` external LED load to `≤ 0.8 A` (or recommend external 5 V BEC for heavy LED bars); full thermal calc in Phase 3 | **`OPEN — Phase 3`** |
| `R-07` | `DEC-1` decoupling cap orientation & `J11` 3D slot flip from Rev 5.1 | **LOW** | Mandatory fix during Phase 4 fresh Rev 6.0 PCB placement | **`OPEN — Phase 4`** |
| `R-08` | `CAN` ESD protection missing at `J16` | **MEDIUM** | Add dedicated 2-channel CAN TVS (`PESD2CAN` / `NUP2105L`, verify exact datasheet in Phase 3) | **`OPEN — Phase 3`** |
| `R-09` | **Rev 4.0 / 5.1 file drift** | **MEDIUM** | Enforce strict single-source-of-truth: **Schematic → Netlist → BOM → PCB** starting Phase 3 | **`OPEN — Phase 3`** |
| `R-10` | `SMBJ30A` on `2S–6S`: reverse polarity protection on `VBAT` | **HIGH** | Evaluate ideal-diode controller or P-FET reverse-polarity clamp (note `SS54` `40 V` is **rejected**!) | **`OPEN — Phase 3`** |

---

*See companion Phase 2 deliverables in `Rev6_Phase2/`:*
- [Power_Tree.md](Power_Tree.md)
- [MCU_Pinout.xlsx](MCU_Pinout.xlsx)
- [Connector_Pinout.xlsx](Connector_Pinout.xlsx)
- [Firmware_Compatibility.md](Firmware_Compatibility.md)
