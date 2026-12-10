# Plastic Straw Bridge Competition — ENGR002 Anti-Buckling K-Truss

**Beirut Arab University (BAU) — Faculty of Engineering**  
**Course:** ENGR002: Introduction to Engineering (Fall 2026)  
**Instructor:** Dr. Ziad Osman  

## Team Members & Accreditation
- **Marcel Samer Malaeb** (ID: `202704219`)
- **Ahmed Almasri** (ID: `202702818`, Section A)
- **Ahmed Safa** (ID: `202702102`)
- **Mohamed Nassar** (ID: `202602521`)
- **Hachem Hachem** (ID: `202701637`, Section C)

---

## Interactive 3D Simulators & Documentation (Live Web Links)
- **Main Interactive Project Hub:** https://mars0x1.github.io/Plastic-Straw-Bridge-Competition/
- **5-Design 3D Moving-Cart Simulator:** https://mars0x1.github.io/Plastic-Straw-Bridge-Competition/interactive/bridge_simulator_3d.html
- **K-Truss 3D Build & 15 cm Piers Guide:** https://mars0x1.github.io/Plastic-Straw-Bridge-Competition/interactive/k_truss_build_guide_3d.html
- **Technical Report (PDF):** [`submission/ENGR002_Technical_Report.pdf`](submission/ENGR002_Technical_Report.pdf)
- **Final Presentation Slides (PPTX / PDF):** [`submission/ENGR002_Final_Presentation.pptx`](submission/ENGR002_Final_Presentation.pptx) | [`submission/ENGR002_Final_Presentation.pdf`](submission/ENGR002_Final_Presentation.pdf)

---

## Project Overview
1. **Material Calibration First:** Measured our actual 7.5 mm black polypropylene straws (`12.0 g` per 10 wrapped 23 cm straws; `3,300 g` vertical compression load on a 15.0 cm specimen) to calibrate effective stiffness (`E_eff = 1.85 GPa`).
2. **Multi-Solver Cross-Verification:** Exported and solved all five 3D truss models (`Warren`, `Pratt`, `K-Truss`, `Tied-Arch`, `Camelback 3D`) in both `PyNiteFEA` and `Autodesk Robot Structural Analysis Professional 2027` (`.rtd` files in `robot/`) with `0.0000 mm` mid-span deflection difference at baseline.
3. **Winner Selection (`Design 3 — Anti-Buckling K-Truss`):** Ranked #1 (`8.31 / 10`) under weighted decision criteria, with `82.2 g` estimated model mass (`<= 150 g` limit), `0.107 mm` peak simulated sag under a `500 g` moving cart, `36.50x` buckling safety factor, and `13,725 g` predicted structural capacity.

## Repository Structure
- `config.py`, `designs.py`, `fea_engine.py`, `decision_matrix.py`, `run_suite.py` — Parametric 3D bridge definitions, moving-load FEA sweep, and weighted decision matrix.
- `robot_bridge.py`, `robot/`, `dxf_exporter.py`, `dxf/` — Native Autodesk Robot 2027 `.rtd` models and `.dxf` CAD wireframes for all 5 bridge architectures.
- `interactive/`, `interactive_sim.py`, `generate_3d_build_guide.py` — Standalone Three.js & Plotly interactive 3D simulators and assembly workbenches.
- `plots/`, `animations/`, `build_guide/` — Engineering charts, 3D structural renders, animated cart crossings, and 1:1 printable A4 templates.
- `submission/` — Final Technical Report PDF and 5-minute Presentation PPTX/PDF.

## License & Free Use Attribution
This repository — including all source code, simulation scripts, CAD/FEA models, interactive 3D websites, documentation, and research data — is released under the **[MIT License](LICENSE)**.  
Anyone is free to use, study, copy, modify, publish, or distribute any part of this project for research, coursework, or engineering work, provided proper copyright attribution/credit is retained for the authors listed above.
