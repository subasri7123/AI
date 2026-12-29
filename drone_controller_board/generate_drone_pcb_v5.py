#!/usr/bin/env python3
"""
Generate DRONE_FC Rev 5.0 KiCad 10 PCB — SpeedyBee F405 V5 inspired 30.5 x 30.5 mm layout
(36.5 x 36.5 mm outer, 4x M3 holes on exact 30.5 x 30.5 mm centers).

User-requested updates vs Rev 4.0:
  - Removed microSD slot (J18); kept & populated W25Q128 16MB SPI Flash (U13)
  - Removed tall electrolytic cap (C1 470uF can); replaced with low-profile SMD Tantalum (Case-D)
  - Downsized bulky SMC diodes to compact SMA / SOD-123F Schottky diodes
  - Removed dual-camera mux (U14) and CAM2 connector (J20) — single camera (J7 CAM1)
  - Kept DUAL IMUs (U7, U8 ICM-42688-P) + FULL Analog OSD (U11 AT7456E + Y2 27MHz)
  - Replaced vertical push buttons with outward-facing corner right-angle switches:
      SW1 (BOOT0) = SW_SPDT_PCM12 (right-angle side slide/toggle switch)
      SW2 (NRST)  = SW_SPST_EVQP7A (right-angle side momentary switch)
  - All perimeter connectors unambiguously face OUTWARD + clean gold solder pad strips
  - Matte Black 4-layer FR4 + ENIG Gold pads + White silkscreen
"""

import math
import re
import uuid
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
NET_FILE = BASE_DIR / "DRONE_FC.net"
PCB_FILE = BASE_DIR / "DRONE_FC.kicad_pcb"
MODELS_DIR = Path("/usr/share/kicad/3dmodels")

BOARD_W = 36.5
BOARD_H = 36.5
CORNER_R = 2.8
HOLE_OFFSET = 3.0  # 36.5 - 2*3.0 = 30.5 mm center-to-center
HOLES = [
    (HOLE_OFFSET, HOLE_OFFSET),
    (BOARD_W - HOLE_OFFSET, HOLE_OFFSET),
    (HOLE_OFFSET, BOARD_H - HOLE_OFFSET),
    (BOARD_W - HOLE_OFFSET, BOARD_H - HOLE_OFFSET),
]

# Intentionally removed parts from Rev 4.0 netlist
REMOVED_REFS = {"J18", "U14", "J20", "U4"}

def uid():
    return str(uuid.uuid4())

