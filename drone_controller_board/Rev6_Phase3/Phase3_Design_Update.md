# DRONE_FC Rev 6.0 — Phase 3 Design Update & Engineering Package

> **Status:** `PHASE 3 AUTHORIZED — SCHEMATIC CAPTURE & ELECTRICAL VERIFICATION`  
> **Primary Reference:** SpeedyBee F405 V4 (power distribution, VTX switch, connector arrangement, peripheral architecture)  
> **Secondary Reference:** Matek F765-WING (9 V BEC rating, selectable video power architecture)  
> **Rev 5.1 Baseline:** Archived untouched in `Rev5_1_Archive/`  
> **Classification Key:** `VERIFIED` · `CALCULATED` · `PROPOSED` · `UNVERIFIED` · `FAILED`

---

## 1. SpeedyBee F405 V4 Functional Comparison (`VERIFIED`)

| Feature | SpeedyBee F405 V4 (Reference) | DRONE_FC Rev 6.0 (Our Design) | Engineering Delta / Note |
|---|---|---|---|
| **MCU** | `STM32F405` (168 MHz, 1 MB Flash) | **`STM32H743VIT6`** (480 MHz, 2 MB Flash, 1 MB RAM) | 2.8× clock, FPU/cache, dual-EKF & ArduPilot full support |
| **Input Voltage** | `3S–6S` LiPo | **`2S–6S` LiPo (`6.0–25.2 V`)** | **Cannot reuse F405 V4 buck-only 9 V topology** — requires 4-switch buck-boost |
| **5 V BEC** | `5 V / 3 A` total across 9 pad groups | **`5.0 V / 3.0 A` cont** (`LM76003RNPR` `3.5 A` sync buck) | Matches 3 A target across `6.0–25.2 V` |
| **9 V BEC** | `9 V / 3 A` total (`PINIO` USER1 switch) | **`9.0 V / 2.0 A` cont (`3.0 A` peak)** (`LM5176RHFR` 4-sw buck-boost) | True regulated `9.0 V` from `6.0 V` (`2S`) to `25.2 V` (`6S`) |
| **VTX Switch** | `PINIO` (`USER1`) on `9 V` rail | **Hardware eFuse / high-side switch (`PE10`, `100 kΩ` PD)** w/ OCP & SCP | Default-OFF at boot; hardware-safe `+5V` vs `+9V_VTX` |
| **IMUs** | Single `ICM-42688-P` (`SPI1`) | **Dual `ICM-42688-P`** (`SPI1` + `SPI4`, independent `LP5907` LDOs) | Redundant INS + vibration/failover resilience |
| **Baro / OSD** | `DPS310` / `AT7456E` (`SPI2`) | **`BMP390`** (`I2C2`) / **`AT7456E`** (`SPI2`) | High-precision `±0.25 m` baro |
| **Blackbox** | `SD` card slot (`SPI3`) | **`W25Q256JVEIQ` (32 MB, `SPI3`)** | Approved Phase 1 trade-off (no mechanical SD eject in crashes) |
| **CAN** | None | **`MCP2562FD-E/SN` (`FDCAN1`)** + ESD + 120 Ω + CMC footprint | Full ArduPilot DroneCAN support |
| **Outline** | `41.6 × 39.4 mm` (`30.5×30.5` M3) | **`36.5 × 36.5 mm`** (`30.5×30.5` M3) | Tighter footprint — requires compact `VQFN` & `3×3.3 mm` FETs |

---

## 2. Matek F765-WING Functional Comparison (`VERIFIED`)

| Feature | Matek F765-WING (Reference) | DRONE_FC Rev 6.0 (Our Design) | Engineering Delta / Note |
|---|---|---|---|
| **Input Range** | `9–36 V` (`3S–8S` LiPo) | **`6.0–25.2 V` (`2S–6S` LiPo)** | Matek `9 V` min cannot meet our `6.0 V` `2S` requirement |
| **9 V / Vx BEC** | `9 V / 12 V` (`2 A` cont, `3 A` max) for VTX/Cam | **`9.0 V` (`2 A` cont, `3 A` peak)** `LM5176RHFR` 4-sw buck-boost | Matches Matek `2 A` cont / `3 A` peak rating down to `6.0 V` |
| **Selectable Video Power** | Jumper-selectable `5 V / 9 V / 12 V` (`Vx`) | **Hardware-safe `+5V_SW` vs `+9V_VTX` jumper (`J9`)** | **Zero `VBAT` on `J9`/`J7`/`J10`** — prevents `25.2 V` on 5 V cams/O4 Lite |
| **MCU / Form Factor** | `STM32F765VIT6` (`54 × 36 mm` wing) | `STM32H743VIT6` (`36.5 × 36.5 mm` stack) | Multirotor 30.5×30.5 stack |

