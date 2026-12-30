#!/usr/bin/env python3
"""
Standard KiCad 8-Page Professional Schematic Builder for DRONE_FC Rev 6.0
- Zero custom colors, 1.27mm (50 mil) standard typography
- Correct .kicad_sch power/GND label Y-offsets & offset PWR_FLAG stubs
- Vertical decoupling capacitors (angle=270, +rail up, GND down)
- Explicit external orthogonal routing around Q4-Q7 / L2 / R36 (zero wires inside symbols)
- Reference-style Root Sheet (photo-8.jpg) with hierarchical sheet pins & green wires
"""
import os
import csv

def build_compact_schematics(OUT_DIR, PALETTE, SYMBOLS, BOM_ITEMS, EMBED_LIB_BLOCK, SheetBuilder, snap, uid):
    SHEETS = []

    def vcap(sb, ref, val, x, y, fp, mpn, mfg, desc, rail):
        c = sb.comp("C", ref, val, x, y, fp, mpn, mfg, desc, "", angle=270)
        sb.wire_pwr(*c["1"], rail, side="up")
        sb.wire_pwr(*c["2"], "GND", side="down")
        return c

    # ==========================================================================
    # SHEET 2 (Child 1): POWER MANAGEMENT (A3)
    # ==========================================================================
    s_pwr = SheetBuilder("01_Power_Management.kicad_sch", "01. Power Management (2S-6S)", 2, total_sheets=8, paper="A3")

    # 1A: Input Protection (Top-Left)
    s_pwr.box(15.24, 15.24, 152.40, 114.30, "1A. VBAT Input (2S-6S), SMBJ30A TVS & >=60V Rev-Polarity")
    j1 = s_pwr.comp("CONN_XT60_VBAT", "J1", "XT60_VBAT", 35.56, 43.18, "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
                    "XT60_PADS", "Custom", "2S-6S LiPo Input Pads (6.0-25.2V)", "")
    s_pwr.conn_pwr(*j1["2"], "GND", is_gnd=True, dx=7.62)
    s_pwr.wire(j1["2"][0] + 7.62, j1["2"][1], j1["2"][0] + 15.24, j1["2"][1])
    s_pwr.pwr_flag(j1["2"][0] + 15.24, j1["2"][1])

    d1 = s_pwr.comp("TVS", "D1", "SMBJ30A", 86.36, 43.18, "Diode_SMD:D_SMB", "SMBJ30A", "Littelfuse",
                    "30V TVS (48.4V max clamp @ 12.4A)", "https://www.lioncircuits.com/parts/SMBJ30A")
    s_pwr.wire_pwr(*d1["1"], "GND", side="left")
    s_pwr.wire(j1["1"][0], j1["1"][1], 66.04, 43.18)
    s_pwr.wire(66.04, 43.18, 66.04, 30.48)
    s_pwr.wire(66.04, 30.48, d1["2"][0], 30.48)
    s_pwr.wire(d1["2"][0], 30.48, d1["2"][0], d1["2"][1])

    q8 = s_pwr.comp("PMOS_REVPOL", "Q8", "DMP6023LE_60V", 121.92, 43.18, "Package_TO_SOT_SMD:TO-252-2",
                    "DMP6023LE-13", "Diodes Inc.", "60V P-MOSFET Reverse-Polarity Protection", "https://www.lioncircuits.com/parts/DMP6023LE-13")
    s_pwr.wire(d1["2"][0], d1["2"][1], q8["1"][0], q8["1"][1])
    s_pwr.wire_pwr(*q8["2"], "GND", side="down")
    s_pwr.conn_pwr(*q8["3"], "+VBAT", is_gnd=False, dx=5.08)
    s_pwr.wire(q8["3"][0] + 5.08, q8["3"][1], q8["3"][0] + 12.70, q8["3"][1])
    s_pwr.pwr_flag(q8["3"][0] + 12.70, q8["3"][1])

    for i in range(4):
        vcap(s_pwr, f"C{1+i}", "10uF/63V", 35.56 + i * 27.94, 88.90, "Capacitor_SMD:C_1206_3216Metric",
             "C3225X7R1J106M250AC", "TDK", "63V Input Bulk Cap", "+VBAT")

    # 1B: U1 +5V/3A LM76003RNPR (Top-Right)
    s_pwr.box(157.48, 15.24, 403.86, 114.30, "1B. +5V / 3.0A Sync Buck (TI LM76003RNPR, 3.5-60V, 500 kHz)")
    u1 = s_pwr.comp("LM76003RNPR", "U1", "LM76003RNPR", 233.68, 60.96, "Package_DFN_QFN:TI_WQFN-30_6x4mm_P0.5mm",
                    "LM76003RNPR", "Texas Instruments", "60V 3.5A Synchronous Buck Converter", "https://www.lioncircuits.com/parts/LM76003RNPR")
    s_pwr.bus_pwr([u1["1"], u1["2"]], "+VBAT", side="up", offset=6.35)
    s_pwr.wire_pwr(*u1["3"], "+VBAT", side="left")
    s_pwr.wire_pwr(*u1["15"], "GND", side="left")
    s_pwr.wire_pwr(*u1["31"], "GND", side="down")
    s_pwr.wire_pwr(*u1["6"], "+5V", side="up")
    s_pwr.nc(*u1["14"])
    r25 = s_pwr.comp("R", "R25", "24.9k", 185.42, 58.42, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0724K9L", "Yageo", "LM76003 RT 500kHz", "")
    s_pwr.wire_ortho(u1["4"][0], u1["4"][1], r25["2"][0], r25["2"][1])
    s_pwr.wire_pwr(*r25["1"], "GND", side="left")
    c31 = s_pwr.comp("C", "C31", "10nF/16V", 185.42, 76.20, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB103", "Yageo", "LM76003 SS Cap", "")
    s_pwr.wire_ortho(u1["5"][0], u1["5"][1], c31["2"][0], c31["2"][1])
    s_pwr.wire_pwr(*c31["1"], "GND", side="left")
    c32 = s_pwr.comp("C", "C32", "1uF/10V", 261.62, 30.48, "Capacitor_SMD:C_0402_1005Metric", "CL05A105KP5NNNC", "Samsung", "LM76003 VCC Cap", "")
    s_pwr.wire_ortho(u1["7"][0], u1["7"][1], c32["1"][0], c32["1"][1])
    s_pwr.wire_pwr(*c32["2"], "GND", side="down")
    c33 = s_pwr.comp("C", "C33", "100nF/16V", 274.32, 78.74, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "LM76003 BOOT Cap", "")
    s_pwr.wire_ortho(u1["12"][0], u1["12"][1], c33["1"][0], c33["1"][1])
    s_pwr.wire_ortho(c33["2"][0], c33["2"][1], u1["10"][0], u1["10"][1])
    l1 = s_pwr.comp("L", "L1", "4.7uH_6.7A", 307.34, 53.34, "Inductor_SMD:L_Coilcraft_XAL5030",
                    "XAL5030-472MEC", "Coilcraft", "4.7uH 5.9A RMS / 6.7A Sat Inductor", "https://www.lioncircuits.com/parts/XAL5030-472MEC")
    s_pwr.wire_ortho(u1["10"][0], u1["10"][1], l1["1"][0], l1["1"][1])
    s_pwr.wire(u1["11"][0], u1["11"][1], u1["10"][0], u1["10"][1])
    s_pwr.conn_pwr(*l1["2"], "+5V", is_gnd=False, dx=7.62)
    s_pwr.wire(l1["2"][0] + 7.62, l1["2"][1], l1["2"][0] + 15.24, l1["2"][1])
    s_pwr.pwr_flag(l1["2"][0] + 15.24, l1["2"][1])
    r5 = s_pwr.comp("R", "R5", "40.2k", 307.34, 78.74, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0740K2L", "Yageo", "+5V FB Top (1.0V ref)", "")
    r6 = s_pwr.comp("R", "R6", "10k", 307.34, 96.52, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "+5V FB Bot", "")
    s_pwr.wire_pwr(*r5["1"], "+5V", side="left")
    s_pwr.wire_ortho(r5["2"][0], r5["2"][1], u1["13"][0], u1["13"][1])
    s_pwr.wire_ortho(r6["1"][0], r6["1"][1], r5["2"][0], r5["2"][1])
    s_pwr.wire_pwr(*r6["2"], "GND", side="down")
    for i in range(2):
        vcap(s_pwr, f"C{5+i}", "22uF/10V", 355.60 + i * 25.40, 86.36, "Capacitor_SMD:C_0805_2012Metric",
             "CL21A226MPQNNNE", "Samsung", "+5V Output Cap", "+5V")

    # 1C: U2 +9V/2A (3A Peak) LM5176RHFR (Bottom-Left) — EXPLICIT EXTERNAL ROUTING
    s_pwr.box(15.24, 119.38, 259.08, 274.32, "1C. +9V / 2A Cont (3A Peak) 4-Sw Buck-Boost (LM5176RHFR + 4x CSD18543Q3AT)")
    u2 = s_pwr.comp("LM5176RHFR", "U2", "LM5176RHFR", 86.36, 187.96, "Package_DFN_QFN:TI_VQFN-28_5x4mm_P0.5mm",
                    "LM5176RHFR", "Texas Instruments", "55V 4-Sw Buck-Boost Controller (VQFN-28 5x4)", "https://www.lioncircuits.com/parts/LM5176RHFR")
    s_pwr.bus_pwr([u2["27"], u2["28"]], "+VBAT", side="up", offset=6.35)
    s_pwr.wire_pwr(*u2["21"], "+9V", side="up")
    s_pwr.wire_pwr(*u2["1"], "+VBAT", side="left")
    s_pwr.bus_pwr([u2["9"], u2["10"], u2["11"]], "+9V", side="left", offset=6.35)
    s_pwr.bus_pwr([u2["15"], u2["7"], u2["29"]], "GND", side="down", offset=6.35)
    s_pwr.nc(*u2["12"])
    s_pwr.wire_pwr(*u2["2"], "GND", side="left")
    r34 = s_pwr.comp("R", "R34", "49.9k", 43.18, 170.18, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0749K9L", "Yageo", "LM5176 RT 400kHz", "")
    s_pwr.wire_ortho(u2["3"][0], u2["3"][1], r34["2"][0], r34["2"][1])
    s_pwr.wire_pwr(*r34["1"], "GND", side="left")
    c34 = s_pwr.comp("C", "C34", "100pF/16V", 43.18, 182.88, "Capacitor_SMD:C_0402_1005Metric", "CC0402JRNPO9BN101", "Yageo", "LM5176 SLOPE Cap", "")
    s_pwr.wire_ortho(u2["4"][0], u2["4"][1], c34["2"][0], c34["2"][1])
    s_pwr.wire_pwr(*c34["1"], "GND", side="left")
    c35 = s_pwr.comp("C", "C35", "22nF/16V", 43.18, 195.58, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB223", "Yageo", "LM5176 SS Cap", "")
    s_pwr.wire_ortho(u2["5"][0], u2["5"][1], c35["2"][0], c35["2"][1])
    s_pwr.wire_pwr(*c35["1"], "GND", side="left")
    r35 = s_pwr.comp("R", "R35", "10k", 43.18, 208.28, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "LM5176 COMP R", "")
    c36 = s_pwr.comp("C", "C36", "4.7nF/16V", 25.40, 208.28, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB472", "Yageo", "LM5176 COMP C", "")
    s_pwr.wire_ortho(u2["6"][0], u2["6"][1], r35["2"][0], r35["2"][1])
    s_pwr.wire(r35["1"][0], r35["1"][1], c36["2"][0], c36["2"][1])
    s_pwr.wire_pwr(*c36["1"], "GND", side="down")
    c37 = s_pwr.comp("C", "C37", "2.2uF/16V", 114.30, 142.24, "Capacitor_SMD:C_0603_1608Metric", "CL10A225KP8NNNC", "Samsung", "LM5176 VCC Cap", "")
    s_pwr.wire_ortho(u2["20"][0], u2["20"][1], c37["1"][0], c37["1"][1])
    s_pwr.wire_pwr(*c37["2"], "GND", side="down")
    r7 = s_pwr.comp("R", "R7", "102k", 43.18, 228.60, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-07102KL", "Yageo", "+9V FB Top (0.8V ref)", "")
    r8 = s_pwr.comp("R", "R8", "10k", 43.18, 248.92, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "+9V FB Bot", "")
    s_pwr.wire_pwr(*r7["1"], "+9V", side="left")
    s_pwr.wire_ortho(r7["2"][0], r7["2"][1], u2["8"][0], u2["8"][1])
    s_pwr.wire_ortho(r8["1"][0], r8["1"][1], r7["2"][0], r7["2"][1])
    s_pwr.wire_pwr(*r8["2"], "GND", side="down")

    # 4 Power FETs + Inductor + BOOT Caps + Current Sense — ZERO wires crossing symbol bodies!
    q4 = s_pwr.comp("CSD18543Q3AT", "Q4", "CSD18543Q3AT", 157.48, 149.86, "Package_DFN_QFN:TI_VSONP-8_3x3.3mm", "CSD18543Q3AT", "Texas Instruments", "Buck HS 60V FET", "https://www.lioncircuits.com/parts/CSD18543Q3AT")
    q5 = s_pwr.comp("CSD18543Q3AT", "Q5", "CSD18543Q3AT", 157.48, 200.66, "Package_DFN_QFN:TI_VSONP-8_3x3.3mm", "CSD18543Q3AT", "Texas Instruments", "Buck LS 60V FET", "https://www.lioncircuits.com/parts/CSD18543Q3AT")
    q6 = s_pwr.comp("CSD18543Q3AT", "Q6", "CSD18543Q3AT", 223.52, 149.86, "Package_DFN_QFN:TI_VSONP-8_3x3.3mm", "CSD18543Q3AT", "Texas Instruments", "Boost HS 60V FET", "https://www.lioncircuits.com/parts/CSD18543Q3AT")
    q7 = s_pwr.comp("CSD18543Q3AT", "Q7", "CSD18543Q3AT", 223.52, 200.66, "Package_DFN_QFN:TI_VSONP-8_3x3.3mm", "CSD18543Q3AT", "Texas Instruments", "Boost LS 60V FET", "https://www.lioncircuits.com/parts/CSD18543Q3AT")
    l2 = s_pwr.comp("L", "L2", "4.7uH_6.7A", 190.50, 175.26, "Inductor_SMD:L_Coilcraft_XAL5030", "XAL5030-472MEC", "Coilcraft", "9V Buck-Boost Inductor", "https://www.lioncircuits.com/parts/XAL5030-472MEC")
    c38 = s_pwr.comp("C", "C38", "100nF/25V", 129.54, 170.18, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R8BB104", "Yageo", "LM5176 BOOT1 Cap", "")
    c39 = s_pwr.comp("C", "C39", "100nF/25V", 129.54, 231.14, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R8BB104", "Yageo", "LM5176 BOOT2 Cap", "")
    r36 = s_pwr.comp("R", "R36", "15mR_1W", 190.50, 254.00, "Resistor_SMD:R_1206_3216Metric", "CSR1206FK15L0", "Stackpole", "LM5176 Low-Side Current Sense", "")

    # Gate drives (outside Q4/Q5 bodies!)
    s_pwr.wire(u2["24"][0], u2["24"][1], 139.70, u2["24"][1])
    s_pwr.wire(139.70, u2["24"][1], 139.70, q4["4"][1])
    s_pwr.wire(139.70, q4["4"][1], q4["4"][0], q4["4"][1])

    s_pwr.wire(u2["22"][0], u2["22"][1], 139.70, u2["22"][1])
    s_pwr.wire(139.70, u2["22"][1], 139.70, q5["4"][1])
    s_pwr.wire(139.70, q5["4"][1], q5["4"][0], q5["4"][1])

    # HDRV2 routed ABOVE Q4 (y=132.08) cleanly to Q6 gate!
    s_pwr.wire(u2["17"][0], u2["17"][1], 134.62, u2["17"][1])
    s_pwr.wire(134.62, u2["17"][1], 134.62, 132.08)
    s_pwr.wire(134.62, 132.08, 205.74, 132.08)
    s_pwr.wire(205.74, 132.08, 205.74, q6["4"][1])
    s_pwr.wire(205.74, q6["4"][1], q6["4"][0], q6["4"][1])

    # LDRV2 routed BELOW Q5 (y=218.44) cleanly to Q7 gate!
    s_pwr.wire(u2["19"][0], u2["19"][1], 137.16, u2["19"][1])
    s_pwr.wire(137.16, u2["19"][1], 137.16, 218.44)
    s_pwr.wire(137.16, 218.44, 205.74, 218.44)
    s_pwr.wire(205.74, 218.44, 205.74, q7["4"][1])
    s_pwr.wire(205.74, q7["4"][1], q7["4"][0], q7["4"][1])

    # +VBAT into Q4 Drain, +9V out of Q6 Drain
    s_pwr.conn_pwr(*q4["5"], "+VBAT", is_gnd=False, dx=5.08)
    s_pwr.conn_pwr(*q6["5"], "+9V", is_gnd=False, dx=5.08)
    s_pwr.wire(q6["5"][0] + 5.08, q6["5"][1], q6["5"][0] + 12.70, q6["5"][1])
    s_pwr.pwr_flag(q6["5"][0] + 12.70, q6["5"][1])

    # SW1 Node (y=175.26..179.07, completely between Q4 and Q5!)
    s_pwr.wire(q4["1"][0], q4["1"][1], 142.24, q4["1"][1])
    s_pwr.wire(142.24, q4["1"][1], 142.24, u2["25"][1])
    s_pwr.wire(142.24, l2["1"][1], l2["1"][0], l2["1"][1])
    s_pwr.junction(142.24, l2["1"][1])
    s_pwr.wire(q5["5"][0], q5["5"][1], 175.26, q5["5"][1])
    s_pwr.wire(175.26, q5["5"][1], 175.26, l2["1"][1])
    s_pwr.junction(175.26, l2["1"][1])
    s_pwr.wire(u2["25"][0], u2["25"][1], 142.24, u2["25"][1])
    s_pwr.wire(u2["23"][0], u2["23"][1], c38["1"][0], c38["1"][1])
    s_pwr.wire(c38["2"][0], c38["2"][1], 142.24, c38["2"][1])
    s_pwr.junction(142.24, c38["2"][1])

    # SW2 Node (y=175.26, completely between Q6 and Q7!)
    s_pwr.wire(q6["1"][0], q6["1"][1], 208.28, q6["1"][1])
    s_pwr.wire(208.28, q6["1"][1], 208.28, l2["2"][1])
    s_pwr.wire(l2["2"][0], l2["2"][1], 208.28, l2["2"][1])
    s_pwr.wire(q7["5"][0], q7["5"][1], 238.76, q7["5"][1])
    s_pwr.wire(238.76, q7["5"][1], 238.76, 175.26)
    s_pwr.wire(238.76, 175.26, 208.28, 175.26)
    s_pwr.junction(208.28, 175.26)
    s_pwr.wire(u2["16"][0], u2["16"][1], 119.38, u2["16"][1])
    s_pwr.wire(119.38, u2["16"][1], 119.38, 223.52)
    s_pwr.wire(119.38, 223.52, 200.66, 223.52)
    s_pwr.wire(200.66, 223.52, 200.66, 175.26)
    s_pwr.junction(200.66, 175.26)
    s_pwr.wire(u2["18"][0], u2["18"][1], 116.84, u2["18"][1])
    s_pwr.wire(116.84, u2["18"][1], 116.84, c39["1"][1])
    s_pwr.wire(116.84, c39["1"][1], c39["1"][0], c39["1"][1])
    s_pwr.wire(c39["2"][0], c39["2"][1], 200.66, c39["2"][1])
    s_pwr.wire(200.66, c39["2"][1], 200.66, 223.52)
    s_pwr.junction(200.66, 223.52)

    # R36 Current Sense (routed cleanly below Q5/Q7!)
    s_pwr.wire(q5["1"][0], q5["1"][1], 144.78, q5["1"][1])
    s_pwr.wire(144.78, q5["1"][1], 144.78, r36["1"][1])
    s_pwr.wire(144.78, r36["1"][1], r36["1"][0], r36["1"][1])
    s_pwr.wire(q7["1"][0], q7["1"][1], 210.82, q7["1"][1])
    s_pwr.wire(210.82, q7["1"][1], 210.82, 241.30)
    s_pwr.wire(210.82, 241.30, 180.34, 241.30)
    s_pwr.wire(180.34, 241.30, 180.34, r36["1"][1])
    s_pwr.junction(180.34, r36["1"][1])
    s_pwr.wire(u2["14"][0], u2["14"][1], 114.30, u2["14"][1])
    s_pwr.wire(114.30, u2["14"][1], 114.30, 254.00)
    s_pwr.wire(114.30, 254.00, 144.78, 254.00)
    s_pwr.junction(144.78, 254.00)
    s_pwr.wire(u2["13"][0], u2["13"][1], 111.76, u2["13"][1])
    s_pwr.wire(111.76, u2["13"][1], 111.76, 264.16)
    s_pwr.wire(111.76, 264.16, 198.12, 264.16)
    s_pwr.wire(198.12, 264.16, 198.12, r36["2"][1])
    s_pwr.wire(198.12, r36["2"][1], r36["2"][0], r36["2"][1])
    s_pwr.wire_pwr(*r36["2"], "GND", side="right")

    for q in [q4, q5, q6, q7]:
        for p in ["2", "3", "6", "7", "8"]:
            s_pwr.nc(*q[p])

    # 1D: U3 +3V3 Mini-Buck & U14/U15 IMU LDOs (Bottom-Right)
    s_pwr.box(264.16, 119.38, 403.86, 254.00, "1D. +3V3 Sync Mini-Buck (U3) & Independent IMU LDOs (U14/U15)")
    u3 = s_pwr.comp("TLV62569DBVR", "U3", "TLV62569DBVR", 302.26, 147.32, "Package_TO_SOT_SMD:SOT-23-5",
                    "TLV62569DBVR", "Texas Instruments", "3.3V 2A Sync Mini-Buck (95% eff)", "https://www.lioncircuits.com/parts/TLV62569DBVR")
    s_pwr.wire_pwr(*u3["4"], "+5V", side="up")
    s_pwr.wire_pwr(*u3["1"], "+5V", side="left")
    s_pwr.wire_pwr(*u3["2"], "GND", side="down")
    l3 = s_pwr.comp("L", "L3", "2.2uH", 345.44, 144.78, "Inductor_SMD:L_0805_2012Metric", "MLZ2012M2R2HT000", "TDK", "3.3V Buck Inductor", "")
    s_pwr.wire_ortho(u3["3"][0], u3["3"][1], l3["1"][0], l3["1"][1])
    s_pwr.conn_pwr(*l3["2"], "+3V3", is_gnd=False, dx=5.08)
    s_pwr.wire(l3["2"][0] + 5.08, l3["2"][1], l3["2"][0] + 12.70, l3["2"][1])
    s_pwr.pwr_flag(l3["2"][0] + 12.70, l3["2"][1])
    r9 = s_pwr.comp("R", "R9", "45.3k", 345.44, 165.10, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0745K3L", "Yageo", "3.3V FB Top", "")
    r37 = s_pwr.comp("R", "R37", "10k", 373.38, 165.10, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "3.3V FB Bot", "")
    s_pwr.wire_pwr(*r9["1"], "+3V3", side="left")
    s_pwr.wire_ortho(r9["2"][0], r9["2"][1], u3["5"][0], u3["5"][1])
    s_pwr.wire_ortho(r9["2"][0], r9["2"][1], r37["1"][0], r37["1"][1])
    s_pwr.wire_pwr(*r37["2"], "GND", side="right")

    u14 = s_pwr.comp("LP5907MFX-3.3", "U14", "LP5907MFX-3.3", 302.26, 200.66, "Package_TO_SOT_SMD:SOT-23-5",
                     "LP5907MFX-3.3/NOPB", "Texas Instruments", "IMU1 Ultra-Low-Noise 3.3V LDO", "https://www.lioncircuits.com/parts/LP5907MFX-3.3%2FNOPB")
    s_pwr.wire_pwr(*u14["1"], "+5V", side="up")
    s_pwr.wire_pwr(*u14["3"], "+5V", side="left")
    s_pwr.wire_pwr(*u14["2"], "GND", side="down")
    s_pwr.conn_pwr(*u14["5"], "+3V3_IMU1", is_gnd=False, dx=7.62)
    s_pwr.nc(*u14["4"])

    u15 = s_pwr.comp("LP5907MFX-3.3", "U15", "LP5907MFX-3.3", 302.26, 236.22, "Package_TO_SOT_SMD:SOT-23-5",
                     "LP5907MFX-3.3/NOPB", "Texas Instruments", "IMU2 Ultra-Low-Noise 3.3V LDO", "https://www.lioncircuits.com/parts/LP5907MFX-3.3%2FNOPB")
    s_pwr.wire_pwr(*u15["1"], "+5V", side="up")
    s_pwr.wire_pwr(*u15["3"], "+5V", side="left")
    s_pwr.wire_pwr(*u15["2"], "GND", side="down")
    s_pwr.conn_pwr(*u15["5"], "+3V3_IMU2", is_gnd=False, dx=7.62)
    s_pwr.nc(*u15["4"])
    SHEETS.append(s_pwr)

    # ==========================================================================
    # SHEET 3 (Child 2): MCU, CLOCK, RESET, BOOT, USB-C & SWD (A3)
    # ==========================================================================
    s_mcu = SheetBuilder("02_MCU_Clock_Debug.kicad_sch", "02. MCU, Clock, USB-C & SWD", 3, total_sheets=8, paper="A3")

    # 2A: MCU & Core Power (Left/Center)
    s_mcu.box(15.24, 15.24, 241.30, 274.32, "2A. U5 STM32H743VIT6 (LQFP-100, 480 MHz) | Core Decoupling & VDDA Filter")
    u5 = s_mcu.comp("STM32H743VIT6", "U5", "STM32H743VIT6", 124.46, 127.00, "Package_QFP:LQFP-100_14x14mm_P0.5mm",
                    "STM32H743VIT6", "STMicroelectronics", "480 MHz Cortex-M7 MCU, 2 MB Flash, 1 MB RAM",
                    "https://www.lioncircuits.com/parts/STM32H743VIT6")
    s_mcu.bus_pwr([u5[p] for p in ["6", "11", "27", "50", "75", "100", "48"]], "+3V3", side="up", offset=7.62)
    s_mcu.bus_pwr([u5["19"], u5["20"]], "VDDA", side="up", offset=12.70)
    s_mcu.bus_pwr([u5[p] for p in ["10", "26", "74", "99", "21"]], "GND", side="down", offset=7.62)

    for pnum, ref, dx, dy in [("49", "C10", 30.48, -12.70), ("73", "C11", 43.18, -22.86)]:
        px, py = u5[pnum]
        c = s_mcu.comp("C", ref, "2.2uF/10V", px + dx, py + dy, "Capacitor_SMD:C_0603_1608Metric",
                       "CL10A225KP8NNNC", "Samsung", "2.2uF VCAP Core LDO Cap", "")
        s_mcu.wire(px, py, px, py + dy)
        s_mcu.wire(px, py + dy, c["1"][0], c["1"][1])
        s_mcu.wire_pwr(*c["2"], "GND", side="right")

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
        s_mcu.wire_glabel(*u5[pnum], lname, side="left", length=7.62)

    io_right = [
        ("34", "M1_OUT"), ("35", "M2_OUT"), ("22", "M3_OUT"), ("23", "M4_OUT"),
        ("24", "M5_OUT"), ("25", "M6_OUT"), ("59", "M7_OUT"), ("60", "M8_OUT"),
        ("68", "UART1_TX"), ("69", "UART1_RX"), ("86", "UART2_TX"), ("87", "UART2_RX"),
        ("55", "UART3_TX"), ("56", "UART3_RX"), ("96", "UART4_TX"), ("95", "UART4_RX"),
        ("63", "UART6_TX"), ("64", "UART6_RX"), ("38", "UART7_TX"), ("37", "UART7_RX"),
        ("1", "BUZZER_EN"), ("2", "STAT_LED"), ("3", "ACT_LED"), ("40", "VTX_PWR_EN"), ("67", "WS2812B_DATA"),
    ]
    for pnum, lname in io_right:
        s_mcu.wire_glabel(*u5[pnum], lname, side="right", length=7.62)

    spare_pins = ["4", "5", "7", "8", "9", "31", "39", "41", "57", "58", "61", "65", "66", "77", "78", "79", "80", "83", "84", "85", "97", "98"]
    for pnum in spare_pins:
        s_mcu.wire_glabel(*u5[pnum], SYMBOLS["STM32H743VIT6"]["pins"][pnum][0], side="right", length=7.62)

    for i in range(6):
        vcap(s_mcu, f"C{12+i}", "100nF/16V", 33.02 + i * 25.40, 248.92, "Capacitor_SMD:C_0402_1005Metric",
             "CC0402KRX7R7BB104", "Yageo", "100nF MCU VDD Decoupling", "+3V3")
    fb1 = s_mcu.comp("FB", "FB1", "120R@100MHz", 198.12, 248.92, "Inductor_SMD:L_0603_1608Metric",
                     "BLM18PG121SN1D", "Murata", "VDDA Analog Ferrite Bead", "")
    s_mcu.wire_pwr(*fb1["1"], "+3V3", side="up")
    s_mcu.wire_pwr(*fb1["2"], "VDDA", side="up")
    s_mcu.wire(fb1["2"][0], fb1["2"][1], fb1["2"][0] + 7.62, fb1["2"][1])
    s_mcu.pwr_flag(fb1["2"][0] + 7.62, fb1["2"][1])

    # 2B: Clock, Reset & Boot (Top-Right)
    s_mcu.box(246.38, 15.24, 403.86, 129.54, "2B. 8 MHz HSE Crystal (Y1), NRST & BOOT0 DFU")
    y1 = s_mcu.comp("XTAL_4P", "Y1", "8MHz_10ppm", 289.56, 53.34, "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
                    "ABM8G-8.000MHZ-4Y-T3", "Abracon", "8 MHz MCU HSE Crystal", "")
    s_mcu.wire_glabel(*y1["1"], "OSC_IN", side="left")
    s_mcu.wire_glabel(*y1["3"], "OSC_OUT", side="right")
    s_mcu.wire_pwr(*y1["2"], "GND", side="left")
    s_mcu.wire_pwr(*y1["4"], "GND", side="right")
    c20 = s_mcu.comp("C", "C20", "18pF/50V", 271.78, 86.36, "Capacitor_SMD:C_0402_1005Metric", "CC0402JRNPO9BN180", "Yageo", "HSE Load Cap", "", angle=270)
    c21 = s_mcu.comp("C", "C21", "18pF/50V", 309.88, 86.36, "Capacitor_SMD:C_0402_1005Metric", "CC0402JRNPO9BN180", "Yageo", "HSE Load Cap", "", angle=270)
    s_mcu.wire_glabel(*c20["1"], "OSC_IN", side="left")
    s_mcu.wire_pwr(*c20["2"], "GND", side="down")
    s_mcu.wire_glabel(*c21["1"], "OSC_OUT", side="left")
    s_mcu.wire_pwr(*c21["2"], "GND", side="down")

    r1 = s_mcu.comp("R", "R1", "10k", 360.68, 35.56, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "NRST Pull-up", "")
    s_mcu.wire_pwr(*r1["1"], "+3V3", side="up")
    s_mcu.wire_glabel(*r1["2"], "NRST", side="right")
    c22 = s_mcu.comp("C", "C22", "100nF/16V", 360.68, 55.88, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "NRST Filter Cap", "", angle=270)
    s_mcu.wire_glabel(*c22["1"], "NRST", side="left")
    s_mcu.wire_pwr(*c22["2"], "GND", side="down")
    r2 = s_mcu.comp("R", "R2", "10k", 360.68, 76.20, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "BOOT0 Pull-down", "")
    s_mcu.wire_glabel(*r2["1"], "BOOT0", side="left")
    s_mcu.wire_pwr(*r2["2"], "GND", side="down")
    sw1 = s_mcu.comp("SW_SPST", "SW1", "BOOT_BTN", 360.68, 96.52, "Button_Switch_SMD:SW_SPST_PTS820", "PTS820J20SMTRLFS", "C&K", "DFU Boot Button", "")
    s_mcu.wire_pwr(*sw1["1"], "+3V3", side="up")
    s_mcu.wire_glabel(*sw1["2"], "BOOT0", side="right")
    r24 = s_mcu.comp("R", "R24", "10k", 360.68, 114.30, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "BOOT1 Pull-down", "")
    s_mcu.wire_glabel(*r24["1"], "BOOT1_PB2", side="left")
    s_mcu.wire_pwr(*r24["2"], "GND", side="down")

    # 2C: USB-C & SWD (Bottom-Right)
    s_mcu.box(246.38, 134.62, 403.86, 254.00, "2C. USB-C (USB4105 + USBLC6 ESD + Power-OR) & SWD Debug (J3)")
    j2 = s_mcu.comp("USB_C_16P", "J2", "USB4105", 274.32, 180.34, "Connector_USB:USB_C_Receptacle_GCT_USB4105", "USB4105-GF-A", "GCT", "USB-C 16P Receptacle", "")
    u6 = s_mcu.comp("USBLC6-2SC6", "U6", "USBLC6-2SC6", 337.82, 177.80, "Package_TO_SOT_SMD:SOT-23-6",
                    "USBLC6-2SC6", "STMicroelectronics", "USB ESD Protection", "https://www.lioncircuits.com/parts/USBLC6-2SC6")
    s_mcu.wire_ortho(j2["A6"][0], j2["A6"][1], u6["1"][0], u6["1"][1])
    s_mcu.wire_ortho(j2["A7"][0], j2["A7"][1], u6["3"][0], u6["3"][1])
    s_mcu.wire_ortho(j2["A4"][0], j2["A4"][1], u6["5"][0], u6["5"][1])
    s_mcu.bus_pwr([j2["A1"], j2["S1"]], "GND", side="right", offset=5.08)
    s_mcu.wire_pwr(*u6["2"], "GND", side="down")
    s_mcu.wire_glabel(*u6["6"], "USB_DP", side="right")
    s_mcu.wire_glabel(*u6["4"], "USB_DM", side="right")
    d2 = s_mcu.comp("D", "D2", "PMEG6020", 375.92, 152.40, "Diode_SMD:D_SOD-123", "PMEG6020ER", "Nexperia", "USB VBUS Power-OR Schottky", "")
    s_mcu.wire_pwr(*d2["1"], "VBUS_5V", side="left")
    s_mcu.wire_pwr(*u6["5"], "VBUS_5V", side="up")
    s_mcu.wire_pwr(*d2["2"], "+5V", side="right")
    for idx, (ref, pin) in enumerate([("R10", "A5"), ("R11", "B5")]):
        r = s_mcu.comp("R", ref, "5.1k", 312.42, 215.90 + idx * 15.24, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-075K1L", "Yageo", "USB-C CC Pulldown", "")
        s_mcu.wire_ortho(j2[pin][0], j2[pin][1], r["1"][0], r["1"][1])
        s_mcu.wire_pwr(*r["2"], "GND", side="right")
    j3 = s_mcu.comp("CONN_SWD_HDR", "J3", "SWD_HDR", 368.30, 218.44, "Connector_PinHeader_1.27mm:PinHeader_1x04_P1.27mm_Vertical",
                    "SWD_PADS_4P", "Custom", "4-Pin SWD Debug Pads", "")
    s_mcu.conn_pwr(*j3["1"], "+3V3", is_gnd=False, dx=5.08)
    s_mcu.wire_glabel(*j3["2"], "SWDIO", side="right")
    s_mcu.wire_glabel(*j3["3"], "SWCLK", side="right")
    s_mcu.conn_pwr(*j3["4"], "GND", is_gnd=True, dx=5.08)
    SHEETS.append(s_mcu)

    # ==========================================================================
    # SHEET 4 (Child 3): SENSORS & BLACKBOX STORAGE (A4)
    # ==========================================================================
    s_sns = SheetBuilder("03_Sensors_Blackbox.kicad_sch", "03. Dual IMUs, Baro & Flash", 4, total_sheets=8, paper="A4")

    # 3A: Primary IMU (Top-Left)
    s_sns.box(12.70, 12.70, 144.78, 93.98, "3A. Primary IMU: U7 ICM-42688-P (SPI1, +3V3_IMU1)")
    u7 = s_sns.comp("ICM-42688-P", "U7", "ICM-42688-P", 73.66, 43.18, "Sensor_Motion:TDK_LGA-14_2.5x3.0mm_P0.5mm",
                    "ICM-42688-P", "TDK InvenSense", "Primary 6-Axis MEMS Gyro/Accel", "https://www.lioncircuits.com/parts/ICM-42688-P")
    s_sns.bus_pwr([u7["8"], u7["5"]], "+3V3_IMU1", side="up", offset=5.08)
    s_sns.bus_pwr([u7["6"], u7["7"]], "GND", side="down", offset=5.08)
    s_sns.wire_glabel(*u7["12"], "IMU1_CS", side="left")
    s_sns.wire_glabel(*u7["13"], "SPI1_SCK", side="left")
    s_sns.wire_glabel(*u7["14"], "SPI1_MOSI", side="left")
    s_sns.wire_glabel(*u7["1"], "SPI1_MISO", side="right")
    s_sns.wire_glabel(*u7["4"], "IMU1_INT", side="right")
    s_sns.nc(*u7["9"])
    vcap(s_sns, "C23", "100nF/16V", 48.26, 78.74, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "IMU1 Local Decoupling", "+3V3_IMU1")
    vcap(s_sns, "C24", "2.2uF/10V", 96.52, 78.74, "Capacitor_SMD:C_0402_1005Metric", "CL05A225MQ5NNNC", "Samsung", "IMU1 Local Decoupling", "+3V3_IMU1")

    # 3B: Secondary IMU (Top-Right)
    s_sns.box(149.86, 12.70, 284.48, 93.98, "3B. Secondary IMU: U8 ICM-42688-P (SPI4, +3V3_IMU2)")
    u8 = s_sns.comp("ICM-42688-P", "U8", "ICM-42688-P", 210.82, 43.18, "Sensor_Motion:TDK_LGA-14_2.5x3.0mm_P0.5mm",
                    "ICM-42688-P", "TDK InvenSense", "Secondary 6-Axis MEMS Gyro/Accel", "https://www.lioncircuits.com/parts/ICM-42688-P")
    s_sns.bus_pwr([u8["8"], u8["5"]], "+3V3_IMU2", side="up", offset=5.08)
    s_sns.bus_pwr([u8["6"], u8["7"]], "GND", side="down", offset=5.08)
    s_sns.wire_glabel(*u8["12"], "IMU2_CS", side="left")
    s_sns.wire_glabel(*u8["13"], "SPI4_SCK", side="left")
    s_sns.wire_glabel(*u8["14"], "SPI4_MOSI", side="left")
    s_sns.wire_glabel(*u8["1"], "SPI4_MISO", side="right")
    s_sns.wire_glabel(*u8["4"], "IMU2_INT", side="right")
    s_sns.nc(*u8["9"])
    vcap(s_sns, "C25", "100nF/16V", 185.42, 78.74, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "IMU2 Local Decoupling", "+3V3_IMU2")
    vcap(s_sns, "C26", "2.2uF/10V", 233.68, 78.74, "Capacitor_SMD:C_0402_1005Metric", "CL05A225MQ5NNNC", "Samsung", "IMU2 Local Decoupling", "+3V3_IMU2")

    # 3C: Barometer (Bottom-Left)
    s_sns.box(12.70, 99.06, 144.78, 193.04, "3C. Barometer: U9 BMP390 (I2C2 0x76, +3V3_IMU1)")
    u9 = s_sns.comp("BMP390", "U9", "BMP390", 60.96, 134.62, "Package_LGA:Bosch_LGA-10_2x2mm_P0.5mm",
                    "BMP390", "Bosch Sensortec", "High-Precision Barometer (I2C 0x76)", "https://www.lioncircuits.com/parts/BMP390")
    s_sns.bus_pwr([u9["10"], u9["1"]], "+3V3_IMU1", side="up", offset=5.08)
    s_sns.wire_pwr(*u9["6"], "+3V3_IMU1", side="left")
    s_sns.wire_pwr(*u9["5"], "GND", side="left")
    s_sns.bus_pwr([u9["3"], u9["8"], u9["9"]], "GND", side="down", offset=5.08)
    s_sns.wire_glabel(*u9["2"], "I2C2_SCL", side="right")
    s_sns.wire_glabel(*u9["4"], "I2C2_SDA", side="right")
    s_sns.nc(*u9["7"])
    for idx, (ref, sig) in enumerate([("R3", "I2C2_SCL"), ("R4", "I2C2_SDA")]):
        r = s_sns.comp("R", ref, "4.7k", 116.84, 121.92 + idx * 17.78, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-074K7L", "Yageo", "I2C2 Pull-Up", "")
        s_sns.wire_pwr(*r["1"], "+3V3", side="left")
        s_sns.wire_glabel(*r["2"], sig, side="right")
    vcap(s_sns, "C27", "100nF/16V", 45.72, 175.26, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "BMP390 Decoupling", "+3V3_IMU1")

    # 3D: Blackbox Flash (Bottom-Right)
    s_sns.box(149.86, 99.06, 284.48, 170.18, "3D. Blackbox: U13 W25Q256JVEIQ (32 MB, SPI3)")
    u13 = s_sns.comp("W25Q256JVEIQ", "U13", "W25Q256JVEIQ", 223.52, 134.62, "Package_SON:Winbond_WSON-8-1EP_8x6mm_P1.27mm_EP3.4x4.3mm",
                     "W25Q256JVEIQ", "Winbond", "256Mbit (32MB) SPI NOR Blackbox Flash", "")
    s_sns.wire_pwr(*u13["8"], "+3V3", side="up")
    s_sns.bus_pwr([u13["4"], u13["9"]], "GND", side="down", offset=5.08)
    s_sns.wire_glabel(*u13["1"], "FLASH_CS", side="left")
    s_sns.wire_glabel(*u13["6"], "SPI3_SCK", side="left")
    s_sns.wire_glabel(*u13["5"], "SPI3_MOSI", side="left")
    s_sns.wire_glabel(*u13["2"], "SPI3_MISO", side="right")
    s_sns.bus_pwr([u13["3"], u13["7"]], "+3V3", side="right", offset=25.40)
    vcap(s_sns, "C28", "100nF/16V", 170.18, 134.62, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "Flash Decoupling", "+3V3")
    SHEETS.append(s_sns)

    # ==========================================================================
    # SHEET 5 (Child 4): VIDEO SYSTEM & SAFE VTX/CAM POWER (A4)
    # ==========================================================================
    s_vid = SheetBuilder("04_Video_OSD_VTX.kicad_sch", "04. Video, OSD & VTX Power", 5, total_sheets=8, paper="A4")

    # 4A: VTX & Cam Power Switches (Top-Left)
    s_vid.box(12.70, 12.70, 165.10, 93.98, "4A. U16 (+9V_VTX eFuse) & U17 (+5V_CAM_SW) — NO VBAT!")
    u16 = s_vid.comp("TPS259520DSGR", "U16", "TPS259520DSGR", 55.88, 43.18, "Package_SON:WSON-12_2x2mm_P0.45mm",
                     "TPS259520DSGR", "Texas Instruments", "4A eFuse for +9V_VTX (OCP/SCP/Default-OFF)", "")
    s_vid.wire_pwr(*u16["1"], "+9V", side="up")
    s_vid.wire_glabel(*u16["3"], "VTX_PWR_EN", side="left")
    s_vid.wire_pwr(*u16["4"], "GND", side="left")
    s_vid.wire_pwr(*u16["7"], "GND", side="down")
    s_vid.conn_pwr(*u16["2"], "+9V_VTX", is_gnd=False, dx=6.35)
    s_vid.nc(*u16["6"])
    r48 = s_vid.comp("R", "R48", "100k", 33.02, 76.20, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-07100KL", "Yageo", "VTX_PWR_EN Default-OFF Pulldown", "")
    s_vid.wire_glabel(*r48["1"], "VTX_PWR_EN", side="left")
    s_vid.wire_pwr(*r48["2"], "GND", side="down")
    r14 = s_vid.comp("R", "R14", "470R", 81.28, 76.20, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-07470RL", "Yageo", "U16 4A ILM Set", "")
    s_vid.wire_ortho(u16["5"][0], u16["5"][1], r14["1"][0], r14["1"][1])
    s_vid.wire_pwr(*r14["2"], "GND", side="down")

    u17 = s_vid.comp("TPS2553DBVR-1", "U17", "TPS2553DBVR-1", 127.00, 43.18, "Package_TO_SOT_SMD:SOT-23-6",
                     "TPS2553DBVR-1", "Texas Instruments", "1.5A Cur-Lim Switch (+5V_CAM_SW)", "https://www.lioncircuits.com/parts/TPS2553DBVR-1")
    s_vid.wire_pwr(*u17["1"], "+5V", side="up")
    s_vid.wire_pwr(*u17["3"], "+5V", side="left")
    s_vid.wire_pwr(*u17["2"], "GND", side="down")
    s_vid.conn_pwr(*u17["6"], "+5V_CAM_SW", is_gnd=False, dx=6.35)
    s_vid.nc(*u17["4"])
    r15 = s_vid.comp("R", "R15", "18k", 142.24, 76.20, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0718KL", "Yageo", "U17 1.5A ILIM Set", "")
    s_vid.wire_ortho(u17["5"][0], u17["5"][1], r15["1"][0], r15["1"][1])
    s_vid.wire_pwr(*r15["2"], "GND", side="down")

    # 4B: DJI & Analog Connectors (Bottom-Left)
    s_vid.box(12.70, 99.06, 165.10, 193.04, "4B. J10 DJI HD, J9 Safe Power Select, J7 Cam1 & J8 Analog VTX")
    j10 = s_vid.comp("CONN_DJI_HD", "J10", "DJI_HD_VTX_6P", 35.56, 144.78, "Connector_JST:JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal",
                     "SM06B-SRSS-TB", "JST", "DJI O3/O4 Pro/O4 Lite 6-Pin (+9V_VTX)", "")
    s_vid.conn_pwr(*j10["1"], "+9V_VTX", is_gnd=False, dx=7.62)
    s_vid.conn_pwr(*j10["2"], "GND", is_gnd=True, dx=25.40)
    s_vid.wire_glabel(*j10["3"], "UART1_TX", side="right")
    s_vid.wire_glabel(*j10["4"], "UART1_RX", side="right")
    s_vid.conn_pwr(*j10["5"], "GND", is_gnd=True, dx=25.40)
    s_vid.wire_glabel(*j10["6"], "UART6_RX", side="right")

    j9 = s_vid.comp("CONN_CAM_SEL", "J9", "CAM_PWR_SEL", 111.76, 119.38, "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
                    "JUMPER_3P", "Custom", "Hardware-Safe +5V_CAM_SW vs +9V_VTX (No VBAT!)", "")
    s_vid.conn_pwr(*j9["1"], "+5V_CAM_SW", is_gnd=False, dx=7.62)
    s_vid.wire_glabel(*j9["2"], "CAM_PWR", side="right")
    s_vid.conn_pwr(*j9["3"], "+9V_VTX", is_gnd=True, dx=22.86)

    j7 = s_vid.comp("CONN_CAM1", "J7", "CAM1_IN", 111.76, 147.32, "Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal",
                    "SM03B-SRSS-TB", "JST", "Analog Camera 3-Pin Connector", "")
    s_vid.wire_glabel(*j7["1"], "CAM_PWR", side="right")
    s_vid.conn_pwr(*j7["2"], "GND", is_gnd=True, dx=25.40)
    s_vid.wire_glabel(*j7["3"], "CAM_VIDEO", side="right")

    j8 = s_vid.comp("CONN_ANALOG_VTX", "J8", "ANALOG_VTX", 111.76, 175.26, "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
                    "SM04B-SRSS-TB", "JST", "Analog VTX 4-Pin Connector", "")
    s_vid.conn_pwr(*j8["1"], "+9V_VTX", is_gnd=False, dx=7.62)
    s_vid.conn_pwr(*j8["2"], "GND", is_gnd=True, dx=25.40)
    s_vid.wire_glabel(*j8["3"], "VTX_VIDEO", side="right")
    s_vid.wire_glabel(*j8["4"], "UART1_TX", side="right")

    # 4C: AT7456E Analog OSD (Right)
    s_vid.box(170.18, 12.70, 284.48, 165.10, "4C. U11 AT7456E Analog OSD (SPI2) & Y2 27 MHz")
    u11 = s_vid.comp("AT7456E", "U11", "AT7456E", 228.60, 68.58, "Package_SO:HTSSOP-28-1EP_4.4x9.7mm_P0.65mm_EP2.85x5.4mm",
                     "AT7456E", "Analog Devices", "Analog OSD IC (MAX7456 Compatible)", "https://www.lioncircuits.com/parts/AT7456E")
    s_vid.bus_pwr([u11[p] for p in ["2", "15", "25"]], "+5V", side="up", offset=5.08)
    s_vid.bus_pwr([u11[p] for p in ["1", "14", "28", "29"]], "GND", side="down", offset=5.08)
    s_vid.wire_glabel(*u11["8"], "OSD_CS", side="left")
    s_vid.wire_glabel(*u11["9"], "SPI2_SCK", side="left")
    s_vid.wire_glabel(*u11["10"], "SPI2_MOSI", side="left")
    s_vid.wire_glabel(*u11["11"], "SPI2_MISO", side="left")
    s_vid.wire_glabel(*u11["22"], "CAM_VIDEO", side="left")
    s_vid.wire_glabel(*u11["19"], "VTX_VIDEO", side="right")
    s_vid.wire_pwr(*u11["12"], "+5V", side="left")
    for pnum in ["16", "17", "18", "24", "26"]:
        s_vid.nc(*u11[pnum])
    y2 = s_vid.comp("XTAL_2P", "Y2", "27MHz", 228.60, 134.62, "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
                    "ABM8-27.000MHZ-B2-T", "Abracon", "27 MHz OSD Crystal", "")
    s_vid.wire_ortho(u11["6"][0], u11["6"][1], y2["1"][0], y2["1"][1])
    s_vid.wire_ortho(u11["7"][0], u11["7"][1], y2["2"][0], y2["2"][1])
    SHEETS.append(s_vid)

    # ==========================================================================
    # SHEET 6 (Child 5): COMMUNICATION & EXTERNAL SENSORS (A4)
    # ==========================================================================
    s_com = SheetBuilder("05_Communication.kicad_sch", "05. DroneCAN, GPS & UARTs", 6, total_sheets=8, paper="A4")

    # 5A: DroneCAN (Top)
    s_com.box(12.70, 12.70, 284.48, 104.14, "5A. DroneCAN: U12 MCP2562FD-E/SN + L4 CMC [OPT] + JP1 120R + D5 PESD2CAN + J16")
    u12 = s_com.comp("MCP2562FD-E/SN", "U12", "MCP2562FD-E/SN", 68.58, 43.18, "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
                     "MCP2562FD-E/SN", "Microchip", "8 Mbps CAN FD / Classical CAN Transceiver", "https://www.lioncircuits.com/parts/MCP2562FD-E%2FSN")
    s_com.wire_pwr(*u12["3"], "+5V", side="up")
    s_com.conn_pwr(*u12["5"], "+3V3", is_gnd=False, dx=5.08)
    s_com.wire_glabel(*u12["1"], "CAN1_TX", side="left")
    s_com.wire_glabel(*u12["4"], "CAN1_RX", side="left")
    s_com.wire_pwr(*u12["2"], "GND", side="down")
    r16 = s_com.comp("R", "R16", "10k", 35.56, 73.66, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "MCP2562FD STBY Normal Mode PD", "")
    s_com.wire_ortho(u12["8"][0], u12["8"][1], r16["2"][0], r16["2"][1])
    s_com.wire_pwr(*r16["1"], "GND", side="left")
    vcap(s_com, "C40", "100nF/16V", 35.56, 88.90, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "CAN +5V Decoupling", "+5V")
    vcap(s_com, "C41", "100nF/16V", 66.04, 88.90, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "CAN +3V3 Decoupling", "+3V3")

    l4 = s_com.comp("CMC_CAN", "L4", "51uH_CMC_DNP", 114.30, 43.18, "Inductor_SMD:L_CommonMode_Wuerth_WE-SL2",
                    "ACT45B-510-2P", "TDK", "Optional CAN Common-Mode Choke", "", dnp=True)
    s_com.wire(u12["7"][0], u12["7"][1], l4["1"][0], l4["1"][1])
    s_com.wire(u12["6"][0], u12["6"][1], l4["2"][0], l4["2"][1])

    r38 = s_com.comp("R", "R38", "120R", 154.94, 71.12, "Resistor_SMD:R_0603_1608Metric", "RC0603FR-07120RL", "Yageo", "CAN 120R Termination", "", angle=90)
    jp1 = s_com.comp("CONN_JP_2P", "JP1", "TERM_120R", 154.94, 43.18, "Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm", "SJ_2P_OPEN", "Custom", "Selectable 120R Termination Jumper", "")
    s_com.wire(l4["4"][0], l4["4"][1], jp1["1"][0], jp1["1"][1])
    s_com.wire(jp1["2"][0], jp1["2"][1], r38["1"][0], r38["1"][1])
    s_com.wire(l4["3"][0], l4["3"][1], r38["2"][0], l4["3"][1])
    s_com.wire(r38["2"][0], l4["3"][1], r38["2"][0], r38["2"][1])

    d5 = s_com.comp("PESD2CAN", "D5", "PESD2CAN", 200.66, 43.18, "Package_TO_SOT_SMD:SOT-23", "PESD2CAN,215", "Nexperia", "Dual CAN ESD Protection", "")
    s_com.wire(l4["4"][0], l4["4"][1], d5["1"][0], d5["1"][1])
    s_com.wire(l4["3"][0], l4["3"][1], d5["2"][0], d5["2"][1])
    s_com.wire_pwr(*d5["3"], "GND", side="right")

    j16 = s_com.comp("CONN_DRONECAN", "J16", "DRONECAN_4P", 251.46, 43.18, "Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal",
                     "SM04B-GHS-TB", "JST", "Pixhawk DroneCAN 4-Pin Connector", "")
    s_com.conn_pwr(*j16["1"], "+5V", is_gnd=False, dx=6.35)
    s_com.wire(d5["1"][0], d5["1"][1], d5["1"][0], j16["2"][1])
    s_com.wire(d5["1"][0], j16["2"][1], j16["2"][0], j16["2"][1])
    s_com.wire(d5["2"][0], d5["2"][1], d5["2"][0], j16["3"][1])
    s_com.wire(d5["2"][0], j16["3"][1], j16["3"][0], j16["3"][1])
    s_com.conn_pwr(*j16["4"], "GND", is_gnd=True, dx=6.35)

    tp_canh = s_com.comp("CONN_TP_1P", "TP7", "TP_CANH", 200.66, 71.12, "TestPoint:TestPoint_Pad_D1.0mm", "TP_1MM", "Custom", "CANH Test Point", "", in_bom=False)
    tp_canl = s_com.comp("CONN_TP_1P", "TP8", "TP_CANL", 200.66, 91.44, "TestPoint:TestPoint_Pad_D1.0mm", "TP_1MM", "Custom", "CANL Test Point", "", in_bom=False)
    s_com.wire_ortho(d5["1"][0], j16["2"][1], tp_canh["1"][0], tp_canh["1"][1])
    s_com.wire_ortho(d5["2"][0], j16["3"][1], tp_canl["1"][0], tp_canl["1"][1])

    # 5B: GPS+Mag & I2C1 (Bottom-Left)
    s_com.box(12.70, 109.22, 144.78, 193.04, "5B. J11 GPS+Mag (UART2+I2C1) & J15 I2C1 Exp")
    j11 = s_com.comp("CONN_GPS_MAG", "J11", "GPS_MAG_6P", 43.18, 134.62, "Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal",
                     "SM06B-GHS-TB", "JST", "GPS + Ext Mag 6-Pin JST-GH", "")
    s_com.conn_pwr(*j11["1"], "+5V", is_gnd=False, dx=7.62)
    s_com.wire_glabel(*j11["2"], "UART2_TX", side="right")
    s_com.wire_glabel(*j11["3"], "UART2_RX", side="right")
    s_com.wire_glabel(*j11["4"], "I2C1_SCL", side="right")
    s_com.wire_glabel(*j11["5"], "I2C1_SDA", side="right")
    s_com.conn_pwr(*j11["6"], "GND", is_gnd=True, dx=7.62)

    j15 = s_com.comp("CONN_I2C_EXP", "J15", "I2C1_EXP", 43.18, 175.26, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
                     "PADS_1x04", "Custom", "I2C1 Expansion Pads", "")
    s_com.conn_pwr(*j15["1"], "+3V3", is_gnd=False, dx=7.62)
    s_com.wire_glabel(*j15["2"], "I2C1_SCL", side="right")
    s_com.wire_glabel(*j15["3"], "I2C1_SDA", side="right")
    s_com.conn_pwr(*j15["4"], "GND", is_gnd=True, dx=7.62)
    for idx, (ref, sig) in enumerate([("R12", "I2C1_SCL"), ("R13", "I2C1_SDA")]):
        r = s_com.comp("R", ref, "4.7k", 114.30, 162.56 + idx * 17.78, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-074K7L", "Yageo", "I2C1 Pull-Up", "")
        s_com.wire_pwr(*r["1"], "+3V3", side="left")
        s_com.wire_glabel(*r["2"], sig, side="right")

    # 5C: ELRS/CRSF & UART3/UART7 (Bottom-Right)
    s_com.box(149.86, 109.22, 284.48, 165.10, "5C. J12 ELRS (UART6), J13 (UART3) & J14 (UART7)")
    j12 = s_com.comp("CONN_ELRS_RX", "J12", "RC_RX_ELRS", 172.72, 129.54, "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
                     "SM04B-SRSS-TB", "JST", "ELRS / CRSF Receiver 4-Pin", "")
    s_com.conn_pwr(*j12["1"], "+5V", is_gnd=False, dx=7.62)
    s_com.conn_pwr(*j12["2"], "GND", is_gnd=True, dx=25.40)
    s_com.wire_glabel(*j12["3"], "UART6_TX", side="right")
    s_com.wire_glabel(*j12["4"], "UART6_RX", side="right")

    j13 = s_com.comp("CONN_UART_4P", "J13", "TELEM_UART3", 241.30, 129.54, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
                     "PADS_1x04", "Custom", "Telemetry UART3 Pads", "")
    s_com.conn_pwr(*j13["1"], "+5V", is_gnd=False, dx=7.62)
    s_com.wire_glabel(*j13["2"], "UART3_TX", side="right")
    s_com.wire_glabel(*j13["3"], "UART3_RX", side="right")
    s_com.conn_pwr(*j13["4"], "GND", is_gnd=True, dx=7.62)

    j14 = s_com.comp("CONN_UART_4P", "J14", "SPARE_UART7", 172.72, 152.40, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
                     "PADS_1x04", "Custom", "Spare UART7 Pads", "")
    s_com.conn_pwr(*j14["1"], "+5V", is_gnd=False, dx=7.62)
    s_com.wire_glabel(*j14["2"], "UART7_TX", side="right")
    s_com.wire_glabel(*j14["3"], "UART7_RX", side="right")
    s_com.conn_pwr(*j14["4"], "GND", is_gnd=True, dx=7.62)
    SHEETS.append(s_com)

    # ==========================================================================
    # SHEET 7 (Child 6): MOTOR & AUXILIARY OUTPUTS (A4)
    # ==========================================================================
    s_mot = SheetBuilder("06_Motors_Aux_IO.kicad_sch", "06. ESC, Motors, Buzzer & LEDs", 7, total_sheets=8, paper="A4")

    # 6A: 4-in-1 ESC (Top-Left)
    s_mot.box(12.70, 12.70, 144.78, 109.22, "6A. J5: 4-in-1 ESC (JST-SH 8P) + 33R Damping")
    j5 = s_mot.comp("CONN_4IN1_ESC", "J5", "4IN1_ESC_8P", 43.18, 60.96, "Connector_JST:JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal",
                    "SM08B-SRSS-TB", "JST", "4-in-1 ESC 8-Pin Connector", "")
    s_mot.conn_pwr(*j5["1"], "+VBAT", is_gnd=False, dx=7.62)
    s_mot.conn_pwr(*j5["2"], "GND", is_gnd=True, dx=25.40)
    s_mot.wire_glabel(*j5["3"], "ESC_CURR_IN", side="right")
    s_mot.wire_glabel(*j5["8"], "UART4_RX", side="right")
    for i in range(4):
        r = s_mot.comp("R", f"R{26+i}", "33R", 111.76, 43.18 + i * 15.24, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0733RL", "Yageo", "DShot Series Damping", "")
        s_mot.wire_ortho(j5[str(4+i)][0], j5[str(4+i)][1], r["1"][0], r["1"][1])
        s_mot.wire_glabel(*r["2"], f"M{i+1}_OUT", side="right")

    # 6B: Aux M5-M8 (Top-Right)
    s_mot.box(149.86, 12.70, 284.48, 109.22, "6B. J6: Aux Motors M5-M8 (DShot/Servo)")
    j6 = s_mot.comp("CONN_AUX_M5_M8", "J6", "AUX_M5_M8", 182.88, 60.96, "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
                    "PADS_1x04", "Custom", "Aux Motor Outputs M5-M8", "")
    for i in range(4):
        r = s_mot.comp("R", f"R{30+i}", "33R", 236.22, 43.18 + i * 15.24, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0733RL", "Yageo", "DShot Series Damping", "")
        s_mot.wire_ortho(j6[str(1+i)][0], j6[str(1+i)][1], r["1"][0], r["1"][1])
        s_mot.wire_glabel(*r["2"], f"M{i+5}_OUT", side="right")

    # 6C: Buzzer & Status LEDs (Bottom-Left)
    s_mot.box(12.70, 114.30, 144.78, 193.04, "6C. Buzzer (Q1) & Status LEDs (LD1-LD3)")
    j4 = s_mot.comp("CONN_BUZZER", "J4", "BUZZER_5V", 104.14, 132.08, "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
                    "PADS_1x02", "Custom", "Active 5V Buzzer Pads", "")
    s_mot.conn_pwr(*j4["1"], "+5V", is_gnd=False, dx=7.62)
    q1 = s_mot.comp("NMOS_3P", "Q1", "2N7002", 66.04, 137.16, "Package_TO_SOT_SMD:SOT-23", "2N7002", "onsemi", "Buzzer Low-Side NMOS", "")
    s_mot.wire_ortho(q1["3"][0], q1["3"][1], j4["2"][0], j4["2"][1])
    s_mot.wire_pwr(*q1["2"], "GND", side="down")
    r17 = s_mot.comp("R", "R17", "1k", 40.64, 137.16, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-071KL", "Yageo", "Buzzer Gate R", "")
    s_mot.wire_glabel(*r17["1"], "BUZZER_EN", side="left")
    s_mot.wire(r17["2"][0], r17["2"][1], q1["1"][0], q1["1"][1])

    for idx, (lref, rref, sig, pwr_rail) in enumerate([("LD1", "R18", "PWR_3V3", "+3V3"), ("LD2", "R19", "STAT_LED", None), ("LD3", "R20", "ACT_LED", None)]):
        yy = 157.48 + idx * 12.70
        r = s_mot.comp("R", rref, "1k", 53.34, yy, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-071KL", "Yageo", "LED Current Limit", "")
        ld = s_mot.comp("LED", lref, "LED_0603", 96.52, yy, "LED_SMD:LED_0603_1608Metric", "LTST-C190GKT", "Lite-On", "Status LED", "")
        if pwr_rail:
            s_mot.wire_pwr(*r["1"], pwr_rail, side="left")
        else:
            s_mot.wire_glabel(*r["1"], sig, side="left")
        s_mot.wire(r["2"][0], r["2"][1], ld["1"][0], ld["1"][1])
        s_mot.wire_pwr(*ld["2"], "GND", side="right")

    # 6D: WS2812B (Bottom-Right)
    s_mot.box(149.86, 114.30, 284.48, 165.10, "6D. J19: WS2812B Addressable LED (<=0.6A)")
    j19 = s_mot.comp("CONN_WS2812B", "J19", "WS2812B_LED", 236.22, 139.70, "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
                     "PADS_1x03", "Custom", "WS2812B Addressable LED Pads", "")
    s_mot.conn_pwr(*j19["1"], "+5V", is_gnd=False, dx=7.62)
    r39 = s_mot.comp("R", "R39", "330R", 187.96, 139.70, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-07330RL", "Yageo", "WS2812B Series R", "")
    s_mot.wire_glabel(*r39["1"], "WS2812B_DATA", side="left")
    s_mot.wire(r39["2"][0], r39["2"][1], j19["2"][0], j19["2"][1])
    s_mot.conn_pwr(*j19["3"], "GND", is_gnd=True, dx=7.62)
    SHEETS.append(s_mot)

    # ==========================================================================
    # SHEET 8 (Child 7): MONITORING, TEST POINTS & SPARE GPIOs (A4)
    # ==========================================================================
    s_mon = SheetBuilder("07_Monitoring_Testing.kicad_sch", "07. ADC, Test Points & Spare GPIO", 8, total_sheets=8, paper="A4")

    # 7A: VBAT & Current ADC (Top-Left)
    s_mon.box(12.70, 12.70, 132.08, 104.14, "7A. VBAT Divider (PC0) & ESC Current Filter (PC1)")
    r21 = s_mon.comp("R", "R21", "10k_1%", 45.72, 33.02, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-0710KL", "Yageo", "VBAT Divider Top", "")
    r22 = s_mon.comp("R", "R22", "1.27k_1%", 45.72, 53.34, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-071K27L", "Yageo", "VBAT Divider Bot", "")
    s_mon.wire_pwr(*r21["1"], "+VBAT", side="left")
    s_mon.wire_ortho(r21["2"][0], r21["2"][1], r22["1"][0], r22["1"][1])
    s_mon.wire_pwr(*r22["2"], "GND", side="down")
    s_mon.wire_glabel(*r21["2"], "ADC_VBAT", side="right")
    c29 = s_mon.comp("C", "C29", "100nF/16V", 96.52, 48.26, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "VBAT ADC RC Filter", "", angle=270)
    s_mon.wire_glabel(*c29["1"], "ADC_VBAT", side="left")
    s_mon.wire_pwr(*c29["2"], "GND", side="down")

    r23 = s_mon.comp("R", "R23", "1k", 45.72, 81.28, "Resistor_SMD:R_0402_1005Metric", "RC0402FR-071KL", "Yageo", "Current Sense RC R", "")
    s_mon.wire_glabel(*r23["1"], "ESC_CURR_IN", side="left")
    s_mon.wire_glabel(*r23["2"], "ADC_CURR", side="right")
    c30 = s_mon.comp("C", "C30", "100nF/16V", 96.52, 88.90, "Capacitor_SMD:C_0402_1005Metric", "CC0402KRX7R7BB104", "Yageo", "Current ADC Filter Cap", "", angle=270)
    s_mon.wire_glabel(*c30["1"], "ADC_CURR", side="left")
    s_mon.wire_pwr(*c30["2"], "GND", side="down")

    # 7B: Production Test Points (Bottom-Left)
    s_mon.box(12.70, 109.22, 132.08, 193.04, "7B. Production Power & CAN Test Points")
    tps = [("TP1", "+VBAT", True), ("TP2", "+5V", True), ("TP3", "+9V", True),
           ("TP4", "+3V3", True), ("TP5", "CAN1_TX", False), ("TP6", "CAN1_RX", False)]
    for i, (tref, sig, is_p) in enumerate(tps):
        col, row = i // 3, i % 3
        tp = s_mon.comp("CONN_TP_1P", tref, sig, 33.02 + col * 58.42, 129.54 + row * 22.86,
                        "TestPoint:TestPoint_Pad_D1.0mm", "TP_1MM", "Custom", f"Test Point {sig}", "", in_bom=False)
        if is_p:
            s_mon.conn_pwr(*tp["1"], sig, is_gnd=False, dx=5.08)
        else:
            s_mon.wire_glabel(*tp["1"], sig, side="right")

    # 7C: Spare MCU GPIOs (Right)
    s_mon.box(137.16, 12.70, 284.48, 165.10, "7C. Reserved Spare MCU GPIOs")
    all_spares = ["ADC_SP1", "ADC_SP2", "UART4_TX"] + [SYMBOLS["STM32H743VIT6"]["pins"][p][0] for p in spare_pins]
    for i, sname in enumerate(all_spares):
        col, row = i // 13, i % 13
        xx, yy = 165.10 + col * 66.04, 27.94 + row * 10.16
        s_mon.glabel(xx, yy, sname, angle=180)
        s_mon.wire(xx, yy, xx + 5.08, yy)
        s_mon.nc(xx + 5.08, yy)
    SHEETS.append(s_mon)

    # Write all 7 child sheets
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
    (company "DRONE_FC Aerospace Engineering")
    (comment 1 "Page {sb.sheet_num} of 8 | STM32H743VIT6 | 2S-6S (6.0-25.2V) | 36.5x36.5mm (30.5x30.5mm M3)")
  )
  (lib_symbols
{EMBED_LIB_BLOCK}
  )
{chr(10).join(sb.elements)}
)"""
        with open(os.path.join(OUT_DIR, sb.filename), "w") as f:
            f.write(txt)

    # ==========================================================================
    # PAGE 1: REFERENCE-STYLE ROOT ARCHITECTURE (photo-8.jpg style, A3)
    # Pure hierarchical sheet boxes + real sheet pins + green KiCad wires/labels!
    # ==========================================================================
    root_elems = []
    def r_wire(x1, y1, x2, y2):
        root_elems.append(f"""  (polyline (pts (xy {snap(x1):.2f} {snap(y1):.2f}) (xy {snap(x2):.2f} {snap(y2):.2f}))
    (stroke (width 0.1524) (type default)) (uuid "{uid()}"))""")

    def r_label(x, y, txt, angle=0):
        just = "right" if angle == 180 else "left"
        root_elems.append(f"""  (text "{txt}" (exclude_from_sim no) (at {snap(x):.2f} {snap(y):.2f} 0)
    (effects (font (size 1.27 1.27)) (justify {just})) (uuid "{uid()}"))""")

    # Clean KiCad hierarchical sheet blocks (no paragraphs inside boxes!)
    # (filename, x, y, w, h, left_pins, right_pins)
    SHEET_LAYOUT = {
        "01_Power_Management.kicad_sch":     (20.32, 25.40, 58.42, 76.20, [], [
            "+VBAT", "+5V", "+9V", "+3V3", "+3V3_IMU1", "+3V3_IMU2"
        ]),
        "07_Monitoring_Testing.kicad_sch":   (20.32, 129.54, 58.42, 63.50, [], [
            "ADC_VBAT", "ADC_CURR", "TP_PWR_RAIL", "CAN1_TX", "CAN1_RX"
        ]),
        "02_MCU_Clock_Debug.kicad_sch":    (152.40, 25.40, 96.52, 226.06, [
            "+3V3", "+5V", "ADC_VBAT", "ADC_CURR",
            "SPI1_BUS", "SPI4_BUS", "I2C2_BUS", "SPI3_BUS"
        ], [
            "SPI2_BUS", "UART1_MSP", "VTX_PWR_EN",
            "FDCAN1_BUS", "UART2_GPS", "I2C1_BUS", "UART6_ELRS", "UART3_7",
            "M1_M8_DSHOT", "ESC_CURR_IN", "UART4_RX", "BUZZER_EN", "WS2812B_DATA"
        ]),
        "03_Sensors_Blackbox.kicad_sch":   (20.32, 210.82, 58.42, 53.34, [], [
            "+3V3_IMU1", "+3V3_IMU2", "SPI1_BUS", "SPI4_BUS", "I2C2_BUS", "SPI3_BUS"
        ]),
        "04_Video_OSD_VTX.kicad_sch":      (312.42, 25.40, 86.36, 53.34, [
            "SPI2_BUS", "UART1_MSP", "VTX_PWR_EN"
        ], []),
        "05_Communication.kicad_sch":      (312.42, 93.98, 86.36, 68.58, [
            "FDCAN1_BUS", "UART2_GPS", "I2C1_BUS", "UART6_ELRS", "UART3_7"
        ], []),
        "06_Motors_Aux_IO.kicad_sch":      (312.42, 177.80, 86.36, 63.50, [
            "M1_M8_DSHOT", "ESC_CURR_IN", "UART4_RX", "BUZZER_EN", "WS2812B_DATA"
        ], []),
    }

    sheet_blocks = []
    for sb in SHEETS:
        sx, sy, sw, sh, lpins, rpins = SHEET_LAYOUT[sb.filename]
        sheet_blocks.append(f"""  (sheet (at {sx:.2f} {sy:.2f}) (size {sw:.2f} {sh:.2f}) (fields_autoplaced yes)
    (stroke (width 0.254) (type solid))
    (fill (color 0 0 0 0.0000))
    (uuid "{sb.uuid}")
    (property "Sheetname" "{sb.title}" (at {sx:.2f} {sy - 1.78:.2f} 0) (effects (font (size 1.27 1.27)) (justify left)))
    (property "Sheetfile" "{sb.filename}" (at {sx:.2f} {sy + sh + 2.03:.2f} 0) (effects (font (size 1.143 1.143)) (justify left)))
  )""")
        # Left-edge interface stubs (10.16mm stub)
        for idx, pname in enumerate(lpins):
            py = sy + 10.16 + idx * 7.62
            if sb.filename == "02_MCU_Clock_Debug.kicad_sch":
                r_wire(sx - 10.16, py, sx, py)
                r_label(sx - 11.43, py, pname, angle=180)
            r_label(sx + 1.27, py, pname, angle=0)
        # Right-edge interface stubs (10.16mm stub)
        for idx, pname in enumerate(rpins):
            py = sy + 10.16 + idx * 7.62
            if sb.filename != "02_MCU_Clock_Debug.kicad_sch":
                r_wire(sx + sw, py, sx + sw + 10.16, py)
                r_label(sx + sw + 11.43, py, pname, angle=0)
            root_elems.append(f"""  (text "{pname}" (exclude_from_sim no) (at {snap(sx + sw - 1.27):.2f} {snap(py):.2f} 0)
    (effects (font (size 1.27 1.27)) (justify right)) (uuid "{uid()}"))""")

    # Clean orthogonal bus wires from MCU right stubs (x=259.08) to Video/Comms/Motors left stubs (x=302.26)
    for idx in range(3):
        py = 25.40 + 10.16 + idx * 7.62
        r_wire(248.92, py, 312.42, py)
    for idx in range(5):
        py_mcu = 25.40 + 10.16 + (idx + 3) * 7.62
        py_dst = 93.98 + 10.16 + idx * 7.62
        vx = 281.94 + idx * 2.54
        r_wire(248.92, py_mcu, vx, py_mcu)
        r_wire(vx, py_mcu, vx, py_dst)
        r_wire(vx, py_dst, 312.42, py_dst)
    for idx in range(5):
        py_mcu = 25.40 + 10.16 + (idx + 8) * 7.62
        py_dst = 177.80 + 10.16 + idx * 7.62
        vx = 269.24 + idx * 2.54
        r_wire(248.92, py_mcu, vx, py_mcu)
        r_wire(vx, py_mcu, vx, py_dst)
        r_wire(vx, py_dst, 312.42, py_dst)

    root_txt = f"""(kicad_sch
  (version 20250114)
  (generator "DRONE_FC_Rev6_GA")
  (generator_version "10.0")
  (uuid "{uid()}")
  (paper "A3")
  (title_block
    (title "DRONE_FC Rev 6.0 — 00. Main System Architecture")
    (date "2026-12-30")
    (rev "6.0")
    (company "DRONE_FC Aerospace Engineering")
    (comment 1 "Page 1 of 8 | STM32H743VIT6 | 2S-6S | 5V/3A + 9V/2A(3A pk) | 36.5x36.5mm")
  )
  (lib_symbols)
{chr(10).join(root_elems)}
{chr(10).join(sheet_blocks)}
)"""
    with open(os.path.join(OUT_DIR, "DRONE_FC_Rev6.kicad_sch"), "w") as f:
        f.write(root_txt)

    with open(os.path.join(OUT_DIR, "BOM_DRONE_FC_Rev6.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["Ref", "Value", "MPN", "Manufacturer", "Footprint", "Description", "DNP", "Sheet", "Source"])
        w.writeheader()
        w.writerows(BOM_ITEMS)

    print(f"Generated {len(SYMBOLS)} standard KiCad symbols, {len(SHEETS)} child sheets + 1 root (8 pages total), and {len(BOM_ITEMS)} BOM entries.")
