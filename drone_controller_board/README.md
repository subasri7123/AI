# Drone Flight Controller Board (`DRONE_FC` — STM32H743)

Complete, multi-sheet **KiCad 10** schematic design for a DJI-class / modern autonomous & FPV flight controller based on the **STM32H743VIT6** (480 MHz Cortex-M7, 2 MB Flash, 1 MB RAM), designed with **Indian manufacturing & sourcing priority** (LionCircuits & Robu.in first, Element14 India / DigiKey / Mouser fallback).

> **Scope:** Schematics, BOM, and netlist complete (0 ERC errors). Ready for review before PCB layout.

---

## Files in This Folder

| File | Description |
| :--- | :--- |
| `DRONE_FC.kicad_pro` | KiCad 10 project file (compatible with KiCad 8 & 10) |
| `DRONE_FC.kicad_sch` | **Sheet 1:** Hierarchical root, block diagram, benchmark summary |
| `power.kicad_sch` | **Sheet 2:** 2S–6S LiPo input, TVS, 5V/3.5A & 9V/2A bucks, dual 3.3V LDOs, VBAT/CURR ADC |
| `mcu.kicad_sch` | **Sheet 3:** STM32H743VIT6, 8 MHz HSE, decoupling, USB-C + ESD, SWD, BOOT0/NRST, LEDs, Buzzer |
| `sensors.kicad_sch` | **Sheet 4:** Dual ICM-42688-P IMUs, BMP388 barometer, BMM150 magnetometer (`+3V3_SNS`) |
| `motor_esc.kicad_sch` | **Sheet 5:** 8-pin JST-SH 4-in-1 ESC (`M1–M4`) + `M5–M8` aux motors/servos with 33 Ω damping |
| `video_osd.kicad_sch` | **Sheet 6:** AT7456E analog OSD (SPI2) + 6-pin JST-GH DJI O3/O4 / Walksnail HD VTX |
| `ports_comm.kicad_sch` | **Sheet 7:** GPS+Compass, RC RX (ELRS/CRSF), Telemetry, Spare UART7, I2C1, DroneCAN, microSD, W25Q128, WS2812B |
| `DRONE_FC_Schematic.pdf` | Exported 7-page schematic PDF (plotted with `kicad-cli 10.0.9`) |
| `DRONE_FC.net` | Exported KiCad netlist |
| `erc_drone_fc.rpt` | KiCad 10 ERC verification report (**0 Errors**) |
| `BOM_drone_fc.csv` | Complete BOM with MPNs, packages & LionCircuits/Robu.in/Element14/DigiKey/Mouser sourcing |
| `generate_drone_fc.py` | Reproducible Python generator script (self-contained embedded symbols) |

---

## Verification Status

- **KiCad CLI:** `10.0.9`
- **ERC (`kicad-cli sch erc --severity-all`):** **0 Errors** (1 minor info warning for intentionally spare `UART4_TX` ESC pin; remaining warnings are expected `lib_symbol_issues`/`footprint_link_issues` for self-contained embedded symbols with no external library table dependency).
- **Visual Inspection:** All 7 A3 schematic pages visually verified from `DRONE_FC_Schematic.pdf` (fixed `J14` overlap with title block on Sheet 7 and `FB1` label spacing on Sheet 3).

---

## Benchmark Comparison (14 Market & Open-Source Flight Controllers)

| # | Flight Controller | MCU | IMU(s) | Barometer | Video / OSD | CAN | Blackbox | Key Takeaway Adopted |
|---|---|---|---|---|---|---|---|---|
| 1 | **Holybro Kakute H743 Wing** | STM32H743 | ICM-42688-P | BMP280 | Analog + HD VTX | Yes | microSD | Separate 5V/9V rails, clean H743 peripheral layout |
| 2 | **Matek H743-WING V3** | STM32H743 | Dual ICM-42688-P | DPS310 | AT7456E + HD VTX | Yes (x2) | microSD | Redundant dual IMUs on separate SPI buses |
| 3 | **Matek H743-SLIM V3** | STM32H743 | ICM-42688-P | DPS310 | AT7456E + DJI 6-pin | Yes | microSD | Compact 4-in-1 ESC JST-SH + DJI O3 6-pin JST-GH |
| 4 | **JHEMCU H743 HD** | STM32H743 | Dual ICM-42688-P | DPS310 | DJI O3 HD + Analog | Optional | microSD/Flash | Dedicated 9V buck specifically for DJI O3/O4 |
| 5 | **Flytex H743 Slim PRO** | STM32H743 | Dual IMU | BMP280 | DJI O3 6-pin | Yes | Flash | 33 Ω series damping on DShot motor lines |
| 6 | **CUAV X7 (Open Source)** | STM32H743 | Triple IMU | MS5611/DPS310 | External | Dual CAN | microSD | Isolated ultra-low-noise `+3V3_SNS` sensor LDO |
| 7 | **Pixhawk 6C (FMU-v6C)** | STM32H743 | Dual/Triple | BMP388/MS5611 | External | CAN FD | microSD | JST-GH standard connectors for GPS, I2C, CAN, Telem |
| 8 | **piecol/LEVIA-H7 (KiCad)** | STM32H743 | ICM-42688-P | DPS310 | HD VTX | Yes | microSD | Open-source KiCad H743 reference layout |
| 9 | **SpeedyBee F405 V3 / V4** | STM32F405 | BMI270/ICM42688 | SPA06 | AT7456E + DJI O3 | No | microSD | USB-C + 5V/9V selectable camera/VTX jumper |
| 10 | **Flywoo F405 Pro** | STM32F405 | ICM-42688-P | DPS310 | Analog + HD | No | Flash | Minimalist 4-in-1 ESC + ELRS UART pinout |
| 11 | **Zerodrag Nova F405 (India/Robu)** | STM32F405 | ICM-42688-P | BMP280 | Analog + HD | No | Flash | India-available benchmark confirming Robu.in demand |
| 12 | **BetaFPV F411 AIO** | STM32F411 | ICM-42688-P | None | Analog | No | None | Confirms F411 lacks UARTs/headroom for DJI/autonomous |
| 13 | **Matek F405-HDTE** | STM32F405 | ICM-42688-P | SPL06 | AT7456E + HD VTX | No | microSD | Clean separation of analog & digital HD VTX ports |
| 14 | **Holybro Kakute H7 Mini** | STM32H743 | ICM-42688-P | BMP280 | DJI O3 6-pin | No | 128MB Flash | Option for onboard W25Q128 NOR flash blackbox |