---

## 3. Final `5 V / 3 A` Converter Selection & Calculations (`VERIFIED` / `CALCULATED`)

- **Rejected:** `LMR36520ADDAR` (`2.0 A` max — **insufficient for `3.0 A` target**).
- **Selected:** **`TI LM76003RNPR`** (`3.5–60 V` operating, `65 V` abs max, **`3.5 A` continuous** synchronous buck, `WQFN-30` `6×4 mm` wettable flanks, `15 µA` IQ, `t_ON(min) = 65 ns`).
- **Inductor:** **`Coilcraft XAL5030-472MEC`** (`4.7 µH`, `5.9 A` `I_rms`, `6.7 A` `I_sat`, `36 mΩ` DCR, `5.68×5.48×3.1 mm`).
- **Operating Frequency:** `f_SW = 500 kHz` (`R_RT` per TI datasheet). At `25.2 V → 5.0 V`, `t_ON = 0.198 / 500 kHz = 396 ns >> 65 ns` (`t_ON(min)`).

| `V_IN` | Duty `D` | `I_IN` (`@ 3.0 A`) | `ΔI_L` | `I_L(peak)` | `P_IC` (`R_DS`+SW) | `P_ind` (`I²R`+core) | Efficiency `η` |
|---|---|---|---|---|---|---|---|
| `6.0 V` | `83.3%` | `2.71 A` | `0.35 A` | `3.18 A` | `0.87 W` | `0.36 W` | **`92.4%`** |
| `7.4 V` | `67.6%` | `2.19 A` | `0.69 A` | `3.35 A` | `0.83 W` | `0.37 W` | **`92.6%`** |
| `9.0 V` | `55.6%` | `1.80 A` | `0.95 A` | `3.47 A` | `0.80 W` | `0.37 W` | **`92.8%`** |
| `12.0 V` | `41.7%` | `1.35 A` | `1.24 A` | `3.62 A` | `0.77 W` | `0.37 W` | **`92.9%`** |
| `16.8 V` | `29.8%` | `0.96 A` | `1.49 A` | `3.75 A` | `0.77 W` | `0.37 W` | **`92.9%`** |
| `25.2 V` | `19.8%` | `0.64 A` | `1.71 A` | `3.85 A` | `0.80 W` | `0.37 W` | **`92.7%`** |

---

## 4–6. `9 V / 2 A` (`3 A` Peak) 4-Switch Buck-Boost Shortlist, Package & Controller Comparison (`VERIFIED` / `CALCULATED`)

### 5. `LM5176` Package Comparison (`VQFN-28` vs `HTSSOP-28`)
| Parameter | `LM5176RHFR` (`VQFN-28`) — **SELECTED** | `LM5176PWPR` (`HTSSOP-28`) |
|---|---|---|
| Body / Footprint | **`5.0 × 4.0 mm` (`20 mm²`)** | `9.7 × 4.4 mm` (`~62 mm²` w/ leads) — **3.1× larger!** |
| `R_θJA` (TI Datasheet) | `34.7 °C/W` (PowerPAD) | `32.6 °C/W` (PowerPAD) |
| Lion Circuits Stock | **2,984 Global (`₹1,027.31` 1+, `₹747.83` 100+)** | Not indexed in search |

### 6. `LM51772` & `LM5177` Comparison
| Controller | Package & Size | `V_IN` Max / Abs | Control / Interface | Decision |
|---|---|---|---|---|
| **`LM5176RHFR`** | **`VQFN-28` (`5×4 mm`, `20 mm²`)** | `55 V` / `60 V` | Analog `RT`/`COMP`/`ISNS`, proven 4-sw | **SELECTED** — smallest footprint, in stock on LC |
| `LM51772RHAR` | `VQFN-40` (`6×6 mm`, `36 mm²`) | `55 V` / `60 V` | I2C programmable `V_OUT`/`I_LIM` | **Not selected** — 80% larger IC, unnecessary I2C firmware dependency |
| `LM51770DCPR` | `HTSSOP-38` (`9.7×4.4 mm`) | `75 V` / `85 V` | Bidirectional, `₹978.05` on LC | **Fallback** if `>60 V` transient margin required |
| ~~`TPS55288`~~ | `QFN-26` | `36 V` / `36 V` | Integrated 4-sw | **`FAILED` (rejected)** — destroyed by `SMBJ30A` `48.4 V` clamp |

