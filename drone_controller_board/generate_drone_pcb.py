#!/usr/bin/env python3
"""
Generate DRONE_FC KiCad 10 PCB (36.5 x 36.5 mm outer, 30.5 x 30.5 mm M3 mounting pattern)
with dual-sided industrial flight controller placement and verified KiCad 10 STEP 3D models.
"""

import math
import os
import re
import uuid
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
NET_FILE = BASE_DIR / "DRONE_FC.net"
PCB_FILE = BASE_DIR / "DRONE_FC.kicad_pcb"
MODELS_DIR = Path("/usr/share/kicad/3dmodels")

# Board geometry: standard 30.5 x 30.5 mm stack mounting holes on 36.5 x 36.5 mm PCB
BOARD_W = 36.5
BOARD_H = 36.5
CORNER_R = 3.0
CX, CY = BOARD_W / 2.0, BOARD_H / 2.0  # 18.25, 18.25
HOLE_OFFSET = 3.0  # 36.5 - 2*3.0 = 30.5 mm center-to-center!
HOLES = [
    (HOLE_OFFSET, HOLE_OFFSET),
    (BOARD_W - HOLE_OFFSET, HOLE_OFFSET),
    (HOLE_OFFSET, BOARD_H - HOLE_OFFSET),
    (BOARD_W - HOLE_OFFSET, BOARD_H - HOLE_OFFSET),
]

def uid():
    return str(uuid.uuid4())

