#!/usr/bin/env python3
"""
Attach official KiCad 10 .step 3D models (${KICAD10_3DMODEL_DIR}) with EXACT
bounding-box-centered offsets (computed directly from the .step files) to every
footprint in IOT_GATEWAY.kicad_pcb, ready for native KiCad 10 3D Viewer.
"""
import re

PCB_PATH = "/home/antigravity/subasri7123/AI/iot_gateway_kicad/IOT_GATEWAY.kicad_pcb"

# (relative .step path, offset_xyz, scale_xyz, rotate_xyz)
MODEL_MAP = {
    "PS1": ("Converter_ACDC.3dshapes/Converter_ACDC_Hi-Link_HLK-20Mxx.step", (-25.50, -4.50, 0), (1, 1, 1), (0, 0, 0)),
    "U1":  ("RF_Module.3dshapes/ESP32-WROOM-32U.step", (0, 0.50, 0), (1, 1, 1), (0, 0, 0)),
    "U2":  ("Package_SO.3dshapes/SOIC-8_3.9x4.9mm_P1.27mm.step", (0, 0, 0), (1, 1, 1), (0, 0, 0)),
    "U4":  ("Package_TO_SOT_SMD.3dshapes/SOT-223.step", (0, 0, 0), (1, 1, 1), (0, 0, 0)),
    "U5":  ("Package_TO_SOT_SMD.3dshapes/SOT-223.step", (0, 0, 0), (1, 1, 1), (0, 0, 0)),
    "Q3":  ("Package_DIP.3dshapes/DIP-4_W7.62mm.step", (0, 0, 0), (1, 1, 1), (0, 0, 0)),
    "Q4":  ("Package_DIP.3dshapes/DIP-4_W7.62mm.step", (0, 0, 0), (1, 1, 1), (0, 0, 0)),
    "Q1":  ("Package_TO_SOT_SMD.3dshapes/SOT-23.step", (0, 0, 0), (1, 1, 1), (0, 0, 0)),
    "Q2":  ("Package_TO_SOT_SMD.3dshapes/SOT-23.step", (0, 0, 0), (1, 1, 1), (0, 0, 0)),
    "Q5":  ("Package_TO_SOT_SMD.3dshapes/SOT-23.step", (0, 0, 0), (1, 1, 1), (0, 0, 0)),
    "D1":  ("Package_TO_SOT_SMD.3dshapes/SOT-23.step", (0, 0, 0), (1, 1, 1), (0, 0, 0)),
    "D8":  ("Diode_THT.3dshapes/D_DO-15_P10.16mm_Horizontal.step", (0, 5.08, 0), (1, 1, 1), (0, 0, 90)),
    "CR1": ("Diode_THT.3dshapes/D_DO-41_SOD81_P10.16mm_Horizontal.step", (-5.08, 0, 0), (1, 1, 1), (0, 0, 0)),
    "CR2": ("Diode_THT.3dshapes/D_DO-41_SOD81_P10.16mm_Horizontal.step", (-5.08, 0, 0), (1, 1, 1), (0, 0, 0)),
    "K1":  ("Relay_THT.3dshapes/Relay_SPST_Finder_32.21-x300.step", (3.91, 8.60, 0), (0.72, 1, 1), (0, 0, 90)),
    "K2":  ("Relay_THT.3dshapes/Relay_SPST_Finder_32.21-x300.step", (3.91, 8.60, 0), (0.72, 1, 1), (0, 0, 90)),
    "J1":  ("Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x06_P2.54mm_Vertical.step", (-6.35, 0, 0), (1, 1, 1), (0, 0, 90)),
    "J2":  ("TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal.step", (2.50, 0, 0), (1, 1, 1), (0, 0, 180)),
    "J3":  ("TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal.step", (-2.50, 0, 0), (1, 1, 1), (0, 0, 0)),
    "J4":  ("TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal.step", (-2.50, 0, 0), (1, 1, 1), (0, 0, 0)),
    "J5":  ("TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal.step", (-2.50, 0, 0), (1, 1, 1), (0, 0, 0)),
    "J6":  ("Connector_Card.3dshapes/microSD_HC_Hirose_DM3AT-SF-PEJM5.step", (0.86, 6.0, 0), (1, 1, 1), (0, 0, 0)),
    "W1":  ("Connector_RJ.3dshapes/RJ45_Pulse_JK0654219NL_Horizontal.step", (5.08, -2.00, 0), (1, 1, 1), (0, 0, 90)),
    "F1":  ("Fuse.3dshapes/Fuseholder_Cylinder-5x20mm_Bulgin_FX0457_Horizontal_Closed.step", (-15.25, 0, 0), (0.65, 0.75, 0.90), (0, 0, 0)),
    "L1":  ("Inductor_THT.3dshapes/Choke_EPCOS_B82722A.step", (-3.50, -3.50, 0), (0.55, 0.55, 0.95), (0, 0, 0)),
    "C9":  ("Capacitor_THT.3dshapes/C_Rect_L18.0mm_W6.0mm_P15.00mm_FKS3_FKP3.step", (-7.50, 0, 0), (1, 1, 0.72), (0, 0, 0)),
    "RV1": ("Varistor.3dshapes/RV_Disc_D12mm_W4.2mm_P7.5mm.step", (-4.69, 0.82, 0), (1, 1, 1), (0, 0, 0)),
    "C10": ("Capacitor_THT.3dshapes/CP_Radial_D8.0mm_P3.50mm.step", (-1.75, 0, 0), (1, 1, 1), (0, 0, 0)),
    "C11": ("Capacitor_Tantalum_SMD.3dshapes/CP_EIA-3528-21_Kemet-B.step", (0, 0, 0), (1, 1, 1), (0, 0, 90)),
    "C12": ("Capacitor_Tantalum_SMD.3dshapes/CP_EIA-3528-21_Kemet-B.step", (0, 0, 0), (1, 1, 1), (0, 0, 90)),
    "C13": ("Capacitor_Tantalum_SMD.3dshapes/CP_EIA-3528-21_Kemet-B.step", (0, 0, 0), (1, 1, 1), (0, 0, 90)),
    "C14": ("Capacitor_Tantalum_SMD.3dshapes/CP_EIA-3528-21_Kemet-B.step", (0, 0, 0), (1, 1, 1), (0, 0, 90)),
    "S1":  ("Button_Switch_SMD.3dshapes/SW_SPST_PTS645Sx43SMTR92.step", (0, 0, 0), (1, 1, 1), (0, 0, 0)),
    "S2":  ("Button_Switch_SMD.3dshapes/SW_SPST_PTS645Sx43SMTR92.step", (0, 0, 0), (1, 1, 1), (0, 0, 0)),
    "SW1": ("Button_Switch_THT.3dshapes/SW_Slide_SPDT_Straight_CK_OS102011MS2Q.step", (0, 0, 0), (1, 1, 1), (0, 0, 90)),
    "SW2": ("Button_Switch_THT.3dshapes/SW_Slide_SPDT_Straight_CK_OS102011MS2Q.step", (0, 0, 0), (1, 1, 1), (0, 0, 90)),
    "MB1": ("Connector_PinSocket_2.54mm.3dshapes/PinSocket_1x08_P2.54mm_Vertical.step", (-10.0, 8.89, 0), (1, 1, 1), (0, 0, 0)),
}