---

## Connector & Pinout Summary

| Connector | Type | Pins | Signal Mapping |
|---|---|---|---|
| `J1` | XT60 / Pads | 2 | `+VBAT` (2S–6S, 7.4–25.2 V), `GND` |
| `J2` | USB-C 16-pin | — | `USB_VBUS` (diode-OR), `USB_DP`/`DM` (`USBLC6-2SC6` ESD), 5.1k CC1/CC2 |
| `J3` | 2.54 mm Header | 4 | `+3V3`, `SWDIO` (PA13), `SWCLK` (PA14), `GND` |
| `J4` | Solder Pads | 2 | `BZ+` (`+5V`), `BZ-` (2N7002 low-side driver via `PE2`) |
| `J5` | JST-SH 1.0 mm | 8 | `VBAT`, `GND`, `ESC_CURR`, `M1`, `M2`, `M3`, `M4`, `UART4_RX` (TLM) |
| `J6` | 2.54 mm Header | 6 | `+5V`, `GND`, `M5`, `M6`, `M7`, `M8` |
| `J7` / `J8` | Solder Pads | 3 / 4 | Analog Camera (`CAM_PWR`/`GND`/`CAM_VIN`) & Analog VTX (`CAM_PWR`/`GND`/`VTX_VOUT`/`UART7_TX`) |
| `J9` | 3-pin Jumper | 3 | `CAM_PWR` voltage select: `+5V` / `CAM_PWR` / `+9V` |
| `J10` | **JST-GH 1.25 mm** | 6 | **DJI O3 / O4 / Walksnail:** `+9V`, `GND`, `UART1_TX`, `UART1_RX`, `GND`, `UART6_RX` (SBUS) |
| `J11` | **JST-GH 1.25 mm** | 6 | **GPS + Compass:** `+5V`, `UART2_TX`, `UART2_RX`, `I2C1_SCL`, `I2C1_SDA`, `GND` |
| `J12` | JST-SH 1.0 mm | 4 | **RC RX (ELRS/CRSF):** `+5V`, `GND`, `UART6_TX`, `UART6_RX` |
| `J13` | JST-GH 1.25 mm | 4 | **Telemetry / Companion:** `+5V`, `UART3_TX`, `UART3_RX`, `GND` |
| `J14` | JST-GH 1.25 mm | 4 | **Spare UART7 / Lidar:** `+5V`, `UART7_TX`, `UART7_RX`, `GND` |
| `J15` | JST-GH 1.25 mm | 4 | **I2C1 Expansion:** `+3V3`, `I2C1_SCL`, `I2C1_SDA`, `GND` |
| `J16` | JST-GH 1.25 mm | 4 | **DroneCAN:** `+5V`, `CANH`, `CANL`, `GND` (`TJA1051T/3/1J` + 120 Ω `R38`) |
| `J18` | microSD Socket | 9 | `SDMMC1` 4-bit blackbox (`PC8–PC12`, `PD2`) |
| `J19` | Solder Pads | 3 | `WS2812B` LED strip (`+5V`, `GND`, `LED_DATA` via `330 Ω`) |

---

## Indian Component Sourcing Summary

- **LionCircuits (Primary):** `STM32H743VIT6` (~₹1,473–₹1,516), `TPS54360DDAR` (₹93.57), `TPS54231DRG4` (₹209.03), `USBLC6-2SC6` (₹61.40), `ICM-42688-P`, `SMBJ30A`, `SS36`/`SS34`/`SS14`, `2N7002`, passives.
- **Robu.in (Primary):** `BMP388`, `BMM150`, `TJA1051T/3/1J`, `W25Q128JVSIQ`, `USB-C`, `JST-GH`/`JST-SH` connectors, `microSD` socket, `XT60`, tactile switches.
- **Element14 India / DigiKey / Mouser (Fallback):** `AT7456E` analog OSD IC, `AP2112K-3.3` LDOs, shielded power inductors (`10uH/4A`, `15uH/2.5A`), `27 MHz` crystal, precision `1%` feedback resistors (`52.3k`, `102k`, `162k`).