# ---------------------------------------------------------------------------
# Parse DRONE_FC.net for real components & net mapping
# ---------------------------------------------------------------------------
def parse_netlist(path: Path):
    text = path.read_text(encoding="utf-8")
    # Components
    comps = {}
    for m in re.finditer(r'\(comp\s+\(ref "([^"]+)"\)\s+\(value "([^"]+)"\)', text):
        ref, val = m.group(1), m.group(2)
        if ref in ("U5A", "U5B", "U5C", "U5D"):
            ref = "U5"
            val = "STM32H743VIT6"
        comps[ref] = val

    # Nets (multiline KiCad netlist format)
    nets = []
    pin_net = {}  # (ref, pin) -> (code, name)
    nets_section = text.split("\n\t(nets\n", 1)[-1] if "\n\t(nets\n" in text else text
    for block in re.split(r'\n\t\t\(net\s+', nets_section)[1:]:
        cm = re.search(r'\(code "(\d+)"\)\s*\(name "([^"]+)"\)', block)
        if not cm:
            continue
        code, name = int(cm.group(1)), cm.group(2)
        nets.append((code, name))
        for nm in re.finditer(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', block):
            r, p = nm.group(1), nm.group(2)
            if r in ("U5A", "U5B", "U5C", "U5D"):
                r = "U5"
            pin_net[(r, p)] = (code, name)
    return comps, nets, pin_net


# ---------------------------------------------------------------------------
# Package definitions: (body_w, body_h, pads_fn, model_relpath, model_offset, model_rot)
# Note: courtyard_w, courtyard_h used for strict zero-overlap verification.
# ---------------------------------------------------------------------------
def two_pad_smd(span_x, pad_w, pad_h):
    hx = span_x / 2.0
    return [
        ("1", -hx, 0.0, pad_w, pad_h, 0),
        ("2",  hx, 0.0, pad_w, pad_h, 0),
    ]

def dual_row_smd(n_pins, pitch, row_span, pad_w, pad_h, ep=None):
    pads = []
    half = n_pins // 2
    y0 = -(half - 1) * pitch / 2.0
    for i in range(half):
        pads.append((str(i + 1), -row_span / 2.0, y0 + i * pitch, pad_w, pad_h, 0))
    for i in range(half):
        pads.append((str(half + i + 1), row_span / 2.0, y0 + (half - 1 - i) * pitch, pad_w, pad_h, 0))
    if ep:
        ep_pin, ep_w, ep_h = ep
        pads.append((str(ep_pin), 0.0, 0.0, ep_w, ep_h, 0))
    return pads

def qfp_smd(n_per_side, pitch, span, pad_len, pad_w):
    pads = []
    start = -(n_per_side - 1) * pitch / 2.0
    hs = span / 2.0
    idx = 1
    # Left (top to bottom)
    for i in range(n_per_side):
        pads.append((str(idx), -hs, start + i * pitch, pad_len, pad_w, 0)); idx += 1
    # Bottom (left to right)
    for i in range(n_per_side):
        pads.append((str(idx), start + i * pitch, hs, pad_w, pad_len, 0)); idx += 1
    # Right (bottom to top)
    for i in range(n_per_side):
        pads.append((str(idx), hs, -start - i * pitch, pad_len, pad_w, 0)); idx += 1
    # Top (right to left)
    for i in range(n_per_side):
        pads.append((str(idx), -start - i * pitch, -hs, pad_w, pad_len, 0)); idx += 1
    return pads

def jst_horiz_pads(n, pitch):
    x0 = -(n - 1) * pitch / 2.0
    return [(str(i + 1), x0 + i * pitch, -1.6, pitch * 0.55, 1.3, 0) for i in range(n)]

def pin_header_pads(n, pitch=1.5):
    x0 = -(n - 1) * pitch / 2.0
    return [(str(i + 1), x0 + i * pitch, 0.0, 1.0, 1.5, 0) for i in range(n)]

PACKAGES = {
    "LQFP100": {
        "cw": 16.4, "ch": 16.4,
        "pads": qfp_smd(25, 0.5, 15.6, 1.2, 0.28),
        "model": "Package_QFP.3dshapes/LQFP-100_14x14mm_P0.5mm.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "HTSSOP28": {
        "cw": 6.8, "ch": 10.2,
        "pads": dual_row_smd(28, 0.65, 5.7, 1.25, 0.35, ep=("29", 3.0, 6.0)),
        "model": "Package_SO.3dshapes/HTSSOP-28-1EP_4.4x9.7mm_P0.65mm_EP3.4x9.5mm.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "SOIC8_EP": {
        "cw": 6.2, "ch": 5.2,
        "pads": dual_row_smd(8, 1.27, 5.3, 1.5, 0.6, ep=("9", 2.4, 3.0)),
        "model": "Package_SO.3dshapes/SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.05mm.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "SOIC8": {
        "cw": 6.2, "ch": 5.2,
        "pads": dual_row_smd(8, 1.27, 5.3, 1.5, 0.6),
        "model": "Package_SO.3dshapes/SOIC-8_3.9x4.9mm_P1.27mm.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "SOT23_5": {
        "cw": 3.1, "ch": 3.1,
        "pads": [
            ("1", -1.25, -0.95, 0.9, 0.55, 0),
            ("2", -1.25,  0.0,  0.9, 0.55, 0),
            ("3", -1.25,  0.95, 0.9, 0.55, 0),
            ("4",  1.25,  0.95, 0.9, 0.55, 0),
            ("5",  1.25, -0.95, 0.9, 0.55, 0),
        ],
        "model": "Package_TO_SOT_SMD.3dshapes/SOT-23-5.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "SOT23_6": {
        "cw": 3.1, "ch": 3.1,
        "pads": dual_row_smd(6, 0.95, 2.5, 0.9, 0.55),
        "model": "Package_TO_SOT_SMD.3dshapes/SOT-23-6.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "SOT23": {
        "cw": 3.0, "ch": 2.6,
        "pads": [
            ("1", -1.0, -0.95, 0.9, 0.6, 0),
            ("2", -1.0,  0.95, 0.9, 0.6, 0),
            ("3",  1.0,  0.0,  0.9, 0.6, 0),
        ],
        "model": "Package_TO_SOT_SMD.3dshapes/SOT-23.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "LGA14_IMU": {
        "cw": 3.4, "ch": 2.9,
        "pads": dual_row_smd(14, 0.5, 2.4, 0.6, 0.25),
        "model": "Package_LGA.3dshapes/LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "LGA10_BARO": {
        "cw": 2.4, "ch": 2.4,
        "pads": dual_row_smd(10, 0.5, 1.8, 0.5, 0.25),
        "model": "Package_LGA.3dshapes/ST_HLGA-10_2x2mm_P0.5mm_LayoutBorder3x2y.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "LGA12_MAG": {
        "cw": 2.4, "ch": 2.4,
        "pads": dual_row_smd(12, 0.5, 1.8, 0.5, 0.22),
        "model": "Package_LGA.3dshapes/LGA-12_2x2mm_P0.5mm.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "L_6045": {
        "cw": 6.4, "ch": 6.4,
        "pads": two_pad_smd(4.6, 1.9, 5.2),
        "model": "Inductor_SMD.3dshapes/L_Bourns_SRN6045TA.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "L_5030": {
        "cw": 5.6, "ch": 5.6,
        "pads": two_pad_smd(3.8, 1.6, 4.4),
        "model": "Inductor_SMD.3dshapes/L_Bourns_SRP5030T.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "D_SMB": {
        "cw": 5.8, "ch": 3.9,
        "pads": two_pad_smd(4.3, 2.0, 2.2),
        "model": "Diode_SMD.3dshapes/D_SMB.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "D_SMC": {
        "cw": 8.2, "ch": 6.2,
        "pads": two_pad_smd(6.4, 2.3, 3.3),
        "model": "Diode_SMD.3dshapes/D_SMC.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "D_SMA": {
        "cw": 5.4, "ch": 3.0,
        "pads": two_pad_smd(4.0, 1.9, 1.7),
        "model": "Diode_SMD.3dshapes/D_SMA.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "CP_8x10": {
        "cw": 8.8, "ch": 8.8,
        "pads": two_pad_smd(6.4, 3.2, 1.8),
        "model": "Capacitor_SMD.3dshapes/CP_Elec_8x10.5.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "C0402": {
        "cw": 1.35, "ch": 0.85,
        "pads": two_pad_smd(0.95, 0.55, 0.55),
        "model": "Capacitor_SMD.3dshapes/C_0402_1005Metric.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "C0603": {
        "cw": 2.1, "ch": 1.25,
        "pads": two_pad_smd(1.6, 0.8, 0.9),
        "model": "Capacitor_SMD.3dshapes/C_0603_1608Metric.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "C0805": {
        "cw": 2.6, "ch": 1.65,
        "pads": two_pad_smd(2.0, 1.0, 1.35),
        "model": "Capacitor_SMD.3dshapes/C_0805_2012Metric.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "C1206": {
        "cw": 3.8, "ch": 2.0,
        "pads": two_pad_smd(2.9, 1.15, 1.75),
        "model": "Capacitor_SMD.3dshapes/C_1206_3216Metric.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "R0402": {
        "cw": 1.35, "ch": 0.85,
        "pads": two_pad_smd(0.95, 0.55, 0.55),
        "model": "Resistor_SMD.3dshapes/R_0402_1005Metric.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "R0603": {
        "cw": 2.1, "ch": 1.25,
        "pads": two_pad_smd(1.6, 0.8, 0.9),
        "model": "Resistor_SMD.3dshapes/R_0603_1608Metric.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "LED0603": {
        "cw": 2.1, "ch": 1.25,
        "pads": two_pad_smd(1.6, 0.8, 0.9),
        "model": "LED_SMD.3dshapes/LED_0603_1608Metric.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "XTAL3225": {
        "cw": 3.6, "ch": 2.9,
        "pads": [
            ("1", -1.1,  0.85, 1.2, 0.95, 0),
            ("2",  1.1,  0.85, 1.2, 0.95, 0),
            ("3",  1.1, -0.85, 1.2, 0.95, 0),
            ("4", -1.1, -0.85, 1.2, 0.95, 0),
        ],
        "model": "Crystal.3dshapes/Crystal_SMD_3225-4Pin_3.2x2.5mm.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "SW_PTS810": {
        "cw": 4.4, "ch": 3.4,
        "pads": [
            ("1", -1.9, -0.7, 0.9, 0.6, 0),
            ("2",  1.9, -0.7, 0.9, 0.6, 0),
            ("3", -1.9,  0.7, 0.9, 0.6, 0),
            ("4",  1.9,  0.7, 0.9, 0.6, 0),
        ],
        "model": "Button_Switch_SMD.3dshapes/SW_SPST_PTS810.step",
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "USB_C": {
        "cw": 9.4, "ch": 7.6,
        "pads": [
            ("A1", -3.2, -2.5, 0.6, 1.2, 0),
            ("A4", -2.4, -2.5, 0.6, 1.2, 0),
            ("A5", -1.6, -2.5, 0.35, 1.2, 0),
            ("A6", -0.5, -2.5, 0.35, 1.2, 0),
            ("A7",  0.5, -2.5, 0.35, 1.2, 0),
            ("A8",  1.6, -2.5, 0.35, 1.2, 0),
            ("A9",  2.4, -2.5, 0.6, 1.2, 0),
            ("A12", 3.2, -2.5, 0.6, 1.2, 0),
            ("SHIELD", -4.3, 0.0, 1.0, 2.0, 0),
            ("SHIELD",  4.3, 0.0, 1.0, 2.0, 0),
        ],
        "model": "Connector_USB.3dshapes/USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal.step",
        "offset": (0, 0.0, 0), "mrot": (0, 0, 0),
    },
    "MICROSD": {
        "cw": 14.5, "ch": 14.0,
        "pads": [
            ("1", -4.4, -5.2, 0.8, 1.5, 0),
            ("2", -3.3, -5.2, 0.8, 1.5, 0),
            ("3", -2.2, -5.2, 0.8, 1.5, 0),
            ("4", -1.1, -5.2, 0.8, 1.5, 0),
            ("5",  0.0, -5.2, 0.8, 1.5, 0),
            ("6",  1.1, -5.2, 0.8, 1.5, 0),
            ("7",  2.2, -5.2, 0.8, 1.5, 0),
            ("8",  3.3, -5.2, 0.8, 1.5, 0),
        ],
        "model": "Connector_Card.3dshapes/microSD_HC_Hirose_DM3AT-SF-PEJM5.step",
        "offset": (0, -2.5, 0), "mrot": (0, 0, 0),
    },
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
    "PAD_XT60": {
        "cw": 8.0, "ch": 3.4,
        "pads": [
            ("1", -2.2, 0.0, 3.0, 2.8, 0),
            ("2",  2.2, 0.0, 3.0, 2.8, 0),
        ],
        "model": None,
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "PADS_4": {
        "cw": 6.4, "ch": 2.0,
        "pads": pin_header_pads(4, 1.5),
        "model": None,
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "PADS_3": {
        "cw": 4.9, "ch": 2.0,
        "pads": pin_header_pads(3, 1.5),
        "model": None,
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
    "PADS_2": {
        "cw": 3.4, "ch": 2.0,
        "pads": pin_header_pads(2, 1.5),
        "model": None,
        "offset": (0, 0, 0), "mrot": (0, 0, 0),
    },
}

# ---------------------------------------------------------------------------
# Dual-sided Industrial Flight Controller Placement Table
# Format: ref -> (pkg_key, side "F"|"B", x_mm, y_mm, rot_deg)
# Board: 36.5 x 36.5 mm, center (18.25, 18.25), M3 holes at (3,3), (33.5,3), (3,33.5), (33.5,33.5)
# ---------------------------------------------------------------------------
PLACEMENTS = {
    # ==================== TOP SIDE (F.Cu) ====================
    # MCU core centered: x=[10.05..26.45], y=[10.05..26.45]
    "U5":  ("LQFP100",   "F", 18.25, 18.25, 0),

    # North strip (y = 0.4 .. 9.6)
    "J1":  ("PAD_XT60",  "F",  9.9,   2.5,  0),   # XT60 VBAT/GND pads: x=[5.9..13.9], y=[0.8..4.2]
    "J5":  ("JST_SH8",   "F", 19.3,   2.5,  180),   # 4-in-1 ESC 8p: x=[14.4..24.2], y=[0.4..4.6]
    "J4":  ("PADS_2",    "F", 26.8,   1.8,  0),   # Buzzer pads: x=[25.1..28.5], y=[0.8..2.8]
    "J19": ("PADS_3",    "F", 27.3,   4.1,  0),   # WS2812B LED pads: x=[24.85..29.75], y=[3.1..5.1]

    # Motor series damping 33R (M1-M8) right behind J5: y=[5.02..6.38]
    "R26": ("R0402",     "F", 14.5,   5.7, 90),
    "R27": ("R0402",     "F", 15.6,   5.7, 90),
    "R28": ("R0402",     "F", 16.7,   5.7, 90),
    "R29": ("R0402",     "F", 17.8,   5.7, 90),
    "R30": ("R0402",     "F", 18.9,   5.7, 90),
    "R31": ("R0402",     "F", 20.0,   5.7, 90),
    "R32": ("R0402",     "F", 21.1,   5.7, 90),
    "R33": ("R0402",     "F", 22.2,   5.7, 90),

    "J6":  ("PADS_4",    "F",  9.8,   6.0,  0),   # Aux M5-M8 pads: x=[6.6..13.0], y=[5.0..7.0]
    "J15": ("PADS_4",    "F", 26.4,   6.5,  0),   # I2C1 pads: x=[23.2..29.6], y=[5.5..7.5]

    "R39": ("R0402",     "F", 14.6,   7.4,  0),
    "R40": ("R0402",     "F", 16.2,   7.4,  0),
    "R41": ("R0402",     "F", 17.8,   7.4,  0),
    "R42": ("R0402",     "F", 19.4,   7.4,  0),
    "R45": ("R0402",     "F", 21.0,   7.4,  0),

    # Top decoupling & pull-up row (y = 8.9)
    "R24": ("R0402",     "F",  7.7,   8.9,  0),
    "R25": ("R0402",     "F",  9.3,   8.9,  0),
    "C20": ("C0402",     "F", 11.4,   8.9,  0),
    "C21": ("C0402",     "F", 13.0,   8.9,  0),
    "C24": ("C0402",     "F", 14.6,   8.9,  0),
    "C25": ("C0402",     "F", 16.2,   8.9,  0),
    "C26": ("C0402",     "F", 17.8,   8.9,  0),
    "C27": ("C0402",     "F", 19.4,   8.9,  0),
    "C28": ("C0402",     "F", 21.0,   8.9,  0),
    "C29": ("C0402",     "F", 22.6,   8.9,  0),
    "FB1": ("R0603",     "F", 24.8,   8.9,  0),
    "R36": ("R0402",     "F", 27.1,   8.9,  0),
    "R37": ("R0402",     "F", 28.7,   8.9,  0),

    # West side: Quiet Sensors + GPS/RC/TELEM edge connectors
    "J11": ("JST_GH6",   "F",  2.9,  12.0, 90),
    "J12": ("JST_SH4",   "F",  2.9,  20.0, 90),
    "J13": ("JST_SH4",   "F",  2.9,  26.5, 90),
    "U10": ("LGA12_MAG", "F",  7.7,  11.0,  0),
    "C36": ("C0402",     "F",  7.7,  12.9,  0),
    "U7":  ("LGA14_IMU", "F",  7.7,  15.2,  0),
    "C37": ("C0402",     "F",  7.7,  17.3,  0),
    "C38": ("C0402",     "F",  7.7,  18.4,  0),
    "U8":  ("LGA14_IMU", "F",  7.7,  20.5,  0),
    "C39": ("C0402",     "F",  7.7,  22.6,  0),
    "U9":  ("LGA10_BARO","F",  7.7,  24.5,  0),
    "C40": ("C0402",     "F",  7.7,  26.4,  0),
    "C41": ("C0402",     "F",  6.2,  27.6,  0),
    "C45": ("C0402",     "F",  7.8,  27.6,  0),
    "C48": ("C0402",     "F",  9.4,  27.6,  0),

    # East side: 8 MHz Crystal + Dual 3.3V LDOs + HD VTX / DroneCAN / UART7
    "J10": ("JST_SH6",   "F", 33.6,  11.5, 270),
    "J16": ("JST_GH4",   "F", 33.6,  19.5, 270),
    "J14": ("JST_SH4",   "F", 33.6,  26.5, 270),
    "C22": ("C0402",     "F", 28.9,  10.6,  0),
    "Y1":  ("XTAL3225",  "F", 28.9,  13.2, 90),
    "C23": ("C0402",     "F", 28.9,  15.7,  0),
    "C17": ("C0603",     "F", 28.9,  17.1,  0),
    "U3":  ("SOT23_5",   "F", 28.9,  19.8,  0),
    "U4":  ("SOT23_5",   "F", 28.9,  23.8,  0),

    # South strip (y = 26.8 .. 36.2)
    "C33": ("C0402",     "F", 11.4,  27.2,  0),
    "C34": ("C0402",     "F", 13.0,  27.2,  0),
    "C19": ("C0603",     "F", 15.2,  27.2,  0),
    "C14": ("C0603",     "F", 21.3,  27.2,  0),
    "C16": ("C0603",     "F", 23.6,  27.2,  0),
    "R20": ("R0402",     "F", 26.2,  27.2,  0),
    "R21": ("R0402",     "F", 28.0,  27.2,  0),
    "R22": ("R0402",     "F", 29.8,  27.2,  0),

    "R14": ("R0402",     "F",  7.6,  29.5,  0),
    "R15": ("R0402",     "F",  9.2,  29.5,  0),
    "R23": ("R0402",     "F", 10.8,  29.5,  0),
    "R16": ("R0402",     "F", 15.2,  29.1, 90),
    "U6":  ("SOT23_6",   "F", 18.25, 28.5,  0),
    "R17": ("R0402",     "F", 21.3,  29.1, 90),
    "LD1": ("LED0603",   "F", 25.0,  28.9,  0),
    "LD2": ("LED0603",   "F", 27.5,  28.9,  0),
    "LD3": ("LED0603",   "F", 30.0,  28.9,  0),

    "SW1": ("SW_PTS810", "F", 10.0,  33.0,  0),
    "J2":  ("USB_C",     "F", 18.25, 34.0,  0),
    "SW2": ("SW_PTS810", "F", 26.5,  33.0,  0),

    # ==================== BOTTOM SIDE (B.Cu) ====================
    # West edge connectors & +9V buck inductor/diode
    "J20": ("JST_SH3",   "B",  2.9,   8.3, 90),   # y=[5.9..10.7] (clear of M3_1)
    "J7":  ("JST_SH3",   "B",  2.9,  13.5, 90),   # y=[11.1..15.9]
    "L2":  ("L_5030",    "B",  3.8,  19.2, 90),   # x=[1.0..6.6], y=[16.4..22.0]
    "D3":  ("D_SMC",   "B",  4.60, 25.60,   0),   # x=[1.1..9.3], y=[22.5..28.7]

    # North power protection + bulk cap
    "C1":  ("CP_8x10",   "B", 10.50, 10.30,   0),   # x=[6.1..14.9], y=[5.6..14.4]
    "R43":  ("R0402",    "B", 24.40,  5.00,   0),
    "R44":  ("R0402",    "B", 24.40,  6.10,   0),
    "D1":  ("D_SMB",   "B", 22.00,  2.50,   0),   # x=[15.6..21.4], y=[0.85..4.75]
    "D5":  ("D_SMA",   "B", 27.90,  2.50,   0),   # x=[23.8..29.2], y=[1.3..4.3]
    "D4":  ("D_SMC",    "B", 19.60,  8.95,   0),   # x=[15.5..23.7], y=[5.1..11.3]

    # +5V Buck (North-East)
    "U1":  ("SOIC8_EP",   "B", 29.00,  9.70,   0),   # x=[25.4..31.6], y=[7.2..12.4]
    "C2":  ("C0402",   "B", 26.20,  4.90,   0),
    "C3":  ("C1206",   "B", 28.80,  5.40,   0),   # x=[26.3..30.1], y=[4.8..6.8]
    "R1":  ("R0603",   "B", 31.80,  6.20,   0),
    "R2":  ("R0603",   "B", 34.10,  6.70,   0),
    "C5":  ("C0402",   "B", 33.10,  9.00,  90),
    "C6":  ("C0402",   "B", 33.10, 10.80,  90),
    "R3":  ("R0402",     "B", 34.3,   8.4, 90),
    "R4":  ("R0402",     "B", 34.3,  10.2, 90),
    "R5":  ("R0402",     "B", 34.3,  12.0, 90),
    "R6":  ("R0402",     "B", 32.8,  12.6,  0),
    "L1":  ("L_6045",   "B", 31.20, 16.80,   0),   # x=[28.0..34.4], y=[13.6..20.0]
    "C7":  ("C0805",   "B", 29.00, 21.00,   0),   # x=[27.5..30.1], y=[20.58..22.22]
    "C8":  ("C0805",   "B", 32.00, 21.00,   0),   # x=[30.5..33.1], y=[20.58..22.22]

    # +9V Buck (West-Center)
    "U2":  ("SOIC8_EP",  "B", 10.5,  17.5,  0),   # x=[7.4..13.6], y=[14.9..20.1]
    "C9":  ("C1206",     "B", 10.5,  21.4,  0),   # x=[8.6..12.4], y=[20.4..22.4]
    "C11": ("C0402",     "B",  7.7,  21.4,  0),
    "C12": ("C0402",     "B", 13.3,  21.4,  0),
    "C13": ("C0805",     "B", 11.2,  23.6,  0),
    "C15": ("C0805",     "B", 14.2,  23.6,  0),

    # Video / OSD Subsystem (Center) — AT7456E + 27MHz XTAL
    "U11":  ("HTSSOP28", "B", 20.60, 16.05,  90),   # x=[15.7..25.9], y=[12.2..19.0]
    "Y2":  ("XTAL3225",  "B", 17.6,  21.2,  0),   # x=[15.8..19.4], y=[19.75..22.65]
    "R34": ("R0402",     "B", 20.8,  20.2,  0),
    "R35": ("R0402",     "B", 20.8,  21.3,  0),
    "R38":  ("R0402",   "B", 25.50, 20.00,   0),
    "Q1":  ("SOT23",   "B", 23.00, 21.00,   0),   # x=[23.5..26.5], y=[19.7..22.3]

    # Mid-south resistor bank (y = 23.8)
    "R7":  ("R0402",   "B", 16.50, 24.00,   0),
    "R8":  ("R0402",   "B", 18.00, 24.00,   0),
    "R9":  ("R0402",   "B", 20.00, 24.00,   0),
    "R10":  ("R0402",   "B", 21.50, 24.00,   0),
    "R11":  ("R0402",   "B", 23.00, 24.00,   0),
    "R12":  ("R0402",   "B", 23.50, 23.00,   0),
    "R13":  ("R0402",   "B", 23.50, 25.00,   0),

    # East-South connectors & Catch diode D2 (compact clean layout)
    "J8":  ("JST_SH4",   "B", 29.00, 33.00, 270),  # x=[31.8..35.8], y=[23.3..29.1]
    "D2":  ("D_SMC",   "B", 30.00, 26.00,  90),   # wait check width: 6.2x8.2 rotated -> put at (28.5, 27.6, 0)
    "J9":  ("PADS_3",   "B", 25.50, 23.00,  90),   # x=[27.35..32.25], y=[22.6..24.6]

    # South half: MicroSD (center-bottom edge), VTX PIT switch, SWD, CAN, W25Q128
    "U14":  ("SOT23_6",   "B", 10.50, 26.80,   0),   # x=[9.15..12.25], y=[25.25..28.35]
    "Q3":  ("SOT23",     "B",  6.4,  30.4,  0),   # x=[4.9..7.9], y=[29.1..31.7]
    "Q2":  ("SOT23",     "B",  9.8,  30.4,  0),   # x=[8.3..11.3], y=[29.1..31.7]
    "J3":  ("PADS_4",    "B",  8.8,  34.0,  0),   # x=[5.6..12.0], y=[33.0..35.0]
    "J18":  ("MICROSD",   "B", 19.60, 33.00,   0),   # x=[12.35..26.85], y=[25.6..39.6]
    "U12":  ("SOIC8",    "B", 15.80,  2.95,   0),   # x=[27.9..33.1], y=[29.7..35.9] (clear of M3_4!)
    "U13":  ("SOIC8",    "B",  9.20,  2.95,   0),   # unused spot — wait, test overlap!
}


# ---------------------------------------------------------------------------
# Collision checker (AABB using rotated courtyard sizes)
# ---------------------------------------------------------------------------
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
    # Also check mounting holes (radius 2.4mm keepout vs component boxes)
    for r, (p, s, x, y, rot) in items:
        b = aabb(p, x, y, rot)
        for idx, (hx, hy) in enumerate(HOLES, 1):
            # Closest point on box to hole center
            cx = max(b[0], min(hx, b[2]))
            cy = max(b[1], min(hy, b[3]))
            d = math.hypot(cx - hx, cy - hy)
            if d < 2.2:
                overlaps.append((s, r, f"M3_HOLE_{idx}", 2.2 - d, d))
    return overlaps


# ---------------------------------------------------------------------------
# Generate KiCad 10 .kicad_pcb S-expression
# ---------------------------------------------------------------------------
def board_outline_sexp():
    lines = []
    r = CORNER_R
    w, h = BOARD_W, BOARD_H
    # Rounded rectangle on Edge.Cuts
    segs = [
        ((r, 0), (w - r, 0)),
        ((w, r), (w, h - r)),
        ((w - r, h), (r, h)),
        ((0, h - r), (0, r)),
    ]
    for (x1, y1), (x2, y2) in segs:
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))'
        )
    k = r * (1.0 - math.sqrt(2) / 2.0)
    arcs = [
        ((0, r),     (k, k),         (r, 0)),       # Top-left
        ((w - r, 0), (w - k, k),     (w, r)),       # Top-right
        ((w, h - r), (w - k, h - k), (w - r, h)),   # Bottom-right
        ((r, h),     (k, h - k),     (0, h - r)),   # Bottom-left
    ]
    for (sx, sy), (mx, my), (ex, ey) in arcs:
        lines.append(
            f'  (gr_arc (start {sx:.3f} {sy:.3f}) (mid {mx:.3f} {my:.3f}) (end {ex:.3f} {ey:.3f}) '
            f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{uid()}"))'
        )
    # 4x M3 mounting holes (NPTH + silkscreen ring)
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
    (fp_circle (center 0 0) (end 2.4 0) (stroke (width 0.1) (type solid)) (fill no) (layer "F.CrtYd") (uuid "{uid()}"))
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

    lines = [
        f'  (footprint "DRONE_FC:{pkg_key}"',
        f'    (layer "{cu_layer}")',
        f'    (uuid "{uid()}")',
        f'    (at {x:.3f} {y:.3f} {rot})',
        f'    (property "Reference" "{ref}" (at 0 {-pkg["ch"]/2 - 0.55:.3f} {rot}) (layer "{silk_layer}"){" (hide yes)" if pkg_key in ("R0402","C0402","C0603","R0603","C0805","C1206") else ""} (uuid "{uid()}")',
        f'      (effects (font (size 0.55 0.55) (thickness 0.1)){mirror}))',
        f'    (property "Value" "{val}" (at 0 {pkg["ch"]/2 + 0.65:.3f} {rot}) (layer "{fab_layer}") (hide yes) (uuid "{uid()}")',
        f'      (effects (font (size 0.5 0.5) (thickness 0.08)){mirror}))',
    ]

    # Courtyard outline
    hw, hh = pkg["cw"] / 2.0, pkg["ch"] / 2.0
    lines.append(
        f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) '
        f'(stroke (width 0.05) (type solid)) (fill no) (layer "{crtyd_layer}") (uuid "{uid()}"))'
    )
    # Subtle silkscreen outline
    sw, sh = max(0.3, hw - 0.15), max(0.3, hh - 0.15)
    lines.append(
        f'    (fp_rect (start {-sw:.3f} {-sh:.3f}) (end {sw:.3f} {sh:.3f}) '
        f'(stroke (width 0.1) (type solid)) (fill no) (layer "{silk_layer}") (uuid "{uid()}"))'
    )

    # Pads (with real net associations!)
    for pnum, px, py, pw, ph, prot in pkg["pads"]:
        py_local = py if is_front else -py
        net_info = pin_net.get((ref, pnum))
        net_str = f' (net {net_info[0]} "{net_info[1]}")' if net_info else ""
        lines.append(
            f'    (pad "{pnum}" smd rect (at {px:.3f} {py_local:.3f} {prot}) '
            f'(size {pw:.3f} {ph:.3f}) (layers "{cu_layer}" "{paste_layer}" "{mask_layer}"){net_str} (uuid "{uid()}"))'
        )

    # 3D STEP model
    model_rel = pkg["model"]
    if model_rel:
        model_path = MODELS_DIR / model_rel
        if model_path.exists():
            ox, oy, oz = pkg["offset"]
            rx, ry, rz = pkg["mrot"]
            lines.append(f'    (model "{model_path}"')
            lines.append(f'      (offset (xyz {ox:.3f} {oy:.3f} {oz:.3f}))')
            lines.append(f'      (scale (xyz 1 1 1))')
            lines.append(f'      (rotate (xyz {rx:.1f} {ry:.1f} {rz:.1f}))')
            lines.append('    )')
        else:
            print(f"[WARN] Missing 3D model for {ref} ({pkg_key}): {model_path}")

    lines.append('  )')
    return "\n".join(lines)


def build_pcb():
    comps, nets, pin_net = parse_netlist(NET_FILE)
    print(f"Parsed {len(comps)} physical components, {len(nets)} nets from {NET_FILE.name}")

    missing = sorted(set(comps.keys()) - set(PLACEMENTS.keys()))
    extra = sorted(set(PLACEMENTS.keys()) - set(comps.keys()))
    if missing:
        print(f"[WARN] Components in netlist NOT placed: {missing}")
    if extra:
        print(f"[WARN] Extra placed refs not in netlist: {extra}")

    overlaps = check_collisions()
    if overlaps:
        print(f"[FAIL] Found {len(overlaps)} courtyard/hole overlaps:")
        for s, r1, r2, ox, oy in overlaps:
            print(f"   Side {s}: {r1} <-> {r2}  (ox={ox:.2f}, oy={oy:.2f})")
    else:
        print("[PASS] 0 courtyard or mounting-hole overlaps!")

    net_lines = ['  (net 0 "")']
    for code, name in nets:
        net_lines.append(f'  (net {code} "{name}")')

    fp_lines = []
    for ref, (pkg_key, side, x, y, rot) in PLACEMENTS.items():
        val = comps.get(ref, "")
        fp_lines.append(footprint_sexp(ref, val, pkg_key, side, x, y, rot, pin_net))

    # Silkscreen branding labels (placed strictly in open matte-black zones, clear of pads/leads)
    silk_text = f'''  (gr_text "BAT+ / GND" (at 9.9 0.55 0) (layer "F.SilkS") (uuid "{uid()}")
    (effects (font (size 0.5 0.5) (thickness 0.09))))
  (gr_text "ESC 8P ^" (at 19.3 0.25 0) (layer "F.SilkS") (uuid "{uid()}")
    (effects (font (size 0.45 0.45) (thickness 0.08))))
  (gr_text "USB-C" (at 18.25 29.8 0) (layer "F.SilkS") (uuid "{uid()}")
    (effects (font (size 0.55 0.55) (thickness 0.1))))
  (gr_text "BOOT" (at 10.0 35.6 0) (layer "F.SilkS") (uuid "{uid()}")
    (effects (font (size 0.5 0.5) (thickness 0.09))))
  (gr_text "NRST" (at 26.5 35.6 0) (layer "F.SilkS") (uuid "{uid()}")
    (effects (font (size 0.5 0.5) (thickness 0.09))))
  (gr_text "SWD" (at 8.8 35.75 0) (layer "B.SilkS") (uuid "{uid()}")
    (effects (font (size 0.5 0.5) (thickness 0.09)) (justify mirror)))
  (gr_text "DRONE_FC REV4" (at 18.25 12.1 0) (layer "B.SilkS") (uuid "{uid()}")
    (effects (font (size 0.55 0.55) (thickness 0.1)) (justify mirror)))'''
    pcb = f'''(kicad_pcb
  (version 20241229)
  (generator "generate_drone_pcb.py")
  (generator_version "10.0")
  (general
    (thickness 1.6)
    (legacy_teardrops no)
  )
  (paper "A4")
  (title_block
    (title "DRONE_FC - STM32H743 Flight Controller (30.5x30.5mm)")
    (date "2026-12-28")
    (rev "4.0")
    (comment 1 "4-Layer 1.6mm FR4 | Matte Black ENIG Gold")
  )
  (layers
    (0 "F.Cu" signal)
    (1 "In1.Cu" power)
    (2 "In2.Cu" power)
    (31 "B.Cu" signal)
    (32 "B.Adhes" user "B.Adhesive")
    (33 "F.Adhes" user "F.Adhesive")
    (34 "B.Paste" user)
    (35 "F.Paste" user)
    (36 "B.SilkS" user "B.Silkscreen")
    (37 "F.SilkS" user "F.Silkscreen")
    (38 "B.Mask" user)
    (39 "F.Mask" user)
    (40 "Dwgs.User" user "User.Drawings")
    (41 "Cmts.User" user "User.Comments")
    (42 "Eco1.User" user "User.Eco1")
    (43 "Eco2.User" user "User.Eco2")
    (44 "Edge.Cuts" user)
    (45 "Margin" user)
    (46 "B.CrtYd" user "B.Courtyard")
    (47 "F.CrtYd" user "F.Courtyard")
    (48 "B.Fab" user)
    (49 "F.Fab" user)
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
    (pcbplotparams
      (layerselection 0x00010fc_ffffffff)
      (plot_on_all_layers_selection 0x0000000_00000000)
      (disableapertmacros no)
      (usegerberextensions no)
      (usegerberattributes yes)
      (usegerberadvancedattributes yes)
      (creategerberjobfile yes)
      (dashed_line_dash_ratio 12.000000)
      (dashed_line_gap_ratio 3.000000)
      (svgprecision 4)
      (plotframeref no)
      (viasonminsize 0.3)
      (mode 1)
      (useauxorigin no)
      (hpglpennumber 1)
      (hpglpenspeed 20)
      (hpglpendiameter 15.000000)
      (pdf_front_fp_property_popups yes)
      (pdf_back_fp_property_popups yes)
      (dxfpolygonmode yes)
      (dxfimperialunits yes)
      (dxfusepcbnewfont yes)
      (psnegative no)
      (psa4output no)
      (plotreference yes)
      (plotvalue no)
      (plotinvisibletext no)
      (sketchpadsonfab no)
      (subtractmaskoverrides no)
      (outputformat 1)
      (mirror no)
      (drill 1)
      (layers 1 2 3 4 5 6 7 8)
    )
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
