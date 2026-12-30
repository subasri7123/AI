#!/usr/bin/env python3
"""
DRONE_FC Rev 6.0 — Hierarchical KiCad 10 Schematic & Synchronized BOM Generator
Phase 3: STM32H743VIT6 | 2S-6S (6.0-25.2V) | LM76003 5V/3A | LM5176RHFR 9V/2A(3A pk)
         TLV62569 3.3V | 2x LP5907 IMU LDOs | Dual ICM-42688-P | BMP390 | W25Q256
         AT7456E OSD | TPS259520 + TPS2553 VTX/DJI Safe Power | MCP2562FD DroneCAN
"""

import os
import json
import csv
import uuid

OUT_DIR = "/home/antigravity/subasri7123/AI/drone_controller_board/Rev6_Phase3"
LIB_DIR = os.path.join(OUT_DIR, "06_Libraries")
os.makedirs(LIB_DIR, exist_ok=True)

def snap(v):
    return round(v / 1.27) * 1.27

def uid():
    return str(uuid.uuid4())

# ==============================================================================
# 1. PROJECT & SYMBOL LIBRARY TABLE
# ==============================================================================
pro_data = {
    "board": {"3dviewports": [], "design_settings": {"rules": {}}, "ipc2581": {}, "layer_presets": [], "viewports": []},
    "boards": [],
    "cvpcb": {"equivalence_files": []},
    "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": ["DRONE_FC_Rev6"]},
    "meta": {"filename": "DRONE_FC_Rev6.kicad_pro", "version": 3},
    "net_settings": {"classes": [{"name": "Default", "clearance": 0.2, "track_width": 0.25}]},
    "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
    "schematic": {
        "annotate_start_num": 0,
        "drawing": {"default_line_thickness": 6.0, "default_text_size": 50.0, "field_names": []},
        "legacy_lib_dir": "",
        "legacy_lib_list": [],
        "meta": {"version": 1},
        "net_format_name": "",
        "page_layout_descr_file": "",
        "plot_directory": "",
        "spice_current_sheet_as_root": False,
        "spice_external_command": "spice \"%I\"",
        "spice_model_current_sheet_as_root": True,
        "spice_save_all_currents": False,
        "spice_save_all_voltages": False,
        "subpart_first_id": 65,
        "subpart_id_separator": 0,
        "text_var_overrides": {}
    },
    "sheets": [],
    "text_variables": {}
}

with open(os.path.join(OUT_DIR, "DRONE_FC_Rev6.kicad_pro"), "w") as f:
    json.dump(pro_data, f, indent=2)

with open(os.path.join(OUT_DIR, "sym-lib-table"), "w") as f:
    f.write('(sym_lib_table\n  (version 7)\n  (lib (name "DRONE_FC_Rev6")(type "KiCad")(uri "${KIPRJMOD}/06_Libraries/DRONE_FC_Rev6.kicad_sym")(options "")(descr "DRONE_FC Rev 6.0 Project Library"))\n)\n')

# ==============================================================================
# 2. SYMBOL LIBRARY GENERATOR
# ==============================================================================
SYMBOLS = {}  # name -> dict(pins=[...], body_w, body_h, ...)

def make_pin(num, name, etype, x, y, angle, length=2.54):
    return f"""      (pin {etype} line (at {x:.2f} {y:.2f} {angle}) (length {length:.2f})
        (name "{name}" (effects (font (size 1.016 1.016))))
        (number "{num}" (effects (font (size 1.016 1.016))))
      )"""

def make_ic_symbol(name, ref_prefix, left_pins, right_pins, top_pins=None, bottom_pins=None,
                   fill_rgb="238 245 255 1.0", stroke_rgb="24 72 136 1.0", min_w=20.32):
    top_pins = top_pins or []
    bottom_pins = bottom_pins or []
    n_lr = max(len(left_pins), len(right_pins), 2)
    n_tb = max(len(top_pins), len(bottom_pins), 0)
    pitch = 2.54
    half_h = max(round(((n_lr + 1) * pitch / 2) / 1.27) * 1.27, 5.08)
    half_w = max(round((min_w / 2) / 1.27) * 1.27, round(((n_tb + 2) * pitch / 2) / 1.27) * 1.27)

    pin_strs = []
    # Left pins (pointing right: angle 0)
    y0 = half_h - pitch
    for i, (num, pname, etype) in enumerate(left_pins):
        pin_strs.append(make_pin(num, pname, etype, -half_w - 2.54, y0 - i * pitch, 0))
    # Right pins (pointing left: angle 180)
    for i, (num, pname, etype) in enumerate(right_pins):
        pin_strs.append(make_pin(num, pname, etype, half_w + 2.54, y0 - i * pitch, 180))
    # Top pins (pointing down: angle 270)
    x0 = -((len(top_pins) - 1) * pitch) / 2
    for i, (num, pname, etype) in enumerate(top_pins):
        pin_strs.append(make_pin(num, pname, etype, x0 + i * pitch, half_h + 2.54, 270))
    # Bottom pins (pointing up: angle 90)
    x1 = -((len(bottom_pins) - 1) * pitch) / 2
    for i, (num, pname, etype) in enumerate(bottom_pins):
        pin_strs.append(make_pin(num, pname, etype, x1 + i * pitch, -half_h - 2.54, 90))

    all_pins = left_pins + right_pins + top_pins + bottom_pins
    SYMBOLS[name] = {
        "pins": {str(p[0]): (p[1], p[2]) for p in all_pins},
        "half_w": half_w,
        "half_h": half_h,
        "left_pins": left_pins,
        "right_pins": right_pins,
        "top_pins": top_pins,
        "bottom_pins": bottom_pins,
    }

    return f"""  (symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
    (property "Reference" "{ref_prefix}" (at {-half_w:.2f} {half_h + 3.81:.2f} 0) (effects (font (size 1.27 1.27) bold) (justify left)))
    (property "Value" "{name}" (at {half_w:.2f} {half_h + 3.81:.2f} 0) (effects (font (size 1.27 1.27)) (justify right)))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "{name}_0_1"
      (rectangle (start {-half_w:.2f} {half_h:.2f}) (end {half_w:.2f} {-half_h:.2f})
        (stroke (width 0.254) (type default) (color {stroke_rgb}))
        (fill (type color) (color {fill_rgb}))
      )
    )
    (symbol "{name}_1_1"
{chr(10).join(pin_strs)}
    )
  )"""

def make_power_symbol(name, val, is_gnd=False):
    SYMBOLS[name] = {"is_power": True, "pins": {"1": (val, "power_in")}}
    if is_gnd:
        gfx = """      (polyline (pts (xy 0 0) (xy 0 -1.27) (xy 1.27 -1.27) (xy 0 -2.54) (xy -1.27 -1.27) (xy 0 -1.27))
        (stroke (width 0.254) (type default)) (fill (type none)))"""
        ty = -3.81
    else:
        gfx = """      (polyline (pts (xy -0.762 1.27) (xy 0 2.54) (xy 0.762 1.27))
        (stroke (width 0.254) (type default)) (fill (type none)))
      (polyline (pts (xy 0 0) (xy 0 2.54))
        (stroke (width 0.254) (type default)) (fill (type none)))"""
        ty = 3.556
    return f"""  (symbol "{name}" (power) (pin_names (offset 0)) (exclude_from_sim no) (in_bom yes) (on_board yes)
    (property "Reference" "#PWR" (at 0 -3.81 0) (effects (font (size 1.016 1.016)) hide))
    (property "Value" "{val}" (at 0 {ty:.3f} 0) (effects (font (size 1.016 1.016))))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
    (symbol "{name}_0_1"
{gfx}
    )
    (symbol "{name}_1_1"
      (pin power_in line (at 0 0 90) (length 0)
        (name "{val}" (effects (font (size 1.016 1.016))))
        (number "1" (effects (font (size 1.016 1.016))))
      )
    )
  )"""

def make_pwr_flag():
    SYMBOLS["PWR_FLAG"] = {"is_power": True, "pins": {"1": ("pwr", "power_out")}}
    return """  (symbol "PWR_FLAG" (power) (pin_names (offset 0)) (exclude_from_sim no) (in_bom no) (on_board no)
    (property "Reference" "#FLG" (at 0 2.54 0) (effects (font (size 1.016 1.016)) hide))
    (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.016 1.016))))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
    (symbol "PWR_FLAG_0_1"
      (polyline (pts (xy 0 0) (xy 0 2.54) (xy -1.016 1.778) (xy 0 1.016))
        (stroke (width 0.254) (type default)) (fill (type none)))
    )
    (symbol "PWR_FLAG_1_1"
      (pin power_out line (at 0 0 90) (length 0)
        (name "pwr" (effects (font (size 1.016 1.016))))
        (number "1" (effects (font (size 1.016 1.016))))
      )
    )
  )"""

def make_2pin(name, ref, p1, p2, kind="passive"):
    SYMBOLS[name] = {
        "pins": {"1": (p1, kind), "2": (p2, kind)},
        "half_w": 2.54, "half_h": 1.27,
        "left_pins": [("1", p1, kind)], "right_pins": [("2", p2, kind)],
        "top_pins": [], "bottom_pins": [],
    }
    if name == "R":
        gfx = """      (rectangle (start -2.54 0.889) (end 2.54 -0.889) (stroke (width 0.254) (type default)) (fill (type none)))"""
    elif name == "C":
        gfx = """      (polyline (pts (xy -0.635 -1.524) (xy -0.635 1.524)) (stroke (width 0.254) (type default)) (fill (type none)))
      (polyline (pts (xy 0.635 -1.524) (xy 0.635 1.524)) (stroke (width 0.254) (type default)) (fill (type none)))
      (polyline (pts (xy -2.54 0) (xy -0.635 0)) (stroke (width 0.2032) (type default)) (fill (type none)))
      (polyline (pts (xy 0.635 0) (xy 2.54 0)) (stroke (width 0.2032) (type default)) (fill (type none)))"""
    elif name == "L":
        gfx = """      (rectangle (start -2.54 1.016) (end 2.54 -1.016) (stroke (width 0.254) (type default)) (fill (type color) (color 245 240 225 1.0)))"""
    elif name in ("D", "TVS", "LED"):
        gfx = """      (polyline (pts (xy -1.27 1.27) (xy -1.27 -1.27) (xy 1.27 0) (xy -1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))
      (polyline (pts (xy 1.27 1.27) (xy 1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))
      (polyline (pts (xy -2.54 0) (xy 2.54 0)) (stroke (width 0.2032) (type default)) (fill (type none)))"""
    else:
        gfx = """      (rectangle (start -2.54 1.27) (end 2.54 -1.27) (stroke (width 0.254) (type default)) (fill (type none)))"""
    return f"""  (symbol "{name}" (pin_names (offset 1.016) hide) (exclude_from_sim no) (in_bom yes) (on_board yes)
    (property "Reference" "{ref}" (at 0 2.286 0) (effects (font (size 1.143 1.143) bold)))
    (property "Value" "{name}" (at 0 -2.286 0) (effects (font (size 1.143 1.143))))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
    (symbol "{name}_0_1"
{gfx}
    )
    (symbol "{name}_1_1"
{make_pin("1", p1, kind, -5.08, 0, 0)}
{make_pin("2", p2, kind, 5.08, 0, 180)}
    )
  )"""

sym_blocks = []
# Power & Flag symbols
for p in ["+VBAT", "+5V", "+9V", "+9V_VTX", "+5V_CAM_SW", "+3V3", "+3V3_IMU1", "+3V3_IMU2", "VBUS_5V", "VDDA"]:
    sym_blocks.append(make_power_symbol(p, p, is_gnd=False))
sym_blocks.append(make_power_symbol("GND", "GND", is_gnd=True))
sym_blocks.append(make_pwr_flag())

# 2-pin passives & discretes
sym_blocks.append(make_2pin("R", "R", "~", "~"))
sym_blocks.append(make_2pin("C", "C", "~", "~"))
sym_blocks.append(make_2pin("L", "L", "1", "2"))
sym_blocks.append(make_2pin("FB", "FB", "1", "2"))
sym_blocks.append(make_2pin("D", "D", "A", "K"))
sym_blocks.append(make_2pin("TVS", "D", "A", "K"))
sym_blocks.append(make_2pin("LED", "D", "A", "K"))
sym_blocks.append(make_2pin("SW_SPST", "SW", "1", "2"))
sym_blocks.append(make_2pin("XTAL_2P", "Y", "1", "2"))

# 4-pin XTAL
sym_blocks.append(make_ic_symbol("XTAL_4P", "Y",
    [("1", "XIN", "passive"), ("2", "GND1", "passive")],
    [("3", "XOUT", "passive"), ("4", "GND2", "passive")], min_w=12.7))

# N-MOSFET 3-pin (2N7002 etc.)
sym_blocks.append(make_ic_symbol("NMOS_3P", "Q",
    [("1", "G", "input")],
    [("3", "D", "passive"), ("2", "S", "passive")], min_w=10.16))

