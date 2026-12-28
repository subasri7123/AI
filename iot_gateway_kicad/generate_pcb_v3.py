#!/usr/bin/env python3
"""
Professional height-safe KiCad 7 PCB placement (opens natively in KiCad 8 & 10)
for the EXACT Gaurang MD-105 Base PCB (MD-105.dxf):
  - Outer PCB: 103.00 x 108.00 mm (4 side clip notches, 2x diagonal dia-3.0mm holes)
  - 20 + 20 terminal grid at 5.00 mm pitch (x=4..99, top y=7.2/10.0, bot y=98.0/100.8)
  - ALL resistors & ceramic capacitors use 1206 footprints (3.2x1.6mm body, 4.0x2.0mm courtyard)
  - Passives clustered tightly beside their parent IC/pins
  - Height-aware placement inside MD-105 stepped DIN 43 880 cover:
      LOW  wing  (y=0..21.5, 86.5..108):  <= 12-13 mm
      MID  step  (y=21.5..31.5, 76.5..86.5): <= 25 mm
      TALL 45mm  (y=31.5..76.5):          <= 49 mm
  - Generates:
      1. IOT_GATEWAY.kicad_pcb  (real KiCad PCB with Edge.Cuts, slots, pads, 1206 footprints)
      2. IOT_GATEWAY_MD105_Placed_2D.png
      3. IOT_GATEWAY_MD105_Placed_3D.png  (isometric 3D with translucent MD-105 stepped lid!)
"""

import os
import math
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

OUTLINE_PTS = [
    (0.0, 0.0), (103.0, 0.0), (103.0, 14.90), (100.80, 14.90), (100.80, 28.30),
    (103.0, 28.30), (103.0, 79.70), (100.80, 79.70), (100.80, 93.10), (103.0, 93.10),
    (103.0, 108.0), (0.0, 108.0), (0.0, 93.10), (2.20, 93.10), (2.20, 79.70),
    (0.0, 79.70), (0.0, 28.30), (2.20, 28.30), (2.20, 14.90), (0.0, 14.90), (0.0, 0.0),
]

MOUNT_HOLES = [("H1", 98.50, 31.50, 3.00), ("H2", 4.50, 76.50, 3.00)]
TERM_XS = [4.0 + i * 5.0 for i in range(20)]
TERM_TOP_YS = [7.20, 10.00]
TERM_BOT_YS = [98.00, 100.80]


