"""3D Finite Element Analysis (PyNiteFEA) moving-load solver and failure-capacity
evaluator for straw bridge designs.

Sign convention verified directly against PyNiteFEA 3.2.1:
  - Member.axial() > 0  ==> COMPRESSION
  - Member.axial() < 0  ==> TENSION
  - Node.DY < 0         ==> Downward deflection
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from Pynite import FEModel3D

from config import (
    CART_LOAD_N,
    CART_WHEELBASE_M,
    DESIGN_SPAN_M,
    END_BEARING_EXT_M,
    G_ACCEL,
    GLUE_MASS_PER_JOINT_G,
    MOVING_LOAD_STEPS,
    STRAW,
    STRAW_OVERLAP_FACTOR,
    estimate_deck_mass_g,
)
from designs import BridgeDesign, MemberDef


@dataclass
class MemberEnvelope:
    member: MemberDef
    length_m: float
    max_comp_n: float        # >= 0 (worst compression experienced across sweep)
    max_tens_n: float        # >= 0 (magnitude of worst tension experienced)
    axial_at_midload_n: float  # signed axial at mid-span cart position (+comp, -tens)
    euler_pcr_n: float
    yield_cap_n: float
    comp_utilization: float  # max_comp_n / min(euler_pcr_n, yield_cap_n)
    tens_utilization: float  # max_tens_n / joint_cap_n
    governing_sf: float      # safety factor at 500 g moving cart + dead load


@dataclass
class StepResult:
    step_idx: int
    cart_center_m: float
    active_load_n: float
    midspan_deflection_mm: float
    max_deflection_mm: float
    rxn_left_n: float
    rxn_right_n: float
    min_corner_rxn_n: float  # checks for uplift (< 0)
    peak_comp_n: float
    peak_tens_n: float
    member_axials_n: dict[str, float]      # signed (+comp, -tens)
    node_displacements_m: dict[str, tuple[float, float, float]]


@dataclass
class SimulationSummary:
    design: BridgeDesign
    mass_g: dict[str, float]
    max_node_degree: int
    step_results: list[StepResult]
    worst_deflection_step: StepResult
    midspan_step: StepResult
    member_envelopes: dict[str, MemberEnvelope]
    max_midspan_deflection_mm: float
    max_global_deflection_mm: float
    min_buckling_sf: float
    min_overall_sf: float
    governing_member: str
    governing_mode: str
    predicted_failure_cart_g: float
    predicted_efficiency_ratio: float  # predicted_failure_cart_g / total_mass_g
    statics_max_error_n: float


def _build_base_model(design: BridgeDesign) -> tuple[FEModel3D, dict[str, float]]:
    """Construct PyNite FEModel3D with exact straw section/material properties
    and compute nodal dead-load forces (N)."""
    model = FEModel3D()
    model.add_material(
        "Polypropylene",
        E=STRAW.youngs_modulus_pa,
        G=STRAW.shear_modulus_pa,
        nu=STRAW.poissons_ratio,
        rho=STRAW.density_kg_m3,
        fy=STRAW.local_yield_stress_pa,
    )

    # Distinct section names for bundle counts (1x, 2x, etc.)
    bundles_used = sorted({m.bundle_count for m in design.members})
    for bcnt in bundles_used:
        # Parallel independent straws scale A, Iy, Iz, J linearly with bundle count
        # (conservative compared to bonded composite bending stiffness).
        model.add_section(
            f"Straw_{bcnt}x",
            A=STRAW.area_m2 * bcnt,
            Iy=STRAW.moment_of_inertia_m4 * bcnt,
            Iz=STRAW.moment_of_inertia_m4 * bcnt,
            J=STRAW.torsion_constant_m4 * bcnt,
        )

    for node in design.nodes.values():
        model.add_node(node.name, node.x, node.y, node.z)
        if node.support is not None:
            model.def_support(node.name, *node.support)

    nodal_mass_g: dict[str, float] = {k: GLUE_MASS_PER_JOINT_G for k in design.nodes}

    for m in design.members:
        model.add_member(
            m.name,
            m.i_node,
            m.j_node,
            "Polypropylene",
            f"Straw_{m.bundle_count}x",
        )
        if m.pin_ends:
            # Release bending (Ry, Rz) at both ends while keeping torsion (Rx)
            # fixed to avoid spinning-axis singularity in 3D truss elements.
            model.def_releases(
                m.name,
                Ryi=True,
                Rzi=True,
                Ryj=True,
                Rzj=True,
            )
        length_cm = design.member_length_m(m) * 100.0
        m_straw_g = (
            length_cm * m.bundle_count * STRAW.linear_mass_g_per_cm * STRAW_OVERLAP_FACTOR
        )
        nodal_mass_g[m.i_node] += 0.5 * m_straw_g
        nodal_mass_g[m.j_node] += 0.5 * m_straw_g

    # Distribute deck cardboard mass & corner overhang straw mass onto bottom deck nodes
    deck_nodes = [n for n in design.nodes if n.startswith("BF_") or n.startswith("BB_")]
    deck_g = estimate_deck_mass_g(
        span_m=design.span_m + 2.0 * END_BEARING_EXT_M,
        width_m=design.deck_width_m,
    )
    overhang_g = 4.0 * (2.0 * END_BEARING_EXT_M * 100.0) * STRAW.linear_mass_g_per_cm * STRAW_OVERLAP_FACTOR
    per_deck_node_g = (deck_g + overhang_g) / max(len(deck_nodes), 1)
    for dn in deck_nodes:
        nodal_mass_g[dn] += per_deck_node_g

    nodal_dead_n = {k: -(mass_g / 1000.0) * G_ACCEL for k, mass_g in nodal_mass_g.items()}
    return model, nodal_dead_n


def _axle_tributary_loads(
    x_stations: list[float],
    cart_center_m: float,
    total_cart_n: float = CART_LOAD_N,
    wheelbase_m: float = CART_WHEELBASE_M,
) -> tuple[dict[int, float], float]:
    """Distribute 2-axle cart load onto deck station indices [0..N-1].
    Axles outside [0, L] rest on the approach table rather than the bridge.
    Returns (station_idx -> total vertical downward load N at that x-station, active_load_n).
    """
    axle_positions = [cart_center_m - wheelbase_m / 2.0, cart_center_m + wheelbase_m / 2.0]
    axle_load = total_cart_n / 2.0
    station_loads: dict[int, float] = {i: 0.0 for i in range(len(x_stations))}
    active_n = 0.0
    x_min, x_max = x_stations[0], x_stations[-1]

    for xa in axle_positions:
        if xa < x_min - 1e-9 or xa > x_max + 1e-9:
            continue
        xa_clamped = min(max(xa, x_min), x_max)
        active_n += axle_load
        # Find bounding stations
        placed = False
        for i in range(len(x_stations) - 1):
            x0, x1 = x_stations[i], x_stations[i + 1]
            if x0 - 1e-9 <= xa_clamped <= x1 + 1e-9:
                t = (xa_clamped - x0) / (x1 - x0) if x1 > x0 else 0.0
                station_loads[i] += axle_load * (1.0 - t)
                station_loads[i + 1] += axle_load * t
                placed = True
                break
        if not placed:
            station_loads[len(x_stations) - 1] += axle_load

    return station_loads, active_n


def simulate_design(
    design: BridgeDesign,
    n_steps: int = MOVING_LOAD_STEPS,
) -> SimulationSummary:
    """Run full 3D moving-load FEA sweep across `n_steps` cart positions."""
    model, nodal_dead_n = _build_base_model(design)
    mass_g = design.mass_breakdown_g()

    # Apply Dead Load case once
    for node_name, fy_n in nodal_dead_n.items():
        model.add_node_load(node_name, "FY", fy_n, case="Dead")

    # Apply all moving-load positions as separate load cases + combinations in ONE FEA solve!
    x_stations = design.deck_x_stations
    cart_centers = [
        (i / max(n_steps - 1, 1)) * design.span_m for i in range(n_steps)
    ]
    step_meta: list[tuple[int, float, float, str]] = []

    for idx, xc in enumerate(cart_centers):
        case_name = f"Cart_{idx}"
        combo_name = f"Step_{idx}"
        st_loads, active_n = _axle_tributary_loads(x_stations, xc)
        for st_idx, load_down_n in st_loads.items():
            if load_down_n > 0.0:
                model.add_node_load(f"BF_{st_idx}", "FY", -0.5 * load_down_n, case=case_name)
                model.add_node_load(f"BB_{st_idx}", "FY", -0.5 * load_down_n, case=case_name)
        model.add_load_combo(combo_name, {"Dead": 1.0, case_name: 1.0})
        step_meta.append((idx, xc, active_n, combo_name))

    # Also add pure Dead combo & Live-only midspan check
    model.add_load_combo("DeadOnly", {"Dead": 1.0})

    model.analyze_linear(check_stability=True, check_statics=False)

    # Identify support node groups & mid-span deck nodes
    left_supports = [n for n, nd in design.nodes.items() if nd.support is not None and abs(nd.x) < 1e-6]
    right_supports = [n for n, nd in design.nodes.items() if nd.support is not None and abs(nd.x - design.span_m) < 1e-6]
    mid_x = design.span_m / 2.0
    # Find deck nodes closest to mid-span
    bot_nodes = [nd for nd in design.nodes.values() if nd.name.startswith("BF_") or nd.name.startswith("BB_")]
    min_dist = min(abs(nd.x - mid_x) for nd in bot_nodes)
    mid_nodes = [nd.name for nd in bot_nodes if abs(abs(nd.x - mid_x) - min_dist) < 1e-6]

    dead_total_n = -sum(nodal_dead_n.values())
    statics_max_err = 0.0
    step_results: list[StepResult] = []

    # Track envelopes
    max_comp_map: dict[str, float] = {m.name: 0.0 for m in design.members}
    max_tens_map: dict[str, float] = {m.name: 0.0 for m in design.members}
    # Separate Dead-load axial vs Live-only axial to predict exact collapse load
    dead_axial_map: dict[str, float] = {}
    for m in design.members:
        mem = model.members[m.name]
        # Sample along member (start, mid, end) in case of any variation
        vals = [float(mem.axial(frac * design.member_length_m(m), "DeadOnly")) for frac in (0.0, 0.5, 1.0)]
        dead_axial_map[m.name] = max(vals, key=abs)

    for idx, xc, active_n, combo_name in step_meta:
        rxn_l = sum(float(model.nodes[n].RxnFY[combo_name]) for n in left_supports)
        rxn_r = sum(float(model.nodes[n].RxnFY[combo_name]) for n in right_supports)
        min_corner = min(float(model.nodes[n].RxnFY[combo_name]) for n in (left_supports + right_supports))
        err = abs((rxn_l + rxn_r) - (dead_total_n + active_n))
        statics_max_err = max(statics_max_err, err)

        mid_defl_mm = max(abs(float(model.nodes[n].DY[combo_name])) for n in mid_nodes) * 1000.0
        max_defl_mm = max(abs(float(nd.DY[combo_name])) for nd in model.nodes.values()) * 1000.0

        axials: dict[str, float] = {}
        peak_c = 0.0
        peak_t = 0.0
        for m in design.members:
            mem = model.members[m.name]
            L_m = design.member_length_m(m)
            vals = [float(mem.axial(frac * L_m, combo_name)) for frac in (0.0, 0.5, 1.0)]
            a_val = max(vals, key=abs)
            axials[m.name] = a_val
            if a_val > 0:
                peak_c = max(peak_c, a_val)
                max_comp_map[m.name] = max(max_comp_map[m.name], a_val)
            elif a_val < 0:
                peak_t = max(peak_t, -a_val)
                max_tens_map[m.name] = max(max_tens_map[m.name], -a_val)

        disp_map = {
            n: (
                float(nd.DX[combo_name]),
                float(nd.DY[combo_name]),
                float(nd.DZ[combo_name]),
            )
            for n, nd in model.nodes.items()
        }

        step_results.append(
            StepResult(
                step_idx=idx,
                cart_center_m=xc,
                active_load_n=active_n,
                midspan_deflection_mm=mid_defl_mm,
                max_deflection_mm=max_defl_mm,
                rxn_left_n=rxn_l,
                rxn_right_n=rxn_r,
                min_corner_rxn_n=min_corner,
                peak_comp_n=peak_c,
                peak_tens_n=peak_t,
                member_axials_n=axials,
                node_displacements_m=disp_map,
            )
        )

    mid_step = step_results[len(step_results) // 2]
    worst_defl_step = max(step_results, key=lambda s: s.max_deflection_mm)

    # Compute buckling, tension, and ultimate collapse load (cart scaling lambda)
    # Failure happens when Dead + lambda * Live_500g hits Euler P_cr, local yield, or joint cap.
    member_envelopes: dict[str, MemberEnvelope] = {}
    min_buckle_sf = float("inf")
    min_overall_sf = float("inf")
    best_lambda = float("inf")
    gov_member = ""
    gov_mode = ""

    for m in design.members:
        L_m = design.member_length_m(m)
        p_cr = STRAW.euler_buckling_n(L_m, bundle_count=m.bundle_count)
        y_cap = STRAW.local_yield_stress_pa * (STRAW.area_m2 * m.bundle_count)
        comp_cap = min(p_cr, y_cap)
        tens_cap = min(STRAW.single_joint_tension_cap_n * m.bundle_count, y_cap)

        mc = max_comp_map[m.name]
        mt = max_tens_map[m.name]
        cu = mc / comp_cap if comp_cap > 0 else 0.0
        tu = mt / tens_cap if tens_cap > 0 else 0.0

        sf_c = comp_cap / mc if mc > 1e-9 else float("inf")
        sf_t = tens_cap / mt if mt > 1e-9 else float("inf")
        sf_m = min(sf_c, sf_t)

        # Exact live-load multiplier lambda across all 51 cart steps
        a_dead = dead_axial_map[m.name]
        for sr in step_results:
            a_tot = sr.member_axials_n[m.name]
            a_live = a_tot - a_dead
            if a_live > 1e-9:
                lam_c = (comp_cap - a_dead) / a_live
                if lam_c < best_lambda:
                    best_lambda = lam_c
                    gov_member = m.name
                    gov_mode = "Euler Buckling" if p_cr <= y_cap else "Compressive Yield"
            elif a_live < -1e-9:
                lam_t = (tens_cap + a_dead) / (-a_live)
                if lam_t < best_lambda:
                    best_lambda = lam_t
                    gov_member = m.name
                    gov_mode = "Joint/Tensile Limit"

        if mc > 1e-9:
            min_buckle_sf = min(min_buckle_sf, p_cr / mc)
        min_overall_sf = min(min_overall_sf, sf_m)

        member_envelopes[m.name] = MemberEnvelope(
            member=m,
            length_m=L_m,
            max_comp_n=mc,
            max_tens_n=mt,
            axial_at_midload_n=mid_step.member_axials_n[m.name],
            euler_pcr_n=p_cr,
            yield_cap_n=y_cap,
            comp_utilization=cu,
            tens_utilization=tu,
            governing_sf=sf_m,
        )

    predicted_failure_g = max(0.0, best_lambda) * 500.0
    total_mass_g = mass_g["total_g"]
    eff_ratio = predicted_failure_g / total_mass_g if total_mass_g > 0 else 0.0

    return SimulationSummary(
        design=design,
        mass_g=mass_g,
        max_node_degree=design.max_node_degree(),
        step_results=step_results,
        worst_deflection_step=worst_defl_step,
        midspan_step=mid_step,
        member_envelopes=member_envelopes,
        max_midspan_deflection_mm=max(s.midspan_deflection_mm for s in step_results),
        max_global_deflection_mm=worst_defl_step.max_deflection_mm,
        min_buckling_sf=min_buckle_sf,
        min_overall_sf=min_overall_sf,
        governing_member=gov_member,
        governing_mode=gov_mode,
        predicted_failure_cart_g=predicted_failure_g,
        predicted_efficiency_ratio=eff_ratio,
        statics_max_error_n=statics_max_err,
    )