# Power MOSFET 60V (CSD18543Q3AT, 8-VSONP)
sym_blocks.append(make_ic_symbol("CSD18543Q3AT", "Q",
    [("4", "G", "input"), ("1", "S1", "passive"), ("2", "S2", "passive"), ("3", "S3", "passive")],
    [("5", "D1", "passive"), ("6", "D2", "passive"), ("7", "D3", "passive"), ("8", "D4", "passive")],
    fill_rgb="255 244 229 1.0", stroke_rgb="180 90 0 1.0", min_w=15.24))

# P-FET / Reverse Polarity Ideal Diode MOSFET
sym_blocks.append(make_ic_symbol("PMOS_REVPOL", "Q",
    [("1", "S", "passive"), ("2", "G", "input")],
    [("3", "D", "passive")],
    fill_rgb="255 244 229 1.0", stroke_rgb="180 90 0 1.0", min_w=12.7))

# STM32H743VIT6 (LQFP-100) — complete 100 pins grouped cleanly by bank
mcu_left = [
    ("6", "VBAT", "power_in"), ("11", "VDD1", "power_in"), ("27", "VDD2", "power_in"),
    ("50", "VDD3", "power_in"), ("75", "VDD4", "power_in"), ("100", "VDD5", "power_in"),
    ("19", "VDDA", "power_in"), ("20", "VREF+", "power_in"), ("49", "VCAP1", "passive"), ("73", "VCAP2", "passive"),
    ("12", "PH0_OSC_IN", "input"), ("13", "PH1_OSC_OUT", "output"), ("14", "NRST", "input"), ("94", "BOOT0", "input"),
    ("72", "PA13_SWDIO", "bidirectional"), ("76", "PA14_SWCLK", "input"),
    ("70", "PA11_USB_DM", "bidirectional"), ("71", "PA12_USB_DP", "bidirectional"),
    ("15", "PC0_ADC_VBAT", "input"), ("16", "PC1_ADC_CURR", "input"), ("17", "PC2_ADC_SPARE", "input"), ("18", "PC3_ADC_SPARE", "input"),
    ("29", "PA5_SPI1_SCK", "bidirectional"), ("30", "PA6_SPI1_MISO", "bidirectional"), ("88", "PD7_SPI1_MOSI", "bidirectional"),
    ("28", "PA4_IMU1_CS", "output"), ("31", "PA7_IMU2_CS", "output"), ("32", "PC4_IMU1_INT", "input"), ("33", "PC5_IMU2_INT", "input"),
    ("46", "PB10_I2C2_SCL", "bidirectional"), ("47", "PB11_I2C2_SDA", "bidirectional"),
    ("92", "PB6_I2C1_SCL", "bidirectional"), ("93", "PB7_I2C1_SDA", "bidirectional"),
    ("51", "PB12_OSD_CS", "output"), ("52", "PB13_SPI2_SCK", "bidirectional"), ("53", "PB14_SPI2_MISO", "bidirectional"), ("54", "PB15_SPI2_MOSI", "bidirectional"),
    ("89", "PB3_SPI3_SCK", "bidirectional"), ("90", "PB4_SPI3_MISO", "bidirectional"), ("91", "PB5_SPI3_MOSI", "bidirectional"), ("62", "PD15_FLASH_CS", "output"),
    ("81", "PD0_CAN1_RX", "input"), ("82", "PD1_CAN1_TX", "output"),
    ("1", "PE2_BUZZER_EN", "output"), ("2", "PE3_STAT_LED", "output"), ("3", "PE4_ACT_LED", "output"),
    ("40", "PE10_VTX_PWR_EN", "output"), ("67", "PA8_WS2812B", "output"),
    ("10", "VSS1", "power_in"), ("26", "VSS2", "power_in"), ("74", "VSS3", "power_in"), ("99", "VSS4", "power_in"), ("21", "VSSA", "power_in"),
]
mcu_right = [
    ("34", "PB0_M1_TIM3CH3", "output"), ("35", "PB1_M2_TIM3CH4", "output"),
    ("22", "PA0_M3_TIM5CH1", "output"), ("23", "PA1_M4_TIM5CH2", "output"),
    ("24", "PA2_M5_TIM5CH3", "output"), ("25", "PA3_M6_TIM5CH4", "output"),
    ("59", "PD12_M7_TIM4CH1", "output"), ("60", "PD13_M8_TIM4CH2", "output"),
    ("68", "PA9_UART1_TX", "output"), ("69", "PA10_UART1_RX", "input"),
    ("86", "PD5_UART2_TX", "output"), ("87", "PD6_UART2_RX", "input"),
    ("55", "PD8_UART3_TX", "output"), ("56", "PD9_UART3_RX", "input"),
    ("96", "PB9_UART4_TX", "output"), ("95", "PB8_UART4_RX", "input"),
    ("63", "PC6_UART6_TX", "output"), ("64", "PC7_UART6_RX", "input"),
    ("38", "PE8_UART7_TX", "output"), ("37", "PE7_UART7_RX", "input"),
    ("4", "PE5_SPARE", "bidirectional"), ("5", "PE6_SPARE", "bidirectional"),
    ("7", "PC13_SPARE", "bidirectional"), ("8", "PC14_SPARE", "bidirectional"), ("9", "PC15_SPARE", "bidirectional"),
    ("36", "PB2_BOOT1", "input"), ("39", "PE9_SPARE", "bidirectional"), ("41", "PE11_SPARE", "bidirectional"),
    ("42", "PE12_SPARE", "bidirectional"), ("43", "PE13_SPARE", "bidirectional"), ("44", "PE14_SPARE", "bidirectional"), ("45", "PE15_SPARE", "bidirectional"),
    ("48", "VDD_PDR", "power_in"), ("57", "PD10_SPARE", "bidirectional"), ("58", "PD11_SPARE", "bidirectional"),
    ("61", "PD14_SPARE", "bidirectional"), ("65", "PC8_SPARE", "bidirectional"), ("66", "PC9_SPARE", "bidirectional"),
    ("77", "PA15_SPARE", "bidirectional"), ("78", "PC10_SPARE", "bidirectional"), ("79", "PC11_SPARE", "bidirectional"),
    ("80", "PC12_SPARE", "bidirectional"), ("83", "PD2_SPARE", "bidirectional"), ("84", "PD3_SPARE", "bidirectional"),
    ("85", "PD4_SPARE", "bidirectional"), ("97", "PE0_SPARE", "bidirectional"), ("98", "PE1_SPARE", "bidirectional"),
]
sym_blocks.append(make_ic_symbol("STM32H743VIT6", "U", mcu_left, mcu_right, min_w=35.56))

# LM76003RNPR (5V/3.5A Sync Buck, WQFN-30) — key functional pins
sym_blocks.append(make_ic_symbol("LM76003RNPR", "U",
    [("1", "VIN1", "power_in"), ("2", "VIN2", "power_in"), ("3", "EN", "input"),
     ("4", "RT", "input"), ("5", "SS", "passive"), ("6", "BIAS", "power_in"), ("7", "VCC", "power_out")],
    [("10", "SW1", "passive"), ("11", "SW2", "passive"), ("12", "BOOT", "passive"),
     ("13", "FB", "input"), ("14", "PGOOD", "output"), ("15", "FPWM", "input")],
    bottom_pins=[("31", "PGND_EP", "power_in")],
    fill_rgb="232 248 238 1.0", stroke_rgb="22 120 58 1.0", min_w=22.86))

# LM5176RHFR (9V 4-Switch Sync Buck-Boost Controller, VQFN-28 5x4)
sym_blocks.append(make_ic_symbol("LM5176RHFR", "U",
    [("27", "VIN", "power_in"), ("28", "VISNS", "input"), ("1", "EN_UVLO", "input"),
     ("2", "DITH", "passive"), ("3", "RT_SYNC", "input"), ("4", "SLOPE", "passive"),
     ("5", "SS", "passive"), ("6", "COMP", "passive"), ("8", "FB", "input"),
     ("9", "VOSNS", "input"), ("10", "ISNS+", "input"), ("11", "ISNS-", "input"), ("21", "BIAS", "power_in")],
    [("24", "HDRV1", "output"), ("23", "BOOT1", "passive"), ("25", "SW1", "passive"), ("22", "LDRV1", "output"),
     ("17", "HDRV2", "output"), ("18", "BOOT2", "passive"), ("16", "SW2", "passive"), ("19", "LDRV2", "output"),
     ("14", "CS", "input"), ("13", "CSG", "input"), ("12", "PGOOD", "output"), ("20", "VCC", "power_out")],
    bottom_pins=[("15", "PGND", "power_in"), ("7", "AGND", "power_in"), ("29", "EP_GND", "power_in")],
    fill_rgb="232 248 238 1.0", stroke_rgb="22 120 58 1.0", min_w=25.4))

# TLV62569DBVR (3.3V/2A Mini-Buck, SOT-23-5)
sym_blocks.append(make_ic_symbol("TLV62569DBVR", "U",
    [("4", "VIN", "power_in"), ("1", "EN", "input")],
    [("3", "SW", "power_out"), ("5", "FB", "input")],
    bottom_pins=[("2", "GND", "power_in")],
    fill_rgb="232 248 238 1.0", stroke_rgb="22 120 58 1.0", min_w=17.78))

# LP5907MFX-3.3/NOPB (Ultra-low-noise LDO, SOT-23-5)
sym_blocks.append(make_ic_symbol("LP5907MFX-3.3", "U",
    [("1", "IN", "power_in"), ("3", "EN", "input")],
    [("5", "OUT", "power_out"), ("4", "NC", "no_connect")],
    bottom_pins=[("2", "GND", "power_in")],
    fill_rgb="232 248 238 1.0", stroke_rgb="22 120 58 1.0", min_w=17.78))

# TPS259520DSGR (2.7-18V 4A eFuse for +9V_VTX)
sym_blocks.append(make_ic_symbol("TPS259520DSGR", "U",
    [("1", "IN", "power_in"), ("3", "EN_UVLO", "input"), ("4", "OVP", "input")],
    [("2", "OUT", "power_out"), ("5", "ILM", "passive"), ("6", "FLT", "output")],
    bottom_pins=[("7", "GND", "power_in")],
    fill_rgb="255 244 229 1.0", stroke_rgb="180 90 0 1.0", min_w=17.78))

# TPS2553DBVR-1 (2.5-6.5V 1.5A Current-Limited Switch for +5V_CAM_SW)
sym_blocks.append(make_ic_symbol("TPS2553DBVR-1", "U",
    [("1", "IN", "power_in"), ("3", "EN", "input")],
    [("6", "OUT", "power_out"), ("5", "ILIM", "passive"), ("4", "FAULT", "output")],
    bottom_pins=[("2", "GND", "power_in")],
    fill_rgb="255 244 229 1.0", stroke_rgb="180 90 0 1.0", min_w=17.78))

# ICM-42688-P (LGA-14)
sym_blocks.append(make_ic_symbol("ICM-42688-P", "U",
    [("8", "VDD", "power_in"), ("5", "VDDIO", "power_in"), ("12", "AP_CS", "input"),
     ("13", "AP_SCLK", "input"), ("14", "AP_SDI", "input")],
    [("1", "AP_SDO", "tri_state"), ("4", "INT1", "output"), ("9", "INT2", "output")],
    bottom_pins=[("6", "GND", "power_in"), ("7", "RESV_GND", "power_in")],
    fill_rgb="243 238 255 1.0", stroke_rgb="95 45 160 1.0", min_w=20.32))

# BMP390 (LGA-10)
sym_blocks.append(make_ic_symbol("BMP390", "U",
    [("10", "VDD", "power_in"), ("1", "VDDIO", "power_in"), ("6", "CSB", "input")],
    [("2", "SCK", "input"), ("4", "SDI", "bidirectional"), ("5", "SDO", "input"), ("7", "INT", "output")],
    bottom_pins=[("3", "VSS", "power_in"), ("8", "GND1", "power_in"), ("9", "GND2", "power_in")],
    fill_rgb="243 238 255 1.0", stroke_rgb="95 45 160 1.0", min_w=17.78))

# W25Q256JVEIQ (32 MB Flash, WSON-8 8x6)
sym_blocks.append(make_ic_symbol("W25Q256JVEIQ", "U",
    [("8", "VCC", "power_in"), ("1", "CS", "input"), ("6", "CLK", "input"), ("5", "DI_IO0", "bidirectional")],
    [("2", "DO_IO1", "bidirectional"), ("3", "WP_IO2", "input"), ("7", "HOLD_IO3", "input")],
    bottom_pins=[("4", "GND", "power_in"), ("9", "EP_GND", "power_in")],
    fill_rgb="243 238 255 1.0", stroke_rgb="95 45 160 1.0", min_w=17.78))

