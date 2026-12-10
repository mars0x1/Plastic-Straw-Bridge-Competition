"""Master runner for ENGR002 Straw Bridge 5-Design 3D FEA Simulation Suite."""

from __future__ import annotations

import json
from pathlib import Path

from config import (
    CART_LOAD_N,
    DESIGN_SPAN_M,
    MAX_BRIDGE_MASS_G,
    MAX_HEIGHT_ABOVE_DECK_M,
    MIN_CLEAR_SPAN_M,
    MIN_DECK_WIDTH_M,
    STRAW,
)
from decision_matrix import (
    compute_decision_matrix,
    plot_decision_matrix,
    run_sensitivity_analysis,
)
from designs import get_all_designs
from dxf_exporter import export_design_dxfs
from fea_engine import SimulationSummary, simulate_design
from visualizer import (
    export_interactive_3d_html,
    export_moving_load_gif,
    plot_cross_design_comparison,
    plot_design_dashboard,
    plot_moving_load_curves,
)


def _check_constraints(s: SimulationSummary) -> dict[str, bool]:
    d = s.design
    min_rxn = min(r.min_corner_rxn_n for r in s.step_results)
    return {
        "clear_span_ge_50cm": d.span_m >= MIN_CLEAR_SPAN_M,
        "mass_le_150g": s.mass_g["total_g"] <= MAX_BRIDGE_MASS_G,
        "width_ge_8cm": d.deck_width_m >= MIN_DECK_WIDTH_M,
        "height_le_25cm": d.max_height_m <= MAX_HEIGHT_ABOVE_DECK_M,
        "no_support_uplift": min_rxn >= 0.0,
        "statics_equilibrium_ok": s.statics_max_error_n < 1e-6,
        "passes_500g_cart": s.min_overall_sf >= 1.0,
    }