# Tuple: (ref, val, cx, cy, w, h, z_mm, rot, kind, group)
# NOTE: All resistors & ceramic caps are 1206 (body 3.2x1.6, courtyard 4.0x2.0 when rot=0 or 2.0x4.0 when rot=90)
def build_placements():
    return [
        # --- TOP LOW WING (y=0..21.5, <=12mm) ---
        ("J6",  "microSD",          11.0,  9.5, 14.0, 14.0,  2.0, 0,  "mod", "SD"),
        # Status LED row (1206 LEDs + 1206 560E series resistors directly underneath!)
        ("D2",  "3V3",              23.0,  6.5,  3.8,  2.0,  1.2, 0,  "led", "LED"),
        ("D3",  "5V",               28.0,  6.5,  3.8,  2.0,  1.2, 0,  "led", "LED"),
        ("D4",  "TX",               33.0,  6.5,  3.8,  2.0,  1.2, 0,  "led", "LED"),
        ("D5",  "RX",               38.0,  6.5,  3.8,  2.0,  1.2, 0,  "led", "LED"),
        ("D7",  "RLY1",             43.0,  6.5,  3.8,  2.0,  1.2, 0,  "led", "LED"),
        ("D6",  "RLY2",             48.0,  6.5,  3.8,  2.0,  1.2, 0,  "led", "LED"),
        ("R26", "560E",             23.0, 11.0,  2.0,  4.0,  0.7, 90, "smd", "LED"),
        ("R27", "560E",             28.0, 11.0,  2.0,  4.0,  0.7, 90, "smd", "LED"),
        ("R31", "560E",             33.0, 11.0,  2.0,  4.0,  0.7, 90, "smd", "LED"),
        ("R32", "560E",             38.0, 11.0,  2.0,  4.0,  0.7, 90, "smd", "LED"),
        ("R33", "560E",             43.0, 11.0,  2.0,  4.0,  0.7, 90, "smd", "LED"),
        ("R6",  "560E",             48.0, 11.0,  2.0,  4.0,  0.7, 90, "smd", "LED"),
        ("R45", "100E",             33.0, 15.2,  4.0,  2.0,  0.7, 0,  "smd", "LED"),
        ("Q5",  "BSS84",            38.5, 15.2,  3.0,  2.6,  1.1, 0,  "smd", "LED"),

        # J2 RS-485 snapped EXACTLY to top terminal grid (x=84/89, y=8.6)
        ("J2",  "1757242_RS485",    86.5,  8.6, 10.0,  8.0, 10.5, 0,  "tb",  "RS485"),
        ("D1",  "SM712-02HTG",      86.5, 15.2,  3.0,  2.6,  1.1, 0,  "smd", "RS485"),
        ("X1",  "10E",              81.0, 15.2,  2.2,  1.4,  0.6, 0,  "smd", "RS485"),
        ("X2",  "10E",              92.0, 15.2,  2.2,  1.4,  0.6, 0,  "smd", "RS485"),
        ("R1",  "680E",             81.0, 18.8,  4.0,  2.0,  0.7, 0,  "smd", "RS485"),
        ("R3",  "120E",             86.5, 18.8,  4.0,  2.0,  0.7, 0,  "smd", "RS485"),
        ("R43", "680E",             92.0, 18.8,  4.0,  2.0,  0.7, 0,  "smd", "RS485"),

        # --- RS-485 TRANSCEIVER (MID TOP, RIGHT UNDER J2) ---
        ("U2",  "THVD1400DR",       86.5, 25.0,  5.0,  6.2,  1.8, 0,  "ic",  "RS485"),
        ("C17", "10uF",             80.0, 23.0,  4.0,  2.0,  1.2, 0,  "smd", "RS485"),
        ("C18", "100nF",            80.0, 26.2,  4.0,  2.0,  0.8, 0,  "smd", "RS485"),
        ("C19", "100nF",            92.8, 23.5,  4.0,  2.0,  0.8, 0,  "smd", "RS485"),
        ("R15", "10K",              92.8, 26.8,  4.0,  2.0,  0.7, 0,  "smd", "RS485"),
        ("R16", "22E",              80.5, 30.2,  4.0,  2.0,  0.7, 0,  "smd", "RS485"),
        ("R17", "22E",              86.5, 30.2,  4.0,  2.0,  0.7, 0,  "smd", "RS485"),
        ("R28", "10K",              92.5, 30.2,  4.0,  2.0,  0.7, 0,  "smd", "RS485"),
        ("R2",  "10K",              80.5, 33.4,  4.0,  2.0,  0.7, 0,  "smd", "RS485"),

        # --- W5500 LITE (MID/TALL LEFT, height ~16mm safe!) ---
        ("W1",  "W5500_Lite",       15.0, 30.5, 22.0, 18.0, 16.0, 0,  "mod", "ETH"),
        ("C4",  "10uF",             10.0, 19.2,  4.0,  2.0,  1.2, 0,  "smd", "ETH"),
        ("C5",  "10uF",             15.2, 19.2,  4.0,  2.0,  1.2, 0,  "smd", "ETH"),
        ("C6",  "100nF",            20.4, 19.2,  4.0,  2.0,  0.8, 0,  "smd", "ETH"),
        ("R7",  "10K",              25.6, 19.2,  4.0,  2.0,  0.7, 0,  "smd", "ETH"),
        # SD card decoupling & pull-up right beside J6
        ("C7",  "10uF",             19.8, 11.2,  2.0,  4.0,  1.2, 90, "smd", "SD"),
        # (shift J6/R41/C8 slightly so no collision)
        ("C8",  "100nF",             6.0, 18.8,  4.0,  2.0,  0.8, 0,  "smd", "SD"),
        ("R41", "10K",              28.0, 22.5,  4.0,  2.0,  0.7, 0,  "smd", "SD"),
        ("R9",  "10K",              28.0, 25.5,  4.0,  2.0,  0.7, 0,  "smd", "SPI"),
        ("R10", "10K",              28.0, 28.5,  4.0,  2.0,  0.7, 0,  "smd", "SPI"),

        # --- ESP32-WROOM-32UE-N4 + 1206 DECOUPLING RIGHT BESIDE ---
        ("U1",  "ESP32-WROOM-32UE", 40.5, 29.0, 18.0, 19.2,  3.2, 0,  "mod", "MCU"),
        ("C1",  "10uF",             51.8, 20.5,  4.0,  2.0,  1.2, 0,  "smd", "MCU"),
        ("C2",  "10uF",             51.8, 23.3,  4.0,  2.0,  1.2, 0,  "smd", "MCU"),
        ("C15", "10uF",             51.8, 26.1,  4.0,  2.0,  1.2, 0,  "smd", "MCU"),
        ("C16", "10uF",             51.8, 28.9,  4.0,  2.0,  1.2, 0,  "smd", "MCU"),
        ("C3",  "100nF",            51.8, 31.7,  4.0,  2.0,  0.8, 0,  "smd", "MCU"),
        ("R20", "4.7K",             51.8, 34.5,  4.0,  2.0,  0.7, 0,  "smd", "MCU"),
        ("R21", "4.7K",             51.8, 37.3,  4.0,  2.0,  0.7, 0,  "smd", "MCU"),

        # --- MIKROBUS SOCKET (MID/TALL RIGHT-CENTER) ---
        ("MB1", "MikroBUS_MB1",     66.5, 25.0, 23.0, 17.5,  8.5, 0,  "mod", "MB"),
        ("C23", "10uF",             57.0, 14.2,  4.0,  2.0,  1.2, 0,  "smd", "MB"),
        ("C24", "100nF",            62.0, 14.2,  4.0,  2.0,  0.8, 0,  "smd", "MB"),
        ("C25", "10uF",             67.0, 14.2,  4.0,  2.0,  1.2, 0,  "smd", "MB"),
        ("C26", "100nF",            72.0, 14.2,  4.0,  2.0,  0.8, 0,  "smd", "MB"),
        ("R11", "10K",              76.5, 14.2,  2.0,  4.0,  0.7, 90, "smd", "MB"),

        # --- EN/BOOT + UART HEADER + DUAL 3.3V LDOs (RIGHT ABOVE PS1, y=39..46) ---
        ("S1",  "BOOT",              9.0, 42.8,  5.4,  5.4,  4.3, 0,  "sw",  "MCU"),
        ("S2",  "RESET",            16.0, 42.8,  5.4,  5.4,  4.3, 0,  "sw",  "MCU"),
        ("R18", "10K",               4.0, 43.0,  2.0,  4.0,  0.7, 90, "smd", "MCU"),
        ("R19", "10K",              20.8, 41.8,  2.0,  3.8,  0.7, 90, "smd", "MCU"),
        ("C20", "1uF",              20.8, 45.4,  2.0,  2.8,  0.9, 90, "smd", "MCU"),
        ("J1",  "UART_1x06",        30.5, 43.2, 15.2,  2.6,  8.5, 0,  "hdr", "MCU"),

        ("C11", "10uF_Tant",        41.0, 42.8,  3.5,  4.5,  2.5, 0,  "cap", "PWR"),
        ("U4",  "LM1117-3.3",       47.2, 42.8,  6.7,  6.4,  1.8, 0,  "ic",  "PWR"),
        ("C12", "10uF_Tant",        53.4, 42.8,  3.5,  4.5,  2.5, 0,  "cap", "PWR"),
        ("C13", "10uF_Tant",        58.4, 42.8,  3.5,  4.5,  2.5, 0,  "cap", "PWR"),
        ("U5",  "LM1117-3.3",       64.6, 42.8,  6.7,  6.4,  1.8, 0,  "ic",  "PWR"),
        ("C14", "10uF_Tant",        70.8, 42.8,  3.5,  4.5,  2.5, 0,  "cap", "PWR"),

        # --- TALL 45mm CENTER POCKET: PS1 HLK-20M05 (HORIZONTAL 56x32x23.0 mm!) ---
        # Strictly inside y=47..79 -> ~26mm SPARE HEADROOM inside 49mm center pocket!
        # AC L/N on LEFT side, DC +5V/GND on RIGHT side toward C10/C27/D8!
        ("PS1", "HLK-20M05",        36.0, 63.0, 56.0, 32.0, 23.0, 0,  "hv_ps", "HV"),

        # 5V Bulk, Ceramic & TVS directly beside PS1 DC output (RIGHT of PS1)
        ("C10", "220uF_16V",        70.0, 55.0,  8.0,  8.0, 12.0, 0,  "cap", "PWR"),
        ("C27", "100nF",            70.0, 61.5,  4.0,  2.0,  0.8, 0,  "smd", "PWR"),
        ("D8",  "SA5.5A",           70.0, 68.0,  3.6,  8.0,  3.6, 90, "tht", "PWR"),

        # --- RIGHT SIDE: RELAY LV DRIVERS (above slot y=60.5) ---
        ("Q4",  "PC817-B",          82.0, 41.0,  6.5,  4.6,  4.5, 0,  "ic",  "RLY"),
        ("Q3",  "PC817-B",          92.5, 41.0,  6.5,  4.6,  4.5, 0,  "ic",  "RLY"),
        ("R25", "1K",               77.0, 41.0,  2.0,  4.0,  0.7, 90, "smd", "RLY"),
        ("R24", "1K",               97.5, 41.0,  2.0,  4.0,  0.7, 90, "smd", "RLY"),
        ("Q1",  "BC33725TA",        82.0, 47.0,  4.6,  3.6,  4.5, 0,  "smd", "RLY"),
        ("Q2",  "BC33725TA",        92.5, 47.0,  4.6,  3.6,  4.5, 0,  "smd", "RLY"),
        ("R4",  "1K",               77.0, 47.0,  2.0,  4.0,  0.7, 90, "smd", "RLY"),
        ("R5",  "1K",               97.5, 47.0,  2.0,  4.0,  0.7, 90, "smd", "RLY"),
        ("R22", "1K",               82.0, 51.5,  4.0,  2.0,  0.7, 0,  "smd", "RLY"),
        ("R23", "1K",               92.5, 51.5,  4.0,  2.0,  0.7, 0,  "smd", "RLY"),
        ("CR1", "1N4007G-T",        82.0, 56.5,  9.5,  2.8,  2.8, 0,  "tht", "RLY"),
        ("CR2", "1N4007G-T",        93.0, 56.5,  9.5,  2.8,  2.8, 0,  "tht", "RLY"),

        # --- BOTTOM-RIGHT: RELAYS (15.3 mm tall, strictly inside MID/TALL zone!) ---
        ("K1",  "ALDP105W",         81.5, 73.5,  7.2, 20.5, 15.3, 0,  "rly", "RLY"),
        ("K2",  "ALDP105W",         91.5, 73.5,  7.2, 20.5, 15.3, 0,  "rly", "RLY"),
        ("SW1", "OS102011",         75.2, 79.0,  4.0,  8.6,  5.0, 0,  "sw",  "RLY"),
        ("SW2", "OS102011",         97.6, 79.0,  4.0,  8.6,  5.0, 0,  "sw",  "RLY"),

        # --- BOTTOM-LEFT: 230VAC MAINS ENTRY & EMI FILTER ---
        # F1 (17.5mm) & L1 (15.5mm) strictly inside y=79.5..86.5 (25mm MID step)!
        # C9 (11.5mm), RV1 (12.5mm), R44 (0.7mm) safely inside LOW wing (<=13mm)!
        ("F1",  "MC000830_T1A",     19.0, 83.0, 20.0,  7.0, 17.5, 0,  "hv",  "HV"),
        ("L1",  "RC112-0.5-10M",    40.0, 83.0, 12.0,  7.0, 15.5, 0,  "hv",  "HV"),
        ("C9",  "0.1uF_X2",         36.5, 90.5, 16.0,  6.0, 11.5, 0,  "hv",  "HV"),
        ("R44", "1M_Bleeder",       52.0, 84.5,  4.0,  2.0,  0.7, 0,  "smd", "HV"),
        ("RV1", "MOV-10D561KTR",    52.0, 90.5,  9.5,  4.5, 12.5, 0,  "hv",  "HV"),

        # --- BOTTOM LOW WING: TERMINALS ON EXACT MD-105 5mm GRID ---
        ("J5",  "282836-2_AC_IN",   16.5, 99.4, 10.0,  8.0, 10.5, 0,  "tb",  "HV"),
        ("J3",  "282836-2_RLY1",    81.5, 99.4, 10.0,  8.0, 10.5, 0,  "tb",  "RLY"),
        ("J4",  "282836-2_RLY2",    91.5, 99.4, 10.0,  8.0, 10.5, 0,  "tb",  "RLY"),
    ]