# AT7456E (Analog OSD, HTSSOP-28-EP)
sym_blocks.append(make_ic_symbol("AT7456E", "U",
    [("2", "AVDD", "power_in"), ("15", "DVDD", "power_in"), ("25", "PVDD", "power_in"),
     ("8", "CS", "input"), ("9", "SCLK", "input"), ("10", "SDIN", "input"), ("11", "SDOUT", "output"),
     ("22", "VIN", "input"), ("6", "XIN", "input"), ("7", "XOUT", "output")],
    [("19", "VOUT", "output"), ("12", "RESET", "input"), ("16", "LOS", "output"), ("17", "VSYNC", "output"),
     ("18", "HSYNC", "output"), ("24", "SAG", "passive"), ("26", "VSYNC_EXT", "passive")],
    bottom_pins=[("1", "AGND", "power_in"), ("14", "DGND", "power_in"), ("28", "PGND", "power_in"), ("29", "EP_GND", "power_in")],
    fill_rgb="255 240 245 1.0", stroke_rgb="165 30 85 1.0", min_w=22.86))

# MCP2562FD-E/SN (DroneCAN Transceiver, SOIC-8)
sym_blocks.append(make_ic_symbol("MCP2562FD-E/SN", "U",
    [("3", "VDD", "power_in"), ("5", "VIO", "power_in"), ("1", "TXD", "input"), ("8", "STBY", "input")],
    [("4", "RXD", "output"), ("7", "CANH", "bidirectional"), ("6", "CANL", "bidirectional")],
    bottom_pins=[("2", "VSS", "power_in")],
    fill_rgb="238 245 255 1.0", stroke_rgb="24 72 136 1.0", min_w=20.32))

# USBLC6-2SC6 (USB ESD, SOT-23-6)
sym_blocks.append(make_ic_symbol("USBLC6-2SC6", "U",
    [("1", "IO1_IN", "bidirectional"), ("3", "IO2_IN", "bidirectional"), ("5", "VBUS", "power_in")],
    [("6", "IO1_OUT", "bidirectional"), ("4", "IO2_OUT", "bidirectional")],
    bottom_pins=[("2", "GND", "power_in")],
    fill_rgb="255 244 229 1.0", stroke_rgb="180 90 0 1.0", min_w=15.24))

# PESD2CAN (CAN ESD, SOT-23)
sym_blocks.append(make_ic_symbol("PESD2CAN", "D",
    [("1", "CANH", "passive"), ("2", "CANL", "passive")],
    [("3", "GND", "power_in")],
    fill_rgb="255 244 229 1.0", stroke_rgb="180 90 0 1.0", min_w=12.7))

# Generic Connectors
for n in [1, 2, 3, 4, 6, 8]:
    pins = [(str(i), f"Pin_{i}", "passive") for i in range(1, n + 1)]
    sym_blocks.append(make_ic_symbol(f"CONN_{n}P", "J", [], pins,
        fill_rgb="245 245 245 1.0", stroke_rgb="80 80 80 1.0", min_w=10.16))

# USB-C 16-pin simplified functional connector
sym_blocks.append(make_ic_symbol("USB_C_16P", "J",
    [],
    [("A4", "VBUS", "power_out"), ("A6", "DP1", "bidirectional"), ("A7", "DN1", "bidirectional"),
     ("A5", "CC1", "bidirectional"), ("B5", "CC2", "bidirectional"), ("A1", "GND", "power_in"), ("S1", "SHIELD", "passive")],
    fill_rgb="245 245 245 1.0", stroke_rgb="80 80 80 1.0", min_w=15.24))

with open(os.path.join(LIB_DIR, "DRONE_FC_Rev6.kicad_sym"), "w") as f:
    f.write('(kicad_symbol_lib (version 20241209) (generator "DRONE_FC_Rev6_gen")\n')
    f.write("\n".join(sym_blocks))
    f.write("\n)\n")

print(f"Generated {len(SYMBOLS)} symbols in DRONE_FC_Rev6.kicad_sym")

# ==============================================================================
# 3. SCHEMATIC SHEET BUILDER HELPERS
# ==============================================================================
BOM_ITEMS = []
PWR_COUNTER = [0]
FLG_COUNTER = [0]

class SheetBuilder:
    def __init__(self, filename, title, sheet_num, total_sheets=17):
        self.filename = filename
        self.title = title
        self.sheet_num = sheet_num
        self.total_sheets = total_sheets
        self.uuid = uid()
        self.elements = []
        self.instances = []
        self.pwr_idx = 1
        self.flg_idx = 1

    def text(self, x, y, txt, size=1.524, bold=False, color="20 60 120 1.0"):
        b = " bold" if bold else ""
        self.elements.append(f"""  (text "{txt}" (exclude_from_sim no)
    (at {x:.2f} {y:.2f} 0)
    (effects (font (size {size:.3f} {size:.3f}){b} (color {color})) (justify left))
    (uuid "{uid()}")
  )""")

    def box(self, x1, y1, x2, y2, title=None):
        self.elements.append(f"""  (rectangle (start {x1:.2f} {y1:.2f}) (end {x2:.2f} {y2:.2f})
    (stroke (width 0.254) (type dash) (color 90 120 160 1.0))
    (fill (type none))
    (uuid "{uid()}")
  )""")
        if title:
            self.text(x1 + 1.27, y1 + 2.54, title, size=1.524, bold=True, color="24 72 136 1.0")

    def wire(self, x1, y1, x2, y2):
        if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
            return
        self.elements.append(f"""  (wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}))
    (stroke (width 0) (type default))
    (uuid "{uid()}")
  )""")

    def glabel(self, x, y, name, angle=0, shape="bidirectional"):
        just = "right" if angle == 180 else "left"
        self.elements.append(f"""  (global_label "{name}" (shape {shape}) (at {x:.2f} {y:.2f} {angle}) (fields_autoplaced yes)
    (effects (font (size 1.016 1.016)) (justify {just}))
    (uuid "{uid()}")
    (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
  )""")

    def llabel(self, x, y, name, angle=0):
        just = "right" if angle == 180 else "left"
        self.elements.append(f"""  (label "{name}" (at {x:.2f} {y:.2f} {angle}) (fields_autoplaced yes)
    (effects (font (size 1.016 1.016)) (justify {just}))
    (uuid "{uid()}")
  )""")

    def nc(self, x, y):
        self.elements.append(f"""  (no_connect (at {x:.2f} {y:.2f}) (uuid "{uid()}"))""")

    def pwr(self, x, y, name, wire_to=None):
        x, y = snap(x), snap(y)
        suid = uid()
        PWR_COUNTER[0] += 1
        self.elements.append(f"""  (symbol (lib_id "DRONE_FC_Rev6:{name}") (at {x:.2f} {y:.2f} 0) (unit 1)
    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)
    (uuid "{suid}")
    (property "Reference" f"#PWR{PWR_COUNTER[0]:03d}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (property "Value" "{name}" (at {x:.2f} {y + (3.0 if name != 'GND' else -3.0):.2f} 0) (effects (font (size 1.016 1.016))))
    (property "Footprint" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (pin "1" (uuid "{uid()}"))
  )""")
        if wire_to:
            self.wire(x, y, wire_to[0], wire_to[1])

    def pwr_flag(self, x, y):
        x, y = snap(x), snap(y)
        FLG_COUNTER[0] += 1
        self.elements.append(f"""  (symbol (lib_id "DRONE_FC_Rev6:PWR_FLAG") (at {x:.2f} {y:.2f} 0) (unit 1)
    (exclude_from_sim no) (in_bom no) (on_board no) (dnp no)
    (uuid "{uid()}")
    (property "Reference" f"#FLG{FLG_COUNTER[0]:02d}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (property "Value" "PWR_FLAG" (at {x:.2f} {y + 3.0:.2f} 0) (effects (font (size 1.016 1.016))))
    (property "Footprint" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (pin "1" (uuid "{uid()}"))
  )""")

    def comp(self, lib_sym, ref, val, x, y, fp="", mpn="", mfg="", desc="", lc_url="", angle=0, in_bom=True):
        x, y = snap(x), snap(y)
        sym = SYMBOLS[lib_sym]
        suid = uid()
        pin_lines = "\n".join([f'    (pin "{p}" (uuid "{uid()}"))' for p in sym["pins"]])
        hw = sym.get("half_w", 2.54)
        hh = sym.get("half_h", 1.27)
        self.elements.append(f"""  (symbol (lib_id "DRONE_FC_Rev6:{lib_sym}") (at {x:.2f} {y:.2f} {angle}) (unit 1)
    (exclude_from_sim no) (in_bom {'yes' if in_bom else 'no'}) (on_board yes) (dnp no)
    (uuid "{suid}")
    (property "Reference" "{ref}" (at {x - hw:.2f} {y - hh - 2.0:.2f} 0) (effects (font (size 1.143 1.143) bold) (justify left)))
    (property "Value" "{val}" (at {x + hw:.2f} {y - hh - 2.0:.2f} 0) (effects (font (size 1.143 1.143)) (justify right)))
    (property "Footprint" "{fp}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (property "Datasheet" "{lc_url}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (property "MPN" "{mpn}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
{pin_lines}
  )""")
        if in_bom:
            BOM_ITEMS.append({
                "Ref": ref, "Value": val, "MPN": mpn or val, "Manufacturer": mfg,
                "Footprint": fp, "Description": desc, "Sheet": self.filename, "Source": lc_url
            })
        # Return pin world coordinates for easy wiring
        coords = {}
        pitch = 2.54
        if lib_sym in ("R", "C", "L", "FB", "D", "TVS", "LED", "SW_SPST", "XTAL_2P"):
            if angle == 0:
                coords["1"] = (x - 5.08, y)
                coords["2"] = (x + 5.08, y)
            elif angle == 90:
                coords["1"] = (x, y + 5.08)
                coords["2"] = (x, y - 5.08)
            elif angle == 270:
                coords["1"] = (x, y - 5.08)
                coords["2"] = (x, y + 5.08)
        else:
            y0 = hh - pitch
            for i, p in enumerate(sym["left_pins"]):
                coords[str(p[0])] = (x - hw - 2.54, y - (y0 - i * pitch))
            for i, p in enumerate(sym["right_pins"]):
                coords[str(p[0])] = (x + hw + 2.54, y - (y0 - i * pitch))
            x0 = -((len(sym["top_pins"]) - 1) * pitch) / 2
            for i, p in enumerate(sym["top_pins"]):
                coords[str(p[0])] = (x + x0 + i * pitch, y - (hh + 2.54))
            x1 = -((len(sym["bottom_pins"]) - 1) * pitch) / 2
            for i, p in enumerate(sym["bottom_pins"]):
                coords[str(p[0])] = (x + x1 + i * pitch, y + (hh + 2.54))
        return coords

    def wire_glabel(self, px, py, name, side="left", length=5.08, shape="bidirectional"):
        dx = -length if side == "left" else length
        ang = 180 if side == "left" else 0
        self.wire(px, py, px + dx, py)
        self.glabel(px + dx, py, name, angle=ang, shape=shape)

    def wire_pwr(self, px, py, pname, side="up"):
        if side == "up":
            self.wire(px, py, px, py - 2.54)
            self.pwr(px, py - 2.54, pname)
        elif side == "down":
            self.wire(px, py, px, py + 2.54)
            self.pwr(px, py + 2.54, pname)
        elif side == "left":
            self.wire(px, py, px - 2.54, py)
            self.pwr(px - 2.54, py, pname)
        elif side == "right":
            self.wire(px, py, px + 2.54, py)
            self.pwr(px + 2.54, py, pname)

    def save(self):
        content = f"""(kicad_sch
  (version 20250114)
  (generator "DRONE_FC_Rev6_gen")
  (generator_version "10.0")
  (uuid "{self.uuid}")
  (paper "A3")
  (title_block
    (title "DRONE_FC Rev 6.0 — {self.title}")
    (date "2026-12-30")
    (rev "6.0")
    (company "DRONE_FC Hardware Engineering")
    (comment 1 "Sheet {self.sheet_num} of {self.total_sheets} | STM32H743VIT6 | 2S-6S (6.0-25.2V) | 36.5x36.5mm")
  )
  (lib_symbols
  )
{chr(10).join(self.elements)}
)"""
        # Embed lib_symbols from DRONE_FC_Rev6.kicad_sym? Actually KiCad 10 reads project sym-lib-table,
        # OR we can embed used symbols in (lib_symbols ...) so standalone export works 100%!
        # Let's embed the full DRONE_FC_Rev6.kicad_sym symbols with DRONE_FC_Rev6: prefix!
        return content

with open(os.path.join(LIB_DIR, "DRONE_FC_Rev6.kicad_sym")) as f:
    raw_lib = f.read()

# Extract individual symbol definitions and prefix with DRONE_FC_Rev6:
EMBED_SYMS = []
lines = raw_lib.splitlines()[1:-1]
cur = []
depth = 0
for line in lines:
    if line.strip().startswith('(symbol "') and depth == 0:
        cur = [line.replace('(symbol "', '(symbol "DRONE_FC_Rev6:', 1)]
        depth += line.count("(") - line.count(")")
    else:
        cur.append(line)
        depth += line.count("(") - line.count(")")
        if depth == 0 and cur:
            EMBED_SYMS.append("\n".join(cur))
            cur = []
EMBED_LIB_BLOCK = "\n".join(EMBED_SYMS)

