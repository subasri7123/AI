# DRONE_FC Rev 6.0 — Revision History & Phase 3 Design Review

## Part A: Revision History

| Revision | Date | Commit | Summary of Changes |
|---|---|---|---|
| **Rev 5.1** | 2026-12-29 | `f510b82` | Archived baseline (`Rev5_1_Archive/`): `TPS54360` async bucks, `AP2112K` LDO, `BMP388`, `W25Q128`, `TJA1051`, `SS54` rev-pol, `35 V` bulk cap. |
| **Rev 6.0 Phase 1** | 2026-12-30 | `eda77ca` | Approved requirements (`DRONE_FC_Requirements.md`): `2S–6S` (`6.0–25.2 V`), sync 5 V & 4-sw 9 V, 2× IMU LDOs, `BMP390`, `W25Q256`, external mag only. |
| **Rev 6.0 Phase 2 / 2R** | 2026-12-30 | `4179fca` / `7b5f219` | Architecture & Lion Circuits sourcing review; user overrode Option B in Phase 3 to **mandate `9 V / 2 A (3 A peak)` BEC**, **`5 V / 3 A` BEC**, and **`MCP2562FD`**. |
| **Rev 6.0 Phase 3 (v3.0)** | 2026-12-30 | `23a63c3` | Initial 16-sheet KiCad 10 schematic (`LM76003`, `LM5176RHFR`, `CSD18543Q3AT`, `XAL5030-472MEC`, `TLV62569`, `LP5907`, `TPS259520`, `TPS2553`, `MCP2562FD`). |
| **Rev 6.0 Phase 3 (v3.1 — Graphite Aurora)** | 2026-12-30 | *Current* | Upgraded to **Graphite Aurora** design system: 5-zone root architecture, 58 refined custom symbols, `IMU2` restored to dedicated `SPI4` (`PE12–15`), added full `LM76003`/`LM5176` passives (`BOOT`, `VCC`, `RT`, `SLOPE`, `SS`, `COMP`, `R_SNS`), added `L4` CMC `[DNP]`, `JP1` 120 Ω jumper, `TP7/TP8`, **0 ERC errors**, Color + Monochrome PDFs, Hi-Res Root & 17 PNG previews. |

---

## Part B: 13 Critical Engineering Review Items

| # | Review Item | Classification | Engineering Assessment & Phase 4 Action |
|---|---|---|---|
| 1 | **`LM5176` (`55 V` op / `60 V` abs) vs `SMBJ30A` (`48.4 V` clamp)** | `CALCULATED` | `+11.6 V` static margin below `60 V` abs max. High-frequency `VIN` MLCCs (`4× 10 µF / 63 V` + `100 nF / 100 V`) must be placed `< 2 mm` from `Q4` drain & `LM5176` `VIN` to limit parasitic ringing overshoot `< 5 V` (total `< 53.4 V`). |
| 2 | **`60 V` External MOSFETs (`CSD18543Q3AT`) Stress Margin** | `CALCULATED` | At `25.2 V` max normal `VBAT`, `V_DS` margin is `34.8 V` (`2.38×`). Under `48.4 V` TVS clamp, `11.6 V` margin remains; add RC snubber footprints (`R_SNUB/C_SNUB` `[DNP]`) on `SW1/SW2` in Phase 4 if ringing exceeds `54 V`. |
| 3 | **Reverse-Polarity Protection (`DMP6023LE` / `60 V` P-FET)** | `PROPOSED` | Replaces `40 V` `SS54`. Verify `V_GS(max)` Zener clamp (`12–15 V` Zener + `100 kΩ` resistor) in Phase 4/bring-up so `25.2 V` `VBAT` does not exceed `±20 V` `V_GS` limit! |
| 4 | **`2S` (`6.0 V`) Worst-Case Combined Input Current** | `CALCULATED` | `5 V @ 3 A` (`2.71 A`) + `9 V @ 3 A` peak (`4.83 A`) = **`7.54 A` peak** (`~5.9 A` continuous at `9 V @ 2 A`). Size `VBAT` pours & rev-pol FET for `≥ 10 A` continuous. |
| 5 | **`LM76003` & `LM5176` Feedback & Compensation** | `CALCULATED` | `LM76003`: `V_REF = 1.0 V`, `R5 = 40.2 kΩ`, `R6 = 10 kΩ` → `5.02 V`. `LM5176`: `V_REF = 0.8 V`, `R7 = 102 kΩ`, `R8 = 10 kΩ` → `8.96 V`. `RT`: `24.9 kΩ` (`500 kHz`), `49.9 kΩ` (`400 kHz`). Verify exact `COMP` & `SLOPE` values in TI Quickstart/WEBENCH before Phase 4 freeze. |
| 6 | **4-Switch Gate-Drive & Bootstrap (`BOOT1/2`)** | `VERIFIED` | `100 nF / 25 V` X7R bootstrap caps (`C38`, `C39`) wired `BOOT1–SW1` and `BOOT2–SW2`; `2.2 µF` (`C37`) on `VCC`. |
| 7 | **`TPS259520DSGR` (`+9V_VTX` eFuse)** | `PROPOSED` | `2.7–18 V` (`20 V` abs max) is ideal for `9.0 V`. `R14 = 470 Ω` sets `I_LIM ≈ 3.2 A` (confirm exact `R_ILM` formula in TI `TPS2595` datasheet). |
| 8 | **`TPS2553DBVR-1` (`+5V_CAM_SW`)** | `VERIFIED` | `2.5–6.5 V`, `R15 = 18 kΩ` → `~1.4–1.5 A` current limit; ample for `5 V` analog cams (`0.2 A`) or `DJI O4 Lite` (`~1.1 A` @ `5 V`). |
| 9 | **DJI Connector (`J10`) Supply & Signal Compatibility** | `VERIFIED` | Pin 1 = `+9V_VTX` (`9.0 V` regulated), which satisfies **DJI O3 (`7.4–26.4 V`)**, **O4 Pro (`7.4–26.4 V`)**, AND **O4 Lite (`3.7–13.2 V`)** simultaneously without `VBAT` exposure! |
| 10 | **`W25Q256JVEIQ` Addressing & Firmware Support** | `UNVERIFIED` | Dedicated `SPI3` (`PB3/4/5`). Must bench-verify 4-byte addressing (`0xEF4019`) on Betaflight/INAV/ArduPilot; `W25Q128JVSIQ` is pin-compatible fallback. |
| 11 | **`BMP390` Package & Driver Compatibility** | `VERIFIED` | `LGA-10` (`2×2 mm`), pin-compatible with `BMP388` (which is in stock on Lion Circuits at `₹942.13` as immediate fallback). |
| 12 | **`AT7456E` Availability & Pin Mapping** | `UNVERIFIED` | `SPI2` (`PB12–15`) + `27 MHz` XTAL. Verify exact distributor stock & full 28-pin datasheet before Phase 4/BOM order. |
| 13 | **Thermal-Pad & Via Implementation** | `CALCULATED` | Phase 4 PCB must include `≥ 16` thermal vias (`0.3 mm` drill) under `U1` (`LM76003`), `≥ 9` under `U2` (`LM5176RHFR`) & each `CSD18543Q3AT` (`Q4–Q7`) tied to `In1.Cu` GND plane. |
