"""Quick verification test for all 5 3D bridge FEA models."""

from designs import get_all_designs
from fea_engine import simulate_design


def main() -> None:
    for d in get_all_designs():
        s = simulate_design(d)
        mg = s.mass_g
        min_rxn = min(r.min_corner_rxn_n for r in s.step_results)
        print(f"=== {d.title} ===")
        print(
            f"  Mass: {mg['total_g']:.2f} g "
            f"(straw {mg['straw_g']:.2f}g + deck {mg['deck_g']:.2f}g + glue {mg['glue_g']:.2f}g)"
        )
        print(
            f"  Nodes: {int(mg['node_count'])}, Members: {int(mg['member_count'])}, "
            f"MaxDegree: {s.max_node_degree}"
        )
        print(
            f"  Max midspan defl: {s.max_midspan_deflection_mm:.4f} mm | "
            f"Max global defl: {s.max_global_deflection_mm:.4f} mm"
        )
        print(
            f"  Min Buckling SF: {s.min_buckling_sf:.2f} | "
            f"Min Overall SF: {s.min_overall_sf:.2f}"
        )
        print(
            f"  Governing: {s.governing_member} ({s.governing_mode}) -> "
            f"Predicted Failure Load: {s.predicted_failure_cart_g:.1f} g"
        )
        print(
            f"  Efficiency (FailLoad / Mass): {s.predicted_efficiency_ratio:.2f}x | "
            f"Statics Err: {s.statics_max_error_n:.2e} N | Min corner rxn: {min_rxn:.4f} N"
        )


if __name__ == "__main__":
    main()
