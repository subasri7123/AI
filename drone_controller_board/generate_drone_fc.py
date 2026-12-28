#!/usr/bin/env python3
"""
Generate an industrial-grade, ultra-readable, 8-sheet hierarchical KiCad 10
schematic project for the STM32H743 Drone Flight Controller (Rev 2.0).

Locked Architecture (benchmarked against 15 market/industrial FCs):
  - Form factor:  30.5 x 30.5 mm multirotor stack
  - Battery:      2S-6S LiPo (7.4-25.2 V) + SMBJ30A TVS + VBAT/CURR ADC
  - Power:        TPS54360DDAR (5V/3.5A), TPS54231DRG4 (9V/2A), USB-C OR,
                  dual isolated AP2112K-3.3 LDOs (+3V3 & +3V3_SNS)
  - MCU:          Single STM32H743VIT6 split across 4 clean logical units
                  (U5A Power/Clock/Boot, U5B USB/SWD/ADC/Ctrl, U5C Buses, U5D UART/Motor)
  - Sensors:      Dual ICM-42688-P (SPI1 & SPI3), BMP388 (I2C2 0x76),
                  optional DNP BMM150 magnetometer (I2C2 0x10)
  - Video:        Dual-camera analog switch (74LVC1G3157 / TS5A3159, CAM_SW=PE11),
                  AT7456E analog OSD (SPI2), GPIO VTX PIT switch (+9V -> +9V_VTX,
                  AO3401A + 2N7002, VTX_PWR_EN=PE10), DJI O3/O4 6-pin JST-GH
  - Actuators:    Named 8-pin JST-SH 4-in-1 ESC + M5-M8 aux (33R damping)
  - Comms/Log:    Named GPS+Mag, RC RX, Telem, Spare UART7, I2C1, DroneCAN
                  (TJA1051T/3/1J), microSD (SDMMC1), optional DNP W25Q128, WS2812B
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
# Symbol Library Builders (IEEE/IEC-style, readable pin names & crisp strokes)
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


def make_box_symbol(lib_id, ref_prefix, value, pins, width=22.86, pitch=3.81,
                    footprint="", description="", top_pins=None, bot_pins=None,
                    min_height=0, pin_len=3.81, fill_type="background", font_size=1.016):
    left_pins = [p for p in pins if p[2] == 'L']
    right_pins = [p for p in pins if p[2] == 'R']
    top_pins = top_pins or []
    bot_pins = bot_pins or []

    n_side = max(len(left_pins), len(right_pins), 1)
    h = max((n_side + 1) * pitch, min_height)
    h = snap(h, 2.54)
    half_w = snap(width / 2, 1.27)
    half_h = snap(h / 2, 1.27)

    lines, short = sym_header(lib_id, ref_prefix, value, footprint=footprint, description=description)
    lines.append(f'      (symbol {q(short + "_0_1")}')
    lines.append(f'        (rectangle (start {fmt(-half_w)} {fmt(half_h)}) (end {fmt(half_w)} {fmt(-half_h)}) (stroke (width 0.3048) (type default)) (fill (type {fill_type})))')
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
            px = round((-half_w - pin_len) if side == 'L' else (half_w + pin_len), 4)
            angle = 0 if side == 'L' else 180
            lines.append(
                f'        (pin {etype} line (at {fmt(px)} {fmt(py)} {angle}) (length {fmt(pin_len)}) '
                f'(name {q(name)} (effects (font (size {fmt(font_size)} {fmt(font_size)})))) '
                f'(number {q(num)} (effects (font (size 0.889 0.889)))))'
            )
            pin_map[str(num)] = (px, py)

    place_side(left_pins, 'L')
    place_side(right_pins, 'R')

    def place_tb(plist, is_top):
        if not plist:
            return
        step = 5.08 if len(plist) <= 4 else 3.81
        total = (len(plist) - 1) * step
        x_start = snap(-total / 2, 1.27)
        for i, (num, name, etype) in enumerate(plist):
            px = round(x_start + i * step, 4)
            py = round((half_h + pin_len) if is_top else (-half_h - pin_len), 4)
            angle = 270 if is_top else 90
            lines.append(
                f'        (pin {etype} line (at {fmt(px)} {fmt(py)} {angle}) (length {fmt(pin_len)}) '
                f'(name {q(name)} (effects (font (size {fmt(font_size)} {fmt(font_size)})))) '
                f'(number {q(num)} (effects (font (size 0.889 0.889)))))'
            )
            pin_map[str(num)] = (px, py)

    place_tb(top_pins, True)
    place_tb(bot_pins, False)

    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), pin_map


def make_named_conn(lib_id, value, pin_names, side='L', width=19.05, pitch=3.81, footprint="", description=""):
    """Connector symbol with meaningful signal names right inside the body."""
    pins = [(str(i + 1), nm, side, "passive") for i, nm in enumerate(pin_names)]
    return make_box_symbol(lib_id, "J", value, pins, width=width, pitch=pitch,
                           footprint=footprint, description=description, pin_len=3.81, font_size=1.016)


def make_spdt_switch_symbol():
    """Custom clean SPDT Analog Switch symbol (74LVC1G3157 / TS5A3159) for Dual-Cam mux."""
    lib_id = "DroneLib:SPDT_MUX"
    lines, short = sym_header(lib_id, "U", "TS5A3159",
                              footprint="Package_TO_SOT_SMD:SOT-23-6",
                              description="SPDT Analog Video Switch (Dual Camera CAM1/CAM2)")
    lines.append(f'      (symbol {q(short + "_0_1")}')
    lines.append('        (rectangle (start -8.89 7.62) (end 8.89 -7.62) (stroke (width 0.3048) (type default)) (fill (type background)))')
    # Internal switch diagram
    lines.append('        (circle (center -3.81 2.54) (radius 0.508) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('        (circle (center -3.81 -2.54) (radius 0.508) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('        (circle (center 3.81 0) (radius 0.508) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('        (polyline (pts (xy 3.302 0) (xy -3.302 2.286)) (stroke (width 0.3048) (type default)) (fill (type none)))')
    lines.append('        (polyline (pts (xy 0 -7.62) (xy 0 -1.27)) (stroke (width 0.1524) (type dash)) (fill (type none)))')
    lines.append('      )')
    lines.append(f'      (symbol {q(short + "_1_1")}')
    lines.append('        (pin passive line (at -12.7 2.54 0) (length 3.81) (name "NO" (effects (font (size 0.95 0.95)))) (number "1" (effects (font (size 0.889 0.889)))))')
    lines.append('        (pin passive line (at -12.7 -2.54 0) (length 3.81) (name "NC" (effects (font (size 0.95 0.95)))) (number "3" (effects (font (size 0.889 0.889)))))')
    lines.append('        (pin passive line (at 12.7 0 180) (length 3.81) (name "COM" (effects (font (size 0.95 0.95)))) (number "4" (effects (font (size 0.889 0.889)))))')
    lines.append('        (pin input line (at 0 -11.43 90) (length 3.81) (name "SEL" (effects (font (size 0.95 0.95)))) (number "6" (effects (font (size 0.889 0.889)))))')
    lines.append('        (pin power_in line (at 0 11.43 270) (length 3.81) (name "V+" (effects (font (size 0.95 0.95)))) (number "5" (effects (font (size 0.889 0.889)))))')
    lines.append('        (pin power_in line (at 5.08 -11.43 90) (length 3.81) (name "GND" (effects (font (size 0.95 0.95)))) (number "2" (effects (font (size 0.889 0.889)))))')
    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), {
        "1": (-12.7, 2.54), "3": (-12.7, -2.54), "4": (12.7, 0),
        "6": (0, -11.43), "5": (0, 11.43), "2": (5.08, -11.43)
    }


def make_mosfet_symbol(is_pmos=False):
    """Crisp IEEE MOSFET symbol with gate gap, channel segments, arrow & body diode."""
    lib_id = "DroneLib:PMOS" if is_pmos else "DroneLib:NMOS"
    val = "AO3401A" if is_pmos else "2N7002"
    desc = "P-Channel Power MOSFET (VTX PIT Switch)" if is_pmos else "N-Channel Logic MOSFET"
    lines, short = sym_header(lib_id, "Q", val, footprint="Package_TO_SOT_SMD:SOT-23", description=desc)
    lines.append(f'      (symbol {q(short + "_0_1")}')
    lines.append('        (circle (center 0.635 0) (radius 3.175) (stroke (width 0.254) (type default)) (fill (type none)))')
    # Gate plate
    lines.append('        (polyline (pts (xy -1.27 -2.032) (xy -1.27 2.032)) (stroke (width 0.254) (type default)) (fill (type none)))')
    # Channel segments
    for y0, y1 in [(1.524, 2.286), (-0.381, 0.381), (-2.286, -1.524)]:
        lines.append(f'        (polyline (pts (xy -0.508 {fmt(y0)}) (xy -0.508 {fmt(y1)})) (stroke (width 0.254) (type default)) (fill (type none)))')
    # Drain & Source leads
    lines.append('        (polyline (pts (xy -0.508 1.905) (xy 1.27 1.905) (xy 1.27 3.81)) (stroke (width 0.2032) (type default)) (fill (type none)))')
    lines.append('        (polyline (pts (xy -0.508 -1.905) (xy 1.27 -1.905) (xy 1.27 -3.81)) (stroke (width 0.2032) (type default)) (fill (type none)))')
    lines.append('        (polyline (pts (xy -0.508 0) (xy 1.27 0) (xy 1.27 -1.905)) (stroke (width 0.2032) (type default)) (fill (type none)))')
    # Arrow on channel (points right for PMOS, left for NMOS)
    if is_pmos:
        lines.append('        (polyline (pts (xy -0.254 0.508) (xy 0.762 0) (xy -0.254 -0.508)) (stroke (width 0.2032) (type default)) (fill (type outline)))')
    else:
        lines.append('        (polyline (pts (xy 0.508 0.508) (xy -0.508 0) (xy 0.508 -0.508)) (stroke (width 0.2032) (type default)) (fill (type outline)))')
    # Body diode
    lines.append('        (polyline (pts (xy 1.27 1.27) (xy 2.54 1.27) (xy 2.54 -1.27) (xy 1.27 -1.27)) (stroke (width 0.1524) (type default)) (fill (type none)))')
    if is_pmos:
        lines.append('        (polyline (pts (xy 2.032 0.508) (xy 3.048 0.508) (xy 2.54 -0.508) (xy 2.032 0.508)) (stroke (width 0.1524) (type default)) (fill (type none)))')
        lines.append('        (polyline (pts (xy 2.032 -0.508) (xy 3.048 -0.508)) (stroke (width 0.1524) (type default)) (fill (type none)))')
    else:
        lines.append('        (polyline (pts (xy 2.032 -0.508) (xy 3.048 -0.508) (xy 2.54 0.508) (xy 2.032 -0.508)) (stroke (width 0.1524) (type default)) (fill (type none)))')
        lines.append('        (polyline (pts (xy 2.032 0.508) (xy 3.048 0.508)) (stroke (width 0.1524) (type default)) (fill (type none)))')
    lines.append('      )')
    lines.append(f'      (symbol {q(short + "_1_1")}')
    lines.append('        (pin input line (at -5.08 0 0) (length 3.81) (name "G" (effects (font (size 0.8 0.8)))) (number "1" (effects (font (size 0.8 0.8)))))')
    lines.append('        (pin passive line (at 1.27 -5.08 90) (length 1.27) (name "S" (effects (font (size 0.8 0.8)))) (number "2" (effects (font (size 0.8 0.8)))))')
    lines.append('        (pin passive line (at 1.27 5.08 270) (length 1.27) (name "D" (effects (font (size 0.8 0.8)))) (number "3" (effects (font (size 0.8 0.8)))))')
    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), {"1": (-5.08, 0), "2": (1.27, -5.08), "3": (1.27, 5.08)}


def make_resistor_symbol():
    lines, short = sym_header("DroneLib:R", "R", "R", footprint="Resistor_SMD:R_0603_1608Metric",
                              hide_names=True, hide_numbers=True)
    lines.append(f'      (symbol {q(short + "_0_1")}')
    lines.append('        (rectangle (start -0.889 -2.54) (end 0.889 2.54) (stroke (width 0.254) (type default)) (fill (type none)))')
    lines.append('      )')
    lines.append(f'      (symbol {q(short + "_1_1")}')
    lines.append('        (pin passive line (at 0 3.81 270) (length 1.27) (name "~" (effects (font (size 1.0 1.0)))) (number "1" (effects (font (size 1.0 1.0)))))')
    lines.append('        (pin passive line (at 0 -3.81 90) (length 1.27) (name "~" (effects (font (size 1.0 1.0)))) (number "2" (effects (font (size 1.0 1.0)))))')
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
        lines.append('        (rectangle (start -1.905 0.508) (end 1.905 1.016) (stroke (width 0.254) (type default)) (fill (type none)))')
        lines.append('        (rectangle (start -1.905 -1.016) (end 1.905 -0.508) (stroke (width 0.254) (type default)) (fill (type outline)))')
        lines.append('        (text "+" (at -1.524 1.905 0) (effects (font (size 1.143 1.143))))')
    else:
        lines.append('        (polyline (pts (xy -1.905 0.762) (xy 1.905 0.762)) (stroke (width 0.3556) (type default)) (fill (type none)))')
        lines.append('        (polyline (pts (xy -1.905 -0.762) (xy 1.905 -0.762)) (stroke (width 0.3556) (type default)) (fill (type none)))')
    lines.append('      )')
    lines.append(f'      (symbol {q(short + "_1_1")}')
    lines.append('        (pin passive line (at 0 3.81 270) (length 2.794) (name "~" (effects (font (size 1.0 1.0)))) (number "1" (effects (font (size 1.0 1.0)))))')
    lines.append('        (pin passive line (at 0 -3.81 90) (length 2.794) (name "~" (effects (font (size 1.0 1.0)))) (number "2" (effects (font (size 1.0 1.0)))))')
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
    lines.append('        (pin passive line (at 0 3.81 270) (length 1.27) (name "~" (effects (font (size 1.0 1.0)))) (number "1" (effects (font (size 1.0 1.0)))))')
    lines.append('        (pin passive line (at 0 -3.81 90) (length 1.27) (name "~" (effects (font (size 1.0 1.0)))) (number "2" (effects (font (size 1.0 1.0)))))')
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
    lines.append('        (pin passive line (at -3.81 0 0) (length 2.54) (name "A" (effects (font (size 0.9 0.9)))) (number "1" (effects (font (size 0.9 0.9)))))')
    lines.append('        (pin passive line (at 3.81 0 180) (length 2.54) (name "K" (effects (font (size 0.9 0.9)))) (number "2" (effects (font (size 0.9 0.9)))))')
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
    lines.append('        (pin passive line (at -3.81 0 0) (length 2.032) (name "1" (effects (font (size 0.9 0.9)))) (number "1" (effects (font (size 0.9 0.9)))))')
    lines.append('        (pin passive line (at 3.81 0 180) (length 2.032) (name "2" (effects (font (size 0.9 0.9)))) (number "2" (effects (font (size 0.9 0.9)))))')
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
    lines.append('        (pin passive line (at -3.81 0 0) (length 2.286) (name "1" (effects (font (size 0.9 0.9)))) (number "1" (effects (font (size 0.9 0.9)))))')
    lines.append('        (pin passive line (at 3.81 0 180) (length 2.286) (name "2" (effects (font (size 0.9 0.9)))) (number "2" (effects (font (size 0.9 0.9)))))')
    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), {"1": (-3.81, 0), "2": (3.81, 0)}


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
    lines.append(f'        (pin power_in line (at 0 0 {"270" if is_gnd else "90"}) (length 0) hide (name {q(name)} (effects (font (size 1.143 1.143)))) (number "1" (effects (font (size 1.143 1.143)))))')
    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), {"1": (0, 0)}


def make_pwr_flag_symbol():
    lib_id = "power:PWR_FLAG"
    lines, short = sym_header(lib_id, "#FLG", "PWR_FLAG", hide_names=True, hide_numbers=True, is_power=True)
    lines.append(f'      (symbol {q(short + "_0_1")}')
    lines.append('        (polyline (pts (xy 0 0) (xy 0 1.27) (xy -0.889 1.905) (xy 0 2.54) (xy 0.889 1.905) (xy 0 1.27)) (stroke (width 0.2032) (type default)) (fill (type none)))')
    lines.append('      )')
    lines.append(f'      (symbol {q(short + "_1_1")}')
    lines.append('        (pin power_out line (at 0 0 90) (length 0) hide (name "pwr" (effects (font (size 1.0 1.0)))) (number "1" (effects (font (size 1.0 1.0)))))')
    lines.append('      )')
    lines.append('    )')
    return "\n".join(lines), {"1": (0, 0)}


# ---------------------------------------------------------------------------
# Coordinate & Sheet Builder
# ---------------------------------------------------------------------------

def pin_world(cx, cy, pin_local, rot=0, mirror=None):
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
    def __init__(self, filename, title, sheet_num, total_sheets, paper="A3", rev="2.0", comment=""):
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
                ref_off=None, val_off=None, ref_size=1.27, val_size=1.143,
                footprint="", mpn="", supplier="", dnp=False):
        x, y = snap(x), snap(y)
        is_pwr = lib_id.startswith("power:")
        mir_str = f" (mirror {mirror})" if mirror else ""
        if ref_off is None:
            ref_off = (0, -3.81) if not is_pwr else (0, 0)
        if val_off is None:
            val_off = (0, 3.81) if not is_pwr else (0, -3.5 if rot == 0 else 3.5)
        rx, ry = round(x + ref_off[0], 4), round(y + ref_off[1], 4)
        vx, vy = round(x + val_off[0], 4), round(y + val_off[1], 4)
        lines = [
            f'  (symbol (lib_id {q(lib_id)}) (at {fmt(x)} {fmt(y)} {rot}){mir_str} (unit 1)',
            f'    (in_bom {"no" if is_pwr else "yes"}) (on_board {"no" if is_pwr else "yes"}) (dnp {"yes" if dnp else "no"})',
            f'    (uuid {q(uid())})',
            f'    (property "Reference" {q(ref)} (at {fmt(rx)} {fmt(ry)} 0) (effects (font (size {fmt(ref_size)} {fmt(ref_size)}){" bold" if not is_pwr else ""}){" hide" if is_pwr else ""}))',
            f'    (property "Value" {q(value)} (at {fmt(vx)} {fmt(vy)} 0) (effects (font (size {fmt(val_size)} {fmt(val_size)}))))',
            f'    (property "Footprint" {q(footprint)} (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.0 1.0)) hide))',
            f'    (property "Datasheet" "" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.0 1.0)) hide))',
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
        return self.add_sym(lib_id, ref, name, x, y, rot=rot, val_off=val_off, val_size=0.95)

    def pwr_flag(self, x, y, rot=0):
        ref = f"#FLG{self.sheet_num}{self.flg_counter:02d}"
        self.flg_counter += 1
        return self.add_sym("power:PWR_FLAG", ref, "PWR_FLAG", x, y, rot=rot,
                            val_off=(0, -3.2 if rot == 0 else 3.2), val_size=0.762)

    def wire(self, x1, y1, x2, y2):
        x1, y1, x2, y2 = snap(x1), snap(y1), snap(x2), snap(y2)
        if (x1, y1) == (x2, y2):
            return
        self.items.append(
            f'  (wire (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)})) '
            f'(stroke (width 0.1524) (type default)) (uuid {q(uid())}))'
        )

    def junction(self, x, y):
        x, y = snap(x), snap(y)
        self.items.append(f'  (junction (at {fmt(x)} {fmt(y)}) (diameter 0) (color 0 0 0 0) (uuid {q(uid())}))')

    def no_connect(self, x, y):
        x, y = snap(x), snap(y)
        self.items.append(f'  (no_connect (at {fmt(x)} {fmt(y)}) (uuid {q(uid())}))')

    def glabel(self, name, x, y, angle=0, shape="bidirectional", size=1.143):
        x, y = snap(x), snap(y)
        just = " (justify left)" if angle == 0 else (" (justify right)" if angle == 180 else "")
        self.items.append(
            f'  (global_label {q(name)} (shape {shape}) (at {fmt(x)} {fmt(y)} {angle}) '
            f'(fields_autoplaced) (effects (font (size {fmt(size)} {fmt(size)})){just}) '
            f'(uuid {q(uid())}) '
            f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {fmt(x)} {fmt(y)} 0) '
            f'(effects (font (size 0.9 0.9)) hide)))'
        )

    def text(self, txt, x, y, size=1.4, bold=False, color=None):
        x, y = snap(x), snap(y)
        b = " bold" if bold else ""
        c = f" (color {color[0]} {color[1]} {color[2]} {color[3]})" if color else ""
        self.items.append(
            f'  (text {q(txt)} (at {fmt(x)} {fmt(y)} 0) '
            f'(effects (font (size {fmt(size)} {fmt(size)}){b}{c}) (justify left top)) '
            f'(uuid {q(uid())}))'
        )

    def box(self, x1, y1, x2, y2, width=0.254, style="solid", color=None):
        x1, y1, x2, y2 = snap(x1), snap(y1), snap(x2), snap(y2)
        c = f" (color {color[0]} {color[1]} {color[2]} {color[3]})" if color else ""
        self.items.append(
            f'  (polyline (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y1)}) '
            f'(xy {fmt(x2)} {fmt(y2)}) (xy {fmt(x1)} {fmt(y2)}) (xy {fmt(x1)} {fmt(y1)})) '
            f'(stroke (width {fmt(width)}) (type {style}){c}) (uuid {q(uid())}))'
        )

    def section(self, title, x1, y1, x2, y2, color=(30, 68, 130, 1)):
        self.box(x1, y1, x2, y2, width=0.22, style="dash", color=(90, 115, 150, 1))
        self.text(title, x1 + 2.54, y1 + 1.8, size=1.85, bold=True, color=color)

    def sheet_link(self, name, filename, child_uuid, x, y, w, h, desc=""):
        x, y, w, h = snap(x), snap(y), snap(w), snap(h)
        lines = [
            f'  (sheet (at {fmt(x)} {fmt(y)}) (size {fmt(w)} {fmt(h)}) (fields_autoplaced)',
            f'    (stroke (width 0.3048) (type solid) (color 20 68 140 1)) (fill (color 238 245 253 0.85))',
            f'    (uuid {q(child_uuid)})',
            f'    (property "Sheetname" {q(name)} (at {fmt(x)} {fmt(y - 1.5)} 0) (effects (font (size 1.8 1.8) bold) (justify left bottom)))',
            f'    (property "Sheetfile" {q(filename)} (at {fmt(x)} {fmt(y + h + 1.2)} 0) (effects (font (size 1.25 1.25)) (justify left top)))',
            f'  )',
        ]
        self.items.append("\n".join(lines))
        if desc:
            self.text(desc, x + 2.8, y + 3.2, size=1.22, color=(38, 42, 52, 1))

    def render(self, sheet_path="/"):
        lines = [
            '(kicad_sch (version 20231120) (generator "generate_drone_fc.py")',
            f'  (uuid {q(self.sheet_uuid)})',
            f'  (paper {q(self.paper)})',
            '  (title_block',
            f'    (title {q(self.title)})',
            '    (date "2026-12-28")',
            f'    (rev {q(self.rev)})',
            '    (company "STM32H743 Drone FC — India-Sourced Open Hardware")',
            f'    (comment 1 {q(self.comment)})',
            f'    (comment 2 "Sheet {self.sheet_num} of {self.total_sheets} | 30.5x30.5mm Stack")',
            '    (comment 3 "Sourcing: LionCircuits & Robu.in -> Element14 -> DigiKey/Mouser")',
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


def reg(sheet, lib, keys):
    for k in keys:
        sheet.reg(k, lib[k])


# ---------------------------------------------------------------------------
# Symbol Library
# ---------------------------------------------------------------------------

def build_library():
    lib = {}
    lib["DroneLib:R"] = make_resistor_symbol()
    lib["DroneLib:C"] = make_cap_symbol(False)
    lib["DroneLib:CP"] = make_cap_symbol(True)
    lib["DroneLib:L"] = make_inductor_symbol("DroneLib:L", "L")
    lib["DroneLib:FB"] = make_inductor_symbol("DroneLib:FB", "FB")
    lib["DroneLib:D_SCH"] = make_diode_symbol("DroneLib:D_SCH", "SS14", is_schottky=True)
    lib["DroneLib:D_TVS"] = make_diode_symbol("DroneLib:D_TVS", "SMBJ30A", is_tvs=True)
    lib["DroneLib:LED"] = make_diode_symbol("DroneLib:LED", "LED", is_led=True)
    lib["DroneLib:SW_PUSH"] = make_switch_symbol()
    lib["DroneLib:Crystal"] = make_crystal_symbol()
    lib["DroneLib:NMOS"] = make_mosfet_symbol(False)
    lib["DroneLib:PMOS"] = make_mosfet_symbol(True)
    lib["DroneLib:SPDT_MUX"] = make_spdt_switch_symbol()

    for p in ["+VBAT", "+9V", "+9V_VTX", "+5V", "+5V_BUCK", "USB_VBUS", "+3V3", "+3V3_SNS", "CAM_PWR"]:
        lib[f"power:{p}"] = make_power_symbol(p, is_gnd=False)
    lib["power:GND"] = make_power_symbol("GND", is_gnd=True)
    lib["power:PWR_FLAG"] = make_pwr_flag_symbol()

    # Named connectors (readable pin names inside body)
    lib["DroneLib:J_VBAT"] = make_named_conn("DroneLib:J_VBAT", "XT60_VBAT", ["+VBAT", "GND"], side='R', width=19.05,
                                             footprint="Connector_AMASS:AMASS_XT60-M_1x02_P7.20mm_Vertical")
    lib["DroneLib:J_SWD"] = make_named_conn("DroneLib:J_SWD", "SWD_HDR", ["+3V3", "SWDIO", "SWCLK", "GND"], side='R', width=19.05)
    lib["DroneLib:J_BUZZ"] = make_named_conn("DroneLib:J_BUZZ", "BUZZER_5V", ["BZ+", "BZ-"], side='L', width=16.51)
    lib["DroneLib:J_ESC8"] = make_named_conn("DroneLib:J_ESC8", "4IN1_ESC_8P",
                                             ["VBAT", "GND", "CURR", "M1", "M2", "M3", "M4", "TLM"], side='L', width=21.59,
                                             footprint="Connector_JST:JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal")
    lib["DroneLib:J_AUX6"] = make_named_conn("DroneLib:J_AUX6", "AUX_M5_M8",
                                             ["+5V", "GND", "M5", "M6", "M7", "M8"], side='L', width=19.05)
    lib["DroneLib:J_CAM"] = make_named_conn("DroneLib:J_CAM", "ANALOG_CAM", ["PWR", "GND", "VIDEO"], side='R', width=19.05)
    lib["DroneLib:J_VTXA"] = make_named_conn("DroneLib:J_VTXA", "ANALOG_VTX", ["PWR", "GND", "VIDEO", "SA/TRAMP"], side='L', width=21.59)
    lib["DroneLib:J_SEL3"] = make_named_conn("DroneLib:J_SEL3", "CAM_PWR_SEL", ["+5V", "COM", "+9V_VTX"], side='L', width=20.32)
    lib["DroneLib:J_DJI6"] = make_named_conn("DroneLib:J_DJI6", "DJI_O3_HD_VTX",
                                             ["+9V_VTX", "GND", "TX->VTX", "RX<-VTX", "GND", "SBUS"], side='L', width=24.13,
                                             footprint="Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal")
    lib["DroneLib:J_GPS6"] = make_named_conn("DroneLib:J_GPS6", "GPS_MAG_6P",
                                             ["+5V", "TX", "RX", "SCL", "SDA", "GND"], side='L', width=20.32,
                                             footprint="Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal")
    lib["DroneLib:J_RC4"] = make_named_conn("DroneLib:J_RC4", "RC_RX_ELRS",
                                            ["+5V", "GND", "TX", "RX"], side='L', width=19.05,
                                            footprint="Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal")
    lib["DroneLib:J_UART4"] = make_named_conn("DroneLib:J_UART4", "UART_GH_4P",
                                              ["+5V", "TX", "RX", "GND"], side='L', width=19.05,
                                              footprint="Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal")
    lib["DroneLib:J_I2C4"] = make_named_conn("DroneLib:J_I2C4", "I2C1_EXP",
                                             ["+3V3", "SCL", "SDA", "GND"], side='L', width=19.05,
                                             footprint="Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal")
    lib["DroneLib:J_CAN4"] = make_named_conn("DroneLib:J_CAN4", "DRONECAN_4P",
                                             ["+5V", "CAN_H", "CAN_L", "GND"], side='L', width=21.59,
                                             footprint="Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal")
    lib["DroneLib:J_LED3"] = make_named_conn("DroneLib:J_LED3", "WS2812B_LED",
                                             ["+5V", "GND", "DIN"], side='L', width=19.05)

    # Power ICs
    lib["DroneLib:TPS54360"] = make_box_symbol(
        "DroneLib:TPS54360", "U", "TPS54360DDAR",
        pins=[("2", "VIN", "L", "power_in"), ("3", "EN", "L", "input"), ("4", "RT/CLK", "L", "passive"), ("6", "COMP", "L", "passive"),
              ("1", "BOOT", "R", "passive"), ("8", "SW", "R", "power_out"), ("5", "FB", "R", "input")],
        bot_pins=[("7", "GND", "power_in"), ("9", "EP", "power_in")],
        width=25.4, pitch=5.08, footprint="Package_SO:HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.4x3.2mm"
    )
    lib["DroneLib:TPS54231"] = make_box_symbol(
        "DroneLib:TPS54231", "U", "TPS54231DRG4",
        pins=[("2", "VIN", "L", "power_in"), ("3", "EN", "L", "input"), ("4", "SS", "L", "passive"), ("6", "COMP", "L", "passive"),
              ("1", "BOOT", "R", "passive"), ("8", "PH", "R", "power_out"), ("5", "VSENSE", "R", "input")],
        bot_pins=[("7", "GND", "power_in")],
        width=25.4, pitch=5.08, footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
    )
    lib["DroneLib:LDO_3V3"] = make_box_symbol(
        "DroneLib:LDO_3V3", "U", "AP2112K-3.3",
        pins=[("1", "VIN", "L", "power_in"), ("3", "EN", "L", "input"), ("5", "VOUT", "R", "power_out")],
        bot_pins=[("2", "GND", "power_in")],
        width=20.32, pitch=5.08, footprint="Package_TO_SOT_SMD:SOT-23-5"
    )
    lib["DroneLib:USB_C"] = make_box_symbol(
        "DroneLib:USB_C", "J", "USB-C_16P",
        pins=[("1", "VBUS", "R", "power_out"), ("2", "D+", "R", "bidirectional"), ("3", "D-", "R", "bidirectional"),
              ("4", "CC1", "R", "passive"), ("5", "CC2", "R", "passive"), ("6", "GND", "R", "power_in"), ("7", "SHIELD", "R", "passive")],
        width=19.05, pitch=3.81, footprint="Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A"
    )
    lib["DroneLib:USBLC6"] = make_box_symbol(
        "DroneLib:USBLC6", "U", "USBLC6-2SC6",
        pins=[("1", "I/O1", "L", "bidirectional"), ("3", "I/O2", "L", "bidirectional"),
              ("6", "I/O1_O", "R", "bidirectional"), ("4", "I/O2_O", "R", "bidirectional")],
        top_pins=[("5", "VBUS", "power_in")], bot_pins=[("2", "GND", "power_in")],
        width=20.32, pitch=5.08, footprint="Package_TO_SOT_SMD:SOT-23-6"
    )

    # Split STM32H743VIT6 into 4 ultra-readable functional blocks (U5A..U5D)
    lib["DroneLib:MCU_PWR"] = make_box_symbol(
        "DroneLib:MCU_PWR", "U", "STM32H743VIT6 (A: Core)",
        pins=[
            ("1", "PH0 / OSC_IN", "L", "input"),
            ("2", "PH1 / OSC_OUT", "L", "output"),
            ("3", "NRST", "L", "input"),
            ("4", "BOOT0", "L", "input"),
            ("62", "VCAP1", "R", "passive"),
            ("63", "VCAP2", "R", "passive"),
            ("64", "VBAT", "R", "power_in"),
        ],
        top_pins=[("65", "VDD", "power_in"), ("66", "VDDA", "power_in")],
        bot_pins=[("67", "VSS", "power_in"), ("68", "VSSA", "power_in")],
        width=33.02, pitch=5.08, footprint="Package_QFP:LQFP-100_14x14mm_P0.5mm"
    )
    lib["DroneLib:MCU_CTRL"] = make_box_symbol(
        "DroneLib:MCU_CTRL", "U", "STM32H743VIT6 (B: Ctrl)",
        pins=[
            ("5", "PA12 / USB_DP", "L", "bidirectional"),
            ("6", "PA11 / USB_DM", "L", "bidirectional"),
            ("7", "PA13 / SWDIO", "L", "bidirectional"),
            ("8", "PA14 / SWCLK", "L", "input"),
            ("11", "PC0 / ADC_VBAT", "L", "input"),
            ("12", "PC1 / ADC_CURR", "L", "input"),
            ("17", "PE3 / STAT_LED", "R", "output"),
            ("18", "PE4 / ACT_LED", "R", "output"),
            ("19", "PE2 / BUZZER_EN", "R", "output"),
            ("20", "PA8 / LED_DATA", "R", "output"),
            ("69", "PE10 / VTX_PWR_EN", "R", "output"),
            ("70", "PE11 / CAM_SW", "R", "output"),
        ],
        width=38.1, pitch=5.08
    )
    lib["DroneLib:MCU_BUS"] = make_box_symbol(
        "DroneLib:MCU_BUS", "U", "STM32H743VIT6 (C: Buses)",
        pins=[
            ("21", "PA5 / SPI1_SCK", "L", "output"),
            ("22", "PA6 / SPI1_MISO", "L", "input"),
            ("23", "PD7 / SPI1_MOSI", "L", "output"),
            ("24", "PC15 / IMU1_CS", "L", "output"),
            ("25", "PC4 / IMU1_INT", "L", "input"),
            ("26", "PB13 / SPI2_SCK", "L", "output"),
            ("27", "PB14 / SPI2_MISO", "L", "input"),
            ("28", "PB15 / SPI2_MOSI", "L", "output"),
            ("29", "PB12 / OSD_CS", "L", "output"),
            ("30", "PB3 / SPI3_SCK", "L", "output"),
            ("31", "PB4 / SPI3_MISO", "L", "input"),
            ("32", "PB5 / SPI3_MOSI", "L", "output"),
            ("33", "PC13 / IMU2_CS", "L", "output"),
            ("34", "PC5 / IMU2_INT", "L", "input"),
            ("35", "PD15 / FLASH_CS", "L", "output"),
            ("13", "PB6 / I2C1_SCL", "R", "bidirectional"),
            ("14", "PB7 / I2C1_SDA", "R", "bidirectional"),
            ("15", "PB10 / I2C2_SCL", "R", "bidirectional"),
            ("16", "PB11 / I2C2_SDA", "R", "bidirectional"),
            ("9", "PD0 / CAN1_RX", "R", "input"),
            ("10", "PD1 / CAN1_TX", "R", "output"),
            ("48", "PC12 / SD_CLK", "R", "output"),
            ("49", "PD2 / SD_CMD", "R", "bidirectional"),
            ("50", "PC8 / SD_D0", "R", "bidirectional"),
            ("51", "PC9 / SD_D1", "R", "bidirectional"),
            ("52", "PC10 / SD_D2", "R", "bidirectional"),
            ("53", "PC11 / SD_D3", "R", "bidirectional"),
        ],
        width=40.64, pitch=5.08
    )
    lib["DroneLib:MCU_IO"] = make_box_symbol(
        "DroneLib:MCU_IO", "U", "STM32H743VIT6 (D: UART/TIM)",
        pins=[
            ("36", "PA9 / UART1_TX", "L", "output"),
            ("37", "PA10 / UART1_RX", "L", "input"),
            ("38", "PD5 / UART2_TX", "L", "output"),
            ("39", "PD6 / UART2_RX", "L", "input"),
            ("40", "PD8 / UART3_TX", "L", "output"),
            ("41", "PD9 / UART3_RX", "L", "input"),
            ("42", "PB8 / UART4_RX", "L", "input"),
            ("43", "PB9 / UART4_TX", "L", "output"),
            ("44", "PC6 / UART6_TX", "L", "output"),
            ("45", "PC7 / UART6_RX", "L", "input"),
            ("46", "PE8 / UART7_TX", "L", "output"),
            ("47", "PE7 / UART7_RX", "L", "input"),
            ("54", "PB0 / M1_TIM3CH3", "R", "output"),
            ("55", "PB1 / M2_TIM3CH4", "R", "output"),
            ("56", "PA0 / M3_TIM5CH1", "R", "output"),
            ("57", "PA1 / M4_TIM5CH2", "R", "output"),
            ("58", "PA2 / M5_TIM5CH3", "R", "output"),
            ("59", "PA3 / M6_TIM5CH4", "R", "output"),
            ("60", "PD12 / M7_TIM4CH1", "R", "output"),
            ("61", "PD13 / M8_TIM4CH2", "R", "output"),
        ],
        width=40.64, pitch=5.08
    )

    # Sensors
    lib["DroneLib:ICM42688P"] = make_box_symbol(
        "DroneLib:ICM42688P", "U", "ICM-42688-P",
        pins=[("1", "SCLK", "L", "input"), ("2", "MOSI/SDI", "L", "input"), ("3", "CS", "L", "input"),
              ("4", "MISO/SDO", "R", "tri_state"), ("5", "INT1", "R", "output")],
        top_pins=[("6", "VDD", "power_in"), ("7", "VDDIO", "power_in")], bot_pins=[("8", "GND", "power_in")],
        width=25.4, pitch=5.08, footprint="Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y"
    )
    lib["DroneLib:BMP388"] = make_box_symbol(
        "DroneLib:BMP388", "U", "BMP388",
        pins=[("1", "SCK/SCL", "L", "input"), ("2", "SDI/SDA", "L", "bidirectional"),
              ("3", "SDO(ADDR)", "L", "input"), ("4", "CSB(I2C)", "L", "input")],
        top_pins=[("5", "VDD", "power_in"), ("6", "VDDIO", "power_in")], bot_pins=[("7", "GND", "power_in")],
        width=25.4, pitch=5.08, footprint="Package_LGA:Bosch_LGA-10_2x2mm_P0.5mm"
    )
    lib["DroneLib:BMM150"] = make_box_symbol(
        "DroneLib:BMM150", "U", "BMM150",
        pins=[("1", "SCK/SCL", "L", "input"), ("2", "SDI/SDA", "L", "bidirectional"),
              ("3", "SDO(ADDR)", "L", "input"), ("4", "CSB", "L", "input"), ("5", "PS(I2C)", "L", "input")],
        top_pins=[("6", "VDD", "power_in"), ("7", "VDDIO", "power_in")], bot_pins=[("8", "GND", "power_in")],
        width=25.4, pitch=5.08, footprint="Package_CSP:WLCSP-12_1.56x1.56mm_P0.4mm"
    )

    # Video / Comms / Storage
    lib["DroneLib:AT7456E"] = make_box_symbol(
        "DroneLib:AT7456E", "U", "AT7456E",
        pins=[("1", "SCLK", "L", "input"), ("2", "SDIN", "L", "input"), ("3", "SDOUT", "L", "tri_state"),
              ("4", "CS", "L", "input"), ("5", "CLKIN", "L", "input"), ("6", "CLKOUT", "L", "output"),
              ("7", "VIN", "R", "input"), ("8", "VOUT", "R", "output"), ("9", "SAG", "R", "passive")],
        top_pins=[("10", "DVDD", "power_in"), ("11", "AVDD", "power_in"), ("12", "PVDD", "power_in")],
        bot_pins=[("13", "DGND", "power_in"), ("14", "AGND", "power_in")],
        width=27.94, pitch=5.08, footprint="Package_SO:TSSOP-28_4.4x9.7mm_P0.65mm"
    )
    lib["DroneLib:TJA1051"] = make_box_symbol(
        "DroneLib:TJA1051", "U", "TJA1051T/3/1J",
        pins=[("1", "TXD", "L", "input"), ("4", "RXD", "L", "output"), ("8", "S", "L", "input"),
              ("7", "CANH", "R", "bidirectional"), ("6", "CANL", "R", "bidirectional")],
        top_pins=[("3", "VCC", "power_in"), ("5", "VIO", "power_in")], bot_pins=[("2", "GND", "power_in")],
        width=25.4, pitch=5.08, footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
    )
    lib["DroneLib:MicroSD"] = make_box_symbol(
        "DroneLib:MicroSD", "J", "MicroSD_SDMMC1",
        pins=[("1", "DAT2", "L", "bidirectional"), ("2", "DAT3/CS", "L", "bidirectional"),
              ("3", "CMD", "L", "bidirectional"), ("5", "CLK", "L", "input"),
              ("7", "DAT0", "L", "bidirectional"), ("8", "DAT1", "L", "bidirectional")],
        top_pins=[("4", "VDD", "power_in")], bot_pins=[("6", "VSS", "power_in"), ("9", "SHIELD", "passive")],
        width=25.4, pitch=5.08, footprint="Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5"
    )
    lib["DroneLib:W25Q128"] = make_box_symbol(
        "DroneLib:W25Q128", "U", "W25Q128JVSIQ",
        pins=[("1", "/CS", "L", "input"), ("5", "DI/MOSI", "L", "input"), ("6", "CLK", "L", "input"),
              ("2", "DO/MISO", "R", "tri_state"), ("3", "/WP", "R", "input"), ("7", "/HOLD", "R", "input")],
        top_pins=[("8", "VCC", "power_in")], bot_pins=[("4", "GND", "power_in")],
        width=25.4, pitch=5.08, footprint="Package_SO:SOIC-8_5.23x5.23mm_P1.27mm"
    )
    return lib


# ---------------------------------------------------------------------------
# Sheet 2: Power Supply, Protection & Sensing
# ---------------------------------------------------------------------------

def build_power(lib, total):
    s = Sheet("power.kicad_sch", "DRONE FC — Power Supply, Protection & Sensing", 2, total,
              comment="2S-6S LiPo (7.4-25.2V) -> 5V/3.5A & 9V/2A Bucks, USB-C OR, Dual 3V3 LDOs, ADC")
    reg(s, lib, [
        "DroneLib:J_VBAT", "DroneLib:D_TVS", "DroneLib:D_SCH", "DroneLib:CP", "DroneLib:C",
        "DroneLib:R", "DroneLib:L", "DroneLib:LED", "DroneLib:TPS54360", "DroneLib:TPS54231",
        "DroneLib:LDO_3V3",
        "power:+VBAT", "power:+9V", "power:+5V", "power:+5V_BUCK", "power:USB_VBUS",
        "power:+3V3", "power:+3V3_SNS", "power:GND", "power:PWR_FLAG"
    ])

    # 1. LiPo Input & TVS
    s.section("1. 2S-6S LiPo INPUT (7.4-25.2 V) & SURGE PROTECTION", 15, 18, 130, 102)
    j1 = s.add_sym("DroneLib:J_VBAT", "J1", "XT60_VBAT", 35, 56, ref_off=(0, -10), val_off=(0, 10),
                   mpn="XT60PW-M", supplier="Robu.in")
    s.wire(j1["1"][0], j1["1"][1], 56, j1["1"][1])
    s.wire(56, j1["1"][1], 56, 40)
    s.pwr("+VBAT", 56, 40)
    s.pwr_flag(66, 40)
    s.wire(56, 40, 66, 40)
    s.wire(j1["2"][0], j1["2"][1], 56, j1["2"][1])
    s.wire(56, j1["2"][1], 56, 78)
    s.pwr("GND", 56, 78)
    s.pwr_flag(66, 78, rot=180)
    s.wire(56, 78, 66, 78)

    d1 = s.add_sym("DroneLib:D_TVS", "D1", "SMBJ30A", 80, 60, rot=90, ref_off=(4, -2), val_off=(7, 2),
                   mpn="SMBJ30A", supplier="LionCircuits")
    s.pwr("+VBAT", 80, 44)
    s.wire(80, 44, d1["2"][0], d1["2"][1])
    s.wire(d1["1"][0], d1["1"][1], 80, 76)
    s.pwr("GND", 80, 76)

    c1 = s.add_sym("DroneLib:CP", "C1", "470uF/35V", 100, 60, ref_off=(4, -2), val_off=(5.5, 2),
                   mpn="EEU-FR1V471", supplier="Element14")
    s.pwr("+VBAT", 100, 44)
    s.wire(100, 44, c1["1"][0], c1["1"][1])
    s.wire(c1["2"][0], c1["2"][1], 100, 76)
    s.pwr("GND", 100, 76)

    c2 = s.add_sym("DroneLib:C", "C2", "100nF/50V", 118, 60, ref_off=(4, -2), val_off=(5.5, 2))
    s.pwr("+VBAT", 118, 44)
    s.wire(118, 44, c2["1"][0], c2["1"][1])
    s.wire(c2["2"][0], c2["2"][1], 118, 76)
    s.pwr("GND", 118, 76)
    s.text("Bulk cap absorbs ESC regenerative braking spikes.\nTVS clamps transients above 30 V (safe for 6S = 25.2 V).",
           18, 88, size=1.15, color=(65, 70, 85, 1))

    # 2. +5V / 3.5A Buck (TPS54360DDAR)
    s.section("2. +5V / 3.5A BUCK REGULATOR (TPS54360DDAR — LionCircuits)", 140, 18, 400, 130)
    u1 = s.add_sym("DroneLib:TPS54360", "U1", "TPS54360DDAR", 248, 68, ref_off=(0, -16), val_off=(0, -13),
                   mpn="TPS54360DDAR", supplier="LionCircuits")
    s.wire(u1["2"][0], u1["2"][1], 182, u1["2"][1])
    s.pwr("+VBAT", 182, 46)
    s.wire(182, 46, 182, u1["2"][1])
    c3 = s.add_sym("DroneLib:C", "C3", "10uF/50V", 162, 76, ref_off=(4, -2), val_off=(5.5, 2))
    s.wire(162, u1["2"][1], c3["1"][0], c3["1"][1])
    s.wire(162, u1["2"][1], 182, u1["2"][1])
    s.junction(182, u1["2"][1])
    s.wire(c3["2"][0], c3["2"][1], 162, 92)
    s.pwr("GND", 162, 92)

    r1 = s.add_sym("DroneLib:R", "R1", "100k", 198, 56, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(182, u1["2"][1], 198, u1["2"][1])
    s.wire(198, u1["2"][1], r1["1"][0], r1["1"][1])
    s.junction(198, u1["2"][1])
    s.wire(r1["2"][0], r1["2"][1], u1["3"][0], u1["3"][1])
    r2 = s.add_sym("DroneLib:R", "R2", "22k", 198, 78, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(r1["2"][0], r1["2"][1], r2["1"][0], r2["1"][1])
    s.junction(r1["2"][0], r1["2"][1])
    s.wire(r2["2"][0], r2["2"][1], 198, 92)
    s.pwr("GND", 198, 92)

    r3 = s.add_sym("DroneLib:R", "R3", "162k", 214, 86, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(u1["4"][0], u1["4"][1], 214, u1["4"][1])
    s.wire(214, u1["4"][1], r3["1"][0], r3["1"][1])
    s.wire(r3["2"][0], r3["2"][1], 214, 98)
    s.pwr("GND", 214, 98)

    r4 = s.add_sym("DroneLib:R", "R4", "15k", 226, 92, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(u1["6"][0], u1["6"][1], 226, u1["6"][1])
    s.wire(226, u1["6"][1], r4["1"][0], r4["1"][1])
    c5 = s.add_sym("DroneLib:C", "C5", "2.2nF", 226, 106, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(r4["2"][0], r4["2"][1], c5["1"][0], c5["1"][1])
    s.wire(c5["2"][0], c5["2"][1], 226, 118)
    s.pwr("GND", 226, 118)

    for gp in ["7", "9"]:
        s.wire(u1[gp][0], u1[gp][1], u1[gp][0], 98)
        s.pwr("GND", u1[gp][0], 98)

    c6 = s.add_sym("DroneLib:C", "C6", "100nF", 278, 60, ref_off=(4, -2), val_off=(4.5, 2))
    s.wire(u1["1"][0], u1["1"][1], 278, u1["1"][1])
    s.wire(278, u1["1"][1], c6["1"][0], c6["1"][1])
    s.wire(c6["2"][0], c6["2"][1], 278, u1["8"][1])
    s.junction(278, u1["8"][1])

    s.wire(u1["8"][0], u1["8"][1], 298, u1["8"][1])
    d2 = s.add_sym("DroneLib:D_SCH", "D2", "SS36", 290, 90, rot=90, ref_off=(4, -2), val_off=(4.5, 2))
    s.wire(290, u1["8"][1], d2["2"][0], d2["2"][1])
    s.junction(290, u1["8"][1])
    s.wire(d2["1"][0], d2["1"][1], 290, 104)
    s.pwr("GND", 290, 104)

    l1 = s.add_sym("DroneLib:L", "L1", "10uH/4A", 312, u1["8"][1], rot=90, ref_off=(0, -4.5), val_off=(0, 4.5))
    s.wire(298, u1["8"][1], l1["1"][0], l1["1"][1])
    s.wire(l1["2"][0], l1["2"][1], 368, l1["2"][1])
    s.pwr("+5V_BUCK", 368, 52)
    s.wire(368, 52, 368, l1["2"][1])
    s.pwr_flag(356, l1["2"][1])
    s.wire(356, l1["2"][1], 368, l1["2"][1])

    for cx, cref in [(332, "C7"), (348, "C8")]:
        cc = s.add_sym("DroneLib:C", cref, "22uF/16V", cx, 90, ref_off=(4, -2), val_off=(5.5, 2))
        s.wire(cx, l1["2"][1], cc["1"][0], cc["1"][1])
        s.junction(cx, l1["2"][1])
        s.wire(cc["2"][0], cc["2"][1], cx, 104)
        s.pwr("GND", cx, 104)

    r5 = s.add_sym("DroneLib:R", "R5", "52.3k 1%", 382, 86, ref_off=(4.5, -2), val_off=(6, 2))
    s.wire(368, l1["2"][1], 382, l1["2"][1])
    s.wire(382, l1["2"][1], r5["1"][0], r5["1"][1])
    s.wire(r5["2"][0], r5["2"][1], 382, 110)
    s.wire(u1["5"][0], u1["5"][1], 316, u1["5"][1])
    s.wire(316, u1["5"][1], 316, 110)
    s.wire(316, 110, 382, 110)
    r6 = s.add_sym("DroneLib:R", "R6", "10k 1%", 382, 116, ref_off=(4.5, -2), val_off=(5.5, 2))
    s.junction(382, 110)
    s.wire(382, 110, r6["1"][0], r6["1"][1])
    s.wire(r6["2"][0], r6["2"][1], 382, 125)
    s.pwr("GND", 382, 125)

    s.text("Vout = 0.8V × (1 + R5/R6) = 0.8 × (1 + 52.3/10) = 4.98 V  |  fsw ≈ 600 kHz  |  UVLO ≈ 6.6 V",
           148, 120, size=1.15, bold=True, color=(35, 65, 115, 1))

    # 3. +9V / 2A Buck (TPS54231DRG4)
    s.section("3. +9V / 2A BUCK FOR HD & ANALOG VTX (TPS54231DRG4 — LionCircuits)", 140, 140, 400, 248)
    u2 = s.add_sym("DroneLib:TPS54231", "U2", "TPS54231DRG4", 248, 188, ref_off=(0, -16), val_off=(0, -13),
                   mpn="TPS54231DRG4", supplier="LionCircuits")
    s.wire(u2["2"][0], u2["2"][1], 182, u2["2"][1])
    s.pwr("+VBAT", 182, 166)
    s.wire(182, 166, 182, u2["2"][1])
    c9 = s.add_sym("DroneLib:C", "C9", "10uF/50V", 162, 196, ref_off=(4, -2), val_off=(5.5, 2))
    s.wire(162, u2["2"][1], c9["1"][0], c9["1"][1])
    s.wire(162, u2["2"][1], 182, u2["2"][1])
    s.junction(182, u2["2"][1])
    s.wire(c9["2"][0], c9["2"][1], 162, 212)
    s.pwr("GND", 162, 212)

    r10 = s.add_sym("DroneLib:R", "R10", "100k", 198, 178, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(182, u2["2"][1], 198, u2["2"][1])
    s.wire(198, u2["2"][1], r10["1"][0], r10["1"][1])
    s.junction(198, u2["2"][1])
    s.wire(r10["2"][0], r10["2"][1], u2["3"][0], u2["3"][1])

    c10 = s.add_sym("DroneLib:C", "C10", "10nF", 214, 206, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(u2["4"][0], u2["4"][1], 214, u2["4"][1])
    s.wire(214, u2["4"][1], c10["1"][0], c10["1"][1])
    s.wire(c10["2"][0], c10["2"][1], 214, 218)
    s.pwr("GND", 214, 218)

    r9 = s.add_sym("DroneLib:R", "R9", "22k", 226, 212, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(u2["6"][0], u2["6"][1], 226, u2["6"][1])
    s.wire(226, u2["6"][1], r9["1"][0], r9["1"][1])
    c12 = s.add_sym("DroneLib:C", "C12", "2.2nF", 226, 226, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(r9["2"][0], r9["2"][1], c12["1"][0], c12["1"][1])
    s.wire(c12["2"][0], c12["2"][1], 226, 236)
    s.pwr("GND", 226, 236)

    s.wire(u2["7"][0], u2["7"][1], u2["7"][0], 218)
    s.pwr("GND", u2["7"][0], 218)

    c11 = s.add_sym("DroneLib:C", "C11", "100nF", 278, 180, ref_off=(4, -2), val_off=(4.5, 2))
    s.wire(u2["1"][0], u2["1"][1], 278, u2["1"][1])
    s.wire(278, u2["1"][1], c11["1"][0], c11["1"][1])
    s.wire(c11["2"][0], c11["2"][1], 278, u2["8"][1])
    s.junction(278, u2["8"][1])

    s.wire(u2["8"][0], u2["8"][1], 298, u2["8"][1])
    d3 = s.add_sym("DroneLib:D_SCH", "D3", "SS34", 290, 210, rot=90, ref_off=(4, -2), val_off=(4.5, 2))
    s.wire(290, u2["8"][1], d3["2"][0], d3["2"][1])
    s.junction(290, u2["8"][1])
    s.wire(d3["1"][0], d3["1"][1], 290, 224)
    s.pwr("GND", 290, 224)

    l2 = s.add_sym("DroneLib:L", "L2", "15uH/2.5A", 312, u2["8"][1], rot=90, ref_off=(0, -4.5), val_off=(0, 4.5))
    s.wire(298, u2["8"][1], l2["1"][0], l2["1"][1])
    s.wire(l2["2"][0], l2["2"][1], 368, l2["2"][1])
    s.pwr("+9V", 368, 172)
    s.wire(368, 172, 368, l2["2"][1])
    s.pwr_flag(356, l2["2"][1])
    s.wire(356, l2["2"][1], 368, l2["2"][1])

    c13 = s.add_sym("DroneLib:C", "C13", "22uF/16V", 342, 210, ref_off=(4, -2), val_off=(5.5, 2))
    s.wire(342, l2["2"][1], c13["1"][0], c13["1"][1])
    s.junction(342, l2["2"][1])
    s.wire(c13["2"][0], c13["2"][1], 342, 224)
    s.pwr("GND", 342, 224)

    r7 = s.add_sym("DroneLib:R", "R7", "102k 1%", 382, 206, ref_off=(4.5, -2), val_off=(6, 2))
    s.wire(368, l2["2"][1], 382, l2["2"][1])
    s.wire(382, l2["2"][1], r7["1"][0], r7["1"][1])
    s.wire(r7["2"][0], r7["2"][1], 382, 230)
    s.wire(u2["5"][0], u2["5"][1], 316, u2["5"][1])
    s.wire(316, u2["5"][1], 316, 230)
    s.wire(316, 230, 382, 230)
    r8 = s.add_sym("DroneLib:R", "R8", "10k 1%", 382, 236, ref_off=(4.5, -2), val_off=(5.5, 2))
    s.junction(382, 230)
    s.wire(382, 230, r8["1"][0], r8["1"][1])
    s.wire(r8["2"][0], r8["2"][1], 382, 244)
    s.pwr("GND", 382, 244)

    s.text("Vout = 0.8V × (1 + R7/R8) = 0.8 × (1 + 102/10) = 8.96 V  |  Feeds VTX PIT Switch (Sheet 7)",
           148, 239, size=1.15, bold=True, color=(35, 65, 115, 1))

    # 4. +5V Diode-OR & Dual Isolated 3.3V LDOs
    s.section("4. +5V DIODE-OR & DUAL ISOLATED 3.3V LDOs", 15, 112, 130, 228)
    d4 = s.add_sym("DroneLib:D_SCH", "D4", "SS14", 48, 128, ref_off=(0, -3.5), val_off=(0, 3.5))
    s.pwr("+5V_BUCK", 30, 128)
    s.wire(30, 128, d4["1"][0], d4["1"][1])
    d5 = s.add_sym("DroneLib:D_SCH", "D5", "SS14", 48, 140, ref_off=(0, -3.5), val_off=(0, 3.5))
    s.pwr("USB_VBUS", 30, 140)
    s.wire(30, 140, d5["1"][0], d5["1"][1])
    s.wire(d4["2"][0], d4["2"][1], 70, 128)
    s.wire(d5["2"][0], d5["2"][1], 70, 140)
    s.wire(70, 128, 70, 140)
    s.pwr("+5V", 82, 128)
    s.wire(70, 128, 82, 128)
    s.pwr_flag(82, 138, rot=180)
    s.wire(82, 128, 82, 138)

    # U3: Digital +3V3 LDO
    u3 = s.add_sym("DroneLib:LDO_3V3", "U3", "AP2112K-3.3", 68, 162, ref_off=(0, -9.5), val_off=(0, -6.8),
                   mpn="AP2112K-3.3TRG1", supplier="Element14")
    s.pwr("+5V", 40, 152)
    s.wire(40, 152, 40, u3["1"][1])
    s.wire(40, u3["1"][1], u3["1"][0], u3["1"][1])
    s.wire(40, u3["1"][1], 40, u3["3"][1])
    s.wire(40, u3["3"][1], u3["3"][0], u3["3"][1])
    s.junction(40, u3["1"][1])
    s.wire(u3["2"][0], u3["2"][1], u3["2"][0], 178)
    s.pwr("GND", u3["2"][0], 178)
    s.wire(u3["5"][0], u3["5"][1], 95, u3["5"][1])
    s.pwr("+3V3", 95, 152)
    s.wire(95, 152, 95, u3["5"][1])
    c14 = s.add_sym("DroneLib:C", "C14", "10uF", 95, 170, ref_off=(4, -2), val_off=(4, 2))
    s.wire(95, u3["5"][1], c14["1"][0], c14["1"][1])
    s.junction(95, u3["5"][1])
    s.wire(c14["2"][0], c14["2"][1], 95, 180)
    s.pwr("GND", 95, 180)

    r11 = s.add_sym("DroneLib:R", "R11", "1k", 112, 162, ref_off=(4, -2), val_off=(4, 2))
    s.wire(95, u3["5"][1], 112, u3["5"][1])
    s.wire(112, u3["5"][1], r11["1"][0], r11["1"][1])
    ld1 = s.add_sym("DroneLib:LED", "LD1", "PWR_GRN", 112, 174, rot=270, ref_off=(5, -2), val_off=(6, 2))
    s.wire(r11["2"][0], r11["2"][1], ld1["1"][0], ld1["1"][1])
    s.wire(ld1["2"][0], ld1["2"][1], 112, 182)
    s.pwr("GND", 112, 182)

    # U4: Isolated Low-Noise +3V3_SNS LDO
    u4 = s.add_sym("DroneLib:LDO_3V3", "U4", "AP2112K-3.3", 68, 204, ref_off=(0, -9.5), val_off=(0, -6.8),
                   mpn="AP2112K-3.3TRG1", supplier="Element14")
    s.pwr("+5V", 40, 194)
    s.wire(40, 194, 40, u4["1"][1])
    s.wire(40, u4["1"][1], u4["1"][0], u4["1"][1])
    s.wire(40, u4["1"][1], 40, u4["3"][1])
    s.wire(40, u4["3"][1], u4["3"][0], u4["3"][1])
    s.junction(40, u4["1"][1])
    s.wire(u4["2"][0], u4["2"][1], u4["2"][0], 220)
    s.pwr("GND", u4["2"][0], 220)
    s.wire(u4["5"][0], u4["5"][1], 95, u4["5"][1])
    s.pwr("+3V3_SNS", 95, 194)
    s.wire(95, 194, 95, u4["5"][1])
    c17 = s.add_sym("DroneLib:C", "C17", "10uF", 95, 212, ref_off=(4, -2), val_off=(4, 2))
    s.wire(95, u4["5"][1], c17["1"][0], c17["1"][1])
    s.junction(95, u4["5"][1])
    s.wire(c17["2"][0], c17["2"][1], 95, 222)
    s.pwr("GND", 95, 222)

    # 5. VBAT & CURR ADC Filters
    s.section("5. BATTERY VOLTAGE & CURRENT ADC", 15, 236, 130, 282)
    r12 = s.add_sym("DroneLib:R", "R12", "180k", 36, 254, rot=90, ref_off=(0, -3.5), val_off=(0, 3.5))
    s.pwr("+VBAT", 24, 254)
    s.wire(24, 254, r12["1"][0], r12["1"][1])
    s.wire(r12["2"][0], r12["2"][1], 58, 254)
    r13 = s.add_sym("DroneLib:R", "R13", "10k", 48, 266, ref_off=(-4.5, -2), val_off=(-4.5, 2))
    s.wire(48, 254, r13["1"][0], r13["1"][1])
    s.junction(48, 254)
    s.wire(r13["2"][0], r13["2"][1], 48, 276)
    s.pwr("GND", 48, 276)
    s.glabel("ADC_VBAT", 58, 254, 0, "output")

    r14 = s.add_sym("DroneLib:R", "R14", "1k", 96, 254, rot=90, ref_off=(0, -3.5), val_off=(0, 3.5))
    s.glabel("ESC_CURR", 82, 254, 180, "input")
    s.wire(82, 254, r14["1"][0], r14["1"][1])
    s.wire(r14["2"][0], r14["2"][1], 112, 254)
    c21 = s.add_sym("DroneLib:C", "C21", "100nF", 104, 266, ref_off=(4, -2), val_off=(4, 2))
    s.wire(104, 254, c21["1"][0], c21["1"][1])
    s.junction(104, 254)
    s.wire(c21["2"][0], c21["2"][1], 104, 276)
    s.pwr("GND", 104, 276)
    s.glabel("ADC_CURR", 112, 254, 0, "output")

    return s


# ---------------------------------------------------------------------------
# Sheet 3: MCU Core (U5A Power/Clock/Boot + U5B Ctrl/USB/SWD/Buzzer)
# ---------------------------------------------------------------------------

def build_mcu_core(lib, total):
    s = Sheet("mcu_core.kicad_sch", "DRONE FC — STM32H743 Core, USB-C, SWD & Buzzer", 3, total,
              comment="Units U5A & U5B: Power, Clock, Decoupling, USB-C+ESD, SWD, BOOT/NRST, LEDs, Buzzer")
    reg(s, lib, [
        "DroneLib:MCU_PWR", "DroneLib:MCU_CTRL", "DroneLib:Crystal", "DroneLib:C", "DroneLib:R",
        "DroneLib:FB", "DroneLib:SW_PUSH", "DroneLib:USB_C", "DroneLib:USBLC6",
        "DroneLib:J_SWD", "DroneLib:J_BUZZ", "DroneLib:LED", "DroneLib:NMOS",
        "power:+5V", "power:+3V3", "power:USB_VBUS", "power:GND", "power:PWR_FLAG"
    ])

    # Unit A: Power, Clock, Boot, Reset
    s.section("1. STM32H743VIT6 — UNIT A (POWER, CLOCK, BOOT & RESET)", 15, 18, 200, 145)
    u5a = s.add_sym("DroneLib:MCU_PWR", "U5A", "STM32H743VIT6", 118, 86, ref_off=(0, -25), val_off=(0, -22),
                    mpn="STM32H743VIT6", supplier="LionCircuits / Robu.in")
    s.pwr("+3V3", u5a["65"][0], u5a["65"][1] - 8)
    s.wire(u5a["65"][0], u5a["65"][1], u5a["65"][0], u5a["65"][1] - 8)
    fb1 = s.add_sym("DroneLib:FB", "FB1", "600R@100MHz", u5a["66"][0], u5a["66"][1] - 7.62, ref_off=(13, -2), val_off=(14, 2))
    s.wire(u5a["66"][0], u5a["66"][1], fb1["2"][0], fb1["2"][1])
    s.pwr_flag(u5a["66"][0], u5a["66"][1] - 2.54)
    s.junction(u5a["66"][0], u5a["66"][1] - 2.54)
    s.pwr("+3V3", fb1["1"][0], fb1["1"][1] - 6)
    s.wire(fb1["1"][0], fb1["1"][1], fb1["1"][0], fb1["1"][1] - 6)

    for gp in ["67", "68"]:
        s.wire(u5a[gp][0], u5a[gp][1], u5a[gp][0], u5a[gp][1] + 8)
        s.pwr("GND", u5a[gp][0], u5a[gp][1] + 8)

    # 8MHz Crystal
    y1 = s.add_sym("DroneLib:Crystal", "Y1", "8MHz", 55, 62, ref_off=(0, -4), val_off=(0, 4))
    s.wire(u5a["1"][0], u5a["1"][1], 72, u5a["1"][1])
    s.wire(72, u5a["1"][1], 72, y1["2"][1])
    s.wire(72, y1["2"][1], y1["2"][0], y1["2"][1])
    s.wire(u5a["2"][0], u5a["2"][1], 78, u5a["2"][1])
    s.wire(78, u5a["2"][1], 78, 76)
    s.wire(78, 76, 38, 76)
    s.wire(38, 76, 38, y1["1"][1])
    s.wire(38, y1["1"][1], y1["1"][0], y1["1"][1])
    c22 = s.add_sym("DroneLib:C", "C22", "20pF", 28, 70, ref_off=(3.5, -2), val_off=(3.5, 2))
    s.wire(y1["1"][0], y1["1"][1], 28, y1["1"][1])
    s.wire(28, y1["1"][1], c22["1"][0], c22["1"][1])
    s.wire(c22["2"][0], c22["2"][1], 28, 82)
    s.pwr("GND", 28, 82)
    c23 = s.add_sym("DroneLib:C", "C23", "20pF", 84, 68, ref_off=(3.5, -2), val_off=(3.5, 2))
    s.wire(y1["2"][0], y1["2"][1], 84, y1["2"][1])
    s.wire(84, y1["2"][1], c23["1"][0], c23["1"][1])
    s.wire(c23["2"][0], c23["2"][1], 84, 82)
    s.pwr("GND", 84, 82)

    s.wire(u5a["3"][0], u5a["3"][1], u5a["3"][0] - 18, u5a["3"][1])
    s.glabel("NRST", u5a["3"][0] - 18, u5a["3"][1], 180, "input")
    s.wire(u5a["4"][0], u5a["4"][1], u5a["4"][0] - 18, u5a["4"][1])
    s.glabel("BOOT0", u5a["4"][0] - 18, u5a["4"][1], 180, "input")

    # VCAP1/VCAP2/VBAT
    s.wire(u5a["62"][0], u5a["62"][1], u5a["62"][0] + 14, u5a["62"][1])
    c33 = s.add_sym("DroneLib:C", "C33", "2.2uF", u5a["62"][0] + 14, u5a["62"][1] + 8, ref_off=(4, -2), val_off=(4, 2))
    s.wire(u5a["62"][0] + 14, u5a["62"][1], c33["1"][0], c33["1"][1])
    s.wire(c33["2"][0], c33["2"][1], u5a["62"][0] + 14, u5a["62"][1] + 18)
    s.pwr("GND", u5a["62"][0] + 14, u5a["62"][1] + 18)

    s.wire(u5a["63"][0], u5a["63"][1], u5a["63"][0] + 30, u5a["63"][1])
    c34 = s.add_sym("DroneLib:C", "C34", "2.2uF", u5a["63"][0] + 30, u5a["63"][1] + 8, ref_off=(4, -2), val_off=(4, 2))
    s.wire(u5a["63"][0] + 30, u5a["63"][1], c34["1"][0], c34["1"][1])
    s.wire(c34["2"][0], c34["2"][1], u5a["63"][0] + 30, u5a["63"][1] + 18)
    s.pwr("GND", u5a["63"][0] + 30, u5a["63"][1] + 18)

    s.wire(u5a["64"][0], u5a["64"][1], u5a["64"][0] + 14, u5a["64"][1])
    s.pwr("+3V3", u5a["64"][0] + 14, u5a["64"][1] - 6)
    s.wire(u5a["64"][0] + 14, u5a["64"][1], u5a["64"][0] + 14, u5a["64"][1] - 6)

    # Decoupling bank
    for i, cx in enumerate([28, 48, 68, 88, 108, 128]):
        val = "4.7uF" if i == 0 else "100nF"
        cc = s.add_sym("DroneLib:C", f"C{24+i}", val, cx, 126, ref_off=(3.5, -2), val_off=(4, 2))
        s.pwr("+3V3", cx, 114)
        s.wire(cx, 114, cc["1"][0], cc["1"][1])
        s.wire(cc["2"][0], cc["2"][1], cx, 138)
        s.pwr("GND", cx, 138)
    s.text("Place 100nF decoupling caps within 2 mm of each VDD pin during PCB layout.",
           142, 128, size=1.08, color=(65, 70, 85, 1))

    # Unit B: USB, SWD, ADC, LEDs, Buzzer, Video Control
    s.section("2. STM32H743VIT6 — UNIT B (USB, SWD, ADC & CONTROL GPIOs)", 212, 18, 400, 145)
    u5b = s.add_sym("DroneLib:MCU_CTRL", "U5B", "STM32H743VIT6", 306, 82, ref_off=(0, -24), val_off=(0, -21))
    for pn, net in [("5", "USB_DP"), ("6", "USB_DM"), ("7", "SWDIO"), ("8", "SWCLK"),
                    ("11", "ADC_VBAT"), ("12", "ADC_CURR")]:
        px, py = u5b[pn]
        s.wire(px, py, px - 16, py)
        s.glabel(net, px - 16, py, 180, "bidirectional")
    for pn, net in [("17", "STAT_LED"), ("18", "ACT_LED"), ("19", "BUZZER_EN"),
                    ("20", "LED_DATA"), ("69", "VTX_PWR_EN"), ("70", "CAM_SW")]:
        px, py = u5b[pn]
        s.wire(px, py, px + 16, py)
        s.glabel(net, px + 16, py, 0, "output")

    # USB-C + ESD
    s.section("3. USB-C PROGRAMMING PORT & ESD (USBLC6-2SC6)", 15, 156, 155, 250)
    j2 = s.add_sym("DroneLib:USB_C", "J2", "USB-C_16P", 38, 198, ref_off=(0, -18), val_off=(0, -15))
    s.pwr("USB_VBUS", j2["1"][0] + 10, j2["1"][1] - 6)
    s.wire(j2["1"][0], j2["1"][1], j2["1"][0] + 10, j2["1"][1])
    s.wire(j2["1"][0] + 10, j2["1"][1], j2["1"][0] + 10, j2["1"][1] - 6)
    s.wire(j2["6"][0], j2["6"][1], j2["6"][0] + 8, j2["6"][1])
    s.wire(j2["7"][0], j2["7"][1], j2["7"][0] + 8, j2["7"][1])
    s.wire(j2["7"][0] + 8, j2["7"][1], j2["6"][0] + 8, j2["6"][1])
    s.junction(j2["6"][0] + 8, j2["6"][1])
    s.pwr("GND", j2["6"][0] + 8, j2["6"][1] + 8)
    s.wire(j2["6"][0] + 8, j2["6"][1], j2["6"][0] + 8, j2["6"][1] + 8)

    r16 = s.add_sym("DroneLib:R", "R16", "5.1k", 60, 218, ref_off=(-4, -2), val_off=(-4, 2))
    s.wire(j2["4"][0], j2["4"][1], 60, j2["4"][1])
    s.wire(60, j2["4"][1], r16["1"][0], r16["1"][1])
    s.wire(r16["2"][0], r16["2"][1], 60, 228)
    s.pwr("GND", 60, 228)
    r17 = s.add_sym("DroneLib:R", "R17", "5.1k", 76, 218, ref_off=(4, -2), val_off=(4, 2))
    s.wire(j2["5"][0], j2["5"][1], 76, j2["5"][1])
    s.wire(76, j2["5"][1], r17["1"][0], r17["1"][1])
    s.wire(r17["2"][0], r17["2"][1], 76, 228)
    s.pwr("GND", 76, 228)

    u6 = s.add_sym("DroneLib:USBLC6", "U6", "USBLC6-2SC6", 104, 192, ref_off=(0, -14), val_off=(0, -11),
                   mpn="USBLC6-2SC6", supplier="LionCircuits")
    s.wire(j2["2"][0], j2["2"][1], u6["1"][0], u6["1"][1])
    s.wire(j2["3"][0], j2["3"][1], u6["3"][0], u6["3"][1])
    s.pwr("USB_VBUS", u6["5"][0], u6["5"][1] - 6)
    s.wire(u6["5"][0], u6["5"][1], u6["5"][0], u6["5"][1] - 6)
    s.wire(u6["2"][0], u6["2"][1], u6["2"][0], u6["2"][1] + 6)
    s.pwr("GND", u6["2"][0], u6["2"][1] + 6)
    s.wire(u6["6"][0], u6["6"][1], 130, u6["6"][1])
    s.glabel("USB_DP", 130, u6["6"][1], 0, "bidirectional")
    s.wire(u6["4"][0], u6["4"][1], 130, u6["4"][1])
    s.glabel("USB_DM", 130, u6["4"][1], 0, "bidirectional")

    # SWD, BOOT0, NRST
    s.section("4. SWD DEBUG, BOOT0 & NRST", 165, 156, 285, 250)
    j3 = s.add_sym("DroneLib:J_SWD", "J3", "SWD_HDR", 188, 192, ref_off=(0, -13), val_off=(0, -10))
    s.pwr("+3V3", j3["1"][0] + 10, j3["1"][1] - 5)
    s.wire(j3["1"][0], j3["1"][1], j3["1"][0] + 10, j3["1"][1])
    s.wire(j3["1"][0] + 10, j3["1"][1], j3["1"][0] + 10, j3["1"][1] - 5)
    s.wire(j3["2"][0], j3["2"][1], j3["2"][0] + 14, j3["2"][1])
    s.glabel("SWDIO", j3["2"][0] + 14, j3["2"][1], 0, "bidirectional")
    s.wire(j3["3"][0], j3["3"][1], j3["3"][0] + 14, j3["3"][1])
    s.glabel("SWCLK", j3["3"][0] + 14, j3["3"][1], 0, "output")
    s.wire(j3["4"][0], j3["4"][1], j3["4"][0] + 10, j3["4"][1])
    s.pwr("GND", j3["4"][0] + 10, j3["4"][1] + 6)
    s.wire(j3["4"][0] + 10, j3["4"][1], j3["4"][0] + 10, j3["4"][1] + 6)

    sw1 = s.add_sym("DroneLib:SW_PUSH", "SW1", "BOOT0", 248, 184, ref_off=(0, -5), val_off=(0, 5))
    s.pwr("+3V3", sw1["1"][0] - 6, sw1["1"][1])
    s.wire(sw1["1"][0] - 6, sw1["1"][1], sw1["1"][0], sw1["1"][1])
    s.wire(sw1["2"][0], sw1["2"][1], 266, sw1["2"][1])
    s.glabel("BOOT0", 266, sw1["2"][1], 0, "output")
    r15 = s.add_sym("DroneLib:R", "R15", "10k", 258, 196, ref_off=(4, -2), val_off=(4, 2))
    s.wire(258, sw1["2"][1], r15["1"][0], r15["1"][1])
    s.junction(258, sw1["2"][1])
    s.wire(r15["2"][0], r15["2"][1], 258, 206)
    s.pwr("GND", 258, 206)

    sw2 = s.add_sym("DroneLib:SW_PUSH", "SW2", "NRST", 248, 224, ref_off=(0, -5), val_off=(0, 5))
    s.pwr("GND", sw2["1"][0] - 6, sw2["1"][1], rot=180)
    s.wire(sw2["1"][0] - 6, sw2["1"][1], sw2["1"][0], sw2["1"][1])
    s.wire(sw2["2"][0], sw2["2"][1], 266, sw2["2"][1])
    s.glabel("NRST", 266, sw2["2"][1], 0, "output")

    # Status LEDs & Active Buzzer
    s.section("5. STATUS LEDs & 5V ACTIVE BUZZER", 295, 156, 400, 250)
    for y, net, rref, lref, lval in [(176, "STAT_LED", "R20", "LD2", "BLUE_STAT"),
                                     (192, "ACT_LED", "R21", "LD3", "AMBER_ACT")]:
        s.glabel(net, 316, y, 180, "input")
        rr = s.add_sym("DroneLib:R", rref, "1k", 332, y, rot=90, ref_off=(0, -3.5), val_off=(0, 3.5))
        s.wire(316, y, rr["1"][0], rr["1"][1])
        ld = s.add_sym("DroneLib:LED", lref, lval, 350, y, ref_off=(0, -3.8), val_off=(0, 3.8))
        s.wire(rr["2"][0], rr["2"][1], ld["1"][0], ld["1"][1])
        s.wire(ld["2"][0], ld["2"][1], 362, y)
        s.pwr("GND", 362, y + 6)
        s.wire(362, y, 362, y + 6)

    s.glabel("BUZZER_EN", 316, 224, 180, "input")
    r22 = s.add_sym("DroneLib:R", "R22", "1k", 332, 224, rot=90, ref_off=(0, -3.5), val_off=(0, 3.5))
    s.wire(316, 224, r22["1"][0], r22["1"][1])
    q1 = s.add_sym("DroneLib:NMOS", "Q1", "2N7002", 350, 224, ref_off=(6, -4), val_off=(7, 4),
                   mpn="2N7002", supplier="LionCircuits")
    s.wire(r22["2"][0], r22["2"][1], q1["1"][0], q1["1"][1])
    s.wire(q1["2"][0], q1["2"][1], q1["2"][0], 238)
    s.pwr("GND", q1["2"][0], 238)
    r23 = s.add_sym("DroneLib:R", "R23", "100k", 340, 234, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(340, q1["1"][1], r23["1"][0], r23["1"][1])
    s.junction(340, q1["1"][1])
    s.wire(r23["2"][0], r23["2"][1], 340, 242)
    s.pwr("GND", 340, 242)
    j4 = s.add_sym("DroneLib:J_BUZZ", "J4", "BUZZER_5V", 382, 214, ref_off=(0, -9), val_off=(0, -6.5))
    s.pwr("+5V", j4["1"][0] - 8, j4["1"][1] - 6)
    s.wire(j4["1"][0] - 8, j4["1"][1] - 6, j4["1"][0] - 8, j4["1"][1])
    s.wire(j4["1"][0] - 8, j4["1"][1], j4["1"][0], j4["1"][1])
    s.wire(j4["2"][0], j4["2"][1], q1["3"][0], j4["2"][1])
    s.wire(q1["3"][0], j4["2"][1], q1["3"][0], q1["3"][1])

    return s


# ---------------------------------------------------------------------------
# Sheet 4: MCU I/O & Buses (U5C Buses + U5D UARTs/Motors)
# ---------------------------------------------------------------------------

def build_mcu_io(lib, total):
    s = Sheet("mcu_io.kicad_sch", "DRONE FC — STM32H743 Buses, UARTs & Motor Timers", 4, total,
              comment="Units U5C & U5D: SPI1/2/3, I2C1/2, FDCAN1, SDMMC1, UART1-7, M1-M8")
    reg(s, lib, ["DroneLib:MCU_BUS", "DroneLib:MCU_IO"])

    s.section("1. STM32H743VIT6 — UNIT C (SPI, I2C, CAN & SDMMC BUSES)", 18, 22, 198, 232)
    u5c = s.add_sym("DroneLib:MCU_BUS", "U5C", "STM32H743VIT6", 108, 128, ref_off=(0, -45), val_off=(0, -42))
    c_left = [
        ("21", "SPI1_SCK"), ("22", "SPI1_MISO"), ("23", "SPI1_MOSI"), ("24", "IMU1_CS"), ("25", "IMU1_INT"),
        ("26", "SPI2_SCK"), ("27", "SPI2_MISO"), ("28", "SPI2_MOSI"), ("29", "OSD_CS"),
        ("30", "SPI3_SCK"), ("31", "SPI3_MISO"), ("32", "SPI3_MOSI"), ("33", "IMU2_CS"), ("34", "IMU2_INT"), ("35", "FLASH_CS"),
    ]
    c_right = [
        ("13", "I2C1_SCL"), ("14", "I2C1_SDA"), ("15", "I2C2_SCL"), ("16", "I2C2_SDA"),
        ("9", "CAN1_RX"), ("10", "CAN1_TX"),
        ("48", "SD_CLK"), ("49", "SD_CMD"), ("50", "SD_D0"), ("51", "SD_D1"), ("52", "SD_D2"), ("53", "SD_D3"),
    ]
    for pn, net in c_left:
        px, py = u5c[pn]
        s.wire(px, py, px - 16, py)
        s.glabel(net, px - 16, py, 180, "bidirectional")
    for pn, net in c_right:
        px, py = u5c[pn]
        s.wire(px, py, px + 16, py)
        s.glabel(net, px + 16, py, 0, "bidirectional")

    s.section("2. STM32H743VIT6 — UNIT D (UART1-7 & MOTOR/SERVO TIMERS)", 218, 22, 400, 198)
    u5d = s.add_sym("DroneLib:MCU_IO", "U5D", "STM32H743VIT6", 308, 114, ref_off=(0, -38), val_off=(0, -35))
    d_left = [
        ("36", "UART1_TX"), ("37", "UART1_RX"), ("38", "UART2_TX"), ("39", "UART2_RX"),
        ("40", "UART3_TX"), ("41", "UART3_RX"), ("42", "UART4_RX"), ("43", "UART4_TX"),
        ("44", "UART6_TX"), ("45", "UART6_RX"), ("46", "UART7_TX"), ("47", "UART7_RX"),
    ]
    d_right = [
        ("54", "M1"), ("55", "M2"), ("56", "M3"), ("57", "M4"),
        ("58", "M5"), ("59", "M6"), ("60", "M7"), ("61", "M8"),
    ]
    for pn, net in d_left:
        px, py = u5d[pn]
        s.wire(px, py, px - 16, py)
        s.glabel(net, px - 16, py, 180, "bidirectional")
    for pn, net in d_right:
        px, py = u5d[pn]
        s.wire(px, py, px + 16, py)
        s.glabel(net, px + 16, py, 0, "output")

    s.section("PERIPHERAL ALLOCATION SUMMARY", 218, 206, 400, 248)
    s.text(
        "• SPI1 → IMU1 (ICM-42688-P)      • SPI2 → Analog OSD (AT7456E)\n"
        "• SPI3 → IMU2 + Optional NOR     • SDMMC1 → microSD Blackbox\n"
        "• I2C1 → External GPS Compass    • I2C2 → BMP388 + BMM150 (DNP)\n"
        "• UART1 → DJI O3/O4 HD VTX       • UART2 → GPS   • UART3 → Telem\n"
        "• UART4 → 4-in-1 ESC Telemetry   • UART6 → RC RX • UART7 → Spare",
        224, 218, size=1.18, color=(40, 48, 65, 1)
    )
    return s


# ---------------------------------------------------------------------------
# Sheet 5: Sensors (Dual ICM-42688-P, BMP388, Optional DNP BMM150)
# ---------------------------------------------------------------------------

def build_sensors(lib, total):
    s = Sheet("sensors.kicad_sch", "DRONE FC — Dual IMUs, Barometer & Optional Magnetometer", 5, total,
              comment="Isolated +3V3_SNS | 2x ICM-42688-P (SPI1/SPI3) + BMP388 + BMM150 [DNP]")
    reg(s, lib, ["DroneLib:ICM42688P", "DroneLib:BMP388", "DroneLib:BMM150", "DroneLib:C", "DroneLib:R",
                 "power:+3V3_SNS", "power:GND"])

    # IMU 1
    s.section("1. PRIMARY IMU — ICM-42688-P (SPI1)", 18, 22, 198, 134)
    u7 = s.add_sym("DroneLib:ICM42688P", "U7", "ICM-42688-P", 104, 80, ref_off=(0, -21), val_off=(0, -18),
                   mpn="ICM-42688-P", supplier="LionCircuits / Robu.in")
    for pn in ["6", "7"]:
        s.pwr("+3V3_SNS", u7[pn][0], u7[pn][1] - 8)
        s.wire(u7[pn][0], u7[pn][1], u7[pn][0], u7[pn][1] - 8)
    s.wire(u7["8"][0], u7["8"][1], u7["8"][0], u7["8"][1] + 8)
    s.pwr("GND", u7["8"][0], u7["8"][1] + 8)
    for pn, net, side in [("1", "SPI1_SCK", "L"), ("2", "SPI1_MOSI", "L"), ("3", "IMU1_CS", "L"),
                          ("4", "SPI1_MISO", "R"), ("5", "IMU1_INT", "R")]:
        px, py = u7[pn]
        s.wire(px, py, px - 18 if side == "L" else px + 18, py)
        s.glabel(net, px - 18 if side == "L" else px + 18, py, 180 if side == "L" else 0, "input" if side == "L" else "output")
    for cx, cref, val in [(164, "C36", "100nF"), (182, "C37", "1uF")]:
        cc = s.add_sym("DroneLib:C", cref, val, cx, 80, ref_off=(4, -2), val_off=(4, 2))
        s.pwr("+3V3_SNS", cx, 66)
        s.wire(cx, 66, cc["1"][0], cc["1"][1])
        s.wire(cc["2"][0], cc["2"][1], cx, 94)
        s.pwr("GND", cx, 94)

    # IMU 2
    s.section("2. REDUNDANT IMU — ICM-42688-P (SPI3)", 216, 22, 400, 134)
    u8 = s.add_sym("DroneLib:ICM42688P", "U8", "ICM-42688-P", 304, 80, ref_off=(0, -21), val_off=(0, -18),
                   mpn="ICM-42688-P", supplier="LionCircuits / Robu.in")
    for pn in ["6", "7"]:
        s.pwr("+3V3_SNS", u8[pn][0], u8[pn][1] - 8)
        s.wire(u8[pn][0], u8[pn][1], u8[pn][0], u8[pn][1] - 8)
    s.wire(u8["8"][0], u8["8"][1], u8["8"][0], u8["8"][1] + 8)
    s.pwr("GND", u8["8"][0], u8["8"][1] + 8)
    for pn, net, side in [("1", "SPI3_SCK", "L"), ("2", "SPI3_MOSI", "L"), ("3", "IMU2_CS", "L"),
                          ("4", "SPI3_MISO", "R"), ("5", "IMU2_INT", "R")]:
        px, py = u8[pn]
        s.wire(px, py, px - 18 if side == "L" else px + 18, py)
        s.glabel(net, px - 18 if side == "L" else px + 18, py, 180 if side == "L" else 0, "input" if side == "L" else "output")
    for cx, cref, val in [(364, "C38", "100nF"), (382, "C39", "1uF")]:
        cc = s.add_sym("DroneLib:C", cref, val, cx, 80, ref_off=(4, -2), val_off=(4, 2))
        s.pwr("+3V3_SNS", cx, 66)
        s.wire(cx, 66, cc["1"][0], cc["1"][1])
        s.wire(cc["2"][0], cc["2"][1], cx, 94)
        s.pwr("GND", cx, 94)

    # Barometer BMP388
    s.section("3. BAROMETER — BMP388 (I2C2, ADDR 0x76)", 18, 150, 198, 254)
    u9 = s.add_sym("DroneLib:BMP388", "U9", "BMP388", 104, 204, ref_off=(0, -21), val_off=(0, -18),
                   mpn="BMP388", supplier="Robu.in / DigiKey")
    for pn in ["5", "6"]:
        s.pwr("+3V3_SNS", u9[pn][0], u9[pn][1] - 8)
        s.wire(u9[pn][0], u9[pn][1], u9[pn][0], u9[pn][1] - 8)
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
    c40 = s.add_sym("DroneLib:C", "C40", "100nF", 164, 204, ref_off=(4, -2), val_off=(4, 2))
    s.pwr("+3V3_SNS", 164, 190)
    s.wire(164, 190, c40["1"][0], c40["1"][1])
    s.wire(c40["2"][0], c40["2"][1], 164, 218)
    s.pwr("GND", 164, 218)

    # Magnetometer BMM150 [DNP / Optional]
    s.section("4. ONBOARD MAGNETOMETER — BMM150 [DNP / OPTIONAL] (I2C2, 0x10)", 216, 150, 400, 254, color=(150, 75, 10, 1))
    u10 = s.add_sym("DroneLib:BMM150", "U10", "BMM150 [DNP]", 296, 204, ref_off=(0, -21), val_off=(0, -18),
                    mpn="BMM150", supplier="Robu.in / Mouser", dnp=True)
    for pn in ["6", "7"]:
        s.pwr("+3V3_SNS", u10[pn][0], u10[pn][1] - 8)
        s.wire(u10[pn][0], u10[pn][1], u10[pn][0], u10[pn][1] - 8)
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

    # I2C2 pull-ups
    r24 = s.add_sym("DroneLib:R", "R24", "4.7k", 348, 200, ref_off=(4, -2), val_off=(4.5, 2))
    s.pwr("+3V3_SNS", 348, 186)
    s.wire(348, 186, r24["1"][0], r24["1"][1])
    s.wire(r24["2"][0], r24["2"][1], 348, 212)
    s.glabel("I2C2_SCL", 348, 212, 0, "bidirectional")

    r25 = s.add_sym("DroneLib:R", "R25", "4.7k", 374, 200, ref_off=(4, -2), val_off=(4.5, 2))
    s.pwr("+3V3_SNS", 374, 186)
    s.wire(374, 186, r25["1"][0], r25["1"][1])
    s.wire(r25["2"][0], r25["2"][1], 374, 212)
    s.glabel("I2C2_SDA", 374, 212, 0, "bidirectional")

    s.text("Leave U10 DNP on 4-in-1 ESC stacks; use external GPS+Mag on I2C1 (Sheet 8).",
           222, 240, size=1.08, bold=True, color=(150, 75, 10, 1))
    return s


# ---------------------------------------------------------------------------
# Sheet 6: Motor / ESC Interface
# ---------------------------------------------------------------------------

def build_motor_esc(lib, total):
    s = Sheet("motor_esc.kicad_sch", "DRONE FC — 4-in-1 ESC Interface & M5-M8 Expansion", 6, total,
              comment="Named JST-SH 8-pin 4-in-1 ESC (M1-M4, TLM, CURR) + M5-M8 Aux Motors/Servos")
    reg(s, lib, ["DroneLib:J_ESC8", "DroneLib:J_AUX6", "DroneLib:R", "power:+VBAT", "power:+5V", "power:GND"])

    s.section("1. 4-IN-1 ESC CONNECTOR (JST-SH 1.0 mm, 8-PIN)", 22, 28, 208, 198)
    j5 = s.add_sym("DroneLib:J_ESC8", "J5", "4IN1_ESC_8P", 158, 114, ref_off=(0, -23), val_off=(0, -20),
                   mpn="SM08B-SRSS-TB", supplier="Robu.in / DigiKey")
    s.wire(j5["1"][0], j5["1"][1], 122, j5["1"][1])
    s.pwr("+VBAT", 122, j5["1"][1] - 6)
    s.wire(122, j5["1"][1], 122, j5["1"][1] - 6)
    s.wire(j5["2"][0], j5["2"][1], 122, j5["2"][1])
    s.pwr("GND", 122, j5["2"][1] + 6)
    s.wire(122, j5["2"][1], 122, j5["2"][1] + 6)
    s.wire(j5["3"][0], j5["3"][1], 102, j5["3"][1])
    s.glabel("ESC_CURR", 102, j5["3"][1], 180, "output")

    for idx, pnum in enumerate(["4", "5", "6", "7"], start=1):
        py = j5[pnum][1]
        rr = s.add_sym("DroneLib:R", f"R{25+idx}", "33R", 98, py, rot=90, ref_off=(0, -2.5), val_off=(8.5, -2.5))
        s.wire(rr["2"][0], py, j5[pnum][0], py)
        s.wire(rr["1"][0], py, 64, py)
        s.glabel(f"M{idx}", 64, py, 180, "input")

    s.wire(j5["8"][0], j5["8"][1], 102, j5["8"][1])
    s.glabel("UART4_RX", 102, j5["8"][1], 180, "output")

    s.section("2. M5-M8 AUXILIARY MOTORS / SERVOS (HEX / OCTO / FIXED-WING)", 226, 28, 400, 198)
    j6 = s.add_sym("DroneLib:J_AUX6", "J6", "AUX_M5_M8", 352, 114, ref_off=(0, -19), val_off=(0, -16))
    s.wire(j6["1"][0], j6["1"][1], 316, j6["1"][1])
    s.pwr("+5V", 316, j6["1"][1] - 6)
    s.wire(316, j6["1"][1], 316, j6["1"][1] - 6)
    s.wire(j6["2"][0], j6["2"][1], 316, j6["2"][1])
    s.pwr("GND", 316, j6["2"][1] + 6)
    s.wire(316, j6["2"][1], 316, j6["2"][1] + 6)
    for idx, pnum in enumerate(["3", "4", "5", "6"], start=5):
        py = j6[pnum][1]
        rr = s.add_sym("DroneLib:R", f"R{25+idx}", "33R", 292, py, rot=90, ref_off=(0, -2.5), val_off=(8.5, -2.5))
        s.wire(rr["2"][0], py, j6[pnum][0], py)
        s.wire(rr["1"][0], py, 258, py)
        s.glabel(f"M{idx}", 258, py, 180, "input")

    s.section("ESC PROTOCOLS & PROTECTION NOTES", 22, 212, 300, 256)
    s.text("• Supported Protocols: DShot300 / DShot600 / DShot1200 (Bidirectional RPM filter), OneShot125, Multishot, 50Hz PWM Servo.\n"
           "• 33 Ω series damping resistors limit ringing, EMI, and protect STM32H743 timer GPIOs from ESC ground-bounce transients.\n"
           "• Timer mapping: M1=PB0 (TIM3_CH3), M2=PB1 (TIM3_CH4), M3=PA0 (TIM5_CH1), M4=PA1 (TIM5_CH2), M5-M8=PA2/PA3/PD12/PD13.",
           28, 224, size=1.18, color=(40, 48, 65, 1))
    return s


# ---------------------------------------------------------------------------
# Sheet 7: Video Subsystem (Dual-Cam Mux + AT7456E + VTX PIT Switch + DJI O3/O4)
# ---------------------------------------------------------------------------

def build_video_osd(lib, total):
    s = Sheet("video_osd.kicad_sch", "DRONE FC — Dual-Cam Analog OSD, VTX PIT Switch & DJI O3/O4", 7, total,
              comment="TS5A3159 Dual-Cam Mux (PE11) + AT7456E OSD (SPI2) + AO3401A PIT Switch (PE10) + DJI 6p")
    reg(s, lib, [
        "DroneLib:AT7456E", "DroneLib:SPDT_MUX", "DroneLib:PMOS", "DroneLib:NMOS",
        "DroneLib:Crystal", "DroneLib:C", "DroneLib:R",
        "DroneLib:J_CAM", "DroneLib:J_VTXA", "DroneLib:J_SEL3", "DroneLib:J_DJI6",
        "power:+9V", "power:+9V_VTX", "power:+5V", "power:CAM_PWR", "power:GND", "power:PWR_FLAG"
    ])

    # 1. Dual-Camera Inputs & SPDT Analog Video Switch
    s.section("1. DUAL-CAMERA ANALOG SWITCH (CAM_SW = PE11)", 15, 18, 200, 128)
    j7 = s.add_sym("DroneLib:J_CAM", "J7", "CAM1_IN", 38, 52, ref_off=(0, -11), val_off=(0, 11))
    s.pwr("CAM_PWR", j7["1"][0] + 10, j7["1"][1] - 6)
    s.wire(j7["1"][0], j7["1"][1], j7["1"][0] + 10, j7["1"][1])
    s.wire(j7["1"][0] + 10, j7["1"][1], j7["1"][0] + 10, j7["1"][1] - 6)
    s.wire(j7["2"][0], j7["2"][1], j7["2"][0] + 8, j7["2"][1])
    s.pwr("GND", j7["2"][0] + 8, j7["2"][1] + 6)
    s.wire(j7["2"][0] + 8, j7["2"][1], j7["2"][0] + 8, j7["2"][1] + 6)
    s.wire(j7["3"][0], j7["3"][1], 74, j7["3"][1])

    j20 = s.add_sym("DroneLib:J_CAM", "J20", "CAM2_IN", 38, 92, ref_off=(0, -11), val_off=(0, 11))
    s.pwr("CAM_PWR", j20["1"][0] + 10, j20["1"][1] - 6)
    s.wire(j20["1"][0], j20["1"][1], j20["1"][0] + 10, j20["1"][1])
    s.wire(j20["1"][0] + 10, j20["1"][1], j20["1"][0] + 10, j20["1"][1] - 6)
    s.wire(j20["2"][0], j20["2"][1], j20["2"][0] + 8, j20["2"][1])
    s.pwr("GND", j20["2"][0] + 8, j20["2"][1] + 6)
    s.wire(j20["2"][0] + 8, j20["2"][1], j20["2"][0] + 8, j20["2"][1] + 6)
    s.wire(j20["3"][0], j20["3"][1], 74, j20["3"][1])

    u14 = s.add_sym("DroneLib:SPDT_MUX", "U14", "TS5A3159", 128, 74, ref_off=(0, -14), val_off=(8, -11),
                    mpn="TS5A3159DBVR", supplier="Element14 / DigiKey")
    s.wire(74, j7["3"][1], 74, u14["1"][1])
    s.wire(74, u14["1"][1], u14["1"][0], u14["1"][1])
    s.wire(74, j20["3"][1], 74, u14["3"][1])
    s.wire(74, u14["3"][1], u14["3"][0], u14["3"][1])
    s.pwr("+5V", u14["5"][0], u14["5"][1] - 6)
    s.wire(u14["5"][0], u14["5"][1], u14["5"][0], u14["5"][1] - 6)
    s.wire(u14["2"][0], u14["2"][1], u14["2"][0], u14["2"][1] + 8)
    s.pwr("GND", u14["2"][0], u14["2"][1] + 8)
    s.wire(u14["6"][0], u14["6"][1], u14["6"][0], u14["6"][1] + 8)
    s.glabel("CAM_SW", u14["6"][0], u14["6"][1] + 8, 270, "input")
    s.wire(u14["4"][0], u14["4"][1], 172, u14["4"][1])
    s.glabel("CAM_VIN", 172, u14["4"][1], 0, "output")

    # 2. Analog OSD (AT7456E)
    s.section("2. ANALOG OSD — AT7456E (SPI2, 27 MHz)", 15, 138, 232, 282)
    u11 = s.add_sym("DroneLib:AT7456E", "U11", "AT7456E", 118, 208, ref_off=(0, -30), val_off=(0, -27),
                    mpn="AT7456E", supplier="DigiKey / Mouser / Element14")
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

    y2 = s.add_sym("DroneLib:Crystal", "Y2", "27MHz", 68, 236, ref_off=(0, -4), val_off=(0, 4))
    s.wire(u11["5"][0], u11["5"][1], 88, u11["5"][1])
    s.wire(88, u11["5"][1], 88, y2["2"][1])
    s.wire(88, y2["2"][1], y2["2"][0], y2["2"][1])
    s.wire(u11["6"][0], u11["6"][1], 94, u11["6"][1])
    s.wire(94, u11["6"][1], 94, 248)
    s.wire(94, 248, 52, 248)
    s.wire(52, 248, 52, y2["1"][1])
    s.wire(52, y2["1"][1], y2["1"][0], y2["1"][1])

    c48 = s.add_sym("DroneLib:C", "C48", "100nF", 158, u11["7"][1], rot=90, ref_off=(0, -3.5), val_off=(0, 3.5))
    s.wire(u11["7"][0], u11["7"][1], c48["1"][0], c48["1"][1])
    s.wire(c48["2"][0], c48["2"][1], 192, u11["7"][1])
    s.glabel("CAM_VIN", 192, u11["7"][1], 0, "input")
    r34 = s.add_sym("DroneLib:R", "R34", "75R", 176, u11["7"][1] + 12, ref_off=(4, -2), val_off=(4, 2))
    s.wire(176, u11["7"][1], r34["1"][0], r34["1"][1])
    s.junction(176, u11["7"][1])
    s.wire(r34["2"][0], r34["2"][1], 176, u11["7"][1] + 20)
    s.pwr("GND", 176, u11["7"][1] + 20)

    r35 = s.add_sym("DroneLib:R", "R35", "75R", 158, u11["8"][1], rot=90, ref_off=(0, -3.5), val_off=(0, 3.5))
    s.wire(u11["8"][0], u11["8"][1], r35["1"][0], r35["1"][1])
    s.wire(r35["2"][0], r35["2"][1], 192, u11["8"][1])
    s.glabel("VTX_VOUT", 192, u11["8"][1], 0, "output")

    c49 = s.add_sym("DroneLib:C", "C49", "220uF", 152, 236, ref_off=(4, -2), val_off=(5.5, 2))
    s.wire(u11["9"][0], u11["9"][1], 152, u11["9"][1])
    s.wire(152, u11["9"][1], c49["1"][0], c49["1"][1])
    s.wire(c49["2"][0], c49["2"][1], 152, 248)
    s.pwr("GND", 152, 248)

    # 3. GPIO-Controlled VTX PIT Switch (+9V -> +9V_VTX)
    s.section("3. GPIO VTX PIT SWITCH (+9V -> +9V_VTX, VTX_PWR_EN = PE10)", 216, 18, 400, 128)
    s.glabel("VTX_PWR_EN", 238, 86, 180, "input")
    r40 = s.add_sym("DroneLib:R", "R40", "1k", 254, 86, rot=90, ref_off=(0, -3.5), val_off=(0, 3.5))
    s.wire(238, 86, r40["1"][0], r40["1"][1])
    q2 = s.add_sym("DroneLib:NMOS", "Q2", "2N7002", 274, 86, ref_off=(6, -4), val_off=(7, 4),
                   mpn="2N7002", supplier="LionCircuits")
    s.wire(r40["2"][0], r40["2"][1], q2["1"][0], q2["1"][1])
    s.wire(q2["2"][0], q2["2"][1], q2["2"][0], 102)
    s.pwr("GND", q2["2"][0], 102)
    r41 = s.add_sym("DroneLib:R", "R41", "100k", 264, 96, ref_off=(-5, -2), val_off=(-5, 2))
    s.wire(264, q2["1"][1], r41["1"][0], r41["1"][1])
    s.junction(264, q2["1"][1])
    s.wire(r41["2"][0], r41["2"][1], 264, 104)
    s.pwr("GND", 264, 104)

    q3 = s.add_sym("DroneLib:PMOS", "Q3", "AO3401A", 322, 56, rot=90, ref_off=(0, -8), val_off=(0, 8),
                   mpn="AO3401A", supplier="LionCircuits / Robu.in")
    s.pwr("+9V", q3["2"][0] - 12, q3["2"][1])
    s.wire(q3["2"][0] - 12, q3["2"][1], q3["2"][0], q3["2"][1])
    s.wire(q3["3"][0], q3["3"][1], 362, q3["3"][1])
    s.pwr("+9V_VTX", 362, q3["3"][1] - 8)
    s.wire(362, q3["3"][1], 362, q3["3"][1] - 8)
    s.pwr_flag(350, q3["3"][1])
    s.junction(350, q3["3"][1])

    # Pull-up R42 between +9V and P-MOS gate, pulled low by Q2 drain
    r42 = s.add_sym("DroneLib:R", "R42", "10k", 296, 56, rot=90, ref_off=(0, -3.5), val_off=(0, 3.5))
    s.wire(q3["2"][0] - 12, q3["2"][1], r42["1"][0], r42["1"][1])
    s.wire(r42["2"][0], r42["2"][1], q3["1"][0], q3["1"][1])
    s.wire(q2["3"][0], q2["3"][1], q2["3"][0], 72)
    s.wire(q2["3"][0], 72, q3["1"][0], 72)
    s.wire(q3["1"][0], 72, q3["1"][0], q3["1"][1])
    s.text("PE10 HIGH → VTX ON (+9V_VTX)   |   PE10 LOW → VTX OFF (prevents ground overheating)",
           226, 114, size=1.08, bold=True, color=(35, 65, 115, 1))

    # 4. Digital HD VTX (DJI O3/O4 6-pin JST-GH) & Analog VTX + Jumper
    s.section("4. DJI O3/O4 HD VTX (JST-GH 6P) & ANALOG VTX PADS", 242, 138, 400, 248)
    j10 = s.add_sym("DroneLib:J_DJI6", "J10", "DJI_O3_HD_VTX", 342, 174, ref_off=(0, -19), val_off=(0, -16),
                    mpn="SM06B-GHS-TB", supplier="Robu.in / Element14")
    s.pwr("+9V_VTX", j10["1"][0] - 12, j10["1"][1] - 6)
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

    j8 = s.add_sym("DroneLib:J_VTXA", "J8", "ANALOG_VTX", 288, 224, ref_off=(0, -13), val_off=(0, -10))
    s.pwr("CAM_PWR", j8["1"][0] - 10, j8["1"][1] - 4)
    s.wire(j8["1"][0] - 10, j8["1"][1] - 4, j8["1"][0] - 10, j8["1"][1])
    s.wire(j8["1"][0] - 10, j8["1"][1], j8["1"][0], j8["1"][1])
    s.wire(j8["2"][0], j8["2"][1], j8["2"][0] - 8, j8["2"][1])
    s.pwr("GND", j8["2"][0] - 8, j8["2"][1] + 6)
    s.wire(j8["2"][0] - 8, j8["2"][1], j8["2"][0] - 8, j8["2"][1] + 6)
    s.wire(j8["3"][0], j8["3"][1], j8["3"][0] - 16, j8["3"][1])
    s.glabel("VTX_VOUT", j8["3"][0] - 16, j8["3"][1], 180, "input")
    s.wire(j8["4"][0], j8["4"][1], j8["4"][0] - 16, j8["4"][1])
    s.glabel("UART7_TX", j8["4"][0] - 16, j8["4"][1], 180, "input")

    j9 = s.add_sym("DroneLib:J_SEL3", "J9", "CAM_PWR_SEL", 364, 224, ref_off=(0, -11), val_off=(0, -8))
    s.pwr("+5V", j9["1"][0] - 10, j9["1"][1] - 4)
    s.wire(j9["1"][0] - 10, j9["1"][1] - 4, j9["1"][0] - 10, j9["1"][1])
    s.wire(j9["1"][0] - 10, j9["1"][1], j9["1"][0], j9["1"][1])
    s.pwr("CAM_PWR", j9["2"][0] - 12.7, j9["2"][1])
    s.wire(j9["2"][0] - 12.7, j9["2"][1], j9["2"][0], j9["2"][1])
    s.pwr_flag(j9["2"][0] - 7.62, j9["2"][1])
    s.junction(j9["2"][0] - 7.62, j9["2"][1])
    s.pwr("+9V_VTX", j9["3"][0] - 10, j9["3"][1] + 4)
    s.wire(j9["3"][0] - 10, j9["3"][1] + 4, j9["3"][0] - 10, j9["3"][1])
    s.wire(j9["3"][0] - 10, j9["3"][1], j9["3"][0], j9["3"][1])

    return s


# ---------------------------------------------------------------------------
# Sheet 8: External Ports, DroneCAN, Blackbox & WS2812B LED
# ---------------------------------------------------------------------------

def build_ports_comm(lib, total):
    s = Sheet("ports_comm.kicad_sch", "DRONE FC — External Ports, DroneCAN, Blackbox & LED", 8, total,
              comment="Named Connectors: GPS+Mag, RC RX, Telem, Spare UART7, I2C1, DroneCAN, microSD, W25Q128")
    reg(s, lib, [
        "DroneLib:J_GPS6", "DroneLib:J_RC4", "DroneLib:J_UART4", "DroneLib:J_I2C4",
        "DroneLib:J_CAN4", "DroneLib:J_LED3", "DroneLib:TJA1051", "DroneLib:MicroSD",
        "DroneLib:W25Q128", "DroneLib:R", "power:+5V", "power:+3V3", "power:GND"
    ])

    # GPS+Compass
    s.section("1. GPS + EXTERNAL COMPASS (JST-GH 6P)", 18, 22, 134, 108)
    j11 = s.add_sym("DroneLib:J_GPS6", "J11", "GPS_MAG_6P", 88, 68, ref_off=(0, -18), val_off=(0, -15),
                    mpn="SM06B-GHS-TB", supplier="Robu.in / Element14")
    s.pwr("+5V", j11["1"][0] - 12, j11["1"][1] - 4)
    s.wire(j11["1"][0] - 12, j11["1"][1] - 4, j11["1"][0] - 12, j11["1"][1])
    s.wire(j11["1"][0] - 12, j11["1"][1], j11["1"][0], j11["1"][1])
    for pn, net, sh in [("2", "UART2_TX", "input"), ("3", "UART2_RX", "output"),
                        ("4", "I2C1_SCL", "bidirectional"), ("5", "I2C1_SDA", "bidirectional")]:
        px, py = j11[pn]
        s.wire(px, py, px - 22, py)
        s.glabel(net, px - 22, py, 180, sh)
    s.wire(j11["6"][0], j11["6"][1], j11["6"][0] - 10, j11["6"][1])
    s.pwr("GND", j11["6"][0] - 10, j11["6"][1] + 6)
    s.wire(j11["6"][0] - 10, j11["6"][1], j11["6"][0] - 10, j11["6"][1] + 6)

    # RC RX
    s.section("2. RC RECEIVER (ELRS / CRSF / SBUS)", 18, 118, 134, 180)
    j12 = s.add_sym("DroneLib:J_RC4", "J12", "RC_RX_ELRS", 88, 152, ref_off=(0, -13), val_off=(0, -10))
    s.pwr("+5V", j12["1"][0] - 12, j12["1"][1] - 4)
    s.wire(j12["1"][0] - 12, j12["1"][1] - 4, j12["1"][0] - 12, j12["1"][1])
    s.wire(j12["1"][0] - 12, j12["1"][1], j12["1"][0], j12["1"][1])
    s.wire(j12["2"][0], j12["2"][1], j12["2"][0] - 10, j12["2"][1])
    s.pwr("GND", j12["2"][0] - 10, j12["2"][1] + 6)
    s.wire(j12["2"][0] - 10, j12["2"][1], j12["2"][0] - 10, j12["2"][1] + 6)
    s.wire(j12["3"][0], j12["3"][1], j12["3"][0] - 22, j12["3"][1])
    s.glabel("UART6_TX", j12["3"][0] - 22, j12["3"][1], 180, "input")
    s.wire(j12["4"][0], j12["4"][1], j12["4"][0] - 22, j12["4"][1])
    s.glabel("UART6_RX", j12["4"][0] - 22, j12["4"][1], 180, "output")

    # Telemetry & I2C1 Expansion
    s.section("3. TELEMETRY (UART3) & I2C1 EXPANSION", 18, 190, 134, 282)
    j13 = s.add_sym("DroneLib:J_UART4", "J13", "TELEM_UART3", 68, 220, ref_off=(0, -13), val_off=(0, -10))
    s.pwr("+5V", j13["1"][0] - 10, j13["1"][1] - 4)
    s.wire(j13["1"][0] - 10, j13["1"][1] - 4, j13["1"][0] - 10, j13["1"][1])
    s.wire(j13["1"][0] - 10, j13["1"][1], j13["1"][0], j13["1"][1])
    s.wire(j13["2"][0], j13["2"][1], j13["2"][0] - 18, j13["2"][1])
    s.glabel("UART3_TX", j13["2"][0] - 18, j13["2"][1], 180, "input")
    s.wire(j13["3"][0], j13["3"][1], j13["3"][0] - 18, j13["3"][1])
    s.glabel("UART3_RX", j13["3"][0] - 18, j13["3"][1], 180, "output")
    s.wire(j13["4"][0], j13["4"][1], j13["4"][0] - 10, j13["4"][1])
    s.pwr("GND", j13["4"][0] - 10, j13["4"][1] + 5)
    s.wire(j13["4"][0] - 10, j13["4"][1], j13["4"][0] - 10, j13["4"][1] + 5)

    j15 = s.add_sym("DroneLib:J_I2C4", "J15", "I2C1_EXP", 68, 258, ref_off=(0, -13), val_off=(0, -10))
    s.pwr("+3V3", j15["1"][0] - 10, j15["1"][1] - 4)
    s.wire(j15["1"][0] - 10, j15["1"][1] - 4, j15["1"][0] - 10, j15["1"][1])
    s.wire(j15["1"][0] - 10, j15["1"][1], j15["1"][0], j15["1"][1])
    s.wire(j15["2"][0], j15["2"][1], j15["2"][0] - 18, j15["2"][1])
    s.glabel("I2C1_SCL", j15["2"][0] - 18, j15["2"][1], 180, "bidirectional")
    s.wire(j15["3"][0], j15["3"][1], j15["3"][0] - 18, j15["3"][1])
    s.glabel("I2C1_SDA", j15["3"][0] - 18, j15["3"][1], 180, "bidirectional")
    s.wire(j15["4"][0], j15["4"][1], j15["4"][0] - 10, j15["4"][1])
    s.pwr("GND", j15["4"][0] - 10, j15["4"][1] + 5)
    s.wire(j15["4"][0] - 10, j15["4"][1], j15["4"][0] - 10, j15["4"][1] + 5)

    r36 = s.add_sym("DroneLib:R", "R36", "4.7k", 102, 252, ref_off=(4, -2), val_off=(4, 2))
    s.pwr("+3V3", 102, 238)
    s.wire(102, 238, r36["1"][0], r36["1"][1])
    s.wire(r36["2"][0], r36["2"][1], 102, 262)
    s.glabel("I2C1_SCL", 102, 262, 0, "bidirectional")
    r37 = s.add_sym("DroneLib:R", "R37", "4.7k", 118, 252, ref_off=(4, -2), val_off=(4, 2))
    s.pwr("+3V3", 118, 238)
    s.wire(118, 238, r37["1"][0], r37["1"][1])
    s.wire(r37["2"][0], r37["2"][1], 118, 262)
    s.glabel("I2C1_SDA", 118, 262, 0, "bidirectional")

    # DroneCAN
    s.section("4. DroneCAN — TJA1051T/3/1J (Robu.in)", 148, 22, 400, 122)
    u12 = s.add_sym("DroneLib:TJA1051", "U12", "TJA1051T/3/1J", 218, 74, ref_off=(0, -19), val_off=(0, -16),
                    mpn="TJA1051T/3/1J", supplier="Robu.in / Element14")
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

    j16 = s.add_sym("DroneLib:J_CAN4", "J16", "DRONECAN_4P", 358, 74, ref_off=(0, -13), val_off=(0, -10))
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

    r38 = s.add_sym("DroneLib:R", "R38", "120R", 290, 74, ref_off=(-5.5, -2), val_off=(-5.5, 2))
    s.wire(290, u12["7"][1], r38["1"][0], r38["1"][1])
    s.junction(290, u12["7"][1])
    s.wire(r38["2"][0], r38["2"][1], 290, u12["6"][1])
    s.junction(290, u12["6"][1])

    # Blackbox
    s.section("5. BLACKBOX LOGGING — microSD (SDMMC1) & W25Q128 [DNP]", 148, 132, 400, 224)
    j18 = s.add_sym("DroneLib:MicroSD", "J18", "MicroSD_SDMMC1", 218, 180, ref_off=(0, -23), val_off=(0, -20),
                    mpn="DM3AT-SF-PEJM5", supplier="Robu.in / Element14")
    s.pwr("+3V3", j18["4"][0], j18["4"][1] - 6)
    s.wire(j18["4"][0], j18["4"][1], j18["4"][0], j18["4"][1] - 6)
    for gp in ["6", "9"]:
        s.wire(j18[gp][0], j18[gp][1], j18[gp][0], j18[gp][1] + 6)
        s.pwr("GND", j18[gp][0], j18[gp][1] + 6)
    for pn, net in [("1", "SD_D2"), ("2", "SD_D3"), ("3", "SD_CMD"),
                    ("5", "SD_CLK"), ("7", "SD_D0"), ("8", "SD_D1")]:
        px, py = j18[pn]
        s.wire(px, py, px - 18, py)
        s.glabel(net, px - 18, py, 180, "bidirectional")

    u13 = s.add_sym("DroneLib:W25Q128", "U13", "W25Q128 [DNP]", 328, 180, ref_off=(0, -20), val_off=(0, -17),
                    mpn="W25Q128JVSIQ", supplier="Robu.in / DigiKey", dnp=True)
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

    # WS2812B LED & Spare UART7 (strictly left of A3 title block!)
    s.section("6. WS2812B LED STRIP & SPARE UART7", 148, 234, 298, 282)
    j19 = s.add_sym("DroneLib:J_LED3", "J19", "WS2812B_LED", 204, 260, ref_off=(0, -11), val_off=(0, -8))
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

    j14 = s.add_sym("DroneLib:J_UART4", "J14", "SPARE_UART7", 272, 260, ref_off=(0, -13), val_off=(0, -10))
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


# ---------------------------------------------------------------------------
# Sheet 1: Root Hierarchy & System Overview
# ---------------------------------------------------------------------------

def build_root(subsheets):
    total = 1 + len(subsheets)
    s = Sheet("DRONE_FC.kicad_sch", "DRONE FLIGHT CONTROLLER — STM32H743 (Rev 2.0 Industrial)", 1, total,
              comment="Locked Architecture | 15 Market FCs Benchmarked | 30.5x30.5mm Stack")

    s.text("DRONE FLIGHT CONTROLLER (STM32H743) — REV 2.0 INDUSTRIAL ARCHITECTURE", 18, 16, size=3.0, bold=True, color=(15, 50, 110, 1))
    s.text("30.5×30.5 mm Stack  |  2S–6S LiPo  |  Dual ICM-42688-P  |  BMP388  |  BMM150 [DNP]  |  Dual-Cam + AT7456E + VTX PIT + DJI O3/O4  |  DroneCAN  |  microSD",
           18, 23, size=1.4, color=(55, 62, 75, 1))

    # 7 hierarchical sheets in clean 4+3 grid
    coords = [
        (18, 40), (114, 40), (210, 40), (306, 40),
        (18, 108), (114, 108), (210, 108),
    ]
    descs = [
        "• 2S-6S LiPo + SMBJ30A\n• 5V/3.5A (TPS54360)\n• 9V/2A (TPS54231)\n• Dual 3V3 LDOs\n• VBAT/CURR ADC",
        "• U5A: Power/Clk/Boot\n• U5B: USB/SWD/Ctrl\n• USB-C + USBLC6 ESD\n• BOOT0/NRST + LEDs\n• 5V Active Buzzer",
        "• U5C: SPI1/2/3, I2C1/2\n  FDCAN1, SDMMC1\n• U5D: UART1/2/3/4/6/7\n  & M1-M8 Timers\n• Clean Pinout Table",
        "• 2× ICM-42688-P\n  (SPI1 & SPI3)\n• BMP388 (I2C2 0x76)\n• BMM150 [DNP] (0x10)\n• +3V3_SNS Rail",
        "• Named 8p 4-in-1 ESC\n  (VBAT/GND/CURR/M1-4)\n• M5-M8 Aux Header\n• 33 Ω DShot Damping\n• DShot300-1200/PWM",
        "• Dual-Cam Switch\n  (TS5A3159, PE11)\n• AT7456E OSD (SPI2)\n• VTX PIT Sw (PE10)\n• DJI O3/O4 6p JST-GH",
        "• GPS+Mag (JST-GH 6p)\n• ELRS/CRSF + Telem\n• DroneCAN (TJA1051)\n• microSD + W25Q128\n• WS2812B + UART7",
    ]
    names = [
        "2. Power Supply & ADC",
        "3. STM32H743 Core & USB",
        "4. STM32H743 Buses & IO",
        "5. Sensors (IMU/Baro/Mag)",
        "6. 4-in-1 ESC & Motors",
        "7. Video, OSD & PIT Switch",
        "8. Ports, CAN & Blackbox",
    ]
    for sh, nm, (x, y), desc in zip(subsheets, names, coords, descs):
        s.sheet_link(nm, sh.filename, sh.sheet_uuid, x, y, 88, 52, desc)

    # Key System Lock Box next to Sheet 8
    s.section("LOCKED DECISIONS", 306, 108, 394, 160, color=(20, 105, 55, 1))
    s.text("• Form: 30.5×30.5 mm stack\n"
           "• Batt: 2S–6S (7.4–25.2 V)\n"
           "• MCU: Single H743VIT6\n"
           "• IMUs: 2× ICM-42688-P\n"
           "• Mag: Ext. + BMM150 [DNP]\n"
           "• Video: Dual-Cam + PIT Sw",
           310, 120, size=1.18, color=(25, 55, 35, 1))

    # Bottom Summary: Sourcing & Verification
    s.section("INDUSTRIAL BENCHMARK (15 BOARDS — FULL REPORT IN SYSTEM_ARCHITECTURE_STUDY.md) & SOURCING MATRIX", 18, 178, 394, 246)
    s.text(
        "• Industrial / Enterprise Referenced:  Pixhawk 6X (Rev 8), Pixhawk 6C, CubePilot Cube Orange+, CUAV X7+ Pro, Holybro Durandal, ARKV6X\n"
        "• H743 Prosumer / Wing / Compact:      Matek H743-WING V3, Matek H743-SLIM V3/V4, Kakute H743-Wing, mRo Pixracer Pro, JHEMCU H743 HD, Flywoo Goku H743 Pro\n"
        "• FPV / Mid-Range Benchmarks:          SpeedyBee F405 V4, SpeedyBee F405 Wing, Matek F405-HDTE\n\n"
        "INDIAN SOURCING PRIORITY:\n"
        "  1. LionCircuits (Primary):  STM32H743VIT6, TPS54360DDAR, TPS54231DRG4, USBLC6-2SC6, ICM-42688-P, SMBJ30A, SS36/SS34/SS14, 2N7002, AO3401A\n"
        "  2. Robu.in (Primary):       BMP388, BMM150 [DNP], TJA1051T/3/1J, W25Q128 [DNP], microSD socket, JST-GH/JST-SH connectors, XT60, USB-C\n"
        "  3. Element14 / DigiKey / Mouser (Fallback):  AT7456E, TS5A3159, AP2112K-3.3, shielded inductors, 27 MHz crystal, 1% precision resistors",
        24, 190, size=1.22, color=(35, 42, 58, 1)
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
    with open(os.path.join(OUT_DIR, "DRONE_FC.kicad_pro"), "w") as f:
        json.dump(proj, f, indent=2)


def main():
    lib = build_library()
    total = 8
    subsheets = [
        build_power(lib, total),
        build_mcu_core(lib, total),
        build_mcu_io(lib, total),
        build_sensors(lib, total),
        build_motor_esc(lib, total),
        build_video_osd(lib, total),
        build_ports_comm(lib, total),
    ]
    root = build_root(subsheets)

    with open(os.path.join(OUT_DIR, root.filename), "w") as f:
        f.write(root.render(sheet_path="/"))
    for sh in subsheets:
        with open(os.path.join(OUT_DIR, sh.filename), "w") as f:
            f.write(sh.render(sheet_path=f"/{sh.sheet_uuid}"))

    write_project_file()
    print(f"Generated industrial 8-sheet KiCad 10 project in {OUT_DIR}")


if __name__ == "__main__":
    main()
