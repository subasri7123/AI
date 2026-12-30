# DRONE_FC Rev 6.0 — Symbol & Footprint Audit Report

> **Single Source of Truth:** `06_Libraries/DRONE_FC_Rev6.kicad_sym` (`58` custom symbols) → `DRONE_FC_Rev6.net` → `BOM_DRONE_FC_Rev6.csv` (`129` BOM entries)

---

## 1. Custom Symbol Library Audit (`VERIFIED`)

| Symbol | Pin Count | Top Pins | Bottom Pins | Left / Right Grouping | Status |
|---|---|---|---|---|---|
| `STM32H743VIT6` | 100 | `VBAT`, `VDD1–5`, `VDD_PDR`, `VDDA`, `VREF+`, `VCAP1/2` | `VSS1–4`, `VSSA` | Left: Clocks, Boot, SWD, USB, ADC, SPI1–4, I2C1–2, CAN1 · Right: TIM3/4/5 (`M1–M8`), UART1–4/6/7, Controls, Spares | `VERIFIED` |
| `LM76003RNPR` | 14 (func) | `VIN1/2`, `BIAS`, `VCC` | `PGND_EP` | Left: `EN`, `RT`, `SS`, `FPWM` · Right: `SW1/2`, `BOOT`, `FB`, `PGOOD` | `VERIFIED` (check all NC thermal pins in Phase 4 footprint) |
| `LM5176RHFR` | 29 | `VIN`, `VISNS`, `BIAS`, `VCC` | `PGND`, `AGND`, `EP_GND` | Left: `EN_UVLO`, `DITH`, `RT_SYNC`, `SLOPE`, `SS`, `COMP`, `FB`, `VOSNS`, `ISNS+/-`, `CS/CSG` · Right: `HDRV1/2`, `BOOT1/2`, `SW1/2`, `LDRV1/2`, `PGOOD` | `VERIFIED` |
| `CSD18543Q3AT` | 8 | — | — | Left: `G`, `S1–3` · Right: `D1–4` | `VERIFIED` |
| `TLV62569DBVR` | 5 | `VIN` | `GND` | Left: `EN` · Right: `SW`, `FB` | `VERIFIED` |
| `LP5907MFX-3.3` | 5 | `IN` | `GND` | Left: `EN` · Right: `OUT`, `NC` | `VERIFIED` |
| `TPS259520DSGR` | 7 | `IN` | `GND` | Left: `EN_UVLO`, `OVP` · Right: `OUT`, `ILM`, `FLT` | `VERIFIED` |
| `TPS2553DBVR-1` | 6 | `IN` | `GND` | Left: `EN` · Right: `OUT`, `ILIM`, `FAULT` | `VERIFIED` |
| `ICM-42688-P` | 10 (func) | `VDD`, `VDDIO` | `GND`, `RESV_GND` | Left: `AP_CS`, `AP_SCLK`, `AP_SDI` · Right: `AP_SDO` (`tri_state`), `INT1`, `INT2` | `VERIFIED` |
| `BMP390` | 10 | `VDD`, `VDDIO` | `VSS`, `GND1/2` | Left: `CSB_I2C`, `SDO_ADDR` · Right: `SCK`, `SDA`, `INT` | `VERIFIED` |
| `W25Q256JVEIQ` | 9 | `VCC` | `GND`, `EP_GND` | Left: `CS`, `CLK`, `DI_IO0` · Right: `DO_IO1`, `WP_IO2`, `HOLD_IO3` | `VERIFIED` |
| `AT7456E` | 21 (func) | `AVDD`, `DVDD`, `PVDD` | `AGND`, `DGND`, `PGND`, `EP_GND` | Left: SPI2, `VIN`, `XIN/OUT`, `RESET` · Right: `VOUT`, `LOS`, `VSYNC`, `HSYNC`, `SAG` | `UNVERIFIED` (verify full 28-pin package drawing in Phase 4) |
| `MCP2562FD-E/SN` | 8 | `VDD_5V`, `VIO_3V3` | `VSS` | Left: `TXD`, `RXD`, `STBY` · Right: `CANH`, `CANL` | `VERIFIED` |
| `CONN_*` (18 types) | 1–8 | — | — | Right-side pins labeled with exact signal + voltage + pitch in subtitle | `VERIFIED` |

