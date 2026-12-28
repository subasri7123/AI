#!/usr/bin/env python3
"""
Generate a complete, self-contained, 7-sheet hierarchical KiCad 10 schematic
project for a DJI-class / modern autonomous & FPV Drone Flight Controller
based on STM32H743VIT6.

Output directory: /home/antigravity/subasri7123/AI/drone_controller_board/
Sheets:
  1. DRONE_FC.kicad_sch    - Root: Hierarchy, block diagram, benchmark summary
  2. power.kicad_sch       - 2S-6S LiPo, TVS, 5V/3.5A & 9V/2A bucks, dual 3V3 LDOs, VBAT/CURR ADC
  3. mcu.kicad_sch         - STM32H743VIT6, 8MHz HSE, decoupling, USB-C+ESD, SWD, BOOT/NRST, LEDs, Buzzer
  4. sensors.kicad_sch     - Dual ICM-42688-P IMUs, BMP388 Barometer, BMM150 Magnetometer
  5. motor_esc.kicad_sch   - 4-in-1 ESC JST-SH 8-pin + M5-M8 aux outputs with 33R damping
  6. video_osd.kicad_sch   - AT7456E Analog OSD (SPI2) + DJI O3/O4 Digital HD VTX (JST-GH 6-pin)
  7. ports_comm.kicad_sch  - GPS, RC RX, Telemetry, Spare UART, I2C, DroneCAN, microSD, NOR Flash, WS2812B
"""

import os
import json
import uuid

OUT_DIR = "/home/antigravity/subasri7123/AI/drone_controller_board"
os.makedirs(OUT_DIR, exist_ok=True)


def uid():
    return str(uuid.uuid4())


def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


def fmt(v):
    if isinstance(v, float):
        if abs(v - round(v)) < 1e-6:
            return str(int(round(v)))
        return f"{v:.4f}".rstrip("0").rstrip(".")
    return str(v)


def snap(v, g=1.27):
    return round(round(v / g) * g, 4)


# ---------------------------------------------------------------------------
# Library symbol builders (self-contained inside every schematic file)
# ---------------------------------------------------------------------------

def sym_header(lib_id, ref_prefix, value_default, footprint="", datasheet="",
               hide_names=False, hide_numbers=False, is_power=False, description=""):
    pwr = " (power)" if is_power else ""
    hn = " hide" if hide_names else ""
    hnum = " (pin_numbers hide)" if hide_numbers else ""
    short = lib_id.split(":", 1)[1]
    lines = [
        f'    (symbol {q(lib_id)}{pwr} (pin_names (offset 1.016){hn}){hnum} (in_bom {"no" if is_power else "yes"}) (on_board {"no" if is_power else "yes"})',
        f'      (property "Reference" {q(ref_prefix)} (at 0 2.54 0) (effects (font (size 1.27 1.27)){" hide" if is_power else ""}))',
        f'      (property "Value" {q(value_default)} (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
        f'      (property "Footprint" {q(footprint)} (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
        f'      (property "Datasheet" {q(datasheet)} (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
    ]
    if description:
        lines.append(f'      (property "ki_description" {q(description)} (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
    return lines, short


def make_box_symbol(lib_id, ref_prefix, value, pins, width=22.86, pitch=2.54,
                    footprint="", description="", top_pins=None, bot_pins=None, min_height=0):
    left_pins = [p for p in pins if p[2] == 'L']
    right_pins = [p for p in pins if p[2] == 'R']
    top_pins = top_pins or []
    bot_pins = bot_pins or []

    n_side = max(len(left_pins), len(right_pins), 1)
    h = max((n_side + 1) * pitch, min_height)
    h = snap(h, 2.54)
    half_w = snap(width / 2, 1.27)
    half_h = snap(h / 2, 1.27)
    pin_len = 2.54

    lines, short = sym_header(lib_id, ref_prefix, value, footprint=footprint, description=description)
    lines.append(f'      (symbol {q(short + "_0_1")}')
    lines.append(f'        (rectangle (start {fmt(-half_w)} {fmt(half_h)}) (end {fmt(half_w)} {fmt(-half_h)}) (stroke (width 0.254) (type default)) (fill (type background)))')
    lines.append('      )')
    lines.append(f'      (symbol {q(short + "_1_1")}')

    pin_map = {}

    def place_side(plist, side):
        if not plist:
            return
        total = (len(plist) - 1) * pitch
        y_start = snap(total / 2, 1.27)
        for i, (num, name, _s, etype) in enumerate(plist):
            py = round(y_start - i * pitch, 4)
            if side == 'L':
                px = round(-half_w - pin_len, 4)
                angle = 0
            else:
                px = round(half_w + pin_len, 4)
                angle = 180
            lines.append(
                f'        (pin {etype} line (at {fmt(px)} {fmt(py)} {angle}) (length {fmt(pin_len)}) '
                f'(name {q(name)} (effects (font (size 1.016 1.016)))) '
                f'(number {q(num)} (effects (font (size 1.016 1.016)))))'
            )
            pin_map[str(num)] = (px, py)

    place_side(left_pins, 'L')
    place_side(right_pins, 'R')

    if top_pins:
        total = (len(top_pins) - 1) * 5.08
        x_start = snap(-total / 2, 2.54)
        for i, (num, name, etype) in enumerate(top_pins):
            px = round(x_start + i * 5.08, 4)
            py = round(half_h + pin_len, 4)
            lines.append(
                f'        (pin {etype} line (at {fmt(px)} {fmt(py)} 270) (length {fmt(pin_len)}) '
                f'(name {q(name)} (effects (font (size 1.016 1.016)))) '
                f'(number {q(num)} (effects (font (size 1.016 1.016)))))'
            )
            pin_map[str(num)] = (px, py)

    if bot_pins:
        total = (len(bot_pins) - 1) * 5.08
        x_start = snap(-total / 2, 2.54)
        for i, (num, name, etype) in enumerate(bot_pins):
            px = round(x_start + i * 5.08, 4)
            py = round(-half_h - pin_len, 4)
            lines.append(
                f'        (pin {etype} line (at {fmt(px)} {fmt(py)} 90) (length {fmt(pin_len)}) '
                f'(name {q(name)} (effects (font (size 1.016 1.016)))) '
                f'(number {q(num)} (effects (font (size 1.016 1.016)))))'
            )
            pin_map[str(num)] = (px, py)

    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), pin_map


def make_resistor_symbol():
    lines, short = sym_header("DroneLib:R", "R", "R", footprint="Resistor_SMD:R_0603_1608Metric",
                              hide_names=True, hide_numbers=True)
    lines.append(f'      (symbol {q(short + "_0_1")}')
    lines.append('        (rectangle (start -1.016 -2.54) (end 1.016 2.54) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('      )')
    lines.append(f'      (symbol {q(short + "_1_1")}')
    lines.append('        (pin passive line (at 0 3.81 270) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))')
    lines.append('        (pin passive line (at 0 -3.81 90) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))')
    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), {"1": (0, 3.81), "2": (0, -3.81)}


def make_cap_symbol(polarized=False):
    lib_id = "DroneLib:CP" if polarized else "DroneLib:C"
    lines, short = sym_header(lib_id, "C", "C",
                              footprint="Capacitor_SMD:CP_Elec_8x10" if polarized else "Capacitor_SMD:C_0603_1608Metric",
                              hide_names=True, hide_numbers=True)
    lines.append(f'      (symbol {q(short + "_0_1")}')
    if polarized:
        lines.append('        (rectangle (start -2.032 0.508) (end 2.032 1.016) (stroke (width 0.254) (type default)) (fill (type none)))')
        lines.append('        (rectangle (start -2.032 -1.016) (end 2.032 -0.508) (stroke (width 0.254) (type default)) (fill (type outline)))')
        lines.append('        (text "+" (at -1.524 1.778 0) (effects (font (size 1.27 1.27))))')
    else:
        lines.append('        (polyline (pts (xy -2.032 0.762) (xy 2.032 0.762)) (stroke (width 0.4064) (type default)) (fill (type none)))')
        lines.append('        (polyline (pts (xy -2.032 -0.762) (xy 2.032 -0.762)) (stroke (width 0.4064) (type default)) (fill (type none)))')
    lines.append('      )')
    lines.append(f'      (symbol {q(short + "_1_1")}')
    lines.append('        (pin passive line (at 0 3.81 270) (length 2.794) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))')
    lines.append('        (pin passive line (at 0 -3.81 90) (length 2.794) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))')
    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), {"1": (0, 3.81), "2": (0, -3.81)}


def make_inductor_symbol(lib_id="DroneLib:L", value="L"):
    lines, short = sym_header(lib_id, "L", value, footprint="Inductor_SMD:L_6.3x6.3_H3",
                              hide_names=True, hide_numbers=True)
    lines.append(f'      (symbol {q(short + "_0_1")}')
    for yc in [1.905, 0.635, -0.635, -1.905]:
        lines.append(f'        (arc (start 0 {fmt(yc+0.635)}) (mid 0.635 {fmt(yc)}) (end 0 {fmt(yc-0.635)}) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('      )')
    lines.append(f'      (symbol {q(short + "_1_1")}')
    lines.append('        (pin passive line (at 0 3.81 270) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))')
    lines.append('        (pin passive line (at 0 -3.81 90) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))')
    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), {"1": (0, 3.81), "2": (0, -3.81)}


def make_diode_symbol(lib_id="DroneLib:D", value="D", is_led=False, is_schottky=False, is_tvs=False):
    lines, short = sym_header(lib_id, "LD" if is_led else "D", value,
                              footprint="LED_SMD:LED_0603_1608Metric" if is_led else "Diode_SMD:D_SMA",
                              hide_names=True, hide_numbers=True)
    lines.append(f'      (symbol {q(short + "_0_1")}')
    lines.append('        (polyline (pts (xy -1.27 -1.27) (xy -1.27 1.27) (xy 1.27 0) (xy -1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))')
    if is_schottky:
        lines.append('        (polyline (pts (xy 0.635 -1.27) (xy 1.27 -1.27) (xy 1.27 1.27) (xy 1.905 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))')
    elif is_tvs:
        lines.append('        (polyline (pts (xy 1.27 -1.27) (xy 1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))')
        lines.append('        (polyline (pts (xy 1.27 1.27) (xy 0.635 1.905)) (stroke (width 0.254) (type default)) (fill (type none)))')
        lines.append('        (polyline (pts (xy 1.27 -1.27) (xy 1.905 -1.905)) (stroke (width 0.254) (type default)) (fill (type none)))')
    else:
        lines.append('        (polyline (pts (xy 1.27 -1.27) (xy 1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))')
    if is_led:
        lines.append('        (polyline (pts (xy -0.508 1.524) (xy 0.762 2.794)) (stroke (width 0.1524) (type default)) (fill (type none)))')
        lines.append('        (polyline (pts (xy 0.508 1.524) (xy 1.778 2.794)) (stroke (width 0.1524) (type default)) (fill (type none)))')
    lines.append('      )')
    lines.append(f'      (symbol {q(short + "_1_1")}')
    lines.append('        (pin passive line (at -3.81 0 0) (length 2.54) (name "A" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))')
    lines.append('        (pin passive line (at 3.81 0 180) (length 2.54) (name "K" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016)))))')
    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), {"1": (-3.81, 0), "2": (3.81, 0)}