def write_sheet(sb):
    txt = f"""(kicad_sch
  (version 20250114)
  (generator "DRONE_FC_Rev6_gen")
  (generator_version "10.0")
  (uuid "{sb.uuid}")
  (paper "A3")
  (title_block
    (title "DRONE_FC Rev 6.0 — {sb.title}")
    (date "2026-12-30")
    (rev "6.0")
    (company "DRONE_FC Hardware Engineering")
    (comment 1 "Sheet {sb.sheet_num} of {sb.total_sheets} | STM32H743VIT6 | 2S-6S (6.0-25.2V) | 36.5x36.5mm")
  )
  (lib_symbols
{EMBED_LIB_BLOCK}
  )
{chr(10).join(sb.elements)}
)"""
    with open(os.path.join(OUT_DIR, sb.filename), "w") as f:
        f.write(txt)

# ==============================================================================
# 4. BUILD ALL 16 HIERARCHICAL SHEETS
# ==============================================================================
SHEETS = []

# --- SHEET 1: MCU & Core Power ---
s1 = SheetBuilder("01_MCU_Core_Power.kicad_sch", "01. MCU & Core Power", 1)
s1.box(20, 20, 390, 260, "U5: STM32H743VIT6 (LQFP-100, 480 MHz) & Core Decoupling")
u5 = s1.comp("STM32H743VIT6", "U5", "STM32H743VIT6", 190, 145, "Package_QFP:LQFP-100_14x14mm_P0.5mm",
             "STM32H743VIT6", "STMicroelectronics", "480 MHz Cortex-M7 MCU, 2 MB Flash, 1 MB RAM",
             "https://www.lioncircuits.com/parts/STM32H743VIT6")

# Connect VDD/VDDA/VCAP/VSS pins
for pnum in ["6", "11", "27", "50", "75", "100", "48"]:
    px, py = u5[pnum]
    s1.wire_pwr(px, py, "+3V3", side="left")
for pnum in ["19", "20"]:
    px, py = u5[pnum]
    s1.wire_pwr(px, py, "VDDA", side="left")
for pnum in ["10", "26", "74", "99", "21"]:
    px, py = u5[pnum]
    s1.wire_pwr(px, py, "GND", side="left")

# VCAP1 & VCAP2 (2.2 uF each to GND per STM32H743 datasheet)
for idx, (pnum, ref) in enumerate([("49", "C10"), ("73", "C11")]):
    px, py = u5[pnum]
    s1.wire(px, py, px - 15.24, py)
    c = s1.comp("C", ref, "2.2uF/10V", px - 20.32, py, "Capacitor_SMD:C_0603_1608Metric",
                "CL10A225KP8NNNC", "Samsung", "2.2uF VCAP LDO Core Cap", "")
    s1.wire(c["1"][0], c["1"][1], px - 15.24, py)
    s1.wire_pwr(c["1"][0], c["1"][1], "GND", side="down") # Wait: c["2"] is right, let's connect c["1"] to GND, c["2"] to VCAP!
    # Fix: c["2"] is at px-20.32+5.08 = px-15.24!
# Re-do VCAP cleanly without overlap:
s1.elements = s1.elements[:-4] # pop last 4 elements from loop
for idx, (pnum, ref) in enumerate([("49", "C10"), ("73", "C11")]):
    px, py = u5[pnum]
    c = s1.comp("C", ref, "2.2uF/10V", px - 15.24, py, "Capacitor_SMD:C_0603_1608Metric",
                "CL10A225KP8NNNC", "Samsung", "2.2uF VCAP Core Cap", "")
    s1.wire(px, py, c["2"][0], c["2"][1])
    s1.wire_pwr(c["1"][0], c["1"][1], "GND", side="left")

# Wire all MCU I/O global labels
io_left = [
    ("12", "OSC_IN"), ("13", "OSC_OUT"), ("14", "NRST"), ("94", "BOOT0"),
    ("72", "SWDIO"), ("76", "SWCLK"), ("70", "USB_DM"), ("71", "USB_DP"),
    ("15", "ADC_VBAT"), ("16", "ADC_CURR"), ("17", "ADC_SPARE1"), ("18", "ADC_SPARE2"),
    ("29", "SPI1_SCK"), ("30", "SPI1_MISO"), ("88", "SPI1_MOSI"),
    ("28", "IMU1_CS"), ("31", "IMU2_CS"), ("32", "IMU1_INT"), ("33", "IMU2_INT"),
    ("46", "I2C2_SCL"), ("47", "I2C2_SDA"), ("92", "I2C1_SCL"), ("93", "I2C1_SDA"),
    ("51", "OSD_CS"), ("52", "SPI2_SCK"), ("53", "SPI2_MISO"), ("54", "SPI2_MOSI"),
    ("89", "SPI3_SCK"), ("90", "SPI3_MISO"), ("91", "SPI3_MOSI"), ("62", "FLASH_CS"),
    ("81", "CAN1_RX"), ("82", "CAN1_TX"),
    ("1", "BUZZER_EN"), ("2", "STAT_LED"), ("3", "ACT_LED"),
    ("40", "VTX_PWR_EN"), ("67", "WS2812B_DATA"),
]
for pnum, lname in io_left:
    px, py = u5[pnum]
    s1.wire_glabel(px, py, lname, side="left", length=7.62)

io_right = [
    ("34", "M1_OUT"), ("35", "M2_OUT"), ("22", "M3_OUT"), ("23", "M4_OUT"),
    ("24", "M5_OUT"), ("25", "M6_OUT"), ("59", "M7_OUT"), ("60", "M8_OUT"),
    ("68", "UART1_TX"), ("69", "UART1_RX"), ("86", "UART2_TX"), ("87", "UART2_RX"),
    ("55", "UART3_TX"), ("56", "UART3_RX"), ("96", "UART4_TX"), ("95", "UART4_RX"),
    ("63", "UART6_TX"), ("64", "UART6_RX"), ("38", "UART7_TX"), ("37", "UART7_RX"),
]
for pnum, lname in io_right:
    px, py = u5[pnum]
    s1.wire_glabel(px, py, lname, side="right", length=7.62)

# Expansion / Spare GPIOs broken out to Sheet 16
spare_pins = ["4", "5", "7", "8", "9", "36", "39", "41", "42", "43", "44", "45",
              "57", "58", "61", "65", "66", "77", "78", "79", "80", "83", "84", "85", "97", "98"]
for pnum in spare_pins:
    px, py = u5[pnum]
    pname = SYMBOLS["STM32H743VIT6"]["pins"][pnum][0]
    s1.wire_glabel(px, py, pname, side="right", length=7.62)

# VDD Decoupling Bank + VDDA Ferrite Filter
s1.box(25, 225, 160, 255, "VDD Decoupling (100nF x6 + 4.7uF) & VDDA Filter")
for i in range(6):
    cx = 35 + i * 17.78
    c = s1.comp("C", f"C{12+i}", "100nF/16V", cx, 240, "Capacitor_SMD:C_0402_1005Metric",
                "CC0402KRX7R7BB104", "Yageo", "100nF MCU VDD Decoupling", "")
    s1.wire_pwr(c["1"][0], c["1"][1], "+3V3", side="up")
    s1.wire_pwr(c["2"][0], c["2"][1], "GND", side="down")
fb1 = s1.comp("FB", "FB1", "120R@100MHz", 145, 240, "Inductor_SMD:L_0603_1608Metric",
              "BLM18PG121SN1D", "Murata", "VDDA Analog Ferrite Bead", "")
s1.wire_pwr(fb1["1"][0], fb1["1"][1], "+3V3", side="up")
s1.wire_pwr(fb1["2"][0], fb1["2"][1], "VDDA", side="up")
s1.pwr_flag(fb1["2"][0], fb1["2"][1])
SHEETS.append(s1)

# --- SHEET 2: Clock, Reset & Boot ---
s2 = SheetBuilder("02_Clock_Reset_Boot.kicad_sch", "02. Clock, Reset & Boot", 2)
s2.box(30, 30, 140, 110, "Y1: 8 MHz MCU HSE Crystal")
y1 = s2.comp("XTAL_4P", "Y1", "8MHz_10ppm", 85, 65, "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
             "ABM8G-8.000MHZ-4Y-T3", "Abracon", "8 MHz MCU HSE Crystal", "")
s2.wire_glabel(y1["1"][0], y1["1"][1], "OSC_IN", side="left")
s2.wire_glabel(y1["3"][0], y1["3"][1], "OSC_OUT", side="right")
s2.wire_pwr(y1["2"][0], y1["2"][1], "GND", side="left")
s2.wire_pwr(y1["4"][0], y1["4"][1], "GND", side="right")
c20 = s2.comp("C", "C20", "18pF/50V", 65, 92, "Capacitor_SMD:C_0402_1005Metric", "CC0402JRNPO9BN180", "Yageo", "HSE Load Cap", "")
c21 = s2.comp("C", "C21", "18pF/50V", 105, 92, "Capacitor_SMD:C_0402_1005Metric", "CC0402JRNPO9BN180", "Yageo", "HSE Load Cap", "")
s2.wire_glabel(c20["1"][0], c20["1"][1], "OSC_IN", side="left")
s2.wire_pwr(c20["2"][0], c20["2"][1], "GND", side="down")
s2.wire_glabel(c21["1"][0], c21["1"][1], "OSC_OUT", side="left")
s2.wire_pwr(c21["2"][0], c21["2"][1], "GND", side="down")

s2.box(160, 30, 290, 110, "NRST & BOOT0 DFU Control")
r1 = s2.comp("R", "R1", "10k", 195, 55, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "NRST Pull-up", "")
s2.wire_pwr(r1["1"][0], r1["1"][1], "+3V3", side="up")
s2.wire_glabel(r1["2"][0], r1["2"][1], "NRST", side="right")
c22 = s2.comp("C", "C22", "100nF/16V", 195, 80, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "NRST Filter Cap", "")
s2.wire_glabel(c22["1"][0], c22["1"][1], "NRST", side="left")
s2.wire_pwr(c22["2"][0], c22["2"][1], "GND", side="down")

r2 = s2.comp("R", "R2", "10k", 245, 55, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "BOOT0 Pull-down", "")
s2.wire_glabel(r2["1"][0], r2["1"][1], "BOOT0", side="left")
s2.wire_pwr(r2["2"][0], r2["2"][1], "GND", side="down")
sw1 = s2.comp("SW_SPST", "SW1", "BOOT_BTN", 245, 80, "Button_Switch_SMD:SW_SPST_PTS820", "PTS820J20SMTRLFS", "C&K", "DFU Boot Button", "")
s2.wire_pwr(sw1["1"][0], sw1["1"][1], "+3V3", side="up")
s2.wire_glabel(sw1["2"][0], sw1["2"][1], "BOOT0", side="right")
SHEETS.append(s2)

# --- SHEET 3: Primary IMU ---
s3 = SheetBuilder("03_Primary_IMU.kicad_sch", "03. Primary IMU (ICM-42688-P #1)", 3)
s3.box(30, 30, 220, 140, "U7: ICM-42688-P #1 (Dedicated SPI1 + LP5907 LDO #1)")
u7 = s3.comp("ICM-42688-P", "U7", "ICM-42688-P", 120, 80, "Sensor_Motion:TDK_LGA-14_2.5x3.0mm_P0.5mm",
             "ICM-42688-P", "TDK InvenSense", "Primary 6-Axis MEMS Gyro/Accel", "https://www.lioncircuits.com/parts/ICM-42688-P")
s3.wire_pwr(u7["8"][0], u7["8"][1], "+3V3_IMU1", side="left")
s3.wire_pwr(u7["5"][0], u7["5"][1], "+3V3_IMU1", side="left")
s3.wire_pwr(u7["6"][0], u7["6"][1], "GND", side="down")
s3.wire_pwr(u7["7"][0], u7["7"][1], "GND", side="down")
s3.wire_glabel(u7["12"][0], u7["12"][1], "IMU1_CS", side="left")
s3.wire_glabel(u7["13"][0], u7["13"][1], "SPI1_SCK", side="left")
s3.wire_glabel(u7["14"][0], u7["14"][1], "SPI1_MOSI", side="left")
s3.wire_glabel(u7["1"][0], u7["1"][1], "SPI1_MISO", side="right")
s3.wire_glabel(u7["4"][0], u7["4"][1], "IMU1_INT", side="right")
s3.nc(u7["9"][0], u7["9"][1])
for idx, (ref, val) in enumerate([("C23", "100nF/16V"), ("C24", "2.2uF/10V")]):
    c = s3.comp("C", ref, val, 60 + idx * 25, 125, "Capacitor_SMD:C_0402_1005Metric",
                "CC0402KRX7R7BB104" if idx == 0 else "CL05A225MQ5NNNC", "Yageo/Samsung", "IMU1 Local Decoupling", "")
    s3.wire_pwr(c["1"][0], c["1"][1], "+3V3_IMU1", side="up")
    s3.wire_pwr(c["2"][0], c["2"][1], "GND", side="down")
SHEETS.append(s3)

