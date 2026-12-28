#!/usr/bin/env python3
"""
Generate an EXACT KiCad 7 PCB placement file (IOT_GATEWAY.kicad_pcb) matching
the official Gaurang MD-105 Base PCB drawing (MD-105.dxf / 1626246742161_pdf.pdf):

Verified from MD-105.dxf (2:1 scale -> mm):
  - Outer Base PCB: 103.00 mm (W) x 108.00 mm (H)
  - 4x side clip notches (2.20 mm deep x 13.40 mm tall) at y=14.90..28.30 & y=79.70..93.10
  - 2x diagonal mounting holes (dia 3.00 mm):
      H1 = (98.50, 31.50) mm
      H2 = ( 4.50, 76.50) mm
    (dx = 94.00 mm, dy = 45.00 mm — exact match to PDF!)
  - 20 + 20 terminal-row holes at 5.00 mm pitch (x = 4, 9, 14, ..., 99 mm)
      Top row Y:    7.20 / 10.00 mm
      Bottom row Y: 98.00 / 100.80 mm
  - HLK-20M05 (PS1) uses TRUE 32.0 x 56.0 mm body (AC bottom, DC top).
  - PCB Power 2-layer 1.6mm FR4, 2oz copper rules saved in IOT_GATEWAY.kicad_pro.
"""

import os
import json
import uuid
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = "/home/antigravity/subasri7123/AI/iot_gateway_kicad"
ART_DIR = "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/cfac7475-3df0-44ac-b880-fa83ca6220ed"
os.makedirs(OUT_DIR, exist_ok=True)


def uid():
    return str(uuid.uuid4())


def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


