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
        (name "{name}" (effects (font (size 1.27 1.27))))
        (number "{num}" (effects (font (size 1.27 1.27))))
      )"""

def make_ic_symbol(name, ref_prefix, left_pins, right_pins, top_pins=None, bottom_pins=None,
                   cat="mcu", min_w=25.4, sub_label=None):
    top_pins = top_pins or []
    bottom_pins = bottom_pins or []
    pitch = 2.54
    n_lr = max(len(left_pins), len(right_pins), 2)
    n_tb = max(len(top_pins), len(bottom_pins), 0)
    has_tb = bool(top_pins or bottom_pins)
    half_h = max(snap(((n_lr + 1) * pitch) / 2), 13.97 if has_tb else 5.08)
    half_w = max(snap(min_w / 2), snap(((n_tb + 2) * pitch) / 2), 17.78 if has_tb else 10.16)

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
        "sub_label": sub_label,
    }

    return f"""  (symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
    (property "Reference" "{ref_prefix}" (at {-half_w:.2f} {half_h + 3.81:.2f} 0) (effects (font (size 1.27 1.27)) (justify left)))
    (property "Value" "{name}" (at {half_w:.2f} {half_h + 3.81:.2f} 0) (effects (font (size 1.27 1.27)) (justify right)))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "{name}_0_1"
      (rectangle (start {-half_w:.2f} {half_h:.2f}) (end {half_w:.2f} {-half_h:.2f})
        (stroke (width 0.254) (type default))
        (fill (type background))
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
        ty = 3.81
    return f"""  (symbol "{name}" (power) (pin_names (offset 0) hide) (exclude_from_sim no) (in_bom yes) (on_board yes)
    (property "Reference" "#PWR" (at 0 -3.81 0) (effects (font (size 1.27 1.27)) hide))
    (property "Value" "{val}" (at 0 {ty:.3f} 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "{name}_0_1"
{gfx}
    )
    (symbol "{name}_1_1"
      (pin power_in line (at 0 0 90) (length 0)
        (name "{val}" (effects (font (size 1.27 1.27))))
        (number "1" (effects (font (size 1.27 1.27))))
      )
    )
  )"""

def make_pwr_flag():
    SYMBOLS["PWR_FLAG"] = {"is_power": True, "pins": {"1": ("pwr", "power_out")}}
    return """  (symbol "PWR_FLAG" (power) (pin_names (offset 0) hide) (exclude_from_sim no) (in_bom no) (on_board no)
    (property "Reference" "#FLG" (at 0 2.54 0) (effects (font (size 1.27 1.27)) hide))
    (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "PWR_FLAG_0_1"
      (polyline (pts (xy 0 0) (xy 0 2.54) (xy -1.016 1.778) (xy 0 1.016))
        (stroke (width 0.254) (type default)) (fill (type none)))
    )
    (symbol "PWR_FLAG_1_1"
      (pin power_out line (at 0 0 90) (length 0)
        (name "pwr" (effects (font (size 1.27 1.27))))
        (number "1" (effects (font (size 1.27 1.27))))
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
        gfx = """      (arc (start -2.54 0) (mid -1.905 0.889) (end -1.27 0) (stroke (width 0.254) (type default)) (fill (type none)))
      (arc (start -1.27 0) (mid -0.635 0.889) (end 0 0) (stroke (width 0.254) (type default)) (fill (type none)))
      (arc (start 0 0) (mid 0.635 0.889) (end 1.27 0) (stroke (width 0.254) (type default)) (fill (type none)))
      (arc (start 1.27 0) (mid 1.905 0.889) (end 2.54 0) (stroke (width 0.254) (type default)) (fill (type none)))"""
    elif name in ("D", "TVS", "LED"):
        gfx = """      (polyline (pts (xy -1.27 1.27) (xy -1.27 -1.27) (xy 1.27 0) (xy -1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))
      (polyline (pts (xy 1.27 1.27) (xy 1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))
      (polyline (pts (xy -2.54 0) (xy 2.54 0)) (stroke (width 0.2032) (type default)) (fill (type none)))"""
    else:
        gfx = """      (rectangle (start -2.54 1.27) (end 2.54 -1.27) (stroke (width 0.254) (type default)) (fill (type none)))"""
    return f"""  (symbol "{name}" (pin_names (offset 1.016) hide) (exclude_from_sim no) (in_bom yes) (on_board yes)
    (property "Reference" "{ref}" (at 0 2.54 0) (effects (font (size 1.27 1.27))))
    (property "Value" "{name}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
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
sym_blocks.append(make_ic_symbol("STM32H743VIT6", "U", mcu_left, mcu_right, mcu_top, mcu_bot, cat="mcu", min_w=66.04))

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
    sym_blocks.append(make_ic_symbol(cname, "J", [], cpins, cat=ccat, min_w=27.94 if len(cpins) > 2 else 22.86, sub_label=csub))

sym_blocks.append(make_ic_symbol("USB_C_16P", "J", [],
    [("A4", "VBUS (+5V)", "power_out"), ("A6", "DP1", "bidirectional"), ("A7", "DN1", "bidirectional"),
     ("A5", "CC1", "bidirectional"), ("B5", "CC2", "bidirectional"), ("A1", "GND", "power_in"), ("S1", "SHIELD", "passive")],
    cat="comm", min_w=22.86, sub_label="USB4105 16P"))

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
    def __init__(self, filename, title, sheet_num, total_sheets=8, paper="A3"):
        self.filename = filename
        self.title = title
        self.sheet_num = sheet_num
        self.total_sheets = total_sheets
        self.paper = paper
        self.uuid = uid()
        self.elements = []
        self.hpins = []  # (name, shape, side) for root sheet auto-pin generation

    def text(self, x, y, txt, size=1.27, bold=False, color=None):
        b = " bold" if bold else ""
        self.elements.append(f"""  (text "{txt}" (exclude_from_sim no)
    (at {x:.2f} {y:.2f} 0)
    (effects (font (size {size:.3f} {size:.3f}){b}) (justify left))
    (uuid "{uid()}")
  )""")

    def box(self, x1, y1, x2, y2, title=None, cat="graphite"):
        self.elements.append(f"""  (rectangle (start {x1:.2f} {y1:.2f}) (end {x2:.2f} {y2:.2f})
    (stroke (width 0.1524) (type dash))
    (fill (type none))
    (uuid "{uid()}")
  )""")
        if title:
            self.text(x1 + 2.54, y1 + 3.81, title, size=1.524, bold=True)

    def wire(self, x1, y1, x2, y2):
        x1, y1, x2, y2 = snap(x1), snap(y1), snap(x2), snap(y2)
        if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
            return
        self.elements.append(f"""  (wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}))
    (stroke (width 0) (type default))
    (uuid "{uid()}")
  )""")

    def junction(self, x, y):
        x, y = snap(x), snap(y)
        self.elements.append(f"""  (junction (at {x:.2f} {y:.2f}) (diameter 0) (color 0 0 0 0) (uuid "{uid()}"))""")

    def glabel(self, x, y, name, angle=0, shape="bidirectional"):
        x, y = snap(x), snap(y)
        just = "right" if angle == 180 else "left"
        self.elements.append(f"""  (global_label "{name}" (shape {shape}) (at {x:.2f} {y:.2f} {angle}) (fields_autoplaced yes)
    (effects (font (size 1.27 1.27)) (justify {just}))
    (uuid "{uid()}")
    (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
  )""")

    def hlabel(self, x, y, name, angle=0, shape="bidirectional"):
        x, y = snap(x), snap(y)
        just = "right" if angle == 180 else "left"
        self.elements.append(f"""  (hierarchical_label "{name}" (shape {shape}) (at {x:.2f} {y:.2f} {angle}) (fields_autoplaced yes)
    (effects (font (size 1.27 1.27)) (justify {just}))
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
    (property "Reference" "#PWR{PWR_COUNTER[0]:03d}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
    (property "Value" "{name}" (at {x:.2f} {y + (-3.81 if name != 'GND' else 3.81):.2f} 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
    (pin "1" (uuid "{uid()}"))
  )""")

    def pwr_flag(self, x, y):
        x, y = snap(x), snap(y)
        FLG_COUNTER[0] += 1
        self.elements.append(f"""  (symbol (lib_id "DRONE_FC_Rev6:PWR_FLAG") (at {x:.2f} {y:.2f} 0) (unit 1)
    (exclude_from_sim no) (in_bom no) (on_board no) (dnp no)
    (uuid "{uid()}")
    (property "Reference" "#FLG{FLG_COUNTER[0]:02d}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
    (property "Value" "PWR_FLAG" (at {x:.2f} {y - 3.81:.2f} 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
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
            spec_pos = f"(at {x + hw + 1.27:.2f} {y + hh + 3.81:.2f} 0)"
            spec_just = " (justify left)"
        elif lib_sym in ("R", "C", "L", "FB", "D", "TVS", "LED", "SW_SPST", "XTAL_2P") and angle in (90, 270):
            ref_pos = f"(at {x + 2.54:.2f} {y:.2f} 0)"
            ref_just = ""
            val_pos = f"(at {x + 5.08:.2f} {y:.2f} 0)"
            val_just = ""
            spec_pos = f"(at {x + 7.62:.2f} {y:.2f} 0)"
            spec_just = ""
        else:
            ref_pos = f"(at {x:.2f} {y - hh - 2.03:.2f} 0)"
            ref_just = ""
            val_pos = f"(at {x:.2f} {y + hh + 2.29:.2f} 0)"
            val_just = ""
            spec_pos = f"(at {x:.2f} {y + hh + 4.83:.2f} 0)"
            spec_just = ""
        spec_line = ""
        if sym.get("sub_label"):
            spec_line = f'\n    (property "Spec" "{sym["sub_label"]}" {spec_pos} (effects (font (size 1.016 1.016) italic){spec_just}))'
        pin_lines = "\n".join([f'    (pin "{p}" (uuid "{uid()}"))' for p in sym["pins"]])
        self.elements.append(f"""  (symbol (lib_id "DRONE_FC_Rev6:{lib_sym}") (at {x:.2f} {y:.2f} {angle}) (unit 1)
    (exclude_from_sim no) (in_bom {'yes' if in_bom else 'no'}) (on_board yes) (dnp {'yes' if dnp else 'no'})
    (uuid "{uid()}")
    (property "Reference" "{ref}" {ref_pos} (effects (font (size 1.27 1.27)){ref_just}))
    (property "Value" "{val}" {val_pos} (effects (font (size 1.27 1.27)){val_just}))
    (property "Footprint" "{fp}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "{lc_url}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
    (property "MPN" "{mpn}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
    (property "Manufacturer" "{mfg}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
    (property "Description" "{desc}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide)){spec_line}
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
        if side == "up":
            self.wire(px, py, px, py - 5.08)
            self.pwr(px, py - 5.08, pname)
        elif side == "down":
            self.wire(px, py, px, py + 5.08)
            self.pwr(px, py + 5.08, pname)
        elif side == "left":
            self.wire(px, py, px - 5.08, py)
            dy = 5.08 if pname == "GND" else -5.08
            self.wire(px - 5.08, py, px - 5.08, py + dy)
            self.pwr(px - 5.08, py + dy, pname)
        elif side == "right":
            self.wire(px, py, px + 5.08, py)
            dy = 5.08 if pname == "GND" else -5.08
            self.wire(px + 5.08, py, px + 5.08, py + dy)
            self.pwr(px + 5.08, py + dy, pname)

    def bus_pwr(self, pin_coords, pname, side="up", offset=6.35):
        if not pin_coords:
            return
        if len(pin_coords) == 1:
            self.wire_pwr(*pin_coords[0], pname, side=side)
            return
        if side in ("up", "down"):
            by = snap(pin_coords[0][1] - offset) if side == "up" else snap(pin_coords[0][1] + offset)
            xs = sorted(snap(p[0]) for p in pin_coords)
            for px, py in pin_coords:
                self.wire(px, py, px, by)
            self.wire(xs[0], by, xs[-1], by)
            for x in xs[1:-1]:
                self.junction(x, by)
            mid_x = snap((xs[0] + xs[-1]) / 2)
            dy = -5.08 if side == "up" else 5.08
            self.wire(mid_x, by, mid_x, by + dy)
            if xs[0] < mid_x < xs[-1]:
                self.junction(mid_x, by)
            self.pwr(mid_x, by + dy, pname)
        else:
            bx = snap(pin_coords[0][0] - offset) if side == "left" else snap(pin_coords[0][0] + offset)
            ys = sorted(snap(p[1]) for p in pin_coords)
            for px, py in pin_coords:
                self.wire(px, py, bx, py)
            self.wire(bx, ys[0], bx, ys[-1])
            for y in ys[1:-1]:
                self.junction(bx, y)
            dy = 5.08 if pname == "GND" else -5.08
            end_y = ys[-1] if pname == "GND" else ys[0]
            self.wire(bx, end_y, bx, end_y + dy)
            self.pwr(bx, end_y + dy, pname)

    def conn_pwr(self, px, py, pname, is_gnd=False, dx=7.62):
        self.wire(px, py, px + dx, py)
        dy = 5.08 if is_gnd else -5.08
        self.wire(px + dx, py, px + dx, py + dy)
        self.pwr(px + dx, py + dy, pname)

# ==============================================================================
# 4. BUILD COMPACT 8-PAGE SCHEMATICS (7 CHILD SHEETS + 1 ROOT)
# ==============================================================================
from compact_sheets import build_compact_schematics
build_compact_schematics(OUT_DIR, PALETTE, SYMBOLS, BOM_ITEMS, EMBED_LIB_BLOCK, SheetBuilder, snap, uid)
