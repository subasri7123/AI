#!/usr/bin/env python3
"""
Generate a complete, clean, multi-sheet KiCad 7 schematic project for the
ESP32-WROOM-32UE IoT Gateway (with critical schematic fixes applied).

Output directory: /home/antigravity/iot_gateway_kicad/
Sheets:
  - IOT_GATEWAY.kicad_sch   (Root sheet: Block diagram + sheet links + revision notes)
  - power.kicad_sch         (230VAC->5V HLK-20M05 + dual LM1117MP-3.3 + power LEDs)
  - mcu.kicad_sch           (ESP32-WROOM-32UE-N4 + EN/BOOT + P1 header + I2C pull-ups)
  - spi_bus.kicad_sch       (W5500 Lite + microSD socket + MikroBUS + SPI pull-ups)
  - rs485_relay.kicad_sch   (THVD1400DR + fixed LED driver + Relay 1/2 + fixed SW1/2)
"""

import os
import uuid
import math

OUT_DIR = "/home/antigravity/iot_gateway_kicad"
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
# Self-contained KiCad 7 library symbols (clean graphics, exact 2.54mm grid)
# ---------------------------------------------------------------------------

def sym_header(lib_id, ref_prefix, value_default, footprint="", datasheet="", hide_names=False, hide_numbers=False, is_power=False, description=""):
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


def make_box_symbol(lib_id, ref_prefix, value, pins, width=20.32, pitch=2.54, footprint="", description="", top_pins=None, bot_pins=None, min_height=None):
    """
    pins: list of (num, name, side, etype) where side is 'L' or 'R'
    top_pins/bot_pins: optional lists of (num, name, etype)
    Returns (sexp_str, pin_map) where pin_map[num] = (dx, dy) in symbol coords (Y up).
    """
    left_pins = [p for p in pins if p[2] == 'L']
    right_pins = [p for p in pins if p[2] == 'R']
    top_pins = top_pins or []
    bot_pins = bot_pins or []

    n_side = max(len(left_pins), len(right_pins), 1)
    h = max((n_side + 1) * pitch, min_height or 0)
    h = snap(h, 2.54)
    half_w = snap(width / 2, 1.27)
    half_h = snap(h / 2, 1.27)
    # Keep top/bottom aligned on 2.54 grid if possible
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


