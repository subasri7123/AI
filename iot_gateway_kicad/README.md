# ESP32-WROOM-32UE IoT Gateway — KiCad Schematic (Rev 2.0)

Recreated from `IOT_GATEWAY_NEW_(1).pdf` (Altium schematic) as a clean, self-contained **5-sheet hierarchical KiCad project**.

## Opening in KiCad 10
1. Open **`IOT_GATEWAY.kicad_pro`** in **KiCad 10** (all symbols are embedded directly inside the `.kicad_sch` files, so no external symbol libraries are required).
2. The schematic files use the standard S-expression format generated and verified with `kicad-cli 7.0.11` (the version available in the Ubuntu 24.04 apt repository), which **KiCad 10 opens natively** and automatically saves in KiCad 10 format when you press Save.
3. Run **Inspect → Electrical Rules Checker (ERC)** inside KiCad 10 if desired.

## Sheets
- **`IOT_GATEWAY.kicad_sch`** — Root sheet (hierarchical block overview, pin assignment summary, revision notes)
- **`power.kicad_sch`** — 230VAC→5V `HLK-20M05` + dual 3.3V LDOs + power LEDs
- **`mcu.kicad_sch`** — `ESP32-WROOM-32UE-N4` + decoupling + `EN`/`BOOT` + UART header `J1` + I2C pull-ups
- **`spi_bus.kicad_sch`** — `W5500 Lite` Ethernet + `microSD` socket + `MikroBUS` socket + SPI pull-ups
- **`rs485_relay.kicad_sch`** — `THVD1400DR` RS-485 + `SM712-02HTG` TVS + LED drivers + Relay 1 & 2 drivers
- **`IOT_GATEWAY_KiCad.pdf`** — Rendered 5-sheet PDF preview
- **`IOT_GATEWAY.net`** — Exported netlist

## Original vs. KiCad Component Comparison

No—components are **intentionally NOT 100% identical**, because the original Altium schematic contained several critical bugs and wrong values. Every intentional change is listed below:

| Area | Original Altium Schematic | KiCad Rev 2.0 | Reason |
|---|---|---|---|
| **3.3V LDOs** | `B?` ×2: `LM1117MP-2.5_NOPB` (**2.5V**) | `U4`, `U5`: **`LM1117MP-3.3/NOPB` (3.3V)** | **Critical fix:** 2.5V won't reliably boot/run ESP32 (needs ≥3.0V), W5500, or MikroBUS. |
| **5V TVS Diode** | `CR3`: `SA5.0A` | `D8`: **`SA5.5A`** | `SA5.0A` standoff (5.0V) sits right on the 5V rail edge and can leak/heat. |
| **X2 Bleeder Resistor** | *(Missing)* | `R44`: **`1MΩ ≥250VAC`** | Added to discharge `C9` (0.1µF X2 cap) safely when unplugged. |
| **5V Ceramic Decoupling** | *(Missing)* | `C27`: **`100nF`** | Added high-frequency bypass in parallel with `C10` (`220µF`). |
| **Mains Fuse** | `B3`: `MC000830` holder only *(no fuse rating)* | `F1`: `MC000830` + **`T1A 250V SB`** | Specified fuse rating for `HLK-20M05`. |
| **EN Reset Cap** | `C20`: `0.1µF` | `C20`: **`1µF`** | Upgraded per Espressif hardware design guidelines. |
| **SPI SCK Pull-up** | `R8`: `10kΩ` | *(Removed)* | SPI Mode 0 idles LOW; keeping `MISO`/`MOSI` pull-ups (`R9`/`R10`) only. |
| **RS-485 RX LED Driver** | `D5` + `R32` directly onto `IO15`/`MODE_SELECT` | Added **`Q5` (`BSS84` P-MOSFET)** + `R45` (`100Ω`) | **Critical fix:** Eliminates ~1.1–1.4V voltage-divider conflict on `IO15` at reset; lights `D5` strictly on `MODE_SELECT = LOW`. |
| **Relay Override Switches** | `SW1`/`SW2` (`OS102011MA1QN1`): pin 1=GND, pin 2=NC, pin 3=coil | `SW1`/`SW2`: **pin 2 (COM)=GND**, pin 3=coil, pin 1=NC | **Critical fix:** Pin 2 is the common contact on `OS102011MA1QN1`. |
| **0Ω Jumper Resistors** | `R13, R29, R30, R34, R35, R36, R37, R38, R39, R40` (`0E`) | Replaced with direct wires | Optional 0Ω shunts omitted for schematic clarity (can be re-added if needed for debugging/current measurement). |
| **Resistors & Ceramic Caps** | BOM copy-pasted **`RC1206JR-0713RL` (13Ω)** for all resistors and **`C1206C105K5RACTU` (1µF)** for all ceramic caps | True values assigned (`10K`, `4.7K`, `1K`, `680E`, `560E`, `120E`, `22E`, `10E`, `10uF`, `100nF`, `1uF`) | **Critical BOM fix.** |
| **Designators** | Unannotated `B?`, `C?`, `D*`, `Component_1`, `Q2` missing value | Clean unique refs (`U1–U5`, `K1–K2`, `L1`, `J1–J6`, `C1–C27`, `R1–R45`, `Q1–Q5`) | Fully annotated schematic. |

All core ICs, modules, relays, connectors, diodes, and transistors (`ESP32-WROOM-32UE-N4`, `HLK-20M05`, `MOV-10D561KTR`, `R46KI3100DQM1M`, `RC112-0.5-10M`, `W5500 Lite`, `microSD` socket, `MikroBUS` socket, `THVD1400DR`, `SM712-02HTG`, `PC817-B`, `BC33725TA`, `ALDP105W`, `1N4007G-T`, `OS102011MA1QN1`, `282836-2`, `1757242`, `TSW-106-23-L-S`, `MP008280`) are **100% the same** as the original design.
