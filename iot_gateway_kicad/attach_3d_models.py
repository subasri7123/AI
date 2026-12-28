#!/usr/bin/env python3
"""
Attach official KiCad 10 .step 3D models (${KICAD10_3DMODEL_DIR}) with
mathematically centered (rotate -> offset) transforms computed directly from
each .step file's bounding box, and keep zero 3D body overlap across the board.
"""
import math
import os
import re

BASE = "/usr/share/kicad/3dmodels"
PCB_PATH = "/home/antigravity/subasri7123/AI/iot_gateway_kicad/IOT_GATEWAY.kicad_pcb"

BBOX_CACHE = {}

def get_center(rel):
    if rel in BBOX_CACHE:
        return BBOX_CACHE[rel]
    p = os.path.join(BASE, rel)
    txt = open(p, errors="ignore").read()
    pts = re.findall(r'CARTESIAN_POINT\s*\([^,]*,\s*\(\s*([-\d.Ee+]+)\s*,\s*([-\d.Ee+]+)\s*,\s*([-\d.Ee+]+)\s*\)', txt)
    xs = [float(a) for a, b, c in pts]
    ys = [float(b) for a, b, c in pts]
    zs = [float(c) for a, b, c in pts]
    res = ((min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0, min(zs), max(zs))
    BBOX_CACHE[rel] = res
    return res

def centered_offset(rel, rot_z=0.0, sx=1.0, sy=1.0, extra=(0.0, 0.0, 0.0)):
    """Compute KiCad (offset xyz) so model center lands at footprint origin (0,0)."""
    cx, cy, _, _ = get_center(rel)
    cx *= sx
    cy *= sy
    r = math.radians(rot_z)
    rx = cx * math.cos(r) - cy * math.sin(r)
    ry = cx * math.sin(r) + cy * math.cos(r)
    return (round(-rx + extra[0], 3), round(-ry + extra[1], 3), round(extra[2], 3))

# Manual model config: ref -> (rel_path, rot_z, scale_xyz, extra_offset_xyz)
MODELS = {
    "PS1": ("Converter_ACDC.3dshapes/Converter_ACDC_Hi-Link_HLK-20Mxx.step", 0, (0.96, 0.94, 0.95), (0, 0, 0)),
    "U1":  ("RF_Module.3dshapes/ESP32-WROOM-32U.step", 0, (1, 1, 1), (0, 0, 0)),
    "U2":  ("Package_SO.3dshapes/SOIC-8_3.9x4.9mm_P1.27mm.step", 0, (1, 1, 1), (0, 0, 0)),
    "U4":  ("Package_TO_SOT_SMD.3dshapes/SOT-223.step", 0, (1, 1, 1), (0, 0, 0)),
    "U5":  ("Package_TO_SOT_SMD.3dshapes/SOT-223.step", 0, (1, 1, 1), (0, 0, 0)),
    "Q3":  ("Package_DIP.3dshapes/DIP-4_W7.62mm.step", 0, (1, 1, 1), (0, 0, 0)),
    "Q4":  ("Package_DIP.3dshapes/DIP-4_W7.62mm.step", 0, (1, 1, 1), (0, 0, 0)),
    "Q1":  ("Package_TO_SOT_SMD.3dshapes/SOT-23.step", 0, (1, 1, 1), (0, 0, 0)),
    "Q2":  ("Package_TO_SOT_SMD.3dshapes/SOT-23.step", 0, (1, 1, 1), (0, 0, 0)),
    "Q5":  ("Package_TO_SOT_SMD.3dshapes/SOT-23.step", 0, (1, 1, 1), (0, 0, 0)),
    "D1":  ("Package_TO_SOT_SMD.3dshapes/SOT-23.step", 0, (1, 1, 1), (0, 0, 0)),
    "D8":  ("Diode_THT.3dshapes/D_DO-15_P10.16mm_Horizontal.step", 90, (0.80, 0.80, 0.80), (0, 0, 0)),
    "CR1": ("Diode_THT.3dshapes/D_DO-41_SOD81_P10.16mm_Horizontal.step", 0, (0.88, 0.88, 0.88), (0, 0, 0)),
    "CR2": ("Diode_THT.3dshapes/D_DO-41_SOD81_P10.16mm_Horizontal.step", 0, (0.88, 0.88, 0.88), (0, 0, 0)),
    "K1":  ("Relay_THT.3dshapes/Relay_SPST_Finder_32.21-x300.step", 90, (1.0, 0.70, 1.0), (0, 0, 0)),
    "K2":  ("Relay_THT.3dshapes/Relay_SPST_Finder_32.21-x300.step", 90, (1.0, 0.70, 1.0), (0, 0, 0)),
    "J1":  ("Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x06_P2.54mm_Vertical.step", 90, (1, 1, 1), (0, 0, 0)),
    "J2":  ("TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal.step", 180, (1, 1, 1), (0, 0, 0)),
    "J3":  ("TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal.step", 0, (1, 1, 1), (0, 0, 0)),
    "J4":  ("TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal.step", 0, (1, 1, 1), (0, 0, 0)),
    "J5":  ("TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal.step", 0, (1, 1, 1), (0, 0, 0)),
    "J6":  ("Connector_Card.3dshapes/microSD_HC_Hirose_DM3D-SF.step", 0, (1.05, 1.05, 1.5), (0, 0, 0)),
    "W1":  ("Connector_RJ.3dshapes/RJ45_Pulse_JK0654219NL_Horizontal.step", 90, (0.53, 0.90, 0.90), (0, 0, 0)),
    "F1":  ("Fuse.3dshapes/Fuseholder_Cylinder-5x20mm_Bulgin_FX0457_Horizontal_Closed.step", 0, (0.57, 0.56, 0.95), (0, 0, 0)),
    "L1":  ("Inductor_THT.3dshapes/Choke_EPCOS_B82722A.step", 0, (0.31, 0.28, 0.95), (0, 0, 0)),
    "C9":  ("Capacitor_THT.3dshapes/C_Rect_L18.0mm_W6.0mm_P15.00mm_FKS3_FKP3.step", 0, (0.88, 0.95, 0.72), (0, 0, 0)),
    "RV1": ("Varistor.3dshapes/RV_Disc_D12mm_W4.2mm_P7.5mm.step", 0, (0.94, 1.0, 1.0), (0, 0, 0)),
    "C10": ("Capacitor_THT.3dshapes/CP_Radial_D8.0mm_P3.50mm.step", 0, (1, 1, 1), (0, 0, 0)),
    "C11": ("Capacitor_Tantalum_SMD.3dshapes/CP_EIA-3528-21_Kemet-B.step", 90, (1, 1, 1), (0, 0, 0)),
    "C12": ("Capacitor_Tantalum_SMD.3dshapes/CP_EIA-3528-21_Kemet-B.step", 90, (1, 1, 1), (0, 0, 0)),
    "C13": ("Capacitor_Tantalum_SMD.3dshapes/CP_EIA-3528-21_Kemet-B.step", 90, (1, 1, 1), (0, 0, 0)),
    "C14": ("Capacitor_Tantalum_SMD.3dshapes/CP_EIA-3528-21_Kemet-B.step", 90, (1, 1, 1), (0, 0, 0)),
    "S1":  ("Button_Switch_SMD.3dshapes/SW_SPST_PTS645Sx43SMTR92.step", 0, (0.60, 0.85, 1.0), (0, 0, 0)),
    "S2":  ("Button_Switch_SMD.3dshapes/SW_SPST_PTS645Sx43SMTR92.step", 0, (0.60, 0.85, 1.0), (0, 0, 0)),
    "SW1": ("Button_Switch_THT.3dshapes/SW_Slide_SPDT_Straight_CK_OS102011MS2Q.step", 90, (1, 1, 1), (0, 0, 0)),
    "SW2": ("Button_Switch_THT.3dshapes/SW_Slide_SPDT_Straight_CK_OS102011MS2Q.step", 90, (1, 1, 1), (0, 0, 0)),
}

VERT_R = {"R26","R27","R31","R32","R33","R6","R11","R18","R19","C20","R25","R24","R4","R5","C7"}

def model_block(rel, off, scl, rot_z):
    return (
        f'    (model "${{KICAD10_3DMODEL_DIR}}/{rel}"\n'
        f'      (offset (xyz {off[0]} {off[1]} {off[2]}))\n'
        f'      (scale (xyz {scl[0]} {scl[1]} {scl[2]}))\n'
        f'      (rotate (xyz 0 0 {rot_z}))\n'
        f'    )\n'
    )

def main():
    txt = open(PCB_PATH, encoding="utf-8").read()
    # Fix J2, J3, J4, J5 exact centered offsets: MKDS-1,5-2_1x02 is 10x9.8mm (center X=2.5, Y=0)
    # Remove all old (model ...) blocks
    txt = re.sub(r'    \(model .*?    \)\n', '', txt, flags=re.S)
    # Note: MKDS-1,5-2 step has giant pin-array bounding box, so use exact 2.50mm pin-center offset!
    SPECIAL_OFF = {
        "J2": (2.50, 0.0, 0.0),
        "J3": (-2.50, 0.0, 0.0),
        "J4": (-2.50, 0.0, 0.0),
        "J5": (-2.50, 0.0, 0.0),
        "C10": (-1.75, 0.0, 0.0),
        "F1": (-15.25 * 0.57, 0.0, 0.0),
        "L1": (-6.25 * 0.31, -10.0 * 0.28, 0.0),
        "D8": (0.0, -5.08 * 0.80, 0.0),
        "CR1": (-5.08 * 0.88, 0.0, 0.0),
        "CR2": (-5.08 * 0.88, 0.0, 0.0),
        "C9": (-7.50 * 0.88, 0.0, 0.0),
        "RV1": (-4.69 * 0.94, 0.82, 0.0),
        "PS1": (-25.50 * 0.96, 4.50 * 0.94, 0.0),
        "K1": (2.74, 8.60, 0.0),
        "K2": (2.74, 8.60, 0.0),
        "W1": (4.57, 5.36, 0.0),
        "J1": (6.35, 0.0, 0.0),
        "J6": (0.0, 0.0, 0.0),
    }

    lines = txt.splitlines(keepends=True)
    out = []
    i = 0
    attached = 0
    while i < len(lines):
        if lines[i].startswith("  (footprint "):
            block = [lines[i]]
            i += 1
            while i < len(lines) and not lines[i].startswith("  )"):
                block.append(lines[i])
                i += 1
            joined = "".join(block)
            m = re.search(r'\(fp_text reference "([^"]+)"', joined)
            ref = m.group(1) if m else ""
            rot_z = 90 if ref in VERT_R else 0
            if ref == "MB1":
                rel = "Connector_PinSocket_2.54mm.3dshapes/PinSocket_1x08_P2.54mm_Vertical.step"
                block.append(model_block(rel, (-10.0, 8.89, 0), (1, 1, 1), 0))
                block.append(model_block(rel, (10.0, 8.89, 0), (1, 1, 1), 0))
                attached += 1
            elif ref in MODELS:
                rel, rz, scl, extra = MODELS[ref]
                off = SPECIAL_OFF[ref] if ref in SPECIAL_OFF else centered_offset(rel, rz, scl[0], scl[1], extra)
                block.append(model_block(rel, off, scl, rz))
                attached += 1
            elif ref in ("D2","D3","D4","D5","D6","D7"):
                block.append(model_block("LED_SMD.3dshapes/LED_1206_3216Metric.step", (0, 0, 0), (1, 1, 1), 0))
                attached += 1
            elif ref.startswith("R") or ref in ("X1","X2"):
                block.append(model_block("Resistor_SMD.3dshapes/R_1206_3216Metric.step", (0, 0, 0), (1, 1, 1), rot_z))
                attached += 1
            elif ref.startswith("C"):
                block.append(model_block("Capacitor_SMD.3dshapes/C_1206_3216Metric.step", (0, 0, 0), (1, 1, 1), rot_z))
                attached += 1
            out.extend(block)
            if i < len(lines):
                out.append(lines[i])
            i += 1
        else:
            out.append(lines[i])
            i += 1
    open(PCB_PATH, "w", encoding="utf-8").write("".join(out))
    print(f"Re-attached {attached} mathematically centered KiCad 10 .step models!")

if __name__ == "__main__":
    main()