### 4. `LM5176RHFR` Calculations (`4× CSD18543Q3AT`, `XAL5030-472MEC` `4.7 µH`, `f_SW = 400 kHz`, `R_SNS = 15 mΩ`)

**At `I_OUT = 2.0 A` Continuous (`18.0 W`):**
| `V_IN` | Mode | `I_IN` | `I_L(avg)` | `ΔI_L` | `I_L(peak)` | `I_L(RMS)` | `P_FET` | `P_ind` | `P_ctrl` | `η` |
|---|---|---|---|---|---|---|---|---|---|---|
| **`6.0 V`** | Boost (`D=33.3%`) | **`3.16 A`** | `3.00 A` | `1.06 A` | `3.53 A` | `3.02 A` | `0.37 W` | `0.41 W` | `0.08 W` | **`94.8%`** |
| `7.4 V` | Boost (`D=17.8%`) | `2.53 A` | `2.43 A` | `0.70 A` | `2.78 A` | `2.44 A` | `0.25 W` | `0.29 W` | `0.09 W` | **`96.1%`** |
| `9.0 V` | Buck-Boost | `2.08 A` | `2.00 A` | `1.20 A` | `2.60 A` | `2.03 A` | `0.20 W` | `0.23 W` | `0.19 W` | **`96.3%`** |
| `12.0 V` | Buck (`D=75.0%`) | `1.55 A` | `2.00 A` | `1.20 A` | `2.60 A` | `2.03 A` | `0.20 W` | `0.21 W` | `0.12 W` | **`96.9%`** |
| `16.8 V` | Buck (`D=53.6%`) | `1.11 A` | `2.00 A` | `2.22 A` | `3.11 A` | `2.10 A` | `0.24 W` | `0.22 W` | `0.12 W` | **`96.6%`** |
| `25.2 V` | Buck (`D=35.7%`) | `0.74 A` | `2.00 A` | `3.08 A` | `3.54 A` | `2.19 A` | `0.29 W` | `0.23 W` | `0.12 W` | **`96.2%`** |

**At `I_OUT = 3.0 A` Peak (`27.0 W`):**
| `V_IN` | Mode | `I_IN` | `I_L(avg)` | `ΔI_L` | `I_L(peak)` | `I_L(RMS)` | `P_FET` | `P_ind` | `P_ctrl` | `η` |
|---|---|---|---|---|---|---|---|---|---|---|
| **`6.0 V`** | Boost (`D=33.3%`) | **`4.83 A`** | `4.50 A` | `1.06 A` | **`5.03 A`** | **`4.51 A`** | `0.76 W` | `0.81 W` | `0.08 W` | **`93.2%`** |
| `7.4 V` | Boost (`D=17.8%`) | `3.83 A` | `3.65 A` | `0.70 A` | `4.00 A` | `3.65 A` | `0.52 W` | `0.56 W` | `0.09 W` | **`95.2%`** |
| `9.0 V` | Buck-Boost | `3.13 A` | `3.00 A` | `1.20 A` | `3.60 A` | `3.02 A` | `0.39 W` | `0.41 W` | `0.19 W` | **`96.0%`** |
| `12.0 V` | Buck (`D=75.0%`) | `2.34 A` | `3.00 A` | `1.20 A` | `3.60 A` | `3.02 A` | `0.39 W` | `0.39 W` | `0.12 W` | **`96.3%`** |
| `16.8 V` | Buck (`D=53.6%`) | `1.67 A` | `3.00 A` | `2.22 A` | `4.11 A` | `3.07 A` | `0.44 W` | `0.40 W` | `0.12 W` | **`96.1%`** |
| `25.2 V` | Buck (`D=35.7%`) | `1.12 A` | `3.00 A` | `3.08 A` | `4.54 A` | `3.13 A` | `0.52 W` | `0.41 W` | `0.12 W` | **`95.7%`** |

---

## 7. External MOSFET & Inductor Shortlist (`VERIFIED`)