def f(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


OX, OY = 100.0, 50.0
BW, BH = 103.0, 108.0

# Exact MD-105 Base PCB outline polygon (CCW from top-left)
OUTLINE_PTS = [
    (0.0, 0.0),
    (103.0, 0.0),
    (103.0, 14.90),
    (100.80, 14.90),
    (100.80, 28.30),
    (103.0, 28.30),
    (103.0, 79.70),
    (100.80, 79.70),
    (100.80, 93.10),
    (103.0, 93.10),
    (103.0, 108.0),
    (0.0, 108.0),
    (0.0, 93.10),
    (2.20, 93.10),
    (2.20, 79.70),
    (0.0, 79.70),
    (0.0, 28.30),
    (2.20, 28.30),
    (2.20, 14.90),
    (0.0, 14.90),
    (0.0, 0.0),
]

MOUNT_HOLES = [
    ("H1", 98.50, 31.50, 3.00),
    ("H2",  4.50, 76.50, 3.00),
]

TERM_XS = [4.0 + i * 5.0 for i in range(20)]  # 4, 9, ..., 99 mm
TERM_TOP_YS = [7.20, 10.00]
TERM_BOT_YS = [98.00, 100.80]


def build_exact_placements():
    """
    Zero-overlap placement inside exact 103.00 x 108.00 mm MD-105 Base PCB.
    TRUE component dimensions:
      PS1 (HLK-20M05): 32.0 x 56.0 mm (rotated 90 deg: AC bottom, DC top)
      U1  (ESP32-WROOM-32UE): 18.0 x 19.2 mm
      K1, K2 (ALDP105W): 7.2 x 20.5 mm
      W1  (W5500 Lite): 23.0 x 18.0 mm
      MB1 (MikroBUS): 25.0 x 19.0 mm
    """
    return [
        # --- TOP EDGE (LV ACCESS & TERMINALS) ---
        ("W1",  "W5500_Lite",       17.0, 14.0, 23.0, 18.0, 0,  "mod", "RJ45 top"),
        ("J6",  "microSD",          36.5, 11.0, 13.0, 13.0, 0,  "mod", "Card top"),
        # Visible Status LED row (front/top ventilation zone)
        ("D2",  "3V3",              47.0,  6.5,  3.2,  1.6, 0,  "led", ""),
        ("D3",  "5V",               51.5,  6.5,  3.2,  1.6, 0,  "led", ""),
        ("D4",  "TX",               56.0,  6.5,  3.2,  1.6, 0,  "led", ""),
        ("D5",  "RX",               60.5,  6.5,  3.2,  1.6, 0,  "led", ""),
        ("D7",  "RLY1",             65.0,  6.5,  3.2,  1.6, 0,  "led", ""),
        ("D6",  "RLY2",             69.5,  6.5,  3.2,  1.6, 0,  "led", ""),
        ("R26", "560E",             47.0, 10.5,  3.2,  1.6, 90, "smd", ""),
        ("R27", "560E",             51.5, 10.5,  3.2,  1.6, 90, "smd", ""),
        ("R31", "560E",             56.0, 10.5,  3.2,  1.6, 90, "smd", ""),
        ("R32", "560E",             60.5, 10.5,  3.2,  1.6, 90, "smd", ""),
        ("R33", "560E",             65.0, 10.5,  3.2,  1.6, 90, "smd", ""),
        ("R6",  "560E",             69.5, 10.5,  3.2,  1.6, 90, "smd", ""),
        ("R45", "100E",             56.0, 14.5,  3.2,  1.6, 0,  "smd", ""),
        ("Q5",  "BSS84",            61.0, 14.5,  3.0,  2.5, 0,  "smd", ""),

        # J2 RS-485 snapped EXACTLY to MD-105 top terminal grid (pins x=84, 89; y=8.6)
        ("J2",  "1757242_RS485",    86.5,  8.6, 10.0,  8.0, 0,  "tb",  "Grid 84/89"),
        ("D1",  "SM712-02HTG",      86.5, 16.0,  3.0,  2.5, 0,  "smd", ""),
        ("X1",  "10E",              81.5, 19.0,  2.2,  1.3, 0,  "smd", ""),
        ("X2",  "10E",              91.0, 19.0,  2.2,  1.3, 0,  "smd", ""),
        ("R1",  "680E",             80.0, 22.2,  3.2,  1.6, 0,  "smd", ""),
        ("R43", "680E",             92.0, 22.2,  3.2,  1.6, 0,  "smd", ""),
        ("R3",  "120E",             86.0, 22.2,  3.2,  1.6, 0,  "smd", ""),
        ("U2",  "THVD1400DR",       86.0, 28.0,  5.0,  6.2, 0,  "ic",  ""),
        ("C17", "10uF",             79.5, 27.0,  3.2,  1.6, 90, "smd", ""),
        ("C18", "100nF",            79.5, 31.2,  3.2,  1.6, 90, "smd", ""),
        ("C19", "100nF",            91.8, 28.0,  3.2,  1.6, 90, "smd", ""),
        ("R15", "10K",              91.8, 32.0,  3.2,  1.6, 0,  "smd", ""),
        ("R16", "22E",              81.5, 34.0,  3.2,  1.6, 0,  "smd", ""),
        ("R17", "22E",              86.5, 34.0,  3.2,  1.6, 0,  "smd", ""),
        ("R28", "10K",              92.0, 35.8,  3.2,  1.6, 0,  "smd", ""),
        ("R2",  "10K",              81.5, 37.2,  3.2,  1.6, 0,  "smd", ""),

        # --- MIKROBUS SOCKET & SPI PASSIVES (center-top, ABOVE PS1!) ---
        ("MB1", "MikroBUS_MB1",     54.0, 28.0, 25.0, 19.0, 0,  "mod", "Click socket"),
        ("C4",  "10uF",             32.0, 20.5,  3.2,  1.6, 0,  "smd", ""),
        ("C5",  "10uF",             36.0, 20.5,  3.2,  1.6, 0,  "smd", ""),
        ("C6",  "100nF",            39.8, 20.5,  3.2,  1.6, 0,  "smd", ""),
        ("R7",  "10K",              32.0, 23.0,  3.2,  1.6, 0,  "smd", ""),
        ("C7",  "10uF",             36.0, 23.0,  3.2,  1.6, 0,  "smd", ""),
        ("C8",  "100nF",            39.8, 23.0,  3.2,  1.6, 0,  "smd", ""),
        ("R41", "10K",              32.0, 25.5,  3.2,  1.6, 0,  "smd", ""),
        ("R9",  "10K",              36.0, 25.5,  3.2,  1.6, 0,  "smd", ""),
        ("R10", "10K",              39.8, 25.5,  3.2,  1.6, 0,  "smd", ""),
        ("R11", "10K",              32.0, 28.0,  3.2,  1.6, 0,  "smd", ""),
        ("C23", "10uF",             70.0, 20.5,  3.2,  1.6, 90, "smd", ""),
        ("C24", "100nF",            70.0, 24.5,  3.2,  1.6, 90, "smd", ""),
        ("C25", "10uF",             70.0, 28.5,  3.2,  1.6, 90, "smd", ""),
        ("C26", "100nF",            70.0, 32.5,  3.2,  1.6, 90, "smd", ""),

        # --- LEFT-MIDDLE: ESP32-WROOM-32UE-N4 + LDOs + EN/BOOT ---
        ("U1",  "ESP32-WROOM-32UE", 15.0, 36.0, 18.0, 19.2, 0,  "mod", "IPEX left"),
        ("C1",  "10uF",             27.0, 29.0,  3.2,  1.6, 0,  "smd", ""),
        ("C2",  "10uF",             27.0, 31.8,  3.2,  1.6, 0,  "smd", ""),
        ("C15", "10uF",             27.0, 34.6,  3.2,  1.6, 0,  "smd", ""),
        ("C16", "10uF",             27.0, 37.4,  3.2,  1.6, 0,  "smd", ""),
        ("C3",  "100nF",            27.0, 40.2,  3.2,  1.6, 0,  "smd", ""),
        ("R20", "4.7K",             27.0, 43.0,  3.2,  1.6, 0,  "smd", ""),
        ("R21", "4.7K",             27.0, 45.8,  3.2,  1.6, 0,  "smd", ""),
        ("S1",  "BOOT",             32.5, 32.5,  5.5,  5.5, 0,  "sw",  ""),
        ("S2",  "RESET",            32.5, 39.5,  5.5,  5.5, 0,  "sw",  ""),
        ("R18", "10K",              32.5, 44.5,  3.2,  1.6, 0,  "smd", ""),
        ("R19", "10K",              32.5, 47.0,  3.2,  1.6, 0,  "smd", ""),
        ("C20", "1uF",              27.0, 48.3,  3.2,  1.6, 0,  "smd", ""),

        # Dual 3.3V LDOs (above HV isolation slot on left)
        ("C11", "10uF_Tant",         6.5, 53.5,  3.5,  4.5, 0,  "cap", ""),
        ("U4",  "LM1117-3.3",       13.0, 53.5,  6.7,  7.0, 0,  "ic",  "Main 3.3V"),
        ("C12", "10uF_Tant",        19.5, 53.5,  3.5,  4.5, 0,  "cap", ""),
        ("C13", "10uF_Tant",        24.5, 53.5,  3.5,  4.5, 0,  "cap", ""),
        ("U5",  "LM1117-3.3",       30.5, 53.5,  6.7,  7.0, 0,  "ic",  "MK 3.3V"),
        ("C14", "10uF_Tant",        36.2, 53.5,  3.5,  4.5, 0,  "cap", ""),

        # --- CENTER: TRUE 32.0 x 56.0 mm HLK-20M05 (PS1) ---
        # DC (+5V / GND) at TOP (y=39), AC (L/N) at BOTTOM (y=95)
        ("PS1", "HLK-20M05",        55.0, 67.0, 32.0, 56.0, 0,  "hv_ps", "TRUE 32x56mm"),

        # 5V bulk + ceramic + TVS right above PS1 DC output
        ("C10", "220uF_16V",        75.5, 42.5,  7.6,  7.6, 0,  "cap", "5V bulk"),
        ("C27", "100nF",            75.5, 48.2,  3.2,  1.6, 90, "smd", ""),
        ("D8",  "SA5.5A",           75.5, 53.5,  3.6,  8.0, 90, "tht", "5V TVS"),

        # Programming header J1
        ("J1",  "UART_1x06",        75.0, 27.5,  2.54, 15.24, 0, "hdr", "Prog hdr"),

        # --- RIGHT-MIDDLE: RELAY DRIVERS (LV, above isolation slot y=62.5) ---
        ("Q4",  "PC817-B",          85.8, 42.5,  6.5,  4.6, 0,  "ic",  "RLY1 opto"),
        ("Q3",  "PC817-B",          94.5, 42.5,  6.5,  4.6, 0,  "ic",  "RLY2 opto"),
        ("Q1",  "BC33725TA",        85.5, 48.5,  4.6,  3.6, 0,  "smd", ""),
        ("Q2",  "BC33725TA",        94.2, 48.5,  4.6,  3.6, 0,  "smd", ""),
        ("R25", "1K",               81.2, 46.5,  3.2,  1.6, 90, "smd", ""),
        ("R24", "1K",               98.8, 46.5,  3.2,  1.6, 90, "smd", ""),
        ("R4",  "1K",               81.2, 51.0,  3.2,  1.6, 90, "smd", ""),
        ("R5",  "1K",               98.8, 51.0,  3.2,  1.6, 90, "smd", ""),
        ("R22", "1K",               85.5, 52.8,  3.2,  1.6, 0,  "smd", ""),
        ("R23", "1K",               94.2, 52.8,  3.2,  1.6, 0,  "smd", ""),
        ("CR1", "1N4007G-T",        84.5, 57.5,  9.0,  2.8, 0,  "tht", ""),
        ("CR2", "1N4007G-T",        95.0, 57.5,  9.0,  2.8, 0,  "tht", ""),

        # --- BOTTOM HIGH-VOLTAGE ZONE (y = 63..108) ---
        # Mains 230VAC entry (bottom-left, clears H2 at 4.5, 76.5 and notch at y=79.7..93.1!)
        ("F1",  "MC000830_T1A",     14.0, 74.0,  9.5, 20.0, 0,  "hv",  "T1A 250V SB"),
        ("R44", "1M_Bleeder",       25.0, 66.0,  6.0,  2.8, 0,  "hv",  ""),
        ("C9",  "0.1uF_X2",         25.0, 76.5,  6.0, 15.0, 90, "hv",  "275VAC X2"),
        ("RV1", "MOV-10D561KTR",    25.0, 89.5,  5.0, 10.0, 90, "hv",  ""),
        ("L1",  "RC112-0.5-10M",    33.5, 84.0, 10.0, 12.0, 0,  "hv",  "CM Choke"),
        # J5 AC IN snapped EXACTLY to MD-105 bottom terminal grid (x=14, 19; y=99.4)
        ("J5",  "282836-2_AC_IN",   16.5, 99.4, 10.0,  8.0, 0,  "tb",  "Grid 14/19"),

        # Relays K1 & K2 (ALDP105W, TRUE 7.2 x 20.5 mm!) + manual override SW1/SW2 + J3/J4
        ("K1",  "ALDP105W",         81.5, 77.5,  7.2, 20.5, 0,  "rly", "5A 250VAC"),
        ("K2",  "ALDP105W",         91.5, 77.5,  7.2, 20.5, 0,  "rly", "5A 250VAC"),
        ("SW1", "OS102011",         74.8, 77.5,  4.2,  8.6, 0,  "sw",  "OVR1"),
        ("SW2", "OS102011",         97.8, 77.5,  4.2,  8.6, 0,  "sw",  "OVR2"),
        # J3 & J4 snapped EXACTLY to MD-105 bottom terminal grid (x=79/84, 89/94; y=99.4)
        ("J3",  "282836-2_RLY1",    81.5, 99.4, 10.0,  8.0, 0,  "tb",  "Grid 79/84"),
        ("J4",  "282836-2_RLY2",    91.5, 99.4, 10.0,  8.0, 0,  "tb",  "Grid 89/94"),
    ]


def check_overlaps(items):
    overlaps = []
    for i in range(len(items)):
        r1, _, x1, y1, w1, h1, *_ = items[i]
        a_l, a_r, a_t, a_b = x1 - w1/2, x1 + w1/2, y1 - h1/2, y1 + h1/2
        for j in range(i + 1, len(items)):
            r2, _, x2, y2, w2, h2, *_ = items[j]
            b_l, b_r, b_t, b_b = x2 - w2/2, x2 + w2/2, y2 - h2/2, y2 + h2/2
            if a_l < b_r and a_r > b_l and a_t < b_b and a_b > b_t:
                overlaps.append((r1, r2))
    # Also check mounting holes!
    for hname, hx, hy, hdia in MOUNT_HOLES:
        hr = hdia / 2 + 0.8
        for r, _, x, y, w, h, *_ in items:
            if (x - w/2) < (hx + hr) and (x + w/2) > (hx - hr) and (y - h/2) < (hy + hr) and (y + h/2) > (hy - hr):
                overlaps.append((hname, r))
    return overlaps


def rect_lines(x1, y1, x2, y2, layer, width=0.15):
    pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)]
    return [
        f'    (fp_line (start {f(ax)} {f(ay)}) (end {f(bx)} {f(by)}) (stroke (width {f(width)}) (type solid)) (layer "{layer}") (tstamp {uid()}))'
        for (ax, ay), (bx, by) in zip(pts, pts[1:])
    ]