def _write_markdown_report(
    summaries: list[SimulationSummary],
    matrix_rows,
    sensitivity,
    out_path: Path,
) -> None:
    winner = matrix_rows[0]
    win_sum = next(s for s in summaries if s.design.key == winner.design_key)

    lines: list[str] = []
    lines.append("# ENGR002 Straw Bridge — 5-Design 3D FEA & Decision Matrix Results\n")
    lines.append("## 1. Material & Simulation Parameters\n")
    lines.append(f"- **Straw Model:** {STRAW.name}")
    lines.append(
        f"- **Geometry:** $D_o = {STRAW.outer_diameter_m*1000:.2f}\\text{{ mm}}$, "
        f"$t = {STRAW.wall_thickness_m*1000:.2f}\\text{{ mm}}$, "
        f"$A = {STRAW.area_m2*1e6:.3f}\\text{{ mm}}^2$, "
        f"$I = {STRAW.moment_of_inertia_m4*1e12:.3f}\\text{{ mm}}^4$"
    )
    lines.append(
        f"- **Stiffness & Mass:** $E_{{\\text{{eff}}}} = {STRAW.youngs_modulus_pa/1e9:.2f}\\text{{ GPa}}$, "
        f"$\\rho_L = {STRAW.linear_mass_g_per_cm:.4f}\\text{{ g/cm}}$ "
        f"(+10% joint overlap + $0.45\\text{{ g/node}}$ glue + cardboard deck)"
    )
    lines.append(
        f"- **Moving Load:** $500\\text{{ g}}$ ($4.903\\text{{ N}}$) 2-axle cart ($8.0\\text{{ cm}}$ wheelbase) "
        f"swept across $51$ steps ($0 \\rightarrow {DESIGN_SPAN_M*100:.1f}\\text{{ cm}}$)\n"
    )

    lines.append("## 2. Constraint Compliance & 3D FEA Comparison Table\n")
    lines.append(
        "| Design | Mass (g) | Height (cm) | Width (cm) | Max Sag (mm) | Min Buckling SF | "
        "Governing Mode | Pred. Collapse (g) | Efficiency (Load/Wt) | Statics Err (N) |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---|---:|---:|---:|")
    for s in summaries:
        d = s.design
        lines.append(
            f"| {d.short_name} | {s.mass_g['total_g']:.1f} | {d.max_height_m*100:.2f} | "
            f"{d.deck_width_m*100:.1f} | {s.max_midspan_deflection_mm:.3f} | "
            f"{s.min_buckling_sf:.2f}x | {s.governing_member} ({s.governing_mode}) | "
            f"{s.predicted_failure_cart_g:.0f} | {s.predicted_efficiency_ratio:.1f}x | "
            f"{s.statics_max_error_n:.1e} |"
        )

    lines.append("\n## 3. Weighted Decision Matrix Ranking\n")
    lines.append(
        "| Rank | Design | Efficiency (25%) | Deflection (20%) | Buckling SF (20%) | "
        "Buildability (15%) | Weight Margin (10%) | Creativity (10%) | **Total (/10)** |"
    )
    lines.append("|---:|---|---:|---:|---:|---:|---:|---:|---:|")
    for r in matrix_rows:
        sc = r.scores_10
        lines.append(
            f"| **#{r.rank}** | {r.short_name} | {sc['efficiency']:.2f} | {sc['deflection']:.2f} | "
            f"{sc['buckling_sf']:.2f} | {sc['buildability']:.2f} | {sc['weight_margin']:.2f} | "
            f"{sc['creativity']:.2f} | **{r.total_score_10:.2f}** |"
        )

    lines.append("\n## 4. Sensitivity Analysis (Winner Check Across 5 Weight Profiles)\n")
    lines.append("| Weight Scenario | #1 Rank (Score) | #2 Rank (Score) |")
    lines.append("|---|---|---|")
    for scen, ranked in sensitivity.items():
        lines.append(
            f"| {scen} | **{ranked[0][0]}** ({ranked[0][1]:.2f}) | {ranked[1][0]} ({ranked[1][1]:.2f}) |"
        )

    # Hand calculation cross-check for winner at mid-span load
    mid_sr = win_sum.midspan_step
    lines.append(f"\n## 5. Hand-Calculation Equilibrium Cross-Check ({win_sum.design.short_name})\n")
    lines.append(
        f"At mid-span ($x = {mid_sr.cart_center_m*100:.1f}\\text{{ cm}}$), total vertical downward load is "
        f"$W_{{\\text{{dead}}}} + W_{{\\text{{cart}}}} = {mid_sr.rxn_left_n + mid_sr.rxn_right_n:.3f}\\text{{ N}}$ "
        f"(cart alone $= {CART_LOAD_N:.3f}\\text{{ N}}$)."
    )
    lines.append(
        f"- **Left Support Sum $R_L$:** ${mid_sr.rxn_left_n:.3f}\\text{{ N}}$ | "
        f"**Right Support Sum $R_R$:** ${mid_sr.rxn_right_n:.3f}\\text{{ N}}$"
    )
    lines.append(
        f"- **Peak Mid-Span Bending Moment (live load):** "
        f"$M_{{\\max}} \\approx \\frac{{P L}}{{4}} - \\frac{{P w_b}}{{8}} = "
        f"\\frac{{{CART_LOAD_N:.3f} \\times {DESIGN_SPAN_M:.3f}}}{{4}} - "
        f"\\frac{{{CART_LOAD_N:.3f} \\times 0.080}}{{8}} = "
        f"{(CART_LOAD_N*DESIGN_SPAN_M/4.0 - CART_LOAD_N*0.080/8.0):.4f}\\text{{ N}}\\cdot\\text{{m}}$"
    )
    gov_env = win_sum.member_envelopes[win_sum.governing_member]
    lines.append(
        f"- **Governing Member (`{win_sum.governing_member}`):** $L = {gov_env.length_m*100:.2f}\\text{{ cm}}$, "
        f"Max Comp $= {gov_env.max_comp_n:.2f}\\text{{ N}}$, Euler $P_{{\\text{{cr}}}} = {gov_env.euler_pcr_n:.2f}\\text{{ N}}$, "
        f"SF $= {gov_env.governing_sf:.2f}\\times$.\n"
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    root = Path(__file__).resolve().parent
    plots_dir = root / "plots"
    html_dir = root / "interactive"
    gif_dir = root / "animations"
    dxf_dir = root / "dxf"
    results_dir = root / "results"

    designs = get_all_designs()
    summaries: list[SimulationSummary] = []

    for d in designs:
        print(f"Simulating {d.title}...")
        s = simulate_design(d)
        checks = _check_constraints(s)
        assert all(checks.values()), f"Constraint failure in {d.key}: {checks}"
        summaries.append(s)

        plot_design_dashboard(s, plots_dir / f"{d.key}_analysis.png")
        plot_moving_load_curves(s, plots_dir / f"{d.key}_moving_load.png")
        export_interactive_3d_html(s, html_dir / f"{d.key}_3d.html")
        export_moving_load_gif(s, gif_dir / f"{d.key}_moving_cart.gif")
        export_design_dxfs(d, dxf_dir)

    plot_cross_design_comparison(summaries, plots_dir / "00_cross_design_comparison.png")

    matrix_rows = compute_decision_matrix(summaries)
    sensitivity = run_sensitivity_analysis(summaries)
    plot_decision_matrix(matrix_rows, sensitivity, plots_dir / "01_decision_matrix.png")

    _write_markdown_report(
        summaries, matrix_rows, sensitivity, results_dir / "ENGR002_Simulation_Report.md"
    )

    # Save structured JSON summary
    json_payload = {
        "designs": [
            {
                "key": s.design.key,
                "title": s.design.title,
                "short_name": s.design.short_name,
                "span_cm": round(s.design.span_m * 100, 2),
                "width_cm": round(s.design.deck_width_m * 100, 2),
                "height_cm": round(s.design.max_height_m * 100, 2),
                "mass_g": {k: round(v, 3) for k, v in s.mass_g.items()},
                "max_node_degree": s.max_node_degree,
                "max_midspan_deflection_mm": round(s.max_midspan_deflection_mm, 4),
                "max_global_deflection_mm": round(s.max_global_deflection_mm, 4),
                "min_buckling_sf": round(s.min_buckling_sf, 3),
                "min_overall_sf": round(s.min_overall_sf, 3),
                "governing_member": s.governing_member,
                "governing_mode": s.governing_mode,
                "predicted_failure_cart_g": round(s.predicted_failure_cart_g, 1),
                "predicted_efficiency_ratio": round(s.predicted_efficiency_ratio, 2),
                "statics_max_error_n": s.statics_max_error_n,
                "constraints": _check_constraints(s),
            }
            for s in summaries
        ],
        "decision_matrix": [
            {
                "rank": r.rank,
                "key": r.design_key,
                "short_name": r.short_name,
                "scores_10": {k: round(v, 3) for k, v in r.scores_10.items()},
                "total_score_10": round(r.total_score_10, 3),
            }
            for r in matrix_rows
        ],
        "sensitivity": {
            scen: [(name, round(score, 3)) for name, score in ranked]
            for scen, ranked in sensitivity.items()
        },
    }
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "simulation_summary.json").write_text(
        json.dumps(json_payload, indent=2), encoding="utf-8"
    )
    print("ALL 5 SIMULATIONS, VISUALS, GIFS, DXFS & DECISION MATRIX COMPLETE!")


if __name__ == "__main__":
    main()