# --- SHEET 4: Secondary IMU ---
s4 = SheetBuilder("04_Secondary_IMU.kicad_sch", "04. Secondary IMU (ICM-42688-P #2)", 4)
s4.box(30, 30, 220, 140, "U8: ICM-42688-P #2 (Shared SPI1 + Independent CS/INT + LP5907 LDO #2)")
u8 = s4.comp("ICM-42688-P", "U8", "ICM-42688-P", 120, 80, "Sensor_Motion:TDK_LGA-14_2.5x3.0mm_P0.5mm",
             "ICM-42688-P", "TDK InvenSense", "Secondary 6-Axis MEMS Gyro/Accel", "https://www.lioncircuits.com/parts/ICM-42688-P")
s4.wire_pwr(u8["8"][0], u8["8"][1], "+3V3_IMU2", side="left")
s4.wire_pwr(u8["5"][0], u8["5"][1], "+3V3_IMU2", side="left")
s4.wire_pwr(u8["6"][0], u8["6"][1], "GND", side="down")
s4.wire_pwr(u8["7"][0], u8["7"][1], "GND", side="down")
s4.wire_glabel(u8["12"][0], u8["12"][1], "IMU2_CS", side="left")
s4.wire_glabel(u8["13"][0], u8["13"][1], "SPI1_SCK", side="left")
s4.wire_glabel(u8["14"][0], u8["14"][1], "SPI1_MOSI", side="left")
s4.wire_glabel(u8["1"][0], u8["1"][1], "SPI1_MISO", side="right")
s4.wire_glabel(u8["4"][0], u8["4"][1], "IMU2_INT", side="right")
s4.nc(u8["9"][0], u8["9"][1])
for idx, (ref, val) in enumerate([("C25", "100nF/16V"), ("C26", "2.2uF/10V")]):
    c = s4.comp("C", ref, val, 60 + idx * 25, 125, "Capacitor_SMD:C_0402_1005Metric",
                "CC0402KRX7R7BB104" if idx == 0 else "CL05A225MQ5NNNC", "Yageo/Samsung", "IMU2 Local Decoupling", "")
    s4.wire_pwr(c["1"][0], c["1"][1], "+3V3_IMU2", side="up")
    s4.wire_pwr(c["2"][0], c["2"][1], "GND", side="down")
SHEETS.append(s4)

# --- SHEET 5: Barometer & External Magnetometer Support ---
s5 = SheetBuilder("05_Barometer_Mag.kicad_sch", "05. Barometer (BMP390) & I2C Pull-Ups", 5)
s5.box(30, 30, 220, 140, "U9: BMP390 Barometer (I2C2 @ 0x76) — Onboard BMM150 Removed")
u9 = s5.comp("BMP390", "U9", "BMP390", 120, 80, "Package_LGA:Bosch_LGA-10_2x2mm_P0.5mm",
             "BMP390", "Bosch Sensortec", "Barometric Pressure Sensor (±0.25 m typ)", "")