def isolation_slot(x1, y1, x2, y2, slot_w=1.5):
    hw = slot_w / 2.0
    return [
        f'  (gr_line (start {f(OX+x1)} {f(OY+y1-hw)}) (end {f(OX+x2)} {f(OY+y1-hw)}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (tstamp {uid()}))',
        f'  (gr_line (start {f(OX+x1)} {f(OY+y1+hw)}) (end {f(OX+x2)} {f(OY+y1+hw)}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (tstamp {uid()}))',
        f'  (gr_arc (start {f(OX+x1)} {f(OY+y1+hw)}) (mid {f(OX+x1-hw)} {f(OY+y1)}) (end {f(OX+x1)} {f(OY+y1-hw)}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (tstamp {uid()}))',
        f'  (gr_arc (start {f(OX+x2)} {f(OY+y1-hw)}) (mid {f(OX+x2+hw)} {f(OY+y1)}) (end {f(OX+x2)} {f(OY+y1+hw)}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (tstamp {uid()}))',
    ]


def make_footprint(ref, val, cx, cy, w, h, rot, kind, note):
    hw, hh = w / 2.0, h / 2.0
    px, py = OX + cx, OY + cy
    lines = [
        f'  (footprint "IOT_Gateway:{kind}" (layer "F.Cu") (tstamp {uid()})',
        f'    (at {f(px)} {f(py)})',
        f'    (fp_text reference {q(ref)} (at 0 {f(-hh - 1.0 if hh < 4 else 0)} unlocked) (layer "F.SilkS")',
        f'      (effects (font (size 1 1) (thickness 0.15))) (tstamp {uid()}))',
        f'    (fp_text value {q(val)} (at 0 {f(hh + 1.1)} unlocked) (layer "F.Fab")',
        f'      (effects (font (size 0.8 0.8) (thickness 0.12))) (tstamp {uid()}))',
    ]
    lines.extend(rect_lines(-hw, -hh, hw, hh, "F.SilkS", 0.15))
    lines.extend(rect_lines(-hw - 0.3, -hh - 0.3, hw + 0.3, hh + 0.3, "F.CrtYd", 0.05))
    if kind == "tb":
        for i, dx in enumerate([-2.5, 2.5]):
            lines.append(f'    (pad "{i+1}" thru_hole circle (at {f(dx)} 0) (size 2.8 2.8) (drill 1.3) (layers "*.Cu" "*.Mask") (tstamp {uid()}))')
    elif kind == "rly":
        for idx, (dx, dy) in enumerate([(-2.0, -7.5), (2.0, -7.5), (-2.0, 5.5), (2.0, 7.5)]):
            lines.append(f'    (pad "{idx+1}" thru_hole rect (at {f(dx)} {f(dy)}) (size 2.2 2.2) (drill 1.1) (layers "*.Cu" "*.Mask") (tstamp {uid()}))')
    elif kind == "hdr":
        for i in range(6):
            dy = -6.35 + i * 2.54
            lines.append(f'    (pad "{i+1}" thru_hole circle (at 0 {f(dy)}) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask") (tstamp {uid()}))')
    elif kind in ("smd", "led"):
        dx = max(1.0, hw * 0.65)
        lines.append(f'    (pad "1" smd roundrect (at {f(-dx)} 0) (size 1.0 1.2) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25) (tstamp {uid()}))')
        lines.append(f'    (pad "2" smd roundrect (at {f(dx)} 0) (size 1.0 1.2) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25) (tstamp {uid()}))')
    elif kind == "hv_ps":
        # HLK-20M05 32x56mm pin pattern (AC bottom, DC top)
        for idx, (dx, dy) in enumerate([(-6.0, 24.5), (6.0, 24.5), (-6.0, -24.5), (6.0, -24.5)]):
            lines.append(f'    (pad "{idx+1}" thru_hole circle (at {f(dx)} {f(dy)}) (size 2.8 2.8) (drill 1.3) (layers "*.Cu" "*.Mask") (tstamp {uid()}))')
    elif kind == "hv":
        lines.append(f'    (pad "1" thru_hole circle (at 0 {f(-hh*0.55)}) (size 2.2 2.2) (drill 1.0) (layers "*.Cu" "*.Mask") (tstamp {uid()}))')
        lines.append(f'    (pad "2" thru_hole circle (at 0 {f(hh*0.55)}) (size 2.2 2.2) (drill 1.0) (layers "*.Cu" "*.Mask") (tstamp {uid()}))')
    lines.append('  )')
    return "\n".join(lines)