- **4× Power MOSFETs (`Q4–Q7`):** **`TI CSD18543Q3AT`** (`60 V`, `12 A (Ta)` / `60 A (Tc)`, `15.6 mΩ` max @ `4.5 V`, `14.5 nC` `Q_g`, `1.15 nF` `C_iss`, **`8-VSONP 3.0 × 3.3 mm`**). Saves `~76 mm²` vs `5×6 mm` FETs (`CSD18534Q5A` is `5×6 mm` fallback at `₹77.18`).
- **Inductors (`L1` 5 V, `L2` 9 V):** **`Coilcraft XAL5030-472MEC`** (`4.7 µH`, `5.9 A` `I_rms`, `6.7 A` `I_sat`, `36 mΩ` DCR, `5.68×5.48×3.1 mm`). Peak `5.03 A` at `6 V / 3 A` leaves **`33%` saturation margin**!

---

## 8–9. Switchable VTX Power & Hardware-Safe DJI Power Selection (`PROPOSED`)

- **VTX Power Switch (`U16`):** **`TI TPS259520DSGR`** (`2.7–18 V`, `4 A` eFuse, `34 mΩ`, `2×2 mm WSON-12`, adjustable `I_LIM` set to **`3.2 A`**) gated by `VTX_PWR_EN` (`PE10` with **`100 kΩ` pull-down** `R48` → **default OFF at startup**). Provides hardware **overcurrent, fast short-circuit trip, slew-rate inrush control, and OVP clamp**.
- **DJI O3 / O4 Pro (`J10` 6-pin):** Pin 1 = **`+9V_VTX`** (`9.0 V` regulated, `2 A` cont / `3 A` peak). Safely inside `7.4–26.4 V` spec of DJI O3 & O4 Pro AND `3.7–13.2 V` spec of DJI O4 Lite!
- **Hardware-Safe `5 V` Option (`J9` + `U17` `TPS2553DBVR-1`):**
  - `U17` (`TPS2553DBVR-1`, `SOT-23-6`, `1.5 A` current-limited switch) feeds `+5V_CAM_SW` to `J9` Pad 1.
  - `J9` (`CAM_PWR_SEL`) selects **`+5V_CAM_SW` (default, Pad 1–2)** or **`+9V_VTX` (Pad 2–3)** for `J7` (`CAM1`) / `O4 Lite` pad.
  - **Crucial Hardware Safety:** **`VBAT` is NEVER routed to `J7`, `J9`, or `J10`!** A `5 V`-only camera or `O4 Lite` can **never** see `25.2 V` battery voltage regardless of firmware state.

---

## 10. CAN Transceiver: `MCP2562FD-E/SN` (`VERIFIED`)

| Parameter | `TJA1051T/3/1J` (Old — `NRND`) | **`MCP2562FD-E/SN` (Selected)** |
|---|---|---|
| Lifecycle / LC Stock | **`NRND`** | **Active — 13,886 Global (`₹149.61` 1+, `₹115.27` 100+)** |
| Package | `SOIC-8` | **`SOIC-8` (`3.9 mm` width)** (`MCP2562FDT-H/SN` `-40..+150 °C` alt) |
| `VDD` / `VIO` | `4.5–5.5 V` / `2.8–5.5 V` | **`4.5–5.5 V` / `1.8–5.5 V`** (`+3V3` MCU compatible!) |
| Max Prop Delay / Rate | `220 ns` / `5 Mbps` | **`120 ns` max / `8 Mbps` CAN FD** (full Classical CAN / DroneCAN) |
| Standby (`STBY`) | `S` pin | **Pin 8 `STBY`** (`10 kΩ` pull-down to `GND` = Normal mode; optional `GPIO` override) |
| ESD / Bus Fault | `±8 kV` | **`±14 kV` IEC61000-4-2**, `±40 V`+ automotive bus short protection |
| Implementation | — | `PD1` (`FDCAN1_TX`) → Pin 1 (`TXD`), `PD0` (`FDCAN1_RX`) ← Pin 4 (`RXD`), `100 nF` on `VDD` & `VIO`, `PESD2CAN` ESD (`D5`), optional CMC footprint (`L4`), `120 Ω` termination w/ solder jumper (`R38`/`JP1`), `J16` Pixhawk DroneCAN 4-pin (`+5V, CANH, CANL, GND`), test points `TP_CANH`, `TP_CANL` |

---

## 11–13. Updated Power Tree, Load Budget & Input Protection (`CALCULATED`)