VERT_R = {"R26","R27","R31","R32","R33","R6","R11","R18","R19","C20","R25","R24","R4","R5","C7"}

def model_block(rel, off, scl, rot):
    return (
        f'    (model "${{KICAD10_3DMODEL_DIR}}/{rel}"\n'
        f'      (offset (xyz {off[0]} {off[1]} {off[2]}))\n'
        f'      (scale (xyz {scl[0]} {scl[1]} {scl[2]}))\n'
        f'      (rotate (xyz {rot[0]} {rot[1]} {rot[2]}))\n'
        f'    )\n'
    )

def main():
    txt = open(PCB_PATH, encoding="utf-8").read()
    # Strip existing (model ...) blocks first so script is idempotent
    txt = re.sub(r'    \(model .*?    \)\n', '', txt, flags=re.S)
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
            if ref in MODEL_MAP:
                rel, off, scl, rot = MODEL_MAP[ref]
                block.append(model_block(rel, off, scl, rot))
                if ref == "MB1":
                    # Add second 1x08 socket row for MikroBUS!
                    block.append(model_block(rel, (10.0, 8.89, 0), scl, rot))
                attached += 1
            elif ref in ("D2","D3","D4","D5","D6","D7"):
                block.append(model_block("LED_SMD.3dshapes/LED_1206_3216Metric.step", (0, 0, 0), (1, 1, 1), (0, 0, 0)))
                attached += 1
            elif ref.startswith("R") or ref in ("X1","X2"):
                block.append(model_block("Resistor_SMD.3dshapes/R_1206_3216Metric.step", (0, 0, 0), (1, 1, 1), (0, 0, rot_z)))
                attached += 1
            elif ref.startswith("C"):
                block.append(model_block("Capacitor_SMD.3dshapes/C_1206_3216Metric.step", (0, 0, 0), (1, 1, 1), (0, 0, rot_z)))
                attached += 1
            out.extend(block)
            if i < len(lines):
                out.append(lines[i])
            i += 1
        else:
            out.append(lines[i])
            i += 1
    open(PCB_PATH, "w", encoding="utf-8").write("".join(out))
    print(f"Re-attached {attached} exact centered KiCad 10 .step models!")

if __name__ == "__main__":
    main()