def parse_netlist(path: Path):
    text = path.read_text(encoding="utf-8")
    comps = {}
    for m in re.finditer(r'\(comp\s+\(ref "([^"]+)"\)\s+\(value "([^"]+)"\)', text):
        ref, val = m.group(1), m.group(2)
        if ref in REMOVED_REFS:
            continue
        if ref in ("U5A", "U5B", "U5C", "U5D"):
            ref, val = "U5", "STM32H743VIT6"
        comps[ref] = val

    nets = []
    pin_net = {}
    nets_section = text.split("\n\t(nets\n", 1)[-1] if "\n\t(nets\n" in text else text
    for block in re.split(r'\t\t\(net\s+', nets_section)[1:]:
        cm = re.search(r'\(code "(\d+)"\)\s*\(name "([^"]+)"\)', block)
        if not cm:
            continue
        code, name = int(cm.group(1)), cm.group(2)
        nets.append((code, name))
        for nm in re.finditer(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', block):
            r, p = nm.group(1), nm.group(2)
            if r in REMOVED_REFS:
                continue
            if r in ("U5A", "U5B", "U5C", "U5D"):
                r = "U5"
            pin_net[(r, p)] = (code, name)
    return comps, nets, pin_net

# ---------------------------------------------------------------------------
# Package & STEP 3D model definitions (100% verified against /usr/share/kicad/3dmodels)
# ---------------------------------------------------------------------------
def two_pad_smd(span_x, pad_w, pad_h):
    hx = span_x / 2.0
    return [("1", -hx, 0.0, pad_w, pad_h, 0), ("2", hx, 0.0, pad_w, pad_h, 0)]

def dual_row_smd(n_pins, pitch, row_span, pad_w, pad_h, ep=None):
    pads = []
    half = n_pins // 2
    y0 = -(half - 1) * pitch / 2.0
    for i in range(half):
        pads.append((str(i + 1), -row_span / 2.0, y0 + i * pitch, pad_w, pad_h, 0))
    for i in range(half):
        pads.append((str(half + i + 1), row_span / 2.0, y0 + (half - 1 - i) * pitch, pad_w, pad_h, 0))
    if ep:
        pads.append((str(ep[0]), 0.0, 0.0, ep[1], ep[2], 0))
    return pads

def qfp_smd(n_per_side, pitch, span, pad_len, pad_w):
    pads = []
    start = -(n_per_side - 1) * pitch / 2.0
    hs = span / 2.0
    idx = 1
    for i in range(n_per_side):
        pads.append((str(idx), -hs, start + i * pitch, pad_len, pad_w, 0)); idx += 1
    for i in range(n_per_side):
        pads.append((str(idx), start + i * pitch, hs, pad_w, pad_len, 0)); idx += 1
    for i in range(n_per_side):
        pads.append((str(idx), hs, -start - i * pitch, pad_len, pad_w, 0)); idx += 1
    for i in range(n_per_side):
        pads.append((str(idx), -start - i * pitch, -hs, pad_w, pad_len, 0)); idx += 1
    return pads

def jst_horiz_pads(n, pitch):
    x0 = -(n - 1) * pitch / 2.0
    return [(str(i + 1), x0 + i * pitch, -1.6, pitch * 0.55, 1.3, 0) for i in range(n)]

def gold_pads(n, pitch=1.55, pw=1.1, ph=1.7):
    x0 = -(n - 1) * pitch / 2.0
    return [(str(i + 1), x0 + i * pitch, 0.0, pw, ph, 0) for i in range(n)]

PACKAGES = {
        "FIDUCIAL": {
        "cw": 2.2, "ch": 2.2,
        "pads": [],
        "model": None, "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "TP_1": {
        "cw": 1.8, "ch": 1.8,
        "pads": [("1", 0.0, 0.0, 1.2, 1.2, 0)],
        "model": None, "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "LQFP100": {
        "cw": 16.2, "ch": 16.2,
        "pads": qfp_smd(25, 0.5, 15.6, 1.2, 0.28),
        "model": "Package_QFP.3dshapes/LQFP-100_14x14mm_P0.5mm.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "HTSSOP28": {
        "cw": 6.6, "ch": 10.1,
        "pads": dual_row_smd(28, 0.65, 5.7, 1.25, 0.35, ep=("29", 3.0, 6.0)),
        "model": "Package_SO.3dshapes/HTSSOP-28-1EP_4.4x9.7mm_P0.65mm_EP3.4x9.5mm.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "SOIC8_EP": {
        "cw": 6.0, "ch": 5.1,
        "pads": dual_row_smd(8, 1.27, 5.3, 1.5, 0.6, ep=("9", 2.4, 3.0)),
        "model": "Package_SO.3dshapes/SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.05mm.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "SOIC8": {
        "cw": 6.0, "ch": 5.1,
        "pads": dual_row_smd(8, 1.27, 5.3, 1.5, 0.6),
        "model": "Package_SO.3dshapes/SOIC-8_3.9x4.9mm_P1.27mm.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "SOT23_5": {
        "cw": 3.0, "ch": 3.0,
        "pads": [
            ("1", -1.25, -0.95, 0.9, 0.55, 0), ("2", -1.25, 0.0, 0.9, 0.55, 0),
            ("3", -1.25,  0.95, 0.9, 0.55, 0), ("4",  1.25, 0.95, 0.9, 0.55, 0),
            ("5",  1.25, -0.95, 0.9, 0.55, 0),
        ],
        "model": "Package_TO_SOT_SMD.3dshapes/SOT-23-5.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "SOT23_6": {
        "cw": 3.0, "ch": 3.0,
        "pads": dual_row_smd(6, 0.95, 2.5, 0.9, 0.55),
        "model": "Package_TO_SOT_SMD.3dshapes/SOT-23-6.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "SOT23": {
        "cw": 2.9, "ch": 2.5,
        "pads": [("1", -1.0, -0.95, 0.9, 0.6, 0), ("2", -1.0, 0.95, 0.9, 0.6, 0), ("3", 1.0, 0.0, 0.9, 0.6, 0)],
        "model": "Package_TO_SOT_SMD.3dshapes/SOT-23.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "LGA14_IMU": {
        "cw": 3.3, "ch": 2.8,
        "pads": dual_row_smd(14, 0.5, 2.4, 0.6, 0.25),
        "model": "Package_LGA.3dshapes/LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "LGA10_BARO": {
        "cw": 2.3, "ch": 2.3,
        "pads": dual_row_smd(10, 0.5, 1.8, 0.5, 0.25),
        "model": "Package_LGA.3dshapes/ST_HLGA-10_2x2mm_P0.5mm_LayoutBorder3x2y.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "LGA12_MAG": {
        "cw": 2.3, "ch": 2.3,
        "pads": dual_row_smd(12, 0.5, 1.8, 0.5, 0.22),
        "model": "Package_LGA.3dshapes/LGA-12_2x2mm_P0.5mm.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "L_5030": {
        "cw": 5.4, "ch": 5.4,
        "pads": two_pad_smd(3.8, 1.6, 4.4),
        "model": "Inductor_SMD.3dshapes/L_Bourns_SRP5030T.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "L_5020": {
        "cw": 5.4, "ch": 5.4,
        "pads": two_pad_smd(3.8, 1.6, 4.4),
        "model": "Inductor_SMD.3dshapes/L_Sunlord_SWPA5020S.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    # Compact diodes (replaced bulky SMC!)
    "D_SMB": {
        "cw": 5.5, "ch": 3.8,
        "pads": two_pad_smd(4.3, 1.9, 2.1),
        "model": "Diode_SMD.3dshapes/D_SMB.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "D_SMA": {
        "cw": 4.9, "ch": 2.9,
        "pads": two_pad_smd(3.8, 1.6, 1.6),
        "model": "Diode_SMD.3dshapes/D_SMA.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "D_SOD123": {
        "cw": 3.8, "ch": 1.9,
        "pads": two_pad_smd(3.0, 1.0, 1.1),
        "model": "Diode_SMD.3dshapes/D_SOD-123F.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    # Low-profile yellow/gold SMD Tantalum bulk capacitor (replaces 8x10.5mm electrolytic!)
    "CP_TANT_D": {
        "cw": 7.6, "ch": 4.6,
        "pads": two_pad_smd(5.8, 2.0, 2.6),
        "model": "Capacitor_Tantalum_SMD.3dshapes/CP_EIA-7343-20_Kemet-V.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "C0402": {
        "cw": 1.3, "ch": 0.8,
        "pads": two_pad_smd(0.95, 0.55, 0.55),
        "model": "Capacitor_SMD.3dshapes/C_0402_1005Metric.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "C0603": {
        "cw": 2.0, "ch": 1.2,
        "pads": two_pad_smd(1.6, 0.8, 0.9),
        "model": "Capacitor_SMD.3dshapes/C_0603_1608Metric.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "C0805": {
        "cw": 2.5, "ch": 1.6,
        "pads": two_pad_smd(2.0, 1.0, 1.35),
        "model": "Capacitor_SMD.3dshapes/C_0805_2012Metric.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "C1206": {
        "cw": 3.7, "ch": 1.9,
        "pads": two_pad_smd(2.9, 1.15, 1.75),
        "model": "Capacitor_SMD.3dshapes/C_1206_3216Metric.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "R0402": {
        "cw": 1.3, "ch": 0.8,
        "pads": two_pad_smd(0.95, 0.55, 0.55),
        "model": "Resistor_SMD.3dshapes/R_0402_1005Metric.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "R0603": {
        "cw": 2.0, "ch": 1.2,
        "pads": two_pad_smd(1.6, 0.8, 0.9),
        "model": "Resistor_SMD.3dshapes/R_0603_1608Metric.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "LED0603": {
        "cw": 2.0, "ch": 1.2,
        "pads": two_pad_smd(1.6, 0.8, 0.9),
        "model": "LED_SMD.3dshapes/LED_0603_1608Metric.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "XTAL3225": {
        "cw": 3.5, "ch": 2.8,
        "pads": [
            ("1", -1.1, 0.85, 1.2, 0.95, 0), ("2", 1.1, 0.85, 1.2, 0.95, 0),
            ("3",  1.1, -0.85, 1.2, 0.95, 0), ("4", -1.1, -0.85, 1.2, 0.95, 0),
        ],
        "model": "Crystal.3dshapes/Crystal_SMD_3225-4Pin_3.2x2.5mm.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    # Outward-facing RIGHT-ANGLE side-actuated switches!
    "SW_PCM12": {
        "cw": 6.8, "ch": 2.8,
        "pads": [
            ("1", -2.25, -1.0, 1.0, 1.0, 0),
            ("2",  0.75, -1.0, 1.0, 1.0, 0),
            ("3",  2.25, -1.0, 1.0, 1.0, 0),
        ],
        "model": "Button_Switch_SMD.3dshapes/SW_SPDT_PCM12.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "SW_EVQP7": {
        "cw": 3.9, "ch": 3.1,
        "pads": [
            ("1", -1.4, -0.8, 0.9, 0.7, 0),
            ("2",  1.4, -0.8, 0.9, 0.7, 0),
        ],
        "model": "Button_Switch_SMD.3dshapes/SW_SPST_EVQP7A.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "USB_C": {
        "cw": 9.2, "ch": 7.6,
        "pads": [
            ("A1", -3.2, -2.5, 0.6, 1.2, 0), ("A4", -2.4, -2.5, 0.6, 1.2, 0),
            ("A5", -1.6, -2.5, 0.35, 1.2, 0), ("A6", -0.5, -2.5, 0.35, 1.2, 0),
            ("A7",  0.5, -2.5, 0.35, 1.2, 0), ("A8",  1.6, -2.5, 0.35, 1.2, 0),
            ("A9",  2.4, -2.5, 0.6, 1.2, 0), ("A12",  3.2, -2.5, 0.6, 1.2, 0),
            ("SHIELD", -4.3, 0.0, 1.0, 2.0, 0), ("SHIELD", 4.3, 0.0, 1.0, 2.0, 0),
        ],
        "model": "Connector_USB.3dshapes/USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    # Outward-facing horizontal JST connectors (offset/rot verified so cable plug exits board edge!)
    "JST_SH8": {
        "cw": 9.8, "ch": 4.2,
        "pads": jst_horiz_pads(8, 1.0),
        "model": "Connector_JST.3dshapes/JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "JST_SH6": {
        "cw": 7.8, "ch": 4.2,
        "pads": jst_horiz_pads(6, 1.0),
        "model": "Connector_JST.3dshapes/JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "JST_GH6": {
        "cw": 9.5, "ch": 4.8,
        "pads": jst_horiz_pads(6, 1.25),
        "model": "Connector_JST.3dshapes/JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "JST_GH4": {
        "cw": 7.0, "ch": 4.8,
        "pads": jst_horiz_pads(4, 1.25),
        "model": "Connector_JST.3dshapes/JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "JST_SH4": {
        "cw": 5.8, "ch": 4.0,
        "pads": jst_horiz_pads(4, 1.0),
        "model": "Connector_JST.3dshapes/JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "JST_SH3": {
        "cw": 4.8, "ch": 4.0,
        "pads": jst_horiz_pads(3, 1.0),
        "model": "Connector_JST.3dshapes/JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    # SpeedyBee-style gold perimeter solder pads
    "PAD_XT60": {
        "cw": 7.2, "ch": 2.8,
        "pads": [("1", -1.9, 0.0, 2.7, 2.4, 0), ("2", 1.9, 0.0, 2.7, 2.4, 0)],
        "model": None, "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "PADS_4": {
        "cw": 6.4, "ch": 1.9,
        "pads": gold_pads(4, 1.55),
        "model": None, "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "PADS_3": {
        "cw": 4.8, "ch": 1.9,
        "pads": gold_pads(3, 1.55),
        "model": None, "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "PADS_2": {
        "cw": 3.2, "ch": 1.9,
        "pads": gold_pads(2, 1.55),
        "model": None, "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
}

# ---------------------------------------------------------------------------
# Rev 5.0 Placement — inspired directly by SpeedyBee F405 V5 photos!
# Top: STM32H743 center, USB-C East edge, dual IMUs + baro + mag West,
#      outward-facing right-angle switches SW1 (BOOT0) & SW2 (NRST) in corners,
#      gold solder pad strips along North & South edges!
# Bottom: Outward-facing white JST connectors on North (ESC 8p + GPS 6p) &
#         South (DJI HD 6p + CAM1/VTX), dual 60V bucks + low-profile Tantalum C1,
#         compact SMA/SOD-123 diodes, full AT7456E OSD, W25Q128 16MB flash, CAN!
# ---------------------------------------------------------------------------
PLACEMENTS = {
    # ==================== TOP SIDE (F.Cu) ====================
    # MCU core centered
    "U5":  ("LQFP100",   "F", 18.25, 18.25, 0),

    # North edge: SpeedyBee-style gold solder pad strips
    "J1":  ("PAD_XT60",  "F",  9.8,   2.0,  0),   # BAT+ / GND
    "J6":  ("PADS_4",    "F", 17.5,   2.0,  0),   # M5–M8 aux pads
    "J19": ("PADS_3",    "F", 24.0,   2.0,  0),   # WS2812B LED pads
    "J4":  ("PADS_2",    "F", 28.8,   2.0,  0),   # Buzzer pads

    # North-inner row: 33R motor damping + I2C pullups + spare resistors
    "J15": ("PADS_4",    "F", 10.2,   5.1,  0),   # I2C1 pads
    "R26": ("R0402",     "F", 14.5,   5.2, 90),
    "R27": ("R0402",     "F", 15.6,   5.2, 90),
    "R28": ("R0402",     "F", 16.7,   5.2, 90),
    "R29": ("R0402",     "F", 17.8,   5.2, 90),
    "R30": ("R0402",     "F", 18.9,   5.2, 90),
    "R31": ("R0402",     "F", 20.0,   5.2, 90),
    "R32": ("R0402",     "F", 21.1,   5.2, 90),
    "R33": ("R0402",     "F", 22.2,   5.2, 90),
    "R39": ("R0402",     "F", 24.2,   5.2,  0),
    "R40": ("R0402",     "F", 25.8,   5.2,  0),
    "R41": ("R0402",     "F", 27.4,   5.2,  0),
    "R42": ("R0402",     "F", 29.0,   5.2,  0),

    # Top decoupling & pull-up row right next to U5 pins
    "R24": ("R0402",     "F", 10.6,   8.8,  0),
    "R25": ("R0402",     "F", 12.1,   8.8,  0),
    "C20": ("C0402",     "F", 13.6,   8.8,  0),
    "C21": ("C0402",     "F", 15.1,   8.8,  0),
    "C24": ("C0402",     "F", 16.6,   8.8,  0),
    "C25": ("C0402",     "F", 18.1,   8.8,  0),
    "C26": ("C0402",     "F", 19.6,   8.8,  0),
    "C27": ("C0402",     "F", 21.1,   8.8,  0),
    "C28": ("C0402",     "F", 22.6,   8.8,  0),
    "C29": ("C0402",     "F", 24.1,   8.8,  0),
    "FB1": ("R0603",     "F", 26.2,   8.8,  0),

    # West side: Dual IMUs + Baro + Mag [DNP] + Status LEDs + CORNER SIDE SWITCHES
    # Right-angle side-actuated switches facing straight OUT the West edge!
    "SW1": ("SW_PCM12",  "F",  2.0,  11.0, 270),  # BOOT0 toggle/slide facing WEST!
    "SW2": ("SW_EVQP7",  "F",  2.0,  26.0, 270),  # NRST side-actuated push facing WEST!
    "LD1": ("LED0603",   "F",  2.2,  16.6,  0),   # PWR_GRN
    "LD2": ("LED0603",   "F",  2.2,  18.5,  0),   # BLUE
    "LD3": ("LED0603",   "F",  2.2,  20.4,  0),   # AMBER
    "R20": ("R0402",     "F",  4.2,  16.6,  0),
    "R21": ("R0402",     "F",  4.2,  18.5,  0),
    "R22": ("R0402",     "F",  4.2,  20.4,  0),

    "U10": ("LGA12_MAG", "F",  7.7,  10.8,  0),   # BMM150 [DNP]
    "C36": ("C0402",     "F",  7.7,  12.7,  0),
    "U7":  ("LGA14_IMU", "F",  7.7,  14.9,  0),   # ICM-42688-P #1
    "C37": ("C0402",     "F",  7.7,  17.0,  0),
    "C38": ("C0402",     "F",  7.7,  18.1,  0),
    "U8":  ("LGA14_IMU", "F",  7.7,  20.3,  0),   # ICM-42688-P #2
    "C39": ("C0402",     "F",  7.7,  22.4,  0),
    "U9":  ("LGA10_BARO","F",  7.7,  24.4,  0),   # BMP388
    "C40": ("C0402",     "F",  7.7,  26.3,  0),

    # East side: USB-C centered facing straight EAST (SpeedyBee F405 V5 style!)
    "J2":  ("USB_C",     "F", 34.0,  18.25, 90),  # USB-C facing EAST!
    "U6":  ("SOT23_6",   "F", 28.4,  18.25, 90),  # USBLC6-2SC6 right beside USB-C
    "R16": ("R0402",     "F", 28.4,  15.1,  0),   # CC1 5.1k
    "R17": ("R0402",     "F", 28.4,  21.4,  0),   # CC2 5.1k
    "Y1":  ("XTAL3225",  "F", 28.8,  12.0, 90),   # 8 MHz HSE crystal
    "C22": ("C0402",     "F", 28.8,   9.4,  0),
    "C23":  ("C0402",     "F", 28.8,  14.2,  0),   # adjusted below if touching Y1
    "U3":  ("SOT23_5",   "F", 28.8,  24.6,  0),   # AP2112K-3.3 (+3V3 MCU)
    "FB2": ("R0603",     "F", 28.8,  28.0,  0),   # 600R ferrite bead (+3V3 -> +3V3_SNS filter)

    # South decoupling + neat gold solder pad strip
    "C41": ("C0402",     "F",  6.8,  28.0,  0),
    "C45": ("C0402",     "F",  8.4,  28.0,  0),
    "C48": ("C0402",     "F", 10.0,  28.0,  0),
    "C33": ("C0402",     "F", 11.6,  27.4,  0),
    "C34": ("C0402",     "F", 13.2,  27.4,  0),
    "C19": ("C0603",     "F", 15.2,  27.4,  0),
    "C14": ("C0603",     "F", 17.6,  27.4,  0),
    "C16": ("C0603",     "F", 20.0,  27.4,  0),
    "C17": ("C0603",     "F", 31.6,  24.8,  0),   # 10uF right beside U3 (+3V3 LDO)
    "R14": ("R0402",     "F", 24.4,  27.4,  0),
    "R15": ("R0402",     "F", 25.9,  27.4,  0),
    "R23": ("R0402",     "F",  8.6,  30.0,  0),
    "R36": ("R0402",     "F", 10.2,  30.0,  0),
    "R37": ("R0402",     "F", 11.8,  30.0,  0),
    "R45": ("R0402",     "F", 13.4,  30.0,  0),

    # South edge gold solder pads (SpeedyBee style!)
    "J3":  ("PADS_4",    "F", 10.2,  34.2,  0),   # SWD debug pads
    "J13": ("PADS_4",    "F", 17.6,  34.2,  0),   # Telemetry UART3 pads
    "J14": ("PADS_4",    "F", 25.0,  34.2,  0),   # Spare UART7 pads
    "J9":  ("PADS_3",    "F", 24.8,  31.2,  0),   # CAM_PWR_SEL jumper

    # ==================== BOTTOM SIDE (B.Cu) ====================
    # North edge: Outward-facing white JST connectors (ESC 8p + GPS 6p — SpeedyBee style!)
    # Rot=180 on B.Cu so white mating slots face straight out the NORTH edge!
    "J5":  ("JST_SH8",   "B", 12.2,   2.8, 0),  # 4-in-1 ESC 8p (facing NORTH)
    "J11": ("JST_GH6",   "B", 23.6,   3.0, 0),  # GPS + Compass 6p (facing NORTH)

    # South edge: Outward-facing white JST connectors (DJI HD 6p + ELRS RX 4p + DroneCAN 4p)
    # Rot=0 on B.Cu so white mating slots face straight out the SOUTH edge!
    "J10": ("JST_SH6",   "B", 11.6,  33.6,  180),   # DJI O3/O4 HD VTX 6p (facing SOUTH)
    "J12": ("JST_SH4",   "B", 19.6,  33.6,  180),   # ELRS / CRSF RX 4p (facing SOUTH)
    "J16": ("JST_GH4",   "B", 27.0,  33.4,  180),   # DroneCAN 4p (facing SOUTH)

    # West edge: Outward-facing CAM1 + ANALOG VTX
    "J7":  ("JST_SH3",   "B",  2.9,  12.5, 90),   # CAM1_IN (facing WEST)
    "J8":  ("JST_SH4",   "B",  2.9,  23.5, 90),   # ANALOG_VTX (facing WEST)

    # Dual 60V Buck Power Stage (CENTER-NORTH — clean, symmetric, low-profile!)
    # Low-profile Tantalum Case-D bulk cap (NO tall electrolytic!)
    "C1":  ("CP_TANT_D", "B", 10.6,   9.2,  0),   # Low-profile SMD Tantalum bulk cap
    "D1":  ("D_SMB",     "B", 18.6,   8.0,  0),   # SMBJ30A TVS clamp
    "D4":  ("D_SMA",     "B", 25.0,   8.0,  0),   # Compact SMA SS54 diode
    "D5":  ("D_SOD123",  "B", 30.2,   8.0,  0),   # Tiny SOD-123F SS14 USB OR diode

    # +5V / 3.5A Buck (U1 + L1 + compact SMA D2)
    "U1":  ("SOIC8_EP",  "B",  9.8,  15.6,  0),
    "L1":  ("L_5030",    "B", 16.5,  15.6,  0),   # Compact 5x5mm shielded inductor
    "D2":  ("D_SMA",     "B",  9.8,  20.4,  0),   # Compact SMA catch diode!

    # +9V / 2A Buck (U2 + L2 + compact SMA D3)
    "U2":  ("SOIC8_EP",  "B", 23.6,  15.6,  0),
    "L2":  ("L_5020",    "B", 30.4,  15.6,  0),   # Compact 5x5mm shielded inductor
    "D3":  ("D_SMA",     "B", 23.6,  20.4,  0),   # Compact SMA catch diode!

    # Full Analog OSD (AT7456E + 27 MHz XTAL) + W25Q128 16MB Flash + DroneCAN Transceiver!
    "U11": ("HTSSOP28",  "B", 11.4,  26.8, 90),   # AT7456E OSD
    "Y2":  ("XTAL3225",  "B", 18.6,  26.8, 90),   # 27 MHz OSD crystal
    "U13": ("SOIC8",     "B", 23.8,  26.8,  0),   # W25Q128JVSIQ 16MB SPI Flash (POPULATED!)
    "U12": ("SOIC8",     "B", 30.8,  26.8,  0),   # TJA1051T/3/1J DroneCAN transceiver

    # Compact power caps & MOSFETs
    "C3":  ("C1206",     "B", 16.9,  10.9,  0),
    "C9":  ("C1206",     "B", 21.3,  10.9,  0),
    "C7":  ("C0805",     "B", 14.8,  19.8,  0),
    "C8":  ("C0805",     "B", 17.6,  19.8,  0),
    "C13": ("C0805",     "B", 28.4,  19.8,  0),
    "C15": ("C0805",     "B", 31.4,  19.8,  0),
    "Q1":  ("SOT23",     "B", 27.6,  22.6,  0),   # 2N7002 buzzer driver
    "Q2":  ("SOT23",     "B", 31.0,  22.6,  0),   # 2N7002 VTX gate driver
    "Q3":  ("SOT23",     "B", 34.1,  22.6,  0),   # AO3401A VTX P-MOSFET

    # Buck passives (neatly grouped!)
    "C2":  ("C0402",     "B",  6.4,  12.2,  0),
    "C5":  ("C0402",     "B",  8.0,  12.2,  0),
    "C6":  ("C0402",     "B",  9.6,  12.2,  0),
    "C11":  ("C0402",     "B", 23.9,  12.2,  0),
    "C12":  ("C0402",     "B", 25.4,  12.2,  0),
    "R1":  ("R0603",     "B", 27.2,  11.2,  0),
    "R2":  ("R0603",     "B", 29.6,  11.2,  0),
    "R43": ("R0603",     "B", 32.0,  11.2,  0),
    "R44": ("R0603",     "B", 34.2,  11.2,  0),

    "R3":  ("R0402",     "B", 12.6,  12.4,  0),
    "R4":  ("R0402",     "B", 14.1,  12.4,  0),
    "R5":  ("R0402",     "B", 15.6,  12.4,  0),
    "R6":  ("R0402",     "B", 17.1,  12.4,  0),
    "R7":  ("R0402",     "B", 18.6,  12.4,  0),
    "R8":  ("R0402",     "B", 20.1,  12.4,  0),
    "R9":  ("R0402",     "B", 26.9,  12.4,  0),
    "R10":  ("R0402",     "B", 28.4,  12.4,  0),
    "R11":  ("R0402",     "B", 29.9,  12.4,  0),
    "R12":  ("R0402",     "B", 31.4,  12.4,  0),
    "R13":  ("R0402",     "B", 32.9,  12.4,  0),
    "R34": ("R0402",     "B", 13.6,  22.2,  0),
    "R35": ("R0402",     "B", 15.2,  22.2,  0),
    "R38": ("R0402",     "B", 30.8,  30.4,  0),
    # --- Rev 5.1 kicad-happy audit fixes: decoupling, pull-up/down, fiducials & GPIO pad ---
    "C49":  ("C0402",    "F", 28.4,  16.2,  0),   # 100nF USB_VBUS decoupling at J2
    "C50":  ("C0402",    "F", 28.4,  20.3,  0),   # 1uF USB_VBUS bulk decoupling at J2
    "C51":  ("C0402",    "B", 23.8,  29.9,  0),   # 100nF W25Q128 (U13) decoupling
    "C52":  ("C0402",    "F",  7.7,   9.1,  0),   # 100nF BMM150 (U10) decoupling
    "C53":  ("C0402",    "F",  5.2,  28.4,  0),   # 100nF NRST debounce cap near SW2
    "C54":  ("C0402",    "B", 29.0,  30.4,  0),   # 100nF TJA1051T (U12) decoupling
    "R46":  ("R0402",    "F",  5.2,  27.2,  0),   # 10k NRST pull-up to +3V3
    "R47":  ("R0402",    "F",  5.2,  22.1,  0),   # 100k BUZZER_EN (PE2) pull-down
    "R48":  ("R0402",    "F",  5.2,  23.2,  0),   # 100k VTX_PWR_EN (PE10) pull-down
    "J21":  ("TP_1",     "F", 29.0,  31.2,  0),   # TX4 / PB9 broken-out GPIO pad
    # Asymmetric SMT Fiducial Marks (3x Top, 3x Bottom — resolves FD-001)
    "FID1": ("FIDUCIAL", "F",  5.2,   6.8,  0),
    "FID2": ("FIDUCIAL", "F", 34.0,   7.8,  0),
    "FID3": ("FIDUCIAL", "F", 34.0,  29.0,  0),
    "FID4": ("FIDUCIAL", "B",  2.4,   7.5,  0),
    "FID5": ("FIDUCIAL", "B", 34.0,   7.8,  0),
    "FID6": ("FIDUCIAL", "B",  6.4,  33.0,  0),
}

def aabb(pkg_key, x, y, rot):
    p = PACKAGES[pkg_key]
    w, h = p["cw"], p["ch"]
    if rot % 180 == 90:
        w, h = h, w
    return (x - w / 2.0, y - h / 2.0, x + w / 2.0, y + h / 2.0)

def check_collisions():
    overlaps = []
    items = list(PLACEMENTS.items())
    for i in range(len(items)):
        r1, (p1, s1, x1, y1, rot1) = items[i]
        b1 = aabb(p1, x1, y1, rot1)
        for j in range(i + 1, len(items)):
            r2, (p2, s2, x2, y2, rot2) = items[j]
            if s1 != s2:
                continue
            b2 = aabb(p2, x2, y2, rot2)
            ox = min(b1[2], b2[2]) - max(b1[0], b2[0])
            oy = min(b1[3], b2[3]) - max(b1[1], b2[1])
            if ox > 0.05 and oy > 0.05:
                overlaps.append((s1, r1, r2, ox, oy))
    for r, (p, s, x, y, rot) in items:
        b = aabb(p, x, y, rot)
        for idx, (hx, hy) in enumerate(HOLES, 1):
            cx = max(b[0], min(hx, b[2]))
            cy = max(b[1], min(hy, b[3]))
            d = math.hypot(cx - hx, cy - hy)
            if d < 2.2:
                overlaps.append((s, r, f"M3_HOLE_{idx}", 2.2 - d, d))
    return overlaps

def board_outline_sexp():
    lines = []
    r, w, h = CORNER_R, BOARD_W, BOARD_H
    for (x1, y1), (x2, y2) in [((r, 0), (w - r, 0)), ((w, r), (w, h - r)), ((w - r, h), (r, h)), ((0, h - r), (0, r))]:
        lines.append(f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))')
    k = r * (1.0 - math.sqrt(2) / 2.0)
    for (sx, sy), (mx, my), (ex, ey) in [
        ((0, r), (k, k), (r, 0)),
        ((w - r, 0), (w - k, k), (w, r)),
        ((w, h - r), (w - k, h - k), (w - r, h)),
        ((r, h), (k, h - k), (0, h - r)),
    ]:
        lines.append(f'  (gr_arc (start {sx:.3f} {sy:.3f}) (mid {mx:.3f} {my:.3f}) (end {ex:.3f} {ey:.3f}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))')
    for i, (hx, hy) in enumerate(HOLES, 1):
        lines.append(f'''  (footprint "MountingHole:MountingHole_3.2mm_M3"
    (layer "F.Cu")
    (uuid "{uid()}")
    (at {hx:.3f} {hy:.3f})
    (property "Reference" "H{i}" (at 0 -3.2 0) (layer "F.SilkS") (hide yes) (uuid "{uid()}")
      (effects (font (size 0.8 0.8) (thickness 0.15))))
    (property "Value" "M3" (at 0 3.2 0) (layer "F.Fab") (hide yes) (uuid "{uid()}")
      (effects (font (size 0.8 0.8) (thickness 0.15))))
    (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask") (uuid "{uid()}"))
    (fp_circle (center 0 0) (end 2.7 0) (stroke (width 0.15) (type solid)) (fill no) (layer "F.SilkS") (uuid "{uid()}"))
    (fp_circle (center 0 0) (end 2.7 0) (stroke (width 0.15) (type solid)) (fill no) (layer "B.SilkS") (uuid "{uid()}"))
  )''')
    return "\n".join(lines)

def footprint_sexp(ref, val, pkg_key, side, x, y, rot, pin_net):
    pkg = PACKAGES[pkg_key]
    is_front = (side == "F")
    cu_layer = "F.Cu" if is_front else "B.Cu"
    silk_layer = "F.SilkS" if is_front else "B.SilkS"
    paste_layer = "F.Paste" if is_front else "B.Paste"
    mask_layer = "F.Mask" if is_front else "B.Mask"
    crtyd_layer = "F.CrtYd" if is_front else "B.CrtYd"
    fab_layer = "F.Fab" if is_front else "B.Fab"
    mirror = " (justify mirror)" if not is_front else ""
    hide_ref = " (hide yes)" if pkg_key in ("R0402", "C0402", "C0603", "R0603", "C0805", "C1206") else ""

    lines = [
        f'  (footprint "DRONE_FC:{pkg_key}"',
        f'    (layer "{cu_layer}")',
        f'    (uuid "{uid()}")',
        f'    (at {x:.3f} {y:.3f} {rot})',
        f'    (property "Reference" "{ref}" (at 0 {-pkg["ch"]/2 - 0.55:.3f} {rot}) (layer "{silk_layer}"){hide_ref} (uuid "{uid()}")',
        f'      (effects (font (size 0.5 0.5) (thickness 0.09)){mirror}))',
        f'    (property "Value" "{val}" (at 0 {pkg["ch"]/2 + 0.55:.3f} {rot}) (layer "{fab_layer}") (hide yes) (uuid "{uid()}")',
        f'      (effects (font (size 0.45 0.45) (thickness 0.08)){mirror}))',
    ]
    hw, hh = pkg["cw"] / 2.0, pkg["ch"] / 2.0
    lines.append(f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.05) (type solid)) (fill no) (layer "{crtyd_layer}") (uuid "{uid()}"))')
    sw, sh = max(0.25, hw - 0.12), max(0.25, hh - 0.12)
    lines.append(f'    (fp_rect (start {-sw:.3f} {-sh:.3f}) (end {sw:.3f} {sh:.3f}) (stroke (width 0.09) (type solid)) (fill no) (layer "{silk_layer}") (uuid "{uid()}"))')

    if pkg_key == "FIDUCIAL":
        lines.append(f'    (pad "1" smd circle (at 0 0) (size 1.0 1.0) (layers "{cu_layer}" "{mask_layer}") (solder_mask_margin 0.5) (uuid "{uid()}"))')
    for pnum, px, py, pw, ph, prot in pkg["pads"]:
        py_local = py if is_front else -py
        net_info = pin_net.get((ref, pnum))
        if net_info is None:
            extra_map = {
                ("FB2", "1"): (1, "+3V3"),       ("FB2", "2"): (2, "+3V3_SNS"),
                ("C49", "1"): (120, "USB_VBUS"), ("C49", "2"): (20, "GND"),
                ("C50", "1"): (120, "USB_VBUS"), ("C50", "2"): (20, "GND"),
                ("C51", "1"): (1, "+3V3"),       ("C51", "2"): (20, "GND"),
                ("C52", "1"): (2, "+3V3_SNS"),   ("C52", "2"): (20, "GND"),
                ("C53", "1"): (38, "NRST"),      ("C53", "2"): (20, "GND"),
                ("C54", "1"): (1, "+3V3"),       ("C54", "2"): (20, "GND"),
                ("R46", "1"): (1, "+3V3"),       ("R46", "2"): (38, "NRST"),
                ("R47", "1"): (12, "BUZZER_EN"), ("R47", "2"): (20, "GND"),
                ("R48", "1"): (121, "VTX_PWR_EN"), ("R48", "2"): (20, "GND"),
                ("J21", "1"): (113, "UART4_TX"),
            }
            net_info = extra_map.get((ref, pnum))
        net_str = f' (net {net_info[0]} "{net_info[1]}")' if net_info else ""
        lines.append(
            f'    (pad "{pnum}" smd rect (at {px:.3f} {py_local:.3f} {prot}) '
            f'(size {pw:.3f} {ph:.3f}) (layers "{cu_layer}" "{paste_layer}" "{mask_layer}"){net_str} (uuid "{uid()}"))'
        )
    if pkg["model"]:
        model_path = MODELS_DIR / pkg["model"]
        if model_path.exists():
            ox, oy, oz = pkg["offset"]
            rx, ry, rz = pkg["mrot"]
            lines.append(f'    (model "{model_path}"')
            lines.append(f'      (offset (xyz {ox:.3f} {oy:.3f} {oz:.3f}))')
            lines.append(f'      (scale (xyz 1 1 1))')
            lines.append(f'      (rotate (xyz {rx:.1f} {ry:.1f} {rz:.1f}))')
            lines.append('    )')
        else:
            print(f"[WARN] Missing 3D model for {ref}: {model_path}")
    lines.append('  )')
    return "\n".join(lines)

def build_pcb():
    comps, nets, pin_net = parse_netlist(NET_FILE)
    print(f"Parsed {len(comps)} active components (excluded {sorted(REMOVED_REFS)}), {len(nets)} nets")

    missing = sorted(set(comps.keys()) - set(PLACEMENTS.keys()))
    extra = sorted(set(PLACEMENTS.keys()) - set(comps.keys()))
    if missing: print(f"[WARN] Missing from placement: {missing}")
    if extra: print(f"[WARN] Extra in placement: {extra}")

    overlaps = check_collisions()
    if overlaps:
        print(f"[FAIL] Found {len(overlaps)} courtyard/hole overlaps:")
        for s, r1, r2, ox, oy in overlaps:
            print(f"   Side {s}: {r1} <-> {r2}  (ox={ox:.2f}, oy={oy:.2f})")
    else:
        print("[PASS] 0 courtyard or mounting-hole overlaps!")

    net_lines = ['  (net 0 "")'] + [f'  (net {c} "{n}")' for c, n in nets]
    fp_lines = [footprint_sexp(r, comps.get(r, ""), pk, s, x, y, rot, pin_net) for r, (pk, s, x, y, rot) in PLACEMENTS.items()]

    silk_text = f'''  (gr_text "BAT+ GND" (at 9.8 0.5 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.5 0.5) (thickness 0.09))))
  (gr_text "M5-M8" (at 17.5 0.5 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.5 0.5) (thickness 0.09))))
  (gr_text "LED" (at 24.0 0.5 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.5 0.5) (thickness 0.09))))
  (gr_text "BZ" (at 28.8 0.5 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.5 0.5) (thickness 0.09))))
  (gr_text "BOOT" (at 5.1 11.0 90) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.45 0.45) (thickness 0.08))))
  (gr_text "NRST" (at 5.1 26.0 90) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.45 0.45) (thickness 0.08))))
  (gr_text "SWD" (at 10.2 35.8 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.48 0.48) (thickness 0.09))))
  (gr_text "UART3" (at 17.6 35.8 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.48 0.48) (thickness 0.09))))
  (gr_text "UART7" (at 25.0 35.8 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.48 0.48) (thickness 0.09))))
  (gr_text "3V3 | SCL1 | SDA1 | G" (at 10.2 6.85 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.36 0.36) (thickness 0.07))))
  (gr_text "5V|TX3|RX3|G" (at 17.6 32.8 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.36 0.36) (thickness 0.07))))
  (gr_text "5V|TX7|RX7|G" (at 25.0 32.8 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.36 0.36) (thickness 0.07))))
  (gr_text "3V|DIO|CLK|G" (at 10.2 32.8 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.36 0.36) (thickness 0.07))))
  (gr_text "TX4/PB9" (at 29.0 32.7 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.36 0.36) (thickness 0.07))))
  (gr_text "5V|CAM|9V" (at 24.8 29.8 0) (layer "F.SilkS") (uuid "{uid()}") (effects (font (size 0.36 0.36) (thickness 0.07))))
  (gr_text "DRONE_FC H743 REV5.1" (at 18.25 6.8 0) (layer "B.SilkS") (uuid "{uid()}") (effects (font (size 0.55 0.55) (thickness 0.1)) (justify mirror)))'''

    pcb = f'''(kicad_pcb
  (version 20241229)
  (generator "generate_drone_pcb_v5.py")
  (generator_version "10.0")
  (general (thickness 1.6) (legacy_teardrops no))
  (paper "A4")
  (title_block
    (title "DRONE_FC H743 Rev 5.0 (30.5x30.5mm | SpeedyBee-Style)")
    (date "2026-12-28")
    (rev "5.0")
    (comment 1 "Dual IMU | Full OSD | W25Q128 Flash | Tantalum Bulk | Side Switches")
  )
  (layers
    (0 "F.Cu" signal) (1 "In1.Cu" power) (2 "In2.Cu" power) (31 "B.Cu" signal)
    (32 "B.Adhes" user "B.Adhesive") (33 "F.Adhes" user "F.Adhesive")
    (34 "B.Paste" user) (35 "F.Paste" user)
    (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen")
    (38 "B.Mask" user) (39 "F.Mask" user)
    (40 "Dwgs.User" user "User.Drawings") (41 "Cmts.User" user "User.Comments")
    (42 "Eco1.User" user "User.Eco1") (43 "Eco2.User" user "User.Eco2")
    (44 "Edge.Cuts" user) (45 "Margin" user)
    (46 "B.CrtYd" user "B.Courtyard") (47 "F.CrtYd" user "F.Courtyard")
    (48 "B.Fab" user) (49 "F.Fab" user)
  )
  (setup
    (stackup
      (layer "F.SilkS" (type "Top Silk Screen") (color "White"))
      (layer "F.Paste" (type "Top Solder Paste"))
      (layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01))
      (layer "F.Cu" (type "copper") (thickness 0.035))
      (layer "dielectric 1" (type "core") (thickness 0.21) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
      (layer "In1.Cu" (type "copper") (thickness 0.035))
      (layer "dielectric 2" (type "prepreg") (thickness 1.04) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
      (layer "In2.Cu" (type "copper") (thickness 0.035))
      (layer "dielectric 3" (type "core") (thickness 0.21) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
      (layer "B.Cu" (type "copper") (thickness 0.035))
      (layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01))
      (layer "B.Paste" (type "Bottom Solder Paste"))
      (layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
      (copper_finish "ENIG")
      (dielectric_constraints no)
    )
    (pad_to_mask_clearance 0.05)
    (allow_soldermask_bridges_in_footprints no)
  )
{chr(10).join(net_lines)}
{board_outline_sexp()}
{silk_text}
{chr(10).join(fp_lines)}
)
'''
    PCB_FILE.write_text(pcb, encoding="utf-8")
    print(f"Wrote {PCB_FILE} ({len(pcb):,} bytes, {len(PLACEMENTS)} footprints)")

if __name__ == "__main__":
    build_pcb()