- **Input Protection (`VBAT`):** `J1` → **`SMBJ30A`** (`V_C(max) = 48.4 V @ 12.4 A`) → **`≥ 60 V` Reverse-Polarity P-FET/Ideal Diode** (`Q8` `60 V` MOSFET + gate clamp) → **`4× 10 µF / 63 V` X7R 1206 MLCCs** (`63 V > 48.4 V` clamp!) + external `470–1000 µF / 35–50 V` pigtail cap.
- **Load Budget Summary:**
  - `+3V3` (`U3` `TLV62569`, `2.0 A`): `355 mA` max (`1.17 W`, `U3` loss `~0.06 W`).
  - `+3V3_IMU1` (`U14` `LP5907`, `250 mA`): `10 mA` max (`17 mW`).
  - `+3V3_IMU2` (`U15` `LP5907`, `250 mA`): `6 mA` max (`10 mW`).
  - **`+5V` (`U1` `LM76003`, `3.5 A`):** `U3` (`0.25 A`) + `U14/15` (`0.02 A`) + `U11` OSD (`0.10 A`) + `U12` CAN (`0.07 A`) + `J11` GPS (`0.10 A`) + `J12` ELRS (`0.15 A`) + `J13/14` UARTs (`0.20 A`) + `J4` BZ (`0.04 A`) + `J19` WS2812B (`0.60 A` limit for onboard; ext BEC for large strips) + `J7/J9` Cam (`0.20 A`) = **`1.73 A` typ max (`2.5–3.0 A` w/ O4 Lite or extra 5 V accessories)** — `3.5 A` `LM76003` gives comfortable margin!
  - **`+9V` (`U2` `LM5176`, `2.0 A` cont / `3.0 A` peak):** DJI O3/O4 Pro (`1.5–2.0 A` cont, `3.0 A` peak) or Analog VTX.

---

## 14–15. Updated Component BOM & Lion Circuits-First Sourcing Report (`VERIFIED`)

