#!/usr/bin/env python3
"""
DRONE_FC Rev 6.0 — GRAPHITE AURORA Hierarchical KiCad 10 Schematic Generator
Single Source of Truth: Schematic -> Netlist -> BOM -> (Phase 4 PCB)

Features:
- Graphite Aurora Aerospace Design System palette & typography
- Refined custom symbols with Top=Power, Bottom=GND, Left=Inputs, Right=Outputs
- User-friendly connector symbols with pin-level signal/voltage names
- Datasheet-accurate supporting passives for LM76003, LM5176, TLV62569, LP5907,
  TPS259520, TPS2553, MCP2562FD (w/ CMC + 120R jumper + TPs), AT7456E, W25Q256
- IMU1 on SPI1, IMU2 on dedicated SPI4 (PE12/13/14)
- True hierarchical root sheet with 5 functional zones, hierarchical pins, legend & ID panel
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

# Graphite Aurora RGB (0-255) for KiCad 10 strokes & soft-tinted printable fills
PALETTE = {
    "graphite": ("24 35 47 1.0", "24 35 47 0.08"),
    "power":    ("184 115 14 1.0", "232 173 81 0.16"),    # Power Amber (#E8AD51)
    "mcu":      ("16 125 135 1.0", "32 185 197 0.14"),    # Aurora Cyan (#20B9C5)
    "sensor":   ("48 135 72 1.0", "117 197 139 0.16"),    # Sensor Mint (#75C58B)
    "comm":     ("102 82 185 1.0", "155 138 232 0.15"),   # Comm Violet (#9B8AE8)
    "video":    ("185 65 82 1.0", "236 130 144 0.16"),    # Video Coral (#EC8290)
    "io":       ("45 105 180 1.0", "117 169 232 0.15"),   # External I/O Sky Blue (#75A9E8)
}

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
    f.write('(sym_lib_table\n  (version 7)\n  (lib (name "DRONE_FC_Rev6")(type "KiCad")(uri "${KIPRJMOD}/06_Libraries/DRONE_FC_Rev6.kicad_sym")(options "")(descr "DRONE_FC Rev 6.0 Graphite Aurora Library"))\n)\n')

# ==============================================================================
# 2. CUSTOM SYMBOL LIBRARY (GRAPHITE AURORA)
# ==============================================================================
SYMBOLS = {}

def make_pin(num, name, etype, x, y, angle, length=2.54):
    return f"""      (pin {etype} line (at {x:.2f} {y:.2f} {angle}) (length {length:.2f})
        (name "{name}" (effects (font (size 1.016 1.016))))
        (number "{num}" (effects (font (size 1.016 1.016))))
      )"""

def make_ic_symbol(name, ref_prefix, left_pins, right_pins, top_pins=None, bottom_pins=None,
                   cat="mcu", min_w=20.32, sub_label=None):
    top_pins = top_pins or []
    bottom_pins = bottom_pins or []
    stroke_rgb, fill_rgb = PALETTE[cat]
    pitch = 2.54
    n_lr = max(len(left_pins), len(right_pins), 2)
    n_tb = max(len(top_pins), len(bottom_pins), 0)
    half_h = max(snap(((n_lr + 1) * pitch) / 2), 5.08)
    half_w = max(snap(min_w / 2), snap(((n_tb + 2) * pitch) / 2))

    pin_strs = []
    y0 = half_h - pitch
    for i, (num, pname, etype) in enumerate(left_pins):
        pin_strs.append(make_pin(num, pname, etype, -half_w - 2.54, y0 - i * pitch, 0))
    for i, (num, pname, etype) in enumerate(right_pins):
        pin_strs.append(make_pin(num, pname, etype, half_w + 2.54, y0 - i * pitch, 180))
    x0 = -snap(((len(top_pins) - 1) * pitch) / 2) if top_pins else 0
    for i, (num, pname, etype) in enumerate(top_pins):
        pin_strs.append(make_pin(num, pname, etype, x0 + i * pitch, half_h + 2.54, 270))
    x1 = -snap(((len(bottom_pins) - 1) * pitch) / 2) if bottom_pins else 0
    for i, (num, pname, etype) in enumerate(bottom_pins):
        pin_strs.append(make_pin(num, pname, etype, x1 + i * pitch, -half_h - 2.54, 90))

    all_pins = left_pins + right_pins + top_pins + bottom_pins
    SYMBOLS[name] = {
        "pins": {str(p[0]): (p[1], p[2]) for p in all_pins},
        "half_w": half_w, "half_h": half_h,
        "left_pins": left_pins, "right_pins": right_pins,
        "top_pins": top_pins, "bottom_pins": bottom_pins,
    }

    extra_txt = ""
    if sub_label:
        sub_y = 0.0 if bottom_pins else (-half_h + 1.27)
        extra_txt = f'\n      (text "{sub_label}" (at 0 {sub_y:.2f} 0) (effects (font (size 0.889 0.889) italic (color {stroke_rgb}))))'

    return f"""  (symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
    (property "Reference" "{ref_prefix}" (at {-half_w:.2f} {half_h + 3.81:.2f} 0) (effects (font (size 1.27 1.27) bold) (justify left)))
    (property "Value" "{name}" (at {half_w:.2f} {half_h + 3.81:.2f} 0) (effects (font (size 1.27 1.27)) (justify right)))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "{name}_0_1"
      (rectangle (start {-half_w:.2f} {half_h:.2f}) (end {half_w:.2f} {-half_h:.2f})
        (stroke (width 0.3048) (type default) (color {stroke_rgb}))
        (fill (type color) (color {fill_rgb}))
      ){extra_txt}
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
        (stroke (width 0.254) (type default) (color 184 115 14 1.0)) (fill (type none)))
      (polyline (pts (xy 0 0) (xy 0 2.54))
        (stroke (width 0.254) (type default) (color 184 115 14 1.0)) (fill (type none)))"""
        ty = 3.556
    return f"""  (symbol "{name}" (power) (pin_names (offset 0)) (exclude_from_sim no) (in_bom yes) (on_board yes)
    (property "Reference" "#PWR" (at 0 -3.81 0) (effects (font (size 1.016 1.016)) hide))
    (property "Value" "{val}" (at 0 {ty:.3f} 0) (effects (font (size 1.016 1.016) bold)))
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
        gfx = """      (rectangle (start -2.54 1.016) (end 2.54 -1.016) (stroke (width 0.254) (type default) (color 184 115 14 1.0)) (fill (type color) (color 232 173 81 0.2)))"""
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
for p in ["+VBAT", "+5V", "+9V", "+9V_VTX", "+5V_CAM_SW", "+3V3", "+3V3_IMU1", "+3V3_IMU2", "VBUS_5V", "VDDA"]:
    sym_blocks.append(make_power_symbol(p, p, is_gnd=False))
sym_blocks.append(make_power_symbol("GND", "GND", is_gnd=True))
sym_blocks.append(make_pwr_flag())

for p2 in [("R", "R", "~", "~"), ("C", "C", "~", "~"), ("L", "L", "1", "2"), ("FB", "FB", "1", "2"),
           ("D", "D", "A", "K"), ("TVS", "D", "A", "K"), ("LED", "D", "A", "K"), ("SW_SPST", "SW", "1", "2"), ("XTAL_2P", "Y", "1", "2")]:
    sym_blocks.append(make_2pin(*p2))

sym_blocks.append(make_ic_symbol("XTAL_4P", "Y",
    [("1", "XIN", "passive"), ("2", "GND1", "passive")],
    [("3", "XOUT", "passive"), ("4", "GND2", "passive")], cat="mcu", min_w=12.7))

sym_blocks.append(make_ic_symbol("NMOS_3P", "Q", [("1", "G", "input")], [("3", "D", "passive"), ("2", "S", "passive")], cat="io", min_w=10.16))

sym_blocks.append(make_ic_symbol("CSD18543Q3AT", "Q",
    [("4", "G", "input"), ("1", "S1", "passive"), ("2", "S2", "passive"), ("3", "S3", "passive")],
    [("5", "D1", "passive"), ("6", "D2", "passive"), ("7", "D3", "passive"), ("8", "D4", "passive")],
    cat="power", min_w=15.24, sub_label="60V 15.6mR VSONP"))

sym_blocks.append(make_ic_symbol("PMOS_REVPOL", "Q",
    [("1", "S_IN", "passive"), ("2", "G_GND", "input")], [("3", "D_OUT", "passive")],
    cat="power", min_w=15.24, sub_label="60V Rev-Pol"))

# STM32H743VIT6 (LQFP-100) — logically grouped by peripheral bank
mcu_top = [
    ("6", "VBAT", "power_in"), ("11", "VDD1", "power_in"), ("27", "VDD2", "power_in"),
    ("50", "VDD3", "power_in"), ("75", "VDD4", "power_in"), ("100", "VDD5", "power_in"),
    ("48", "VDD_PDR", "power_in"), ("19", "VDDA", "power_in"), ("20", "VREF+", "power_in"),
    ("49", "VCAP1", "passive"), ("73", "VCAP2", "passive"),
]
mcu_bot = [
    ("10", "VSS1", "power_in"), ("26", "VSS2", "power_in"), ("74", "VSS3", "power_in"),
    ("99", "VSS4", "power_in"), ("21", "VSSA", "power_in"),
]
mcu_left = [
    ("12", "PH0_OSC_IN", "input"), ("13", "PH1_OSC_OUT", "output"),
    ("14", "NRST", "input"), ("94", "BOOT0", "input"), ("36", "PB2_BOOT1", "input"),
    ("72", "PA13_SWDIO", "bidirectional"), ("76", "PA14_SWCLK", "input"),
    ("70", "PA11_USB_DM", "bidirectional"), ("71", "PA12_USB_DP", "bidirectional"),
    ("15", "PC0_ADC_VBAT", "input"), ("16", "PC1_ADC_CURR", "input"), ("17", "PC2_ADC_SP1", "input"), ("18", "PC3_ADC_SP2", "input"),
    ("29", "PA5_SPI1_SCK", "bidirectional"), ("30", "PA6_SPI1_MISO", "bidirectional"), ("88", "PD7_SPI1_MOSI", "bidirectional"), ("28", "PA4_IMU1_CS", "output"), ("32", "PC4_IMU1_INT", "input"),
    ("42", "PE12_SPI4_SCK", "bidirectional"), ("43", "PE13_SPI4_MISO", "bidirectional"), ("44", "PE14_SPI4_MOSI", "bidirectional"), ("45", "PE15_IMU2_CS", "output"), ("33", "PC5_IMU2_INT", "input"),
    ("46", "PB10_I2C2_SCL", "bidirectional"), ("47", "PB11_I2C2_SDA", "bidirectional"),
    ("92", "PB6_I2C1_SCL", "bidirectional"), ("93", "PB7_I2C1_SDA", "bidirectional"),
    ("51", "PB12_OSD_CS", "output"), ("52", "PB13_SPI2_SCK", "bidirectional"), ("53", "PB14_SPI2_MISO", "bidirectional"), ("54", "PB15_SPI2_MOSI", "bidirectional"),
    ("89", "PB3_SPI3_SCK", "bidirectional"), ("90", "PB4_SPI3_MISO", "bidirectional"), ("91", "PB5_SPI3_MOSI", "bidirectional"), ("62", "PD15_FLASH_CS", "output"),
    ("81", "PD0_CAN1_RX", "input"), ("82", "PD1_CAN1_TX", "output"),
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
    ("1", "PE2_BUZZER_EN", "output"), ("2", "PE3_STAT_LED", "output"), ("3", "PE4_ACT_LED", "output"),
    ("40", "PE10_VTX_PWR_EN", "output"), ("67", "PA8_WS2812B", "output"),
    ("4", "PE5_SPARE", "bidirectional"), ("5", "PE6_SPARE", "bidirectional"), ("7", "PC13_SPARE", "bidirectional"),
    ("8", "PC14_SPARE", "bidirectional"), ("9", "PC15_SPARE", "bidirectional"), ("31", "PA7_SPARE", "bidirectional"),
    ("39", "PE9_SPARE", "bidirectional"), ("41", "PE11_SPARE", "bidirectional"), ("57", "PD10_SPARE", "bidirectional"),
    ("58", "PD11_SPARE", "bidirectional"), ("61", "PD14_SPARE", "bidirectional"), ("65", "PC8_SPARE", "bidirectional"),
    ("66", "PC9_SPARE", "bidirectional"), ("77", "PA15_SPARE", "bidirectional"), ("78", "PC10_SPARE", "bidirectional"),
    ("79", "PC11_SPARE", "bidirectional"), ("80", "PC12_SPARE", "bidirectional"), ("83", "PD2_SPARE", "bidirectional"),
    ("84", "PD3_SPARE", "bidirectional"), ("85", "PD4_SPARE", "bidirectional"), ("97", "PE0_SPARE", "bidirectional"), ("98", "PE1_SPARE", "bidirectional"),
]
sym_blocks.append(make_ic_symbol("STM32H743VIT6", "U", mcu_left, mcu_right, mcu_top, mcu_bot, cat="mcu", min_w=43.18, sub_label="480 MHz Cortex-M7 | LQFP-100"))

sym_blocks.append(make_ic_symbol("LM76003RNPR", "U",
    [("3", "EN", "input"), ("4", "RT", "input"), ("5", "SS", "passive"), ("15", "FPWM", "input")],
    [("10", "SW1", "passive"), ("11", "SW2", "passive"), ("12", "BOOT", "passive"), ("13", "FB", "input"), ("14", "PGOOD", "output")],
    top_pins=[("1", "VIN1", "power_in"), ("2", "VIN2", "power_in"), ("6", "BIAS", "power_in"), ("7", "VCC", "power_out")],
    bottom_pins=[("31", "PGND_EP", "power_in")],
    cat="power", min_w=25.4, sub_label="3.5-60V 3.5A Sync Buck"))

sym_blocks.append(make_ic_symbol("LM5176RHFR", "U",
    [("1", "EN_UVLO", "input"), ("2", "DITH", "passive"), ("3", "RT_SYNC", "input"), ("4", "SLOPE", "passive"),
     ("5", "SS", "passive"), ("6", "COMP", "passive"), ("8", "FB", "input"), ("9", "VOSNS", "input"),
     ("10", "ISNS+", "input"), ("11", "ISNS-", "input"), ("14", "CS", "input"), ("13", "CSG", "input")],
    [("24", "HDRV1", "output"), ("23", "BOOT1", "passive"), ("25", "SW1", "passive"), ("22", "LDRV1", "output"),
     ("17", "HDRV2", "output"), ("18", "BOOT2", "passive"), ("16", "SW2", "passive"), ("19", "LDRV2", "output"),
     ("12", "PGOOD", "output")],
    top_pins=[("27", "VIN", "power_in"), ("28", "VISNS", "input"), ("21", "BIAS", "power_in"), ("20", "VCC", "power_out")],
    bottom_pins=[("15", "PGND", "power_in"), ("7", "AGND", "power_in"), ("29", "EP_GND", "power_in")],
    cat="power", min_w=27.94, sub_label="55V 4-Sw Sync Buck-Boost"))

sym_blocks.append(make_ic_symbol("TLV62569DBVR", "U",
    [("1", "EN", "input")], [("3", "SW", "power_out"), ("5", "FB", "input")],
    top_pins=[("4", "VIN", "power_in")], bottom_pins=[("2", "GND", "power_in")],
    cat="power", min_w=17.78, sub_label="2A 95% Sync Buck"))

sym_blocks.append(make_ic_symbol("LP5907MFX-3.3", "U",
    [("3", "EN", "input")], [("5", "OUT", "power_out"), ("4", "NC", "no_connect")],
    top_pins=[("1", "IN", "power_in")], bottom_pins=[("2", "GND", "power_in")],
    cat="power", min_w=17.78, sub_label="Ultra-Low-Noise LDO"))

sym_blocks.append(make_ic_symbol("TPS259520DSGR", "U",
    [("3", "EN_UVLO", "input"), ("4", "OVP", "input")],
    [("2", "OUT", "power_out"), ("5", "ILM", "passive"), ("6", "FLT", "output")],
    top_pins=[("1", "IN", "power_in")], bottom_pins=[("7", "GND", "power_in")],
    cat="video", min_w=20.32, sub_label="4A eFuse (+9V_VTX)"))

sym_blocks.append(make_ic_symbol("TPS2553DBVR-1", "U",
    [("3", "EN", "input")], [("6", "OUT", "power_out"), ("5", "ILIM", "passive"), ("4", "FAULT", "output")],
    top_pins=[("1", "IN", "power_in")], bottom_pins=[("2", "GND", "power_in")],
    cat="video", min_w=20.32, sub_label="1.5A Cur-Lim SW"))

sym_blocks.append(make_ic_symbol("ICM-42688-P", "U",
    [("12", "AP_CS", "input"), ("13", "AP_SCLK", "input"), ("14", "AP_SDI", "input")],
    [("1", "AP_SDO", "tri_state"), ("4", "INT1", "output"), ("9", "INT2", "output")],
    top_pins=[("8", "VDD", "power_in"), ("5", "VDDIO", "power_in")],
    bottom_pins=[("6", "GND", "power_in"), ("7", "RESV_GND", "power_in")],
    cat="sensor", min_w=22.86, sub_label="6-Axis MEMS IMU"))

sym_blocks.append(make_ic_symbol("BMP390", "U",
    [("6", "CSB_I2C", "input"), ("5", "SDO_ADDR", "input")],
    [("2", "SCK", "input"), ("4", "SDA", "bidirectional"), ("7", "INT", "output")],
    top_pins=[("10", "VDD", "power_in"), ("1", "VDDIO", "power_in")],
    bottom_pins=[("3", "VSS", "power_in"), ("8", "GND1", "power_in"), ("9", "GND2", "power_in")],
    cat="sensor", min_w=20.32, sub_label="Barometer (0x76)"))

sym_blocks.append(make_ic_symbol("W25Q256JVEIQ", "U",
    [("1", "CS", "input"), ("6", "CLK", "input"), ("5", "DI_IO0", "bidirectional")],
    [("2", "DO_IO1", "bidirectional"), ("3", "WP_IO2", "input"), ("7", "HOLD_IO3", "input")],
    top_pins=[("8", "VCC", "power_in")], bottom_pins=[("4", "GND", "power_in"), ("9", "EP_GND", "power_in")],
    cat="sensor", min_w=20.32, sub_label="32MB SPI NOR Flash"))

sym_blocks.append(make_ic_symbol("AT7456E", "U",
    [("8", "CS", "input"), ("9", "SCLK", "input"), ("10", "SDIN", "input"), ("11", "SDOUT", "output"),
     ("22", "VIN", "input"), ("6", "XIN", "input"), ("7", "XOUT", "output"), ("12", "RESET", "input")],
    [("19", "VOUT", "output"), ("16", "LOS", "output"), ("17", "VSYNC", "output"), ("18", "HSYNC", "output"), ("24", "SAG", "passive"), ("26", "VSYNC_EXT", "passive")],
    top_pins=[("2", "AVDD", "power_in"), ("15", "DVDD", "power_in"), ("25", "PVDD", "power_in")],
    bottom_pins=[("1", "AGND", "power_in"), ("14", "DGND", "power_in"), ("28", "PGND", "power_in"), ("29", "EP_GND", "power_in")],
    cat="video", min_w=25.4, sub_label="Analog OSD (MAX7456)"))

sym_blocks.append(make_ic_symbol("MCP2562FD-E/SN", "U",
    [("1", "TXD", "input"), ("4", "RXD", "output"), ("8", "STBY", "input")],
    [("7", "CANH", "bidirectional"), ("6", "CANL", "bidirectional")],
    top_pins=[("3", "VDD_5V", "power_in"), ("5", "VIO_3V3", "power_in")],
    bottom_pins=[("2", "VSS", "power_in")],
    cat="comm", min_w=22.86, sub_label="8Mbps CAN FD / DroneCAN"))

sym_blocks.append(make_ic_symbol("USBLC6-2SC6", "U",
    [("1", "IO1_IN", "bidirectional"), ("3", "IO2_IN", "bidirectional")],
    [("6", "IO1_OUT", "bidirectional"), ("4", "IO2_OUT", "bidirectional")],
    top_pins=[("5", "VBUS", "power_in")], bottom_pins=[("2", "GND", "power_in")],
    cat="comm", min_w=17.78, sub_label="USB ESD"))

sym_blocks.append(make_ic_symbol("PESD2CAN", "D",
    [("1", "CANH", "passive"), ("2", "CANL", "passive")], [("3", "GND", "power_in")],
    cat="comm", min_w=15.24, sub_label="CAN ESD"))

sym_blocks.append(make_ic_symbol("CMC_CAN", "L",
    [("1", "IN1", "passive"), ("2", "IN2", "passive")], [("4", "OUT1", "passive"), ("3", "OUT2", "passive")],
    cat="comm", min_w=15.24, sub_label="CAN CMC [OPT]"))

# User-friendly Custom Connector Symbols (exact pin signal names & voltages!)
CONN_SPECS = [
    ("CONN_XT60_VBAT", [("1", "+VBAT (6.0-25.2V)", "passive"), ("2", "GND", "passive")], "power", "2S-6S LiPo Pads"),
    ("CONN_SWD_HDR", [("1", "+3V3", "passive"), ("2", "SWDIO", "passive"), ("3", "SWCLK", "passive"), ("4", "GND", "passive")], "io", "1.27mm 4P Pads"),
    ("CONN_4IN1_ESC", [("1", "+VBAT", "passive"), ("2", "GND", "passive"), ("3", "CURR", "passive"), ("4", "M1", "passive"),
                       ("5", "M2", "passive"), ("6", "M3", "passive"), ("7", "M4", "passive"), ("8", "ESC_TLM (RX4)", "passive")], "io", "JST-SH 1.0mm 8P"),
    ("CONN_AUX_M5_M8", [("1", "M5 (TIM5_CH3)", "passive"), ("2", "M6 (TIM5_CH4)", "passive"), ("3", "M7 (TIM4_CH1)", "passive"), ("4", "M8 (TIM4_CH2)", "passive")], "io", "2.54mm 4P Pads"),
    ("CONN_ELRS_RX", [("1", "+5V", "passive"), ("2", "GND", "passive"), ("3", "TX6 (CRSF)", "passive"), ("4", "RX6 (CRSF)", "passive")], "io", "JST-SH 1.0mm 4P"),
    ("CONN_UART_4P", [("1", "+5V", "passive"), ("2", "TX", "passive"), ("3", "RX", "passive"), ("4", "GND", "passive")], "io", "2.54mm 4P Pads"),
    ("CONN_GPS_MAG", [("1", "+5V", "passive"), ("2", "TX2", "passive"), ("3", "RX2", "passive"), ("4", "SCL1", "passive"), ("5", "SDA1", "passive"), ("6", "GND", "passive")], "io", "JST-GH 1.25mm 6P"),
    ("CONN_I2C_EXP", [("1", "+3V3", "passive"), ("2", "SCL1", "passive"), ("3", "SDA1", "passive"), ("4", "GND", "passive")], "io", "2.54mm 4P Pads"),
    ("CONN_DJI_HD", [("1", "+9V_VTX (2A/3A)", "passive"), ("2", "GND", "passive"), ("3", "TX1 (MSP)", "passive"), ("4", "RX1 (MSP)", "passive"), ("5", "GND", "passive"), ("6", "SBUS (RX6)", "passive")], "video", "JST-SH 1.0mm 6P"),
    ("CONN_CAM_SEL", [("1", "+5V_CAM_SW", "passive"), ("2", "CAM_PWR (OUT)", "passive"), ("3", "+9V_VTX", "passive")], "video", "3P Solder Jumper"),
    ("CONN_CAM1", [("1", "CAM_PWR", "passive"), ("2", "GND", "passive"), ("3", "CAM_VIDEO", "passive")], "video", "JST-SH 1.0mm 3P"),
    ("CONN_ANALOG_VTX", [("1", "+9V_VTX", "passive"), ("2", "GND", "passive"), ("3", "VTX_VIDEO", "passive"), ("4", "SA/Tramp (TX1)", "passive")], "video", "JST-SH 1.0mm 4P"),
    ("CONN_DRONECAN", [("1", "+5V", "passive"), ("2", "CANH", "passive"), ("3", "CANL", "passive"), ("4", "GND", "passive")], "comm", "JST-GH 1.25mm 4P"),
    ("CONN_BUZZER", [("1", "+5V", "passive"), ("2", "BZ- (NMOS)", "passive")], "io", "2.54mm 2P Pads"),
    ("CONN_WS2812B", [("1", "+5V (<=0.6A)", "passive"), ("2", "LED_DATA", "passive"), ("3", "GND", "passive")], "io", "2.54mm 3P Pads"),
    ("CONN_TP_1P", [("1", "TP", "passive")], "io", "1.0mm Test Point"),
    ("CONN_JP_2P", [("1", "1", "passive"), ("2", "2", "passive")], "comm", "2P Solder Jumper"),
]
for cname, cpins, ccat, csub in CONN_SPECS:
    sym_blocks.append(make_ic_symbol(cname, "J", [], cpins, cat=ccat, min_w=20.32 if len(cpins) > 2 else 15.24, sub_label=csub))

sym_blocks.append(make_ic_symbol("USB_C_16P", "J", [],
    [("A4", "VBUS (+5V)", "power_out"), ("A6", "DP1", "bidirectional"), ("A7", "DN1", "bidirectional"),
     ("A5", "CC1", "bidirectional"), ("B5", "CC2", "bidirectional"), ("A1", "GND", "power_in"), ("S1", "SHIELD", "passive")],
    cat="comm", min_w=17.78, sub_label="USB4105 16P"))

with open(os.path.join(LIB_DIR, "DRONE_FC_Rev6.kicad_sym"), "w") as f:
    f.write('(kicad_symbol_lib (version 20241209) (generator "DRONE_FC_Rev6_GA")\n')
    f.write("\n".join(sym_blocks))
    f.write("\n)\n")

# Extract embedded symbol library block
with open(os.path.join(LIB_DIR, "DRONE_FC_Rev6.kicad_sym")) as f:
    raw_lib = f.read()
EMBED_SYMS, cur, depth = [], [], 0
for line in raw_lib.splitlines()[1:-1]:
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

# ==============================================================================
# 3. SHEET BUILDER (WITH HIERARCHICAL PINS & GRAPHITE AURORA ZONES)
# ==============================================================================
BOM_ITEMS = []
PWR_COUNTER = [0]
FLG_COUNTER = [0]

class SheetBuilder:
    def __init__(self, filename, title, sheet_num, total_sheets=17, paper="A3"):
        self.filename = filename
        self.title = title
        self.sheet_num = sheet_num
        self.total_sheets = total_sheets
        self.paper = paper
        self.uuid = uid()
        self.elements = []
        self.hpins = []  # (name, shape, side) for root sheet auto-pin generation

    def text(self, x, y, txt, size=1.27, bold=False, color="24 35 47 1.0"):
        b = " bold" if bold else ""
        self.elements.append(f"""  (text "{txt}" (exclude_from_sim no)
    (at {x:.2f} {y:.2f} 0)
    (effects (font (size {size:.3f} {size:.3f}){b} (color {color})) (justify left))
    (uuid "{uid()}")
  )""")

    def box(self, x1, y1, x2, y2, title=None, cat="graphite"):
        stroke_rgb, fill_rgb = PALETTE[cat]
        self.elements.append(f"""  (rectangle (start {x1:.2f} {y1:.2f}) (end {x2:.2f} {y2:.2f})
    (stroke (width 0.3048) (type dash) (color {stroke_rgb}))
    (fill (type color) (color {fill_rgb}))
    (uuid "{uid()}")
  )""")
        if title:
            self.text(x1 + 2.54, y1 + 3.81, title, size=1.524, bold=True, color=stroke_rgb)

    def wire(self, x1, y1, x2, y2):
        x1, y1, x2, y2 = snap(x1), snap(y1), snap(x2), snap(y2)
        if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
            return
        self.elements.append(f"""  (wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}))
    (stroke (width 0) (type default))
    (uuid "{uid()}")
  )""")

    def glabel(self, x, y, name, angle=0, shape="bidirectional"):
        x, y = snap(x), snap(y)
        just = "right" if angle == 180 else "left"
        self.elements.append(f"""  (global_label "{name}" (shape {shape}) (at {x:.2f} {y:.2f} {angle}) (fields_autoplaced yes)
    (effects (font (size 1.016 1.016)) (justify {just}))
    (uuid "{uid()}")
    (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
  )""")

    def hlabel(self, x, y, name, angle=0, shape="bidirectional"):
        x, y = snap(x), snap(y)
        just = "right" if angle == 180 else "left"
        self.elements.append(f"""  (hierarchical_label "{name}" (shape {shape}) (at {x:.2f} {y:.2f} {angle}) (fields_autoplaced yes)
    (effects (font (size 1.016 1.016) bold) (justify {just}))
    (uuid "{uid()}")
  )""")

    def nc(self, x, y):
        x, y = snap(x), snap(y)
        self.elements.append(f"""  (no_connect (at {x:.2f} {y:.2f}) (uuid "{uid()}"))""")

    def pwr(self, x, y, name):
        x, y = snap(x), snap(y)
        PWR_COUNTER[0] += 1
        self.elements.append(f"""  (symbol (lib_id "DRONE_FC_Rev6:{name}") (at {x:.2f} {y:.2f} 0) (unit 1)
    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)
    (uuid "{uid()}")
    (property "Reference" "#PWR{PWR_COUNTER[0]:03d}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (property "Value" "{name}" (at {x:.2f} {y + (3.0 if name != 'GND' else -3.0):.2f} 0) (effects (font (size 1.016 1.016))))
    (property "Footprint" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (pin "1" (uuid "{uid()}"))
  )""")

    def pwr_flag(self, x, y):
        x, y = snap(x), snap(y)
        FLG_COUNTER[0] += 1
        self.elements.append(f"""  (symbol (lib_id "DRONE_FC_Rev6:PWR_FLAG") (at {x:.2f} {y:.2f} 0) (unit 1)
    (exclude_from_sim no) (in_bom no) (on_board no) (dnp no)
    (uuid "{uid()}")
    (property "Reference" "#FLG{FLG_COUNTER[0]:02d}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (property "Value" "PWR_FLAG" (at {x:.2f} {y + 3.0:.2f} 0) (effects (font (size 1.016 1.016))))
    (property "Footprint" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (pin "1" (uuid "{uid()}"))
  )""")

    def comp(self, lib_sym, ref, val, x, y, fp="", mpn="", mfg="", desc="", lc_url="", angle=0, in_bom=True, dnp=False):
        x, y = snap(x), snap(y)
        sym = SYMBOLS[lib_sym]
        hw, hh = sym.get("half_w", 2.54), sym.get("half_h", 1.27)
        if sym.get("top_pins") or sym.get("bottom_pins"):
            ref_pos = f"(at {x - hw - 1.27:.2f} {y - hh - 1.27:.2f} 0)"
            ref_just = " (justify right)"
            val_pos = f"(at {x + hw + 1.27:.2f} {y + hh + 1.27:.2f} 0)"
            val_just = " (justify left)"
        else:
            ref_pos = f"(at {x:.2f} {y - hh - 1.8:.2f} 0)"
            ref_just = ""
            val_pos = f"(at {x:.2f} {y + hh + 2.2:.2f} 0)"
            val_just = ""
        pin_lines = "\n".join([f'    (pin "{p}" (uuid "{uid()}"))' for p in sym["pins"]])
        self.elements.append(f"""  (symbol (lib_id "DRONE_FC_Rev6:{lib_sym}") (at {x:.2f} {y:.2f} {angle}) (unit 1)
    (exclude_from_sim no) (in_bom {'yes' if in_bom else 'no'}) (on_board yes) (dnp {'yes' if dnp else 'no'})
    (uuid "{uid()}")
    (property "Reference" "{ref}" {ref_pos} (effects (font (size 1.016 1.016) bold){ref_just}))
    (property "Value" "{val}" {val_pos} (effects (font (size 1.016 1.016)){val_just}))
    (property "Footprint" "{fp}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (property "Datasheet" "{lc_url}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
    (property "MPN" "{mpn}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.016 1.016)) hide))
{pin_lines}
  )""")
        if in_bom:
            BOM_ITEMS.append({
                "Ref": ref, "Value": val, "MPN": mpn or val, "Manufacturer": mfg,
                "Footprint": fp, "Description": desc, "DNP": "DNP" if dnp else "", "Sheet": self.filename, "Source": lc_url
            })
        coords = {}
        pitch = 2.54
        if lib_sym in ("R", "C", "L", "FB", "D", "TVS", "LED", "SW_SPST", "XTAL_2P"):
            if angle == 0:
                coords["1"], coords["2"] = (x - 5.08, y), (x + 5.08, y)
            elif angle == 90:
                coords["1"], coords["2"] = (x, y + 5.08), (x, y - 5.08)
            elif angle == 270:
                coords["1"], coords["2"] = (x, y - 5.08), (x, y + 5.08)
        else:
            y0 = hh - pitch
            for i, p in enumerate(sym["left_pins"]):
                coords[str(p[0])] = (x - hw - 2.54, y - (y0 - i * pitch))
            for i, p in enumerate(sym["right_pins"]):
                coords[str(p[0])] = (x + hw + 2.54, y - (y0 - i * pitch))
            x0 = -snap(((len(sym["top_pins"]) - 1) * pitch) / 2) if sym["top_pins"] else 0
            for i, p in enumerate(sym["top_pins"]):
                coords[str(p[0])] = (x + x0 + i * pitch, y - (hh + 2.54))
            x1 = -snap(((len(sym["bottom_pins"]) - 1) * pitch) / 2) if sym["bottom_pins"] else 0
            for i, p in enumerate(sym["bottom_pins"]):
                coords[str(p[0])] = (x + x1 + i * pitch, y + (hh + 2.54))
        return coords

    def wire_ortho(self, x1, y1, x2, y2):
        x1, y1, x2, y2 = snap(x1), snap(y1), snap(x2), snap(y2)
        if x1 == x2 or y1 == y2:
            self.wire(x1, y1, x2, y2)
        else:
            xm = snap((x1 + x2) / 2)
            self.wire(x1, y1, xm, y1)
            self.wire(xm, y1, xm, y2)
            self.wire(xm, y2, x2, y2)

    def wire_glabel(self, px, py, name, side="left", length=5.08, shape="bidirectional"):
        dx = -length if side == "left" else length
        ang = 180 if side == "left" else 0
        self.wire(px, py, px + dx, py)
        self.glabel(px + dx, py, name, angle=ang, shape=shape)

    def wire_pwr(self, px, py, pname, side="up"):
        dx, dy = {"up": (0, -5.08), "down": (0, 5.08), "left": (-3.81, 0), "right": (3.81, 0)}[side]
        self.wire(px, py, px + dx, py + dy)
        self.pwr(px + dx, py + dy, pname)

# ==============================================================================
# 4. BUILD ALL 16 DETAILED CHILD SHEETS
# ==============================================================================
SHEETS = []

# --- SHEET 1: MCU & Core Power ---
s1 = SheetBuilder("01_MCU_Core_Power.kicad_sch", "01. STM32H743VIT6 MCU & Core Power", 1)
s1.box(15.24, 15.24, 396.24, 274.32, "U5: STM32H743VIT6 (LQFP-100, 480 MHz) | Core Decoupling & VDDA Filter", cat="mcu")
u5 = s1.comp("STM32H743VIT6", "U5", "STM32H743VIT6", 198.12, 144.78, "Package_QFP:LQFP-100_14x14mm_P0.5mm",
             "STM32H743VIT6", "STMicroelectronics", "480 MHz Cortex-M7 MCU, 2 MB Flash, 1 MB RAM",
             "https://www.lioncircuits.com/parts/STM32H743VIT6")
for pnum in ["6", "11", "27", "50", "75", "100", "48"]:
    s1.wire_pwr(*u5[pnum], "+3V3", side="up")
for pnum in ["19", "20"]:
    s1.wire_pwr(*u5[pnum], "VDDA", side="up")
for pnum in ["10", "26", "74", "99", "21"]:
    s1.wire_pwr(*u5[pnum], "GND", side="down")
for pnum, ref, dx in [("49", "C10", 0), ("73", "C11", 12.7)]:
    px, py = u5[pnum]
    c = s1.comp("C", ref, "2.2uF/10V", px + 25.4 + dx, py - 10.16, "Capacitor_SMD:C_0603_1608Metric",
                "CL10A225KP8NNNC", "Samsung", "2.2uF VCAP Core LDO Cap", "")
    s1.wire(px, py, px, py - 10.16)
    s1.wire(px, py - 10.16, c["1"][0], c["1"][1])
    s1.wire_pwr(*c["2"], "GND", side="right")

io_left = [
    ("12", "OSC_IN"), ("13", "OSC_OUT"), ("14", "NRST"), ("94", "BOOT0"), ("36", "BOOT1_PB2"),
    ("72", "SWDIO"), ("76", "SWCLK"), ("70", "USB_DM"), ("71", "USB_DP"),
    ("15", "ADC_VBAT"), ("16", "ADC_CURR"), ("17", "ADC_SP1"), ("18", "ADC_SP2"),
    ("29", "SPI1_SCK"), ("30", "SPI1_MISO"), ("88", "SPI1_MOSI"), ("28", "IMU1_CS"), ("32", "IMU1_INT"),
    ("42", "SPI4_SCK"), ("43", "SPI4_MISO"), ("44", "SPI4_MOSI"), ("45", "IMU2_CS"), ("33", "IMU2_INT"),
    ("46", "I2C2_SCL"), ("47", "I2C2_SDA"), ("92", "I2C1_SCL"), ("93", "I2C1_SDA"),
    ("51", "OSD_CS"), ("52", "SPI2_SCK"), ("53", "SPI2_MISO"), ("54", "SPI2_MOSI"),
    ("89", "SPI3_SCK"), ("90", "SPI3_MISO"), ("91", "SPI3_MOSI"), ("62", "FLASH_CS"),
    ("81", "CAN1_RX"), ("82", "CAN1_TX"),
]
for pnum, lname in io_left:
    s1.wire_glabel(*u5[pnum], lname, side="left", length=7.62)

io_right = [
    ("34", "M1_OUT"), ("35", "M2_OUT"), ("22", "M3_OUT"), ("23", "M4_OUT"),
    ("24", "M5_OUT"), ("25", "M6_OUT"), ("59", "M7_OUT"), ("60", "M8_OUT"),
    ("68", "UART1_TX"), ("69", "UART1_RX"), ("86", "UART2_TX"), ("87", "UART2_RX"),
    ("55", "UART3_TX"), ("56", "UART3_RX"), ("96", "UART4_TX"), ("95", "UART4_RX"),
    ("63", "UART6_TX"), ("64", "UART6_RX"), ("38", "UART7_TX"), ("37", "UART7_RX"),
    ("1", "BUZZER_EN"), ("2", "STAT_LED"), ("3", "ACT_LED"), ("40", "VTX_PWR_EN"), ("67", "WS2812B_DATA"),
]
for pnum, lname in io_right:
    s1.wire_glabel(*u5[pnum], lname, side="right", length=7.62)

spare_pins = ["4", "5", "7", "8", "9", "31", "39", "41", "57", "58", "61", "65", "66", "77", "78", "79", "80", "83", "84", "85", "97", "98"]
for pnum in spare_pins:
    s1.wire_glabel(*u5[pnum], SYMBOLS["STM32H743VIT6"]["pins"][pnum][0], side="right", length=7.62)

s1.box(22.86, 236.22, 165.10, 266.70, "VDD Decoupling (100nF x6) & VDDA Ferrite Filter", cat="power")
for i in range(6):
    c = s1.comp("C", f"C{12+i}", "100nF/16V", 35.56 + i * 17.78, 251.46, "Capacitor_SMD:C_0402_1005Metric",
                "CC0402KRX7R7BB104", "Yageo", "100nF MCU VDD Decoupling", "")
    s1.wire_pwr(*c["1"], "+3V3", side="up")
    s1.wire_pwr(*c["2"], "GND", side="down")
fb1 = s1.comp("FB", "FB1", "120R@100MHz", 147.32, 251.46, "Inductor_SMD:L_0603_1608Metric",
              "BLM18PG121SN1D", "Murata", "VDDA Analog Ferrite Bead", "")
s1.wire_pwr(*fb1["1"], "+3V3", side="up")
s1.wire_pwr(*fb1["2"], "VDDA", side="up")
s1.pwr_flag(*fb1["2"])
SHEETS.append(s1)

# --- SHEET 2: Clock, Reset & Boot ---
s2 = SheetBuilder("02_Clock_Reset_Boot.kicad_sch", "02. Clock (8 MHz HSE), Reset & Boot", 2, paper="A4")
s2.box(20.32, 25.40, 132.08, 111.76, "Y1: 8 MHz HSE Crystal (ABM8G)", cat="mcu")
y1 = s2.comp("XTAL_4P", "Y1", "8MHz_10ppm", 76.20, 60.96, "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
             "ABM8G-8.000MHZ-4Y-T3", "Abracon", "8 MHz MCU HSE Crystal", "")
s2.wire_glabel(*y1["1"], "OSC_IN", side="left")
s2.wire_glabel(*y1["3"], "OSC_OUT", side="right")
s2.wire_pwr(*y1["2"], "GND", side="left")
s2.wire_pwr(*y1["4"], "GND", side="right")
c20 = s2.comp("C", "C20", "18pF/50V", 55.88, 91.44, "Capacitor_SMD:C_0402_1005Metric", "CC0402JRNPO9BN180", "Yageo", "HSE Load Cap", "")
c21 = s2.comp("C", "C21", "18pF/50V", 96.52, 91.44, "Capacitor_SMD:C_0402_1005Metric", "CC0402JRNPO9BN180", "Yageo", "HSE Load Cap", "")
s2.wire_glabel(*c20["1"], "OSC_IN", side="left")
s2.wire_pwr(*c20["2"], "GND", side="down")
s2.wire_glabel(*c21["1"], "OSC_OUT", side="left")
s2.wire_pwr(*c21["2"], "GND", side="down")

s2.box(144.78, 25.40, 274.32, 111.76, "NRST & BOOT0 DFU Recovery", cat="mcu")
r1 = s2.comp("R", "R1", "10k", 182.88, 53.34, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "NRST Pull-up", "")
s2.wire_pwr(*r1["1"], "+3V3", side="up")
s2.wire_glabel(*r1["2"], "NRST", side="right")
c22 = s2.comp("C", "C22", "100nF/16V", 182.88, 81.28, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "NRST Filter Cap", "")
s2.wire_glabel(*c22["1"], "NRST", side="left")
s2.wire_pwr(*c22["2"], "GND", side="down")
r2 = s2.comp("R", "R2", "10k", 236.22, 53.34, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "BOOT0 Pull-down", "")
s2.wire_glabel(*r2["1"], "BOOT0", side="left")
s2.wire_pwr(*r2["2"], "GND", side="down")
sw1 = s2.comp("SW_SPST", "SW1", "BOOT_BTN", 236.22, 81.28, "Button_Switch_SMD:SW_SPST_PTS820", "PTS820J20SMTRLFS", "C&K", "DFU Boot Button", "")
s2.wire_pwr(*sw1["1"], "+3V3", side="up")
s2.wire_glabel(*sw1["2"], "BOOT0", side="right")
r24 = s2.comp("R", "R24", "10k", 236.22, 101.60, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "BOOT1 Pull-down", "")
s2.wire_glabel(*r24["1"], "BOOT1_PB2", side="left")
s2.wire_pwr(*r24["2"], "GND", side="down")
SHEETS.append(s2)

# --- SHEET 3: Primary IMU (SPI1) ---
s3 = SheetBuilder("03_Primary_IMU.kicad_sch", "03. Primary IMU (U7 ICM-42688-P #1 on SPI1)", 3, paper="A4")
s3.box(20.32, 25.40, 228.60, 144.78, "U7: ICM-42688-P #1 | Dedicated SPI1 + LP5907 LDO #1 (+3V3_IMU1)", cat="sensor")
u7 = s3.comp("ICM-42688-P", "U7", "ICM-42688-P", 121.92, 78.74, "Sensor_Motion:TDK_LGA-14_2.5x3.0mm_P0.5mm",
             "ICM-42688-P", "TDK InvenSense", "Primary 6-Axis MEMS Gyro/Accel", "https://www.lioncircuits.com/parts/ICM-42688-P")
s3.wire_pwr(*u7["8"], "+3V3_IMU1", side="up")
s3.wire_pwr(*u7["5"], "+3V3_IMU1", side="up")
s3.wire_pwr(*u7["6"], "GND", side="down")
s3.wire_pwr(*u7["7"], "GND", side="down")
s3.wire_glabel(*u7["12"], "IMU1_CS", side="left")
s3.wire_glabel(*u7["13"], "SPI1_SCK", side="left")
s3.wire_glabel(*u7["14"], "SPI1_MOSI", side="left")
s3.wire_glabel(*u7["1"], "SPI1_MISO", side="right")
s3.wire_glabel(*u7["4"], "IMU1_INT", side="right")
s3.nc(*u7["9"])
for idx, (ref, val) in enumerate([("C23", "100nF/16V"), ("C24", "2.2uF/10V")]):
    c = s3.comp("C", ref, val, 60.96 + idx * 30.48, 127.00, "Capacitor_SMD:C_0402_1005Metric",
                "CC0402KRX7R7BB104" if idx == 0 else "CL05A225MQ5NNNC", "Yageo/Samsung", "IMU1 Local Decoupling", "")
    s3.wire_pwr(*c["1"], "+3V3_IMU1", side="up")
    s3.wire_pwr(*c["2"], "GND", side="down")
SHEETS.append(s3)

# --- SHEET 4: Secondary IMU (SPI4) ---
s4 = SheetBuilder("04_Secondary_IMU.kicad_sch", "04. Secondary IMU (U8 ICM-42688-P #2 on SPI4)", 4, paper="A4")
s4.box(20.32, 25.40, 228.60, 144.78, "U8: ICM-42688-P #2 | Dedicated SPI4 (PE12-15) + LP5907 LDO #2 (+3V3_IMU2)", cat="sensor")
u8 = s4.comp("ICM-42688-P", "U8", "ICM-42688-P", 121.92, 78.74, "Sensor_Motion:TDK_LGA-14_2.5x3.0mm_P0.5mm",
             "ICM-42688-P", "TDK InvenSense", "Secondary 6-Axis MEMS Gyro/Accel", "https://www.lioncircuits.com/parts/ICM-42688-P")
s4.wire_pwr(*u8["8"], "+3V3_IMU2", side="up")
s4.wire_pwr(*u8["5"], "+3V3_IMU2", side="up")
s4.wire_pwr(*u8["6"], "GND", side="down")
s4.wire_pwr(*u8["7"], "GND", side="down")
s4.wire_glabel(*u8["12"], "IMU2_CS", side="left")
s4.wire_glabel(*u8["13"], "SPI4_SCK", side="left")
s4.wire_glabel(*u8["14"], "SPI4_MOSI", side="left")
s4.wire_glabel(*u8["1"], "SPI4_MISO", side="right")
s4.wire_glabel(*u8["4"], "IMU2_INT", side="right")
s4.nc(*u8["9"])
for idx, (ref, val) in enumerate([("C25", "100nF/16V"), ("C26", "2.2uF/10V")]):
    c = s4.comp("C", ref, val, 60.96 + idx * 30.48, 127.00, "Capacitor_SMD:C_0402_1005Metric",
                "CC0402KRX7R7BB104" if idx == 0 else "CL05A225MQ5NNNC", "Yageo/Samsung", "IMU2 Local Decoupling", "")
    s4.wire_pwr(*c["1"], "+3V3_IMU2", side="up")
    s4.wire_pwr(*c["2"], "GND", side="down")
SHEETS.append(s4)

# --- SHEET 5: Barometer (BMP390) ---
s5 = SheetBuilder("05_Barometer_Mag.kicad_sch", "05. Baro (BMP390)", 5, paper="A4")
s5.box(20.32, 25.40, 236.22, 144.78, "U9: Bosch BMP390 (I2C2 @ 0x76) | Onboard BMM150 Removed (Ext Mag via J11)", cat="sensor")
u9 = s5.comp("BMP390", "U9", "BMP390", 121.92, 78.74, "Package_LGA:Bosch_LGA-10_2x2mm_P0.5mm",
             "BMP390", "Bosch Sensortec", "Barometric Pressure Sensor (±0.25 m typ)", "")
s5.wire_pwr(*u9["10"], "+3V3_IMU1", side="up")
s5.wire_pwr(*u9["1"], "+3V3_IMU1", side="up")
s5.wire_pwr(*u9["6"], "+3V3_IMU1", side="left")
s5.wire_pwr(*u9["5"], "GND", side="left")
for pnum in ["3", "8", "9"]:
    s5.wire_pwr(*u9[pnum], "GND", side="down")
s5.wire_glabel(*u9["2"], "I2C2_SCL", side="right")
s5.wire_glabel(*u9["4"], "I2C2_SDA", side="right")
s5.nc(*u9["7"])
for idx, (ref, sig) in enumerate([("R3", "I2C2_SCL"), ("R4", "I2C2_SDA")]):
    r = s5.comp("R", ref, "4.7k", 187.96, 55.88 + idx * 17.78, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-074K7L", "Yageo", "I2C2 Pull-Up", "")
    s5.wire_pwr(*r["1"], "+3V3", side="left")
    s5.wire_glabel(*r["2"], sig, side="right")
c27 = s5.comp("C", "C27", "100nF/16V", 60.96, 127.00, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "BMP390 Decoupling", "")
s5.wire_pwr(*c27["1"], "+3V3_IMU1", side="up")
s5.wire_pwr(*c27["2"], "GND", side="down")
SHEETS.append(s5)

# --- SHEET 6: Power Management (Input, 5V/3A, 9V/2A-3A, 3.3V, 2x IMU LDOs) ---
s6 = SheetBuilder("06_Power_Management.kicad_sch", "06. Power Management (2S-6S -> 5V/3A, 9V/2A, 3.3V, IMUs)", 6)

# 6A: Input Protection
s6.box(15.24, 15.24, 144.78, 106.68, "J1 VBAT (2S-6S), SMBJ30A TVS & >=60V Rev-Polarity", cat="power")
j1 = s6.comp("CONN_XT60_VBAT", "J1", "XT60_VBAT", 35.56, 48.26, "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
             "XT60_PADS", "Custom", "2S-6S LiPo Input Pads (6.0-25.2V)", "")
s6.wire_pwr(*j1["2"], "GND", side="right")
s6.pwr_flag(*j1["2"])
d1 = s6.comp("TVS", "D1", "SMBJ30A", 73.66, 48.26, "Diode_SMD:D_SMB", "SMBJ30A", "Littelfuse",
             "30V TVS (48.4V max clamp @ 12.4A)", "https://www.lioncircuits.com/parts/SMBJ30A")
s6.wire_pwr(*d1["1"], "GND", side="left")
s6.wire(j1["1"][0], j1["1"][1], 58.42, 48.26)
s6.wire(58.42, 48.26, 58.42, 35.56)
s6.wire(58.42, 35.56, d1["2"][0], 35.56)
s6.wire(d1["2"][0], 35.56, d1["2"][0], d1["2"][1])
q8 = s6.comp("PMOS_REVPOL", "Q8", "DMP6023LE_60V", 111.76, 48.26, "Package_TO_SOT_SMD:TO-252-2",
             "DMP6023LE-13", "Diodes Inc.", ">=60V Reverse-Polarity P-FET", "")
s6.wire(d1["2"][0], 35.56, q8["1"][0], 35.56)
s6.wire(q8["1"][0], 35.56, q8["1"][0], q8["1"][1])
s6.wire_pwr(*q8["2"], "GND", side="left")
s6.wire_pwr(*q8["3"], "+VBAT", side="right")
s6.pwr_flag(*q8["3"])
for i in range(4):
    c = s6.comp("C", f"C{1+i}", "10uF/63V", 35.56 + i * 25.40, 88.90, "Capacitor_SMD:C_1206_3216Metric",
                "GRM31CR71J106KA12L", "Murata", "10uF 63V X7R Input Bulk Cap", "")
    s6.wire_pwr(*c["1"], "+VBAT", side="up")
    s6.wire_pwr(*c["2"], "GND", side="down")

# 6B: U1 +5V/3A LM76003RNPR (with full BOOT, VCC, RT, SS, FB!)
s6.box(152.40, 15.24, 396.24, 121.92, "U1: +5V / 3.0A Sync Buck (TI LM76003RNPR, 3.5-60V, 500 kHz)", cat="power")
u1 = s6.comp("LM76003RNPR", "U1", "LM76003RNPR", 226.06, 66.04, "Package_DFN_QFN:TI_WQFN-30_6x4mm_P0.5mm",
             "LM76003RNPR", "Texas Instruments", "3.5-60V 3.5A Synchronous Buck Converter", "https://www.lioncircuits.com/parts/LM76003RNPR")
s6.wire_pwr(*u1["1"], "+VBAT", side="up")
s6.wire_pwr(*u1["2"], "+VBAT", side="up")
s6.wire_pwr(*u1["6"], "+5V", side="up")
s6.wire_pwr(*u1["31"], "GND", side="down")
s6.wire_pwr(*u1["3"], "+VBAT", side="left") # EN tied to +VBAT
s6.wire_pwr(*u1["15"], "GND", side="left")  # FPWM=0 (AUTO mode)
s6.nc(*u1["14"]) # PGOOD optional TP
r25 = s6.comp("R", "R25", "24.9k", 180.34, 63.50, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0724K9L", "Yageo", "LM76003 RT 500kHz", "")
s6.wire(u1["4"][0], u1["4"][1], r25["2"][0], r25["2"][1])
s6.wire_pwr(*r25["1"], "GND", side="left")
c31 = s6.comp("C", "C31", "10nF/16V", 180.34, 78.74, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB103", "Yageo", "LM76003 Soft-Start Cap", "")
s6.wire(u1["5"][0], u1["5"][1], c31["2"][0], c31["2"][1])
s6.wire_pwr(*c31["1"], "GND", side="left")
c32 = s6.comp("C", "C32", "1uF/10V", 254.00, 35.56, "Capacitor_SMD:C_0402_1005Metric", "CL05A105KP5NNNC", "Samsung", "LM76003 VCC Cap", "")
s6.wire(u1["7"][0], u1["7"][1], c32["1"][0], c32["1"][1])
s6.wire_pwr(*c32["2"], "GND", side="down")
c33 = s6.comp("C", "C33", "100nF/16V", 266.70, 78.74, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "LM76003 BOOT Cap", "")
s6.wire(u1["12"][0], u1["12"][1], c33["1"][0], c33["1"][1])
s6.wire(c33["2"][0], c33["2"][1], u1["10"][0], u1["10"][1])

l1 = s6.comp("L", "L1", "4.7uH_6.7A", 304.80, 58.42, "Inductor_SMD:L_Coilcraft_XAL5030",
             "XAL5030-472MEC", "Coilcraft", "4.7uH 5.9A RMS / 6.7A Sat Inductor", "https://www.lioncircuits.com/parts/XAL5030-472MEC")
s6.wire(u1["10"][0], u1["10"][1], l1["1"][0], l1["1"][1])
s6.wire(u1["11"][0], u1["11"][1], u1["10"][0], u1["10"][1])
s6.wire_pwr(*l1["2"], "+5V", side="right")
s6.pwr_flag(*l1["2"])
r5 = s6.comp("R", "R5", "40.2k", 304.80, 81.28, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0740K2L", "Yageo", "+5V FB Top (1.0V ref)", "")
r6 = s6.comp("R", "R6", "10k", 304.80, 99.06, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "+5V FB Bot", "")
s6.wire_pwr(*r5["1"], "+5V", side="left")
s6.wire(r5["2"][0], r5["2"][1], u1["13"][0], u1["13"][1])
s6.wire(r6["1"][0], r6["1"][1], r5["2"][0], r5["2"][1])
s6.wire_pwr(*r6["2"], "GND", side="down")
for i in range(2):
    c = s6.comp("C", f"C{5+i}", "22uF/10V", 347.98 + i * 25.40, 88.90, "Capacitor_SMD:C_0805_2012Metric",
                "CL21A226MPQNNNE", "Samsung", "+5V Output Cap", "")
    s6.wire_pwr(*c["1"], "+5V", side="up")
    s6.wire_pwr(*c["2"], "GND", side="down")

# 6C: U2 +9V/2A (3A Peak) LM5176RHFR (with BOOT1/2, VCC, RT, SLOPE, SS, COMP, RSNS 15mR, ISNS)
s6.box(15.24, 129.54, 256.54, 274.32, "U2: +9V / 2A Cont (3A Peak) 4-Sw Buck-Boost (LM5176RHFR + 4x CSD18543Q3AT)", cat="power")
u2 = s6.comp("LM5176RHFR", "U2", "LM5176RHFR", 86.36, 198.12, "Package_DFN_QFN:TI_VQFN-28_5x4mm_P0.5mm",
             "LM5176RHFR", "Texas Instruments", "55V 4-Sw Buck-Boost Controller (VQFN-28 5x4)", "https://www.lioncircuits.com/parts/LM5176RHFR")
s6.wire_pwr(*u2["27"], "+VBAT", side="up")
s6.wire_pwr(*u2["28"], "+VBAT", side="up")
s6.wire_pwr(*u2["21"], "+9V", side="up")
s6.wire_pwr(*u2["1"], "+VBAT", side="left")
s6.wire_pwr(*u2["9"], "+9V", side="left")
s6.wire_pwr(*u2["10"], "+9V", side="left")
s6.wire_pwr(*u2["11"], "+9V", side="left")
for pnum in ["15", "7", "29"]:
    s6.wire_pwr(*u2[pnum], "GND", side="down")
s6.nc(*u2["12"])
s6.wire_pwr(*u2["2"], "GND", side="left") # DITH disabled
r34 = s6.comp("R", "R34", "49.9k", 40.64, 180.34, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0749K9L", "Yageo", "LM5176 RT 400kHz", "")
s6.wire(u2["3"][0], u2["3"][1], r34["2"][0], r34["2"][1])
s6.wire_pwr(*r34["1"], "GND", side="left")
c34 = s6.comp("C", "C34", "100pF/16V", 40.64, 193.04, "Capacitor_SMD:C_0402_1005Metric", "CC0402JRNPO9BN101", "Yageo", "LM5176 SLOPE Cap", "")
s6.wire(u2["4"][0], u2["4"][1], c34["2"][0], c34["2"][1])
s6.wire_pwr(*c34["1"], "GND", side="left")
c35 = s6.comp("C", "C35", "22nF/16V", 40.64, 205.74, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB223", "Yageo", "LM5176 SS Cap", "")
s6.wire(u2["5"][0], u2["5"][1], c35["2"][0], c35["2"][1])
s6.wire_pwr(*c35["1"], "GND", side="left")
r35 = s6.comp("R", "R35", "10k", 40.64, 218.44, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "LM5176 COMP R", "")
c36 = s6.comp("C", "C36", "4.7nF/16V", 25.40, 218.44, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB472", "Yageo", "LM5176 COMP C", "")
s6.wire(u2["6"][0], u2["6"][1], r35["2"][0], r35["2"][1])
s6.wire(r35["1"][0], r35["1"][1], c36["2"][0], c36["2"][1])
s6.wire_pwr(*c36["1"], "GND", side="down")
c37 = s6.comp("C", "C37", "2.2uF/16V", 111.76, 154.94, "Capacitor_SMD:C_0603_1608Metric", "CL10A225KP8NNNC", "Samsung", "LM5176 VCC Cap", "")
s6.wire(u2["20"][0], u2["20"][1], c37["1"][0], c37["1"][1])
s6.wire_pwr(*c37["2"], "GND", side="down")
r7 = s6.comp("R", "R7", "102k", 40.64, 236.22, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-07102KL", "Yageo", "+9V FB Top (0.8V ref)", "")
r8 = s6.comp("R", "R8", "10k", 40.64, 251.46, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "+9V FB Bot", "")
s6.wire_pwr(*r7["1"], "+9V", side="left")
s6.wire(r7["2"][0], r7["2"][1], u2["8"][0], u2["8"][1])
s6.wire(r8["1"][0], r8["1"][1], r7["2"][0], r7["2"][1])
s6.wire_pwr(*r8["2"], "GND", side="down")

q4 = s6.comp("CSD18543Q3AT", "Q4", "CSD18543Q3AT", 154.94, 157.48, "Package_DFN_QFN:TI_VSONP-8_3x3.3mm", "CSD18543Q3AT", "Texas Instruments", "Buck HS 60V FET", "https://www.lioncircuits.com/parts/CSD18543Q3AT")
q5 = s6.comp("CSD18543Q3AT", "Q5", "CSD18543Q3AT", 154.94, 200.66, "Package_DFN_QFN:TI_VSONP-8_3x3.3mm", "CSD18543Q3AT", "Texas Instruments", "Buck LS 60V FET", "https://www.lioncircuits.com/parts/CSD18543Q3AT")
q6 = s6.comp("CSD18543Q3AT", "Q6", "CSD18543Q3AT", 218.44, 157.48, "Package_DFN_QFN:TI_VSONP-8_3x3.3mm", "CSD18543Q3AT", "Texas Instruments", "Boost HS 60V FET", "https://www.lioncircuits.com/parts/CSD18543Q3AT")
q7 = s6.comp("CSD18543Q3AT", "Q7", "CSD18543Q3AT", 218.44, 200.66, "Package_DFN_QFN:TI_VSONP-8_3x3.3mm", "CSD18543Q3AT", "Texas Instruments", "Boost LS 60V FET", "https://www.lioncircuits.com/parts/CSD18543Q3AT")
l2 = s6.comp("L", "L2", "4.7uH_6.7A", 187.96, 177.80, "Inductor_SMD:L_Coilcraft_XAL5030", "XAL5030-472MEC", "Coilcraft", "9V Buck-Boost Inductor", "https://www.lioncircuits.com/parts/XAL5030-472MEC")
c38 = s6.comp("C", "C38", "100nF/25V", 129.54, 180.34, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R8BB104", "Yageo", "LM5176 BOOT1 Cap", "")
c39 = s6.comp("C", "C39", "100nF/25V", 129.54, 218.44, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R8BB104", "Yageo", "LM5176 BOOT2 Cap", "")
r36 = s6.comp("R", "R36", "15mR_1W", 187.96, 241.30, "Resistor_SMD:R_1206_3216Metric", "CSR1206FK15L0", "Stackpole", "LM5176 Low-Side Current Sense", "")

s6.wire_ortho(u2["24"][0], u2["24"][1], q4["4"][0], q4["4"][1])
s6.wire_ortho(u2["22"][0], u2["22"][1], q5["4"][0], q5["4"][1])
s6.wire_ortho(u2["17"][0], u2["17"][1], q6["4"][0], q6["4"][1])
s6.wire_ortho(u2["19"][0], u2["19"][1], q7["4"][0], q7["4"][1])
s6.wire_pwr(*q4["5"], "+VBAT", side="right")
s6.wire_ortho(q4["1"][0], q4["1"][1], l2["1"][0], l2["1"][1])
s6.wire_ortho(q5["5"][0], q5["5"][1], l2["1"][0], l2["1"][1])
s6.wire_ortho(u2["25"][0], u2["25"][1], l2["1"][0], l2["1"][1])
s6.wire_ortho(u2["23"][0], u2["23"][1], c38["1"][0], c38["1"][1])
s6.wire_ortho(c38["2"][0], c38["2"][1], l2["1"][0], l2["1"][1])
s6.wire_ortho(l2["2"][0], l2["2"][1], q7["5"][0], q7["5"][1])
s6.wire_ortho(l2["2"][0], l2["2"][1], q6["1"][0], q6["1"][1])
s6.wire_ortho(u2["16"][0], u2["16"][1], l2["2"][0], l2["2"][1])
s6.wire_ortho(u2["18"][0], u2["18"][1], c39["1"][0], c39["1"][1])
s6.wire_ortho(c39["2"][0], c39["2"][1], l2["2"][0], l2["2"][1])
s6.wire_ortho(q5["1"][0], q5["1"][1], r36["1"][0], r36["1"][1])
s6.wire_ortho(q7["1"][0], q7["1"][1], r36["1"][0], r36["1"][1])
s6.wire_ortho(u2["14"][0], u2["14"][1], r36["1"][0], r36["1"][1])
s6.wire_ortho(u2["13"][0], u2["13"][1], r36["2"][0], r36["2"][1])
s6.wire_pwr(*r36["2"], "GND", side="right")
s6.wire_pwr(*q6["5"], "+9V", side="right")
s6.pwr_flag(*q6["5"])
for q in [q4, q5, q6, q7]:
    for p in ["2", "3", "6", "7", "8"]:
        s6.nc(*q[p])

# 6D: U3 +3V3 Mini-Buck & U14/U15 IMU LDOs
s6.box(264.16, 129.54, 396.24, 274.32, "U3 (+3V3 Sync Mini-Buck) & U14/U15 (Independent IMU LDOs)", cat="power")
u3 = s6.comp("TLV62569DBVR", "U3", "TLV62569DBVR", 302.26, 157.48, "Package_TO_SOT_SMD:SOT-23-5",
             "TLV62569DBVR", "Texas Instruments", "3.3V 2A Sync Mini-Buck (95% eff)", "https://www.lioncircuits.com/parts/TLV62569DBVR")
s6.wire_pwr(*u3["4"], "+5V", side="up")
s6.wire_pwr(*u3["1"], "+5V", side="left")
s6.wire_pwr(*u3["2"], "GND", side="down")
l3 = s6.comp("L", "L3", "2.2uH", 342.90, 154.94, "Inductor_SMD:L_0805_2012Metric", "MLZ2012M2R2HT000", "TDK", "3.3V Buck Inductor", "")
s6.wire(u3["3"][0], u3["3"][1], l3["1"][0], l3["1"][1])
s6.wire_pwr(*l3["2"], "+3V3", side="right")
s6.pwr_flag(*l3["2"])
r9 = s6.comp("R", "R9", "45.3k", 342.90, 175.26, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0745K3L", "Yageo", "3.3V FB Top", "")
r37 = s6.comp("R", "R37", "10k", 368.30, 175.26, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "3.3V FB Bot", "")
s6.wire_pwr(*r9["1"], "+3V3", side="left")
s6.wire(r9["2"][0], r9["2"][1], u3["5"][0], u3["5"][1])
s6.wire(r9["2"][0], r9["2"][1], r37["1"][0], r37["1"][1])
s6.wire_pwr(*r37["2"], "GND", side="right")

u14 = s6.comp("LP5907MFX-3.3", "U14", "LP5907MFX-3.3", 302.26, 210.82, "Package_TO_SOT_SMD:SOT-23-5",
              "LP5907MFX-3.3/NOPB", "Texas Instruments", "IMU1 Ultra-Low-Noise 3.3V LDO", "https://www.lioncircuits.com/parts/LP5907MFX-3.3%2FNOPB")
s6.wire_pwr(*u14["1"], "+5V", side="up")
s6.wire_pwr(*u14["3"], "+5V", side="left")
s6.wire_pwr(*u14["2"], "GND", side="down")
s6.wire_pwr(*u14["5"], "+3V3_IMU1", side="right")
s6.nc(*u14["4"])

u15 = s6.comp("LP5907MFX-3.3", "U15", "LP5907MFX-3.3", 302.26, 248.92, "Package_TO_SOT_SMD:SOT-23-5",
              "LP5907MFX-3.3/NOPB", "Texas Instruments", "IMU2 Ultra-Low-Noise 3.3V LDO", "https://www.lioncircuits.com/parts/LP5907MFX-3.3%2FNOPB")
s6.wire_pwr(*u15["1"], "+5V", side="up")
s6.wire_pwr(*u15["3"], "+5V", side="left")
s6.wire_pwr(*u15["2"], "GND", side="down")
s6.wire_pwr(*u15["5"], "+3V3_IMU2", side="right")
s6.nc(*u15["4"])
SHEETS.append(s6)

# --- SHEET 7: USB-C & SWD ---
s7 = SheetBuilder("07_USBC_Programming.kicad_sch", "07. USB-C (OTG_FS 12 Mbps) & SWD Debug", 7, paper="A4")
s7.box(15.24, 25.40, 195.58, 144.78, "J2: USB-C (USB4105) + USBLC6 ESD + Power-OR", cat="comm")
j2 = s7.comp("USB_C_16P", "J2", "USB4105", 45.72, 78.74, "Connector_USB:USB_C_Receptacle_GCT_USB4105", "USB4105-GF-A", "GCT", "USB-C 16P Receptacle", "")
u6 = s7.comp("USBLC6-2SC6", "U6", "USBLC6-2SC6", 114.30, 73.66, "Package_TO_SOT_SMD:SOT-23-6",
             "USBLC6-2SC6", "STMicroelectronics", "USB ESD Protection", "https://www.lioncircuits.com/parts/USBLC6-2SC6")
s7.wire(j2["A6"][0], j2["A6"][1], u6["1"][0], u6["1"][1])
s7.wire(j2["A7"][0], j2["A7"][1], u6["3"][0], u6["3"][1])
s7.wire(j2["A4"][0], j2["A4"][1], u6["5"][0], u6["5"][1])
s7.wire_pwr(*j2["A1"], "GND", side="right")
s7.wire_pwr(*j2["S1"], "GND", side="right")
s7.wire_pwr(*u6["2"], "GND", side="down")
s7.wire_glabel(*u6["6"], "USB_DP", side="right")
s7.wire_glabel(*u6["4"], "USB_DM", side="right")
d2 = s7.comp("D", "D2", "PMEG6020", 160.02, 48.26, "Diode_SMD:D_SOD-123", "PMEG6020ER", "Nexperia", "USB VBUS Power-OR Schottky", "")
s7.wire_pwr(*d2["1"], "VBUS_5V", side="left")
s7.wire_pwr(*u6["5"], "VBUS_5V", side="up")
s7.wire_pwr(*d2["2"], "+5V", side="right")
for idx, (ref, pin) in enumerate([("R10", "A5"), ("R11", "B5")]):
    r = s7.comp("R", ref, "5.1k", 88.90, 114.30 + idx * 15.24, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-075K1L", "Yageo", "USB-C CC Pulldown", "")
    s7.wire(j2[pin][0], j2[pin][1], r["1"][0], r["1"][1])
    s7.wire_pwr(*r["2"], "GND", side="right")

s7.box(203.20, 25.40, 284.48, 106.68, "J3: SWD Debug Pads", cat="io")
j3 = s7.comp("CONN_SWD_HDR", "J3", "SWD_HDR", 238.76, 66.04, "Connector_PinHeader_1.27mm:PinHeader_1x04_P1.27mm_Vertical",
             "SWD_PADS_4P", "Custom", "4-Pin SWD Debug Pads", "")
s7.wire_pwr(*j3["1"], "+3V3", side="right")
s7.wire_glabel(*j3["2"], "SWDIO", side="right")
s7.wire_glabel(*j3["3"], "SWCLK", side="right")
s7.wire_pwr(*j3["4"], "GND", side="right")
SHEETS.append(s7)

# --- SHEET 8: ESC & 8 Motor Outputs ---
s8 = SheetBuilder("08_ESC_Motors.kicad_sch", "08. 4-in-1 ESC (J5) & Aux Motors M5-M8 (J6)", 8, paper="A4")
s8.box(15.24, 25.40, 162.56, 162.56, "J5: 4-in-1 ESC (JST-SH 8P) + 33R Damping", cat="io")
j5 = s8.comp("CONN_4IN1_ESC", "J5", "4IN1_ESC_8P", 50.80, 91.44, "Connector_JST:JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal",
             "SM08B-SRSS-TB", "JST", "4-in-1 ESC 8-Pin Connector", "")
s8.wire_pwr(*j5["1"], "+VBAT", side="right")
s8.wire_pwr(*j5["2"], "GND", side="right")
s8.wire_glabel(*j5["3"], "ESC_CURR_IN", side="right")
s8.wire_glabel(*j5["8"], "UART4_RX", side="right")
for i in range(4):
    r = s8.comp("R", f"R{26+i}", "33R", 104.14, 71.12 + i * 15.24, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0733RL", "Yageo", "DShot Series Damping", "")
    s8.wire(j5[str(4+i)][0], j5[str(4+i)][1], r["1"][0], r["1"][1])
    s8.wire_glabel(*r["2"], f"M{i+1}_OUT", side="right")

s8.box(170.18, 25.40, 284.48, 127.00, "J6: Aux Motors M5-M8 (DShot/Servo)", cat="io")
j6 = s8.comp("CONN_AUX_M5_M8", "J6", "AUX_M5_M8", 203.20, 76.20, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
             "PADS_1x04", "Custom", "Aux Motor Outputs M5-M8", "")
for i in range(4):
    r = s8.comp("R", f"R{30+i}", "33R", 248.92, 60.96 + i * 12.70, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0733RL", "Yageo", "DShot Series Damping", "")
    s8.wire(j6[str(1+i)][0], j6[str(1+i)][1], r["1"][0], r["1"][1])
    s8.wire_glabel(*r["2"], f"M{i+5}_OUT", side="right")
SHEETS.append(s8)

# --- SHEET 9: UART & Receiver ---
s9 = SheetBuilder("09_UART_Receiver.kicad_sch", "09. ELRS/CRSF Receiver & UART Expansion", 9, paper="A4")
s9.box(15.24, 25.40, 142.24, 106.68, "J12: ELRS / CRSF RX (UART6)", cat="io")
j12 = s9.comp("CONN_ELRS_RX", "J12", "RC_RX_ELRS", 55.88, 66.04, "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
              "SM04B-SRSS-TB", "JST", "ELRS / CRSF Receiver 4-Pin", "")
s9.wire_pwr(*j12["1"], "+5V", side="right")
s9.wire_pwr(*j12["2"], "GND", side="right")
s9.wire_glabel(*j12["3"], "UART6_TX", side="right")
s9.wire_glabel(*j12["4"], "UART6_RX", side="right")

s9.box(152.40, 25.40, 279.40, 106.68, "J13: Telemetry Radio (UART3)", cat="io")
j13 = s9.comp("CONN_UART_4P", "J13", "TELEM_UART3", 193.04, 66.04, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
              "PADS_1x04", "Custom", "Telemetry UART3 Pads", "")
s9.wire_pwr(*j13["1"], "+5V", side="right")
s9.wire_glabel(*j13["2"], "UART3_TX", side="right")
s9.wire_glabel(*j13["3"], "UART3_RX", side="right")
s9.wire_pwr(*j13["4"], "GND", side="right")

s9.box(15.24, 116.84, 142.24, 198.12, "J14: Spare UART7 (SA / Lidar)", cat="io")
j14 = s9.comp("CONN_UART_4P", "J14", "SPARE_UART7", 55.88, 157.48, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
              "PADS_1x04", "Custom", "Spare UART7 Pads", "")
s9.wire_pwr(*j14["1"], "+5V", side="right")
s9.wire_glabel(*j14["2"], "UART7_TX", side="right")
s9.wire_glabel(*j14["3"], "UART7_RX", side="right")
s9.wire_pwr(*j14["4"], "GND", side="right")
SHEETS.append(s9)

# --- SHEET 10: GPS & External Sensors ---
s10 = SheetBuilder("10_GPS_Ext_Sensors.kicad_sch", "10. GPS + Ext Magnetometer (J11) & I2C1 (J15)", 10, paper="A4")
s10.box(15.24, 25.40, 147.32, 127.00, "J11: GPS + External Mag (UART2 + I2C1)", cat="io")
j11 = s10.comp("CONN_GPS_MAG", "J11", "GPS_MAG_6P", 55.88, 76.20, "Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal",
               "SM06B-GHS-TB", "JST", "GPS + Ext Mag 6-Pin JST-GH", "")
s10.wire_pwr(*j11["1"], "+5V", side="right")
s10.wire_glabel(*j11["2"], "UART2_TX", side="right")
s10.wire_glabel(*j11["3"], "UART2_RX", side="right")
s10.wire_glabel(*j11["4"], "I2C1_SCL", side="right")
s10.wire_glabel(*j11["5"], "I2C1_SDA", side="right")
s10.wire_pwr(*j11["6"], "GND", side="right")

s10.box(157.48, 25.40, 284.48, 127.00, "J15: I2C1 Expansion & 4.7k Pull-Ups", cat="io")
j15 = s10.comp("CONN_I2C_EXP", "J15", "I2C1_EXP", 193.04, 76.20, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
               "PADS_1x04", "Custom", "I2C1 Expansion Pads", "")
s10.wire_pwr(*j15["1"], "+3V3", side="right")
s10.wire_glabel(*j15["2"], "I2C1_SCL", side="right")
s10.wire_glabel(*j15["3"], "I2C1_SDA", side="right")
s10.wire_pwr(*j15["4"], "GND", side="right")
for idx, (ref, sig) in enumerate([("R12", "I2C1_SCL"), ("R13", "I2C1_SDA")]):
    r = s10.comp("R", ref, "4.7k", 248.92, 53.34 + idx * 17.78, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-074K7L", "Yageo", "I2C1 Pull-Up", "")
    s10.wire_pwr(*r["1"], "+3V3", side="left")
    s10.wire_glabel(*r["2"], sig, side="right")
SHEETS.append(s10)

# --- SHEET 11: Video, OSD & Hardware-Safe VTX Power ---
s11 = SheetBuilder("11_Video_OSD_VTX_Power.kicad_sch", "11. Video, AT7456E OSD & Safe VTX/Cam Power", 11)
s11.box(15.24, 17.78, 200.66, 119.38, "U16 (+9V_VTX 4A eFuse) & U17 (+5V_CAM_SW 1.5A Switch) — NO VBAT!", cat="video")
u16 = s11.comp("TPS259520DSGR", "U16", "TPS259520DSGR", 66.04, 60.96, "Package_SON:WSON-12_2x2mm_P0.45mm",
               "TPS259520DSGR", "Texas Instruments", "4A eFuse for +9V_VTX (OCP/SCP/Default-OFF)", "")
s11.wire_pwr(*u16["1"], "+9V", side="up")
s11.wire_glabel(*u16["3"], "VTX_PWR_EN", side="left")
s11.wire_pwr(*u16["4"], "GND", side="left")
s11.wire_pwr(*u16["7"], "GND", side="down")
s11.wire_pwr(*u16["2"], "+9V_VTX", side="right")
s11.nc(*u16["6"])
r48 = s11.comp("R", "R48", "100k", 38.10, 88.90, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-07100KL", "Yageo", "VTX_PWR_EN Default-OFF PD", "")
s11.wire_glabel(*r48["1"], "VTX_PWR_EN", side="left")
s11.wire_pwr(*r48["2"], "GND", side="down")
r14 = s11.comp("R", "R14", "470R", 104.14, 88.90, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-07470RL", "Yageo", "U16 ILIM 3.2A Set", "")
s11.wire(u16["5"][0], u16["5"][1], r14["1"][0], r14["1"][1])
s11.wire_pwr(*r14["2"], "GND", side="down")

u17 = s11.comp("TPS2553DBVR-1", "U17", "TPS2553DBVR-1", 154.94, 60.96, "Package_TO_SOT_SMD:SOT-23-6",
               "TPS2553DBVR-1", "Texas Instruments", "1.5A Cur-Lim Switch (+5V_CAM_SW)", "https://www.lioncircuits.com/parts/TPS2553DBVR-1")
s11.wire_pwr(*u17["1"], "+5V", side="up")
s11.wire_pwr(*u17["3"], "+5V", side="left")
s11.wire_pwr(*u17["2"], "GND", side="down")
s11.wire_pwr(*u17["6"], "+5V_CAM_SW", side="right")
s11.nc(*u17["4"])
r15 = s11.comp("R", "R15", "18k", 185.42, 88.90, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0718KL", "Yageo", "U17 1.5A ILIM Set", "")
s11.wire(u17["5"][0], u17["5"][1], r15["1"][0], r15["1"][1])
s11.wire_pwr(*r15["2"], "GND", side="down")

s11.box(15.24, 127.00, 144.78, 223.52, "J10: DJI O3 / O4 Pro / O4 Lite (+9V_VTX Safe!)", cat="video")
j10 = s11.comp("CONN_DJI_HD", "J10", "DJI_HD_VTX_6P", 66.04, 175.26, "Connector_JST:JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal",
               "SM06B-SRSS-TB", "JST", "DJI O3/O4 Pro/O4 Lite 6-Pin (+9V_VTX)", "")
s11.wire_pwr(*j10["1"], "+9V_VTX", side="right")
s11.wire_pwr(*j10["2"], "GND", side="right")
s11.wire_glabel(*j10["3"], "UART1_TX", side="right")
s11.wire_glabel(*j10["4"], "UART1_RX", side="right")
s11.wire_pwr(*j10["5"], "GND", side="right")
s11.wire_glabel(*j10["6"], "UART6_RX", side="right")

s11.box(152.40, 127.00, 266.70, 223.52, "J9 Safe Select, J7 CAM1 & J8 Analog VTX", cat="video")
j9 = s11.comp("CONN_CAM_SEL", "J9", "CAM_PWR_SEL", 180.34, 152.40, "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
              "JUMPER_3P", "Custom", "Hardware-Safe +5V_CAM_SW vs +9V_VTX (No VBAT!)", "")
s11.wire_pwr(*j9["1"], "+5V_CAM_SW", side="right")
s11.wire_glabel(*j9["2"], "CAM_PWR", side="right")
s11.wire_pwr(*j9["3"], "+9V_VTX", side="right")
j7 = s11.comp("CONN_CAM1", "J7", "CAM1_IN", 180.34, 198.12, "Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal",
              "SM03B-SRSS-TB", "JST", "Analog Camera 3-Pin", "")
s11.wire_glabel(*j7["1"], "CAM_PWR", side="right")
s11.wire_pwr(*j7["2"], "GND", side="right")
s11.wire_glabel(*j7["3"], "CAM_VIDEO", side="right")
j8 = s11.comp("CONN_ANALOG_VTX", "J8", "ANALOG_VTX", 233.68, 198.12, "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
              "SM04B-SRSS-TB", "JST", "Analog VTX 4-Pin (+9V_VTX)", "")
s11.wire_pwr(*j8["1"], "+9V_VTX", side="right")
s11.wire_pwr(*j8["2"], "GND", side="right")
s11.wire_glabel(*j8["3"], "VTX_VIDEO", side="right")
s11.wire_glabel(*j8["4"], "UART1_TX", side="right")

s11.box(274.32, 17.78, 396.24, 223.52, "U11: AT7456E Analog OSD (SPI2) + 27 MHz Crystal", cat="video")
u11 = s11.comp("AT7456E", "U11", "AT7456E", 335.28, 104.14, "Package_SO:HTSSOP-28-1EP_4.4x9.7mm_P0.65mm_EP2.85x5.4mm",
               "AT7456E", "Zhongkewei", "Analog OSD IC (MAX7456 compatible)", "")
for pnum in ["2", "15", "25"]:
    s11.wire_pwr(*u11[pnum], "+5V", side="up")
for pnum in ["1", "14", "28", "29"]:
    s11.wire_pwr(*u11[pnum], "GND", side="down")
s11.wire_glabel(*u11["8"], "OSD_CS", side="left")
s11.wire_glabel(*u11["9"], "SPI2_SCK", side="left")
s11.wire_glabel(*u11["10"], "SPI2_MOSI", side="left")
s11.wire_glabel(*u11["11"], "SPI2_MISO", side="left")
s11.wire_glabel(*u11["22"], "CAM_VIDEO", side="left")
s11.wire_glabel(*u11["19"], "VTX_VIDEO", side="right")
s11.wire_pwr(*u11["12"], "+5V", side="left")
for pnum in ["16", "17", "18", "24", "26"]:
    s11.nc(*u11[pnum])
y2 = s11.comp("XTAL_2P", "Y2", "27MHz", 335.28, 195.58, "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
              "ABM8-27.000MHZ-B2-T", "Abracon", "27 MHz OSD Crystal", "")
s11.wire(u11["6"][0], u11["6"][1], y2["1"][0], y2["1"][1])
s11.wire(u11["7"][0], u11["7"][1], y2["2"][0], y2["2"][1])
SHEETS.append(s11)

# --- SHEET 12: Blackbox Flash ---
s12 = SheetBuilder("12_Blackbox_Flash.kicad_sch", "12. Flash (W25Q256)", 12, paper="A4")
s12.box(20.32, 25.40, 228.60, 144.78, "U13: Winbond W25Q256JVEIQ (32 MB) on Dedicated SPI3", cat="sensor")
u13 = s12.comp("W25Q256JVEIQ", "U13", "W25Q256JVEIQ", 121.92, 78.74, "Package_SON:Winbond_WSON-8-1EP_8x6mm_P1.27mm_EP3.4x4.3mm",
               "W25Q256JVEIQ", "Winbond", "256Mbit (32MB) SPI NOR Blackbox Flash", "")
s12.wire_pwr(*u13["8"], "+3V3", side="up")
s12.wire_pwr(*u13["4"], "GND", side="down")
s12.wire_pwr(*u13["9"], "GND", side="down")
s12.wire_glabel(*u13["1"], "FLASH_CS", side="left")
s12.wire_glabel(*u13["6"], "SPI3_SCK", side="left")
s12.wire_glabel(*u13["5"], "SPI3_MOSI", side="left")
s12.wire_glabel(*u13["2"], "SPI3_MISO", side="right")
s12.wire_pwr(*u13["3"], "+3V3", side="right")
s12.wire_pwr(*u13["7"], "+3V3", side="right")
c28 = s12.comp("C", "C28", "100nF/16V", 60.96, 127.00, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "Flash Decoupling", "")
s12.wire_pwr(*c28["1"], "+3V3", side="up")
s12.wire_pwr(*c28["2"], "GND", side="down")
SHEETS.append(s12)

# --- SHEET 13: DroneCAN Interface (MCP2562FD-E/SN + CMC + 120R Jumper + PESD2CAN + TPs) ---
s13 = SheetBuilder("13_CAN_Interface.kicad_sch", "13. DroneCAN (MCP2562FD, 120R Term & ESD)", 13)
s13.box(15.24, 25.40, 381.00, 165.10, "U12: Microchip MCP2562FD-E/SN + L4 CMC [OPT] + JP1 120R Term + PESD2CAN + J16", cat="comm")
u12 = s13.comp("MCP2562FD-E/SN", "U12", "MCP2562FD-E/SN", 91.44, 83.82, "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
               "MCP2562FD-E/SN", "Microchip", "8 Mbps CAN FD / Classical CAN Transceiver", "https://www.lioncircuits.com/parts/MCP2562FD-E%2FSN")
s13.wire_pwr(*u12["3"], "+5V", side="up")
s13.wire_pwr(*u12["5"], "+3V3", side="up")
s13.wire_glabel(*u12["1"], "CAN1_TX", side="left")
s13.wire_glabel(*u12["4"], "CAN1_RX", side="left")
s13.wire_pwr(*u12["2"], "GND", side="down")
r16 = s13.comp("R", "R16", "10k", 45.72, 114.30, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "MCP2562FD STBY Normal Mode PD", "")
s13.wire(u12["8"][0], u12["8"][1], r16["2"][0], r16["2"][1])
s13.wire_pwr(*r16["1"], "GND", side="left")

for idx, (ref, rail, xx) in enumerate([("C40", "+5V", 45.72), ("C41", "+3V3", 68.58)]):
    c = s13.comp("C", ref, "100nF/16V", xx, 144.78, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", f"CAN {rail} Decoupling", "")
    s13.wire_pwr(*c["1"], rail, side="up")
    s13.wire_pwr(*c["2"], "GND", side="down")

l4 = s13.comp("CMC_CAN", "L4", "51uH_CMC_DNP", 147.32, 83.82, "Inductor_SMD:L_CommonMode_Wuerth_WE-SL2",
              "ACT45B-510-2P", "TDK", "Optional CAN Common-Mode Choke", "", dnp=True)
s13.wire(u12["7"][0], u12["7"][1], l4["1"][0], l4["1"][1])
s13.wire(u12["6"][0], u12["6"][1], l4["2"][0], l4["2"][1])

r38 = s13.comp("R", "R38", "120R", 198.12, 114.30, "Resistor_SMD:R_0603_1608Metric", "RC0603FR-07120RL", "Yageo", "CAN 120R Termination", "", angle=90)
jp1 = s13.comp("CONN_JP_2P", "JP1", "TERM_120R", 198.12, 83.82, "Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm", "SJ_2P_OPEN", "Custom", "Selectable 120R Termination Jumper", "")
s13.wire(l4["4"][0], l4["4"][1], jp1["1"][0], jp1["1"][1])
s13.wire(jp1["2"][0], jp1["2"][1], r38["1"][0], r38["1"][1])
s13.wire(l4["3"][0], l4["3"][1], r38["2"][0], l4["3"][1])
s13.wire(r38["2"][0], l4["3"][1], r38["2"][0], r38["2"][1])

d5 = s13.comp("PESD2CAN", "D5", "PESD2CAN", 254.00, 83.82, "Package_TO_SOT_SMD:SOT-23", "PESD2CAN,215", "Nexperia", "Dual CAN ESD Protection", "")
s13.wire(l4["4"][0], l4["4"][1], d5["1"][0], d5["1"][1])
s13.wire(l4["3"][0], l4["3"][1], d5["2"][0], d5["2"][1])
s13.wire_pwr(*d5["3"], "GND", side="right")

j16 = s13.comp("CONN_DRONECAN", "J16", "DRONECAN_4P", 322.58, 83.82, "Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
               "SM04B-GHS-TB", "JST", "Pixhawk DroneCAN 4-Pin Connector", "")
s13.wire_pwr(*j16["1"], "+5V", side="right")
s13.wire(d5["1"][0], d5["1"][1], d5["1"][0], j16["2"][1])
s13.wire(d5["1"][0], j16["2"][1], j16["2"][0], j16["2"][1])
s13.wire(d5["2"][0], d5["2"][1], d5["2"][0], j16["3"][1])
s13.wire(d5["2"][0], j16["3"][1], j16["3"][0], j16["3"][1])
s13.wire_pwr(*j16["4"], "GND", side="right")

tp_canh = s13.comp("CONN_TP_1P", "TP7", "TP_CANH", 254.00, 134.62, "TestPoint:TestPoint_Pad_D1.0mm", "TP_1MM", "Custom", "CANH Test Point", "", in_bom=False)
tp_canl = s13.comp("CONN_TP_1P", "TP8", "TP_CANL", 254.00, 152.40, "TestPoint:TestPoint_Pad_D1.0mm", "TP_1MM", "Custom", "CANL Test Point", "", in_bom=False)
s13.wire_ortho(d5["1"][0], j16["2"][1], tp_canh["1"][0], tp_canh["1"][1])
s13.wire_ortho(d5["2"][0], j16["3"][1], tp_canl["1"][0], tp_canl["1"][1])
SHEETS.append(s13)

# --- SHEET 14: LEDs & Buzzer ---
s14 = SheetBuilder("14_LEDs_Buzzer_Controls.kicad_sch", "14. Status LEDs, WS2812B & Active 5V Buzzer", 14, paper="A4")
s14.box(15.24, 25.40, 147.32, 106.68, "J4: Active 5V Buzzer (Q1 2N7002)", cat="io")
j4 = s14.comp("CONN_BUZZER", "J4", "BUZZER_5V", 114.30, 50.80, "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
              "PADS_1x02", "Custom", "Active 5V Buzzer Pads", "")
s14.wire_pwr(*j4["1"], "+5V", side="right")
q1 = s14.comp("NMOS_3P", "Q1", "2N7002", 71.12, 71.12, "Package_TO_SOT_SMD:SOT-23", "2N7002", "onsemi", "Buzzer Low-Side NMOS", "")
s14.wire(q1["3"][0], q1["3"][1], j4["2"][0], j4["2"][1])
s14.wire_pwr(*q1["2"], "GND", side="down")
r17 = s14.comp("R", "R17", "1k", 43.18, 71.12, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-071KL", "Yageo", "Buzzer Gate R", "")
s14.wire_glabel(*r17["1"], "BUZZER_EN", side="left")
s14.wire(r17["2"][0], r17["2"][1], q1["1"][0], q1["1"][1])

s14.box(154.94, 25.40, 284.48, 106.68, "J19: WS2812B LED Strip (<=0.6A)", cat="io")
j19 = s14.comp("CONN_WS2812B", "J19", "WS2812B_LED", 241.30, 66.04, "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
               "PADS_1x03", "Custom", "WS2812B Addressable LED Pads", "")
s14.wire_pwr(*j19["1"], "+5V", side="right")
r39 = s14.comp("R", "R39", "330R", 190.50, 66.04, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-07330RL", "Yageo", "WS2812B Series R", "")
s14.wire_glabel(*r39["1"], "WS2812B_DATA", side="left")
s14.wire(r39["2"][0], r39["2"][1], j19["2"][0], j19["2"][1])
s14.wire_pwr(*j19["3"], "GND", side="right")

s14.box(15.24, 114.30, 195.58, 198.12, "Status LEDs (LD1 +3V3, LD2 STAT, LD3 ACT)", cat="io")
for idx, (lref, rref, sig, pwr_rail) in enumerate([("LD1", "R18", "PWR_3V3", "+3V3"), ("LD2", "R19", "STAT_LED", None), ("LD3", "R20", "ACT_LED", None)]):
    yy = 134.62 + idx * 20.32
    r = s14.comp("R", rref, "1k", 60.96, yy, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-071KL", "Yageo", "LED Current Limit", "")
    ld = s14.comp("LED", lref, "LED_0603", 101.60, yy, "LED_SMD:LED_0603_1608Metric", "LTST-C190GKT", "Lite-On", "Status LED", "")
    if pwr_rail:
        s14.wire_pwr(*r["1"], pwr_rail, side="left")
    else:
        s14.wire_glabel(*r["1"], sig, side="left")
    s14.wire(r["2"][0], r["2"][1], ld["1"][0], ld["1"][1])
    s14.wire_pwr(*ld["2"], "GND", side="right")
SHEETS.append(s14)

# --- SHEET 15: Battery Voltage & Current Monitoring ---
s15 = SheetBuilder("15_Battery_Current_Mon.kicad_sch", "15. Battery Voltage & Current Monitoring (ADC1)", 15, paper="A4")
s15.box(15.24, 25.40, 147.32, 121.92, "VBAT Divider (25.2V -> 2.86V) -> PC0", cat="power")
r21 = s15.comp("R", "R21", "10k_1%", 55.88, 60.96, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "VBAT Divider Top", "")
r22 = s15.comp("R", "R22", "1.27k_1%", 55.88, 91.44, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-071K27L", "Yageo", "VBAT Divider Bot", "")
s15.wire_pwr(*r21["1"], "+VBAT", side="left")
s15.wire(r21["2"][0], r21["2"][1], r22["1"][0], r22["1"][1])
s15.wire_pwr(*r22["2"], "GND", side="down")
s15.wire_glabel(*r21["2"], "ADC_VBAT", side="right")
c29 = s15.comp("C", "C29", "100nF/16V", 111.76, 81.28, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "VBAT ADC RC Filter", "")
s15.wire_glabel(*c29["1"], "ADC_VBAT", side="left")
s15.wire_pwr(*c29["2"], "GND", side="down")

s15.box(154.94, 25.40, 284.48, 121.92, "ESC Current Sense Filter -> PC1", cat="io")
r23 = s15.comp("R", "R23", "1k", 195.58, 60.96, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-071KL", "Yageo", "Current Sense RC R", "")
s15.wire_glabel(*r23["1"], "ESC_CURR_IN", side="left")
s15.wire_glabel(*r23["2"], "ADC_CURR", side="right")
c30 = s15.comp("C", "C30", "100nF/16V", 243.84, 81.28, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "Current ADC Filter Cap", "")
s15.wire_glabel(*c30["1"], "ADC_CURR", side="left")
s15.wire_pwr(*c30["2"], "GND", side="down")
SHEETS.append(s15)

# --- SHEET 16: Expansion & Test Points ---
s16 = SheetBuilder("16_Expansion_TestPoints.kicad_sch", "16. Production Test Points & Spare GPIOs", 16, paper="A4")
s16.box(15.24, 20.32, 132.08, 162.56, "Production Power & Comms Test Points", cat="io")
tps = [("TP1", "+VBAT", True), ("TP2", "+5V", True), ("TP3", "+9V", True),
       ("TP4", "+3V3", True), ("TP5", "CAN1_TX", False), ("TP6", "CAN1_RX", False)]
for i, (tref, sig, is_p) in enumerate(tps):
    tp = s16.comp("CONN_TP_1P", tref, sig, 50.80, 40.64 + i * 20.32, "TestPoint:TestPoint_Pad_D1.0mm", "TP_1MM", "Custom", f"Test Point {sig}", "", in_bom=False)
    if is_p:
        s16.wire_pwr(*tp["1"], sig, side="right")
    else:
        s16.wire_glabel(*tp["1"], sig, side="right")

s16.box(139.70, 20.32, 284.48, 193.04, "Spare MCU GPIOs (Terminated for Expansion)", cat="mcu")
all_spares = ["ADC_SP1", "ADC_SP2", "UART4_TX"] + [SYMBOLS["STM32H743VIT6"]["pins"][p][0] for p in spare_pins]
for i, sname in enumerate(all_spares):
    col, row = i // 13, i % 13
    xx, yy = 165.10 + col * 63.50, 35.56 + row * 11.43
    s16.glabel(xx, yy, sname, angle=180)
    s16.wire(xx, yy, xx + 5.08, yy)
    s16.nc(xx + 5.08, yy)
SHEETS.append(s16)

for sb in SHEETS:
    txt = f"""(kicad_sch
  (version 20250114)
  (generator "DRONE_FC_Rev6_GA")
  (generator_version "10.0")
  (uuid "{sb.uuid}")
  (paper "{sb.paper}")
  (title_block
    (title "DRONE_FC Rev 6.0 — {sb.title}")
    (date "2026-12-30")
    (rev "6.0")
    (company "GRAPHITE AURORA — DRONE_FC Aerospace Engineering")
    (comment 1 "Sheet {sb.sheet_num:02d} of {sb.total_sheets:02d} | STM32H743VIT6 | 2S-6S (6.0-25.2V) | 36.5x36.5mm (30.5x30.5mm M3)")
  )
  (lib_symbols
{EMBED_LIB_BLOCK}
  )
{chr(10).join(sb.elements)}
)"""
    with open(os.path.join(OUT_DIR, sb.filename), "w") as f:
        f.write(txt)

# ==============================================================================
# 5. ROOT SHEET — GRAPHITE AURORA SYSTEM ARCHITECTURE (5 FUNCTIONAL ZONES)
# ==============================================================================
root_elems = []
def r_rect(x1, y1, x2, y2, stroke, fill, title=None):
    root_elems.append(f"""  (rectangle (start {x1:.2f} {y1:.2f}) (end {x2:.2f} {y2:.2f})
    (stroke (width 0.381) (type dash) (color {stroke}))
    (fill (type color) (color {fill})) (uuid "{uid()}"))""")
    if title:
        root_elems.append(f"""  (text "{title}" (exclude_from_sim no) (at {x1+2.54:.2f} {y1+3.81:.2f} 0)
    (effects (font (size 1.778 1.778) bold (color {stroke})) (justify left)) (uuid "{uid()}"))""")

def r_text(x, y, txt, size=1.27, bold=False, color="24 35 47 1.0"):
    b = " bold" if bold else ""
    root_elems.append(f"""  (text "{txt}" (exclude_from_sim no) (at {x:.2f} {y:.2f} 0)
    (effects (font (size {size:.3f} {size:.3f}){b} (color {color})) (justify left)) (uuid "{uid()}"))""")

def r_wire(x1, y1, x2, y2, color="24 35 47 1.0"):
    root_elems.append(f"""  (polyline (pts (xy {snap(x1):.2f} {snap(y1):.2f}) (xy {snap(x2):.2f} {snap(y2):.2f}))
    (stroke (width 0.3048) (type solid) (color {color})) (uuid "{uid()}"))""")

# Top Project Banner (Graphite #18232F)
root_elems.append(f"""  (rectangle (start 15.24 12.70) (end 406.40 27.94)
    (stroke (width 0.508) (type solid) (color 24 35 47 1.0))
    (fill (type color) (color 24 35 47 1.0)) (uuid "{uid()}"))""")
r_text(20.32, 19.05, "DRONE_FC REV 6.0  |  STM32H743VIT6 PREMIUM FPV FLIGHT CONTROLLER", size=2.286, bold=True, color="242 246 250 1.0")
r_text(20.32, 24.13, "2S-6S LiPo (6.0-25.2V)  |  5V/3A LM76003  |  9V/2A (3A Peak) LM5176  |  Dual ICM-42688-P  |  36.5x36.5mm (30.5x30.5mm M3)  |  GRAPHITE AURORA", size=1.143, bold=False, color="32 185 197 1.0")

# 5 Functional Zones
r_rect(15.24, 33.02, 119.38, 226.06, *PALETTE["power"], "ZONE 1: INPUT, PROTECTION & POWER")
r_rect(124.46, 33.02, 297.18, 99.06, *PALETTE["sensor"], "ZONE 2: SENSORS & BLACKBOX STORAGE")
r_rect(124.46, 104.14, 297.18, 175.26, *PALETTE["mcu"], "ZONE 3: PROCESSING, CLOCK & DEBUG")
r_rect(302.26, 33.02, 406.40, 175.26, *PALETTE["comm"], "ZONE 4: COMMUNICATION & EXPANSION")
r_rect(124.46, 180.34, 406.40, 279.40, *PALETTE["video"], "ZONE 5: VIDEO, OSD, ESC MOTORS & OUTPUTS")

# Project Legend Panel (Bottom Left)
r_rect(15.24, 231.14, 119.38, 279.40, *PALETTE["graphite"], "GRAPHITE AURORA LEGEND & SYSTEM BUSES")
legend_lines = [
    ("POWER RAILS:", "+VBAT (6-25.2V) | +5V (3A) | +9V (2A/3A) | +3V3 | +3V3_IMU1/2", "184 115 14 1.0"),
    ("SENSORS:", "SPI1 -> U7 IMU1 | SPI4 -> U8 IMU2 | I2C2 -> U9 BMP390 | SPI3 -> U13 Flash", "48 135 72 1.0"),
    ("VIDEO / VTX:", "SPI2 -> U11 OSD | PE10 -> U16 TPS259520 (+9V_VTX) | U17 (+5V_CAM_SW)", "185 65 82 1.0"),
    ("COMMS:", "FDCAN1 -> U12 MCP2562FD | UART1->DJI | UART2/I2C1->GPS | UART6->ELRS", "102 82 185 1.0"),
    ("OUTPUTS:", "TIM3/5/4 -> M1-M8 | ADC1 -> VBAT/CURR | USB OTG_FS -> J2 | SWD -> J3", "45 105 180 1.0"),
]
for idx, (k, v, col) in enumerate(legend_lines):
    r_text(17.78, 241.30 + idx * 7.62, f"{k}  {v}", size=0.95, bold=(idx==0), color=col)

# Sheet Block Placement inside the 5 Zones
SHEET_LAYOUT = {
    "06_Power_Management.kicad_sch":     (22.86, 43.18, 88.90, 68.58, "power", "IN: 2S-6S -> OUT: +5V/3A, +9V/2A, +3V3, +3V3_IMU1/2"),
    "15_Battery_Current_Mon.kicad_sch":  (22.86, 121.92, 88.90, 40.64, "power", "VBAT Divider (PC0) & ESC Current Filter (PC1)"),
    "16_Expansion_TestPoints.kicad_sch": (22.86, 172.72, 88.90, 43.18, "io", "TP1-TP6 (+VBAT/+5V/+9V/+3V3/CAN) & Spare GPIOs"),

    "03_Primary_IMU.kicad_sch":          (132.08, 43.18, 45.72, 45.72, "sensor", "U7 ICM-42688-P (SPI1)"),
    "04_Secondary_IMU.kicad_sch":        (182.88, 43.18, 45.72, 45.72, "sensor", "U8 ICM-42688-P (SPI4)"),
    "05_Barometer_Mag.kicad_sch":        (233.68, 43.18, 27.94, 45.72, "sensor", "U9 BMP390 (I2C2)"),
    "12_Blackbox_Flash.kicad_sch":       (266.70, 43.18, 25.40, 45.72, "sensor", "U13 W25Q256 (SPI3)"),

    "01_MCU_Core_Power.kicad_sch":       (132.08, 114.30, 88.90, 50.80, "mcu", "U5 STM32H743VIT6 (480 MHz, LQFP-100)"),
    "02_Clock_Reset_Boot.kicad_sch":     (228.60, 114.30, 60.96, 22.86, "mcu", "8 MHz HSE, NRST, BOOT0/1"),
    "07_USBC_Programming.kicad_sch":     (228.60, 142.24, 60.96, 22.86, "comm", "J2 USB-C + USBLC6 + J3 SWD"),

    "13_CAN_Interface.kicad_sch":        (309.88, 43.18, 88.90, 38.10, "comm", "U12 MCP2562FD + ESD + 120R + J16"),
    "09_UART_Receiver.kicad_sch":        (309.88, 88.90, 88.90, 38.10, "io", "J12 ELRS (UART6), J13/J14 (UART3/7)"),
    "10_GPS_Ext_Sensors.kicad_sch":      (309.88, 134.62, 88.90, 33.02, "io", "J11 GPS+Mag (UART2+I2C1), J15 I2C1"),

    "11_Video_OSD_VTX_Power.kicad_sch":  (132.08, 190.50, 114.30, 78.74, "video", "U11 AT7456E (SPI2), U16 +9V_VTX eFuse, U17 +5V_CAM_SW, J7/J8/J9/J10"),
    "08_ESC_Motors.kicad_sch":           (254.00, 190.50, 71.12, 78.74, "io", "J5 4-in-1 ESC (M1-M4) & J6 Aux (M5-M8)"),
    "14_LEDs_Buzzer_Controls.kicad_sch": (332.74, 190.50, 66.04, 78.74, "io", "J4 5V Buzzer, J19 WS2812B, LD1-LD3"),
}

sheet_blocks = []
for sb in SHEETS:
    sx, sy, sw, sh, cat, note = SHEET_LAYOUT[sb.filename]
    stroke_rgb, fill_rgb = PALETTE[cat]
    sheet_blocks.append(f"""  (sheet (at {sx:.2f} {sy:.2f}) (size {sw:.2f} {sh:.2f}) (fields_autoplaced yes)
    (stroke (width 0.3048) (type solid) (color {stroke_rgb}))
    (fill (color {fill_rgb}))
    (uuid "{sb.uuid}")
    (property "Sheetname" "{sb.title}" (at {sx:.2f} {sy - 1.52:.2f} 0) (effects (font (size 1.143 1.143) bold) (justify left)))
    (property "Sheetfile" "{sb.filename}" (at {sx:.2f} {sy + sh + 2.03:.2f} 0) (effects (font (size 0.95 0.95)) (justify left)))
  )""")
    r_text(sx + 2.54, sy + 5.08, note, size=0.95, bold=False, color="24 35 47 1.0")

# Inter-zone architectural flow arrows / labeled bus lines on root sheet
r_wire(111.76, 78.74, 124.46, 78.74, "184 115 14 1.0")
r_text(113.03, 76.20, "+3V3_IMU1/2", size=0.889, bold=True, color="184 115 14 1.0")
r_wire(111.76, 139.70, 132.08, 139.70, "184 115 14 1.0")
r_text(113.03, 137.16, "+3V3 / +5V", size=0.889, bold=True, color="184 115 14 1.0")
r_wire(154.94, 88.90, 154.94, 114.30, "48 135 72 1.0")
r_text(156.21, 101.60, "SPI1", size=0.889, bold=True, color="48 135 72 1.0")
r_wire(205.74, 88.90, 205.74, 114.30, "48 135 72 1.0")
r_text(207.01, 101.60, "SPI4", size=0.889, bold=True, color="48 135 72 1.0")
r_wire(246.38, 88.90, 246.38, 114.30, "48 135 72 1.0")
r_text(247.65, 101.60, "I2C2", size=0.889, bold=True, color="48 135 72 1.0")
r_wire(279.40, 88.90, 279.40, 114.30, "48 135 72 1.0")
r_text(280.67, 101.60, "SPI3", size=0.889, bold=True, color="48 135 72 1.0")
r_wire(220.98, 139.70, 309.88, 139.70, "102 82 185 1.0")
r_text(297.18, 137.16, "CAN/UART/I2C", size=0.889, bold=True, color="102 82 185 1.0")
r_wire(175.26, 165.10, 175.26, 190.50, "185 65 82 1.0")
r_text(176.53, 177.80, "SPI2 / UART1 / PE10", size=0.889, bold=True, color="185 65 82 1.0")
r_wire(289.56, 165.10, 289.56, 190.50, "45 105 180 1.0")
r_text(290.83, 177.80, "TIM3/4/5 (M1-M8)", size=0.889, bold=True, color="45 105 180 1.0")

root_txt = f"""(kicad_sch
  (version 20250114)
  (generator "DRONE_FC_Rev6_GA")
  (generator_version "10.0")
  (uuid "{uid()}")
  (paper "A3")
  (title_block
    (title "DRONE_FC Rev 6.0 — 00. Main System Architecture (Graphite Aurora)")
    (date "2026-12-30")
    (rev "6.0")
    (company "GRAPHITE AURORA — DRONE_FC Aerospace Engineering")
    (comment 1 "Root System Overview | STM32H743VIT6 | 2S-6S | 5V/3A + 9V/2A(3A pk) | 36.5x36.5mm")
  )
  (lib_symbols)
{chr(10).join(root_elems)}
{chr(10).join(sheet_blocks)}
)"""
with open(os.path.join(OUT_DIR, "DRONE_FC_Rev6.kicad_sch"), "w") as f:
    f.write(root_txt)

# ==============================================================================
# 6. SYNCHRONIZED BOM CSV
# ==============================================================================
with open(os.path.join(OUT_DIR, "BOM_DRONE_FC_Rev6.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["Ref", "Value", "MPN", "Manufacturer", "Footprint", "Description", "DNP", "Sheet", "Source"])
    w.writeheader()
    w.writerows(BOM_ITEMS)

print(f"Generated {len(SYMBOLS)} Graphite Aurora symbols, 16 child sheets, root architecture, and {len(BOM_ITEMS)} BOM entries.")