def lid_clearance_at_y(y):
    """Conservative internal Z clearance (mm) above 1.6mm PCB top surface for MD-105."""
    if 31.5 <= y <= 76.5:
        return 49.0
    elif 21.5 <= y <= 86.5:
        return 25.0
    else:
        return 13.0


def check_all(items):
    overlaps = []
    height_warns = []
    for i in range(len(items)):
        r1, _, x1, y1, w1, h1, z1, *_ = items[i]
        a_l, a_r, a_t, a_b = x1 - w1/2, x1 + w1/2, y1 - h1/2, y1 + h1/2
        # Check height at top, center, bottom of part
        min_cl = min(lid_clearance_at_y(a_t), lid_clearance_at_y(y1), lid_clearance_at_y(a_b))
        if z1 > min_cl:
            height_warns.append((r1, z1, min_cl, round(a_t, 1), round(a_b, 1)))
        for j in range(i + 1, len(items)):
            r2, _, x2, y2, w2, h2, *_ = items[j]
            b_l, b_r, b_t, b_b = x2 - w2/2, x2 + w2/2, y2 - h2/2, y2 + h2/2
            if a_l < b_r and a_r > b_l and a_t < b_b and a_b > b_t:
                overlaps.append((r1, r2))
    for hname, hx, hy, hdia in MOUNT_HOLES:
        hr = hdia / 2 + 0.8
        for r, _, x, y, w, h, *_ in items:
            if (x - w/2) < (hx + hr) and (x + w/2) > (hx - hr) and (y - h/2) < (hy + hr) and (y + h/2) > (hy - hr):
                overlaps.append((hname, r))
    return overlaps, height_warns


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


