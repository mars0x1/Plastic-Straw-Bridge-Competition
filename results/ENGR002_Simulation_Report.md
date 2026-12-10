# ENGR002 Straw Bridge — 5-Design 3D FEA & Decision Matrix Results

## 1. Material & Simulation Parameters

- **Straw Model:** Calibrated Black PP Straw (7.5 mm OD, 3.3 kg @ 15 cm)
- **Geometry:** $D_o = 7.50\text{ mm}$, $t = 0.25\text{ mm}$, $A = 5.694\text{ mm}^2$, $I = 37.457\text{ mm}^4$
- **Stiffness & Mass:** $E_{\text{eff}} = 1.85\text{ GPa}$, $\rho_L = 0.0518\text{ g/cm}$ (+10% joint overlap + $0.45\text{ g/node}$ glue + cardboard deck)
- **Moving Load:** $500\text{ g}$ ($4.903\text{ N}$) 2-axle cart ($8.0\text{ cm}$ wheelbase) swept across $51$ steps ($0 \rightarrow 52.0\text{ cm}$)

## 2. Constraint Compliance & 3D FEA Comparison Table

| Design | Mass (g) | Height (cm) | Width (cm) | Max Sag (mm) | Min Buckling SF | Governing Mode | Pred. Collapse (g) | Efficiency (Load/Wt) | Statics Err (N) |
|---|---:|---:|---:|---:|---:|---|---:|---:|---:|
| 1. Warren | 56.9 | 11.26 | 10.0 | 0.179 | 16.05x | TC_B_1 (Euler Buckling) | 8504 | 149.4x | 4.0e-14 |
| 2. Pratt | 69.2 | 14.00 | 10.0 | 0.156 | 10.89x | EP_R_B (Euler Buckling) | 5839 | 84.4x | 3.3e-14 |
| 3. K-Truss | 82.2 | 15.00 | 10.0 | 0.107 | 36.50x | BC_B_2 (Joint/Tensile Limit) | 13725 | 167.0x | 1.0e-13 |
| 4. Tied-Arch | 68.8 | 18.00 | 10.0 | 0.113 | 15.06x | AR_5_F (Euler Buckling) | 8070 | 117.3x | 3.2e-14 |
| 5. Camelback 3D | 80.4 | 19.00 | 11.0 | 0.071 | 21.96x | DP_R2_B (Euler Buckling) | 10795 | 134.2x | 4.1e-14 |

## 3. Weighted Decision Matrix Ranking

| Rank | Design | Efficiency (25%) | Deflection (20%) | Buckling SF (20%) | Buildability (15%) | Weight Margin (10%) | Creativity (10%) | **Total (/10)** |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| **#1** | 3. K-Truss | 10.00 | 6.65 | 10.00 | 6.34 | 7.28 | 8.00 | **8.31** |
| **#2** | 5. Camelback 3D | 8.04 | 10.00 | 6.02 | 8.00 | 7.47 | 9.60 | **8.12** |
| **#3** | 1. Warren | 8.95 | 4.00 | 4.40 | 10.00 | 10.00 | 5.50 | **6.97** |
| **#4** | 4. Tied-Arch | 7.03 | 6.32 | 4.13 | 8.00 | 8.73 | 8.80 | **6.80** |
| **#5** | 2. Pratt | 5.05 | 4.58 | 2.98 | 8.00 | 8.68 | 6.50 | **5.49** |

## 4. Sensitivity Analysis (Winner Check Across 5 Weight Profiles)

| Weight Scenario | #1 Rank (Score) | #2 Rank (Score) |
|---|---|---|
| Baseline (Plan) | **3. K-Truss** (8.31) | 5. Camelback 3D (8.12) |
| Efficiency-Focused | **3. K-Truss** (8.66) | 5. Camelback 3D (8.02) |
| Stiffness-Focused | **5. Camelback 3D** (8.42) | 3. K-Truss (7.99) |
| Buildability-Focused | **5. Camelback 3D** (8.12) | 3. K-Truss (7.75) |
| Equal Weights | **5. Camelback 3D** (8.19) | 3. K-Truss (8.05) |

## 5. Hand-Calculation Equilibrium Cross-Check (3. K-Truss)

At mid-span ($x = 26.0\text{ cm}$), total vertical downward load is $W_{\text{dead}} + W_{\text{cart}} = 5.709\text{ N}$ (cart alone $= 4.903\text{ N}$).
- **Left Support Sum $R_L$:** $2.855\text{ N}$ | **Right Support Sum $R_R$:** $2.855\text{ N}$
- **Peak Mid-Span Bending Moment (live load):** $M_{\max} \approx \frac{P L}{4} - \frac{P w_b}{8} = \frac{4.903 \times 0.520}{4} - \frac{4.903 \times 0.080}{8} = 0.5884\text{ N}\cdot\text{m}$
- **Governing Member (`BC_B_2`):** $L = 8.67\text{ cm}$, Max Comp $= 0.00\text{ N}$, Euler $P_{\text{cr}} = 91.05\text{ N}$, SF $= 25.14\times$.
