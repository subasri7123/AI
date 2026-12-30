# DRONE_FC Rev 6.0 — Electrical Connection & ERC Audit Report

> **ERC Result (`ERC_Report.txt`):** **`0` Errors** | **`137` Warnings** (100% `footprint_link_issues` from headless CLI without global `fp-lib-table`; **0** off-grid, **0** unconnected wire, **0** pin-type conflicts!)

---

## 1. ERC Breakdown

| Check Type | Count | Severity | Resolution / Engineering Assessment |
|---|---|---|---|
| Electrical / Pin-to-Pin / Unconnected / Off-Grid | **0** | Error / Warning | **PASS** — all 16 sheets + root sheet aligned to `1.27 mm` grid, all `PWR_FLAG`s verified, all unused pins explicitly `no_connect`. |
| `footprint_link_issues` | `137` | Warning | Headless Linux CLI runs without user desktop `fp-lib-table`; footprint names match KiCad 10 standard libraries + custom Phase 4 project footprints (`06_Libraries/`). |

---

## 2. Peripheral & Netlist Synchronization Audit (`VERIFIED`)

- **IMUs:**
  - `U7` (`ICM-42688-P` #1) → `SPI1` (`PA5/PA6/PD7`), `PA4` (`IMU1_CS`), `PC4` (`IMU1_INT`), `+3V3_IMU1` (`U14`).
  - `U8` (`ICM-42688-P` #2) → **`SPI4` (`PE12/PE13/PE14`)**, `PE15` (`IMU2_CS`), `PC5` (`IMU2_INT`), `+3V3_IMU2` (`U15`). **Completely isolated from `U7` and `U13`!**
- **Barometer (`U9` `BMP390`):** `I2C2` (`PB10/PB11`, `4.7 kΩ` pull-ups `R3/R4`), `CSB` tied high (`+3V3_IMU1`), `SDO` tied low (`GND`) → I2C address `0x76`.
- **Blackbox (`U13` `W25Q256JVEIQ`):** `SPI3` (`PB3/PB4/PB5`), `PD15` (`FLASH_CS`), `+3V3`.
- **Analog OSD (`U11` `AT7456E`):** `SPI2` (`PB13/PB14/PB15`), `PB12` (`OSD_CS`), `27 MHz` crystal (`Y2`), `CAM_VIDEO` (`J7` Pin 3) → `VTX_VIDEO` (`J8` Pin 3).
- **VTX & Camera Power (`U16` + `U17` + `J9`):**
  - `U16` (`TPS259520DSGR`): `+9V` → `+9V_VTX` (`3.2 A` `I_LIM` via `R14 = 470 Ω`), enabled by `PE10` (`VTX_PWR_EN`) with `100 kΩ` pull-down `R48` (**default OFF**).
  - `U17` (`TPS2553DBVR-1`): `+5V` → `+5V_CAM_SW` (`1.5 A` `I_LIM` via `R15 = 18 kΩ`).
  - `J9` (`CAM_PWR_SEL`): selects `+5V_CAM_SW` (Pin 1) or `+9V_VTX` (Pin 3) → `CAM_PWR` (`J7` Pin 1). **Zero `VBAT` path to `J7`, `J9`, or `J10`!**
- **DroneCAN (`U12` `MCP2562FD-E/SN`):** `PD1` (`CAN1_TX`), `PD0` (`CAN1_RX`), `VDD = +5V` (`C40`), `VIO = +3V3` (`C41`), `STBY` pulled down (`R16 = 10 kΩ`, Normal mode), optional CMC (`L4` `[DNP]`), selectable `120 Ω` termination (`JP1` + `R38`), `PESD2CAN` (`D5`), `TP7/TP8` (`CANH`/`CANL`), `J16` Pixhawk 4-pin.
- **Motors (`M1–M8`):** `TIM3_CH3/4` (`PB0/PB1`), `TIM5_CH1..4` (`PA0..PA3`), `TIM4_CH1/2` (`PD12/PD13`), all through `33 Ω` series damping resistors (`R26–R33`).
