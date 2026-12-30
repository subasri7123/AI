# DRONE_FC Rev 6.0 — Baseline vs. Compact 8-Page Netlist Comparison Report

**Baseline:** 17-page hierarchical schematic (`Rev6_Phase3_Backup/DRONE_FC_Rev6.net`)  
**Redesigned:** 8-page compact hierarchical schematic (`Rev6_Phase3/DRONE_FC_Rev6.net`)  
**Verification Tool:** `kicad-cli sch export netlist` (KiCad `10.0.9`) + exact Python structural set comparison

---

## 1. Summary Parity Table

| Metric | Baseline (17 Pages) | Compact Redesign (8 Pages) | Delta / Status |
| :--- | :---: | :---: | :---: |
| **Total Components** | `137` | `137` | **0 (100% Exact Match)** |
| **In-BOM Components** | `129` | `129` | **0 (100% Exact Match)** |
| **Out-of-BOM Test Points** | `8` (`TP1–TP8`) | `8` (`TP1–TP8`) | **0 (100% Exact Match)** |
| **Component Values & Footprints** | `137` | `137` | **0 Differences** |
| **Named Nets** | `99` | `99` | **0 Missing / 0 Extra / 0 Node Diffs** |
| **Local / Unconnected Nets** | `1` | `1` | **0 Differences** |
| **ERC Errors** | `0` | `0` | **PASS (0 Errors)** |
| **ERC Warnings** | `137` (`footprint_link_issues`) | `137` (`footprint_link_issues`) | **0 Pin/Wire/Off-Grid Warnings** |

---

## 2. Verification Conclusion
1. **Zero Lost Connections:** Every `(Ref, Pin)` node membership across all `99` named nets and `1` local net is 100% identical between the 17-page baseline and the 8-page compact redesign.
2. **Zero Merged Nets:** No unintended net merges or splits occurred during sheet consolidation.
3. **BOM & Footprint Parity:** Every reference designator (`C1–C41`, `D1–D2`, `D5`, `FB1`, `J1–J16`, `J19`, `JP1`, `L1–L4`, `LD1–LD3`, `Q1`, `Q4–Q8`, `R1–R39`, `R48`, `SW1`, `TP1–TP8`, `U1–U3`, `U5–U9`, `U11–U17`, `Y1–Y2`), value, MPN, and footprint matches the baseline 1:1.