def build_lib_symbols():
    """Return (dict lib_id -> sexp, dict lib_id -> pin_map)."""
    libs = {}
    pmaps = {}

    # Resistor (vertical: pin1 top (0, 3.81), pin2 bot (0, -3.81))
    s, _ = sym_header("IOT:R", "R", "R", "Resistor_SMD:R_1206_3216Metric", hide_names=True, hide_numbers=True, description="Resistor")
    s += [
        '      (symbol "R_0_1"',
        '        (rectangle (start -1.016 -2.54) (end 1.016 2.54) (stroke (width 0.254) (type default)) (fill (type none)))',
        '      )',
        '      (symbol "R_1_1"',
        '        (pin passive line (at 0 3.81 270) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))',
        '        (pin passive line (at 0 -3.81 90) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))',
        '      )',
        '    )',
    ]
    libs["IOT:R"] = "\n".join(s)
    pmaps["IOT:R"] = {"1": (0, 3.81), "2": (0, -3.81)}

    # Capacitor (vertical: pin1 top (0, 3.81), pin2 bot (0, -3.81))
    s, _ = sym_header("IOT:C", "C", "C", "Capacitor_SMD:C_1206_3216Metric", hide_names=True, hide_numbers=True, description="Capacitor")
    s += [
        '      (symbol "C_0_1"',
        '        (polyline (pts (xy -2.032 -0.762) (xy 2.032 -0.762)) (stroke (width 0.508) (type default)) (fill (type none)))',
        '        (polyline (pts (xy -2.032 0.762) (xy 2.032 0.762)) (stroke (width 0.508) (type default)) (fill (type none)))',
        '      )',
        '      (symbol "C_1_1"',
        '        (pin passive line (at 0 3.81 270) (length 2.794) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))',
        '        (pin passive line (at 0 -3.81 90) (length 2.794) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))',
        '      )',
        '    )',
    ]
    libs["IOT:C"] = "\n".join(s)
    pmaps["IOT:C"] = {"1": (0, 3.81), "2": (0, -3.81)}

    # Polarized Capacitor (vertical: pin1 + top, pin2 - bot)
    s, _ = sym_header("IOT:CP", "C", "CP", "", hide_names=True, hide_numbers=True, description="Polarized Capacitor")
    s += [
        '      (symbol "CP_0_1"',
        '        (rectangle (start -2.032 0.508) (end 2.032 1.016) (stroke (width 0) (type default)) (fill (type none)))',
        '        (polyline (pts (xy -1.524 2.032) (xy -0.508 2.032)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '        (polyline (pts (xy -1.016 2.54) (xy -1.016 1.524)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '        (rectangle (start 2.032 -0.508) (end -2.032 -1.016) (stroke (width 0) (type default)) (fill (type outline)))',
        '      )',
        '      (symbol "CP_1_1"',
        '        (pin passive line (at 0 3.81 270) (length 2.794) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))',
        '        (pin passive line (at 0 -3.81 90) (length 2.794) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))',
        '      )',
        '    )',
    ]
    libs["IOT:CP"] = "\n".join(s)
    pmaps["IOT:CP"] = {"1": (0, 3.81), "2": (0, -3.81)}

    # Fuse (horizontal: pin1 left (-3.81,0), pin2 right (3.81,0))
    s, _ = sym_header("IOT:Fuse", "F", "Fuse", "Fuse:Fuseholder_Cylinder-5x20mm_Schurter_0031_8201_Horizontal_Open", hide_names=True, hide_numbers=True, description="Fuse")
    s += [
        '      (symbol "Fuse_0_1"',
        '        (rectangle (start -2.54 1.016) (end 2.54 -1.016) (stroke (width 0.254) (type default)) (fill (type none)))',
        '        (polyline (pts (xy -2.54 0) (xy 2.54 0)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '      )',
        '      (symbol "Fuse_1_1"',
        '        (pin passive line (at -3.81 0 0) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))',
        '        (pin passive line (at 3.81 0 180) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))',
        '      )',
        '    )',
    ]
    libs["IOT:Fuse"] = "\n".join(s)
    pmaps["IOT:Fuse"] = {"1": (-3.81, 0), "2": (3.81, 0)}

    # Varistor MOV (vertical)
    s, _ = sym_header("IOT:MOV", "RV", "MOV", "Varistor:RV_Disc_D12mm_W4.2mm_P7.5mm", hide_names=True, hide_numbers=True, description="Metal Oxide Varistor")
    s += [
        '      (symbol "MOV_0_1"',
        '        (rectangle (start -1.016 -2.54) (end 1.016 2.54) (stroke (width 0.254) (type default)) (fill (type none)))',
        '        (polyline (pts (xy -1.778 2.286) (xy 1.778 -1.524) (xy 1.778 -2.54)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '      )',
        '      (symbol "MOV_1_1"',
        '        (pin passive line (at 0 3.81 270) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))',
        '        (pin passive line (at 0 -3.81 90) (length 1.27) (name "~" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))',
        '      )',
        '    )',
    ]
    libs["IOT:MOV"] = "\n".join(s)
    pmaps["IOT:MOV"] = {"1": (0, 3.81), "2": (0, -3.81)}

    # Diode (horizontal: 1=K left, 2=A right — standard KiCad convention)
    s, _ = sym_header("IOT:D", "D", "1N4007G-T", "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal", hide_names=True, description="Diode")
    s += [
        '      (symbol "D_0_1"',
        '        (polyline (pts (xy -1.27 1.27) (xy -1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '        (polyline (pts (xy 1.27 1.27) (xy 1.27 -1.27) (xy -1.27 0) (xy 1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '      )',
        '      (symbol "D_1_1"',
        '        (pin passive line (at -3.81 0 0) (length 2.54) (name "K" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))',
        '        (pin passive line (at 3.81 0 180) (length 2.54) (name "A" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016)))))',
        '      )',
        '    )',
    ]
    libs["IOT:D"] = "\n".join(s)
    pmaps["IOT:D"] = {"1": (-3.81, 0), "2": (3.81, 0)}

    # TVS Diode (vertical: 1=K top, 2=A bot)
    s, _ = sym_header("IOT:D_TVS", "D", "SA5.5A", "Diode_THT:D_DO-15_P12.70mm_Horizontal", hide_names=True, description="Unidirectional TVS Diode")
    s += [
        '      (symbol "D_TVS_0_1"',
        '        (polyline (pts (xy -1.27 1.27) (xy 1.27 1.27) (xy 1.27 0.762)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '        (polyline (pts (xy -1.27 1.27) (xy -1.27 1.778)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '        (polyline (pts (xy -1.27 -1.27) (xy 1.27 -1.27) (xy 0 1.27) (xy -1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '      )',
        '      (symbol "D_TVS_1_1"',
        '        (pin passive line (at 0 3.81 270) (length 2.54) (name "K" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))',
        '        (pin passive line (at 0 -3.81 90) (length 2.54) (name "A" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016)))))',
        '      )',
        '    )',
    ]
    libs["IOT:D_TVS"] = "\n".join(s)
    pmaps["IOT:D_TVS"] = {"1": (0, 3.81), "2": (0, -3.81)}

    # LED (vertical: 2=A top, 1=K bot)
    s, _ = sym_header("IOT:LED", "D", "MP008280", "LED_SMD:LED_1206_3216Metric", hide_names=True, description="LED")
    s += [
        '      (symbol "LED_0_1"',
        '        (polyline (pts (xy -1.27 -1.27) (xy 1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '        (polyline (pts (xy -1.27 1.27) (xy 1.27 1.27) (xy 0 -1.27) (xy -1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '        (polyline (pts (xy 1.778 -0.254) (xy 3.302 -1.778)) (stroke (width 0.1524) (type default)) (fill (type none)))',
        '        (polyline (pts (xy 1.778 0.762) (xy 3.302 -0.762)) (stroke (width 0.1524) (type default)) (fill (type none)))',
        '      )',
        '      (symbol "LED_1_1"',
        '        (pin passive line (at 0 3.81 270) (length 2.54) (name "A" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016)))))',
        '        (pin passive line (at 0 -3.81 90) (length 2.54) (name "K" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))',
        '      )',
        '    )',
    ]
    libs["IOT:LED"] = "\n".join(s)
    pmaps["IOT:LED"] = {"2": (0, 3.81), "1": (0, -3.81)}

    # Push Button (horizontal: 1 left, 2 right)
    s, _ = sym_header("IOT:SW_Push", "S", "SW_Push", "Button_Switch_SMD:SW_SPST_PTS645", hide_names=True, description="Push Button")
    s += [
        '      (symbol "SW_Push_0_1"',
        '        (circle (center -2.032 0) (radius 0.508) (stroke (width 0) (type default)) (fill (type none)))',
        '        (circle (center 2.032 0) (radius 0.508) (stroke (width 0) (type default)) (fill (type none)))',
        '        (polyline (pts (xy -2.54 1.27) (xy 2.54 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '        (polyline (pts (xy 0 1.27) (xy 0 2.54)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '      )',
        '      (symbol "SW_Push_1_1"',
        '        (pin passive line (at -5.08 0 0) (length 2.54) (name "1" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))',
        '        (pin passive line (at 5.08 0 180) (length 2.54) (name "2" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016)))))',
        '      )',
        '    )',
    ]
    libs["IOT:SW_Push"] = "\n".join(s)
    pmaps["IOT:SW_Push"] = {"1": (-5.08, 0), "2": (5.08, 0)}

    # SPDT Slide Switch OS102011MA1QN1: pin 2 = COMMON (left), pin 1 = A (right top), pin 3 = B (right bot)
    s, _ = sym_header("IOT:SW_SPDT", "SW", "OS102011MA1QN1", "Button_Switch_THT:SW_Slide_SPDT_Straight_CK_OS102011MS2Q", hide_names=False, description="SPDT Slide Switch (Pin 2 = Common)")
    s += [
        '      (symbol "SW_SPDT_0_1"',
        '        (circle (center -2.032 0) (radius 0.508) (stroke (width 0) (type default)) (fill (type none)))',
        '        (circle (center 2.032 2.54) (radius 0.508) (stroke (width 0) (type default)) (fill (type none)))',
        '        (circle (center 2.032 -2.54) (radius 0.508) (stroke (width 0) (type default)) (fill (type none)))',
        '        (polyline (pts (xy -1.524 0.254) (xy 1.524 2.286)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '      )',
        '      (symbol "SW_SPDT_1_1"',
        '        (pin passive line (at -5.08 0 0) (length 2.54) (name "COM" (effects (font (size 0.889 0.889)))) (number "2" (effects (font (size 1.016 1.016)))))',
        '        (pin passive line (at 5.08 2.54 180) (length 2.54) (name "A" (effects (font (size 0.889 0.889)))) (number "1" (effects (font (size 1.016 1.016)))))',
        '        (pin passive line (at 5.08 -2.54 180) (length 2.54) (name "B" (effects (font (size 0.889 0.889)))) (number "3" (effects (font (size 1.016 1.016)))))',
        '      )',
        '    )',
    ]
    libs["IOT:SW_SPDT"] = "\n".join(s)
    pmaps["IOT:SW_SPDT"] = {"2": (-5.08, 0), "1": (5.08, 2.54), "3": (5.08, -2.54)}

    # NPN BJT BC33725TA (Base left, Collector top, Emitter bot)
    s, _ = sym_header("IOT:BC337", "Q", "BC33725TA", "Package_TO_SOT_THT:TO-92_Inline", hide_names=True, description="NPN Transistor 45V 0.8A")
    s += [
        '      (symbol "BC337_0_1"',
        '        (circle (center 0.635 0) (radius 2.794) (stroke (width 0.254) (type default)) (fill (type none)))',
        '        (polyline (pts (xy -0.635 1.905) (xy -0.635 -1.905)) (stroke (width 0.508) (type default)) (fill (type none)))',
        '        (polyline (pts (xy -0.635 0.635) (xy 1.27 2.54)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '        (polyline (pts (xy -0.635 -0.635) (xy 1.27 -2.54)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '        (polyline (pts (xy -2.54 0) (xy -0.635 0)) (stroke (width 0.254) (type default)) (fill (type none)))',
        '      )',
        '      (symbol "BC337_1_1"',
        '        (pin input line (at -5.08 0 0) (length 2.54) (name "B" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016)))))',
        '        (pin passive line (at 1.27 5.08 270) (length 2.54) (name "C" (effects (font (size 1.016 1.016)))) (number "3" (effects (font (size 1.016 1.016)))))',
        '        (pin passive line (at 1.27 -5.08 90) (length 2.54) (name "E" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))',
        '      )',
        '    )',
    ]
    libs["IOT:BC337"] = "\n".join(s)
    pmaps["IOT:BC337"] = {"2": (-5.08, 0), "3": (1.27, 5.08), "1": (1.27, -5.08)}

    # Common Mode Choke RC112-0.5-10M
    libs["IOT:CMC"], pmaps["IOT:CMC"] = make_box_symbol(
        "IOT:CMC", "L", "RC112-0.5-10M",
        [("1", "L_IN", "L", "passive"), ("2", "N_IN", "L", "passive"),
         ("3", "L_OUT", "R", "passive"), ("4", "N_OUT", "R", "passive")],
        width=15.24, pitch=5.08, description="Common Mode Choke 10mH 0.5A"
    )

    # HLK-20M05 AC-DC Module
    libs["IOT:HLK20M05"], pmaps["IOT:HLK20M05"] = make_box_symbol(
        "IOT:HLK20M05", "PS", "HLK-20M05",
        [("1", "AC(L)", "L", "power_in"), ("2", "AC(N)", "L", "power_in"),
         ("4", "+VO (5V)", "R", "power_out"), ("3", "-VO (GND)", "R", "power_out")],
        width=20.32, pitch=5.08, footprint="Converter_ACDC:Converter_ACDC_HiLink_HLK-PMxx",
        description="230VAC to 5VDC 4A 20W AC-DC Module"
    )

    # LM1117MP-3.3/NOPB LDO
    libs["IOT:LM1117_3V3"], pmaps["IOT:LM1117_3V3"] = make_box_symbol(
        "IOT:LM1117_3V3", "U", "LM1117MP-3.3/NOPB",
        [("3", "IN", "L", "power_in"), ("2", "OUT", "R", "power_out"), ("4", "TAB(OUT)", "R", "passive")],
        bot_pins=[("1", "GND", "power_in")],
        width=17.78, pitch=5.08, footprint="Package_TO_SOT_SMD:SOT-223-3_TabPin2",
        description="800mA Fixed 3.3V LDO Regulator (FIXED from 2.5V)"
    )

    # 2-pin Terminal Block
    libs["IOT:Conn_2"], pmaps["IOT:Conn_2"] = make_box_symbol(
        "IOT:Conn_2", "J", "282836-2",
        [("1", "1", "L", "passive"), ("2", "2", "L", "passive")],
        width=7.62, pitch=2.54, footprint="TerminalBlock_TE-Connectivity:TerminalBlock_TE_282836-2_1x02_P5.00mm_Horizontal",
        description="2-pin Terminal Block"
    )

    # 6-pin Programming Header
    libs["IOT:Conn_6"], pmaps["IOT:Conn_6"] = make_box_symbol(
        "IOT:Conn_6", "J", "TSW-106-23-L-S",
        [("1", "TX0", "L", "passive"), ("2", "RX0", "L", "passive"),
         ("3", "BOOT", "L", "passive"), ("4", "EN", "L", "passive"),
         ("5", "GND", "L", "passive"), ("6", "3.3V", "L", "passive")],
        width=12.7, pitch=2.54, footprint="Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
        description="6-pin UART Programming Header"
    )

    # ESP32-WROOM-32UE-N4 (compact clean pinout matching schematic)
    esp_pins = [
        ("2", "3V3", "L", "power_in"),
        ("3", "EN", "L", "input"),
        ("4", "SENSOR_VP", "L", "input"),
        ("5", "SENSOR_VN", "L", "input"),
        ("6", "IO34", "L", "input"),
        ("7", "IO35", "L", "input"),
        ("8", "IO32", "L", "bidirectional"),
        ("9", "IO33", "L", "bidirectional"),
        ("10", "IO25", "L", "bidirectional"),
        ("11", "IO26", "L", "bidirectional"),
        ("12", "IO27", "L", "bidirectional"),
        ("13", "IO14", "L", "bidirectional"),
        ("14", "IO12", "L", "bidirectional"),
        ("16", "IO13", "L", "bidirectional"),
        ("23", "IO15", "R", "bidirectional"),
        ("24", "IO2", "R", "bidirectional"),
        ("25", "IO0", "R", "bidirectional"),
        ("26", "IO4", "R", "bidirectional"),
        ("27", "IO16", "R", "bidirectional"),
        ("28", "IO17", "R", "bidirectional"),
        ("29", "IO5", "R", "bidirectional"),
        ("30", "IO18", "R", "bidirectional"),
        ("31", "IO19", "R", "bidirectional"),
        ("33", "IO21", "R", "bidirectional"),
        ("34", "RXD0", "R", "input"),
        ("35", "TXD0", "R", "output"),
        ("36", "IO22", "R", "bidirectional"),
        ("37", "IO23", "R", "bidirectional"),
    ]
    libs["IOT:ESP32_WROOM_32UE"], pmaps["IOT:ESP32_WROOM_32UE"] = make_box_symbol(
        "IOT:ESP32_WROOM_32UE", "U", "ESP32-WROOM-32UE-N4",
        esp_pins,
        bot_pins=[("1", "GND", "power_in")],
        width=30.48, pitch=2.54, footprint="RF_Module:ESP32-WROOM-32U",
        description="ESP32-WROOM-32UE-N4 Wi-Fi/BT Module 4MB Flash"
    )

    # W5500 Lite Ethernet Module
    libs["IOT:W5500_Lite"], pmaps["IOT:W5500_Lite"] = make_box_symbol(
        "IOT:W5500_Lite", "W", "W5500_Lite_Module",
        [("1", "GND", "L", "power_in"), ("2", "GND", "L", "passive"),
         ("3", "MOSI", "L", "input"), ("4", "SCLK", "L", "input"),
         ("5", "CS", "L", "input"), ("6", "INT", "L", "output"),
         ("7", "MISO", "R", "output"), ("8", "RST", "R", "input"),
         ("9", "NC", "R", "no_connect"), ("10", "3V3", "R", "power_in"),
         ("11", "3V3", "R", "passive"), ("12", "GND", "R", "passive")],
        width=20.32, pitch=2.54, description="Wiznet W5500 Lite Ethernet Module"
    )

    # microSD Card Socket
    libs["IOT:MicroSD"], pmaps["IOT:MicroSD"] = make_box_symbol(
        "IOT:MicroSD", "J", "microSD_Card_Socket",
        [("2", "CS", "L", "input"), ("3", "MOSI", "L", "input"),
         ("5", "CLK", "L", "input"), ("7", "MISO", "L", "output"),
         ("9", "CARD_DET", "L", "output"),
         ("4", "VDD", "R", "power_in"), ("6", "VSS", "R", "power_in"),
         ("10", "SHELL", "R", "passive"), ("1", "NC", "R", "no_connect"),
         ("8", "NC", "R", "no_connect")],
        width=20.32, pitch=2.54, description="microSD Card Socket (SPI Mode)"
    )

    # MikroBUS Socket MB1
    libs["IOT:MikroBUS"], pmaps["IOT:MikroBUS"] = make_box_symbol(
        "IOT:MikroBUS", "MB", "MikroBUS_Socket",
        [("1", "AN", "L", "bidirectional"), ("2", "RST", "L", "input"),
         ("3", "CS", "L", "input"), ("4", "SCK", "L", "input"),
         ("5", "MISO", "L", "output"), ("6", "MOSI", "L", "input"),
         ("7", "+3.3V", "L", "power_in"), ("8", "GND", "L", "power_in"),
         ("16", "PWM", "R", "input"), ("15", "INT", "R", "output"),
         ("14", "RX", "R", "output"), ("13", "TX", "R", "input"),
         ("12", "SCL", "R", "bidirectional"), ("11", "SDA", "R", "bidirectional"),
         ("10", "+5V", "R", "power_in"), ("9", "GND", "R", "power_in")],
        width=22.86, pitch=2.54, description="MikroBUS Click Socket"
    )

    # THVD1400DR RS-485 Transceiver
    libs["IOT:THVD1400DR"], pmaps["IOT:THVD1400DR"] = make_box_symbol(
        "IOT:THVD1400DR", "U", "THVD1400DR",
        [("1", "R", "L", "output"), ("2", "~{RE}", "L", "input"),
         ("3", "DE", "L", "input"), ("4", "D", "L", "input"),
         ("6", "A", "R", "bidirectional"), ("7", "B", "R", "bidirectional")],
        top_pins=[("8", "VCC", "power_in")],
        bot_pins=[("5", "GND", "power_in")],
        width=17.78, pitch=5.08, footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        min_height=20.32, description="RS-485 Transceiver 3.3V-5V +/-12kV ESD"
    )

    # SM712-02HTG TVS Array (SOT-23)
    libs["IOT:SM712"], pmaps["IOT:SM712"] = make_box_symbol(
        "IOT:SM712", "D", "SM712-02HTG",
        [("1", "B", "L", "passive"), ("2", "A", "L", "passive")],
        bot_pins=[("3", "GND", "passive")],
        width=12.7, pitch=2.54, footprint="Package_TO_SOT_SMD:SOT-23",
        description="RS-485 Asymmetrical TVS Diode Array"
    )

    # PC817-B Optocoupler
    libs["IOT:PC817"], pmaps["IOT:PC817"] = make_box_symbol(
        "IOT:PC817", "U", "PC817-B",
        [("1", "A", "L", "passive"), ("2", "K", "L", "passive"),
         ("4", "C", "R", "passive"), ("3", "E", "R", "passive")],
        width=15.24, pitch=5.08, footprint="Package_DIP:DIP-4_W7.62mm",
        description="Optocoupler DIP-4"
    )

    # ALDP105W 5V Relay (SPST-NO)
    libs["IOT:ALDP105W"], pmaps["IOT:ALDP105W"] = make_box_symbol(
        "IOT:ALDP105W", "K", "ALDP105W",
        [("1", "COIL+", "L", "passive"), ("4", "COIL-", "L", "passive"),
         ("2", "COM", "R", "passive"), ("3", "NO", "R", "passive")],
        width=17.78, pitch=5.08, description="Panasonic 5V SPST-NO 5A/250VAC Relay"
    )

    # Power Symbols (+5V, +3.3V, +3.3V_MK, GND, PWR_FLAG)
    for pwr_name, is_gnd in [("+5V", False), ("+3.3V", False), ("+3.3V_MK", False), ("GND", True)]:
        lib_id = f"power:{pwr_name}"
        s, _ = sym_header(lib_id, "#PWR", pwr_name, hide_names=True, hide_numbers=True, is_power=True, description=f"Power symbol {pwr_name}")
        if is_gnd:
            s += [
                f'      (symbol "{pwr_name}_0_1"',
                '        (polyline (pts (xy 0 0) (xy 0 -1.27) (xy 1.27 -1.27) (xy 0 -2.54) (xy -1.27 -1.27) (xy 0 -1.27)) (stroke (width 0) (type default)) (fill (type none)))',
                '      )',
                f'      (symbol "{pwr_name}_1_1"',
                '        (pin power_in line (at 0 0 270) (length 0) hide (name "GND" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))',
                '      )',
                '    )',
            ]
        else:
            s += [
                f'      (symbol "{pwr_name}_0_1"',
                '        (polyline (pts (xy -0.762 1.27) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none)))',
                '        (polyline (pts (xy 0 0) (xy 0 2.54)) (stroke (width 0) (type default)) (fill (type none)))',
                '        (polyline (pts (xy 0 2.54) (xy 0.762 1.27)) (stroke (width 0) (type default)) (fill (type none)))',
                '      )',
                f'      (symbol "{pwr_name}_1_1"',
                f'        (pin power_in line (at 0 0 90) (length 0) hide (name {q(pwr_name)} (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))',
                '      )',
                '    )',
            ]
        libs[lib_id] = "\n".join(s)
        pmaps[lib_id] = {"1": (0, 0)}

    # PWR_FLAG
    s, _ = sym_header("power:PWR_FLAG", "#FLG", "PWR_FLAG", hide_names=True, hide_numbers=True, is_power=True, description="Power flag for ERC")
    s += [
        '      (symbol "PWR_FLAG_0_0"',
        '        (pin power_out line (at 0 0 90) (length 0) hide (name "pwr" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))',
        '      )',
        '      (symbol "PWR_FLAG_0_1"',
        '        (polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27)) (stroke (width 0) (type default)) (fill (type none)))',
        '      )',
        '    )',
    ]
    libs["power:PWR_FLAG"] = "\n".join(s)
    pmaps["power:PWR_FLAG"] = {"1": (0, 0)}

    # P-MOSFET BSS84 (SOT-23: 1=G left, 2=S top, 3=D bottom)
    libs["IOT:BSS84"], pmaps["IOT:BSS84"] = make_box_symbol(
        "IOT:BSS84", "Q", "BSS84",
        [("1", "G", "L", "input")],
        top_pins=[("2", "S", "passive")],
        bot_pins=[("3", "D", "passive")],
        width=10.16, pitch=2.54, min_height=7.62,
        footprint="Package_TO_SOT_SMD:SOT-23",
        description="P-Channel MOSFET 50V 130mA (SOT-23) - RX LED high-side driver"
    )

    return libs, pmaps


LIBS, PMAPS = build_lib_symbols()


# ---------------------------------------------------------------------------
# Schematic Builder Helper
# ---------------------------------------------------------------------------

class Sheet:
    def __init__(self, filename, title, sheet_uuid=None, paper="A3"):
        self.filename = filename
        self.title = title
        self.uuid = sheet_uuid or uid()
        self.paper = paper
        self.used_libs = set()
        self.items = []
        self.pwr_idx = 1
        self.flg_idx = 1

    def pin_pos(self, lib_id, x, y, rot, pin_num):
        """Convert symbol-local pin coords (Y up) to schematic coords (Y down)."""
        dx, dy = PMAPS[lib_id][str(pin_num)]
        # Rotate (dx, dy) CCW by rot degrees in Y-up frame
        r = math.radians(rot)
        rx = dx * math.cos(r) - dy * math.sin(r)
        ry = dx * math.sin(r) + dy * math.cos(r)
        return (round(x + rx, 4), round(y - ry, 4))

    def place(self, lib_id, ref, val, x, y, rot=0, ref_off=None, val_off=None, footprint="", hide_val=False, hide_ref=False, project_name="IOT_GATEWAY", root_uuid=None, sheet_path="/"):
        self.used_libs.add(lib_id)
        x, y = round(x, 4), round(y, 4)
        suuid = uid()
        is_pwr = lib_id.startswith("power:")
        if ref_off is None:
            ref_off = (0, -3.81) if not is_pwr else (0, 3.81)
        if val_off is None:
            val_off = (0, 3.81) if not is_pwr else (0, 3.81 if lib_id == "power:GND" else -3.81)
        rx, ry = round(x + ref_off[0], 4), round(y + ref_off[1], 4)
        vx, vy = round(x + val_off[0], 4), round(y + val_off[1], 4)
        hr = " hide" if (hide_ref or is_pwr) else ""
        hv = " hide" if hide_val else ""
        in_bom = "no" if is_pwr else "yes"
        on_board = "no" if is_pwr else "yes"
        lines = [
            f'  (symbol (lib_id {q(lib_id)}) (at {fmt(x)} {fmt(y)} {rot}) (unit 1)',
            f'    (in_bom {in_bom}) (on_board {on_board}) (dnp no) (uuid {q(suuid)})',
            f'    (property "Reference" {q(ref)} (at {fmt(rx)} {fmt(ry)} 0) (effects (font (size 1.016 1.016)){hr}))',
            f'    (property "Value" {q(val)} (at {fmt(vx)} {fmt(vy)} 0) (effects (font (size 1.016 1.016)){hv}))',
            f'    (property "Footprint" {q(footprint)} (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.016 1.016)) hide))',
            f'    (property "Datasheet" "" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.016 1.016)) hide))',
        ]
        for pnum in PMAPS[lib_id]:
            lines.append(f'    (pin {q(pnum)} (uuid {q(uid())}))')
        inst_path = f'/{root_uuid}{sheet_path}' if root_uuid else sheet_path
        if inst_path != "/" and inst_path.endswith("/"):
            inst_path = inst_path[:-1]
        lines += [
            '    (instances',
            f'      (project {q(project_name)}',
            f'        (path {q(inst_path)} (reference {q(ref)}) (unit 1))',
            '      )',
            '    )',
            '  )',
        ]
        self.items.append("\n".join(lines))
        return {p: self.pin_pos(lib_id, x, y, rot, p) for p in PMAPS[lib_id]}

    def wire(self, p1, p2):
        if abs(p1[0] - p2[0]) < 1e-4 and abs(p1[1] - p2[1]) < 1e-4:
            return
        self.items.append(
            f'  (wire (pts (xy {fmt(p1[0])} {fmt(p1[1])}) (xy {fmt(p2[0])} {fmt(p2[1])})) '
            f'(stroke (width 0) (type default)) (uuid {q(uid())}))'
        )

    def ortho_wire(self, p1, p2, horiz_first=True):
        if abs(p1[0] - p2[0]) < 1e-4 or abs(p1[1] - p2[1]) < 1e-4:
            self.wire(p1, p2)
            return
        mid = (p2[0], p1[1]) if horiz_first else (p1[0], p2[1])
        self.wire(p1, mid)
        self.wire(mid, p2)

    def junction(self, p):
        self.items.append(
            f'  (junction (at {fmt(p[0])} {fmt(p[1])}) (diameter 0) (color 0 0 0 0) (uuid {q(uid())}))'
        )

    def nc(self, p):
        self.items.append(f'  (no_connect (at {fmt(p[0])} {fmt(p[1])}) (uuid {q(uid())}))')

    def label(self, name, p, angle=0, global_lbl=True, shape="bidirectional"):
        just = "left" if angle == 0 else ("right" if angle == 180 else "left")
        if global_lbl:
            self.items.append(
                f'  (global_label {q(name)} (shape {shape}) (at {fmt(p[0])} {fmt(p[1])} {angle}) '
                f'(effects (font (size 1.016 1.016)) (justify {just})) (uuid {q(uid())}) '
                f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at 0 0 0) (effects (font (size 1.016 1.016)) hide)))'
            )
        else:
            self.items.append(
                f'  (label {q(name)} (at {fmt(p[0])} {fmt(p[1])} {angle}) '
                f'(effects (font (size 1.016 1.016)) (justify {just})) (uuid {q(uid())}))'
            )

    def pwr(self, rail, p, rot=0, stub=0, stub_dir="up", root_uuid=None, sheet_path="/"):
        # Add optional short stub wire
        tx, ty = p
        if stub:
            if stub_dir == "up":
                ty -= stub
            elif stub_dir == "down":
                ty += stub
            elif stub_dir == "left":
                tx -= stub
            elif stub_dir == "right":
                tx += stub
            self.wire(p, (tx, ty))
        ref = f"#PWR{self.pwr_idx:03d}"
        self.pwr_idx += 1
        vo = (0, 3.81) if rail == "GND" else (0, -3.81)
        if rot == 180:
            vo = (0, -3.81) if rail == "GND" else (0, 3.81)
        self.place(f"power:{rail}", ref, rail, tx, ty, rot=rot, val_off=vo, root_uuid=root_uuid, sheet_path=sheet_path)
        return (tx, ty)

    def pwr_flag(self, p, root_uuid=None, sheet_path="/"):
        ref = f"#FLG{self.flg_idx:03d}"
        self.flg_idx += 1
        self.place("power:PWR_FLAG", ref, "PWR_FLAG", p[0], p[1], rot=0, val_off=(0, -3.81), hide_val=True, root_uuid=root_uuid, sheet_path=sheet_path)

    def text(self, s, x, y, size=1.524, bold=False):
        b = " bold" if bold else ""
        self.items.append(
            f'  (text {q(s)} (at {fmt(x)} {fmt(y)} 0) (effects (font (size {fmt(size)} {fmt(size)}){b}) (justify left top)) (uuid {q(uid())}))'
        )

    def rect(self, x1, y1, x2, y2, width=0.254):
        self.items.append(
            f'  (polyline (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)}) (xy {fmt(x1)} {fmt(y2)}) (xy {fmt(x1)} {fmt(y1)})) '
            f'(stroke (width {fmt(width)}) (type dash) (color 80 80 120 1)) (uuid {q(uid())}))'
        )

    def subsheet(self, name, filename, sheet_uuid, x, y, w, h, root_uuid):
        self.items.append(
            f'  (sheet (at {fmt(x)} {fmt(y)}) (size {fmt(w)} {fmt(h)}) (fields_autoplaced) '
            f'(stroke (width 0.3) (type solid)) (fill (color 245 247 252 1)) (uuid {q(sheet_uuid)}) '
            f'(property "Sheetname" {q(name)} (at {fmt(x)} {fmt(y - 1.5)} 0) (effects (font (size 1.8 1.8) bold) (justify left bottom))) '
            f'(property "Sheetfile" {q(filename)} (at {fmt(x)} {fmt(y + h + 1.5)} 0) (effects (font (size 1.27 1.27)) (justify left top))) '
            f'(instances (project "IOT_GATEWAY" (path "/{root_uuid}" (page "1"))))'
            f')'
        )

    def write(self):
        lines = [
            '(kicad_sch (version 20230121) (generator eeschema)',
            f'  (uuid {q(self.uuid)})',
            f'  (paper {q(self.paper)})',
            '  (title_block',
            f'    (title {q(self.title)})',
            '    (date "2026-12-28")',
            '    (rev "2.0 - Fixed")',
            '    (company "IoT Gateway Project")',
            '    (comment 1 "Recreated in KiCad 7 from IOT_GATEWAY_NEW_(1).pdf")',
            '    (comment 2 "Fixed: LM1117-3.3, SW1/SW2 pin2 COM, RS485 RX LED driver, BOM values")',
            '  )',
            '  (lib_symbols',
        ]
        for lid in sorted(self.used_libs):
            lines.append(LIBS[lid])
        lines.append('  )')
        lines.extend(self.items)
        lines.append(')')
        path = os.path.join(OUT_DIR, self.filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return path


# ---------------------------------------------------------------------------
# Build all 5 sheets
# ---------------------------------------------------------------------------

def build_project():
    root_uuid = uid()
    power_uuid = uid()
    mcu_uuid = uid()
    spi_uuid = uid()
    rs485_uuid = uid()

    # Global power numbering per project via separate sheets
    # ------------------------------------------------------------------
    # ROOT SHEET: Block Diagram + Hierarchy
    # ------------------------------------------------------------------
    root = Sheet("IOT_GATEWAY.kicad_sch", "IoT Gateway - ESP32-WROOM-32UE (Top Level)", sheet_uuid=root_uuid, paper="A3")
    root.text("ESP32-WROOM-32UE IoT GATEWAY  —  KiCad 7 Schematic (Rev 2.0)", 25, 22, size=3.5, bold=True)
    root.text("Hierarchical Sheets:", 25, 34, size=1.8, bold=True)

    root.subsheet("1. Power Supply (230VAC -> 5V -> 3.3V)", "power.kicad_sch", power_uuid, 30, 48, 150, 55, root_uuid)
    root.text("• HLK-20M05 (230VAC -> 5V 4A), F1 T1A Fuse, MOV, X2 + Bleeder, CMC\n• U4: LM1117MP-3.3/NOPB (+3.3V Main)  [FIXED from 2.5V]\n• U5: LM1117MP-3.3/NOPB (+3.3V_MK)   [FIXED from 2.5V]\n• SA5.5A TVS + 100nF ceramic on +5V, D2/D3 Power LEDs", 36, 56, size=1.35)

    root.subsheet("2. MCU (ESP32-WROOM-32UE-N4)", "mcu.kicad_sch", mcu_uuid, 220, 48, 150, 55, root_uuid)
    root.text("• U1: ESP32-WROOM-32UE-N4 (4MB Flash, IPEX Antenna)\n• EN RC reset upgraded to 1uF (C20) per Espressif spec\n• BOOT button (S1), RESET button (S2), 6-pin UART Header J1\n• I2C 4.7k pull-ups (R20/R21 on IO21/IO22)", 226, 56, size=1.35)

    root.subsheet("3. SPI Bus & Peripherals", "spi_bus.kicad_sch", spi_uuid, 30, 125, 150, 55, root_uuid)
    root.text("• W1: Wiznet W5500 Lite Ethernet (CS_E = IO27)\n• J6: microSD Card Slot SPI Mode (CS_S = IO25)\n• MB1: MikroBUS Socket (CS_MIKRO = IO14, +3.3V_MK)\n• MISO/MOSI 10k pull-ups (SCK pull-up omitted for Mode 0)", 36, 133, size=1.35)

    root.subsheet("4. RS-485 & Relay Drivers", "rs485_relay.kicad_sch", rs485_uuid, 220, 125, 150, 55, root_uuid)
    root.text("• U2: THVD1400DR RS-485, SM712-02HTG TVS, 10R/120R/680R\n• RX LED driven via Q5 inverter [FIXED IO15 divider conflict]\n• K1, K2: ALDP105W 5V Relays + PC817-B + BC33725TA + 1N4007\n• SW1/SW2: Pin 2 COM -> GND [FIXED OS102011MA1QN1 pinout]", 226, 133, size=1.35)

    root.text(
        "CRITICAL FIXES APPLIED vs. ORIGINAL ALTIUM SCHEMATIC (IOT_GATEWAY_NEW_(1).pdf):\n"
        "  1. Replaced LM1117MP-2.5_NOPB (2.5V) with LM1117MP-3.3/NOPB (3.3V) on both rails.\n"
        "  2. Fixed SW1 & SW2 (OS102011MA1QN1) manual override switches so pin 2 (COM) connects to GND.\n"
        "  3. Buffered RS-485 RX LED (D5) through Q5 (BC33725TA) inverter so IO15/MODE_SELECT is not pulled up into 1.1–1.4V.\n"
        "  4. Added T1A 250V fuse spec (F1), X2 bleeder resistor (R44 = 1M), 100nF ceramic on +5V (C27), SA5.5A TVS (D8).\n"
        "  5. Upgraded EN reset cap (C20) to 1uF; removed SCK pull-up (R8) for clean SPI Mode 0 idle-low.\n"
        "  6. Annotated all components uniquely and assigned true component values (fixed copy-pasted 13R/1uF BOM errors).",
        30, 198, size=1.35
    )

    root.text("PIN ASSIGNMENT SUMMARY:   VSPI: SCK=IO18, MISO=IO19, MOSI=IO23  |  CS_E=IO27, CS_S=IO25, CS_MIKRO=IO14  |  I2C: SDA=IO21, SCL=IO22  |  RS-485: RX=IO4, TX=IO5, DE/RE=IO15  |  Relays: RLY1=IO26, RLY2=IO13  |  MikroBUS: AN=IO34, INT=IO35, RST=IO33, PWM=IO32, TX=IO17, RX=IO16", 30, 238, size=1.18, bold=True)

    # ------------------------------------------------------------------
    # SHEET 1: POWER SUPPLY (power.kicad_sch)
    # ------------------------------------------------------------------
    p = Sheet("power.kicad_sch", "Power Supply - 230VAC to 5V & Dual 3.3V", sheet_uuid=power_uuid, paper="A3")
    sp = f"/{power_uuid}"

    p.rect(20, 25, 380, 125)
    p.text("230V AC TO 5V DC POWER SUPPLY (HLK-20M05, 5V 4A)", 26, 29, size=2.0, bold=True)

    j5 = p.place("IOT:Conn_2", "J5", "282836-2\n(230VAC IN)", 45, 75, rot=180, ref_off=(0, -6.5), val_off=(0, 7.5), root_uuid=root_uuid, sheet_path=sp)
    f1 = p.place("IOT:Fuse", "F1", "MC000830\nT1A 250V SB", 75, 73.73, rot=0, ref_off=(0, -3.5), val_off=(0, 4.5), root_uuid=root_uuid, sheet_path=sp)
    p.ortho_wire(j5["1"], f1["1"])
    p.label("AC_L", (62, 73.73), angle=90, global_lbl=False)
    p.label("AC_N", (62, 95), angle=270, global_lbl=False)

    # N line straight to CMC pin 2
    cmc = p.place("IOT:CMC", "L1", "RC112-0.5-10M", 205, 76.27, rot=0, ref_off=(0, -8.5), val_off=(0, 9.0), root_uuid=root_uuid, sheet_path=sp)
    p.wire(f1["2"], (cmc["1"][0], 73.73))
    p.ortho_wire(j5["2"], (j5["2"][0], 95))
    p.wire((j5["2"][0], 95), (190, 95))
    p.ortho_wire((190, 95), cmc["2"], horiz_first=False)

    # MOV RV1 across L and N
    rv1 = p.place("IOT:MOV", "RV1", "MOV-10D561KTR", 110, 85, rot=0, ref_off=(4.5, -1.5), val_off=(9.5, 1.5), root_uuid=root_uuid, sheet_path=sp)
    p.wire((rv1["1"][0], 73.73), rv1["1"]); p.junction((rv1["1"][0], 73.73))
    p.wire(rv1["2"], (rv1["2"][0], 95)); p.junction((rv1["2"][0], 95))

    # X2 Cap C9 across L and N
    c9 = p.place("IOT:C", "C9", "0.1uF 275VAC X2", 140, 85, rot=0, ref_off=(4.5, -1.5), val_off=(9.5, 1.5), root_uuid=root_uuid, sheet_path=sp)
    p.wire((c9["1"][0], 73.73), c9["1"]); p.junction((c9["1"][0], 73.73))
    p.wire(c9["2"], (c9["2"][0], 95)); p.junction((c9["2"][0], 95))

    # Bleeder resistor R44 across X2 cap
    r44 = p.place("IOT:R", "R44", "1M >=250VAC", 170, 85, rot=0, ref_off=(3.5, -1.5), val_off=(8.0, 1.5), root_uuid=root_uuid, sheet_path=sp)
    p.wire((r44["1"][0], 73.73), r44["1"]); p.junction((r44["1"][0], 73.73))
    p.wire(r44["2"], (r44["2"][0], 95)); p.junction((r44["2"][0], 95))

    # HLK-20M05
    ps1 = p.place("IOT:HLK20M05", "PS1", "HLK-20M05", 255, 76.27, rot=0, ref_off=(0, -10.5), val_off=(0, 10.5), root_uuid=root_uuid, sheet_path=sp)
    p.wire(cmc["3"], ps1["1"])
    p.wire(cmc["4"], ps1["2"])

    # Output rail +5V and GND
    p5_bus_y = 73.73
    gnd_bus_y = 102
    p.wire(ps1["4"], (350, p5_bus_y))
    p.pwr("+5V", (350, p5_bus_y), stub=5, stub_dir="up", root_uuid=root_uuid, sheet_path=sp)
    p.pwr_flag((340, p5_bus_y), root_uuid=root_uuid, sheet_path=sp); p.junction((340, p5_bus_y))

    p.ortho_wire(ps1["3"], (278, gnd_bus_y), horiz_first=True)
    p.wire((278, gnd_bus_y), (350, gnd_bus_y))
    p.pwr("GND", (350, gnd_bus_y), stub=5, stub_dir="down", root_uuid=root_uuid, sheet_path=sp)
    p.pwr_flag((340, gnd_bus_y), root_uuid=root_uuid, sheet_path=sp); p.junction((340, gnd_bus_y))

    # C10 220uF, C27 100nF, D8 SA5.5A TVS
    c10 = p.place("IOT:CP", "C10", "220uF 16V", 292, 87.5, rot=0, ref_off=(4.0, -1.5), val_off=(6.5, 1.5), root_uuid=root_uuid, sheet_path=sp)
    p.wire((c10["1"][0], p5_bus_y), c10["1"]); p.junction((c10["1"][0], p5_bus_y))
    p.wire(c10["2"], (c10["2"][0], gnd_bus_y)); p.junction((c10["2"][0], gnd_bus_y))

    c27 = p.place("IOT:C", "C27", "100nF", 312, 87.5, rot=0, ref_off=(3.5, -1.5), val_off=(5.0, 1.5), root_uuid=root_uuid, sheet_path=sp)
    p.wire((c27["1"][0], p5_bus_y), c27["1"]); p.junction((c27["1"][0], p5_bus_y))
    p.wire(c27["2"], (c27["2"][0], gnd_bus_y)); p.junction((c27["2"][0], gnd_bus_y))

    d8 = p.place("IOT:D_TVS", "D8", "SA5.5A", 330, 87.5, rot=0, ref_off=(3.5, -1.5), val_off=(5.0, 1.5), root_uuid=root_uuid, sheet_path=sp)
    p.wire((d8["1"][0], p5_bus_y), d8["1"]); p.junction((d8["1"][0], p5_bus_y))
    p.wire(d8["2"], (d8["2"][0], gnd_bus_y)); p.junction((d8["2"][0], gnd_bus_y))

    # --- Dual 3.3V LDOs ---
    def draw_ldo(bx, by, title, u_ref, c_in_ref, c_out_ref, out_rail):
        p.rect(bx, by, bx + 150, by + 90)
        p.text(title, bx + 6, by + 5, size=1.8, bold=True)
        u = p.place("IOT:LM1117_3V3", u_ref, "LM1117MP-3.3/NOPB", bx + 75, by + 42, ref_off=(0, -10.5), val_off=(0, -13.5), root_uuid=root_uuid, sheet_path=sp)
        # Tie OUT (pin 2) and TAB (pin 4)
        p.wire(u["2"], (u["2"][0] + 6, u["2"][1]))
        p.wire(u["4"], (u["4"][0] + 6, u["4"][1]))
        p.wire((u["2"][0] + 6, u["2"][1]), (u["4"][0] + 6, u["4"][1]))
        p.junction((u["2"][0] + 6, u["2"][1]))
        out_pt = (u["2"][0] + 35, u["2"][1])
        p.wire((u["2"][0] + 6, u["2"][1]), out_pt)
        p.pwr(out_rail, out_pt, stub=5, stub_dir="up", root_uuid=root_uuid, sheet_path=sp)

        in_pt = (u["3"][0] - 32, u["3"][1])
        p.wire(in_pt, u["3"])
        p.pwr("+5V", in_pt, stub=5, stub_dir="up", root_uuid=root_uuid, sheet_path=sp)

        cin = p.place("IOT:CP", c_in_ref, "10uF 16V Tant", u["3"][0] - 18, by + 56, ref_off=(-5, -1.5), val_off=(-9, 1.5), root_uuid=root_uuid, sheet_path=sp)
        p.wire((cin["1"][0], u["3"][1]), cin["1"]); p.junction((cin["1"][0], u["3"][1]))
        p.pwr("GND", cin["2"], stub=4, stub_dir="down", root_uuid=root_uuid, sheet_path=sp)

        cout = p.place("IOT:CP", c_out_ref, "10uF 16V Tant", u["2"][0] + 20, by + 56, ref_off=(5, -1.5), val_off=(9, 1.5), root_uuid=root_uuid, sheet_path=sp)
        p.wire((cout["1"][0], u["2"][1]), cout["1"]); p.junction((cout["1"][0], u["2"][1]))
        p.pwr("GND", cout["2"], stub=4, stub_dir="down", root_uuid=root_uuid, sheet_path=sp)

        p.pwr("GND", u["1"], stub=10, stub_dir="down", root_uuid=root_uuid, sheet_path=sp)

    draw_ldo(20, 140, "5V TO +3.3V MAIN LDO (FIXED: 3.3V)", "U4", "C11", "C12", "+3.3V")
    draw_ldo(190, 140, "5V TO +3.3V MIKROBUS LDO (FIXED: 3.3V)", "U5", "C13", "C14", "+3.3V_MK")

    # Power LEDs
    p.rect(20, 240, 180, 280)
    p.text("POWER INDICATOR LEDs", 26, 243, size=1.5, bold=True)
    for i, (rail, rref, dref, lx) in enumerate([("+3.3V", "R26", "D2", 60), ("+5V", "R27", "D3", 125)]):
        r = p.place("IOT:R", rref, "560E", lx, 258, rot=0, ref_off=(3.5, -1), val_off=(5, 1.5), root_uuid=root_uuid, sheet_path=sp)
        d = p.place("IOT:LED", dref, "MP008280", lx, 269, rot=0, ref_off=(4.5, -1), val_off=(7, 1.5), root_uuid=root_uuid, sheet_path=sp)
        p.pwr(rail, r["1"], stub=3, stub_dir="up", root_uuid=root_uuid, sheet_path=sp)
        p.wire(r["2"], d["2"])
        p.pwr("GND", d["1"], stub=3, stub_dir="down", root_uuid=root_uuid, sheet_path=sp)

    p.text("NOTE: LM1117 is rated 800mA max. Original POWER TREE stated 3.3V 2A — consider a 5V->3.3V buck if total load exceeds 600mA.", 190, 250, size=1.3)

    # ------------------------------------------------------------------
    # SHEET 2: MCU (mcu.kicad_sch)
    # ------------------------------------------------------------------
    m = Sheet("mcu.kicad_sch", "MCU - ESP32-WROOM-32UE-N4", sheet_uuid=mcu_uuid, paper="A3")
    sm = f"/{mcu_uuid}"

    m.rect(20, 22, 235, 220)
    m.text("ESP32-WROOM-32UE-N4 CORE & DECOUPLING", 26, 26, size=2.0, bold=True)

    esp = m.place("IOT:ESP32_WROOM_32UE", "U1", "ESP32-WROOM-32UE-N4", 130, 120, ref_off=(0, -24), val_off=(0, -21), root_uuid=root_uuid, sheet_path=sm)

    # 3V3 rail and decoupling caps
    m.wire(esp["2"], (45, esp["2"][1]))
    m.pwr("+3.3V", (45, esp["2"][1]), stub=5, stub_dir="up", root_uuid=root_uuid, sheet_path=sm)
    for idx, (cref, cval, cx) in enumerate([("C1", "10uF", 56), ("C2", "10uF", 68), ("C15", "10uF", 80), ("C16", "10uF", 92), ("C3", "100nF", 104)]):
        c = m.place("IOT:C", cref, cval, cx, esp["2"][1] - 16, rot=0, ref_off=(2.8, -1.5), val_off=(3.5, 1.5), root_uuid=root_uuid, sheet_path=sm)
        m.wire((cx, esp["2"][1]), c["2"]); m.junction((cx, esp["2"][1]))
        m.pwr("GND", c["1"], stub=3, stub_dir="up", root_uuid=root_uuid, sheet_path=sm)

    # GND
    m.pwr("GND", esp["1"], stub=10, stub_dir="down", root_uuid=root_uuid, sheet_path=sm)

    # Left side pin labels
    left_map = [
        ("3", "EN", "input"),
        ("6", "AN", "input"),
        ("7", "INT", "input"),
        ("8", "PWM", "bidirectional"),
        ("9", "RST", "bidirectional"),
        ("10", "CS_S", "output"),
        ("11", "RELAY_01", "output"),
        ("12", "CS_E", "output"),
        ("13", "CS_MIKRO", "output"),
        ("16", "RELAY_02", "output"),
    ]
    for pnum, lname, shp in left_map:
        pt = (esp[pnum][0] - 10, esp[pnum][1])
        m.wire(esp[pnum], pt)
        m.label(lname, pt, angle=180, shape=shp)

    for pnum in ["4", "5", "14"]:
        m.nc(esp[pnum])

    # Right side pin labels
    right_map = [
        ("23", "MODE_SELECT", "output"),
        ("25", "BOOT", "input"),
        ("26", "RX_485", "input"),
        ("27", "RX", "input"),
        ("28", "TX", "output"),
        ("29", "TX_485", "output"),
        ("30", "SCK", "output"),
        ("31", "MISO", "input"),
        ("33", "SDA", "bidirectional"),
        ("34", "RX0", "input"),
        ("35", "TX0", "output"),
        ("36", "SCL", "bidirectional"),
        ("37", "MOSI", "output"),
    ]
    for pnum, lname, shp in right_map:
        pt = (esp[pnum][0] + 12, esp[pnum][1])
        m.wire(esp[pnum], pt)
        m.label(lname, pt, angle=0, shape=shp)
    m.nc(esp["24"])

    # I2C pull-ups
    r20 = m.place("IOT:R", "R20", "4.7K", 210, 128, ref_off=(3.5, -1), val_off=(4.5, 1.5), root_uuid=root_uuid, sheet_path=sm)
    m.pwr("+3.3V", r20["1"], stub=4, stub_dir="up", root_uuid=root_uuid, sheet_path=sm)
    m.ortho_wire(r20["2"], (210, esp["33"][1]))
    m.wire((210, esp["33"][1]), esp["33"])

    r21 = m.place("IOT:R", "R21", "4.7K", 224, 136, ref_off=(3.5, -1), val_off=(4.5, 1.5), root_uuid=root_uuid, sheet_path=sm)
    m.pwr("+3.3V", r21["1"], stub=4, stub_dir="up", root_uuid=root_uuid, sheet_path=sm)
    m.ortho_wire(r21["2"], (224, esp["36"][1]))
    m.wire((224, esp["36"][1]), esp["36"])

    # ENABLE circuit (right top)
    m.rect(255, 22, 385, 88)
    m.text("ENABLE / RESET (C20 UPGRADED TO 1uF)", 261, 26, size=1.6, bold=True)
    r19 = m.place("IOT:R", "R19", "10K", 295, 48, ref_off=(3.5, -1), val_off=(4.5, 1.5), root_uuid=root_uuid, sheet_path=sm)
    m.pwr("+3.3V", r19["1"], stub=4, stub_dir="up", root_uuid=root_uuid, sheet_path=sm)
    m.wire(r19["2"], (295, 62))
    m.label("EN", (280, 62), angle=180, shape="output")
    m.wire((280, 62), (295, 62)); m.junction((295, 62))
    c20 = m.place("IOT:C", "C20", "1uF", 295, 72, ref_off=(3.5, -1), val_off=(4.5, 1.5), root_uuid=root_uuid, sheet_path=sm)
    m.wire((295, 62), c20["1"])
    m.pwr("GND", c20["2"], stub=4, stub_dir="down", root_uuid=root_uuid, sheet_path=sm)
    s2 = m.place("IOT:SW_Push", "S2", "RESET", 330, 62, ref_off=(0, -4.5), val_off=(0, 3.8), root_uuid=root_uuid, sheet_path=sm)
    m.wire((295, 62), s2["1"])
    m.pwr("GND", s2["2"], stub=8, stub_dir="down", root_uuid=root_uuid, sheet_path=sm)

    # BOOT circuit
    m.rect(255, 98, 385, 155)
    m.text("BOOT (IO0)", 261, 102, size=1.6, bold=True)
    r18 = m.place("IOT:R", "R18", "10K", 295, 122, ref_off=(3.5, -1), val_off=(4.5, 1.5), root_uuid=root_uuid, sheet_path=sm)
    m.pwr("+3.3V", r18["1"], stub=4, stub_dir="up", root_uuid=root_uuid, sheet_path=sm)
    m.wire(r18["2"], (295, 134)); m.junction((295, 134))
    m.label("BOOT", (280, 134), angle=180, shape="output")
    m.wire((280, 134), (295, 134))
    s1 = m.place("IOT:SW_Push", "S1", "BOOT", 330, 134, ref_off=(0, -4.5), val_off=(0, 3.8), root_uuid=root_uuid, sheet_path=sm)
    m.wire((295, 134), s1["1"])
    m.pwr("GND", s1["2"], stub=8, stub_dir="down", root_uuid=root_uuid, sheet_path=sm)

    # Programming Header J1
    m.rect(255, 165, 385, 220)
    m.text("PROGRAMMING HEADER (UART0)", 261, 169, size=1.6, bold=True)
    j1 = m.place("IOT:Conn_6", "J1", "TSW-106-23-L-S", 320, 194, ref_off=(0, -10.5), val_off=(0, 10.5), root_uuid=root_uuid, sheet_path=sm)
    for pn, lname, shp in [("1", "TX0", "output"), ("2", "RX0", "input"), ("3", "BOOT", "output"), ("4", "EN", "output")]:
        pt = (j1[pn][0] - 12, j1[pn][1])
        m.wire(j1[pn], pt)
        m.label(lname, pt, angle=180, shape=shp)
    m.wire(j1["5"], (j1["5"][0] - 10, j1["5"][1]))
    m.pwr("GND", (j1["5"][0] - 10, j1["5"][1]), stub=5, stub_dir="down", root_uuid=root_uuid, sheet_path=sm)
    m.wire(j1["6"], (j1["6"][0] - 20, j1["6"][1]))
    m.pwr("+3.3V", (j1["6"][0] - 20, j1["6"][1]), stub=5, stub_dir="up", root_uuid=root_uuid, sheet_path=sm)

    # ------------------------------------------------------------------
    # SHEET 3: SPI BUS & PERIPHERALS (spi_bus.kicad_sch)
    # ------------------------------------------------------------------
    spis = Sheet("spi_bus.kicad_sch", "SPI Bus - W5500 Lite, microSD & MikroBUS", sheet_uuid=spi_uuid, paper="A3")
    ss = f"/{spi_uuid}"

    # W5500 Lite
    spis.rect(20, 22, 185, 120)
    spis.text("W5500 LITE ETHERNET MODULE", 26, 26, size=1.8, bold=True)
    w1 = spis.place("IOT:W5500_Lite", "W1", "Wiznet W5500 Lite", 100, 72, ref_off=(0, -11), val_off=(0, 11), root_uuid=root_uuid, sheet_path=ss)
    spis.pwr("GND", w1["1"], stub=4, stub_dir="left", root_uuid=root_uuid, sheet_path=ss)
    spis.wire(w1["2"], (w1["1"][0] - 4, w1["2"][1]))
    spis.wire((w1["1"][0] - 4, w1["1"][1]), (w1["1"][0] - 4, w1["2"][1]))
    spis.junction((w1["1"][0] - 4, w1["1"][1]))
    for pn, ln, shp in [("3", "MOSI", "input"), ("4", "SCK", "input"), ("5", "CS_E", "input")]:
        pt = (w1[pn][0] - 12, w1[pn][1])
        spis.wire(w1[pn], pt)
        spis.label(ln, pt, angle=180, shape=shp)
    spis.nc(w1["6"]); spis.nc(w1["8"]); spis.nc(w1["9"])
    r7 = spis.place("IOT:R", "R7", "10K", 78, 86, ref_off=(-3.5, -1), val_off=(-4.5, 1.5), root_uuid=root_uuid, sheet_path=ss)
    spis.wire((r7["1"][0], w1["5"][1]), r7["1"]); spis.junction((r7["1"][0], w1["5"][1]))
    spis.pwr("+3.3V", r7["2"], stub=4, stub_dir="down", root_uuid=root_uuid, sheet_path=ss)

    spis.wire(w1["7"], (w1["7"][0] + 12, w1["7"][1]))
    spis.label("MISO", (w1["7"][0] + 12, w1["7"][1]), angle=0, shape="output")
    spis.wire(w1["10"], (w1["10"][0] + 22, w1["10"][1]))
    spis.wire(w1["11"], (w1["11"][0] + 22, w1["11"][1]))
    spis.wire((w1["10"][0] + 22, w1["10"][1]), (w1["11"][0] + 22, w1["11"][1]))
    spis.pwr("+3.3V", (w1["10"][0] + 22, w1["10"][1]), stub=5, stub_dir="up", root_uuid=root_uuid, sheet_path=ss)
    spis.pwr("GND", w1["12"], stub=6, stub_dir="right", root_uuid=root_uuid, sheet_path=ss)

    # Decoupling W5500
    for cref, cval, cx in [("C4", "10uF", 150), ("C5", "10uF", 162), ("C6", "100nF", 174)]:
        c = spis.place("IOT:C", cref, cval, cx, 88, ref_off=(2.5, -1.5), val_off=(3.2, 1.5), root_uuid=root_uuid, sheet_path=ss)
        spis.pwr("+3.3V", c["1"], stub=3, stub_dir="up", root_uuid=root_uuid, sheet_path=ss)
        spis.pwr("GND", c["2"], stub=3, stub_dir="down", root_uuid=root_uuid, sheet_path=ss)

    # microSD Socket
    spis.rect(200, 22, 385, 120)
    spis.text("microSD CARD ADAPTER (SPI MODE)", 206, 26, size=1.8, bold=True)
    j6 = spis.place("IOT:MicroSD", "J6", "microSD_Card_Socket", 285, 72, ref_off=(0, -10), val_off=(0, 10), root_uuid=root_uuid, sheet_path=ss)
    for pn, ln, shp in [("2", "CS_S", "input"), ("3", "MOSI", "input"), ("5", "SCK", "input"), ("7", "MISO", "output")]:
        pt = (j6[pn][0] - 12, j6[pn][1])
        spis.wire(j6[pn], pt)
        spis.label(ln, pt, angle=180, shape=shp)
    spis.nc(j6["9"]); spis.nc(j6["1"]); spis.nc(j6["8"])
    r41 = spis.place("IOT:R", "R41", "10K", 262, 54, ref_off=(-3.5, -1), val_off=(-4.5, 1.5), root_uuid=root_uuid, sheet_path=ss)
    spis.wire((r41["2"][0], j6["2"][1]), r41["2"]); spis.junction((r41["2"][0], j6["2"][1]))
    spis.pwr("+3.3V", r41["1"], stub=3, stub_dir="up", root_uuid=root_uuid, sheet_path=ss)
    spis.pwr("+3.3V", j6["4"], stub=6, stub_dir="right", root_uuid=root_uuid, sheet_path=ss)
    spis.pwr("GND", j6["6"], stub=6, stub_dir="right", root_uuid=root_uuid, sheet_path=ss)
    spis.pwr("GND", j6["10"], stub=6, stub_dir="right", root_uuid=root_uuid, sheet_path=ss)

    for cref, cval, cx in [("C7", "10uF", 345), ("C8", "100nF", 360)]:
        c = spis.place("IOT:C", cref, cval, cx, 88, ref_off=(2.5, -1.5), val_off=(3.2, 1.5), root_uuid=root_uuid, sheet_path=ss)
        spis.pwr("+3.3V", c["1"], stub=3, stub_dir="up", root_uuid=root_uuid, sheet_path=ss)
        spis.pwr("GND", c["2"], stub=3, stub_dir="down", root_uuid=root_uuid, sheet_path=ss)

    # MikroBUS Socket
    spis.rect(20, 132, 260, 232)
    spis.text("MIKROBUS SOCKET (MB1)", 26, 136, size=1.8, bold=True)
    mb = spis.place("IOT:MikroBUS", "MB1", "MikroBUS_Socket", 140, 182, ref_off=(0, -14), val_off=(0, 14), root_uuid=root_uuid, sheet_path=ss)
    for pn, ln, shp in [("1", "AN", "bidirectional"), ("2", "RST", "input"), ("3", "CS_MIKRO", "input"),
                        ("4", "SCK", "input"), ("5", "MISO", "output"), ("6", "MOSI", "input")]:
        pt = (mb[pn][0] - 12, mb[pn][1])
        spis.wire(mb[pn], pt)
        spis.label(ln, pt, angle=180, shape=shp)
    r11 = spis.place("IOT:R", "R11", "10K", 112, 166, ref_off=(-3.5, -1), val_off=(-4.5, 1.5), root_uuid=root_uuid, sheet_path=ss)
    spis.wire((r11["2"][0], mb["3"][1]), r11["2"]); spis.junction((r11["2"][0], mb["3"][1]))
    spis.pwr("+3.3V", r11["1"], stub=3, stub_dir="up", root_uuid=root_uuid, sheet_path=ss)
    spis.pwr("+3.3V_MK", mb["7"], stub=8, stub_dir="left", root_uuid=root_uuid, sheet_path=ss)
    spis.pwr("GND", mb["8"], stub=8, stub_dir="left", root_uuid=root_uuid, sheet_path=ss)

    for pn, ln, shp in [("16", "PWM", "input"), ("15", "INT", "output"), ("14", "RX", "output"),
                        ("13", "TX", "input"), ("12", "SCL", "bidirectional"), ("11", "SDA", "bidirectional")]:
        pt = (mb[pn][0] + 12, mb[pn][1])
        spis.wire(mb[pn], pt)
        spis.label(ln, pt, angle=0, shape=shp)
    spis.pwr("+5V", mb["10"], stub=8, stub_dir="right", root_uuid=root_uuid, sheet_path=ss)
    spis.pwr("GND", mb["9"], stub=8, stub_dir="right", root_uuid=root_uuid, sheet_path=ss)

    for cref, cval, rail, cx in [("C23", "10uF", "+3.3V_MK", 205), ("C24", "100nF", "+3.3V_MK", 218),
                                 ("C25", "10uF", "+5V", 232), ("C26", "100nF", "+5V", 245)]:
        c = spis.place("IOT:C", cref, cval, cx, 196, ref_off=(2.0, -1.5), val_off=(2.5, 1.5), root_uuid=root_uuid, sheet_path=ss)
        spis.pwr(rail, c["1"], stub=3, stub_dir="up", root_uuid=root_uuid, sheet_path=ss)
        spis.pwr("GND", c["2"], stub=3, stub_dir="down", root_uuid=root_uuid, sheet_path=ss)

    # SPI Pull-ups box
    spis.rect(280, 132, 385, 200)
    spis.text("SPI PULL-UPS (3.3V)", 286, 136, size=1.6, bold=True)
    spis.text("(SCK pull-up omitted for Mode 0)", 286, 141, size=1.0)
    for rref, ln, rx in [("R9", "MISO", 315), ("R10", "MOSI", 350)]:
        r = spis.place("IOT:R", rref, "10K", rx, 162, ref_off=(3.5, -1), val_off=(4.5, 1.5), root_uuid=root_uuid, sheet_path=ss)
        spis.pwr("+3.3V", r["1"], stub=4, stub_dir="up", root_uuid=root_uuid, sheet_path=ss)
        spis.wire(r["2"], (rx, 175))
        spis.label(ln, (rx, 175), angle=270, shape="bidirectional")

    # ------------------------------------------------------------------
    # SHEET 4: RS-485 & RELAYS (rs485_relay.kicad_sch)
    # ------------------------------------------------------------------
    rs = Sheet("rs485_relay.kicad_sch", "RS-485 Transceiver & Relay Drivers", sheet_uuid=rs485_uuid, paper="A3")
    sr = f"/{rs485_uuid}"

    rs.rect(20, 20, 385, 128)
    rs.text("RS-485 TO TTL (THVD1400DR) + ESD PROTECTION", 26, 24, size=1.8, bold=True)

    u2 = rs.place("IOT:THVD1400DR", "U2", "THVD1400DR", 180, 74, ref_off=(-12, -13), val_off=(-12, -10.5), root_uuid=root_uuid, sheet_path=sr)
    rs.pwr("+3.3V", u2["8"], stub=6, stub_dir="up", root_uuid=root_uuid, sheet_path=sr)
    rs.pwr("GND", u2["5"], stub=6, stub_dir="down", root_uuid=root_uuid, sheet_path=sr)

    # Decoupling caps for U2 (shifted left for clearance from R15)
    for cref, cval, cx in [("C17", "10uF", 118), ("C18", "100nF", 130), ("C19", "100nF", 142)]:
        c = rs.place("IOT:C", cref, cval, cx, 46, ref_off=(2.5, -1.5), val_off=(3.2, 1.5), root_uuid=root_uuid, sheet_path=sr)
        rs.pwr("+3.3V", c["1"], stub=3, stub_dir="up", root_uuid=root_uuid, sheet_path=sr)
        rs.pwr("GND", c["2"], stub=3, stub_dir="down", root_uuid=root_uuid, sheet_path=sr)

    # R16 + R15 on R (pin 1)
    r16 = rs.place("IOT:R", "R16", "22E", 142, u2["1"][1], rot=90, ref_off=(0, -3), val_off=(0, 3), root_uuid=root_uuid, sheet_path=sr)
    rs.wire(r16["1"], u2["1"])
    rs.label("RX_485", r16["2"], angle=180, shape="output")
    r15 = rs.place("IOT:R", "R15", "10K", 160, u2["1"][1] - 10, ref_off=(3.2, -1), val_off=(3.8, 1.2), root_uuid=root_uuid, sheet_path=sr)
    rs.wire((160, u2["1"][1]), r15["2"]); rs.junction((160, u2["1"][1]))
    rs.pwr("+3.3V", r15["1"], stub=3, stub_dir="up", root_uuid=root_uuid, sheet_path=sr)

    # MODE_SELECT tied to RE# (2) and DE (3) with R2 pull-down
    rs.wire(u2["2"], (158, u2["2"][1]))
    rs.wire(u2["3"], (158, u2["3"][1]))
    rs.wire((158, u2["2"][1]), (158, u2["3"][1]))
    mid_ms = (158, 74)
    rs.junction(mid_ms)
    rs.wire(mid_ms, (125, 74))
    rs.label("MODE_SELECT", (125, 74), angle=180, shape="input")
    r2 = rs.place("IOT:R", "R2", "10K", 136, 90, ref_off=(3.2, -1), val_off=(3.8, 1.2), root_uuid=root_uuid, sheet_path=sr)
    rs.wire((136, 74), r2["1"]); rs.junction((136, 74))
    rs.pwr("GND", r2["2"], stub=4, stub_dir="down", root_uuid=root_uuid, sheet_path=sr)

    # R17 + R28 on D (pin 4)
    r17 = rs.place("IOT:R", "R17", "22E", 142, u2["4"][1], rot=90, ref_off=(0, -3), val_off=(0, 3), root_uuid=root_uuid, sheet_path=sr)
    rs.wire(r17["1"], u2["4"])
    rs.label("TX_485", r17["2"], angle=180, shape="input")
    r28 = rs.place("IOT:R", "R28", "10K", 160, u2["4"][1] + 10, ref_off=(3.2, -1), val_off=(3.8, 1.2), root_uuid=root_uuid, sheet_path=sr)
    rs.wire((160, u2["4"][1]), r28["1"]); rs.junction((160, u2["4"][1]))
    rs.pwr("+3.3V", r28["2"], stub=3, stub_dir="down", root_uuid=root_uuid, sheet_path=sr)

    # RS-485 A/B bus, R3 120R, X1/X2 10R, D1 SM712, R1/R43 680R, J2
    ay = u2["6"][1]
    by = u2["7"][1]
    r3 = rs.place("IOT:R", "R3", "120E", 215, 74, ref_off=(3.2, -1), val_off=(4.2, 1.2), root_uuid=root_uuid, sheet_path=sr)
    rs.wire(u2["6"], (215, ay)); rs.wire((215, ay), r3["1"]); rs.junction((215, ay))
    rs.wire(u2["7"], (215, by)); rs.wire((215, by), r3["2"]); rs.junction((215, by))

    x1 = rs.place("IOT:R", "X1", "10E", 240, ay, rot=90, ref_off=(0, -3.2), val_off=(0, 3.0), root_uuid=root_uuid, sheet_path=sr)
    x2 = rs.place("IOT:R", "X2", "10E", 240, by, rot=90, ref_off=(0, -3.2), val_off=(0, 3.0), root_uuid=root_uuid, sheet_path=sr)
    rs.wire((215, ay), x1["2"])
    rs.wire((215, by), x2["2"])

    d1 = rs.place("IOT:SM712", "D1", "SM712-02HTG", 275, 74, ref_off=(0, -8), val_off=(0, 10), root_uuid=root_uuid, sheet_path=sr)
    rs.ortho_wire(x1["1"], (260, ay))
    rs.wire((260, ay), (315, ay))
    rs.ortho_wire((260, ay), d1["2"], horiz_first=False); rs.junction((260, ay))
    rs.ortho_wire(x2["1"], (260, by))
    rs.wire((260, by), (315, by))
    rs.ortho_wire((260, by), d1["1"], horiz_first=False); rs.junction((260, by))
    rs.pwr("GND", d1["3"], stub=5, stub_dir="down", root_uuid=root_uuid, sheet_path=sr)

    # Bias resistors R1 (680R to 3.3V on A), R43 (680R to GND on B)
    r1 = rs.place("IOT:R", "R1", "680E", 295, ay - 14, ref_off=(3.2, -1), val_off=(4.2, 1.2), root_uuid=root_uuid, sheet_path=sr)
    rs.wire((295, ay), r1["2"]); rs.junction((295, ay))
    rs.pwr("+3.3V", r1["1"], stub=3, stub_dir="up", root_uuid=root_uuid, sheet_path=sr)

    r43 = rs.place("IOT:R", "R43", "680E", 295, by + 14, ref_off=(3.2, -1), val_off=(4.2, 1.2), root_uuid=root_uuid, sheet_path=sr)
    rs.wire((295, by), r43["1"]); rs.junction((295, by))
    rs.pwr("GND", r43["2"], stub=3, stub_dir="down", root_uuid=root_uuid, sheet_path=sr)

    j2 = rs.place("IOT:Conn_2", "J2", "1757242\n(RS485 A/B)", 340, 74, ref_off=(0, -6.5), val_off=(0, 7.5), root_uuid=root_uuid, sheet_path=sr)
    rs.ortho_wire((315, ay), j2["1"])
    rs.ortho_wire((315, by), j2["2"])

    # Fixed RS-485 TX & RX LEDs
    rs.rect(25, 32, 108, 122)
    rs.text("RS-485 LEDs (FIXED)", 30, 36, size=1.4, bold=True)
    # TX LED (lights when MODE_SELECT = HIGH)
    rs.label("MODE_SELECT", (40, 48), angle=180, shape="input")
    r31 = rs.place("IOT:R", "R31", "560E", 48, 60, ref_off=(3.2, -1), val_off=(4.2, 1.2), root_uuid=root_uuid, sheet_path=sr)
    rs.ortho_wire((40, 48), r31["1"])
    d4 = rs.place("IOT:LED", "D4", "TX", 48, 72, ref_off=(4.2, -1), val_off=(4.2, 1.5), root_uuid=root_uuid, sheet_path=sr)
    rs.wire(r31["2"], d4["2"])
    rs.pwr("GND", d4["1"], stub=4, stub_dir="down", root_uuid=root_uuid, sheet_path=sr)

    # RX LED buffered via Q5 (BSS84 P-MOSFET): zero DC gate current keeps IO15 at 0V during reset,
    # and lights D5 when MODE_SELECT = LOW (receive mode)!
    r45 = rs.place("IOT:R", "R45", "100E", 68, 62, rot=90, ref_off=(0, -3), val_off=(0, 3), root_uuid=root_uuid, sheet_path=sr)
    rs.label("MODE_SELECT", r45["2"], angle=180, shape="input")
    q5 = rs.place("IOT:BSS84", "Q5", "BSS84", 86, 62, ref_off=(0, -8.5), val_off=(0, -11), root_uuid=root_uuid, sheet_path=sr)
    rs.wire(r45["1"], q5["1"])
    rs.pwr("+3.3V", q5["2"], stub=4, stub_dir="up", root_uuid=root_uuid, sheet_path=sr)
    r32 = rs.place("IOT:R", "R32", "560E", q5["3"][0], 78, ref_off=(3.2, -1), val_off=(4.2, 1.2), root_uuid=root_uuid, sheet_path=sr)
    rs.wire(q5["3"], r32["1"])
    d5 = rs.place("IOT:LED", "D5", "RX", q5["3"][0], 90, ref_off=(4.2, -1), val_off=(4.2, 1.5), root_uuid=root_uuid, sheet_path=sr)
    rs.wire(r32["2"], d5["2"])
    rs.pwr("GND", d5["1"], stub=4, stub_dir="down", root_uuid=root_uuid, sheet_path=sr)

    # --- RELAY 1 & RELAY 2 ---
    def draw_relay(bx, by, idx, in_sig, u_opto, r_in, r_b, r_pd, q_drv, k_ref, cr_ref, r_led, d_led, sw_ref, j_ref):
        rs.rect(bx, by, bx + 178, by + 115)
        rs.text(f"RELAY {idx} DRIVER (FIXED SW{idx} PIN 2 = COM)", bx + 6, by + 4, size=1.6, bold=True)

        rin = rs.place("IOT:R", r_in, "1K", bx + 30, by + 76, rot=90, ref_off=(0, -3), val_off=(0, 3), root_uuid=root_uuid, sheet_path=sr)
        rs.label(in_sig, rin["2"], angle=180, shape="input")
        opto = rs.place("IOT:PC817", u_opto, "PC817-B", bx + 54, by + 78, ref_off=(0, -7.5), val_off=(0, 7.5), root_uuid=root_uuid, sheet_path=sr)
        rs.wire(rin["1"], opto["1"])
        rs.pwr("GND", opto["2"], stub=5, stub_dir="down", root_uuid=root_uuid, sheet_path=sr)
        rs.pwr("+5V", opto["4"], stub=6, stub_dir="up", root_uuid=root_uuid, sheet_path=sr)

        rb = rs.place("IOT:R", r_b, "1K", bx + 78, opto["3"][1], rot=90, ref_off=(0, -3), val_off=(0, 3), root_uuid=root_uuid, sheet_path=sr)
        rs.wire(opto["3"], rb["2"])
        q = rs.place("IOT:BC337", q_drv, "BC33725TA", bx + 102, opto["3"][1], ref_off=(4.5, -1), val_off=(5.5, 2.0), root_uuid=root_uuid, sheet_path=sr)
        rs.wire(rb["1"], q["2"])
        rpd = rs.place("IOT:R", r_pd, "1K", bx + 90, opto["3"][1] + 12, ref_off=(-3.2, -1), val_off=(-3.8, 1.2), root_uuid=root_uuid, sheet_path=sr)
        rs.wire((rpd["1"][0], opto["3"][1]), rpd["1"]); rs.junction((rpd["1"][0], opto["3"][1]))
        rs.pwr("GND", rpd["2"], stub=4, stub_dir="down", root_uuid=root_uuid, sheet_path=sr)
        rs.pwr("GND", q["1"], stub=6, stub_dir="down", root_uuid=root_uuid, sheet_path=sr)

        # Relay coil + flyback + LED
        k = rs.place("IOT:ALDP105W", k_ref, "ALDP105W", bx + 132, by + 36, ref_off=(0, -8.5), val_off=(0, 8.5), root_uuid=root_uuid, sheet_path=sr)
        coil_p = k["1"]
        coil_m = k["4"]
        rs.pwr("+5V", coil_p, stub=5, stub_dir="left", root_uuid=root_uuid, sheet_path=sr)
        rs.ortho_wire(q["3"], (q["3"][0], coil_m[1]))
        rs.wire((q["3"][0], coil_m[1]), coil_m)

        # Flyback diode CR1/CR2 (anode to low-side/collector, cathode to +5V)
        cr = rs.place("IOT:D", cr_ref, "1N4007G-T", bx + 103.27, by + 22, rot=0, ref_off=(0, -3.2), val_off=(0, 3.0), root_uuid=root_uuid, sheet_path=sr)
        rs.ortho_wire((coil_p[0] - 5, coil_p[1]), cr["1"]); rs.junction((coil_p[0] - 5, coil_p[1]))
        rs.ortho_wire(cr["2"], (q["3"][0], coil_m[1])); rs.junction((q["3"][0], coil_m[1]))

        # Indicator LED
        rl = rs.place("IOT:R", r_led, "560E", bx + 78, by + 34, ref_off=(-3.5, -1), val_off=(-4.5, 1.5), root_uuid=root_uuid, sheet_path=sr)
        dl = rs.place("IOT:LED", d_led, "MP008280", bx + 78, by + 46, ref_off=(-3.8, -1), val_off=(-6.5, 1.5), root_uuid=root_uuid, sheet_path=sr)
        rs.pwr("+5V", rl["1"], stub=4, stub_dir="up", root_uuid=root_uuid, sheet_path=sr)
        rs.wire(rl["2"], dl["2"])
        rs.ortho_wire(dl["1"], (q["3"][0], coil_m[1]))

        # Fixed Manual Override SW1/SW2: pin 2 (COM) -> GND, pin 3 -> coil low-side, pin 1 -> NC
        sw = rs.place("IOT:SW_SPDT", sw_ref, "OS102011MA1QN1", bx + 132, by + 84, ref_off=(0, -5.5), val_off=(0, 6.0), root_uuid=root_uuid, sheet_path=sr)
        rs.pwr("GND", sw["2"], stub=5, stub_dir="left", root_uuid=root_uuid, sheet_path=sr)
        rs.nc(sw["1"])
        rs.ortho_wire(sw["3"], (q["3"][0] + 10, sw["3"][1]))
        rs.ortho_wire((q["3"][0] + 10, sw["3"][1]), (q["3"][0], coil_m[1]))

        # Terminal block J3/J4
        j = rs.place("IOT:Conn_2", j_ref, "282836-2", bx + 162, by + 36, ref_off=(0, -6.5), val_off=(0, 7.0), root_uuid=root_uuid, sheet_path=sr)
        rs.ortho_wire(k["2"], j["2"])
        rs.ortho_wire(k["3"], j["1"])

    draw_relay(20, 140, 1, "RELAY_01", "Q4", "R25", "R4", "R22", "Q1", "K1", "CR1", "R33", "D7", "SW1", "J3")
    draw_relay(207, 140, 2, "RELAY_02", "Q3", "R24", "R5", "R23", "Q2", "K2", "CR2", "R6", "D6", "SW2", "J4")

    # Write all sheets
    for sh in [root, p, m, spis, rs]:
        path = sh.write()
        print("Wrote:", path)

    # Write minimal KiCad 7 project file
    pro_path = os.path.join(OUT_DIR, "IOT_GATEWAY.kicad_pro")
    pro = """{
  "board": {
    "design_settings": {
      "defaults": {}
    }
  },
  "meta": {
    "filename": "IOT_GATEWAY.kicad_pro",
    "version": 1
  },
  "schematic": {
    "legacy_lib_dir": "",
    "legacy_lib_list": []
  },
  "sheets": [
    ["%s", "IOT_GATEWAY"],
    ["%s", "power"],
    ["%s", "mcu"],
    ["%s", "spi_bus"],
    ["%s", "rs485_relay"]
  ],
  "text_variables": {}
}
""" % (root_uuid, power_uuid, mcu_uuid, spi_uuid, rs485_uuid)
    with open(pro_path, "w", encoding="utf-8") as f:
        f.write(pro)
    print("Wrote:", pro_path)


if __name__ == "__main__":
    build_project()