| Ref | Exact MPN | Mfg | Package | Lifecycle | LC Stock / Lead | Price (1+ excl GST) | Source |
|---|---|---|---|---|---|---|---|
| `U5` | `STM32H743VIT6` | STMicro | `LQFP-100` | Active | 944 Global (7–10 d) | `₹1,515.71` | [LionCircuits](https://www.lioncircuits.com/parts/STM32H743VIT6) |
| `U1` | `LM76003RNPR` | TI | `WQFN-30` (`6×4`) | Active | 1,806 Global (7–10 d) | `₹440.90` | [LionCircuits](https://www.lioncircuits.com/parts/LM76003RNPR) |
| `U2` | `LM5176RHFR` | TI | `VQFN-28` (`5×4`) | Active | 2,984 Global (7–10 d) | `₹1,027.31` | [LionCircuits](https://www.lioncircuits.com/parts/LM5176RHFR) |
| `Q4–Q7` | `CSD18543Q3AT` (×4) | TI | `VSONP-8` (`3×3.3`) | Active | 16 Global (7–10 d) | `₹291.87` | [LionCircuits](https://www.lioncircuits.com/parts/CSD18543Q3AT) *(Alt: `DMN6013LFG-7` `₹168.23`)* |
| `L1, L2` | `XAL5030-472MEC` (×2) | Coilcraft | `5.7×5.5×3.1` | Active | 2,833 Global (7–10 d) | `₹653.17` | [LionCircuits](https://www.lioncircuits.com/parts/XAL5030-472MEC) |
| `U3` | `TLV62569DBVR` | TI | `SOT-23-5` | Active | 3 India (24 h) / 281k Global | `₹35.69` | [LionCircuits](https://www.lioncircuits.com/parts/TLV62569DBVR) |
| `U14, U15` | `LP5907MFX-3.3/NOPB` (×2) | TI | `SOT-23-5` | Active | 210k Global (7–10 d) | `₹80.51` | [LionCircuits](https://www.lioncircuits.com/parts/LP5907MFX-3.3%2FNOPB) |
| `U12` | `MCP2562FD-E/SN` | Microchip | `SOIC-8` | Active | 13,886 Global (7–10 d) | `₹149.61` | [LionCircuits](https://www.lioncircuits.com/parts/MCP2562FD-E%2FSN) |
| `U17` | `TPS2553DBVR-1` | TI | `SOT-23-6` | Active | 10,013 Global (7–10 d) | `₹68.31` | [LionCircuits](https://www.lioncircuits.com/parts/TPS2553DBVR-1) |
| `U16` | `TPS259520DSGR` | TI | `WSON-12` (`2×2`) | Active | Element14 / Arrow / RS India | — | Authorized India fallback |
| `U6` | `USBLC6-2SC6` | STMicro | `SOT-23-6` | Active | Global stock | `₹65.87` | [LionCircuits](https://www.lioncircuits.com/parts/USBLC6-2SC6) |
| `D1` | `SMBJ30A` | Littelfuse | `SMB` | Active | 23,995 Global (7–10 d) | `₹72.47` | [LionCircuits](https://www.lioncircuits.com/parts/SMBJ30A) |
| `U7, U8` | `ICM-42688-P` (×2) | TDK | `LGA-14` | Active | OOS on LC → Element14/Arrow/Robu | `₹609.24` ref | [LionCircuits](https://www.lioncircuits.com/parts/ICM-42688-P) |
| `U9` | `BMP390` *(alt `BMP388`)* | Bosch | `LGA-10` | Active | `BMP390` via Element14/RS; **`BMP388` in stock LC** (`₹942.13`) | — | [LionCircuits BMP388](https://www.lioncircuits.com/parts/BMP388) |
| `U13` | `W25Q256JVEIQ` | Winbond | `WSON-8` (`8×6`) | Active | Element14 / Arrow / Avnet / RS | — | Authorized India fallback |
| `U11` | `AT7456E` | Zhongkewei | `HTSSOP-28-EP` | `UNVERIFIED` | Verify authorized stock | — | Phase 3 open check |

---

## 16. Thermal & PCB Area Assessment (`36.5 × 36.5 mm`) (`CALCULATED`)

- **Total Power & Protection Area (`B.Cu`):**
  - `U1` (`LM76003` `6×4` + `XAL5030` `5.7×5.5` + caps): `~95 mm²`
  - `U2` (`LM5176RHFR` `5×4` + `4× CSD18543Q3AT` `3×3.3` + `XAL5030` `5.7×5.5` + `R_SNS` + passives): **`~145 mm²`** *(down from `220 mm²` w/ `HTSSOP` + `5×6` FETs!)*
  - `U3` (`TLV62569`) + `U14`/`U15` (`LP5907`) + `U16`/`U17` (VTX switches) + `SMBJ30A` + rev-pol + `63 V` MLCCs: `~135 mm²`
  - **Total Power Area:** **`~375 mm²`** (~`28%` of one side of `1,332 mm²` PCB, minus `4× M3` keepouts). **Fits on `36.5 × 36.5 mm`** with `U1` & `U2` placed on `B.Cu` South/West opposite `U7`/`U8`/`U9` on `T.Cu` North/Center, **contingent on 4-layer thermal via arrays** (`≥ 16` vias under `LM76003`, `≥ 9` under `LM5176` & each `CSD18543Q3AT`).
- **Worst-Case Thermal Rise (`T_A = 45 °C` enclosed):**
  - `LM76003` (`0.87 W` @ `6 V, 3 A`, `R_θJA ≈ 30 °C/W` on 4-layer): `ΔT ≈ +26 °C` → `T_J ≈ 71 °C` (`<< 150 °C` max).
  - `LM5176` + 4 FETs (`0.76 W` total FETs @ `6 V, 3 A` peak, `~0.19 W` per FET): `ΔT ≈ +15 °C` per FET (`T_J ≈ 60 °C`).
  - `XAL5030-472MEC` (`0.81 W` @ `6 V, 3 A` peak): `ΔT ≈ +25 °C` (`<< 125 °C` max).

---

## 17. Updated Engineering Risk Register

| ID | Risk | Severity | Mitigation | Status |
|---|---|---|---|---|
| `P3-01` | `CSD18543Q3AT` only 16 pcs on LC | MEDIUM | `DMN6013LFG-7` (`₹168.23`) or `CSD18534Q5A` (`54k` stock, `5×6 mm`) as approved 2nd source | `OPEN` |
| `P3-02` | `ICM-42688-P`, `BMP390`, `W25Q256`, `TPS259520` LC stock gaps | HIGH | Procure via Element14 / Arrow / Avnet / RS India; `BMP388` in stock on LC | `OPEN` |
| `P3-03` | `AT7456E` datasheet/stock & `W25Q256` 4-byte addr in INAV | MEDIUM | Bench-verify in Phase 8; `W25Q128JVSSIQ` fallback | `UNVERIFIED` |
| `P3-04` | Combined `6 V` (`2S`) input current `~7.5 A` peak (`5V@3A + 9V@3A`) | HIGH | Size rev-pol P-FET & `VBAT` pours for `≥ 10 A` continuous | `OPEN — Phase 4` |
| `P3-05` | `36.5 × 36.5 mm` `B.Cu` congestion w/ `LM5176` + `LM76003` + connectors | HIGH | Verify exact courtyard & thermal copper in Phase 4 before routing | `OPEN — Phase 4` |