---

## 2. MPN-to-Footprint Audit Table

| Ref | MPN | Package | KiCad Footprint Assigned | Status |
|---|---|---|---|---|
| `U5` | `STM32H743VIT6` | `LQFP-100` (`14×14 mm`, `0.5 mm`) | `Package_QFP:LQFP-100_14x14mm_P0.5mm` | `VERIFIED` |
| `U1` | `LM76003RNPR` | `WQFN-30` (`6×4 mm`, `0.5 mm`) | `Package_DFN_QFN:TI_WQFN-30_6x4mm_P0.5mm` | `PROPOSED` (verify custom pad in Phase 4) |
| `U2` | `LM5176RHFR` | `VQFN-28` (`5×4 mm`, `0.5 mm`) | `Package_DFN_QFN:TI_VQFN-28_5x4mm_P0.5mm` | `PROPOSED` (verify custom pad in Phase 4) |
| `Q4–Q7` | `CSD18543Q3AT` | `8-VSONP` (`3.0×3.3 mm`) | `Package_DFN_QFN:TI_VSONP-8_3x3.3mm` | `PROPOSED` (verify vs TI POD) |
| `L1, L2` | `XAL5030-472MEC` | `5.68×5.48×3.1 mm` | `Inductor_SMD:L_Coilcraft_XAL5030` | `VERIFIED` |
| `U3` | `TLV62569DBVR` | `SOT-23-5` | `Package_TO_SOT_SMD:SOT-23-5` | `VERIFIED` |
| `U14, U15` | `LP5907MFX-3.3/NOPB` | `SOT-23-5` | `Package_TO_SOT_SMD:SOT-23-5` | `VERIFIED` |
| `U16` | `TPS259520DSGR` | `WSON-12` (`2×2 mm`) | `Package_SON:WSON-12_2x2mm_P0.45mm` | `PROPOSED` (verify DSG-12 pad) |
| `U17` | `TPS2553DBVR-1` | `SOT-23-6` | `Package_TO_SOT_SMD:SOT-23-6` | `VERIFIED` |
| `U7, U8` | `ICM-42688-P` | `LGA-14` (`2.5×3.0 mm`) | `Sensor_Motion:TDK_LGA-14_2.5x3.0mm_P0.5mm` | `VERIFIED` |
| `U9` | `BMP390` | `LGA-10` (`2.0×2.0 mm`) | `Package_LGA:Bosch_LGA-10_2x2mm_P0.5mm` | `VERIFIED` |
| `U13` | `W25Q256JVEIQ` | `WSON-8` (`8×6 mm`) | `Package_SON:Winbond_WSON-8-1EP_8x6mm_P1.27mm_EP3.4x4.3mm` | `VERIFIED` |
| `U11` | `AT7456E` | `HTSSOP-28-EP` | `Package_SO:HTSSOP-28-1EP_4.4x9.7mm_P0.65mm_EP2.85x5.4mm` | `UNVERIFIED` |
| `U12` | `MCP2562FD-E/SN` | `SOIC-8` (`3.9×4.9 mm`) | `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm` | `VERIFIED` |
| `U6` | `USBLC6-2SC6` | `SOT-23-6` | `Package_TO_SOT_SMD:SOT-23-6` | `VERIFIED` |
| `D1` | `SMBJ30A` | `SMB (DO-214AA)` | `Diode_SMD:D_SMB` | `VERIFIED` |
| `D5` | `PESD2CAN,215` | `SOT-23` | `Package_TO_SOT_SMD:SOT-23` | `VERIFIED` |
| `J2` | `USB4105-GF-A` | `USB-C 16P` | `Connector_USB:USB_C_Receptacle_GCT_USB4105` | `VERIFIED` |
| `J5, J7, J8, J10, J12` | `SM0xB-SRSS-TB` | `JST-SH 1.0 mm` | `Connector_JST:JST_SH_SM0xB-SRSS-TB_1x0x-1MP_P1.00mm_Horizontal` | `VERIFIED` |
| `J11, J16` | `SM0xB-GHS-TB` | `JST-GH 1.25 mm` | `Connector_JST:JST_GH_SM0xB-GHS-TB_1x0x-1MP_P1.25mm_Horizontal` | `VERIFIED` |
