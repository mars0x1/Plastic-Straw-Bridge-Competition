# Drinking Straw Strength, Joint Connections & Fabrication Guide

This guide explains **exactly what our 3D FEA model accounts for**, **where real plastic drinking straws fail first**, and **how to connect straws properly** so the physical bridge performs as close to simulation as possible.

---

## 1. What the Simulation Models vs. Real Straw Behavior

### Modeled in Our 3D FEA (`config.py` / `fea_engine.py`)
- **Cross-Section:** Hollow polypropylene cylinder, $D_o = 6.0\text{ mm}$, wall thickness $t = 0.25\text{ mm}$ ($A = 4.516\text{ mm}^2$, $I = 18.70\text{ mm}^4$).
- **Stiffness & Mass:** $E_{\text{eff}} = 1.40\text{ GPa}$, linear density $\rho_L = 0.0411\text{ g/cm}$ ($\approx 0.86\text{ g}$ per $21\text{ cm}$ straw), $+10\%$ nested overlap allowance, $+0.45\text{ g}$ glue per joint node, $+250\text{ gsm}$ thin-cardboard deck.
- **Global Euler Buckling:** Every compression member is checked against conservative pinned-end Euler buckling:

$$
P_{\text{cr}} = \frac{\pi^2 E_{\text{eff}} I}{(K L)^2}, \qquad K = 1.0
$$

- **Tension / Joint Cap:** $45\text{ N}$ single-straw joint capacity ($90\text{ N}$ for $2\times$ bundled members).

### Why Real Straws Can Fail Earlier Than Ideal Euler Buckling (Critical Lab Notes)
1. **Local Wall Kinking / Ovalization:** Thin plastic straws are hollow shells. Pushing transversely on a straw wall or **pinching a straw flat** at a joint removes $>70\%$ of its local buckling resistance and causes a sharp plastic crease around $12\text{--}25\text{ N}$.
2. **Accordion Bendy Sections:** Standard flexi-straws have a corrugated bend zone that collapses instantly under compression. **Always cut off bendy segments** or buy straight drinking / smoothie straws.
3. **Hot-Glue Heat Damage:** High-temperature hot-glue guns soften polypropylene and melt thin straw walls, creating weak kinks and adding excessive weight ($0.8\text{--}1.5\text{ g}$ per sloppy blob).

---

## 2. Recommended Straw Selection & Joint Connection Methods

### A. Choosing the Right Straws (100% Rule-Compliant)
- Use **straight, rigid polypropylene (PP) drinking straws** ($6\text{--}8\text{ mm}$ OD, thicker wall if allowed; avoid paper straws if moisture/glue softens them, and avoid flex-elbow sections in load paths).
- **Pre-Build Calibration (5 minutes):** Weigh $10$ straws together on a $0.1\text{ g}$ kitchen scale and test $1$ vertical straw of length $15\text{ cm}$ pressing down onto the kitchen scale until it buckles. Update `config.py` with the measured numbers and re-run `run_suite.py` / `interactive_sim.py`.

### B. Joint Connection System (Engineered for Zero Kinks & Light Weight)

1. **Inline Chord Splicing — Slotted-Telescope Insert (1.5–2.0 cm overlap):**
   - Make a tiny longitudinal slit ($1.5\text{ cm}$) at the end of straw A, gently taper it, slide it **inside** straw B by $1.5\text{--}2.0\text{ cm}$, and seal the seam with a thin glue ring. Never butt-glue straws end-to-end!
2. **Node Gussets & Saddle Joints (Straws + Glue Only — Remember: Cardboard is for Deck Only!):**
   - Because ENGR002 rules allow cardboard **only for the deck surface**, make all structural joint reinforcements out of **cut straw collars**:
     - Cut a $1.5\text{ cm}$ straw piece, slit it lengthwise, and snap it around the main chord at high-stress joints (especially K-nodes and end supports) before gluing diagonals to it. This prevents diagonal compression from crushing the chord wall!
     - Trim diagonal ends into a shallow U-notch ("fish-mouth") so they seat smoothly around the chord rather than pinching the diagonal completely flat.
3. **Coaxial Double-Straw Reinforcement (`2x` Nested Members):**
   - For high-compression chords/end-posts (`Camelback 3D` top chord/end-posts, or optional `K-Truss` end-posts), slit a second straw lengthwise, roll it slightly tighter, and slide it **inside** the outer straw with tiny glue dabs at the ends.
4. **Glue Discipline (Mass Control):**
   - Use **low-temp hot glue** (minimal beads, never melted pools) or craft/plastic adhesive tested on 2 scrap straws first. Weigh your glue stick before and after building to track glue mass precisely against the $150\text{ g}$ limit.

---

## 3. Cardboard Deck Integration & Support Bearing Pads

- **Deck Attachment:** Glue the flat thin-cardboard deck strip ($56\text{ cm} \times 9.5\text{--}10.0\text{ cm}$) cleanly across the **top face of the bottom cross-beams**, keeping the rolling surface completely smooth and bump-free.
- **Free-Resting Support Pads:** At $x = 0$ and $x = 52\text{ cm}$, extend bottom chords by $2\text{ cm}$ each end ($56\text{ cm}$ overall length) and keep the underside flat so the bridge rests squarely on both supports without wobbling or needing tape/clamps.
