"""Weighted Decision Matrix, sensitivity analysis, and summary visualizations
for the 5 simulated straw bridge designs.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from config import MAX_BRIDGE_MASS_G
from fea_engine import SimulationSummary

BASELINE_WEIGHTS = {
    "efficiency": 0.25,
    "deflection": 0.20,
    "buckling_sf": 0.20,
    "buildability": 0.15,
    "weight_margin": 0.10,
    "creativity": 0.10,
}

SENSITIVITY_SCENARIOS = {
    "Baseline (Plan)": BASELINE_WEIGHTS,
    "Efficiency-Focused": {
        "efficiency": 0.35, "deflection": 0.15, "buckling_sf": 0.20,
        "buildability": 0.10, "weight_margin": 0.10, "creativity": 0.10,
    },
    "Stiffness-Focused": {
        "efficiency": 0.15, "deflection": 0.35, "buckling_sf": 0.20,
        "buildability": 0.10, "weight_margin": 0.10, "creativity": 0.10,
    },
    "Buildability-Focused": {
        "efficiency": 0.15, "deflection": 0.15, "buckling_sf": 0.15,
        "buildability": 0.35, "weight_margin": 0.10, "creativity": 0.10,
    },
    "Equal Weights": {k: 1.0 / 6.0 for k in BASELINE_WEIGHTS},
}


@dataclass
class MatrixRow:
    design_key: str
    short_name: str
    title: str
    raw_metrics: dict[str, float]
    scores_10: dict[str, float]
    weighted_contributions: dict[str, float]
    total_score_10: float
    rank: int = 0


def compute_decision_matrix(
    summaries: list[SimulationSummary],
    weights: dict[str, float] | None = None,
) -> list[MatrixRow]:
    w = weights or BASELINE_WEIGHTS

    max_eff = max(s.predicted_efficiency_ratio for s in summaries)
    min_defl = min(s.max_midspan_deflection_mm for s in summaries)
    max_sf = max(s.min_buckling_sf for s in summaries)
    min_nodes = min(s.mass_g["node_count"] for s in summaries)
    min_deg = min(s.max_node_degree for s in summaries)
    max_margin = max(MAX_BRIDGE_MASS_G - s.mass_g["total_g"] for s in summaries)

    rows: list[MatrixRow] = []
    for s in summaries:
        margin = MAX_BRIDGE_MASS_G - s.mass_g["total_g"]
        nodes = s.mass_g["node_count"]
        deg = float(s.max_node_degree)

        s_eff = 10.0 * (s.predicted_efficiency_ratio / max_eff)
        s_defl = 10.0 * (min_defl / s.max_midspan_deflection_mm)
        s_buck = 10.0 * (s.min_buckling_sf / max_sf)
        s_build = 10.0 * (0.6 * (min_nodes / nodes) + 0.4 * (min_deg / deg))
        s_marg = 10.0 * (margin / max_margin)
        s_creat = float(s.design.creativity_score)

        scores = {
            "efficiency": s_eff,
            "deflection": s_defl,
            "buckling_sf": s_buck,
            "buildability": s_build,
            "weight_margin": s_marg,
            "creativity": s_creat,
        }
        contrib = {k: scores[k] * w[k] for k in w}
        total = sum(contrib.values())

        rows.append(
            MatrixRow(
                design_key=s.design.key,
                short_name=s.design.short_name,
                title=s.design.title,
                raw_metrics={
                    "mass_g": s.mass_g["total_g"],
                    "weight_margin_g": margin,
                    "max_midspan_defl_mm": s.max_midspan_deflection_mm,
                    "min_buckling_sf": s.min_buckling_sf,
                    "predicted_failure_g": s.predicted_failure_cart_g,
                    "efficiency_ratio": s.predicted_efficiency_ratio,
                    "node_count": nodes,
                    "max_node_degree": deg,
                },
                scores_10=scores,
                weighted_contributions=contrib,
                total_score_10=total,
            )
        )

    rows.sort(key=lambda r: r.total_score_10, reverse=True)
    for idx, r in enumerate(rows, start=1):
        r.rank = idx
    return rows


def run_sensitivity_analysis(summaries: list[SimulationSummary]) -> dict[str, list[tuple[str, float]]]:
    out: dict[str, list[tuple[str, float]]] = {}
    for scen_name, w in SENSITIVITY_SCENARIOS.items():
        rows = compute_decision_matrix(summaries, weights=w)
        out[scen_name] = [(r.short_name, r.total_score_10) for r in rows]
    return out


def plot_decision_matrix(
    rows: list[MatrixRow],
    sensitivity: dict[str, list[tuple[str, float]]],
    out_path: Path,
) -> None:
    """Create 2-panel Decision Matrix visual: Stacked Weighted Score + Sensitivity Heatmap."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6.2), dpi=160, gridspec_kw={"width_ratios": [1.15, 1.0]})
    fig.patch.set_facecolor("#ffffff")

    # Left: Stacked horizontal weighted score bars
    rows_asc = list(reversed(rows))
    y_labels = [f"#{r.rank}  {r.short_name}" for r in rows_asc]
    crit_keys = ["efficiency", "deflection", "buckling_sf", "buildability", "weight_margin", "creativity"]
    crit_labels = [
        "Efficiency (25%)",
        "Deflection (20%)",
        "Buckling SF (20%)",
        "Buildability (15%)",
        "Weight Margin (10%)",
        "Creativity (10%)",
    ]
    crit_colors = ["#7c3aed", "#0d9488", "#dc2626", "#2563eb", "#ca8a04", "#ec4899"]

    left_acc = np.zeros(len(rows_asc))
    for k, lbl, col in zip(crit_keys, crit_labels, crit_colors):
        vals = np.array([r.weighted_contributions[k] for r in rows_asc])
        ax1.barh(y_labels, vals, left=left_acc, label=lbl, color=col, edgecolor="white", linewidth=0.7)
        left_acc += vals

    for i, r in enumerate(rows_asc):
        ax1.text(
            r.total_score_10 + 0.12,
            i,
            f"{r.total_score_10:.2f} / 10",
            va="center",
            fontsize=9.5,
            fontweight="bold",
            color="#0f172a",
        )
    ax1.set_xlim(0, 11.4)
    ax1.set_xlabel("Weighted Total Score (out of 10.0)", fontweight="bold")
    ax1.set_title("Weighted Decision Matrix Scorecard", fontsize=11.5, fontweight="bold")
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), fontsize=8, ncol=3, frameon=True)
    ax1.grid(axis="x", linestyle=":", alpha=0.45)

    # Right: Sensitivity analysis table / heatmap across 5 weight profiles
    scen_names = list(sensitivity.keys())
    design_names = [r.short_name for r in rows]
    score_mat = np.zeros((len(design_names), len(scen_names)))
    for j, sname in enumerate(scen_names):
        s_map = dict(sensitivity[sname])
        for i, dname in enumerate(design_names):
            score_mat[i, j] = s_map[dname]

    im = ax2.imshow(score_mat, cmap="YlGnBu", aspect="auto", vmin=4.5, vmax=9.5)
    ax2.set_xticks(range(len(scen_names)))
    ax2.set_xticklabels(scen_names, rotation=22, ha="right", fontsize=8.5)
    ax2.set_yticks(range(len(design_names)))
    ax2.set_yticklabels(design_names, fontsize=9, fontweight="bold")
    for i in range(len(design_names)):
        for j in range(len(scen_names)):
            val = score_mat[i, j]
            col_txt = "white" if val > 7.6 else "#0f172a"
            is_best = abs(val - score_mat[:, j].max()) < 1e-6
            txt = f"{val:.2f}*" if is_best else f"{val:.2f}"
            ax2.text(j, i, txt, ha="center", va="center", color=col_txt, fontsize=9, fontweight="bold" if is_best else "normal")

    ax2.set_title("Sensitivity Analysis (* = Scenario Winner)", fontsize=11.5, fontweight="bold")
    cbar = fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.04)
    cbar.set_label("Score (/10)", fontsize=8.5)

    fig.suptitle(
        f"ENGR002 Decision Matrix — Top Ranked: {rows[0].title} ({rows[0].total_score_10:.2f}/10)",
        fontsize=13,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=[0, 0.09, 1, 0.94])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