s5.wire_pwr(u9["10"][0], u9["10"][1], "+3V3_IMU1", side="left")
s5.wire_pwr(u9["1"][0], u9["1"][1], "+3V3_IMU1", side="left")
s5.wire_pwr(u9["6"][0], u9["6"][1], "+3V3_IMU1", side="left") # CSB high = I2C mode
s5.wire_pwr(u9["3"][0], u9["3"][1], "GND", side="down")
s5.wire_pwr(u9["8"][0], u9["8"][1], "GND", side="down")
s5.wire_pwr(u9["9"][0], u9["9"][1], "GND", side="down")
s5.wire_pwr(u9["5"][0], u9["5"][1], "GND", side="right") # SDO low = addr 0x76
s5.wire_glabel(u9["2"][0], u9["2"][1], "I2C2_SCL", side="right")
s5.wire_glabel(u9["4"][0], u9["4"][1], "I2C2_SDA", side="right")
s5.nc(u9["7"][0], u9["7"][1])
for idx, (ref, sig) in enumerate([("R3", "I2C2_SCL"), ("R4", "I2C2_SDA")]):
    r = s5.comp("R", ref, "4.7k", 180, 55 + idx * 15, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-074K7L", "Yageo", "I2C2 Pull-Up", "")
    s5.wire_pwr(r["1"][0], r["1"][1], "+3V3", side="left")
    s5.wire_glabel(r["2"][0], r["2"][1], sig, side="right")
c27 = s5.comp("C", "C27", "100nF/16V", 65, 125, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "BMP390 Decoupling", "")
s5.wire_pwr(c27["1"][0], c27["1"][1], "+3V3_IMU1", side="up")
s5.wire_pwr(c27["2"][0], c27["2"][1], "GND", side="down")
SHEETS.append(s5)

# --- SHEET 6: Power Management (5V/3A, 9V/2A-3A, 3.3V, 2x IMU LDOs) ---
s6 = SheetBuilder("06_Power_Management.kicad_sch", "06. Power Management (2S-6S -> 5V/3A, 9V/2A, 3.3V, IMU LDOs)", 6)

# 6A: Input Protection & Reverse Polarity
s6.box(20, 20, 145, 105, "J1 VBAT Input, SMBJ30A TVS & >=60V Rev-Polarity")
j1 = s6.comp("CONN_2P", "J1", "XT60_VBAT", 38, 45, "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
             "XT60_PADS", "Custom", "2S-6S LiPo Input Pads (6.0-25.2V)", "")
s6.wire_pwr(j1["2"][0], j1["2"][1], "GND", side="right")
s6.pwr_flag(j1["2"][0], j1["2"][1])
d1 = s6.comp("TVS", "D1", "SMBJ30A", 75, 45, "Diode_SMD:D_SMB", "SMBJ30A", "Littelfuse",
             "30V TVS (48.4V max clamp @ 12.4A)", "https://www.lioncircuits.com/parts/SMBJ30A")
s6.wire_pwr(d1["1"][0], d1["1"][1], "GND", side="left")
s6.wire(j1["1"][0], j1["1"][1], 58, 45)
s6.wire(58, 45, 58, 35)
s6.wire(58, 35, d1["2"][0], 35)
s6.wire(d1["2"][0], 35, d1["2"][0], d1["2"][1])
q8 = s6.comp("PMOS_REVPOL", "Q8", "DMP6023LE_60V", 112, 45, "Package_TO_SOT_SMD:TO-252-2",
             "DMP6023LE-13", "Diodes Inc.", ">=60V Reverse-Polarity P-FET (replaces 40V SS54)", "")
s6.wire(d1["2"][0], 35, q8["1"][0], 35)
s6.wire(q8["1"][0], 35, q8["1"][0], q8["1"][1])
s6.wire_pwr(q8["2"][0], q8["2"][1], "GND", side="left")
s6.wire_pwr(q8["3"][0], q8["3"][1], "+VBAT", side="right")
s6.pwr_flag(q8["3"][0] + 2.54, q8["3"][1])
for i in range(4):
    c = s6.comp("C", f"C{1+i}", "10uF/63V", 35 + i * 25, 85, "Capacitor_SMD:C_1206_3216Metric",
                "GRM31CR71J106KA12L", "Murata", "10uF 63V X7R Input Bulk Cap", "")
    s6.wire_pwr(c["1"][0], c["1"][1], "+VBAT", side="up")
    s6.wire_pwr(c["2"][0], c["2"][1], "GND", side="down")

# 6B: U1 +5V / 3.0A Sync Buck (LM76003RNPR)
s6.box(155, 20, 390, 120, "U1: +5V / 3.0A Sync Buck (TI LM76003RNPR, 3.5-60V, 500kHz)")
u1 = s6.comp("LM76003RNPR", "U1", "LM76003RNPR", 225, 65, "Package_DFN_QFN:TI_WQFN-30_6x4mm_P0.5mm",
             "LM76003RNPR", "Texas Instruments", "3.5-60V 3.5A Synchronous Buck Converter", "https://www.lioncircuits.com/parts/LM76003RNPR")
s6.wire_pwr(u1["1"][0], u1["1"][1], "+VBAT", side="left")
s6.wire_pwr(u1["2"][0], u1["2"][1], "+VBAT", side="left")
s6.wire_pwr(u1["3"][0], u1["3"][1], "+VBAT", side="left")
s6.wire_pwr(u1["6"][0], u1["6"][1], "+5V", side="left")
s6.wire_pwr(u1["31"][0], u1["31"][1], "GND", side="down")
s6.nc(u1["4"][0], u1["4"][1])
s6.nc(u1["5"][0], u1["5"][1])
s6.nc(u1["7"][0], u1["7"][1])
s6.nc(u1["12"][0], u1["12"][1])
s6.nc(u1["14"][0], u1["14"][1])
s6.nc(u1["15"][0], u1["15"][1])
l1 = s6.comp("L", "L1", "4.7uH_6.7A", 285, 55, "Inductor_SMD:L_Coilcraft_XAL5030",
             "XAL5030-472MEC", "Coilcraft", "4.7uH 5.9A RMS / 6.7A Sat Inductor", "https://www.lioncircuits.com/parts/XAL5030-472MEC")
s6.wire(u1["10"][0], u1["10"][1], l1["1"][0], l1["1"][1])
s6.wire(u1["11"][0], u1["11"][1], u1["10"][0], u1["10"][1])
s6.wire_pwr(l1["2"][0], l1["2"][1], "+5V", side="right")
s6.pwr_flag(l1["2"][0] + 2.54, l1["2"][1])
r5 = s6.comp("R", "R5", "40.2k", 285, 80, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0740K2L", "Yageo", "+5V FB Top", "")
r6 = s6.comp("R", "R6", "10k", 285, 98, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "+5V FB Bot", "")
s6.wire_pwr(r5["1"][0], r5["1"][1], "+5V", side="left")
s6.wire(r5["2"][0], r5["2"][1], u1["13"][0], u1["13"][1])
s6.wire(r6["1"][0], r6["1"][1], r5["2"][0], r5["2"][1])
s6.wire_pwr(r6["2"][0], r6["2"][1], "GND", side="down")
for i in range(2):
    c = s6.comp("C", f"C{5+i}", "22uF/10V", 335 + i * 25, 85, "Capacitor_SMD:C_0805_2012Metric",
                "CL21A226MPQNNNE", "Samsung", "+5V Output Cap", "")
    s6.wire_pwr(c["1"][0], c["1"][1], "+5V", side="up")
    s6.wire_pwr(c["2"][0], c["2"][1], "GND", side="down")

# 6C: U2 +9V / 2.0A (3.0A Peak) 4-Switch Sync Buck-Boost (LM5176RHFR + 4x CSD18543Q3AT + XAL5030-472MEC)
s6.box(20, 128, 250, 260, "U2: +9V / 2A Cont (3A Peak) 4-Switch Buck-Boost (LM5176RHFR VQFN-28 + 4x CSD18543Q3AT)")
u2 = s6.comp("LM5176RHFR", "U2", "LM5176RHFR", 85, 195, "Package_DFN_QFN:TI_VQFN-28_5x4mm_P0.5mm",
             "LM5176RHFR", "Texas Instruments", "55V Wide-VIN 4-Sw Buck-Boost Controller (VQFN-28 5x4)", "https://www.lioncircuits.com/parts/LM5176RHFR")
s6.wire_pwr(u2["27"][0], u2["27"][1], "+VBAT", side="left")
s6.wire_pwr(u2["28"][0], u2["28"][1], "+VBAT", side="left")
s6.wire_pwr(u2["1"][0], u2["1"][1], "+VBAT", side="left")
s6.wire_pwr(u2["21"][0], u2["21"][1], "+9V", side="left")
s6.wire_pwr(u2["9"][0], u2["9"][1], "+9V", side="left")
for pnum in ["15", "7", "29"]:
    s6.wire_pwr(u2[pnum][0], u2[pnum][1], "GND", side="down")
for pnum in ["2", "3", "4", "5", "6", "10", "11", "12", "13", "14", "20", "23", "18"]:
    s6.nc(u2[pnum][0], u2[pnum][1])
r7 = s6.comp("R", "R7", "102k", 140, 235, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-07102KL", "Yageo", "+9V FB Top", "")
r8 = s6.comp("R", "R8", "10k", 140, 250, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "+9V FB Bot", "")
s6.wire_pwr(r7["1"][0], r7["1"][1], "+9V", side="left")
s6.wire(r7["2"][0], r7["2"][1], u2["8"][0], u2["8"][1])
s6.wire(r8["1"][0], r8["1"][1], r7["2"][0], r7["2"][1])
s6.wire_pwr(r8["2"][0], r8["2"][1], "GND", side="down")

# 4x External 60V MOSFETs (Q4-Q7) + L2 Inductor
q4 = s6.comp("CSD18543Q3AT", "Q4", "CSD18543Q3AT", 155, 155, "Package_DFN_QFN:TI_VSONP-8_3x3.3mm",
             "CSD18543Q3AT", "Texas Instruments", "Buck HS 60V MOSFET (3x3.3mm)", "https://www.lioncircuits.com/parts/CSD18543Q3AT")
q5 = s6.comp("CSD18543Q3AT", "Q5", "CSD18543Q3AT", 155, 195, "Package_DFN_QFN:TI_VSONP-8_3x3.3mm",
             "CSD18543Q3AT", "Texas Instruments", "Buck LS 60V MOSFET (3x3.3mm)", "https://www.lioncircuits.com/parts/CSD18543Q3AT")
q6 = s6.comp("CSD18543Q3AT", "Q6", "CSD18543Q3AT", 215, 155, "Package_DFN_QFN:TI_VSONP-8_3x3.3mm",
             "CSD18543Q3AT", "Texas Instruments", "Boost HS 60V MOSFET (3x3.3mm)", "https://www.lioncircuits.com/parts/CSD18543Q3AT")
q7 = s6.comp("CSD18543Q3AT", "Q7", "CSD18543Q3AT", 215, 195, "Package_DFN_QFN:TI_VSONP-8_3x3.3mm",
             "CSD18543Q3AT", "Texas Instruments", "Boost LS 60V MOSFET (3x3.3mm)", "https://www.lioncircuits.com/parts/CSD18543Q3AT")
l2 = s6.comp("L", "L2", "4.7uH_6.7A", 185, 175, "Inductor_SMD:L_Coilcraft_XAL5030",
             "XAL5030-472MEC", "Coilcraft", "9V Buck-Boost Inductor 4.7uH 6.7A", "https://www.lioncircuits.com/parts/XAL5030-472MEC")

s6.wire(u2["24"][0], u2["24"][1], q4["4"][0], q4["4"][1])
s6.wire(u2["22"][0], u2["22"][1], q5["4"][0], q5["4"][1])
s6.wire(u2["17"][0], u2["17"][1], q6["4"][0], q6["4"][1])
s6.wire(u2["19"][0], u2["19"][1], q7["4"][0], q7["4"][1])
s6.wire_pwr(q4["5"][0], q4["5"][1], "+VBAT", side="right")
s6.wire(q4["1"][0], q4["1"][1], l2["1"][0], l2["1"][1])
s6.wire(q5["5"][0], q5["5"][1], l2["1"][0], l2["1"][1])
s6.wire(u2["25"][0], u2["25"][1], l2["1"][0], l2["1"][1])
s6.wire_pwr(q5["1"][0], q5["1"][1], "GND", side="down")
s6.wire(l2["2"][0], l2["2"][1], q7["5"][0], q7["5"][1])
s6.wire(l2["2"][0], l2["2"][1], q6["1"][0], q6["1"][1])
s6.wire(u2["16"][0], u2["16"][1], l2["2"][0], l2["2"][1])
s6.wire_pwr(q7["1"][0], q7["1"][1], "GND", side="down")
s6.wire_pwr(q6["5"][0], q6["5"][1], "+9V", side="right")
s6.pwr_flag(q6["5"][0] + 2.54, q6["5"][1])
for q in [q4, q5, q6, q7]:
    for p in ["2", "3", "6", "7", "8"]:
        s6.nc(q[p][0], q[p][1])

# 6D: U3 +3V3 Mini-Buck & U14/U15 Independent IMU LDOs
s6.box(258, 128, 390, 260, "U3 (+3V3 Mini-Buck) & U14/U15 (Independent IMU LDOs)")
u3 = s6.comp("TLV62569DBVR", "U3", "TLV62569DBVR", 295, 160, "Package_TO_SOT_SMD:SOT-23-5",
             "TLV62569DBVR", "Texas Instruments", "3.3V 2A Sync Mini-Buck (95% eff)", "https://www.lioncircuits.com/parts/TLV62569DBVR")
s6.wire_pwr(u3["4"][0], u3["4"][1], "+5V", side="left")
s6.wire_pwr(u3["1"][0], u3["1"][1], "+5V", side="left")
s6.wire_pwr(u3["2"][0], u3["2"][1], "GND", side="down")
l3 = s6.comp("L", "L3", "2.2uH", 335, 155, "Inductor_SMD:L_0805_2012Metric", "MLZ2012M2R2HT000", "TDK", "3.3V Buck Inductor", "")
s6.wire(u3["3"][0], u3["3"][1], l3["1"][0], l3["1"][1])
s6.wire_pwr(l3["2"][0], l3["2"][1], "+3V3", side="right")
s6.pwr_flag(l3["2"][0] + 2.54, l3["2"][1])
r9 = s6.comp("R", "R9", "45.3k", 335, 175, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0745K3L", "Yageo", "3.3V FB Top", "")
s6.wire_pwr(r9["1"][0], r9["1"][1], "+3V3", side="left")
s6.wire(r9["2"][0], r9["2"][1], u3["5"][0], u3["5"][1])

u14 = s6.comp("LP5907MFX-3.3", "U14", "LP5907MFX-3.3", 295, 210, "Package_TO_SOT_SMD:SOT-23-5",
              "LP5907MFX-3.3/NOPB", "Texas Instruments", "IMU1 Ultra-Low-Noise 3.3V LDO", "https://www.lioncircuits.com/parts/LP5907MFX-3.3%2FNOPB")
s6.wire_pwr(u14["1"][0], u14["1"][1], "+5V", side="left")
s6.wire_pwr(u14["3"][0], u14["3"][1], "+5V", side="left")
s6.wire_pwr(u14["2"][0], u14["2"][1], "GND", side="down")
s6.wire_pwr(u14["5"][0], u14["5"][1], "+3V3_IMU1", side="right")
s6.nc(u14["4"][0], u14["4"][1])

u15 = s6.comp("LP5907MFX-3.3", "U15", "LP5907MFX-3.3", 295, 242, "Package_TO_SOT_SMD:SOT-23-5",
              "LP5907MFX-3.3/NOPB", "Texas Instruments", "IMU2 Ultra-Low-Noise 3.3V LDO", "https://www.lioncircuits.com/parts/LP5907MFX-3.3%2FNOPB")
s6.wire_pwr(u15["1"][0], u15["1"][1], "+5V", side="left")
s6.wire_pwr(u15["3"][0], u15["3"][1], "+5V", side="left")
s6.wire_pwr(u15["2"][0], u15["2"][1], "GND", side="down")
s6.wire_pwr(u15["5"][0], u15["5"][1], "+3V3_IMU2", side="right")
s6.nc(u15["4"][0], u15["4"][1])
SHEETS.append(s6)

# --- SHEET 7: USB-C & SWD Programming ---
s7 = SheetBuilder("07_USBC_Programming.kicad_sch", "07. USB-C (OTG_FS 12 Mbps) & SWD Debug", 7)
s7.box(25, 30, 210, 145, "J2: USB-C + USBLC6-2SC6 ESD + CC1/CC2 + VBUS Power-OR")
j2 = s7.comp("USB_C_16P", "J2", "USB4105", 55, 80, "Connector_USB:USB_C_Receptacle_GCT_USB4105",
             "USB4105-GF-A", "GCT", "USB-C 16-Pin Receptacle", "")
u6 = s7.comp("USBLC6-2SC6", "U6", "USBLC6-2SC6", 125, 75, "Package_TO_SOT_SMD:SOT-23-6",
             "USBLC6-2SC6", "STMicroelectronics", "USB ESD Protection", "https://www.lioncircuits.com/parts/USBLC6-2SC6")
s7.wire(j2["A6"][0], j2["A6"][1], u6["1"][0], u6["1"][1])
s7.wire(j2["A7"][0], j2["A7"][1], u6["3"][0], u6["3"][1])
s7.wire(j2["A4"][0], j2["A4"][1], u6["5"][0], u6["5"][1])
s7.wire_pwr(j2["A1"][0], j2["A1"][1], "GND", side="right")
s7.wire_pwr(j2["S1"][0], j2["S1"][1], "GND", side="right")
s7.wire_pwr(u6["2"][0], u6["2"][1], "GND", side="down")
s7.wire_glabel(u6["6"][0], u6["6"][1], "USB_DP", side="right")
s7.wire_glabel(u6["4"][0], u6["4"][1], "USB_DM", side="right")
d2 = s7.comp("D", "D2", "PMEG6020", 170, 50, "Diode_SMD:D_SOD-123", "PMEG6020ER", "Nexperia", "USB VBUS Power-OR Schottky", "")
s7.wire_pwr(d2["1"][0], d2["1"][1], "VBUS_5V", side="left")
s7.wire_pwr(u6["5"][0], u6["5"][1], "VBUS_5V", side="up")
s7.wire_pwr(d2["2"][0], d2["2"][1], "+5V", side="right")
for idx, (ref, pin) in enumerate([("R10", "A5"), ("R11", "B5")]):
    r = s7.comp("R", ref, "5.1k", 95, 115 + idx * 15, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-075K1L", "Yageo", "USB-C CC Pulldown", "")
    s7.wire(j2[pin][0], j2[pin][1], r["1"][0], r["1"][1])
    s7.wire_pwr(r["2"][0], r["2"][1], "GND", side="right")

s7.box(225, 30, 340, 110, "J3: SWD Debug Header")
j3 = s7.comp("CONN_4P", "J3", "SWD_HDR", 265, 70, "Connector_PinHeader_1.27mm:PinHeader_1x04_P1.27mm_Vertical",
             "SWD_PADS_4P", "Custom", "4-Pin SWD Debug Pads", "")
s7.wire_pwr(j3["1"][0], j3["1"][1], "+3V3", side="right")
s7.wire_glabel(j3["2"][0], j3["2"][1], "SWDIO", side="right")
s7.wire_glabel(j3["3"][0], j3["3"][1], "SWCLK", side="right")
s7.wire_pwr(j3["4"][0], j3["4"][1], "GND", side="right")
SHEETS.append(s7)

# --- SHEET 8: ESC & 8 Motor Outputs ---
s8 = SheetBuilder("08_ESC_Motors.kicad_sch", "08. 4-in-1 ESC Connector & 8 Motor Outputs", 8)
s8.box(25, 30, 195, 175, "J5: 4-in-1 ESC (JST-SH 8-Pin) + 33R Series Damping")
j5 = s8.comp("CONN_8P", "J5", "4IN1_ESC_8P", 55, 100, "Connector_JST:JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal",
             "SM08B-SRSS-TB", "JST", "4-in-1 ESC 8-Pin Connector", "")
s8.wire_pwr(j5["1"][0], j5["1"][1], "+VBAT", side="right")
s8.wire_pwr(j5["2"][0], j5["2"][1], "GND", side="right")
s8.wire_glabel(j5["3"][0], j5["3"][1], "ESC_CURR_IN", side="right")
s8.wire_glabel(j5["8"][0], j5["8"][1], "UART4_RX", side="right")
for i in range(4):
    r = s8.comp("R", f"R{26+i}", "33R", 115, 75 + i * 15, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0733RL", "Yageo", "DShot Series Damping", "")
    s8.wire(j5[str(4+i)][0], j5[str(4+i)][1], r["1"][0], r["1"][1])
    s8.wire_glabel(r["2"][0], r["2"][1], f"M{i+1}_OUT", side="right")

s8.box(210, 30, 360, 130, "J6: Aux Motors M5-M8 Pads (DShot / Servo)")
j6 = s8.comp("CONN_4P", "J6", "AUX_M5_M8", 240, 80, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
             "PADS_1x04", "Custom", "Aux Motor Outputs M5-M8", "")
for i in range(4):
    r = s8.comp("R", f"R{30+i}", "33R", 295, 65 + i * 12.7, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0733RL", "Yageo", "DShot Series Damping", "")
    s8.wire(j6[str(1+i)][0], j6[str(1+i)][1], r["1"][0], r["1"][1])
    s8.wire_glabel(r["2"][0], r["2"][1], f"M{i+5}_OUT", side="right")
SHEETS.append(s8)

# --- SHEET 9: UART & Receiver Interfaces ---
s9 = SheetBuilder("09_UART_Receiver.kicad_sch", "09. UARTs & ELRS/CRSF Receiver", 9)
s9.box(25, 30, 165, 110, "J12: ELRS / CRSF Receiver (UART6)")
j12 = s9.comp("CONN_4P", "J12", "RC_RX_ELRS", 65, 70, "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
              "SM04B-SRSS-TB", "JST", "ELRS / CRSF Receiver 4-Pin", "")
s9.wire_pwr(j12["1"][0], j12["1"][1], "+5V", side="right")
s9.wire_pwr(j12["2"][0], j12["2"][1], "GND", side="right")
s9.wire_glabel(j12["3"][0], j12["3"][1], "UART6_TX", side="right")
s9.wire_glabel(j12["4"][0], j12["4"][1], "UART6_RX", side="right")

s9.box(180, 30, 320, 110, "J13: Telemetry Radio (UART3)")
j13 = s9.comp("CONN_4P", "J13", "TELEM_UART3", 220, 70, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
              "PADS_1x04", "Custom", "Telemetry UART3 Pads", "")
s9.wire_pwr(j13["1"][0], j13["1"][1], "+5V", side="right")
s9.wire_glabel(j13["2"][0], j13["2"][1], "UART3_TX", side="right")
s9.wire_glabel(j13["3"][0], j13["3"][1], "UART3_RX", side="right")
s9.wire_pwr(j13["4"][0], j13["4"][1], "GND", side="right")

s9.box(25, 125, 165, 205, "J14: Spare UART7 (SmartAudio / Lidar)")
j14 = s9.comp("CONN_4P", "J14", "SPARE_UART7", 65, 165, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
              "PADS_1x04", "Custom", "Spare UART7 Pads", "")
s9.wire_pwr(j14["1"][0], j14["1"][1], "+5V", side="right")
s9.wire_glabel(j14["2"][0], j14["2"][1], "UART7_TX", side="right")
s9.wire_glabel(j14["3"][0], j14["3"][1], "UART7_RX", side="right")
s9.wire_pwr(j14["4"][0], j14["4"][1], "GND", side="right")
SHEETS.append(s9)

# --- SHEET 10: GPS & External Sensors ---
s10 = SheetBuilder("10_GPS_Ext_Sensors.kicad_sch", "10. External GPS + Magnetometer (J11) & I2C1 Expansion (J15)", 10)
s10.box(25, 30, 175, 130, "J11: GPS + External Magnetometer (JST-GH 6-Pin)")
j11 = s10.comp("CONN_6P", "J11", "GPS_MAG_6P", 65, 80, "Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal",
               "SM06B-GHS-TB", "JST", "GPS + Ext Mag 6-Pin JST-GH", "")
s10.wire_pwr(j11["1"][0], j11["1"][1], "+5V", side="right")
s10.wire_glabel(j11["2"][0], j11["2"][1], "UART2_TX", side="right")
s10.wire_glabel(j11["3"][0], j11["3"][1], "UART2_RX", side="right")
s10.wire_glabel(j11["4"][0], j11["4"][1], "I2C1_SCL", side="right")
s10.wire_glabel(j11["5"][0], j11["5"][1], "I2C1_SDA", side="right")
s10.wire_pwr(j11["6"][0], j11["6"][1], "GND", side="right")

s10.box(190, 30, 330, 130, "J15: I2C1 Expansion & Pull-Ups")
j15 = s10.comp("CONN_4P", "J15", "I2C1_EXP", 225, 80, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
               "PADS_1x04", "Custom", "I2C1 Expansion Pads", "")
s10.wire_pwr(j15["1"][0], j15["1"][1], "+3V3", side="right")
s10.wire_glabel(j15["2"][0], j15["2"][1], "I2C1_SCL", side="right")
s10.wire_glabel(j15["3"][0], j15["3"][1], "I2C1_SDA", side="right")
s10.wire_pwr(j15["4"][0], j15["4"][1], "GND", side="right")
for idx, (ref, sig) in enumerate([("R12", "I2C1_SCL"), ("R13", "I2C1_SDA")]):
    r = s10.comp("R", ref, "4.7k", 285, 55 + idx * 15, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-074K7L", "Yageo", "I2C1 Pull-Up", "")
    s10.wire_pwr(r["1"][0], r["1"][1], "+3V3", side="left")
    s10.wire_glabel(r["2"][0], r["2"][1], sig, side="right")
SHEETS.append(s10)

# --- SHEET 11: Video, Analog OSD & Hardware-Safe VTX Power ---
s11 = SheetBuilder("11_Video_OSD_VTX_Power.kicad_sch", "11. Analog OSD (AT7456E), Switchable +9V_VTX & Safe +5V_CAM_SW", 11)
s11.box(20, 25, 195, 120, "U16: +9V_VTX eFuse Switch (TPS259520DSGR) & U17: +5V_CAM_SW (TPS2553DBVR-1)")
u16 = s11.comp("TPS259520DSGR", "U16", "TPS259520DSGR", 65, 65, "Package_SON:WSON-12_2x2mm_P0.45mm",
               "TPS259520DSGR", "Texas Instruments", "4A eFuse for +9V_VTX (OCP + SCP + Default OFF)", "")
s11.wire_pwr(u16["1"][0], u16["1"][1], "+9V", side="left")
s11.wire_glabel(u16["3"][0], u16["3"][1], "VTX_PWR_EN", side="left")
s11.wire_pwr(u16["4"][0], u16["4"][1], "GND", side="left")
s11.wire_pwr(u16["7"][0], u16["7"][1], "GND", side="down")
s11.wire_pwr(u16["2"][0], u16["2"][1], "+9V_VTX", side="right")
s11.nc(u16["6"][0], u16["6"][1])
r48 = s11.comp("R", "R48", "100k", 38, 85, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-07100KL", "Yageo", "VTX_PWR_EN Default-OFF PD", "")
s11.wire_glabel(r48["1"][0], r48["1"][1], "VTX_PWR_EN", side="left")
s11.wire_pwr(r48["2"][0], r48["2"][1], "GND", side="down")
r14 = s11.comp("R", "R14", "470R", 105, 85, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-07470RL", "Yageo", "U16 ILIM 3.2A Set", "")
s11.wire(u16["5"][0], u16["5"][1], r14["1"][0], r14["1"][1])
s11.wire_pwr(r14["2"][0], r14["2"][1], "GND", side="down")

u17 = s11.comp("TPS2553DBVR-1", "U17", "TPS2553DBVR-1", 150, 65, "Package_TO_SOT_SMD:SOT-23-6",
               "TPS2553DBVR-1", "Texas Instruments", "1.5A Current-Limited Switch for 5V Cam/O4 Lite", "https://www.lioncircuits.com/parts/TPS2553DBVR-1")
s11.wire_pwr(u17["1"][0], u17["1"][1], "+5V", side="left")
s11.wire_pwr(u17["3"][0], u17["3"][1], "+5V", side="left")
s11.wire_pwr(u17["2"][0], u17["2"][1], "GND", side="down")
s11.wire_pwr(u17["6"][0], u17["6"][1], "+5V_CAM_SW", side="right")
s11.nc(u17["4"][0], u17["4"][1])
r15 = s11.comp("R", "R15", "18k", 180, 85, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0718KL", "Yageo", "U17 1.5A ILIM Set", "")
s11.wire(u17["5"][0], u17["5"][1], r15["1"][0], r15["1"][1])
s11.wire_pwr(r15["2"][0], r15["2"][1], "GND", side="down")

# J10 DJI O3/O4 Pro/O4 Lite Connector (+9V_VTX — safe for all 3!)
s11.box(20, 130, 145, 220, "J10: DJI Digital HD VTX (O3/O4 Pro/O4 Lite: +9V_VTX Safe!)")
j10 = s11.comp("CONN_6P", "J10", "DJI_HD_VTX_6P", 65, 175, "Connector_JST:JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal",
               "SM06B-SRSS-TB", "JST", "DJI O3/O4 Pro/O4 Lite 6-Pin (+9V_VTX)", "")
s11.wire_pwr(j10["1"][0], j10["1"][1], "+9V_VTX", side="right")
s11.wire_pwr(j10["2"][0], j10["2"][1], "GND", side="right")
s11.wire_glabel(j10["3"][0], j10["3"][1], "UART1_TX", side="right")
s11.wire_glabel(j10["4"][0], j10["4"][1], "UART1_RX", side="right")
s11.wire_pwr(j10["5"][0], j10["5"][1], "GND", side="right")
s11.wire_glabel(j10["6"][0], j10["6"][1], "UART6_RX", side="right")

# J7 CAM1, J8 Analog VTX, J9 Hardware-Safe Jumper (NO VBAT!)
s11.box(155, 130, 260, 220, "J7 CAM1, J8 Analog VTX & J9 Safe Select (+5V_CAM_SW / +9V_VTX)")
j9 = s11.comp("CONN_3P", "J9", "CAM_PWR_SEL", 175, 155, "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
              "JUMPER_3P", "Custom", "Hardware-Safe +5V_CAM_SW vs +9V_VTX (No VBAT!)", "")
s11.wire_pwr(j9["1"][0], j9["1"][1], "+5V_CAM_SW", side="right")
s11.wire_glabel(j9["2"][0], j9["2"][1], "CAM_PWR", side="right")
s11.wire_pwr(j9["3"][0], j9["3"][1], "+9V_VTX", side="right")

j7 = s11.comp("CONN_3P", "J7", "CAM1_IN", 175, 195, "Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal",
              "SM03B-SRSS-TB", "JST", "Analog Camera 3-Pin", "")
s11.wire_glabel(j7["1"][0], j7["1"][1], "CAM_PWR", side="right")
s11.wire_pwr(j7["2"][0], j7["2"][1], "GND", side="right")
s11.wire_glabel(j7["3"][0], j7["3"][1], "CAM_VIDEO", side="right")

j8 = s11.comp("CONN_4P", "J8", "ANALOG_VTX", 225, 195, "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
              "SM04B-SRSS-TB", "JST", "Analog VTX 4-Pin (+9V_VTX)", "")
s11.wire_pwr(j8["1"][0], j8["1"][1], "+9V_VTX", side="right")
s11.wire_pwr(j8["2"][0], j8["2"][1], "GND", side="right")
s11.wire_glabel(j8["3"][0], j8["3"][1], "VTX_VIDEO", side="right")
s11.wire_glabel(j8["4"][0], j8["4"][1], "UART1_TX", side="right")

# U11 AT7456E Analog OSD + 27 MHz Crystal
s11.box(270, 25, 395, 220, "U11: AT7456E Analog OSD (SPI2) + 27 MHz Crystal")
u11 = s11.comp("AT7456E", "U11", "AT7456E", 335, 105, "Package_SO:HTSSOP-28-1EP_4.4x9.7mm_P0.65mm_EP2.85x5.4mm",
               "AT7456E", "Zhongkewei", "Analog OSD IC (MAX7456 compatible)", "")
s11.wire_pwr(u11["2"][0], u11["2"][1], "+5V", side="left")
s11.wire_pwr(u11["15"][0], u11["15"][1], "+5V", side="left")
s11.wire_pwr(u11["25"][0], u11["25"][1], "+5V", side="left")
for pnum in ["1", "14", "28", "29"]:
    s11.wire_pwr(u11[pnum][0], u11[pnum][1], "GND", side="down")
s11.wire_glabel(u11["8"][0], u11["8"][1], "OSD_CS", side="left")
s11.wire_glabel(u11["9"][0], u11["9"][1], "SPI2_SCK", side="left")
s11.wire_glabel(u11["10"][0], u11["10"][1], "SPI2_MOSI", side="left")
s11.wire_glabel(u11["11"][0], u11["11"][1], "SPI2_MISO", side="left")
s11.wire_glabel(u11["22"][0], u11["22"][1], "CAM_VIDEO", side="left")
s11.wire_glabel(u11["19"][0], u11["19"][1], "VTX_VIDEO", side="right")
s11.wire_pwr(u11["12"][0], u11["12"][1], "+5V", side="right")
for pnum in ["16", "17", "18", "24", "26"]:
    s11.nc(u11[pnum][0], u11[pnum][1])
y2 = s11.comp("XTAL_2P", "Y2", "27MHz", 335, 195, "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
              "ABM8-27.000MHZ-B2-T", "Abracon", "27 MHz OSD Crystal", "")
s11.wire(u11["6"][0], u11["6"][1], y2["1"][0], y2["1"][1])
s11.wire(u11["7"][0], u11["7"][1], y2["2"][0], y2["2"][1])
SHEETS.append(s11)

# --- SHEET 12: Blackbox SPI Flash ---
s12 = SheetBuilder("12_Blackbox_Flash.kicad_sch", "12. Blackbox SPI NOR Flash (W25Q256JVEIQ, 32 MB, SPI3)", 12)
s12.box(30, 30, 220, 140, "U13: W25Q256JVEIQ (32 MB) on Dedicated SPI3")
u13 = s12.comp("W25Q256JVEIQ", "U13", "W25Q256JVEIQ", 120, 80, "Package_SON:Winbond_WSON-8-1EP_8x6mm_P1.27mm_EP3.4x4.3mm",
               "W25Q256JVEIQ", "Winbond", "256Mbit (32MB) SPI NOR Blackbox Flash", "")
s12.wire_pwr(u13["8"][0], u13["8"][1], "+3V3", side="left")
s12.wire_pwr(u13["4"][0], u13["4"][1], "GND", side="down")
s12.wire_pwr(u13["9"][0], u13["9"][1], "GND", side="down")
s12.wire_glabel(u13["1"][0], u13["1"][1], "FLASH_CS", side="left")
s12.wire_glabel(u13["6"][0], u13["6"][1], "SPI3_SCK", side="left")
s12.wire_glabel(u13["5"][0], u13["5"][1], "SPI3_MOSI", side="left")
s12.wire_glabel(u13["2"][0], u13["2"][1], "SPI3_MISO", side="right")
s12.wire_pwr(u13["3"][0], u13["3"][1], "+3V3", side="right")
s12.wire_pwr(u13["7"][0], u13["7"][1], "+3V3", side="right")
c28 = s12.comp("C", "C28", "100nF/16V", 65, 125, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "Flash Decoupling", "")
s12.wire_pwr(c28["1"][0], c28["1"][1], "+3V3", side="up")
s12.wire_pwr(c28["2"][0], c28["2"][1], "GND", side="down")
SHEETS.append(s12)

# --- SHEET 13: DroneCAN Interface (MCP2562FD-E/SN) ---
s13 = SheetBuilder("13_CAN_Interface.kicad_sch", "13. DroneCAN Interface (MCP2562FD-E/SN + ESD + 120R)", 13)
s13.box(25, 30, 310, 155, "U12: Microchip MCP2562FD-E/SN (5V VDD, 3.3V VIO) + PESD2CAN + 120R + J16")
u12 = s13.comp("MCP2562FD-E/SN", "U12", "MCP2562FD-E/SN", 95, 85, "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
               "MCP2562FD-E/SN", "Microchip", "8 Mbps CAN FD / Classical CAN Transceiver", "https://www.lioncircuits.com/parts/MCP2562FD-E%2FSN")
s13.wire_pwr(u12["3"][0], u12["3"][1], "+5V", side="left")
s13.wire_pwr(u12["5"][0], u12["5"][1], "+3V3", side="left")
s13.wire_glabel(u12["1"][0], u12["1"][1], "CAN1_TX", side="left")
s13.wire_glabel(u12["4"][0], u12["4"][1], "CAN1_RX", side="right")
s13.wire_pwr(u12["2"][0], u12["2"][1], "GND", side="down")
r16 = s13.comp("R", "R16", "10k", 50, 120, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "MCP2562FD STBY Normal Mode PD", "")
s13.wire(u12["8"][0], u12["8"][1], r16["1"][0], r16["1"][1])
s13.wire_pwr(r16["2"][0], r16["2"][1], "GND", side="down")

r38 = s13.comp("R", "R38", "120R", 170, 95, "Resistor_SMD:R_0603_1608Metric", "RC0603FR-07120RL", "Yageo", "CAN 120R Termination", "", angle=90)
s13.wire(u12["7"][0], u12["7"][1], r38["1"][0], u12["7"][1])
s13.wire(r38["1"][0], u12["7"][1], r38["1"][0], r38["1"][1])
s13.wire(u12["6"][0], u12["6"][1], r38["2"][0], u12["6"][1])
s13.wire(r38["2"][0], u12["6"][1], r38["2"][0], r38["2"][1])

d5 = s13.comp("PESD2CAN", "D5", "PESD2CAN", 215, 90, "Package_TO_SOT_SMD:SOT-23", "PESD2CAN,215", "Nexperia", "Dual CAN ESD Protection", "")
s13.wire(r38["1"][0], u12["7"][1], d5["1"][0], d5["1"][1])
s13.wire(r38["2"][0], u12["6"][1], d5["2"][0], d5["2"][1])
s13.wire_pwr(d5["3"][0], d5["3"][1], "GND", side="right")

j16 = s13.comp("CONN_4P", "J16", "DRONECAN_4P", 275, 90, "Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
               "SM04B-GHS-TB", "JST", "Pixhawk DroneCAN 4-Pin Connector", "")
s13.wire_pwr(j16["1"][0], j16["1"][1], "+5V", side="right")
s13.wire(d5["1"][0], d5["1"][1], d5["1"][0], j16["2"][1])
s13.wire(d5["1"][0], j16["2"][1], j16["2"][0], j16["2"][1])
s13.wire(d5["2"][0], d5["2"][1], d5["2"][0], j16["3"][1])
s13.wire(d5["2"][0], j16["3"][1], j16["3"][0], j16["3"][1])
s13.wire_pwr(j16["4"][0], j16["4"][1], "GND", side="right")
SHEETS.append(s13)

# --- SHEET 14: LEDs, Buzzer & Controls ---
s14 = SheetBuilder("14_LEDs_Buzzer_Controls.kicad_sch", "14. Status LEDs, WS2812B & Active 5V Buzzer", 14)
s14.box(25, 30, 165, 110, "J4: Active 5V Buzzer (Q1 2N7002 Low-Side)")
j4 = s14.comp("CONN_2P", "J4", "BUZZER_5V", 125, 55, "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
              "PADS_1x02", "Custom", "Active 5V Buzzer Pads", "")
s14.wire_pwr(j4["1"][0], j4["1"][1], "+5V", side="right")
q1 = s14.comp("NMOS_3P", "Q1", "2N7002", 80, 75, "Package_TO_SOT_SMD:SOT-23", "2N7002", "onsemi", "Buzzer Low-Side NMOS", "")
s14.wire(q1["3"][0], q1["3"][1], j4["2"][0], j4["2"][1])
s14.wire_pwr(q1["2"][0], q1["2"][1], "GND", side="down")
r17 = s14.comp("R", "R17", "1k", 48, 75, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-071KL", "Yageo", "Buzzer Gate R", "")
s14.wire_glabel(r17["1"][0], r17["1"][1], "BUZZER_EN", side="left")
s14.wire(r17["2"][0], r17["2"][1], q1["1"][0], q1["1"][1])

s14.box(180, 30, 320, 110, "J19: WS2812B LED Strip (<=8-12 LEDs on +5V)")
j19 = s14.comp("CONN_3P", "J19", "WS2812B_LED", 265, 70, "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
               "PADS_1x03", "Custom", "WS2812B Addressable LED Pads", "")
s14.wire_pwr(j19["1"][0], j19["1"][1], "+5V", side="right")
r39 = s14.comp("R", "R39", "330R", 215, 70, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-07330RL", "Yageo", "WS2812B Series R", "")
s14.wire_glabel(r39["1"][0], r39["1"][1], "WS2812B_DATA", side="left")
s14.wire(r39["2"][0], r39["2"][1], j19["2"][0], j19["2"][1])
s14.wire_pwr(j19["3"][0], j19["3"][1], "GND", side="right")

s14.box(25, 125, 220, 210, "Status LEDs (LD1 +3V3, LD2 STAT, LD3 ACT)")
for idx, (lref, rref, sig, pwr_rail) in enumerate([("LD1", "R18", "PWR_3V3", "+3V3"), ("LD2", "R19", "STAT_LED", None), ("LD3", "R20", "ACT_LED", None)]):
    yy = 145 + idx * 20
    r = s14.comp("R", rref, "1k", 65, yy, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-071KL", "Yageo", "LED Current Limit", "")
    ld = s14.comp("LED", lref, "LED_0603", 105, yy, "LED_SMD:LED_0603_1608Metric", "LTST-C190GKT", "Lite-On", "Status LED", "")
    if pwr_rail:
        s14.wire_pwr(r["1"][0], r["1"][1], pwr_rail, side="left")
    else:
        s14.wire_glabel(r["1"][0], r["1"][1], sig, side="left")
    s14.wire(r["2"][0], r["2"][1], ld["1"][0], ld["1"][1])
    s14.wire_pwr(ld["2"][0], ld["2"][1], "GND", side="right")
SHEETS.append(s14)

# --- SHEET 15: Battery Voltage & Current Monitoring ---
s15 = SheetBuilder("15_Battery_Current_Mon.kicad_sch", "15. Battery Voltage & Current Monitoring (ADC1)", 15)
s15.box(25, 30, 175, 120, "VBAT Divider (25.2V -> 2.86V max) -> PC0 (ADC_VBAT)")
r21 = s15.comp("R", "R21", "10k_1%", 65, 65, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "VBAT Divider Top", "")
r22 = s15.comp("R", "R22", "1.27k_1%", 65, 95, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-071K27L", "Yageo", "VBAT Divider Bot", "")
s15.wire_pwr(r21["1"][0], r21["1"][1], "+VBAT", side="left")
s15.wire(r21["2"][0], r21["2"][1], r22["1"][0], r22["1"][1])
s15.wire_pwr(r22["2"][0], r22["2"][1], "GND", side="down")
s15.wire_glabel(r21["2"][0], r21["2"][1], "ADC_VBAT", side="right")
c29 = s15.comp("C", "C29", "100nF/16V", 125, 85, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "VBAT ADC RC Filter", "")
s15.wire_glabel(c29["1"][0], c29["1"][1], "ADC_VBAT", side="left")
s15.wire_pwr(c29["2"][0], c29["2"][1], "GND", side="down")

s15.box(190, 30, 340, 120, "ESC Current Sense Filter -> PC1 (ADC_CURR)")
r23 = s15.comp("R", "R23", "1k", 230, 65, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-071KL", "Yageo", "Current Sense RC R", "")
s15.wire_glabel(r23["1"][0], r23["1"][1], "ESC_CURR_IN", side="left")
s15.wire_glabel(r23["2"][0], r23["2"][1], "ADC_CURR", side="right")
c30 = s15.comp("C", "C30", "100nF/16V", 280, 85, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "Current ADC Filter Cap", "")
s15.wire_glabel(c30["1"][0], c30["1"][1], "ADC_CURR", side="left")
s15.wire_pwr(c30["2"][0], c30["2"][1], "GND", side="down")
SHEETS.append(s15)

# --- SHEET 16: Expansion, Spare GPIOs & Test Points ---
s16 = SheetBuilder("16_Expansion_TestPoints.kicad_sch", "16. Expansion Pads, Spare GPIOs & Production Test Points", 16)
s16.box(25, 25, 190, 145, "Production Power & Comms Test Points (TP1-TP6)")
tps = [("TP1", "+VBAT", True), ("TP2", "+5V", True), ("TP3", "+9V", True),
       ("TP4", "+3V3", True), ("TP5", "CAN1_TX", False), ("TP6", "CAN1_RX", False)]
for i, (tref, sig, is_p) in enumerate(tps):
    tp = s16.comp("CONN_1P", tref, sig, 65, 45 + i * 16, "TestPoint:TestPoint_Pad_D1.0mm", "TP_1MM", "Custom", f"Test Point {sig}", "", in_bom=False)
    if is_p:
        s16.wire_pwr(tp["1"][0], tp["1"][1], sig, side="right")
    else:
        s16.wire_glabel(tp["1"][0], tp["1"][1], sig, side="right")

s16.box(205, 25, 385, 240, "Spare MCU GPIOs (Terminated / Available for Expansion)")
all_spares = ["ADC_SPARE1", "ADC_SPARE2", "UART4_TX"] + [SYMBOLS["STM32H743VIT6"]["pins"][p][0] for p in spare_pins]
for i, sname in enumerate(all_spares):
    col = i // 15
    row = i % 15
    xx = 235 + col * 75
    yy = 45 + row * 12.7
    s16.glabel(xx, yy, sname, angle=180)
    s16.wire(xx, yy, xx + 5.08, yy)
    s16.nc(xx + 5.08, yy)
SHEETS.append(s16)

for sb in SHEETS:
    write_sheet(sb)

# ==============================================================================
# 5. ROOT SHEET (DRONE_FC_Rev6.kicad_sch) WITH 16 HIERARCHICAL SHEET BLOCKS
# ==============================================================================
root_sheets = []
for idx, sb in enumerate(SHEETS):
    col = idx % 4
    row = idx // 4
    sx = 25 + col * 88
    sy = 30 + row * 55
    root_sheets.append(f"""  (sheet (at {sx:.2f} {sy:.2f}) (size 75.0 42.0) (fields_autoplaced yes)
    (stroke (width 0.254) (type solid) (color 24 72 136 1.0))
    (fill (color 238 245 255 1.0))
    (uuid "{sb.uuid}")
    (property "Sheetname" "{sb.title}" (at {sx:.2f} {sy - 1.5:.2f} 0) (effects (font (size 1.27 1.27) bold) (justify left)))
    (property "Sheetfile" "{sb.filename}" (at {sx:.2f} {sy + 44.5:.2f} 0) (effects (font (size 1.016 1.016)) (justify left)))
  )""")

root_txt = f"""(kicad_sch
  (version 20250114)
  (generator "DRONE_FC_Rev6_gen")
  (generator_version "10.0")
  (uuid "{uid()}")
  (paper "A3")
  (title_block
    (title "DRONE_FC Rev 6.0 — Root System Architecture (16 Hierarchical Sheets)")
    (date "2026-12-30")
    (rev "6.0")
    (company "DRONE_FC Hardware Engineering")
    (comment 1 "STM32H743VIT6 | 2S-6S (6.0-25.2V) | LM76003 5V/3A | LM5176RHFR 9V/2A(3A pk) | MCP2562FD")
  )
  (lib_symbols)
  (text "DRONE_FC REV 6.0 — HIERARCHICAL SYSTEM ARCHITECTURE (36.5 x 36.5 mm)" (exclude_from_sim no)
    (at 25 18 0) (effects (font (size 2.54 2.54) bold (color 24 72 136 1.0)) (justify left)) (uuid "{uid()}")
  )
{chr(10).join(root_sheets)}
)"""

with open(os.path.join(OUT_DIR, "DRONE_FC_Rev6.kicad_sch"), "w") as f:
    f.write(root_txt)

# ==============================================================================
# 6. SYNCHRONIZED BOM CSV
# ==============================================================================
with open(os.path.join(OUT_DIR, "BOM_DRONE_FC_Rev6.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["Ref", "Value", "MPN", "Manufacturer", "Footprint", "Description", "Sheet", "Source"])
    w.writeheader()
    w.writerows(BOM_ITEMS)

print(f"Generated 16 hierarchical sheets + root sheet + {len(BOM_ITEMS)} BOM entries.")