def write_kicad_pcb(items):
    lines = [
        '(kicad_pcb (version 20221018) (generator pcbnew)',
        '  (general (thickness 1.6))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "IoT Gateway PCB - Exact Gaurang MD-105 Base PCB (103x108mm)")',
        '    (date "2026-12-28")',
        '    (rev "2.1 - Exact MD-105 DXF")',
        '    (comment 1 "Outline, notches & 2x dia 3mm holes extracted directly from MD-105.dxf")',
        '    (comment 2 "2-layer 1.6mm FR4, 2oz copper (PCB Power rules: 0.20mm min spacing)")',
        '    (comment 3 "HLK-20M05 (PS1) true 32x56mm | Relays ALDP105W true 7.2x20.5mm")',
        '  )',
        '  (layers',
        '    (0 "F.Cu" signal)',
        '    (31 "B.Cu" signal)',
        '    (32 "B.Adhes" user "B.Paste")',
        '    (33 "F.Adhes" user "F.Paste")',
        '    (34 "B.Paste" user)',
        '    (35 "F.Paste" user)',
        '    (36 "B.SilkS" user "B.Silkscreen")',
        '    (37 "F.SilkS" user "F.Silkscreen")',
        '    (38 "B.Mask" user)',
        '    (39 "F.Mask" user)',
        '    (40 "Dwgs.User" user "User.Drawings")',
        '    (41 "Cmts.User" user "User.Comments")',
        '    (42 "Eco1.User" user "User.Eco1")',
        '    (43 "Eco2.User" user "User.Eco2")',
        '    (44 "Edge.Cuts" user)',
        '    (45 "Margin" user)',
        '    (46 "B.CrtYd" user "B.Courtyard")',
        '    (47 "F.CrtYd" user "F.Courtyard")',
        '    (48 "B.Fab" user)',
        '    (49 "F.Fab" user)',
        '  )',
        '  (setup',
        '    (stackup',
        '      (layer "F.SilkS" (type "Top Silk Screen"))',
        '      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))',
        '      (layer "F.Cu" (type "copper") (thickness 0.07))',
        '      (layer "dielectric 1" (type "core") (thickness 1.44) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))',
        '      (layer "B.Cu" (type "copper") (thickness 0.07))',
        '      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))',
        '      (layer "B.SilkS" (type "Bottom Silk Screen"))',
        '      (copper_finish "HASL with lead")',
        '      (dielectric_constraints no)',
        '    )',
        '    (pad_to_mask_clearance 0.05)',
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000))',
        '  )',
        '  (net 0 "")',
    ]

    # Exact MD-105 Edge.Cuts polygon
    for (x1, y1), (x2, y2) in zip(OUTLINE_PTS, OUTLINE_PTS[1:]):
        lines.append(f'  (gr_line (start {f(OX+x1)} {f(OY+y1)}) (end {f(OX+x2)} {f(OY+y2)}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (tstamp {uid()}))')

    # Clean horizontal isolation slots (ZERO relay overlap!)
    lines.extend(isolation_slot(6.0, 61.5, 36.0, 61.5, 1.5))
    lines.extend(isolation_slot(76.0, 62.5, 96.0, 62.5, 1.5))

    # Exact MD-105 Mounting Holes (diagonal, dia 3.00mm)
    for hname, hx, hy, hdia in MOUNT_HOLES:
        lines.append(
            f'  (footprint "MountingHole:MD105_3mm" (layer "F.Cu") (tstamp {uid()}) (at {f(OX+hx)} {f(OY+hy)}) '
            f'(fp_text reference "{hname}" (at 0 -2.8) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))) (tstamp {uid()})) '
            f'(pad "" np_thru_hole circle (at 0 0) (size {f(hdia)} {f(hdia)}) (drill {f(hdia)}) (layers "*.Cu" "*.Mask") (tstamp {uid()})))'
        )

    # Terminal grid reference markers on Dwgs.User
    for tx in TERM_XS:
        for ty in TERM_TOP_YS + TERM_BOT_YS:
            lines.append(
                f'  (gr_circle (center {f(OX+tx)} {f(OY+ty)}) (end {f(OX+tx+1.0)} {f(OY+ty)}) '
                f'(stroke (width 0.1) (type solid)) (layer "Dwgs.User") (tstamp {uid()}))'
            )

    lines.append(f'  (gr_text "EXACT GAURANG MD-105 BASE PCB: 103.00 x 108.00 mm (from MD-105.dxf)" (at {f(OX+51.5)} {f(OY-4.5)}) (layer "Cmts.User") (tstamp {uid()}) (effects (font (size 1.6 1.6) (thickness 0.2))))')
    lines.append(f'  (gr_text "TOP: LV (W5500, microSD, LEDs, RS-485 J2 on grid 84/89)" (at {f(OX+51.5)} {f(OY-1.8)}) (layer "Cmts.User") (tstamp {uid()}) (effects (font (size 1.2 1.2) (thickness 0.18))))')
    lines.append(f'  (gr_text "BOTTOM: HV (230VAC J5 on 14/19 | PS1 32x56mm | RLY1/2 J3/J4 on 79/84, 89/94)" (at {f(OX+51.5)} {f(OY+111.0)}) (layer "Cmts.User") (tstamp {uid()}) (effects (font (size 1.2 1.2) (thickness 0.18))))')

    for item in items:
        lines.append(make_footprint(*item))

    lines.append(')')
    pcb_path = os.path.join(OUT_DIR, "IOT_GATEWAY.kicad_pcb")
    with open(pcb_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("Wrote:", pcb_path)


def render_png(items):
    SCALE = 15
    MX, MY = 12, 16
    W, H = int((BW + 2 * MX) * SCALE), int((BH + 2 * MY) * SCALE)
    tx = lambda x: int((x + MX) * SCALE)
    ty = lambda y: int((y + MY) * SCALE)

    img = Image.new("RGB", (W, H), (22, 26, 32))
    draw = ImageDraw.Draw(img)

    def gf(sz, bold=False):
        p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        return ImageFont.truetype(p, sz)

    f_title, f_sub, f_zone = gf(28, True), gf(18, False), gf(16, True)
    f_ref, f_sm, f_val = gf(14, True), gf(10, True), gf(11, False)

    # Exact MD-105 PCB polygon (green soldermask + gold Edge.Cuts)
    poly = [(tx(x), ty(y)) for x, y in OUTLINE_PTS]
    draw.polygon(poly, fill=(18, 74, 48), outline=(245, 208, 66))
    draw.line(poly, fill=(245, 208, 66), width=4)

    # Subtle HV tint overlay
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rectangle([tx(3), ty(62.5), tx(38), ty(105)], fill=(205, 45, 35, 40))
    od.rectangle([tx(38), ty(38), tx(72), ty(96)], fill=(205, 45, 35, 30))
    od.rectangle([tx(72), ty(63.5), tx(100), ty(105)], fill=(205, 45, 35, 40))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    draw = ImageDraw.Draw(img)

    # Terminal grid reference holes (20 top + 20 bottom)
    for x in TERM_XS:
        for y in TERM_TOP_YS + TERM_BOT_YS:
            r = int(0.85 * SCALE)
            draw.ellipse([tx(x)-r, ty(y)-r, tx(x)+r, ty(y)+r], outline=(110, 165, 130), width=1)

    # Isolation slots
    for sx1, sy, sx2 in [(6.0, 61.5, 36.0), (76.0, 62.5, 96.0)]:
        r = int(0.75 * SCALE)
        draw.rounded_rectangle([tx(sx1)-r, ty(sy)-r, tx(sx2)+r, ty(sy)+r], radius=r, fill=(10, 12, 16), outline=(255, 220, 80), width=2)
        draw.text((tx((sx1+sx2)/2), ty(sy)), "ISOLATION SLOT", fill=(255, 225, 100), font=f_sm, anchor="mm")

    # Exact MD-105 Mounting Holes (2x diagonal, dia 3.0mm)
    for hname, hx, hy, hdia in MOUNT_HOLES:
        r = int(hdia / 2 * SCALE)
        ro = int((hdia / 2 + 1.0) * SCALE)
        draw.ellipse([tx(hx)-ro, ty(hy)-ro, tx(hx)+ro, ty(hy)+ro], fill=(200, 160, 75))
        draw.ellipse([tx(hx)-r, ty(hy)-r, tx(hx)+r, ty(hy)+r], fill=(12, 14, 18))
        draw.text((tx(hx), ty(hy) - ro - 12), f"{hname} Ø3", fill=(255, 235, 150), font=f_sm, anchor="mm")

    COLORS = {
        "mod":   ((38, 62, 110),  (130, 185, 255)),
        "tb":    ((46, 125, 75),  (150, 240, 175)),
        "led":   ((180, 140, 30), (255, 230, 110)),
        "smd":   ((55, 62, 72),   (185, 195, 210)),
        "ic":    ((42, 46, 56),   (220, 225, 235)),
        "cap":   ((35, 95, 120),  (125, 220, 250)),
        "sw":    ((120, 75, 130), (235, 175, 250)),
        "hdr":   ((70, 70, 80),   (210, 215, 225)),
        "tht":   ((85, 80, 70),   (220, 205, 180)),
        "hv":    ((145, 55, 45),  (255, 170, 150)),
        "hv_ps": ((115, 38, 38),  (255, 145, 135)),
        "rly":   ((135, 65, 30),  (255, 195, 130)),
    }

    for ref, val, cx, cy, w, h, rot, kind, note in items:
        fill, out = COLORS[kind]
        x1, y1, x2, y2 = tx(cx - w/2), ty(cy - h/2), tx(cx + w/2), ty(cy + h/2)
        draw.rectangle([x1, y1, x2, y2], fill=fill, outline=out, width=2)
        if kind == "tb":
            for dx in [-2.5, 2.5]:
                pr, hr = int(1.25*SCALE), int(0.55*SCALE)
                draw.ellipse([tx(cx+dx)-pr, ty(cy)-pr, tx(cx+dx)+pr, ty(cy)+pr], fill=(220, 185, 110))
                draw.ellipse([tx(cx+dx)-hr, ty(cy)-hr, tx(cx+dx)+hr, ty(cy)+hr], fill=(20, 20, 22))
        elif kind == "hv_ps":
            for dx, dy in [(-6.0, 24.5), (6.0, 24.5), (-6.0, -24.5), (6.0, -24.5)]:
                pr, hr = int(1.3*SCALE), int(0.6*SCALE)
                draw.ellipse([tx(cx+dx)-pr, ty(cy+dy)-pr, tx(cx+dx)+pr, ty(cy+dy)+pr], fill=(220, 185, 110))
                draw.ellipse([tx(cx+dx)-hr, ty(cy+dy)-hr, tx(cx+dx)+hr, ty(cy+dy)+hr], fill=(20, 20, 22))
            draw.text((tx(cx), ty(cy - 21.0)), "DC +5V / GND", fill=(130, 230, 255), font=f_sm, anchor="mm")
            draw.text((tx(cx), ty(cy + 21.0)), "AC L / N (230V)", fill=(255, 170, 145), font=f_sm, anchor="mm")
        elif kind == "rly":
            for dx, dy in [(-2.0, -7.5), (2.0, -7.5), (-2.0, 5.5), (2.0, 7.5)]:
                pr = int(0.85*SCALE)
                draw.rectangle([tx(cx+dx)-pr, ty(cy+dy)-pr, tx(cx+dx)+pr, ty(cy+dy)+pr], fill=(220, 185, 110))
        elif kind == "hdr":
            for k in range(6):
                dy = -6.35 + k * 2.54
                pr, hr = int(0.75*SCALE), int(0.35*SCALE)
                draw.ellipse([tx(cx)-pr, ty(cy+dy)-pr, tx(cx)+pr, ty(cy+dy)+pr], fill=(220, 185, 110))
                draw.ellipse([tx(cx)-hr, ty(cy+dy)-hr, tx(cx)+hr, ty(cy+dy)+hr], fill=(20, 20, 22))

        if (w >= 7 and h >= 7) or kind in ("mod", "hv_ps", "rly", "tb"):
            draw.text((tx(cx), ty(cy) - 8), ref, fill=(255, 255, 255), font=f_ref, anchor="mm")
            if kind != "rly":
                draw.text((tx(cx), ty(cy) + 10), val[:16], fill=(225, 235, 245), font=f_val, anchor="mm")
        else:
            draw.text((tx(cx), ty(cy)), ref, fill=(255, 255, 255), font=f_sm, anchor="mm")

    draw.text((W//2, 34), "IoT Gateway PCB  —  EXACT Gaurang MD-105 Base PCB (103.00 x 108.00 mm)", fill=(245, 248, 255), font=f_title, anchor="mm")
    draw.text((W//2, 66), "Outline, 4x Notches & 2x Ø3mm Holes from MD-105.dxf  |  TRUE PS1 32x56mm & K1/K2 7.2x20.5mm  |  0 Overlaps", fill=(170, 205, 230), font=f_sub, anchor="mm")
    draw.text((W//2, ty(-4.5)), "TOP EDGE:  W5500 RJ45  |  microSD  |  LEDs (D2-D7)  |  J2 RS-485 (Terminal Grid x=84/89mm)", fill=(115, 215, 255), font=f_zone, anchor="mm")
    draw.text((W//2, ty(112.5)), "BOTTOM EDGE:  J5 230VAC (x=14/19)  |  PS1 HLK-20M05 (32x56mm)  |  J3/J4 Relays (x=79/84, 89/94)", fill=(255, 145, 125), font=f_zone, anchor="mm")
    draw.text((tx(108.5), ty(54)), "108\nmm", fill=(245, 208, 66), font=f_ref, anchor="mm")
    draw.text((tx(51.5), ty(117.5)), "103.00 mm (Base PCB Width)", fill=(245, 208, 66), font=f_sub, anchor="mm")

    p1 = os.path.join(ART_DIR, "IOT_GATEWAY_PCB_Layout.png")
    p2 = os.path.join(OUT_DIR, "IOT_GATEWAY_PCB_Layout.png")
    img.save(p1, "PNG")
    img.save(p2, "PNG")
    print("Saved PNG:", p1, img.size)


if __name__ == "__main__":
    items = build_exact_placements()
    ov = check_overlaps(items)
    print(f"Total placed parts: {len(items)}, Overlaps (incl. H1/H2): {len(ov)}")
    for a, b in ov:
        print(f"  OVERLAP: {a} <-> {b}")
    write_kicad_pcb(items)
    render_png(items)
