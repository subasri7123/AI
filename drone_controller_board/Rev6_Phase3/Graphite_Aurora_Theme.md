# DRONE_FC Rev 6.0 — GRAPHITE AURORA Theme Documentation

> **Design Identity:** `GRAPHITE AURORA — AEROSPACE ELECTRONICS ENGINEERING`  
> **Deliverables:** Native KiCad 10 project (`DRONE_FC_Rev6.kicad_pro`), Colour PDF (`DRONE_FC_Rev6_Color.pdf`), Monochrome PDF (`DRONE_FC_Rev6_Mono.pdf`), Root Hi-Res PNG, and 17 Sheet Previews.

---

## 1. Colour System & Category Mapping

| Category | Hex | RGB (KiCad `0–255`) | Stroke | Fill (Soft Printable Tint) | Applied To |
|---|---|---|---|---|---|
| **Graphite** | `#18232F` | `24 35 47` | Solid / Dash | Banner Solid (`1.0`), Legend (`0.08`) | Root title banner, legend panel, neutral frames |
| **Aurora Cyan** | `#20B9C5` | `32 185 197` | `16 125 135` | `32 185 197 0.14` | `STM32H743VIT6`, HSE crystal, reset/boot |
| **Power Amber** | `#E8AD51` | `232 173 81` | `184 115 14` | `232 173 81 0.16` | `LM76003`, `LM5176`, `CSD18543Q3AT`, `TLV62569`, `LP5907`, `SMBJ30A`, `Q8`, inductors |
| **Sensor Mint** | `#75C58B` | `117 197 139` | `48 135 72` | `117 197 139 0.16` | Dual `ICM-42688-P`, `BMP390`, `W25Q256JVEIQ` |
| **Comm Violet** | `#9B8AE8` | `155 138 232` | `102 82 185` | `155 138 232 0.15` | `MCP2562FD-E/SN`, `PESD2CAN`, `CMC_CAN`, `USB-C`, `USBLC6-2SC6`, DroneCAN |
| **Video Coral** | `#EC8290` | `236 130 144` | `185 65 82` | `236 130 144 0.16` | `AT7456E` OSD, `TPS259520` eFuse, `TPS2553`, `J7/J8/J9/J10` |
| **External I/O Sky Blue** | `#75A9E8` | `117 169 232` | `45 105 180` | `117 169 232 0.15` | `J3` SWD, `J5/J6` ESC/Motors, `J11–J15` GPS/ELRS/UART/I2C, `J4/J19` Buzzer/LEDs |
| **Light Text** | `#F2F6FA` | `242 246 250` | — | — | High-contrast title text inside `#18232F` Graphite banner |

---

## 2. KiCad 10 Theme Support & Printability Decisions

- **Native Support (`VERIFIED`):** KiCad 10 `.kicad_sch` and `.kicad_sym` natively support per-object RGBA `(stroke (color R G B A))` and `(fill (type color) (color R G B A))` as well as colored text.
- **Screen vs Print Balance:** Instead of dark `#18232F` full-page backgrounds (which waste toner and reduce contrast on black-and-white laser prints), the **Graphite** `#18232F` fill is used on the **Root Banner** with `#F2F6FA` text, while circuit sheets use **high-contrast dark strokes + 14–16% alpha category tints** on a clean paper background.
- **Monochrome PDF (`DRONE_FC_Rev6_Mono.pdf`):** Exported with `kicad-cli sch export pdf --black-and-white` — every pin number, net label, and reference designator remains 100% crisp and legible.
