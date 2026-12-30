# DRONE_FC Rev 6.0 — Three-Firmware Compatibility Matrix

> **Targets:** **Betaflight** (Primary implementation) | **INAV** (Secondary) | **ArduPilot** (Secondary)  
> **Rule:** Never remove a hardware resource required by INAV or ArduPilot solely for Betaflight convenience.

---

## 1. Subsystem Compatibility Matrix

| Subsystem / Hardware | Betaflight (4.5+) | INAV (7.x/8.x+) | ArduPilot (Copter 4.5+ / Plane) | Verification Status & Notes |
|---|---|---|---|---|
| **MCU: `STM32H743VIT6`** (`480 MHz`, 2 MB Flash) | **Full** (standard H7 target) | **Full** (standard H7 target) | **Full** (ChibiOS H743 target, 2 MB Flash) | **`VERIFIED`** — Active on [LionCircuits](https://www.lioncircuits.com/parts/STM32H743VIT6) |
| **IMU #1: `ICM-42688-P` (`SPI1`)** | **Full** (reference gyro) | **Full** | **Full** (`INS_GYRO` primary) | **`VERIFIED`** — dedicated bus, `EXTI` int, dedicated `LP5907` LDO |
| **IMU #2: `ICM-42688-P` (`SPI4`)** | **Full** (dual-gyro fusion / failover) | **Full** (redundant gyro) | **Full** (dual-EKF / redundant INS) | **`VERIFIED`** — dedicated bus (fixes Rev 5 `SPI3` conflict!) |
| **Barometer: `BMP390` (`I2C2`, `0x76`)** | **Full** (uses **`BMP388` driver** — [Betaflight Supported Sensors](https://betaflight.com/docs/wiki/guides/current/Supported-Sensors)) | **Full** (verify `BMP390` chip ID in target build) | **Full** (uses `BMP388` driver, added ~2022) | **`VERIFIED`** — pin-compatible with `BMP388` LGA-10 |
| **Ext. Magnetometer (`I2C1` on `J11`)** | **Full** (QMC5883L / HMC5883L / IST8310) | **Full** | **Full** (recommended external mast) | **`VERIFIED`** — onboard `BMM150` removed cleanly |
| **Blackbox: `W25Q256JVEIQ` (32 MB, `SPI3`)** | **Full** (`USE_FLASH_W25Q128FV` / 4-byte addr — *verify exact JEDEC ID `0xEF4019`*) | **Verify** 4-byte addr driver | **Full / Verify** (`AP_Filesystem` / DataFlash over SPI) | **`UNVERIFIED`** — confirm 4-byte addressing in exact target release before fab; `W25Q128JVSIQ` (16 MB) is zero-risk fallback |
| **Analog OSD: `AT7456E` (`SPI2`)** | **Full** (`MAX7456` driver) | **Full** | **Full** (`OSD_TYPE = 1`) | **`VERIFIED`** — dedicated `SPI2` + `27 MHz` XTAL |
| **Digital VTX: `DJI O3/O4/O4 Pro` (`UART1`)** | **Full** (MSP DisplayPort) | **Full** (MSP DisplayPort) | **Full** (MSP / DisplayPort) | **`VERIFIED`** — regulated **`+9V`** safely covers O3, O4, O4 Pro, Vista |
| **CAN: `TJA1051T/3/1J` (`FDCAN1`)** | Limited / unused | Limited | **Full** (DroneCAN GPS/Airspeed/ESC) | **`VERIFIED`** — kept specifically for ArduPilot compatibility! |
| **Motors `M1–M8` (`TIM3`, `TIM5`, `TIM4`)** | **Full** (DShot300/600, BiDir DShot) | **Full** (8 motors/servos) | **Full** (8 PWM / DShot outputs) | **`VERIFIED`** — DMA stream conflict check required in Phase 3 |
| **USB-C (`OTG_FS`, 12 Mbps)** | **Full** (DFU + VCP) | **Full** | **Full** (MAVLink console + DFU) | **`VERIFIED`** — Full-Speed only (no HS PHY!) |
| **VTX PIT Switch (`PE10`, `Q2`/`Q3`)** | **Full** (`PINIO` mode) | **Full** (`PINIO`) | **Full** (`RELAY` / `GPIO`) | **`VERIFIED`** — `100 kΩ` pull-down keeps VTX OFF at boot |
| **Battery V & I Monitoring (`ADC1`)** | **Full** | **Full** | **Full** (`BATT_MONITOR = 4`) | **`VERIFIED`** — external ESC current sensor input on `J5` |

---

## 2. Firmware Target Creation Requirements (Phase 8)
- **Betaflight (`CONFIG` file):** Define `DRONE_FC_H743`, assign `SPI1` (`GYRO_1`), `SPI4` (`GYRO_2`), `SPI2` (`MAX7456`), `SPI3` (`FLASH`), `TIM3/TIM5/TIM4` (`MOTOR 1–8`), `I2C1` (ext mag), `I2C2` (`BARO`), `PINIO 1` (`PE10`).
- **INAV (`target.h` / `target.c`):** Map matching SPI/UART/I2C/Timer definitions + enable `USE_BARO_BMP388` and `USE_FLASH_W25Q128FV` (verify 32 MB addressing!).
- **ArduPilot (`hwdef.dat`):** Define `STM32H743xx`, `CAN1` (`PD0`/`PD1`), `IMU1`/`IMU2` dual-INS, `BARO BMP388`, `OSD`, `UART` DMA assignments, `RCIN` (`UART6`), `GPS` (`UART2`), `VTX/MSP` (`UART1`), `TELEM` (`UART3`), `ESC_TLM` (`UART4`).

---

## 3. Known Limitations & Mitigations
1. **`W25Q256JVEIQ` 4-byte addressing:** Must be bench-tested across **Betaflight**, **INAV**, and **ArduPilot** during Phase 8 bring-up. If any target fails on 32 MB, fallback is `W25Q128JVSIQ` (16 MB).
2. **`SDMMC` removed:** ArduPilot Lua scripts / large mission logs normally placed on microSD are unavailable — flash logging covers flight blackbox. (Documented trade-off approved in Phase 1.)
3. **USB is Full-Speed (12 Mbps):** No external ULPI HS PHY — ample for configurator, DFU, MAVLink, and blackbox download (16–32 MB downloads in ~15–35 s).
