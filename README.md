# Plastic Straw Bridge Competition — ENGR002 Anti-Buckling K-Truss

**Beirut Arab University (BAU) — Faculty of Engineering**  
**Course:** ENGR002: Introduction to Engineering (Fall 2026)  
**Instructor:** Dr. Ziad Osman  

## Live Interactive 3D Website & Links
- **Main Project Website (Interactive Hub):** https://mars0x1.github.io/Plastic-Straw-Bridge-Competition/
- **Interactive 3D Moving-Cart Simulator Website (All 5 Designs):** https://mars0x1.github.io/Plastic-Straw-Bridge-Competition/interactive/bridge_simulator_3d.html
- **Interactive 3D Build Guide & 15 cm Support Piers:** https://mars0x1.github.io/Plastic-Straw-Bridge-Competition/interactive/k_truss_build_guide_3d.html
- **Final Technical Report (PDF):** [`submission/ENGR002_Technical_Report.pdf`](submission/ENGR002_Technical_Report.pdf)
- **Final Presentation Slides (PPTX / PDF):** [`submission/ENGR002_Final_Presentation.pptx`](submission/ENGR002_Final_Presentation.pptx) | [`submission/ENGR002_Final_Presentation.pdf`](submission/ENGR002_Final_Presentation.pdf)

---

## Team Members & Attribution
- **Marcel Samer Malaeb** (ID: `202704219`)
- **Ahmad Almasri** (ID: `202702818`, Sec. A)
- **Ahmad Safa** (ID: `202702102`)
- **Mohamed Nassar** (ID: `202602521`)
- **Hachem Hachem** (ID: `202701637`)
- **Hamza Maatouk** (ID: `202704280`)

---

## 1. Selected Winner: Anti-Buckling K-Truss 3D Model
Our chosen design (`Design 3`) uses mid-height K-nodes to cut tall vertical straw lengths in half (`7.5 cm`), end sub-struts to brace the `60°` inclined end posts, and zig-zag top and bottom bracing to keep the 3D frame rigid under rolling loads.

![Design 3 Anti-Buckling K-Truss 3D Structural Model](plots/08_k_truss_3d_showcase.png)

### Live 500 g Moving-Cart Simulation (**Red = Compression**, **Blue = Tension**)
As the 500 g two-axle cart crosses the bridge, internal forces shift continuously bay by bay while mid-span deflection stays tiny (`~0.107 mm` simulated):

![K-Truss Moving 500 g Cart Force Animation](animations/k_truss_moving_cart.gif)

![K-Truss Moving Load Influence Lines and Force Dashboard](plots/k_truss_analysis.png)

---

## 2. Calibration First (Real Black Straws)
Before comparing any bridge topologies, we calibrated our simulation directly from measurements on our real polypropylene straws:
- **Outer Diameter:** `7.5 mm` (`0.7–0.8 cm`)
- **Weight Measurement:** `10` wrapped `23.0 cm` straws weighed `12.0 g` (`~0.0518 g/cm`)
- **Varying-Load Test (15.0 cm Upright Straw):** Sustained `3,300 g` (`3.3 kg`) on a digital scale before buckling failure

![3-Step Real-Straw Calibration Workflow](plots/09_calibration_flow.png)

---

## 3. All Five 3D Bridge Concepts & Decision Ranking
We built and simulated **five full 3D truss designs** under the calibrated straw properties and moving 500 g cart (`Warren`, `Pratt`, `K-Truss`, `Tied-Arch`, and `Camelback 3D`):

![Five Candidate 3D Truss Models Evaluated](plots/07_all_5_designs_3d_gallery.png)

| Cross-Design Metrics | Weighted Decision Matrix |
|---|---|
| ![5-Design Metrics](plots/00_cross_design_comparison.png) | ![Decision Matrix](plots/01_decision_matrix.png) |

- Explore interactive 3D viewers directly in your browser:
  - [`3. K-Truss (#1 Winner)`](https://mars0x1.github.io/Plastic-Straw-Bridge-Competition/interactive/k_truss_3d.html)
  - [`5. Camelback 3D`](https://mars0x1.github.io/Plastic-Straw-Bridge-Competition/interactive/camelback_space_3d.html)
  - [`1. Warren Truss`](https://mars0x1.github.io/Plastic-Straw-Bridge-Competition/interactive/warren_3d.html)
  - [`4. Tied-Arch Truss`](https://mars0x1.github.io/Plastic-Straw-Bridge-Competition/interactive/tied_arch_3d.html)
  - [`2. Pratt Truss`](https://mars0x1.github.io/Plastic-Straw-Bridge-Competition/interactive/pratt_3d.html)

---

## 4. Planned Assembly & 15 cm Free-Resting Support Piers

| Constraints & 51 cm Clear Gap | 5-Joint Assembly Steps | 15 cm Free-Resting Piers |
|---|---|---|
| ![Constraints](build_guide/01_constraints_and_supports.png) | ![All 5 Joints](build_guide/04_all_joints_3step_visual.png) | ![15 cm Piers](build_guide/06_high_pole_piers_guide.png) |

---

## Repository Structure
- `config.py`, `designs.py`, `fea_engine.py`, `decision_matrix.py`, `run_suite.py` — Parametric 3D bridge definitions, calibrated moving-load simulation, and decision matrix ranking.
- `dxf/`, `robot/` — CAD wireframes (`.dxf`) and structural files (`.rtd`) for all 5 architectures.
- `interactive/`, `interactive_sim.py`, `generate_3d_build_guide.py` — Standalone Three.js & Plotly interactive 3D simulators and assembly guides.
- `plots/`, `animations/`, `build_guide/` — Engineering charts, 3D renders, moving-load GIFs, and 1:1 printable A4 blueprints.
- `submission/` — Final ENGR002 Technical Report PDF and 7-slide Presentation PPTX/PDF.

## License & Free Use Attribution
This repository — including all source code, simulation scripts, CAD/3D models, interactive 3D websites, and research — is released under the **[MIT License](LICENSE)**.  
Anyone is free to use, study, copy, modify, or share this project for research, coursework, or competition design, provided credit/attribution is retained for the authors listed above.