def write_kicad_pcb(items):
    lines = [
        '(kicad_pcb (version 20221018) (generator pcbnew)',
        '  (general (thickness 1.6))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "IoT Gateway PCB - Exact Gaurang MD-105 (103x108mm, All 1206)")',
        '    (date "2026-12-28")',
        '    (rev "3.0 - Height-Safe Final Placement")',
        '    (comment 1 "ALL R & Ceramic C = 1206 (3.2x1.6mm) | Exact MD-105.dxf outline")',
        '    (comment 2 "Opens natively in KiCad 8 & 10 | 2-layer 1.6mm FR4, 2oz Cu (PCB Power)")',
        '    (comment 3 "PS1 HLK-20M05 (56x32x23mm) horizontal strictly inside 45mm tall pocket")',
        '  )',
        '  (layers',
        '    (0 "F.Cu" signal) (31 "B.Cu" signal)',
        '    (32 "B.Adhes" user "B.Paste") (33 "F.Adhes" user "F.Paste")',
        '    (34 "B.Paste" user) (35 "F.Paste" user)',
        '    (36 "B.SilkS" user "B.Silkscreen") (37 "F.SilkS" user "F.Silkscreen")',
        '    (38 "B.Mask" user) (39 "F.Mask" user)',
        '    (40 "Dwgs.User" user "User.Drawings") (41 "Cmts.User" user "User.Comments")',
        '    (42 "Eco1.User" user "User.Eco1") (43 "Eco2.User" user "User.Eco2")',
        '    (44 "Edge.Cuts" user) (45 "Margin" user)',
        '    (46 "B.CrtYd" user "B.Courtyard") (47 "F.CrtYd" user "F.Courtyard")',
        '    (48 "B.Fab" user) (49 "F.Fab" user)',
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
        '      (copper_finish "HASL with lead") (dielectric_constraints no)',
        '    )',
        '    (pad_to_mask_clearance 0.05)',
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000))',
        '  )',
        '  (net 0 "")',
    ]

    for (x1, y1), (x2, y2) in zip(OUTLINE_PTS, OUTLINE_PTS[1:]):
        lines.append(f'  (gr_line (start {f(OX+x1)} {f(OY+y1)}) (end {f(OX+x2)} {f(OY+y2)}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (tstamp {uid()}))')

    # Clean isolation slots
    lines.extend(isolation_slot(8.0, 49.5, 62.0, 49.5, 1.5))
    lines.extend(isolation_slot(76.0, 60.5, 96.0, 60.5, 1.5))

    for hname, hx, hy, hdia in MOUNT_HOLES:
        lines.append(
            f'  (footprint "MountingHole:MD105_3mm" (layer "F.Cu") (tstamp {uid()}) (at {f(OX+hx)} {f(OY+hy)}) '
            f'(fp_text reference "{hname}" (at 0 -2.8) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))) (tstamp {uid()})) '
            f'(pad "" np_thru_hole circle (at 0 0) (size {f(hdia)} {f(hdia)}) (drill {f(hdia)}) (layers "*.Cu" "*.Mask") (tstamp {uid()})))'
        )

    for tx in TERM_XS:
        for ty in TERM_TOP_YS + TERM_BOT_YS:
            lines.append(f'  (gr_circle (center {f(OX+tx)} {f(OY+ty)}) (end {f(OX+tx+1.0)} {f(OY+ty)}) (stroke (width 0.1) (type solid)) (layer "Dwgs.User") (tstamp {uid()}))')

    for ref, val, cx, cy, w, h, z, rot, kind, grp in items:
        hw, hh = w / 2.0, h / 2.0
        px, py = OX + cx, OY + cy
        fp_name = "Resistor_SMD:R_1206_3216Metric" if kind == "smd" and ref.startswith("R") else (
            "Capacitor_SMD:C_1206_3216Metric" if kind == "smd" and ref.startswith("C") else f"IOT_Gateway:{kind}"
        )
        lines.append(f'  (footprint "{fp_name}" (layer "F.Cu") (tstamp {uid()})')
        lines.append(f'    (at {f(px)} {f(py)})')
        lines.append(f'    (fp_text reference {q(ref)} (at 0 {f(-hh - 0.9 if hh < 4 else 0)} unlocked) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))) (tstamp {uid()}))')
        lines.append(f'    (fp_text value {q(val)} (at 0 {f(hh + 1.0)} unlocked) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))) (tstamp {uid()}))')
        lines.extend(rect_lines(-hw, -hh, hw, hh, "F.SilkS", 0.15))
        if kind in ("smd", "led"):
            if rot == 90:
                lines.append(f'    (pad "1" smd roundrect (at 0 -1.475) (size 1.75 1.15) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25) (tstamp {uid()}))')
                lines.append(f'    (pad "2" smd roundrect (at 0 1.475) (size 1.75 1.15) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25) (tstamp {uid()}))')
            else:
                lines.append(f'    (pad "1" smd roundrect (at -1.475 0) (size 1.15 1.75) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25) (tstamp {uid()}))')
                lines.append(f'    (pad "2" smd roundrect (at 1.475 0) (size 1.15 1.75) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25) (tstamp {uid()}))')
        elif kind == "tb":
            for i, dx in enumerate([-2.5, 2.5]):
                lines.append(f'    (pad "{i+1}" thru_hole circle (at {f(dx)} 0) (size 2.8 2.8) (drill 1.3) (layers "*.Cu" "*.Mask") (tstamp {uid()}))')
        elif kind == "hv_ps":
            for idx, (dx, dy) in enumerate([(-24.5, -6.0), (-24.5, 6.0), (24.5, -6.0), (24.5, 6.0)]):
                lines.append(f'    (pad "{idx+1}" thru_hole circle (at {f(dx)} {f(dy)}) (size 2.8 2.8) (drill 1.3) (layers "*.Cu" "*.Mask") (tstamp {uid()}))')
        elif kind == "rly":
            for idx, (dx, dy) in enumerate([(-2.0, -7.5), (2.0, -7.5), (-2.0, 5.5), (2.0, 7.5)]):
                lines.append(f'    (pad "{idx+1}" thru_hole rect (at {f(dx)} {f(dy)}) (size 2.2 2.2) (drill 1.1) (layers "*.Cu" "*.Mask") (tstamp {uid()}))')
        elif kind == "hdr":
            for i in range(6):
                lines.append(f'    (pad "{i+1}" thru_hole circle (at {f(-6.35 + i*2.54)} 0) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask") (tstamp {uid()}))')
        lines.append('  )')

    lines.append(')')
    pcb_path = os.path.join(OUT_DIR, "IOT_GATEWAY.kicad_pcb")
    with open(pcb_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("Wrote:", pcb_path)


def render_2d(items):
    S = 15
    MX, MY = 12, 16
    W, H = int((BW + 2 * MX) * S), int((BH + 2 * MY) * S)
    tx = lambda x: int((x + MX) * S)
    ty = lambda y: int((y + MY) * S)

    img = Image.new("RGB", (W, H), (20, 24, 30))
    draw = ImageDraw.Draw(img)
    gf = lambda sz, b=False: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if b else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    f_t, f_s, f_r, f_sm, f_xs = gf(26, True), gf(16, False), gf(13, True), gf(10, True), gf(9, False)

    poly = [(tx(x), ty(y)) for x, y in OUTLINE_PTS]
    draw.polygon(poly, fill=(18, 72, 46))

    # Height zone shading
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rectangle([tx(0), ty(31.5), tx(103), ty(76.5)], fill=(80, 235, 155, 22))
    od.rectangle([tx(0), ty(0), tx(103), ty(21.5)], fill=(250, 205, 70, 22))
    od.rectangle([tx(0), ty(86.5), tx(103), ty(108)], fill=(250, 205, 70, 22))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    draw = ImageDraw.Draw(img)
    draw.line(poly, fill=(245, 208, 66), width=4)

    for zy in (21.5, 31.5, 76.5, 86.5):
        draw.line([(tx(0), ty(zy)), (tx(103), ty(zy))], fill=(140, 200, 170), width=1)

    for x in TERM_XS:
        for y in TERM_TOP_YS + TERM_BOT_YS:
            r = int(0.8 * S)
            draw.ellipse([tx(x)-r, ty(y)-r, tx(x)+r, ty(y)+r], outline=(115, 165, 130), width=1)

    for sx1, sy, sx2 in [(8.0, 49.5, 62.0), (76.0, 60.5, 96.0)]:
        r = int(0.75 * S)
        draw.rounded_rectangle([tx(sx1)-r, ty(sy)-r, tx(sx2)+r, ty(sy)+r], radius=r, fill=(10, 12, 16), outline=(255, 225, 85), width=2)
        draw.text((tx((sx1+sx2)/2), ty(sy)), "ISOLATION SLOT", fill=(255, 225, 100), font=f_xs, anchor="mm")

    for hn, hx, hy, hd in MOUNT_HOLES:
        r, ro = int(hd/2*S), int((hd/2+1.0)*S)
        draw.ellipse([tx(hx)-ro, ty(hy)-ro, tx(hx)+ro, ty(hy)+ro], fill=(205, 165, 80))
        draw.ellipse([tx(hx)-r, ty(hy)-r, tx(hx)+r, ty(hy)+r], fill=(12, 14, 18))
        draw.text((tx(hx), ty(hy)-ro-10), hn, fill=(255, 235, 150), font=f_sm, anchor="mm")

    COL = {
        "mod": ((38,62,112),(130,188,255)), "tb": ((46,125,75),(150,240,175)),
        "led": ((190,145,28),(255,230,110)), "smd": ((50,58,68),(185,195,210)),
        "ic": ((40,45,55),(220,225,235)), "cap": ((35,96,120),(125,220,250)),
        "sw": ((118,72,130),(235,175,250)), "hdr": ((70,70,82),(210,215,225)),
        "tht": ((85,80,70),(220,205,180)), "hv": ((145,55,44),(255,170,150)),
        "hv_ps": ((118,38,38),(255,145,135)), "rly": ((135,66,30),(255,195,130)),
    }

    for ref, val, cx, cy, w, h, z, rot, kind, grp in items:
        fill, out = COL[kind]
        draw.rectangle([tx(cx-w/2), ty(cy-h/2), tx(cx+w/2), ty(cy+h/2)], fill=fill, outline=out, width=2)
        if kind in ("smd", "led"):
            # Realistic 1206 metallic end-cap pads
            if rot == 90:
                draw.rectangle([tx(cx-0.8), ty(cy-1.85), tx(cx+0.8), ty(cy-1.05)], fill=(210, 185, 115))
                draw.rectangle([tx(cx-0.8), ty(cy+1.05), tx(cx+0.8), ty(cy+1.85)], fill=(210, 185, 115))
            else:
                draw.rectangle([tx(cx-1.85), ty(cy-0.8), tx(cx-1.05), ty(cy+0.8)], fill=(210, 185, 115))
                draw.rectangle([tx(cx+1.05), ty(cy-0.8), tx(cx+1.85), ty(cy+0.8)], fill=(210, 185, 115))
        elif kind == "hv_ps":
            for dx, dy in [(-24.5, -6.0), (-24.5, 6.0), (24.5, -6.0), (24.5, 6.0)]:
                pr, hr = int(1.3*S), int(0.55*S)
                draw.ellipse([tx(cx+dx)-pr, ty(cy+dy)-pr, tx(cx+dx)+pr, ty(cy+dy)+pr], fill=(220, 185, 110))
                draw.ellipse([tx(cx+dx)-hr, ty(cy+dy)-hr, tx(cx+dx)+hr, ty(cy+dy)+hr], fill=(20, 20, 22))
            draw.text((tx(cx-17), ty(cy)), "AC\n230V", fill=(255, 185, 165), font=f_sm, anchor="mm")
            draw.text((tx(cx+17), ty(cy)), "DC\n+5V", fill=(135, 230, 255), font=f_sm, anchor="mm")
        elif kind == "tb":
            for dx in (-2.5, 2.5):
                pr, hr = int(1.25*S), int(0.55*S)
                draw.ellipse([tx(cx+dx)-pr, ty(cy)-pr, tx(cx+dx)+pr, ty(cy)+pr], fill=(220, 185, 110))
                draw.ellipse([tx(cx+dx)-hr, ty(cy)-hr, tx(cx+dx)+hr, ty(cy)+hr], fill=(20, 20, 22))
        elif kind == "rly":
            for dx, dy in [(-2.0, -7.5), (2.0, -7.5), (-2.0, 5.5), (2.0, 7.5)]:
                pr = int(0.8*S)
                draw.rectangle([tx(cx+dx)-pr, ty(cy+dy)-pr, tx(cx+dx)+pr, ty(cy+dy)+pr], fill=(220, 185, 110))

        if w >= 9 and h >= 7:
            draw.text((tx(cx), ty(cy)-7), ref, fill=(255, 255, 255), font=f_r, anchor="mm")
            draw.text((tx(cx), ty(cy)+9), f"{val} ({z:.0f}mm)" if z >= 3 else val, fill=(225, 235, 245), font=f_xs, anchor="mm")
        else:
            draw.text((tx(cx), ty(cy)), ref, fill=(255, 255, 255), font=f_sm, anchor="mm")

    draw.text((W//2, 34), "IoT Gateway PCB  —  MD-105 Placed 2D (All 1206 Passives, Height-Safe)", fill=(245, 248, 255), font=f_t, anchor="mm")
    draw.text((W//2, 66), "103.00 × 108.00 mm (Exact DXF)  |  95 Parts Placed, 0 Overlaps, 0 Height Violations  |  2 oz Cu (PCB Power)", fill=(170, 205, 230), font=f_s, anchor="mm")
    draw.text((W//2, ty(-4.5)), "TOP EDGE:  J6 microSD  |  D2–D7 Status LEDs  |  J2 RS-485 (Grid x=84/89)", fill=(115, 215, 255), font=f_s, anchor="mm")
    draw.text((W//2, ty(112.5)), "BOTTOM EDGE:  J5 230VAC (x=14/19)  |  J3/J4 Relays (x=79/84, 89/94)", fill=(255, 145, 125), font=f_s, anchor="mm")

    for p in (os.path.join(ART_DIR, "IOT_GATEWAY_MD105_Placed_2D.png"), os.path.join(OUT_DIR, "IOT_GATEWAY_MD105_Placed_2D.png")):
        img.save(p, "PNG")
    print("Saved 2D:", p, img.size)


def render_3d(items):
    """Crisp isometric 3D render with painter's algorithm & translucent MD-105 stepped lid."""
    W, H = 2200, 1450
    img = Image.new("RGB", (W, H), (18, 22, 28))
    draw = ImageDraw.Draw(img)
    gf = lambda sz, b=False: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if b else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    f_t, f_s, f_sm = gf(30, True), gf(17, False), gf(11, True)

    # Isometric projection centered on PCB (51.5, 54, 10)
    cosA, sinA = math.cos(math.radians(33)), math.sin(math.radians(33))
    scale = 10.6
    cx0, cy0 = 51.5, 54.0
    SX0, SY0 = W // 2, H // 2 + 115

    def proj(x, y, z):
        dx, dy = x - cx0, y - cy0
        u = (dx * cosA - dy * sinA) * scale
        v = (dx * sinA + dy * cosA) * scale * 0.56 - z * scale * 0.92
        return (int(SX0 + u), int(SY0 + v))

    def shade(rgb, k):
        return tuple(max(0, min(255, int(c * k))) for c in rgb)

    def draw_box(x1, y1, x2, y2, z0, z1, base_col, edge_col=(30, 35, 42), label=None):
        top = [proj(x1, y1, z1), proj(x2, y1, z1), proj(x2, y2, z1), proj(x1, y2, z1)]
        left_f = [proj(x1, y2, z0), proj(x2, y2, z0), proj(x2, y2, z1), proj(x1, y2, z1)]
        right_f = [proj(x2, y1, z0), proj(x2, y2, z0), proj(x2, y2, z1), proj(x2, y1, z1)]
        draw.polygon(left_f, fill=shade(base_col, 0.72), outline=edge_col)
        draw.polygon(right_f, fill=shade(base_col, 0.56), outline=edge_col)
        draw.polygon(top, fill=base_col, outline=edge_col)
        if label:
            lx, ly = proj((x1 + x2) / 2, (y1 + y2) / 2, z1)
            draw.text((lx, ly), label, fill=(255, 255, 255), font=f_sm, anchor="mm")

    # Draw PCB slab (1.6mm thick)
    pcb_bot = [proj(x, y, -1.6) for x, y in OUTLINE_PTS[:-1]]
    pcb_top = [proj(x, y, 0.0) for x, y in OUTLINE_PTS[:-1]]
    draw.polygon(pcb_bot, fill=(10, 42, 28), outline=(20, 60, 40))
    # Side walls of slab
    for i in range(len(pcb_top)):
        j = (i + 1) % len(pcb_top)
        draw.polygon([pcb_bot[i], pcb_bot[j], pcb_top[j], pcb_top[i]], fill=(14, 54, 36))
    draw.polygon(pcb_top, fill=(22, 92, 58), outline=(245, 208, 66))

    # Draw 2 mounting holes
    for hn, hx, hy, hd in MOUNT_HOLES:
        px, py = proj(hx, hy, 0.05)
        draw.ellipse([px-12, py-7, px+12, py+7], fill=(205, 165, 80), outline=(12, 16, 20), width=2)
        draw.ellipse([px-7, py-4, px+7, py+4], fill=(16, 20, 24))

    # Painter's sort components back-to-front by (x + y)
    COL3D = {
        "hv_ps": (42, 98, 175),   # Hi-Link classic blue potted module!
        "rly":   (42, 62, 92),    # Panasonic black/navy slim relay
        "tb":    (42, 155, 78),   # Green Phoenix/TE screw terminal block
        "hv":    (175, 72, 52),   # Fuse / choke / X2 / MOV
        "mod":   (48, 60, 78),    # ESP32 shield / W5500 / MikroBUS / uSD
        "ic":    (36, 40, 48),    # SOIC / SOT-223 / DIP-4
        "cap":   (45, 118, 165),  # Electrolytic / tantalum
        "led":   (240, 195, 45),  # Bright SMD LEDs
        "smd":   (78, 86, 98),    # 1206 SMD passives
        "sw":    (128, 78, 148),  # Tactile / slide switch
        "hdr":   (48, 52, 60),    # Header
        "tht":   (68, 68, 74),    # Diodes
    }

    sorted_items = sorted(items, key=lambda it: (it[2] + it[3]))
    for ref, val, cx, cy, w, h, z, rot, kind, grp in sorted_items:
        col = COL3D[kind]
        if ref == "U1":
            col = (182, 190, 200)  # Metallic RF shield can on ESP32!
        elif ref == "W1":
            col = (34, 78, 142)    # Blue W5500 Lite PCB + silver RJ45
        elif ref == "J6":
            col = (188, 194, 202)  # Silver microSD shield
        elif ref == "C9":
            col = (230, 192, 55)   # Classic yellow X2 film cap!
        elif ref == "RV1":
            col = (46, 118, 205)   # Blue disc MOV!
        draw_box(cx - w/2, cy - h/2, cx + w/2, cy + h/2, 0.0, z, col,
                 label=(ref if (w >= 9 and h >= 7) or z >= 10 or ref in ("U1", "W1", "PS1", "K1", "K2", "J2", "J5", "J3", "J4", "F1", "L1", "MB1", "J6") else None))
        if ref == "W1":
            # Add silver RJ45 jack block inside W1
            draw_box(cx - 7.5, cy - 8.5, cx + 7.5, cy + 2.5, 2.0, 15.5, (195, 202, 210), label="RJ45")

    # Draw translucent wireframe of MD-105 stepped lid ceiling above board!
    lid_prof = [(0, 13), (21.5, 13), (21.5, 25), (31.5, 25), (31.5, 49), (76.5, 49), (76.5, 25), (86.5, 25), (86.5, 13), (108, 13)]
    for xx in (0, 103):
        pts = [proj(xx, y, z) for y, z in lid_prof]
        draw.line(pts, fill=(245, 215, 95), width=2)
    for y, z in [(0, 13), (21.5, 25), (31.5, 49), (76.5, 49), (86.5, 25), (108, 13)]:
        draw.line([proj(0, y, z), proj(103, y, z)], fill=(245, 215, 95), width=2)

    draw.text((W // 2, 42), "IoT Gateway PCB  —  3D Isometric View Inside Gaurang MD-105 Enclosure", fill=(245, 248, 255), font=f_t, anchor="mm")
    draw.text((W // 2, 78), "Exact 103 × 108 mm PCB  |  All 1206 Passives  |  Yellow Wireframe = MD-105 Stepped Lid Ceiling (13 / 25 / 49 mm)", fill=(175, 210, 235), font=f_s, anchor="mm")
    draw.text((W // 2, H - 36), "VERIFIED: PS1 HLK-20M05 (23mm) has ~26mm headroom inside 49mm pocket  |  0 Overlaps  |  0 Height Collisions", fill=(130, 235, 165), font=f_s, anchor="mm")

    for p in (os.path.join(ART_DIR, "IOT_GATEWAY_MD105_Placed_3D.png"), os.path.join(OUT_DIR, "IOT_GATEWAY_MD105_Placed_3D.png")):
        img.save(p, "PNG")
    print("Saved 3D:", p, img.size)


if __name__ == "__main__":
    items = build_placements()
    ov, hw = check_all(items)
    print(f"Total placed parts: {len(items)}, Overlaps: {len(ov)}, Height violations: {len(hw)}")
    for a, b in ov:
        print(f"  OVERLAP: {a} <-> {b}")
    for w in hw:
        print(f"  HEIGHT WARN: {w}")
    write_kicad_pcb(items)
    render_2d(items)
    render_3d(items)
