# Drone Flight Controller Board (`DRONE_FC` — STM32H743, Rev 4.0 Industrial Plan)

Complete, datasheet-verified, **8-sheet KiCad 10** schematic design for a **30.5 × 30.5 mm** multirotor flight controller based on the **STM32H743VIT6** (480 MHz Cortex-M7, 2 MB Flash, 1 MB RAM). Architected from a **15-board market & industrial benchmark** ([SYSTEM_ARCHITECTURE_STUDY.md](SYSTEM_ARCHITECTURE_STUDY.md)) with **Indian sourcing priority** (LionCircuits & Robu.in first, Element14 India / DigiKey / Mouser fallback).

> **PCB Layout & Placement Rules (10+ board benchmark + radial decoupling rule):** See [PCB_DESIGN_RULES.md](PCB_DESIGN_RULES.md)  
> **Interactive Web Placement Guide:** Open [placement_guide.html](placement_guide.html)

---

## Rev 4.0 Engineering & Visual Upgrade Plan

### 1. Refined Industrial Color Theme (Low-Saturation, Print-Safe)
Previous Rev 3.x fills were overly saturated pastel blocks. Rev 4.0 switches to a **mature, restrained engineering palette** modeled after modern Altium / STM32 / Pixhawk reference schematics — ultra-subtle `1–3%` neutral tints with crisp dark-accent borders that remain 100% legible in both color **and** black-and-white print:

| Domain | Accent / Border RGB | Fill Tint RGB | Rationale |
| :--- | :--- | :--- | :--- |
| **Power & Regulators** | `#7C5826` `(124, 88, 38)` Deep Bronze | `#FFFDF7` `(255, 253, 247)` Warm Ivory | Distinguishes power conversion without harsh yellow |
| **MCU (`STM32H743VIT6`)** | `#1D3557` `(29, 53, 87)` Classic Navy | `#F4F7FB` `(244, 247, 251)` Pale Ice | High-authority core controller focal point |
| **Sensors (IMU/Baro)** | `#2A605E` `(42, 96, 94)` Deep Slate-Teal | `#F4F9F8` `(244, 249, 248)` Whisper Mint | Clean visual grouping for precision analog/MEMS |
| **Video & OSD** | `#4A3B6B` `(74, 59, 107)` Deep Plum-Slate | `#F8F6FB` `(248, 246, 251)` Alabaster-Lilac | Separates video signal chain from digital control |
| **Comms & CAN** | `#2B5B84` `(43, 91, 132)` Steel Slate | `#F4F8FB` `(244, 248, 251)` Pale Mist | Distinguishes external buses & ESD protection |
| **Connectors / Misc** | `#475569` `(71, 85, 105)` Charcoal Slate | `#F6F7F9` `(246, 247, 249)` Neutral Paper | Neutral, unobtrusive off-board interfaces |
| **DNP / Optional** | `#9B2C2C` `(155, 44, 44)` Muted Brick | `#FDF6F6` `(253, 246, 246)` Soft Blush | Instantly flags unpopulated footprints (+ KiCad red `X`) |
| **Section Frames** | `#CBD5E1` `(203, 213, 225)` Light Slate | None | Subtle structure without overpowering wires/text |

### 2. Compact Placement & Tight-Framing Rules
- **Eliminate wasted wide gaps**: Section rectangles must hug their circuits tightly with uniform `6–10 mm` internal margins (no half-empty dashed boxes).
- **Balanced sheet utilization**: Group related sub-blocks cleanly without forcing tiny circuits into opposite corners of huge boxes.
- **Zero wrong placements or overlaps**: Verify component rotation (e.g., passives, MOSFETs, crystal orientation), pin-to-label clearance, and exact `1.27 mm` / `2.54 mm` grid alignment.

### 3. Multi-Agent Per-Page Verification Plan
*(Note: To keep execution fast, thorough, and within environment concurrency limits, we assign **8 dedicated parallel agents — 1 lead reviewer per schematic page** — rather than 50–60 redundant agents. Each agent inspects every block on its assigned sheet for electrical accuracy, compact placement, wrong orientations, and readability.)*

| Sheet | File | Assigned Agent | Verification Scope |
| :--- | :--- | :--- | :--- |
| 1 | `DRONE_FC.kicad_sch` | **Agent-S1 (Root)** | Block diagram layout, signal arrows, hierarchy cards, color legend, power budget |
| 2 | `power.kicad_sch` | **Agent-S2 (Power)** | LiPo/TVS, `U1` 5V buck, `U2` 9V buck, `SS54/SS14` OR, `U3/U4` LDOs, ADC dividers |
| 3 | `mcu_core.kicad_sch` | **Agent-S3 (MCU Core)** | `U5A` power/clk/boot, `U5B` ctrl, decoupling bank, USB-C+ESD, SWD, LEDs, buzzer |
| 4 | `mcu_io.kicad_sch` | **Agent-S4 (MCU IO)** | `U5C` buses, `U5D` UART/TIM, allocation table, wasted whitespace elimination |
| 5 | `sensors.kicad_sch` | **Agent-S5 (Sensors)** | `U7/U8` `ICM-42688-P`, `U9` `BMP388`, `U10` `BMM150 [DNP]`, `I2C2` pull-ups |
| 6 | `motor_esc.kicad_sch` | **Agent-S6 (ESC/Motors)** | `J5` 4-in-1 ESC 8p, `J6` M5–M8 aux, `33R` damping resistors, framing tightness |
| 7 | `video_osd.kicad_sch` | **Agent-S7 (Video/OSD)** | `U14` dual-cam switch, `U11` `AT7456E`, `Q2/Q3` VTX PIT switch, `J10` DJI O3/O4 |
| 8 | `ports_comm.kicad_sch` | **Agent-S8 (Ports/CAN)** | GPS+Mag, RC RX, Telem, `I2C1`, DroneCAN, `microSD`, `W25Q128 [DNP]`, `WS2812B` |

---

## Key Files
- `DRONE_FC.kicad_pro` / `DRONE_FC.kicad_sch` — KiCad 10 project & root schematic
- `DRONE_FC_Rev3_1_Clean.pdf` — Previous Rev 3.1 PDF (superseded once Rev 4.0 exports)
- `SCHEMATIC_CHECKLIST.md` — Industrial verification checklist
- `SYSTEM_ARCHITECTURE_STUDY.md` — 15-board market & industrial autopilot benchmark
- `BOM_drone_fc.csv` — Complete India-sourced BOM with MPNs & DNP column
- `verification/*.json` — Official datasheet pinout & electrical verification reports
- `erc_drone_fc.rpt` — KiCad 10 ERC report (**0 Errors**)
- `generate_drone_fc.py` — Reproducible Python schematic generator
