# Drone Flight Controller Board (`DRONE_FC` — STM32H743, Rev 2.0 Industrial)

Complete, industrial-grade, **8-sheet KiCad 10** schematic design for a **30.5 × 30.5 mm** multirotor flight controller based on the **STM32H743VIT6** (480 MHz Cortex-M7, 2 MB Flash, 1 MB RAM). Architected from a **15-board market & industrial benchmark** (see [SYSTEM_ARCHITECTURE_STUDY.md](SYSTEM_ARCHITECTURE_STUDY.md)) with **Indian sourcing priority** (LionCircuits & Robu.in first, Element14 India / DigiKey / Mouser fallback).

> **Scope:** Rev 2.0 schematics, BOM, netlist, and ERC complete (**0 Errors**). Ready for review before PCB layout.

---

## What Changed in Rev 2.0 (Industrial Readability Upgrade)

- **Multi-unit `STM32H743VIT6` (`U5A–U5D`)**: Split across 4 clean, spacious logical units instead of one dense 68-pin wall (Power/Clock/Boot, USB/SWD/ADC/Ctrl, High-Speed Buses, UARTs/Motor Timers).
- **Custom IEEE/IEC symbols**: Proper P-MOSFET (`AO3401A`) & N-MOSFET (`2N7002`) symbols with body diodes, custom SPDT analog switch (`TS5A3159`) showing internal switch arm, and **named connector pins** (`VBAT`, `GND`, `CURR`, `M1–M4`, `TLM`, `+9V_VTX`, `TX->VTX`, `RX<-VTX`, `SBUS`, `CAN_H`, `CAN_L`, etc.).
- **Added requested hardware features**:
  - **GPIO-controlled VTX PIT Switch** (`+9V` → `+9V_VTX`, `AO3401A` + `2N7002`, `VTX_PWR_EN` = `PE10`)
  - **Dual-Camera Analog Video Switch** (`CAM1_IN` / `CAM2_IN` → `TS5A3159`, `CAM_SW` = `PE11`)
  - **Onboard `BMM150` magnetometer (`U10`)** explicitly marked **`[DNP / Optional]`** with native KiCad `dnp` flag (`I2C2`, addr `0x10`) — leave unpopulated on 4-in-1 ESC stacks and use external GPS+Compass (`I2C1`).
  - **Optional `W25Q128JVSIQ` NOR Flash (`U13`)** marked **`[DNP / Optional]`** alongside primary `microSD` (`SDMMC1`).
- **Inline engineering documentation**: Exact buck regulator `Vout` formulas, decoupling placement guidelines, peripheral allocation table, and ESC protocol notes directly on the sheets.

---

## Files in This Folder

| File | Description |
| :--- | :--- |
| `DRONE_FC.kicad_pro` | KiCad 10 project file (compatible with KiCad 8 & 10) |
| `DRONE_FC.kicad_sch` | **Sheet 1:** Hierarchical root, locked decisions, 15-board benchmark & sourcing matrix |
| `power.kicad_sch` | **Sheet 2:** 2S–6S LiPo + TVS, `5V/3.5A` (`TPS54360DDAR`), `9V/2A` (`TPS54231DRG4`), USB-C OR, dual `AP2112K-3.3` LDOs, `VBAT`/`CURR` ADC |
| `mcu_core.kicad_sch` | **Sheet 3:** `U5A` (Power/Clock/Boot/Reset) + `U5B` (USB/SWD/ADC/Ctrl), USB-C + `USBLC6-2SC6`, SWD, `BOOT0`/`NRST`, LEDs, 5V buzzer |
| `mcu_io.kicad_sch` | **Sheet 4:** `U5C` (`SPI1/2/3`, `I2C1/2`, `FDCAN1`, `SDMMC1`) + `U5D` (`UART1–7`, `M1–M8`) + allocation summary |
| `sensors.kicad_sch` | **Sheet 5:** Dual `ICM-42688-P` (`SPI1` & `SPI3`), `BMP388` (`I2C2`, `0x76`), **`BMM150 [DNP]`** (`I2C2`, `0x10`) |
| `motor_esc.kicad_sch` | **Sheet 6:** Named 8-pin JST-SH 4-in-1 ESC (`M1–M4`, `CURR`, `TLM`) + `M5–M8` aux header (`33 Ω` damping) |
| `video_osd.kicad_sch` | **Sheet 7:** `TS5A3159` Dual-Cam switch (`PE11`), `AT7456E` OSD (`SPI2`), `AO3401A` VTX PIT switch (`PE10`), **DJI O3/O4 6-pin JST-GH** |
| `ports_comm.kicad_sch` | **Sheet 8:** Named GPS+Mag, ELRS/CRSF, Telem, Spare `UART7`, `I2C1`, DroneCAN (`TJA1051T/3/1J`), `microSD`, `W25Q128 [DNP]`, `WS2812B` |
| `DRONE_FC_Schematic.pdf` | Exported 8-page A3 schematic PDF (`kicad-cli 10.0.9`) |
| `SYSTEM_ARCHITECTURE_STUDY.md` | Full 15-board market & industrial autopilot comparison report |
| `BOM_drone_fc.csv` | Complete BOM with MPNs, DNP column & Indian sourcing priority |
| `DRONE_FC.net` | Exported KiCad netlist |
| `erc_drone_fc.rpt` | KiCad 10 ERC report (**0 Errors**) |
| `generate_drone_fc.py` | Reproducible Python generator script |

---

## Verification

- **KiCad CLI:** `10.0.9`
- **ERC (`kicad-cli sch erc --severity-all`):** **0 Errors** (1 non-library warning for intentionally spare `UART4_TX`; remaining warnings are expected embedded-symbol library lookup notices).
- **Visual Inspection:** All 8 rendered pages inspected via PDF; zero overlaps, clean title blocks, red KiCad `X` DNP markers visible on `U10` and `U13`.