def make_switch_symbol():
    lines, short = sym_header("DroneLib:SW_PUSH", "SW", "SW_PUSH",
                              footprint="Button_Switch_SMD:SW_SPST_CK_RS282G05A3",
                              hide_names=True, hide_numbers=True)
    lines.append(f'      (symbol {q(short + "_0_1")}')
    lines.append('        (circle (center -1.27 0) (radius 0.508) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('        (circle (center 1.27 0) (radius 0.508) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('        (polyline (pts (xy -2.032 1.27) (xy 2.032 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('        (polyline (pts (xy 0 1.27) (xy 0 2.54)) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('      )')
    lines.append(f'      (symbol {q(short + "_1_1")}')
    lines.append('        (pin passive line (at -3.81 0 0) (length 2.032) (name "1" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))')
    lines.append('        (pin passive line (at 3.81 0 180) (length 2.032) (name "2" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016)))))')
    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), {"1": (-3.81, 0), "2": (3.81, 0)}


def make_crystal_symbol():
    lines, short = sym_header("DroneLib:Crystal", "Y", "Crystal",
                              footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
                              hide_names=True, hide_numbers=True)
    lines.append(f'      (symbol {q(short + "_0_1")}')
    lines.append('        (rectangle (start -0.762 -1.524) (end 0.762 1.524) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('        (polyline (pts (xy -1.524 -1.778) (xy -1.524 1.778)) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('        (polyline (pts (xy 1.524 -1.778) (xy 1.524 1.778)) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('      )')
    lines.append(f'      (symbol {q(short + "_1_1")}')
    lines.append('        (pin passive line (at -3.81 0 0) (length 2.286) (name "1" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))')
    lines.append('        (pin passive line (at 3.81 0 180) (length 2.286) (name "2" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016)))))')
    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), {"1": (-3.81, 0), "2": (3.81, 0)}


def make_nmos_symbol():
    lines, short = sym_header("DroneLib:NMOS", "Q", "2N7002",
                              footprint="Package_TO_SOT_SMD:SOT-23",
                              hide_names=False, hide_numbers=False)
    lines.append(f'      (symbol {q(short + "_0_1")}')
    lines.append('        (circle (center 0 0) (radius 2.794) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('        (polyline (pts (xy -1.016 -1.524) (xy -1.016 1.524)) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('        (polyline (pts (xy -0.381 -1.524) (xy -0.381 1.524)) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('        (polyline (pts (xy -0.381 1.016) (xy 1.27 1.016) (xy 1.27 2.54)) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('        (polyline (pts (xy -0.381 -1.016) (xy 1.27 -1.016) (xy 1.27 -2.54)) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('      )')
    lines.append(f'      (symbol {q(short + "_1_1")}')
    lines.append('        (pin input line (at -5.08 0 0) (length 4.064) (name "G" (effects (font (size 0.889 0.889)))) (number "1" (effects (font (size 0.889 0.889)))))')
    lines.append('        (pin passive line (at 1.27 -5.08 90) (length 2.54) (name "S" (effects (font (size 0.889 0.889)))) (number "2" (effects (font (size 0.889 0.889)))))')
    lines.append('        (pin passive line (at 1.27 5.08 270) (length 2.54) (name "D" (effects (font (size 0.889 0.889)))) (number "3" (effects (font (size 0.889 0.889)))))')
    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), {"1": (-5.08, 0), "2": (1.27, -5.08), "3": (1.27, 5.08)}


def make_power_symbol(name, is_gnd=False):
    lib_id = f"power:{name}"
    lines, short = sym_header(lib_id, "#PWR", name, hide_names=True, hide_numbers=True, is_power=True)
    lines.append(f'      (symbol {q(short + "_0_1")}')
    if is_gnd:
        lines.append('        (polyline (pts (xy 0 0) (xy 0 -1.27) (xy 1.27 -1.27) (xy 0 -2.54) (xy -1.27 -1.27) (xy 0 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))')
    else:
        lines.append('        (polyline (pts (xy -0.762 1.27) (xy 0 2.54)) (stroke (width 0.254) (type default)) (fill (type none)))')
        lines.append('        (polyline (pts (xy 0 0) (xy 0 2.54)) (stroke (width 0.254) (type default)) (fill (type none)))')
        lines.append('        (polyline (pts (xy 0 2.54) (xy 0.762 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('      )')
    lines.append(f'      (symbol {q(short + "_1_1")}')
    lines.append(f'        (pin power_in line (at 0 0 {"270" if is_gnd else "90"}) (length 0) hide (name {q(name)} (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))')
    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), {"1": (0, 0)}


def make_pwr_flag_symbol():
    lib_id = "power:PWR_FLAG"
    lines, short = sym_header(lib_id, "#FLG", "PWR_FLAG", hide_names=True, hide_numbers=True, is_power=True)
    lines.append(f'      (symbol {q(short + "_0_1")}')
    lines.append('        (polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('      )')
    lines.append(f'      (symbol {q(short + "_1_1")}')
    lines.append('        (pin power_out line (at 0 0 90) (length 0) hide (name "pwr" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))')
    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), {"1": (0, 0)}


# ---------------------------------------------------------------------------
# Coordinate helpers & schematic builder
# ---------------------------------------------------------------------------

def pin_world(cx, cy, pin_local, rot=0, mirror=None):
    """Convert symbol-local pin coords (Y up) to schematic coords (Y down)."""
    dx, dy = pin_local
    if mirror == 'y':
        dx = -dx
    elif mirror == 'x':
        dy = -dy
    if rot == 90:
        dx, dy = -dy, dx
    elif rot == 180:
        dx, dy = -dx, -dy
    elif rot == 270:
        dx, dy = dy, -dx
    return round(cx + dx, 4), round(cy - dy, 4)


class Sheet:
    def __init__(self, filename, title, sheet_num, total_sheets, paper="A3", rev="1.0", comment=""):
        self.filename = filename
        self.title = title
        self.sheet_num = sheet_num
        self.total_sheets = total_sheets
        self.paper = paper
        self.rev = rev
        self.comment = comment
        self.sheet_uuid = uid()
        self.used_libs = {}
        self.pin_maps = {}
        self.items = []
        self.pwr_counter = 1
        self.flg_counter = 1

    def reg(self, lib_id, sym_tuple):
        sexp, pmap = sym_tuple
        self.used_libs[lib_id] = sexp
        self.pin_maps[lib_id] = pmap

    def add_sym(self, lib_id, ref, value, x, y, rot=0, mirror=None,
                ref_off=None, val_off=None, ref_size=1.27, val_size=1.27,
                footprint="", mpn="", supplier=""):
        x, y = snap(x), snap(y)
        is_pwr = lib_id.startswith("power:")
        mir_str = f" (mirror {mirror})" if mirror else ""
        if ref_off is None:
            ref_off = (0, -3.81) if not is_pwr else (0, 0)
        if val_off is None:
            val_off = (0, 3.81) if not is_pwr else (0, -3.2 if rot == 0 else 3.2)
        rx, ry = round(x + ref_off[0], 4), round(y + ref_off[1], 4)
        vx, vy = round(x + val_off[0], 4), round(y + val_off[1], 4)
        # Keep text upright
        text_rot = 0 if rot in (0, 180) else 0
        lines = [
            f'  (symbol (lib_id {q(lib_id)}) (at {fmt(x)} {fmt(y)} {rot}){mir_str} (unit 1)',
            f'    (in_bom {"no" if is_pwr else "yes"}) (on_board {"no" if is_pwr else "yes"}) (dnp no)',
            f'    (uuid {q(uid())})',
            f'    (property "Reference" {q(ref)} (at {fmt(rx)} {fmt(ry)} {text_rot}) (effects (font (size {fmt(ref_size)} {fmt(ref_size)})){" hide" if is_pwr else ""}))',
            f'    (property "Value" {q(value)} (at {fmt(vx)} {fmt(vy)} {text_rot}) (effects (font (size {fmt(val_size)} {fmt(val_size)}))))',
            f'    (property "Footprint" {q(footprint)} (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "Datasheet" "" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) hide))',
        ]
        if mpn:
            lines.append(f'    (property "MPN" {q(mpn)} (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.0 1.0)) hide))')
        if supplier:
            lines.append(f'    (property "Supplier" {q(supplier)} (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.0 1.0)) hide))')
        for pnum in self.pin_maps[lib_id].keys():
            lines.append(f'    (pin {q(pnum)} (uuid {q(uid())}))')
        lines.append('  )')
        self.items.append("\n".join(lines))
        return {pnum: pin_world(x, y, loc, rot, mirror) for pnum, loc in self.pin_maps[lib_id].items()}

    def pwr(self, name, x, y, rot=0):
        lib_id = f"power:{name}"
        ref = f"#PWR{self.sheet_num}{self.pwr_counter:02d}"
        self.pwr_counter += 1
        is_gnd = (name == "GND")
        val_off = (0, 3.81) if is_gnd else (0, -3.5)
        if rot == 180 and is_gnd:
            val_off = (0, -3.81)
        elif rot == 180 and not is_gnd:
            val_off = (0, 3.5)
        return self.add_sym(lib_id, ref, name, x, y, rot=rot, val_off=val_off, val_size=1.016)

    def pwr_flag(self, x, y, rot=0):
        ref = f"#FLG{self.sheet_num}{self.flg_counter:02d}"
        self.flg_counter += 1
        return self.add_sym("power:PWR_FLAG", ref, "PWR_FLAG", x, y, rot=rot,
                            val_off=(0, -3.2 if rot == 0 else 3.2), val_size=0.889)

    def wire(self, x1, y1, x2, y2):
        x1, y1, x2, y2 = snap(x1), snap(y1), snap(x2), snap(y2)
        if (x1, y1) == (x2, y2):
            return
        self.items.append(
            f'  (wire (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)})) '
            f'(stroke (width 0) (type default)) (uuid {q(uid())}))'
        )

    def junction(self, x, y):
        x, y = snap(x), snap(y)
        self.items.append(f'  (junction (at {fmt(x)} {fmt(y)}) (diameter 0) (color 0 0 0 0) (uuid {q(uid())}))')

    def no_connect(self, x, y):
        x, y = snap(x), snap(y)
        self.items.append(f'  (no_connect (at {fmt(x)} {fmt(y)}) (uuid {q(uid())}))')

    def glabel(self, name, x, y, angle=0, shape="bidirectional", size=1.143):
        x, y = snap(x), snap(y)
        just = "left" if angle == 0 else ("right" if angle == 180 else "center")
        self.items.append(
            f'  (global_label {q(name)} (shape {shape}) (at {fmt(x)} {fmt(y)} {angle}) '
            f'(fields_autoplaced) (effects (font (size {fmt(size)} {fmt(size)})) (justify {just})) '
            f'(uuid {q(uid())}) '
            f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {fmt(x)} {fmt(y)} 0) '
            f'(effects (font (size 1.0 1.0)) hide)))'
        )

    def text(self, txt, x, y, size=1.524, bold=False, color=None):
        x, y = snap(x), snap(y)
        b = " bold" if bold else ""
        c = f" (color {color[0]} {color[1]} {color[2]} {color[3]})" if color else ""
        self.items.append(
            f'  (text {q(txt)} (at {fmt(x)} {fmt(y)} 0) '
            f'(effects (font (size {fmt(size)} {fmt(size)}){b}{c}) (justify left top)) '
            f'(uuid {q(uid())}))'
        )

    def box(self, x1, y1, x2, y2, width=0.254, style="dash", color=None):
        x1, y1, x2, y2 = snap(x1), snap(y1), snap(x2), snap(y2)
        c = f" (color {color[0]} {color[1]} {color[2]} {color[3]})" if color else ""
        self.items.append(
            f'  (polyline (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y1)}) '
            f'(xy {fmt(x2)} {fmt(y2)}) (xy {fmt(x1)} {fmt(y2)}) (xy {fmt(x1)} {fmt(y1)})) '
            f'(stroke (width {fmt(width)}) (type {style}){c}) (uuid {q(uid())}))'
        )

    def section(self, title, x1, y1, x2, y2):
        self.box(x1, y1, x2, y2, width=0.2, style="dash", color=(70, 90, 120, 1))
        self.text(title, x1 + 2.54, y1 + 1.9, size=2.032, bold=True, color=(30, 60, 120, 1))

    def sheet_link(self, name, filename, child_uuid, x, y, w, h, desc=""):
        x, y, w, h = snap(x), snap(y), snap(w), snap(h)
        lines = [
            f'  (sheet (at {fmt(x)} {fmt(y)}) (size {fmt(w)} {fmt(h)}) (fields_autoplaced)',
            f'    (stroke (width 0.3) (type solid) (color 20 70 150 1)) (fill (color 238 244 252 0.7))',
            f'    (uuid {q(child_uuid)})',
            f'    (property "Sheetname" {q(name)} (at {fmt(x)} {fmt(y - 1.5)} 0) (effects (font (size 2.0 2.0) bold) (justify left bottom)))',
            f'    (property "Sheetfile" {q(filename)} (at {fmt(x)} {fmt(y + h + 1.5)} 0) (effects (font (size 1.4 1.4)) (justify left top)))',
            f'  )',
        ]
        self.items.append("\n".join(lines))
        if desc:
            self.text(desc, x + 3.0, y + 4.0, size=1.35, color=(40, 40, 50, 1))

    def render(self, root_uuid=None, sheet_path="/"):
        # KiCad 20231120 loads cleanly in both KiCad 8 and KiCad 10
        lines = [
            '(kicad_sch (version 20231120) (generator "generate_drone_fc.py")',
            f'  (uuid {q(self.sheet_uuid)})',
            f'  (paper {q(self.paper)})',
            '  (title_block',
            f'    (title {q(self.title)})',
            '    (date "2026-12-28")',
            f'    (rev {q(self.rev)})',
            '    (company "Open Hardware / India-Sourced Design")',
            f'    (comment 1 {q(self.comment)})',
            f'    (comment 2 "Sheet {self.sheet_num} of {self.total_sheets}")',
            '    (comment 3 "Sourcing Priority: LionCircuits & Robu.in -> Element14 -> DigiKey/Mouser")',
            '  )',
            '  (lib_symbols',
        ]
        for lib_id in sorted(self.used_libs.keys()):
            lines.append(self.used_libs[lib_id])
        lines.append('  )')
        lines.extend(self.items)
        lines.append('  (sheet_instances')
        lines.append(f'    (path {q(sheet_path)} (page {q(str(self.sheet_num))}))')
        lines.append('  )')
        lines.append(')')
        return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Symbol Library Definitions
# ---------------------------------------------------------------------------

def build_library():
    lib = {}
    lib["DroneLib:R"] = make_resistor_symbol()
    lib["DroneLib:C"] = make_cap_symbol(False)
    lib["DroneLib:CP"] = make_cap_symbol(True)
    lib["DroneLib:L"] = make_inductor_symbol("DroneLib:L", "L")
    lib["DroneLib:FB"] = make_inductor_symbol("DroneLib:FB", "FB")
    lib["DroneLib:D"] = make_diode_symbol("DroneLib:D", "D")
    lib["DroneLib:D_SCH"] = make_diode_symbol("DroneLib:D_SCH", "SS14", is_schottky=True)
    lib["DroneLib:D_TVS"] = make_diode_symbol("DroneLib:D_TVS", "SMBJ30A", is_tvs=True)
    lib["DroneLib:LED"] = make_diode_symbol("DroneLib:LED", "LED", is_led=True)
    lib["DroneLib:SW_PUSH"] = make_switch_symbol()
    lib["DroneLib:Crystal"] = make_crystal_symbol()
    lib["DroneLib:NMOS"] = make_nmos_symbol()

    for p in ["+VBAT", "+9V", "+5V", "+5V_BUCK", "USB_VBUS", "+3V3", "+3V3_SNS", "CAM_PWR"]:
        lib[f"power:{p}"] = make_power_symbol(p, is_gnd=False)
    lib["power:GND"] = make_power_symbol("GND", is_gnd=True)
    lib["power:PWR_FLAG"] = make_pwr_flag_symbol()

    # Connectors
    def conn(n, val=None, width=15.24):
        pins = [(str(i), f"Pin_{i}", "L", "passive") for i in range(1, n + 1)]
        return make_box_symbol(f"DroneLib:Conn_{n}", "J", val or f"Conn_{n}", pins, width=width, pitch=2.54)

    for n in [2, 3, 4, 6, 8]:
        lib[f"DroneLib:Conn_{n}"] = conn(n)

    # TPS54360DDAR (SO-8 PowerPAD) - 5V/3.5A Buck
    lib["DroneLib:TPS54360"] = make_box_symbol(
        "DroneLib:TPS54360", "U", "TPS54360DDAR",
        pins=[
            ("1", "BOOT", "R", "passive"),
            ("2", "VIN", "L", "power_in"),
            ("3", "EN", "L", "input"),
            ("4", "RT/CLK", "L", "passive"),
            ("5", "FB", "R", "input"),
            ("6", "COMP", "L", "passive"),
            ("8", "SW", "R", "power_out"),
        ],
        bot_pins=[("7", "GND", "power_in"), ("9", "EP", "power_in")],
        width=22.86, pitch=5.08,
        footprint="Package_SO:HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.4x3.2mm",
        description="4.5-60V 3.5A Step-Down Buck Converter"
    )

    # TPS54231DRG4 (SO-8) - 9V/2A Buck
    lib["DroneLib:TPS54231"] = make_box_symbol(
        "DroneLib:TPS54231", "U", "TPS54231DRG4",
        pins=[
            ("1", "BOOT", "R", "passive"),
            ("2", "VIN", "L", "power_in"),
            ("3", "EN", "L", "input"),
            ("4", "SS", "L", "passive"),
            ("5", "VSENSE", "R", "input"),
            ("6", "COMP", "L", "passive"),
            ("8", "PH", "R", "power_out"),
        ],
        bot_pins=[("7", "GND", "power_in")],
        width=22.86, pitch=5.08,
        footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        description="3.5-28V 2A Step-Down Buck Converter"
    )

    # AP2112K-3.3 / SOT-23-5 LDO
    lib["DroneLib:LDO_3V3"] = make_box_symbol(
        "DroneLib:LDO_3V3", "U", "AP2112K-3.3",
        pins=[
            ("1", "VIN", "L", "power_in"),
            ("3", "EN", "L", "input"),
            ("5", "VOUT", "R", "power_out"),
        ],
        bot_pins=[("2", "GND", "power_in")],
        width=17.78, pitch=5.08,
        footprint="Package_TO_SOT_SMD:SOT-23-5",
        description="600mA Low-Noise 3.3V LDO"
    )

    # USB-C 16-pin simplified
    lib["DroneLib:USB_C"] = make_box_symbol(
        "DroneLib:USB_C", "J", "USB-C_16P",
        pins=[
            ("1", "VBUS", "R", "power_out"),
            ("2", "D+", "R", "bidirectional"),
            ("3", "D-", "R", "bidirectional"),
            ("4", "CC1", "R", "passive"),
            ("5", "CC2", "R", "passive"),
            ("6", "GND", "R", "power_in"),
            ("7", "SHIELD", "R", "passive"),
        ],
        width=17.78, pitch=2.54,
        footprint="Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A",
        description="USB Type-C Receptacle (USB 2.0)"
    )

    # USBLC6-2SC6 ESD
    lib["DroneLib:USBLC6"] = make_box_symbol(
        "DroneLib:USBLC6", "U", "USBLC6-2SC6",
        pins=[
            ("1", "I/O1", "L", "bidirectional"),
            ("3", "I/O2", "L", "bidirectional"),
            ("6", "I/O1_O", "R", "bidirectional"),
            ("4", "I/O2_O", "R", "bidirectional"),
        ],
        top_pins=[("5", "VBUS", "power_in")],
        bot_pins=[("2", "GND", "power_in")],
        width=17.78, pitch=5.08,
        footprint="Package_TO_SOT_SMD:SOT-23-6",
        description="USB 2.0 ESD Protection"
    )

    # STM32H743VIT6 (LQFP-100, clean functional pin grouping)
    lib["DroneLib:STM32H743"] = make_box_symbol(
        "DroneLib:STM32H743", "U", "STM32H743VIT6",
        pins=[
            # Left side: Power / Clock / Reset / Boot / Debug / USB / CAN / ADC
            ("1", "OSC_IN/PH0", "L", "input"),
            ("2", "OSC_OUT/PH1", "L", "output"),
            ("3", "NRST", "L", "input"),
            ("4", "BOOT0", "L", "input"),
            ("5", "USB_DP/PA12", "L", "bidirectional"),
            ("6", "USB_DM/PA11", "L", "bidirectional"),
            ("7", "SWDIO/PA13", "L", "bidirectional"),
            ("8", "SWCLK/PA14", "L", "input"),
            ("9", "CAN1_RX/PD0", "L", "input"),
            ("10", "CAN1_TX/PD1", "L", "output"),
            ("11", "ADC_VBAT/PC0", "L", "input"),
            ("12", "ADC_CURR/PC1", "L", "input"),
            ("13", "I2C1_SCL/PB6", "L", "bidirectional"),
            ("14", "I2C1_SDA/PB7", "L", "bidirectional"),
            ("15", "I2C2_SCL/PB10", "L", "bidirectional"),
            ("16", "I2C2_SDA/PB11", "L", "bidirectional"),
            ("17", "STAT_LED/PE3", "L", "output"),
            ("18", "ACT_LED/PE4", "L", "output"),
            ("19", "BUZZER_EN/PE2", "L", "output"),
            ("20", "LED_DATA/PA8", "L", "output"),
            # Right side: SPI1/2/3, UART1/2/3/4/6/7, SDMMC1, Motors M1-M8
            ("21", "SPI1_SCK/PA5", "R", "output"),
            ("22", "SPI1_MISO/PA6", "R", "input"),
            ("23", "SPI1_MOSI/PD7", "R", "output"),
            ("24", "IMU1_CS/PC15", "R", "output"),
            ("25", "IMU1_INT/PC4", "R", "input"),
            ("26", "SPI2_SCK/PB13", "R", "output"),
            ("27", "SPI2_MISO/PB14", "R", "input"),
            ("28", "SPI2_MOSI/PB15", "R", "output"),
            ("29", "OSD_CS/PB12", "R", "output"),
            ("30", "SPI3_SCK/PB3", "R", "output"),
            ("31", "SPI3_MISO/PB4", "R", "input"),
            ("32", "SPI3_MOSI/PB5", "R", "output"),
            ("33", "IMU2_CS/PC13", "R", "output"),
            ("34", "IMU2_INT/PC5", "R", "input"),
            ("35", "FLASH_CS/PD15", "R", "output"),
            ("36", "UART1_TX/PA9", "R", "output"),
            ("37", "UART1_RX/PA10", "R", "input"),
            ("38", "UART2_TX/PD5", "R", "output"),
            ("39", "UART2_RX/PD6", "R", "input"),
            ("40", "UART3_TX/PD8", "R", "output"),
            ("41", "UART3_RX/PD9", "R", "input"),
            ("42", "UART4_RX/PB8", "R", "input"),
            ("43", "UART4_TX/PB9", "R", "output"),
            ("44", "UART6_TX/PC6", "R", "output"),
            ("45", "UART6_RX/PC7", "R", "input"),
            ("46", "UART7_TX/PE8", "R", "output"),
            ("47", "UART7_RX/PE7", "R", "input"),
            ("48", "SD_CLK/PC12", "R", "output"),
            ("49", "SD_CMD/PD2", "R", "bidirectional"),
            ("50", "SD_D0/PC8", "R", "bidirectional"),
            ("51", "SD_D1/PC9", "R", "bidirectional"),
            ("52", "SD_D2/PC10", "R", "bidirectional"),
            ("53", "SD_D3/PC11", "R", "bidirectional"),
            ("54", "M1_TIM3CH3/PB0", "R", "output"),
            ("55", "M2_TIM3CH4/PB1", "R", "output"),
            ("56", "M3_TIM5CH1/PA0", "R", "output"),
            ("57", "M4_TIM5CH2/PA1", "R", "output"),
            ("58", "M5_TIM5CH3/PA2", "R", "output"),
            ("59", "M6_TIM5CH4/PA3", "R", "output"),
            ("60", "M7_TIM4CH1/PD12", "R", "output"),
            ("61", "M8_TIM4CH2/PD13", "R", "output"),
            # Power pins grouped neatly
            ("62", "VCAP1", "L", "passive"),
            ("63", "VCAP2", "L", "passive"),
            ("64", "VBAT", "L", "power_in"),
        ],
        top_pins=[("65", "VDD", "power_in"), ("66", "VDDA", "power_in")],
        bot_pins=[("67", "VSS", "power_in"), ("68", "VSSA", "power_in")],
        width=40.64, pitch=2.54,
        footprint="Package_QFP:LQFP-100_14x14mm_P0.5mm",
        description="STM32H743VIT6 480MHz Cortex-M7 2MB Flash 1MB RAM"
    )

    # ICM-42688-P IMU (LGA-14, SPI mode)
    lib["DroneLib:ICM42688P"] = make_box_symbol(
        "DroneLib:ICM42688P", "U", "ICM-42688-P",
        pins=[
            ("1", "SCLK", "L", "input"),
            ("2", "MOSI/SDI", "L", "input"),
            ("3", "CS", "L", "input"),
            ("4", "MISO/SDO", "R", "tri_state"),
            ("5", "INT1", "R", "output"),
        ],
        top_pins=[("6", "VDD", "power_in"), ("7", "VDDIO", "power_in")],
        bot_pins=[("8", "GND", "power_in")],
        width=22.86, pitch=3.81,
        footprint="Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y",
        description="High-Precision 6-Axis IMU (SPI)"
    )

    # BMP388 Barometer (LGA-10, I2C mode)
    lib["DroneLib:BMP388"] = make_box_symbol(
        "DroneLib:BMP388", "U", "BMP388",
        pins=[
            ("1", "SCK/SCL", "L", "input"),
            ("2", "SDI/SDA", "L", "bidirectional"),
            ("3", "SDO(ADDR)", "L", "input"),
            ("4", "CSB(I2C)", "L", "input"),
        ],
        top_pins=[("5", "VDD", "power_in"), ("6", "VDDIO", "power_in")],
        bot_pins=[("7", "GND", "power_in")],
        width=22.86, pitch=3.81,
        footprint="Package_LGA:Bosch_LGA-10_2x2mm_P0.5mm",
        description="24-bit Barometric Pressure Sensor (I2C addr 0x76)"
    )

    # BMM150 Magnetometer (WLCSP-12, I2C mode)
    lib["DroneLib:BMM150"] = make_box_symbol(
        "DroneLib:BMM150", "U", "BMM150",
        pins=[
            ("1", "SCK/SCL", "L", "input"),
            ("2", "SDI/SDA", "L", "bidirectional"),
            ("3", "SDO(ADDR)", "L", "input"),
            ("4", "CSB", "L", "input"),
            ("5", "PS(I2C)", "L", "input"),
        ],
        top_pins=[("6", "VDD", "power_in"), ("7", "VDDIO", "power_in")],
        bot_pins=[("8", "GND", "power_in")],
        width=22.86, pitch=3.81,
        footprint="Package_CSP:WLCSP-12_1.56x1.56mm_P0.4mm",
        description="3-Axis Geomagnetic Sensor (I2C addr 0x10)"
    )

    # AT7456E Analog OSD (TSSOP-28)
    lib["DroneLib:AT7456E"] = make_box_symbol(
        "DroneLib:AT7456E", "U", "AT7456E",
        pins=[
            ("1", "SCLK", "L", "input"),
            ("2", "SDIN", "L", "input"),
            ("3", "SDOUT", "L", "tri_state"),
            ("4", "CS", "L", "input"),
            ("5", "CLKIN", "L", "input"),
            ("6", "CLKOUT", "L", "output"),
            ("7", "VIN", "R", "input"),
            ("8", "VOUT", "R", "output"),
            ("9", "SAG", "R", "passive"),
        ],
        top_pins=[("10", "DVDD", "power_in"), ("11", "AVDD", "power_in"), ("12", "PVDD", "power_in")],
        bot_pins=[("13", "DGND", "power_in"), ("14", "AGND", "power_in")],
        width=25.4, pitch=3.81,
        footprint="Package_SO:TSSOP-28_4.4x9.7mm_P0.65mm",
        description="Analog On-Screen Display IC (MAX7456 compatible)"
    )

    # TJA1051T/3/1J DroneCAN Transceiver (SOIC-8)
    lib["DroneLib:TJA1051"] = make_box_symbol(
        "DroneLib:TJA1051", "U", "TJA1051T/3/1J",
        pins=[
            ("1", "TXD", "L", "input"),
            ("4", "RXD", "L", "output"),
            ("8", "S", "L", "input"),
            ("7", "CANH", "R", "bidirectional"),
            ("6", "CANL", "R", "bidirectional"),
        ],
        top_pins=[("3", "VCC", "power_in"), ("5", "VIO", "power_in")],
        bot_pins=[("2", "GND", "power_in")],
        width=22.86, pitch=5.08,
        footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        description="High-Speed 5Mbps CAN FD Transceiver"
    )

    # microSD Socket (SDMMC1 4-bit)
    lib["DroneLib:MicroSD"] = make_box_symbol(
        "DroneLib:MicroSD", "J", "MicroSD_Card",
        pins=[
            ("1", "DAT2", "L", "bidirectional"),
            ("2", "DAT3/CS", "L", "bidirectional"),
            ("3", "CMD", "L", "bidirectional"),
            ("5", "CLK", "L", "input"),
            ("7", "DAT0", "L", "bidirectional"),
            ("8", "DAT1", "L", "bidirectional"),
        ],
        top_pins=[("4", "VDD", "power_in")],
        bot_pins=[("6", "VSS", "power_in"), ("9", "SHIELD", "passive")],
        width=22.86, pitch=3.81,
        footprint="Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5",
        description="microSD Card Socket for Blackbox Logging"
    )

    # W25Q128JVSIQ NOR Flash (SOIC-8, SPI3)
    lib["DroneLib:W25Q128"] = make_box_symbol(
        "DroneLib:W25Q128", "U", "W25Q128JVSIQ",
        pins=[
            ("1", "/CS", "L", "input"),
            ("5", "DI/MOSI", "L", "input"),
            ("6", "CLK", "L", "input"),
            ("2", "DO/MISO", "R", "tri_state"),
            ("3", "/WP", "R", "input"),
            ("7", "/HOLD", "R", "input"),
        ],
        top_pins=[("8", "VCC", "power_in")],
        bot_pins=[("4", "GND", "power_in")],
        width=22.86, pitch=3.81,
        footprint="Package_SO:SOIC-8_5.23x5.23mm_P1.27mm",
        description="128Mbit SPI NOR Flash (Optional Blackbox)"
    )

    return lib


# ---------------------------------------------------------------------------
# Sheet Builders
# ---------------------------------------------------------------------------

def make_common_reg(sheet, lib, keys):
    for k in keys:
        sheet.reg(k, lib[k])


def build_power(lib, total):
    s = Sheet("power.kicad_sch", "DRONE FC — Power Supply, Protection & Sensing", 2, total,
              comment="2S-6S LiPo (7.4-25.2V) -> 5V/3.5A (TPS54360), 9V/2A (TPS54231), 3V3 MCU & 3V3_SNS LDOs")
    make_common_reg(s, lib, [
        "DroneLib:Conn_2", "DroneLib:D_TVS", "DroneLib:D_SCH", "DroneLib:CP", "DroneLib:C",
        "DroneLib:R", "DroneLib:L", "DroneLib:LED", "DroneLib:TPS54360", "DroneLib:TPS54231",
        "DroneLib:LDO_3V3",
        "power:+VBAT", "power:+9V", "power:+5V", "power:+5V_BUCK", "power:USB_VBUS",
        "power:+3V3", "power:+3V3_SNS", "power:GND", "power:PWR_FLAG"
    ])

    # Section 1: 2S-6S LiPo Input & TVS Protection
    s.section("1. 2S-6S LiPo INPUT (7.4-25.2V) & PROTECTION", 15, 20, 130, 100)
    j1 = s.add_sym("DroneLib:Conn_2", "J1", "XT60_VBAT", 35, 55, footprint="Connector_AMASS:AMASS_XT60-M_1x02_P7.20mm_Vertical",
                   mpn="XT60PW-M", supplier="Robu.in / Local")
    s.wire(j1["1"][0], j1["1"][1], 55, j1["1"][1])
    s.wire(55, j1["1"][1], 55, 42)
    s.pwr("+VBAT", 55, 42)
    s.pwr_flag(65, 42)
    s.wire(55, 42, 65, 42)
    s.wire(j1["2"][0], j1["2"][1], 55, j1["2"][1])
    s.wire(55, j1["2"][1], 55, 78)
    s.pwr("GND", 55, 78)
    s.pwr_flag(65, 78, rot=180)
    s.wire(55, 78, 65, 78)

    # TVS D1 across VBAT-GND (vertical rot=90 so cathode points up to +VBAT)
    d1 = s.add_sym("DroneLib:D_TVS", "D1", "SMBJ30A", 78, 60, rot=90, ref_off=(-5, -2), val_off=(-7, 2),
                   mpn="SMBJ30A", supplier="LionCircuits / Element14")
    s.pwr("+VBAT", 78, 48)
    s.wire(78, 48, d1["2"][0], d1["2"][1])
    s.wire(d1["1"][0], d1["1"][1], 78, 74)
    s.pwr("GND", 78, 74)

    # Bulk cap C1 470uF/35V
    c1 = s.add_sym("DroneLib:CP", "C1", "470uF/35V", 98, 60, ref_off=(3, -2), val_off=(3, 2),
                   mpn="EEU-FR1V471", supplier="Element14 / Robu.in")
    s.pwr("+VBAT", 98, 48)
    s.wire(98, 48, c1["1"][0], c1["1"][1])
    s.wire(c1["2"][0], c1["2"][1], 98, 74)
    s.pwr("GND", 98, 74)

    # Ceramic decoupling C2 100nF/50V
    c2 = s.add_sym("DroneLib:C", "C2", "100nF/50V", 116, 60, ref_off=(3, -2), val_off=(3, 2))
    s.pwr("+VBAT", 116, 48)
    s.wire(116, 48, c2["1"][0], c2["1"][1])
    s.wire(c2["2"][0], c2["2"][1], 116, 74)
    s.pwr("GND", 116, 74)

    # Section 2: 5V / 3.5A Buck (TPS54360DDAR - LionCircuits Rs 93.57)
    s.section("2. +5V / 3.5A BUCK REGULATOR (TPS54360DDAR — LionCircuits)", 140, 20, 395, 130)
    u1 = s.add_sym("DroneLib:TPS54360", "U1", "TPS54360DDAR", 245, 70,
                   ref_off=(0, -17), val_off=(0, -14), mpn="TPS54360DDAR", supplier="LionCircuits")
    # VIN + caps
    s.wire(u1["2"][0], u1["2"][1], 185, u1["2"][1])
    s.pwr("+VBAT", 185, 50)
    s.wire(185, 50, 185, u1["2"][1])
    c3 = s.add_sym("DroneLib:C", "C3", "10uF/50V", 168, 78, ref_off=(3, -2), val_off=(3, 2))
    s.wire(168, u1["2"][1], c3["1"][0], c3["1"][1])
    s.wire(168, u1["2"][1], 185, u1["2"][1])
    s.junction(185, u1["2"][1])
    s.wire(c3["2"][0], c3["2"][1], 168, 92)
    s.pwr("GND", 168, 92)

    # EN pull-up R1 100k + R2 22k divider
    r1 = s.add_sym("DroneLib:R", "R1", "100k", 200, 62, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(185, u1["2"][1], 200, u1["2"][1])
    s.wire(200, u1["2"][1], r1["1"][0], r1["1"][1])
    s.junction(200, u1["2"][1])
    s.wire(r1["2"][0], r1["2"][1], u1["3"][0], u1["3"][1])
    r2 = s.add_sym("DroneLib:R", "R2", "22k", 200, 82, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(r1["2"][0], r1["2"][1], r2["1"][0], r2["1"][1])
    s.junction(r1["2"][0], r1["2"][1])
    s.wire(r2["2"][0], r2["2"][1], 200, 92)
    s.pwr("GND", 200, 92)

    # RT/CLK R3 162k (~600kHz)
    r3 = s.add_sym("DroneLib:R", "R3", "162k", 218, 88, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(u1["4"][0], u1["4"][1], 218, u1["4"][1])
    s.wire(218, u1["4"][1], r3["1"][0], r3["1"][1])
    s.wire(r3["2"][0], r3["2"][1], 218, 98)
    s.pwr("GND", 218, 98)

    # COMP R4 15k + C5 2.2nF
    r4 = s.add_sym("DroneLib:R", "R4", "15k", 228, 94, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(u1["6"][0], u1["6"][1], 228, u1["6"][1])
    s.wire(228, u1["6"][1], r4["1"][0], r4["1"][1])
    c5 = s.add_sym("DroneLib:C", "C5", "2.2nF", 228, 108, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(r4["2"][0], r4["2"][1], c5["1"][0], c5["1"][1])
    s.wire(c5["2"][0], c5["2"][1], 228, 118)
    s.pwr("GND", 228, 118)

    # GND & EP
    s.wire(u1["7"][0], u1["7"][1], u1["7"][0], 98)
    s.pwr("GND", u1["7"][0], 98)
    s.wire(u1["9"][0], u1["9"][1], u1["9"][0], 98)
    s.pwr("GND", u1["9"][0], 98)

    # BOOT cap C6 100nF to SW
    c6 = s.add_sym("DroneLib:C", "C6", "100nF", 272, 62, ref_off=(3, -2), val_off=(3, 2))
    s.wire(u1["1"][0], u1["1"][1], 272, u1["1"][1])
    s.wire(272, u1["1"][1], c6["1"][0], c6["1"][1])
    s.wire(c6["2"][0], c6["2"][1], 272, u1["8"][1])
    s.junction(272, u1["8"][1])

    # SW -> Catch diode D2 (SS36) + Inductor L1 (10uH/4A) -> +5V_BUCK
    s.wire(u1["8"][0], u1["8"][1], 295, u1["8"][1])
    d2 = s.add_sym("DroneLib:D_SCH", "D2", "SS36", 285, 92, rot=90, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(285, u1["8"][1], d2["2"][0], d2["2"][1])
    s.junction(285, u1["8"][1])
    s.wire(d2["1"][0], d2["1"][1], 285, 104)
    s.pwr("GND", 285, 104)

    l1 = s.add_sym("DroneLib:L", "L1", "10uH/4A", 308, u1["8"][1], rot=90, ref_off=(0, -4), val_off=(0, 4))
    s.wire(295, u1["8"][1], l1["1"][0], l1["1"][1])
    s.wire(l1["2"][0], l1["2"][1], 365, l1["2"][1])
    s.pwr("+5V_BUCK", 365, 58)
    s.wire(365, 58, 365, l1["2"][1])
    s.pwr_flag(365, l1["2"][1] - 6)
    s.wire(365, l1["2"][1] - 6, 365, l1["2"][1])

    # Output caps C7, C8 22uF/16V
    c7 = s.add_sym("DroneLib:C", "C7", "22uF/16V", 332, 92, ref_off=(3, -2), val_off=(3, 2))
    s.wire(332, l1["2"][1], c7["1"][0], c7["1"][1])
    s.junction(332, l1["2"][1])
    s.wire(c7["2"][0], c7["2"][1], 332, 104)
    s.pwr("GND", 332, 104)

    c8 = s.add_sym("DroneLib:C", "C8", "22uF/16V", 350, 92, ref_off=(3, -2), val_off=(3, 2))
    s.wire(350, l1["2"][1], c8["1"][0], c8["1"][1])
    s.junction(350, l1["2"][1])
    s.wire(c8["2"][0], c8["2"][1], 350, 104)
    s.pwr("GND", 350, 104)

    # FB divider R5 52.3k / R6 10k -> ~4.98V
    r5 = s.add_sym("DroneLib:R", "R5", "52.3k", 378, 86, ref_off=(4, -2), val_off=(4, 2))
    s.wire(365, l1["2"][1], 378, l1["2"][1])
    s.wire(378, l1["2"][1], r5["1"][0], r5["1"][1])
    s.wire(r5["2"][0], r5["2"][1], 378, 96)
    s.wire(u1["5"][0], u1["5"][1], 315, u1["5"][1])
    s.wire(315, u1["5"][1], 315, 114)
    s.wire(315, 114, 378, 114)
    s.wire(378, 96, 378, 114)
    r6 = s.add_sym("DroneLib:R", "R6", "10k", 378, 118, ref_off=(4, -2), val_off=(4, 2))
    s.junction(378, 114)
    s.wire(r6["2"][0], r6["2"][1], 378, 126)
    s.pwr("GND", 378, 126)

    # Section 3: 9V / 2A Buck (TPS54231DRG4 - DJI O3/O4 & Analog VTX)
    s.section("3. +9V / 2A BUCK FOR DJI O3/O4 & VTX (TPS54231DRG4 — LionCircuits)", 140, 140, 395, 250)
    u2 = s.add_sym("DroneLib:TPS54231", "U2", "TPS54231DRG4", 245, 190,
                   ref_off=(0, -17), val_off=(0, -14), mpn="TPS54231DRG4", supplier="LionCircuits")
    s.wire(u2["2"][0], u2["2"][1], 185, u2["2"][1])
    s.pwr("+VBAT", 185, 170)
    s.wire(185, 170, 185, u2["2"][1])
    c9 = s.add_sym("DroneLib:C", "C9", "10uF/50V", 168, 198, ref_off=(3, -2), val_off=(3, 2))
    s.wire(168, u2["2"][1], c9["1"][0], c9["1"][1])
    s.wire(168, u2["2"][1], 185, u2["2"][1])
    s.junction(185, u2["2"][1])
    s.wire(c9["2"][0], c9["2"][1], 168, 212)
    s.pwr("GND", 168, 212)

    # EN pull-up R10 100k
    r10 = s.add_sym("DroneLib:R", "R10", "100k", 200, 182, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(185, u2["2"][1], 200, u2["2"][1])
    s.wire(200, u2["2"][1], r10["1"][0], r10["1"][1])
    s.junction(200, u2["2"][1])
    s.wire(r10["2"][0], r10["2"][1], u2["3"][0], u2["3"][1])

    # SS cap C10 10nF
    c10 = s.add_sym("DroneLib:C", "C10", "10nF", 215, 206, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(u2["4"][0], u2["4"][1], 215, u2["4"][1])
    s.wire(215, u2["4"][1], c10["1"][0], c10["1"][1])
    s.wire(c10["2"][0], c10["2"][1], 215, 218)
    s.pwr("GND", 215, 218)

    # COMP R9 22k + C12 2.2nF
    r9 = s.add_sym("DroneLib:R", "R9", "22k", 228, 214, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(u2["6"][0], u2["6"][1], 228, u2["6"][1])
    s.wire(228, u2["6"][1], r9["1"][0], r9["1"][1])
    c12 = s.add_sym("DroneLib:C", "C12", "2.2nF", 228, 228, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(r9["2"][0], r9["2"][1], c12["1"][0], c12["1"][1])
    s.wire(c12["2"][0], c12["2"][1], 228, 238)
    s.pwr("GND", 228, 238)

    s.wire(u2["7"][0], u2["7"][1], u2["7"][0], 218)
    s.pwr("GND", u2["7"][0], 218)

    # BOOT cap C11 100nF
    c11 = s.add_sym("DroneLib:C", "C11", "100nF", 272, 182, ref_off=(3, -2), val_off=(3, 2))
    s.wire(u2["1"][0], u2["1"][1], 272, u2["1"][1])
    s.wire(272, u2["1"][1], c11["1"][0], c11["1"][1])
    s.wire(c11["2"][0], c11["2"][1], 272, u2["8"][1])
    s.junction(272, u2["8"][1])

    # PH -> D3 (SS34) + L2 (15uH/2.5A) -> +9V
    s.wire(u2["8"][0], u2["8"][1], 295, u2["8"][1])
    d3 = s.add_sym("DroneLib:D_SCH", "D3", "SS34", 285, 212, rot=90, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(285, u2["8"][1], d3["2"][0], d3["2"][1])
    s.junction(285, u2["8"][1])
    s.wire(d3["1"][0], d3["1"][1], 285, 224)
    s.pwr("GND", 285, 224)

    l2 = s.add_sym("DroneLib:L", "L2", "15uH/2.5A", 308, u2["8"][1], rot=90, ref_off=(0, -4), val_off=(0, 4))
    s.wire(295, u2["8"][1], l2["1"][0], l2["1"][1])
    s.wire(l2["2"][0], l2["2"][1], 365, l2["2"][1])
    s.pwr("+9V", 365, 178)
    s.wire(365, 178, 365, l2["2"][1])
    s.pwr_flag(355, l2["2"][1])
    s.wire(355, l2["2"][1], 365, l2["2"][1])

    c13 = s.add_sym("DroneLib:C", "C13", "22uF/16V", 340, 212, ref_off=(3, -2), val_off=(3, 2))
    s.wire(340, l2["2"][1], c13["1"][0], c13["1"][1])
    s.junction(340, l2["2"][1])
    s.wire(c13["2"][0], c13["2"][1], 340, 224)
    s.pwr("GND", 340, 224)

    # VSENSE divider R7 102k / R8 10k -> 8.96V
    r7 = s.add_sym("DroneLib:R", "R7", "102k", 378, 206, ref_off=(4, -2), val_off=(4, 2))
    s.wire(365, l2["2"][1], 378, l2["2"][1])
    s.wire(378, l2["2"][1], r7["1"][0], r7["1"][1])
    s.wire(r7["2"][0], r7["2"][1], 378, 216)
    s.wire(u2["5"][0], u2["5"][1], 315, u2["5"][1])
    s.wire(315, u2["5"][1], 315, 234)
    s.wire(315, 234, 378, 234)
    s.wire(378, 216, 378, 234)
    r8 = s.add_sym("DroneLib:R", "R8", "10k", 378, 238, ref_off=(4, -2), val_off=(4, 2))
    s.junction(378, 234)
    s.wire(r8["2"][0], r8["2"][1], 378, 246)
    s.pwr("GND", 378, 246)

    # Section 4: USB-C OR-ing & Dual 3.3V LDOs
    s.section("4. +5V DIODE-OR & ISOLATED 3.3V LDOs", 15, 110, 130, 225)
    d4 = s.add_sym("DroneLib:D_SCH", "D4", "SS14", 48, 128, ref_off=(0, -4), val_off=(0, 4))
    s.pwr("+5V_BUCK", 32, 128)
    s.wire(32, 128, d4["1"][0], d4["1"][1])
    d5 = s.add_sym("DroneLib:D_SCH", "D5", "SS14", 48, 140, ref_off=(0, -4), val_off=(0, 4))
    s.pwr("USB_VBUS", 32, 140)
    s.wire(32, 140, d5["1"][0], d5["1"][1])
    s.wire(d4["2"][0], d4["2"][1], 68, 128)
    s.wire(d5["2"][0], d5["2"][1], 68, 140)
    s.wire(68, 128, 68, 140)
    s.pwr("+5V", 80, 128)
    s.wire(68, 128, 80, 128)
    s.pwr_flag(80, 138, rot=180)
    s.wire(80, 128, 80, 138)

    # 3V3 Digital MCU LDO
    u3 = s.add_sym("DroneLib:LDO_3V3", "U3", "AP2112K-3.3", 68, 162, ref_off=(0, -10), val_off=(0, -7),
                   mpn="AP2112K-3.3TRG1", supplier="Element14 / DigiKey")
    s.pwr("+5V", 42, 154)
    s.wire(42, 154, 42, u3["1"][1])
    s.wire(42, u3["1"][1], u3["1"][0], u3["1"][1])
    s.wire(42, u3["1"][1], 42, u3["3"][1])
    s.wire(42, u3["3"][1], u3["3"][0], u3["3"][1])
    s.junction(42, u3["1"][1])
    s.wire(u3["2"][0], u3["2"][1], u3["2"][0], 176)
    s.pwr("GND", u3["2"][0], 176)
    s.wire(u3["5"][0], u3["5"][1], 95, u3["5"][1])
    s.pwr("+3V3", 95, 152)
    s.wire(95, 152, 95, u3["5"][1])
    c14 = s.add_sym("DroneLib:C", "C14", "10uF", 95, 168, ref_off=(3, -2), val_off=(3, 2))
    s.wire(95, u3["5"][1], c14["1"][0], c14["1"][1])
    s.junction(95, u3["5"][1])
    s.wire(c14["2"][0], c14["2"][1], 95, 178)
    s.pwr("GND", 95, 178)

    # 3V3 Power LED LD1
    r11 = s.add_sym("DroneLib:R", "R11", "1k", 112, 160, ref_off=(3, -2), val_off=(3, 2))
    s.wire(95, u3["5"][1], 112, u3["5"][1])
    s.wire(112, u3["5"][1], r11["1"][0], r11["1"][1])
    ld1 = s.add_sym("DroneLib:LED", "LD1", "GREEN", 112, 172, rot=270, ref_off=(4, -2), val_off=(4, 2))
    s.wire(r11["2"][0], r11["2"][1], ld1["1"][0], ld1["1"][1])
    s.wire(ld1["2"][0], ld1["2"][1], 112, 180)
    s.pwr("GND", 112, 180)

    # 3V3_SNS Isolated Low-Noise Sensor LDO
    u4 = s.add_sym("DroneLib:LDO_3V3", "U4", "AP2112K-3.3", 68, 202, ref_off=(0, -10), val_off=(0, -7),
                   mpn="AP2112K-3.3TRG1", supplier="Element14 / DigiKey")
    s.pwr("+5V", 42, 194)
    s.wire(42, 194, 42, u4["1"][1])
    s.wire(42, u4["1"][1], u4["1"][0], u4["1"][1])
    s.wire(42, u4["1"][1], 42, u4["3"][1])
    s.wire(42, u4["3"][1], u4["3"][0], u4["3"][1])
    s.junction(42, u4["1"][1])
    s.wire(u4["2"][0], u4["2"][1], u4["2"][0], 216)
    s.pwr("GND", u4["2"][0], 216)
    s.wire(u4["5"][0], u4["5"][1], 95, u4["5"][1])
    s.pwr("+3V3_SNS", 95, 192)
    s.wire(95, 192, 95, u4["5"][1])
    c17 = s.add_sym("DroneLib:C", "C17", "10uF", 95, 208, ref_off=(3, -2), val_off=(3, 2))
    s.wire(95, u4["5"][1], c17["1"][0], c17["1"][1])
    s.junction(95, u4["5"][1])
    s.wire(c17["2"][0], c17["2"][1], 95, 218)
    s.pwr("GND", 95, 218)

    # Section 5: VBAT & Current Sensing ADC Filters
    s.section("5. BATTERY VOLTAGE & CURRENT ADC SENSING", 15, 235, 130, 280)
    r12 = s.add_sym("DroneLib:R", "R12", "180k", 38, 250, rot=90, ref_off=(0, -4), val_off=(0, 4))
    s.pwr("+VBAT", 26, 250)
    s.wire(26, 250, r12["1"][0], r12["1"][1])
    s.wire(r12["2"][0], r12["2"][1], 60, 250)
    r13 = s.add_sym("DroneLib:R", "R13", "10k", 48, 262, ref_off=(-4, -2), val_off=(-4, 2))
    s.wire(48, 250, r13["1"][0], r13["1"][1])
    s.junction(48, 250)
    s.wire(r13["2"][0], r13["2"][1], 48, 272)
    s.pwr("GND", 48, 272)
    s.glabel("ADC_VBAT", 60, 250, 0, "output")

    r14 = s.add_sym("DroneLib:R", "R14", "1k", 95, 250, rot=90, ref_off=(0, -4), val_off=(0, 4))
    s.glabel("ESC_CURR", 80, 250, 180, "input")
    s.wire(80, 250, r14["1"][0], r14["1"][1])
    s.wire(r14["2"][0], r14["2"][1], 112, 250)
    c21 = s.add_sym("DroneLib:C", "C21", "100nF", 104, 262, ref_off=(3, -2), val_off=(3, 2))
    s.wire(104, 250, c21["1"][0], c21["1"][1])
    s.junction(104, 250)
    s.wire(c21["2"][0], c21["2"][1], 104, 272)
    s.pwr("GND", 104, 272)
    s.glabel("ADC_CURR", 112, 250, 0, "output")

    return s


def build_mcu(lib, total):
    s = Sheet("mcu.kicad_sch", "DRONE FC — STM32H743VIT6 MCU, USB-C, SWD & Buzzer", 3, total,
              comment="480MHz Cortex-M7, 2MB Flash, 1MB RAM — LionCircuits & Robu.in stocked")
    make_common_reg(s, lib, [
        "DroneLib:STM32H743", "DroneLib:Crystal", "DroneLib:C", "DroneLib:R", "DroneLib:FB",
        "DroneLib:SW_PUSH", "DroneLib:USB_C", "DroneLib:USBLC6", "DroneLib:Conn_4", "DroneLib:Conn_2",
        "DroneLib:LED", "DroneLib:NMOS", "DroneLib:D_SCH",
        "power:+5V", "power:+3V3", "power:USB_VBUS", "power:GND", "power:PWR_FLAG"
    ])

    # Main MCU
    u5 = s.add_sym("DroneLib:STM32H743", "U5", "STM32H743VIT6", 220, 145,
                   ref_off=(0, -60), val_off=(0, -56), ref_size=1.8, val_size=1.8,
                   mpn="STM32H743VIT6", supplier="LionCircuits / Robu.in")

    # VDD / VDDA / VSS / VSSA
    s.pwr("+3V3", u5["65"][0], u5["65"][1] - 8)
    s.wire(u5["65"][0], u5["65"][1], u5["65"][0], u5["65"][1] - 8)
    fb1 = s.add_sym("DroneLib:FB", "FB1", "600R@100MHz", u5["66"][0], u5["66"][1] - 7.62, ref_off=(7, -2), val_off=(7, 2))
    s.wire(u5["66"][0], u5["66"][1], fb1["2"][0], fb1["2"][1])
    s.pwr_flag(u5["66"][0] + 0, u5["66"][1] - 2.54)
    s.junction(u5["66"][0], u5["66"][1] - 2.54)
    s.pwr("+3V3", fb1["1"][0], fb1["1"][1] - 6)
    s.wire(fb1["1"][0], fb1["1"][1], fb1["1"][0], fb1["1"][1] - 6)

    s.wire(u5["67"][0], u5["67"][1], u5["67"][0], u5["67"][1] + 8)
    s.pwr("GND", u5["67"][0], u5["67"][1] + 8)
    s.wire(u5["68"][0], u5["68"][1], u5["68"][0], u5["68"][1] + 8)
    s.pwr("GND", u5["68"][0], u5["68"][1] + 8)

    # Left side MCU global labels
    left_map = [
        ("5", "USB_DP"), ("6", "USB_DM"),
        ("7", "SWDIO"), ("8", "SWCLK"),
        ("9", "CAN1_RX"), ("10", "CAN1_TX"),
        ("11", "ADC_VBAT"), ("12", "ADC_CURR"),
        ("13", "I2C1_SCL"), ("14", "I2C1_SDA"),
        ("15", "I2C2_SCL"), ("16", "I2C2_SDA"),
        ("17", "STAT_LED"), ("18", "ACT_LED"),
        ("19", "BUZZER_EN"), ("20", "LED_DATA"),
    ]
    for pin_num, net in left_map:
        px, py = u5[pin_num]
        s.wire(px, py, px - 12, py)
        s.glabel(net, px - 12, py, 180, "bidirectional")

    # Right side MCU global labels
    right_map = [
        ("21", "SPI1_SCK"), ("22", "SPI1_MISO"), ("23", "SPI1_MOSI"), ("24", "IMU1_CS"), ("25", "IMU1_INT"),
        ("26", "SPI2_SCK"), ("27", "SPI2_MISO"), ("28", "SPI2_MOSI"), ("29", "OSD_CS"),
        ("30", "SPI3_SCK"), ("31", "SPI3_MISO"), ("32", "SPI3_MOSI"), ("33", "IMU2_CS"), ("34", "IMU2_INT"), ("35", "FLASH_CS"),
        ("36", "UART1_TX"), ("37", "UART1_RX"),
        ("38", "UART2_TX"), ("39", "UART2_RX"),
        ("40", "UART3_TX"), ("41", "UART3_RX"),
        ("42", "UART4_RX"), ("43", "UART4_TX"),
        ("44", "UART6_TX"), ("45", "UART6_RX"),
        ("46", "UART7_TX"), ("47", "UART7_RX"),
        ("48", "SD_CLK"), ("49", "SD_CMD"), ("50", "SD_D0"), ("51", "SD_D1"), ("52", "SD_D2"), ("53", "SD_D3"),
        ("54", "M1"), ("55", "M2"), ("56", "M3"), ("57", "M4"),
        ("58", "M5"), ("59", "M6"), ("60", "M7"), ("61", "M8"),
    ]
    for pin_num, net in right_map:
        px, py = u5[pin_num]
        s.wire(px, py, px + 14, py)
        s.glabel(net, px + 14, py, 0, "bidirectional")

    # Crystal Y1 8MHz on OSC_IN / OSC_OUT
    s.section("CLOCK (8MHz HSE)", 118, 82, 180, 118)
    y1 = s.add_sym("DroneLib:Crystal", "Y1", "8MHz", 150, 96, ref_off=(0, -4), val_off=(0, 4))
    s.wire(u5["1"][0], u5["1"][1], 162, u5["1"][1])
    s.wire(162, u5["1"][1], 162, y1["1"][1])
    s.wire(162, y1["1"][1], y1["1"][0], y1["1"][1])
    s.wire(u5["2"][0], u5["2"][1], 166, u5["2"][1])
    s.wire(166, u5["2"][1], 166, 108)
    s.wire(166, 108, 138, 108)
    s.wire(138, 108, 138, y1["2"][1])
    s.wire(138, y1["2"][1], y1["2"][0], y1["2"][1])

    c22 = s.add_sym("DroneLib:C", "C22", "20pF", 130, 102, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(y1["2"][0], y1["2"][1], 130, y1["2"][1])
    s.wire(130, y1["2"][1], c22["1"][0], c22["1"][1])
    s.wire(c22["2"][0], c22["2"][1], 130, 112)
    s.pwr("GND", 130, 112)

    c23 = s.add_sym("DroneLib:C", "C23", "20pF", 172, 102, ref_off=(3, -2), val_off=(3, 2))
    s.wire(y1["1"][0], y1["1"][1], 172, y1["1"][1])
    s.wire(172, y1["1"][1], c23["1"][0], c23["1"][1])
    s.wire(c23["2"][0], c23["2"][1], 172, 112)
    s.pwr("GND", 172, 112)

    # NRST & BOOT0
    s.wire(u5["3"][0], u5["3"][1], u5["3"][0] - 12, u5["3"][1])
    s.glabel("NRST", u5["3"][0] - 12, u5["3"][1], 180, "input")
    s.wire(u5["4"][0], u5["4"][1], u5["4"][0] - 12, u5["4"][1])
    s.glabel("BOOT0", u5["4"][0] - 12, u5["4"][1], 180, "input")

    # VCAP1, VCAP2, VBAT
    s.wire(u5["62"][0], u5["62"][1], u5["62"][0] - 12, u5["62"][1])
    c33 = s.add_sym("DroneLib:C", "C33", "2.2uF", u5["62"][0] - 12, u5["62"][1] + 6, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(u5["62"][0] - 12, u5["62"][1], c33["1"][0], c33["1"][1])
    s.wire(c33["2"][0], c33["2"][1], u5["62"][0] - 12, u5["62"][1] + 14)
    s.pwr("GND", u5["62"][0] - 12, u5["62"][1] + 14)

    s.wire(u5["63"][0], u5["63"][1], u5["63"][0] - 26, u5["63"][1])
    c34 = s.add_sym("DroneLib:C", "C34", "2.2uF", u5["63"][0] - 26, u5["63"][1] + 6, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(u5["63"][0] - 26, u5["63"][1], c34["1"][0], c34["1"][1])
    s.wire(c34["2"][0], c34["2"][1], u5["63"][0] - 26, u5["63"][1] + 14)
    s.pwr("GND", u5["63"][0] - 26, u5["63"][1] + 14)

    s.wire(u5["64"][0], u5["64"][1], u5["64"][0] - 10, u5["64"][1])
    s.pwr("+3V3", u5["64"][0] - 10, u5["64"][1] - 6)
    s.wire(u5["64"][0] - 10, u5["64"][1], u5["64"][0] - 10, u5["64"][1] - 6)

    # Decoupling bank
    s.section("MCU DECOUPLING (+3V3)", 15, 20, 120, 65)
    for i, cx in enumerate([30, 48, 66, 84, 102]):
        val = "4.7uF" if i == 0 else "100nF"
        c = s.add_sym("DroneLib:C", f"C{24+i}", val, cx, 42, ref_off=(2.5, -2), val_off=(2.5, 2))
        s.pwr("+3V3", cx, 30)
        s.wire(cx, 30, c["1"][0], c["1"][1])
        s.wire(c["2"][0], c["2"][1], cx, 55)
        s.pwr("GND", cx, 55)

    # USB-C + USBLC6-2SC6 ESD
    s.section("USB-C CONNECTOR & ESD (USBLC6-2SC6 — LionCircuits)", 15, 130, 130, 210)
    j2 = s.add_sym("DroneLib:USB_C", "J2", "USB-C", 38, 168, ref_off=(0, -14), val_off=(0, -11))
    s.pwr("USB_VBUS", j2["1"][0] + 10, j2["1"][1] - 6)
    s.wire(j2["1"][0], j2["1"][1], j2["1"][0] + 10, j2["1"][1])
    s.wire(j2["1"][0] + 10, j2["1"][1], j2["1"][0] + 10, j2["1"][1] - 6)
    s.wire(j2["6"][0], j2["6"][1], j2["6"][0] + 8, j2["6"][1])
    s.pwr("GND", j2["6"][0] + 8, j2["6"][1] + 8)
    s.wire(j2["6"][0] + 8, j2["6"][1], j2["6"][0] + 8, j2["6"][1] + 8)
    s.wire(j2["7"][0], j2["7"][1], j2["7"][0] + 8, j2["7"][1])
    s.wire(j2["7"][0] + 8, j2["7"][1], j2["6"][0] + 8, j2["6"][1])
    s.junction(j2["6"][0] + 8, j2["6"][1])

    # CC1/CC2 5.1k pull-downs
    r16 = s.add_sym("DroneLib:R", "R16", "5.1k", 58, 182, ref_off=(-4, -2), val_off=(-4, 2))
    s.wire(j2["4"][0], j2["4"][1], 58, j2["4"][1])
    s.wire(58, j2["4"][1], r16["1"][0], r16["1"][1])
    s.wire(r16["2"][0], r16["2"][1], 58, 192)
    s.pwr("GND", 58, 192)

    r17 = s.add_sym("DroneLib:R", "R17", "5.1k", 70, 182, ref_off=(3, -2), val_off=(3, 2))
    s.wire(j2["5"][0], j2["5"][1], 70, j2["5"][1])
    s.wire(70, j2["5"][1], r17["1"][0], r17["1"][1])
    s.wire(r17["2"][0], r17["2"][1], 70, 192)
    s.pwr("GND", 70, 192)

    u6 = s.add_sym("DroneLib:USBLC6", "U6", "USBLC6-2SC6", 88, 160, ref_off=(0, -14), val_off=(0, -11),
                   mpn="USBLC6-2SC6", supplier="LionCircuits / Robu.in")
    s.wire(j2["2"][0], j2["2"][1], u6["1"][0], u6["1"][1])
    s.wire(j2["3"][0], j2["3"][1], u6["3"][0], u6["3"][1])
    s.pwr("USB_VBUS", u6["5"][0], u6["5"][1] - 6)
    s.wire(u6["5"][0], u6["5"][1], u6["5"][0], u6["5"][1] - 6)
    s.wire(u6["2"][0], u6["2"][1], u6["2"][0], u6["2"][1] + 6)
    s.pwr("GND", u6["2"][0], u6["2"][1] + 6)
    s.wire(u6["6"][0], u6["6"][1], 112, u6["6"][1])
    s.glabel("USB_DP", 112, u6["6"][1], 0, "bidirectional")
    s.wire(u6["4"][0], u6["4"][1], 112, u6["4"][1])
    s.glabel("USB_DM", 112, u6["4"][1], 0, "bidirectional")

    # SWD, BOOT0 & NRST Buttons
    s.section("SWD DEBUG & BOOT/RESET", 15, 220, 130, 280)
    j3 = s.add_sym("DroneLib:Conn_4", "J3", "SWD_HDR", 38, 250, ref_off=(0, -10), val_off=(0, -7))
    s.pwr("+3V3", j3["1"][0] + 10, j3["1"][1] - 4)
    s.wire(j3["1"][0], j3["1"][1], j3["1"][0] + 10, j3["1"][1])
    s.wire(j3["1"][0] + 10, j3["1"][1], j3["1"][0] + 10, j3["1"][1] - 4)
    s.wire(j3["2"][0], j3["2"][1], j3["2"][0] + 12, j3["2"][1])
    s.glabel("SWDIO", j3["2"][0] + 12, j3["2"][1], 0, "bidirectional")
    s.wire(j3["3"][0], j3["3"][1], j3["3"][0] + 12, j3["3"][1])
    s.glabel("SWCLK", j3["3"][0] + 12, j3["3"][1], 0, "output")
    s.wire(j3["4"][0], j3["4"][1], j3["4"][0] + 10, j3["4"][1])
    s.pwr("GND", j3["4"][0] + 10, j3["4"][1] + 6)
    s.wire(j3["4"][0] + 10, j3["4"][1], j3["4"][0] + 10, j3["4"][1] + 6)

    # BOOT0 button + 10k pull-down
    sw1 = s.add_sym("DroneLib:SW_PUSH", "SW1", "BOOT0", 88, 240, ref_off=(0, -5), val_off=(0, 5))
    s.pwr("+3V3", sw1["1"][0] - 6, sw1["1"][1])
    s.wire(sw1["1"][0] - 6, sw1["1"][1], sw1["1"][0], sw1["1"][1])
    s.wire(sw1["2"][0], sw1["2"][1], 108, sw1["2"][1])
    s.glabel("BOOT0", 108, sw1["2"][1], 0, "output")
    r15 = s.add_sym("DroneLib:R", "R15", "10k", 98, 252, ref_off=(3, -2), val_off=(3, 2))
    s.wire(98, sw1["2"][1], r15["1"][0], r15["1"][1])
    s.junction(98, sw1["2"][1])
    s.wire(r15["2"][0], r15["2"][1], 98, 260)
    s.pwr("GND", 98, 260)

    # NRST button
    sw2 = s.add_sym("DroneLib:SW_PUSH", "SW2", "NRST", 88, 268, ref_off=(0, -5), val_off=(0, 5))
    s.pwr("GND", sw2["1"][0] - 6, sw2["1"][1], rot=180)
    s.wire(sw2["1"][0] - 6, sw2["1"][1], sw2["1"][0], sw2["1"][1])
    s.wire(sw2["2"][0], sw2["2"][1], 108, sw2["2"][1])
    s.glabel("NRST", 108, sw2["2"][1], 0, "output")

    # Status LEDs & Active Buzzer Driver
    s.section("STATUS LEDs & 5V ACTIVE BUZZER DRIVER", 290, 20, 400, 120)
    # STAT_LED
    s.glabel("STAT_LED", 308, 42, 180, "input")
    r20 = s.add_sym("DroneLib:R", "R20", "1k", 322, 42, rot=90, ref_off=(0, -4), val_off=(0, 4))
    s.wire(308, 42, r20["1"][0], r20["1"][1])
    ld2 = s.add_sym("DroneLib:LED", "LD2", "BLUE_STAT", 338, 42, ref_off=(0, -4), val_off=(0, 4))
    s.wire(r20["2"][0], r20["2"][1], ld2["1"][0], ld2["1"][1])
    s.wire(ld2["2"][0], ld2["2"][1], 350, 42)
    s.pwr("GND", 350, 50)
    s.wire(350, 42, 350, 50)

    # ACT_LED
    s.glabel("ACT_LED", 308, 60, 180, "input")
    r21 = s.add_sym("DroneLib:R", "R21", "1k", 322, 60, rot=90, ref_off=(0, -4), val_off=(0, 4))
    s.wire(308, 60, r21["1"][0], r21["1"][1])
    ld3 = s.add_sym("DroneLib:LED", "LD3", "AMBER_ACT", 338, 60, ref_off=(0, -4), val_off=(0, 4))
    s.wire(r21["2"][0], r21["2"][1], ld3["1"][0], ld3["1"][1])
    s.wire(ld3["2"][0], ld3["2"][1], 350, 60)
    s.pwr("GND", 350, 68)
    s.wire(350, 60, 350, 68)

    # Buzzer Driver
    s.glabel("BUZZER_EN", 308, 95, 180, "input")
    r22 = s.add_sym("DroneLib:R", "R22", "1k", 324, 95, rot=90, ref_off=(0, -4), val_off=(0, 4))
    s.wire(308, 95, r22["1"][0], r22["1"][1])
    q1 = s.add_sym("DroneLib:NMOS", "Q1", "2N7002", 342, 95, ref_off=(5, -5), val_off=(5, 5),
                   mpn="2N7002", supplier="LionCircuits / Robu.in")
    s.wire(r22["2"][0], r22["2"][1], q1["1"][0], q1["1"][1])
    s.wire(q1["2"][0], q1["2"][1], q1["2"][0], 110)
    s.pwr("GND", q1["2"][0], 110)
    r23 = s.add_sym("DroneLib:R", "R23", "100k", 332, 105, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(332, q1["1"][1], r23["1"][0], r23["1"][1])
    s.junction(332, q1["1"][1])
    s.wire(r23["2"][0], r23["2"][1], 332, 112)
    s.pwr("GND", 332, 112)

    j4 = s.add_sym("DroneLib:Conn_2", "J4", "BUZZER_5V", 376, 86, ref_off=(0, -8), val_off=(0, -5))
    s.pwr("+5V", j4["1"][0] + 10, j4["1"][1] - 6)
    s.wire(j4["1"][0], j4["1"][1], j4["1"][0] + 10, j4["1"][1])
    s.wire(j4["1"][0] + 10, j4["1"][1], j4["1"][0] + 10, j4["1"][1] - 6)
    s.wire(j4["2"][0], j4["2"][1], q1["3"][0], j4["2"][1])
    s.wire(q1["3"][0], j4["2"][1], q1["3"][0], q1["3"][1])

    return s


def build_sensors(lib, total):
    s = Sheet("sensors.kicad_sch", "DRONE FC — Dual IMUs, Barometer & Magnetometer", 4, total,
              comment="Isolated +3V3_SNS rail | Dual ICM-42688-P (SPI1/SPI3) + BMP388 + BMM150 (I2C2)")
    make_common_reg(s, lib, [
        "DroneLib:ICM42688P", "DroneLib:BMP388", "DroneLib:BMM150", "DroneLib:C", "DroneLib:R",
        "power:+3V3_SNS", "power:GND"
    ])

    # IMU 1 (Primary)
    s.section("1. PRIMARY IMU — ICM-42688-P (SPI1)", 20, 25, 195, 130)
    u7 = s.add_sym("DroneLib:ICM42688P", "U7", "ICM-42688-P", 105, 78,
                   ref_off=(0, -18), val_off=(0, -15), mpn="ICM-42688-P", supplier="LionCircuits / Robu.in")
    s.pwr("+3V3_SNS", u7["6"][0], u7["6"][1] - 8)
    s.wire(u7["6"][0], u7["6"][1], u7["6"][0], u7["6"][1] - 8)
    s.pwr("+3V3_SNS", u7["7"][0], u7["7"][1] - 8)
    s.wire(u7["7"][0], u7["7"][1], u7["7"][0], u7["7"][1] - 8)
    s.wire(u7["8"][0], u7["8"][1], u7["8"][0], u7["8"][1] + 8)
    s.pwr("GND", u7["8"][0], u7["8"][1] + 8)

    for pn, net, side in [("1", "SPI1_SCK", "L"), ("2", "SPI1_MOSI", "L"), ("3", "IMU1_CS", "L"),
                          ("4", "SPI1_MISO", "R"), ("5", "IMU1_INT", "R")]:
        px, py = u7[pn]
        if side == "L":
            s.wire(px, py, px - 18, py)
            s.glabel(net, px - 18, py, 180, "input")
        else:
            s.wire(px, py, px + 18, py)
            s.glabel(net, px + 18, py, 0, "output")

    c36 = s.add_sym("DroneLib:C", "C36", "100nF", 162, 78, ref_off=(3, -2), val_off=(3, 2))
    s.pwr("+3V3_SNS", 162, 66)
    s.wire(162, 66, c36["1"][0], c36["1"][1])
    s.wire(c36["2"][0], c36["2"][1], 162, 90)
    s.pwr("GND", 162, 90)

    c37 = s.add_sym("DroneLib:C", "C37", "1uF", 180, 78, ref_off=(3, -2), val_off=(3, 2))
    s.pwr("+3V3_SNS", 180, 66)
    s.wire(180, 66, c37["1"][0], c37["1"][1])
    s.wire(c37["2"][0], c37["2"][1], 180, 90)
    s.pwr("GND", 180, 90)

    # IMU 2 (Secondary / Redundant)
    s.section("2. SECONDARY / REDUNDANT IMU — ICM-42688-P (SPI3)", 215, 25, 395, 130)
    u8 = s.add_sym("DroneLib:ICM42688P", "U8", "ICM-42688-P", 300, 78,
                   ref_off=(0, -18), val_off=(0, -15), mpn="ICM-42688-P", supplier="LionCircuits / Robu.in")
    s.pwr("+3V3_SNS", u8["6"][0], u8["6"][1] - 8)
    s.wire(u8["6"][0], u8["6"][1], u8["6"][0], u8["6"][1] - 8)
    s.pwr("+3V3_SNS", u8["7"][0], u8["7"][1] - 8)
    s.wire(u8["7"][0], u8["7"][1], u8["7"][0], u8["7"][1] - 8)
    s.wire(u8["8"][0], u8["8"][1], u8["8"][0], u8["8"][1] + 8)
    s.pwr("GND", u8["8"][0], u8["8"][1] + 8)

    for pn, net, side in [("1", "SPI3_SCK", "L"), ("2", "SPI3_MOSI", "L"), ("3", "IMU2_CS", "L"),
                          ("4", "SPI3_MISO", "R"), ("5", "IMU2_INT", "R")]:
        px, py = u8[pn]
        if side == "L":
            s.wire(px, py, px - 18, py)
            s.glabel(net, px - 18, py, 180, "input")
        else:
            s.wire(px, py, px + 18, py)
            s.glabel(net, px + 18, py, 0, "output")

    c38 = s.add_sym("DroneLib:C", "C38", "100nF", 358, 78, ref_off=(3, -2), val_off=(3, 2))
    s.pwr("+3V3_SNS", 358, 66)
    s.wire(358, 66, c38["1"][0], c38["1"][1])
    s.wire(c38["2"][0], c38["2"][1], 358, 90)
    s.pwr("GND", 358, 90)

    c39 = s.add_sym("DroneLib:C", "C39", "1uF", 376, 78, ref_off=(3, -2), val_off=(3, 2))
    s.pwr("+3V3_SNS", 376, 66)
    s.wire(376, 66, c39["1"][0], c39["1"][1])
    s.wire(c39["2"][0], c39["2"][1], 376, 90)
    s.pwr("GND", 376, 90)

    # Barometer (BMP388 on I2C2)
    s.section("3. BAROMETER — BMP388 (I2C2, ADDR 0x76; DPS310 option)", 20, 150, 195, 255)
    u9 = s.add_sym("DroneLib:BMP388", "U9", "BMP388", 105, 205,
                   ref_off=(0, -18), val_off=(0, -15), mpn="BMP388", supplier="Robu.in / DigiKey")
    s.pwr("+3V3_SNS", u9["5"][0], u9["5"][1] - 8)
    s.wire(u9["5"][0], u9["5"][1], u9["5"][0], u9["5"][1] - 8)
    s.pwr("+3V3_SNS", u9["6"][0], u9["6"][1] - 8)
    s.wire(u9["6"][0], u9["6"][1], u9["6"][0], u9["6"][1] - 8)
    s.wire(u9["7"][0], u9["7"][1], u9["7"][0], u9["7"][1] + 8)
    s.pwr("GND", u9["7"][0], u9["7"][1] + 8)

    s.wire(u9["1"][0], u9["1"][1], u9["1"][0] - 18, u9["1"][1])
    s.glabel("I2C2_SCL", u9["1"][0] - 18, u9["1"][1], 180, "input")
    s.wire(u9["2"][0], u9["2"][1], u9["2"][0] - 18, u9["2"][1])
    s.glabel("I2C2_SDA", u9["2"][0] - 18, u9["2"][1], 180, "bidirectional")
    s.wire(u9["3"][0], u9["3"][1], u9["3"][0] - 12, u9["3"][1])
    s.pwr("GND", u9["3"][0] - 12, u9["3"][1] + 8)
    s.wire(u9["3"][0] - 12, u9["3"][1], u9["3"][0] - 12, u9["3"][1] + 8)
    s.wire(u9["4"][0], u9["4"][1], u9["4"][0] - 20, u9["4"][1])
    s.pwr("+3V3_SNS", u9["4"][0] - 20, u9["4"][1] - 8)
    s.wire(u9["4"][0] - 20, u9["4"][1], u9["4"][0] - 20, u9["4"][1] - 8)

    c40 = s.add_sym("DroneLib:C", "C40", "100nF", 162, 205, ref_off=(3, -2), val_off=(3, 2))
    s.pwr("+3V3_SNS", 162, 193)
    s.wire(162, 193, c40["1"][0], c40["1"][1])
    s.wire(c40["2"][0], c40["2"][1], 162, 217)
    s.pwr("GND", 162, 217)

    # Magnetometer (BMM150 on I2C2)
    s.section("4. MAGNETOMETER — BMM150 (I2C2, ADDR 0x10) & PULL-UPS", 215, 150, 395, 255)
    u10 = s.add_sym("DroneLib:BMM150", "U10", "BMM150", 295, 205,
                    ref_off=(0, -18), val_off=(0, -15), mpn="BMM150", supplier="Robu.in / Mouser")
    s.pwr("+3V3_SNS", u10["6"][0], u10["6"][1] - 8)
    s.wire(u10["6"][0], u10["6"][1], u10["6"][0], u10["6"][1] - 8)
    s.pwr("+3V3_SNS", u10["7"][0], u10["7"][1] - 8)
    s.wire(u10["7"][0], u10["7"][1], u10["7"][0], u10["7"][1] - 8)
    s.wire(u10["8"][0], u10["8"][1], u10["8"][0], u10["8"][1] + 8)
    s.pwr("GND", u10["8"][0], u10["8"][1] + 8)

    s.wire(u10["1"][0], u10["1"][1], u10["1"][0] - 18, u10["1"][1])
    s.glabel("I2C2_SCL", u10["1"][0] - 18, u10["1"][1], 180, "input")
    s.wire(u10["2"][0], u10["2"][1], u10["2"][0] - 18, u10["2"][1])
    s.glabel("I2C2_SDA", u10["2"][0] - 18, u10["2"][1], 180, "bidirectional")
    s.wire(u10["3"][0], u10["3"][1], u10["3"][0] - 12, u10["3"][1])
    s.pwr("GND", u10["3"][0] - 12, u10["3"][1] + 8)
    s.wire(u10["3"][0] - 12, u10["3"][1], u10["3"][0] - 12, u10["3"][1] + 8)
    s.wire(u10["4"][0], u10["4"][1], u10["4"][0] - 20, u10["4"][1])
    s.pwr("GND", u10["4"][0] - 20, u10["4"][1] + 10)
    s.wire(u10["4"][0] - 20, u10["4"][1], u10["4"][0] - 20, u10["4"][1] + 10)
    s.wire(u10["5"][0], u10["5"][1], u10["5"][0] - 28, u10["5"][1])
    s.pwr("+3V3_SNS", u10["5"][0] - 28, u10["5"][1] - 8)
    s.wire(u10["5"][0] - 28, u10["5"][1], u10["5"][0] - 28, u10["5"][1] - 8)

    # I2C2 pull-ups R24, R25 4.7k
    r24 = s.add_sym("DroneLib:R", "R24", "4.7k", 345, 200, ref_off=(3, -2), val_off=(3, 2))
    s.pwr("+3V3_SNS", 345, 188)
    s.wire(345, 188, r24["1"][0], r24["1"][1])
    s.wire(r24["2"][0], r24["2"][1], 345, 212)
    s.glabel("I2C2_SCL", 345, 212, 0, "bidirectional")

    r25 = s.add_sym("DroneLib:R", "R25", "4.7k", 368, 200, ref_off=(3, -2), val_off=(3, 2))
    s.pwr("+3V3_SNS", 368, 188)
    s.wire(368, 188, r25["1"][0], r25["1"][1])
    s.wire(r25["2"][0], r25["2"][1], 368, 212)
    s.glabel("I2C2_SDA", 368, 212, 0, "bidirectional")

    return s


def build_motor_esc(lib, total):
    s = Sheet("motor_esc.kicad_sch", "DRONE FC — 4-in-1 ESC Interface & M5-M8 Expansion", 5, total,
              comment="JST-SH 8-pin 4-in-1 ESC (DShot300/600/1200) + M5-M8 Aux Motors/Servos")
    make_common_reg(s, lib, [
        "DroneLib:Conn_8", "DroneLib:Conn_6", "DroneLib:R",
        "power:+VBAT", "power:+5V", "power:GND"
    ])

    # 4-in-1 ESC Connector J5
    s.section("1. 4-IN-1 ESC CONNECTOR (JST-SH 1.0mm, 8-PIN)", 25, 35, 210, 175)
    j5 = s.add_sym("DroneLib:Conn_8", "J5", "JST-SH_8P_ESC", 155, 105, ref_off=(0, -16), val_off=(0, -13),
                   mpn="SM08B-SRSS-TB", supplier="Robu.in / DigiKey")
    s.wire(j5["1"][0], j5["1"][1], 130, j5["1"][1])
    s.pwr("+VBAT", 130, j5["1"][1] - 6)
    s.wire(130, j5["1"][1], 130, j5["1"][1] - 6)
    s.wire(j5["2"][0], j5["2"][1], 130, j5["2"][1])
    s.pwr("GND", 130, j5["2"][1] + 6)
    s.wire(130, j5["2"][1], 130, j5["2"][1] + 6)
    s.wire(j5["3"][0], j5["3"][1], 110, j5["3"][1])
    s.glabel("ESC_CURR", 110, j5["3"][1], 180, "output")

    # M1-M4 with 33R series damping resistors
    for idx, pnum in enumerate(["4", "5", "6", "7"], start=1):
        py = j5[pnum][1]
        r = s.add_sym("DroneLib:R", f"R{25+idx}", "33R", 98, py, rot=90, ref_off=(0, -3.5), val_off=(0, 3.5))
        s.wire(r["2"][0], py, j5[pnum][0], py)
        s.wire(r["1"][0], py, 68, py)
        s.glabel(f"M{idx}", 68, py, 180, "input")

    s.wire(j5["8"][0], j5["8"][1], 110, j5["8"][1])
    s.glabel("UART4_RX", 110, j5["8"][1], 180, "output")

    # M5-M8 Auxiliary Motor / Servo Outputs
    s.section("2. M5-M8 AUXILIARY MOTORS / SERVOS (HEX/OCTO/FIXED-WING)", 230, 35, 395, 175)
    j6 = s.add_sym("DroneLib:Conn_6", "J6", "M5-M8_HDR", 345, 105, ref_off=(0, -14), val_off=(0, -11))
    s.wire(j6["1"][0], j6["1"][1], 320, j6["1"][1])
    s.pwr("+5V", 320, j6["1"][1] - 6)
    s.wire(320, j6["1"][1], 320, j6["1"][1] - 6)
    s.wire(j6["2"][0], j6["2"][1], 320, j6["2"][1])
    s.pwr("GND", 320, j6["2"][1] + 6)
    s.wire(320, j6["2"][1], 320, j6["2"][1] + 6)

    for idx, pnum in enumerate(["3", "4", "5", "6"], start=5):
        py = j6[pnum][1]
        r = s.add_sym("DroneLib:R", f"R{25+idx}", "33R", 295, py, rot=90, ref_off=(0, -3.5), val_off=(0, 3.5))
        s.wire(r["2"][0], py, j6[pnum][0], py)
        s.wire(r["1"][0], py, 265, py)
        s.glabel(f"M{idx}", 265, py, 180, "input")

    s.text("Supported ESC Protocols: DShot300 / DShot600 / DShot1200 / OneShot125 / Multishot / 50Hz PWM Servo\n"
           "Note: 33R series resistors reduce EMI and protect STM32H743 TIM outputs during ESC transients.",
           25, 195, size=1.5, color=(50, 50, 70, 1))
    return s


def build_video_osd(lib, total):
    s = Sheet("video_osd.kicad_sch", "DRONE FC — Analog OSD (AT7456E) & DJI O3/O4 Digital HD VTX", 6, total,
              comment="Dual Video Support: AT7456E Analog OSD (SPI2) + 6-pin JST-GH DJI O3/O4 / Walksnail HD")
    make_common_reg(s, lib, [
        "DroneLib:AT7456E", "DroneLib:Crystal", "DroneLib:C", "DroneLib:R",
        "DroneLib:Conn_3", "DroneLib:Conn_4", "DroneLib:Conn_6",
        "power:+9V", "power:+5V", "power:CAM_PWR", "power:GND", "power:PWR_FLAG"
    ])

    # Analog OSD IC
    s.section("1. ANALOG OSD — AT7456E (MAX7456 COMPATIBLE, SPI2)", 20, 25, 235, 185)
    u11 = s.add_sym("DroneLib:AT7456E", "U11", "AT7456E", 125, 105,
                    ref_off=(0, -24), val_off=(0, -21), mpn="AT7456E", supplier="DigiKey / Mouser / Element14")
    for pn in ["10", "11", "12"]:
        s.pwr("+5V", u11[pn][0], u11[pn][1] - 8)
        s.wire(u11[pn][0], u11[pn][1], u11[pn][0], u11[pn][1] - 8)
    for pn in ["13", "14"]:
        s.wire(u11[pn][0], u11[pn][1], u11[pn][0], u11[pn][1] + 8)
        s.pwr("GND", u11[pn][0], u11[pn][1] + 8)

    for pn, net in [("1", "SPI2_SCK"), ("2", "SPI2_MOSI"), ("3", "SPI2_MISO"), ("4", "OSD_CS")]:
        px, py = u11[pn]
        s.wire(px, py, px - 22, py)
        s.glabel(net, px - 22, py, 180, "bidirectional")

    # 27MHz Crystal
    y2 = s.add_sym("DroneLib:Crystal", "Y2", "27MHz", 75, 128, ref_off=(0, -4), val_off=(0, 4))
    s.wire(u11["5"][0], u11["5"][1], 92, u11["5"][1])
    s.wire(92, u11["5"][1], 92, y2["2"][1])
    s.wire(92, y2["2"][1], y2["2"][0], y2["2"][1])
    s.wire(u11["6"][0], u11["6"][1], 96, u11["6"][1])
    s.wire(96, u11["6"][1], 96, 138)
    s.wire(96, 138, 60, 138)
    s.wire(60, 138, 60, y2["1"][1])
    s.wire(60, y2["1"][1], y2["1"][0], y2["1"][1])

    # VIN & VOUT conditioning
    c48 = s.add_sym("DroneLib:C", "C48", "100nF", 162, u11["7"][1], rot=90, ref_off=(0, -4), val_off=(0, 4))
    s.wire(u11["7"][0], u11["7"][1], c48["1"][0], c48["1"][1])
    s.wire(c48["2"][0], c48["2"][1], 190, u11["7"][1])
    s.glabel("CAM_VIN", 190, u11["7"][1], 0, "input")
    r34 = s.add_sym("DroneLib:R", "R34", "75R", 176, u11["7"][1] + 12, ref_off=(4, -2), val_off=(4, 2))
    s.wire(176, u11["7"][1], r34["1"][0], r34["1"][1])
    s.junction(176, u11["7"][1])
    s.wire(r34["2"][0], r34["2"][1], 176, u11["7"][1] + 20)
    s.pwr("GND", 176, u11["7"][1] + 20)

    r35 = s.add_sym("DroneLib:R", "R35", "75R", 162, u11["8"][1], rot=90, ref_off=(0, -4), val_off=(0, 4))
    s.wire(u11["8"][0], u11["8"][1], r35["1"][0], r35["1"][1])
    s.wire(r35["2"][0], r35["2"][1], 190, u11["8"][1])
    s.glabel("VTX_VOUT", 190, u11["8"][1], 0, "output")

    # SAG decoupling
    c49 = s.add_sym("DroneLib:C", "C49", "220uF", 156, 130, ref_off=(4, -2), val_off=(4, 2))
    s.wire(u11["9"][0], u11["9"][1], 156, u11["9"][1])
    s.wire(156, u11["9"][1], c49["1"][0], c49["1"][1])
    s.wire(c49["2"][0], c49["2"][1], 156, 142)
    s.pwr("GND", 156, 142)

    # Analog Camera & VTX Pads + Power Selector
    s.section("2. ANALOG CAMERA & VTX PADS + 5V/9V JUMPER", 20, 200, 235, 275)
    j7 = s.add_sym("DroneLib:Conn_3", "J7", "ANALOG_CAM", 65, 238, ref_off=(0, -10), val_off=(0, -7))
    s.pwr("CAM_PWR", j7["1"][0] - 10, j7["1"][1] - 4)
    s.wire(j7["1"][0] - 10, j7["1"][1] - 4, j7["1"][0] - 10, j7["1"][1])
    s.wire(j7["1"][0] - 10, j7["1"][1], j7["1"][0], j7["1"][1])
    s.wire(j7["2"][0], j7["2"][1], j7["2"][0] - 10, j7["2"][1])
    s.pwr("GND", j7["2"][0] - 10, j7["2"][1] + 6)
    s.wire(j7["2"][0] - 10, j7["2"][1], j7["2"][0] - 10, j7["2"][1] + 6)
    s.wire(j7["3"][0], j7["3"][1], j7["3"][0] - 16, j7["3"][1])
    s.glabel("CAM_VIN", j7["3"][0] - 16, j7["3"][1], 180, "output")

    j8 = s.add_sym("DroneLib:Conn_4", "J8", "ANALOG_VTX", 145, 238, ref_off=(0, -10), val_off=(0, -7))
    s.pwr("CAM_PWR", j8["1"][0] - 10, j8["1"][1] - 4)
    s.wire(j8["1"][0] - 10, j8["1"][1] - 4, j8["1"][0] - 10, j8["1"][1])
    s.wire(j8["1"][0] - 10, j8["1"][1], j8["1"][0], j8["1"][1])
    s.wire(j8["2"][0], j8["2"][1], j8["2"][0] - 10, j8["2"][1])
    s.pwr("GND", j8["2"][0] - 10, j8["2"][1] + 6)
    s.wire(j8["2"][0] - 10, j8["2"][1], j8["2"][0] - 10, j8["2"][1] + 6)
    s.wire(j8["3"][0], j8["3"][1], j8["3"][0] - 16, j8["3"][1])
    s.glabel("VTX_VOUT", j8["3"][0] - 16, j8["3"][1], 180, "input")
    s.wire(j8["4"][0], j8["4"][1], j8["4"][0] - 16, j8["4"][1])
    s.glabel("UART7_TX", j8["4"][0] - 16, j8["4"][1], 180, "input")

    j9 = s.add_sym("DroneLib:Conn_3", "J9", "CAM_PWR_SEL", 210, 238, ref_off=(0, -10), val_off=(0, -7))
    s.pwr("+5V", j9["1"][0] - 10, j9["1"][1] - 4)
    s.wire(j9["1"][0] - 10, j9["1"][1] - 4, j9["1"][0] - 10, j9["1"][1])
    s.wire(j9["1"][0] - 10, j9["1"][1], j9["1"][0], j9["1"][1])
    s.pwr("CAM_PWR", j9["2"][0] - 12.7, j9["2"][1])
    s.wire(j9["2"][0] - 12.7, j9["2"][1], j9["2"][0], j9["2"][1])
    s.pwr_flag(j9["2"][0] - 7.62, j9["2"][1])
    s.junction(j9["2"][0] - 7.62, j9["2"][1])
    s.pwr("+9V", j9["3"][0] - 10, j9["3"][1] + 4)
    s.wire(j9["3"][0] - 10, j9["3"][1] + 4, j9["3"][0] - 10, j9["3"][1])
    s.wire(j9["3"][0] - 10, j9["3"][1], j9["3"][0], j9["3"][1])

    # Digital HD VTX (DJI O3/O4 / Walksnail standard 6-pin JST-GH)
    s.section("3. DIGITAL HD VTX PORT — DJI O3 / O4 / WALKSNAIL (JST-GH 6-PIN)", 250, 25, 400, 185)
    j10 = s.add_sym("DroneLib:Conn_6", "J10", "DJI_O3_HD_VTX", 340, 105, ref_off=(0, -14), val_off=(0, -11),
                    mpn="SM06B-GHS-TB", supplier="Robu.in / Element14")
    s.pwr("+9V", j10["1"][0] - 12, j10["1"][1] - 6)
    s.wire(j10["1"][0] - 12, j10["1"][1] - 6, j10["1"][0] - 12, j10["1"][1])
    s.wire(j10["1"][0] - 12, j10["1"][1], j10["1"][0], j10["1"][1])
    s.wire(j10["2"][0], j10["2"][1], j10["2"][0] - 10, j10["2"][1])
    s.pwr("GND", j10["2"][0] - 10, j10["2"][1] + 6)
    s.wire(j10["2"][0] - 10, j10["2"][1], j10["2"][0] - 10, j10["2"][1] + 6)
    s.wire(j10["3"][0], j10["3"][1], j10["3"][0] - 20, j10["3"][1])
    s.glabel("UART1_TX", j10["3"][0] - 20, j10["3"][1], 180, "input")
    s.wire(j10["4"][0], j10["4"][1], j10["4"][0] - 20, j10["4"][1])
    s.glabel("UART1_RX", j10["4"][0] - 20, j10["4"][1], 180, "output")
    s.wire(j10["5"][0], j10["5"][1], j10["5"][0] - 10, j10["5"][1])
    s.pwr("GND", j10["5"][0] - 10, j10["5"][1] + 6)
    s.wire(j10["5"][0] - 10, j10["5"][1], j10["5"][0] - 10, j10["5"][1] + 6)
    s.wire(j10["6"][0], j10["6"][1], j10["6"][0] - 20, j10["6"][1])
    s.glabel("UART6_RX", j10["6"][0] - 20, j10["6"][1], 180, "output")

    s.text("Standard DJI O3 / O4 / Walksnail Avatar Pinout:\n"
           "1: +9V (2A Buck)   2: GND   3: TX->VTX RX (UART1)\n"
           "4: RX<-VTX TX      5: GND   6: SBUS (optional)\n"
           "Warning: Plug-and-play cable matches Betaflight/ArduPilot standard.",
           258, 148, size=1.35, color=(50, 50, 70, 1))
    return s


def build_ports_comm(lib, total):
    s = Sheet("ports_comm.kicad_sch", "DRONE FC — External Ports, DroneCAN, Blackbox & LED", 7, total,
              comment="GPS/Compass, RC RX (ELRS/CRSF), Telemetry, DroneCAN (TJA1051), I2C, microSD, W25Q128, WS2812B")
    make_common_reg(s, lib, [
        "DroneLib:Conn_6", "DroneLib:Conn_4", "DroneLib:Conn_3", "DroneLib:Conn_2",
        "DroneLib:TJA1051", "DroneLib:MicroSD", "DroneLib:W25Q128", "DroneLib:R", "DroneLib:C",
        "power:+5V", "power:+3V3", "power:GND"
    ])

    # GPS + Compass
    s.section("1. GPS + COMPASS (JST-GH 6-PIN)", 20, 25, 130, 105)
    j11 = s.add_sym("DroneLib:Conn_6", "J11", "GPS_MAG", 85, 68, ref_off=(0, -14), val_off=(0, -11),
                    mpn="SM06B-GHS-TB", supplier="Robu.in / Element14")
    s.pwr("+5V", j11["1"][0] - 12, j11["1"][1] - 4)
    s.wire(j11["1"][0] - 12, j11["1"][1] - 4, j11["1"][0] - 12, j11["1"][1])
    s.wire(j11["1"][0] - 12, j11["1"][1], j11["1"][0], j11["1"][1])
    for pn, net, sh in [("2", "UART2_TX", "input"), ("3", "UART2_RX", "output"),
                        ("4", "I2C1_SCL", "bidirectional"), ("5", "I2C1_SDA", "bidirectional")]:
        px, py = j11[pn]
        s.wire(px, py, px - 20, py)
        s.glabel(net, px - 20, py, 180, sh)
    s.wire(j11["6"][0], j11["6"][1], j11["6"][0] - 10, j11["6"][1])
    s.pwr("GND", j11["6"][0] - 10, j11["6"][1] + 6)
    s.wire(j11["6"][0] - 10, j11["6"][1], j11["6"][0] - 10, j11["6"][1] + 6)

    # RC Receiver (ELRS/CRSF/SBUS)
    s.section("2. RC RECEIVER (ELRS / CRSF / SBUS)", 20, 115, 130, 180)
    j12 = s.add_sym("DroneLib:Conn_4", "J12", "RC_RX_UART6", 85, 150, ref_off=(0, -10), val_off=(0, -7))
    s.pwr("+5V", j12["1"][0] - 12, j12["1"][1] - 4)
    s.wire(j12["1"][0] - 12, j12["1"][1] - 4, j12["1"][0] - 12, j12["1"][1])
    s.wire(j12["1"][0] - 12, j12["1"][1], j12["1"][0], j12["1"][1])
    s.wire(j12["2"][0], j12["2"][1], j12["2"][0] - 10, j12["2"][1])
    s.pwr("GND", j12["2"][0] - 10, j12["2"][1] + 6)
    s.wire(j12["2"][0] - 10, j12["2"][1], j12["2"][0] - 10, j12["2"][1] + 6)
    s.wire(j12["3"][0], j12["3"][1], j12["3"][0] - 20, j12["3"][1])
    s.glabel("UART6_TX", j12["3"][0] - 20, j12["3"][1], 180, "input")
    s.wire(j12["4"][0], j12["4"][1], j12["4"][0] - 20, j12["4"][1])
    s.glabel("UART6_RX", j12["4"][0] - 20, j12["4"][1], 180, "output")

    # Telemetry / Companion & Spare UART & I2C
    s.section("3. TELEMETRY, SPARE UART & I2C EXPANSION", 20, 190, 130, 280)
    j13 = s.add_sym("DroneLib:Conn_4", "J13", "TELEM_UART3", 62, 222, ref_off=(0, -10), val_off=(0, -7))
    s.pwr("+5V", j13["1"][0] - 8, j13["1"][1] - 4)
    s.wire(j13["1"][0] - 8, j13["1"][1] - 4, j13["1"][0] - 8, j13["1"][1])
    s.wire(j13["1"][0] - 8, j13["1"][1], j13["1"][0], j13["1"][1])
    s.wire(j13["2"][0], j13["2"][1], j13["2"][0] - 16, j13["2"][1])
    s.glabel("UART3_TX", j13["2"][0] - 16, j13["2"][1], 180, "input")
    s.wire(j13["3"][0], j13["3"][1], j13["3"][0] - 16, j13["3"][1])
    s.glabel("UART3_RX", j13["3"][0] - 16, j13["3"][1], 180, "output")
    s.wire(j13["4"][0], j13["4"][1], j13["4"][0] - 8, j13["4"][1])
    s.pwr("GND", j13["4"][0] - 8, j13["4"][1] + 5)
    s.wire(j13["4"][0] - 8, j13["4"][1], j13["4"][0] - 8, j13["4"][1] + 5)

    j15 = s.add_sym("DroneLib:Conn_4", "J15", "I2C1_EXP", 62, 258, ref_off=(0, -10), val_off=(0, -7))
    s.pwr("+3V3", j15["1"][0] - 8, j15["1"][1] - 4)
    s.wire(j15["1"][0] - 8, j15["1"][1] - 4, j15["1"][0] - 8, j15["1"][1])
    s.wire(j15["1"][0] - 8, j15["1"][1], j15["1"][0], j15["1"][1])
    s.wire(j15["2"][0], j15["2"][1], j15["2"][0] - 16, j15["2"][1])
    s.glabel("I2C1_SCL", j15["2"][0] - 16, j15["2"][1], 180, "bidirectional")
    s.wire(j15["3"][0], j15["3"][1], j15["3"][0] - 16, j15["3"][1])
    s.glabel("I2C1_SDA", j15["3"][0] - 16, j15["3"][1], 180, "bidirectional")
    s.wire(j15["4"][0], j15["4"][1], j15["4"][0] - 8, j15["4"][1])
    s.pwr("GND", j15["4"][0] - 8, j15["4"][1] + 5)
    s.wire(j15["4"][0] - 8, j15["4"][1], j15["4"][0] - 8, j15["4"][1] + 5)

    # I2C1 pull-ups
    r36 = s.add_sym("DroneLib:R", "R36", "4.7k", 96, 250, ref_off=(3, -2), val_off=(3, 2))
    s.pwr("+3V3", 96, 238)
    s.wire(96, 238, r36["1"][0], r36["1"][1])
    s.wire(r36["2"][0], r36["2"][1], 96, 260)
    s.glabel("I2C1_SCL", 96, 260, 0, "bidirectional")

    r37 = s.add_sym("DroneLib:R", "R37", "4.7k", 112, 250, ref_off=(3, -2), val_off=(3, 2))
    s.pwr("+3V3", 112, 238)
    s.wire(112, 238, r37["1"][0], r37["1"][1])
    s.wire(r37["2"][0], r37["2"][1], 112, 260)
    s.glabel("I2C1_SDA", 112, 260, 0, "bidirectional")

    # DroneCAN (TJA1051T/3/1J)
    s.section("4. DroneCAN — TJA1051T/3/1J (Robu.in)", 145, 25, 400, 125)
    u12 = s.add_sym("DroneLib:TJA1051", "U12", "TJA1051T/3/1J", 215, 76,
                    ref_off=(0, -18), val_off=(0, -15), mpn="TJA1051T/3/1J", supplier="Robu.in / Element14")
    s.pwr("+5V", u12["3"][0], u12["3"][1] - 8)
    s.wire(u12["3"][0], u12["3"][1], u12["3"][0], u12["3"][1] - 8)
    s.pwr("+3V3", u12["5"][0], u12["5"][1] - 8)
    s.wire(u12["5"][0], u12["5"][1], u12["5"][0], u12["5"][1] - 8)
    s.wire(u12["2"][0], u12["2"][1], u12["2"][0], u12["2"][1] + 8)
    s.pwr("GND", u12["2"][0], u12["2"][1] + 8)

    s.wire(u12["1"][0], u12["1"][1], u12["1"][0] - 18, u12["1"][1])
    s.glabel("CAN1_TX", u12["1"][0] - 18, u12["1"][1], 180, "input")
    s.wire(u12["4"][0], u12["4"][1], u12["4"][0] - 18, u12["4"][1])
    s.glabel("CAN1_RX", u12["4"][0] - 18, u12["4"][1], 180, "output")
    s.wire(u12["8"][0], u12["8"][1], u12["8"][0] - 12, u12["8"][1])
    s.pwr("GND", u12["8"][0] - 12, u12["8"][1] + 8)
    s.wire(u12["8"][0] - 12, u12["8"][1], u12["8"][0] - 12, u12["8"][1] + 8)

    j16 = s.add_sym("DroneLib:Conn_4", "J16", "DRONECAN_4P", 355, 76, ref_off=(0, -10), val_off=(0, -7))
    s.pwr("+5V", j16["1"][0] - 10, j16["1"][1] - 4)
    s.wire(j16["1"][0] - 10, j16["1"][1] - 4, j16["1"][0] - 10, j16["1"][1])
    s.wire(j16["1"][0] - 10, j16["1"][1], j16["1"][0], j16["1"][1])
    s.wire(u12["7"][0], u12["7"][1], j16["2"][0], u12["7"][1])
    s.wire(j16["2"][0], u12["7"][1], j16["2"][0], j16["2"][1])
    s.wire(u12["6"][0], u12["6"][1], j16["3"][0], u12["6"][1])
    s.wire(j16["3"][0], u12["6"][1], j16["3"][0], j16["3"][1])
    s.wire(j16["4"][0], j16["4"][1], j16["4"][0] - 10, j16["4"][1])
    s.pwr("GND", j16["4"][0] - 10, j16["4"][1] + 6)
    s.wire(j16["4"][0] - 10, j16["4"][1], j16["4"][0] - 10, j16["4"][1] + 6)

    # 120R termination jumper
    r38 = s.add_sym("DroneLib:R", "R38", "120R", 285, 76, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(285, u12["7"][1], r38["1"][0], r38["1"][1])
    s.junction(285, u12["7"][1])
    s.wire(r38["2"][0], r38["2"][1], 285, u12["6"][1])
    s.junction(285, u12["6"][1])

    # Blackbox: microSD + Optional W25Q128 NOR Flash
    s.section("5. BLACKBOX LOGGING — microSD (SDMMC1) & W25Q128 (SPI3)", 145, 135, 400, 230)
    j18 = s.add_sym("DroneLib:MicroSD", "J18", "MicroSD_SDMMC1", 215, 185, ref_off=(0, -18), val_off=(0, -15),
                    mpn="DM3AT-SF-PEJM5", supplier="Robu.in / Element14")
    s.pwr("+3V3", j18["4"][0], j18["4"][1] - 6)
    s.wire(j18["4"][0], j18["4"][1], j18["4"][0], j18["4"][1] - 6)
    s.wire(j18["6"][0], j18["6"][1], j18["6"][0], j18["6"][1] + 6)
    s.pwr("GND", j18["6"][0], j18["6"][1] + 6)
    s.wire(j18["9"][0], j18["9"][1], j18["9"][0], j18["9"][1] + 6)
    s.pwr("GND", j18["9"][0], j18["9"][1] + 6)
    for pn, net in [("1", "SD_D2"), ("2", "SD_D3"), ("3", "SD_CMD"),
                    ("5", "SD_CLK"), ("7", "SD_D0"), ("8", "SD_D1")]:
        px, py = j18[pn]
        s.wire(px, py, px - 18, py)
        s.glabel(net, px - 18, py, 180, "bidirectional")

    u13 = s.add_sym("DroneLib:W25Q128", "U13", "W25Q128JVSIQ", 325, 185, ref_off=(0, -18), val_off=(0, -15),
                    mpn="W25Q128JVSIQ", supplier="Robu.in / DigiKey")
    s.pwr("+3V3", u13["8"][0], u13["8"][1] - 6)
    s.wire(u13["8"][0], u13["8"][1], u13["8"][0], u13["8"][1] - 6)
    s.wire(u13["4"][0], u13["4"][1], u13["4"][0], u13["4"][1] + 6)
    s.pwr("GND", u13["4"][0], u13["4"][1] + 6)
    for pn, net in [("1", "FLASH_CS"), ("5", "SPI3_MOSI"), ("6", "SPI3_SCK")]:
        px, py = u13[pn]
        s.wire(px, py, px - 18, py)
        s.glabel(net, px - 18, py, 180, "input")
    s.wire(u13["2"][0], u13["2"][1], u13["2"][0] + 18, u13["2"][1])
    s.glabel("SPI3_MISO", u13["2"][0] + 18, u13["2"][1], 0, "output")
    for pn in ["3", "7"]:
        px, py = u13[pn]
        s.wire(px, py, px + 10, py)
        s.pwr("+3V3", px + 10, py - 6)
        s.wire(px + 10, py, px + 10, py - 6)

    # WS2812B LED Strip + Spare UART7 (clear of A3 title block on bottom-right)
    s.section("6. WS2812B LED STRIP & SPARE UART7", 145, 240, 300, 282)
    j19 = s.add_sym("DroneLib:Conn_3", "J19", "WS2812B_LED", 205, 260, ref_off=(0, -10), val_off=(0, -7))
    s.pwr("+5V", j19["1"][0] - 10, j19["1"][1] - 4)
    s.wire(j19["1"][0] - 10, j19["1"][1] - 4, j19["1"][0] - 10, j19["1"][1])
    s.wire(j19["1"][0] - 10, j19["1"][1], j19["1"][0], j19["1"][1])
    s.wire(j19["2"][0], j19["2"][1], j19["2"][0] - 10, j19["2"][1])
    s.pwr("GND", j19["2"][0] - 10, j19["2"][1] + 5)
    s.wire(j19["2"][0] - 10, j19["2"][1], j19["2"][0] - 10, j19["2"][1] + 5)
    r39 = s.add_sym("DroneLib:R", "R39", "330R", 178, j19["3"][1], rot=90, ref_off=(0, -3.5), val_off=(0, 3.5))
    s.wire(r39["2"][0], j19["3"][1], j19["3"][0], j19["3"][1])
    s.wire(r39["1"][0], j19["3"][1], 158, j19["3"][1])
    s.glabel("LED_DATA", 158, j19["3"][1], 180, "input")

    j14 = s.add_sym("DroneLib:Conn_4", "J14", "SPARE_UART7", 272, 260, ref_off=(0, -10), val_off=(0, -7))
    s.pwr("+5V", j14["1"][0] - 10, j14["1"][1] - 4)
    s.wire(j14["1"][0] - 10, j14["1"][1] - 4, j14["1"][0] - 10, j14["1"][1])
    s.wire(j14["1"][0] - 10, j14["1"][1], j14["1"][0], j14["1"][1])
    s.wire(j14["2"][0], j14["2"][1], j14["2"][0] - 18, j14["2"][1])
    s.glabel("UART7_TX", j14["2"][0] - 18, j14["2"][1], 180, "input")
    s.wire(j14["3"][0], j14["3"][1], j14["3"][0] - 18, j14["3"][1])
    s.glabel("UART7_RX", j14["3"][0] - 18, j14["3"][1], 180, "output")
    s.wire(j14["4"][0], j14["4"][1], j14["4"][0] - 10, j14["4"][1])
    s.pwr("GND", j14["4"][0] - 10, j14["4"][1] + 5)
    s.wire(j14["4"][0] - 10, j14["4"][1], j14["4"][0] - 10, j14["4"][1] + 5)

    return s


def build_root(subsheets):
    total = 1 + len(subsheets)
    s = Sheet("DRONE_FC.kicad_sch", "DRONE FLIGHT CONTROLLER — STM32H743 (DJI-Class Architecture)", 1, total,
              comment="Hierarchical Root | 14+ Market FCs Benchmarked | LionCircuits & Robu.in Primary Sourcing")

    s.text("DRONE FLIGHT CONTROLLER (H743) — MULTI-SHEET SCHEMATIC ARCHITECTURE", 20, 18, size=3.2, bold=True, color=(15, 50, 110, 1))
    s.text("MCU: STM32H743VIT6 (480MHz, 2MB Flash, 1MB RAM) | Dual ICM-42688-P | BMP388 | BMM150 | AT7456E + DJI O3/O4 | DroneCAN | microSD + NOR Flash",
           20, 26, size=1.6, color=(60, 60, 75, 1))

    # Place 6 hierarchical sheet boxes in 3x2 grid
    coords = [
        (20, 42), (148, 42), (276, 42),
        (20, 112), (148, 112), (276, 112),
    ]
    descs = [
        "• 2S-6S LiPo (7.4-25.2V) + TVS\n• 5V/3.5A Buck (TPS54360DDAR)\n• 9V/2A Buck (TPS54231DRG4)\n• Dual 3.3V LDOs (MCU & SNS)\n• USB-C Diode-OR + VBAT/CURR ADC",
        "• STM32H743VIT6 (LQFP-100)\n• 8MHz HSE + Decoupling + VCAP\n• USB-C + USBLC6-2SC6 ESD\n• SWD Debug + BOOT0 + NRST\n• Status LEDs + 5V Buzzer Driver",
        "• Dual ICM-42688-P (SPI1 & SPI3)\n• BMP388 Barometer (I2C2, 0x76)\n• BMM150 Magnetometer (I2C2)\n• Isolated +3V3_SNS low-noise rail\n• I2C2 4.7k pull-ups",
        "• 8-pin JST-SH 4-in-1 ESC port\n• VBAT, GND, CURR, M1-M4, TLM\n• M5-M8 aux motor/servo outputs\n• 33R damping on all DShot lines\n• DShot300/600/1200 + PWM",
        "• AT7456E Analog OSD (SPI2)\n• 27MHz XTAL + 75R video term.\n• 5V/9V Camera/VTX jumper\n• 6-pin JST-GH DJI O3 / O4\n  & Walksnail HD VTX standard",
        "• GPS+Mag (JST-GH 6-pin)\n• RC RX (ELRS/CRSF/SBUS)\n• Telemetry & Spare UARTs\n• DroneCAN (TJA1051 + 120R)\n• microSD + W25Q128 + WS2812B",
    ]
    for sh, (x, y), desc in zip(subsheets, coords, descs):
        s.sheet_link(sh.title.split("—")[-1].strip(), sh.filename, sh.sheet_uuid, x, y, 112, 54, desc)

    # Bottom summary table: Market Benchmarks & Sourcing
    s.section("BENCHMARK SUMMARY (14 MARKET & OPEN-SOURCE FLIGHT CONTROLLERS REFERENCED — FULL TABLE IN README.md)", 20, 184, 388, 272)
    s.text(
        "• High-End H743 Reference Class:  Holybro Kakute H743 Wing, Matek H743-WING / H743-SLIM V3, JHEMCU H743 HD, Flytex H743 Slim PRO, CUAV X7, Pixhawk 6C (FMU-v6C), piecol/LEVIA-H7\n"
        "• Mid-Range F405 / FPV Class:     SpeedyBee F405 V3 / V4, Flywoo F405 Pro, Zerodrag Nova F405 (Robu.in), BetaFPV F411 AIO, Matek F405-HDTE, Kakute H7 Mini\n\n"
        "KEY DESIGN DECISIONS & INDIAN SOURCING PRIORITY:\n"
        "  1. LionCircuits (Primary):  STM32H743VIT6 (~Rs 1,515), ICM-42688-P, TPS54360DDAR (Rs 93.57), TPS54231DRG4 (Rs 209), USBLC6-2SC6 (Rs 61.40), 2N7002\n"
        "  2. Robu.in (Primary):       BMP388, BMM150, TJA1051T/3/1J, JST-GH/JST-SH headers, microSD socket, W25Q128JVSIQ, XT60\n"
        "  3. Element14 / DigiKey / Mouser (Fallback):  AT7456E analog OSD, AP2112K-3.3 LDOs, precision inductors, TVS SMBJ30A, 27MHz crystal\n\n"
        "FIRMWARE COMPATIBILITY:  Designed for ArduPilot (ChibiOS), PX4, Betaflight, and INAV via standard H743 peripheral mapping & DJI O3/O4 6-pin JST-GH pinout.",
        26, 196, size=1.45, color=(35, 40, 55, 1)
    )
    return s


def write_project_file():
    proj = {
        "board": {"3dviewports": [], "design_settings": {"defaults": {}, "rules": {}}, "layer_presets": []},
        "cvpcb": {"equivalence_files": []},
        "erc": {"erc_exclusions": [], "meta": {"version": 0}},
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "meta": {"filename": "DRONE_FC.kicad_pro", "version": 1},
        "net_settings": {"classes": [{"name": "Default", "clearance": 0.2, "track_width": 0.25}]},
        "pcbnew": {"last_paths": {}},
        "schematic": {"drawing": {}, "meta": {"version": 1}, "page_layout_descr_file": ""},
        "sheets": [],
        "text_variables": {}
    }
    path = os.path.join(OUT_DIR, "DRONE_FC.kicad_pro")
    with open(path, "w") as f:
        json.dump(proj, f, indent=2)


def main():
    lib = build_library()
    total = 7
    subsheets = [
        build_power(lib, total),
        build_mcu(lib, total),
        build_sensors(lib, total),
        build_motor_esc(lib, total),
        build_video_osd(lib, total),
        build_ports_comm(lib, total),
    ]
    root = build_root(subsheets)

    with open(os.path.join(OUT_DIR, root.filename), "w") as f:
        f.write(root.render(root_uuid=root.sheet_uuid, sheet_path="/"))
    for sh in subsheets:
        with open(os.path.join(OUT_DIR, sh.filename), "w") as f:
            f.write(sh.render(root_uuid=root.sheet_uuid, sheet_path=f"/{sh.sheet_uuid}"))

    write_project_file()
    print(f"Generated 7-sheet KiCad schematic project in {OUT_DIR}")


if __name__ == "__main__":
    main()
