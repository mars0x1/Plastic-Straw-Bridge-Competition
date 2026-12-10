"""Publication-quality visualization suite for the 5 straw bridge FEA simulations.

Produces:
  - Per-design 4-panel FEA dashboard (Axial Force, Deformed Shape, Buckling Heatmap, 3D Iso)
  - Per-design moving-load influence curves (Reactions, Deflection, Peak Stress vs. Cart Pos)
  - Per-design interactive 3D HTML viewer (Plotly)
  - Per-design animated GIF of the 500 g moving cart rolling across the span
  - Cross-design comparison chart sheet
"""

from __future__ import annotations

import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import LineCollection
from matplotlib.patches import FancyBboxPatch, Circle
from mpl_toolkits.mplot3d.art3d import Line3DCollection
import numpy as np
from PIL import Image
import plotly.graph_objects as go

from config import CART_WHEELBASE_M, DESIGN_SPAN_M, MAX_BRIDGE_MASS_G
from fea_engine import SimulationSummary


def _front_truss_members(summary: SimulationSummary):
    """Filter primary side-elevation members on the front truss (z <= 0) for crisp 2D elevation plots."""
    d = summary.design
    out = []
    for m in d.members:
        ni, nj = d.nodes[m.i_node], d.nodes[m.j_node]
        # Exclude purely transverse cross-beams/top-struts & cross-deck diagonals
        if m.role in ("cross_beam", "top_strut"):
            continue
        if m.role == "bracing" and ni.z * nj.z < 0:
            continue
        if ni.z <= 1e-6 and nj.z <= 1e-6:
            out.append(m)
    return out


def _force_color_cmap():
    # Blue = Tension (-), Gray = 0, Red = Compression (+)
    return mcolors.LinearSegmentedColormap.from_list(
        "tens_comp", ["#1d4ed8", "#94a3b8", "#dc2626"]
    )


def _util_color_cmap():
    # Green = safe low utilization -> Amber -> Red = high buckling/yield risk
    return mcolors.LinearSegmentedColormap.from_list(
        "util_risk", ["#16a34a", "#eab308", "#dc2626"]
    )


def plot_design_dashboard(summary: SimulationSummary, out_path: Path) -> None:
    """Create 4-panel engineering FEA dashboard for one design."""
    d = summary.design
    front_members = _front_truss_members(summary)
    mid_sr = summary.midspan_step
    worst_sr = summary.worst_deflection_step

    fig = plt.figure(figsize=(15, 10.5), dpi=160)
    fig.patch.set_facecolor("#ffffff")
    gs = fig.add_gridspec(2, 2, hspace=0.30, wspace=0.22)

    max_abs_f = max(
        max(abs(mid_sr.member_axials_n[m.name]) for m in d.members),
        1e-3,
    )
    fcmap = _force_color_cmap()
    fnorm = mcolors.TwoSlopeNorm(vmin=-max_abs_f, vcenter=0.0, vmax=max_abs_f)

    # ---- Panel 1: Axial Force Heatmap (Mid-span 500 g Cart) ----
    ax1 = fig.add_subplot(gs[0, 0])
    segs1, cols1, lws1 = [], [], []
    for m in front_members:
        ni, nj = d.nodes[m.i_node], d.nodes[m.j_node]
        f_val = mid_sr.member_axials_n[m.name]  # +Comp, -Tens
        segs1.append([(ni.x * 100, ni.y * 100), (nj.x * 100, nj.y * 100)])
        cols1.append(fcmap(fnorm(f_val)))
        lws1.append(1.6 + 3.4 * (abs(f_val) / max_abs_f))
        # Label significant members while avoiding cart arrow zone & tight K-node collisions
        if abs(f_val) >= 0.48 * max_abs_f:
            mx, my = 0.5 * (ni.x + nj.x) * 100, 0.5 * (ni.y + nj.y) * 100
            is_vertical = abs(ni.x - nj.x) < 1e-4
            if is_vertical and m.role == "vertical":
                continue
            y_off = -1.35 if my < 1.0 else 0.45
            lbl = f"{abs(f_val):.2f}N {'C' if f_val > 0 else 'T'}"
            ax1.text(
                mx,
                my + y_off,
                lbl,
                fontsize=6.6,
                ha="center",
                va="center",
                color="#7f1d1d" if f_val > 0 else "#1e3a8a",
                bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.82),
            )
    lc1 = LineCollection(segs1, colors=cols1, linewidths=lws1, capstyle="round")
    ax1.add_collection(lc1)
    # Draw cart axles at mid-span
    cx = mid_sr.cart_center_m * 100.0
    wb = CART_WHEELBASE_M * 100.0
    ax1.annotate("", xy=(cx - wb / 2, 0.2), xytext=(cx - wb / 2, 3.2), arrowprops=dict(arrowstyle="->", lw=2, color="#111827"))
    ax1.annotate("", xy=(cx + wb / 2, 0.2), xytext=(cx + wb / 2, 3.2), arrowprops=dict(arrowstyle="->", lw=2, color="#111827"))
    ax1.text(cx, 3.5, "500 g Cart", ha="center", fontsize=8, fontweight="bold", color="#111827")
    ax1.plot([0, d.span_m * 100], [0, 0], "^", markersize=8, color="#334155")
    sm1 = plt.cm.ScalarMappable(cmap=fcmap, norm=fnorm)
    cbar1 = fig.colorbar(sm1, ax=ax1, fraction=0.036, pad=0.02)
    cbar1.set_label("Axial Force (N)  [-Tension / +Compression]", fontsize=8)
    ax1.set_xlim(-3, d.span_m * 100 + 3)
    ax1.set_ylim(-3.5, d.max_height_m * 100 + 4.5)
    ax1.set_aspect("equal", adjustable="box")
    ax1.grid(True, linestyle=":", alpha=0.4)
    ax1.set_title("1. Axial Forces at Mid-Span Load (Blue=Tension, Red=Compression)", fontsize=10, fontweight="bold")
    ax1.set_xlabel("Span X (cm)")
    ax1.set_ylabel("Height Y (cm)")

    # ---- Panel 2: Exaggerated Deformed Shape ----
    ax2 = fig.add_subplot(gs[0, 1])
    max_d_m = max(summary.max_global_deflection_mm / 1000.0, 1e-6)
    exag = max(25.0, min(180.0, 0.022 / max_d_m))  # Target ~2.2 cm visual sag
    for m in front_members:
        ni, nj = d.nodes[m.i_node], d.nodes[m.j_node]
        ax2.plot([ni.x * 100, nj.x * 100], [ni.y * 100, nj.y * 100], "--", color="#94a3b8", lw=1.0)
        di = worst_sr.node_displacements_m[m.i_node]
        dj = worst_sr.node_displacements_m[m.j_node]
        x1 = (ni.x + exag * di[0]) * 100
        y1 = (ni.y + exag * di[1]) * 100
        x2 = (nj.x + exag * dj[0]) * 100
        y2 = (nj.y + exag * dj[1]) * 100
        ax2.plot([x1, x2], [y1, y2], "-", color="#0f766e", lw=2.2)

    ax2.plot([], [], "--", color="#94a3b8", label="Undeformed")
    ax2.plot([], [], "-", color="#0f766e", lw=2.2, label=f"Deformed ({exag:.0f}x scale)")
    ax2.legend(loc="upper right", fontsize=8)
    ax2.text(
        0.02,
        0.93,
        f"Max Mid-Span Sag: {summary.max_midspan_deflection_mm:.3f} mm\n"
        f"Worst Cart Pos: {worst_sr.cart_center_m*100:.1f} cm",
        transform=ax2.transAxes,
        fontsize=8.5,
        va="top",
        bbox=dict(boxstyle="round,pad=0.3", fc="#f0fdfa", ec="#0f766e", alpha=0.9),
    )
    ax2.set_xlim(-3, d.span_m * 100 + 3)
    ax2.set_ylim(-4.5, d.max_height_m * 100 + 5.5)
    ax2.set_aspect("equal", adjustable="box")
    ax2.grid(True, linestyle=":", alpha=0.4)
    ax2.set_title("2. Exaggerated Deflected Shape (Worst Moving-Load Step)", fontsize=10, fontweight="bold")
    ax2.set_xlabel("Span X (cm)")
    ax2.set_ylabel("Height Y (cm)")

    # ---- Panel 3: Buckling & Strength Utilization Heatmap (Envelope across all 51 steps) ----
    ax3 = fig.add_subplot(gs[1, 0])
    ucmap = _util_color_cmap()
    unorm = mcolors.Normalize(vmin=0.0, vmax=max(0.35, min(1.0, 1.15 / max(summary.min_overall_sf, 0.1))))
    segs3, cols3, lws3 = [], [], []
    for m in front_members:
        ni, nj = d.nodes[m.i_node], d.nodes[m.j_node]
        env = summary.member_envelopes[m.name]
        u = max(env.comp_utilization, env.tens_utilization)
        segs3.append([(ni.x * 100, ni.y * 100), (nj.x * 100, nj.y * 100)])
        cols3.append(ucmap(unorm(u)))
        lws3.append(2.0 + 3.0 * min(u / max(unorm.vmax, 1e-6), 1.0))
        if m.name == summary.governing_member or u >= 0.6 * max(
            max(summary.member_envelopes[fm.name].comp_utilization, summary.member_envelopes[fm.name].tens_utilization)
            for fm in front_members
        ):
            mx, my = 0.5 * (ni.x + nj.x) * 100, 0.5 * (ni.y + nj.y) * 100
            ax3.text(
                mx,
                my + 0.35,
                f"SF={env.governing_sf:.1f}",
                fontsize=6.5,
                ha="center",
                color="#7f1d1d",
                bbox=dict(boxstyle="round,pad=0.12", fc="#fef2f2", ec="#fca5a5", alpha=0.85),
            )

    lc3 = LineCollection(segs3, colors=cols3, linewidths=lws3, capstyle="round")
    ax3.add_collection(lc3)
    sm3 = plt.cm.ScalarMappable(cmap=ucmap, norm=unorm)
    cbar3 = fig.colorbar(sm3, ax=ax3, fraction=0.036, pad=0.02)
    cbar3.set_label("Peak Utilization Ratio (1.0 = Failure)", fontsize=8)
    ax3.text(
        0.02,
        0.95,
        f"Governing: {summary.governing_member} ({summary.governing_mode})\n"
        f"Min Buckling SF = {summary.min_buckling_sf:.2f}x  |  Pred. Collapse = {summary.predicted_failure_cart_g:.0f} g",
        transform=ax3.transAxes,
        fontsize=8,
        va="top",
        bbox=dict(boxstyle="round,pad=0.3", fc="#fffbeb", ec="#d97706", alpha=0.9),
    )
    ax3.set_xlim(-3, d.span_m * 100 + 3)
    ax3.set_ylim(-3.5, d.max_height_m * 100 + 5.5)
    ax3.set_aspect("equal", adjustable="box")
    ax3.grid(True, linestyle=":", alpha=0.4)
    ax3.set_title("3. Moving-Load Buckling & Joint Utilization Envelope", fontsize=10, fontweight="bold")
    ax3.set_xlabel("Span X (cm)")
    ax3.set_ylabel("Height Y (cm)")

    # ---- Panel 4: 3D Isometric Axial Stress View ----
    ax4 = fig.add_subplot(gs[1, 1], projection="3d")
    segs4, cols4, lws4 = [], [], []
    for m in d.members:
        ni, nj = d.nodes[m.i_node], d.nodes[m.j_node]
        f_val = mid_sr.member_axials_n[m.name]
        segs4.append([(ni.x * 100, ni.z * 100, ni.y * 100), (nj.x * 100, nj.z * 100, nj.y * 100)])
        cols4.append(fcmap(fnorm(f_val)))
        lws4.append(1.2 + 2.8 * (abs(f_val) / max_abs_f))
    lc4 = Line3DCollection(segs4, colors=cols4, linewidths=lws4)
    ax4.add_collection3d(lc4)
    ax4.set_xlim(0, d.span_m * 100)
    ax4.set_ylim(-10, 10)
    ax4.set_yticks([-8, 0, 8])
    ax4.set_zlim(0, max(22.0, d.max_height_m * 100 + 2))
    ax4.view_init(elev=22, azim=-58)
    ax4.set_box_aspect((2.6, 0.9, 1.0))
    ax4.set_xlabel("X (cm)", fontsize=8)
    ax4.set_ylabel("Z (cm)", fontsize=8)
    ax4.set_zlabel("Y (cm)", fontsize=8)
    ax4.set_title("4. 3D Isometric Structure & Lateral Bracing", fontsize=10, fontweight="bold")

    mg = summary.mass_g
    fig.suptitle(
        f"{d.title}\n"
        f"Mass: {mg['total_g']:.1f} g / {MAX_BRIDGE_MASS_G:.0f} g max  |  "
        f"Max Sag: {summary.max_midspan_deflection_mm:.3f} mm  |  "
        f"Min SF: {summary.min_overall_sf:.2f}x  |  "
        f"Pred. Capacity: {summary.predicted_failure_cart_g:.0f} g ({summary.predicted_efficiency_ratio:.1f}x wt)",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight", dpi=160)
    plt.close(fig)


def plot_moving_load_curves(summary: SimulationSummary, out_path: Path) -> None:
    """Plot support reactions, mid-span deflection, and peak axial force envelopes vs. cart position."""
    d = summary.design
    xs = [sr.cart_center_m * 100.0 for sr in summary.step_results]
    rx_l = [sr.rxn_left_n for sr in summary.step_results]
    rx_r = [sr.rxn_right_n for sr in summary.step_results]
    defl = [sr.midspan_deflection_mm for sr in summary.step_results]
    comp = [sr.peak_comp_n for sr in summary.step_results]
    tens = [sr.peak_tens_n for sr in summary.step_results]

    fig, axes = plt.subplots(3, 1, figsize=(10.5, 9.5), sharex=True, dpi=150)
    fig.patch.set_facecolor("#ffffff")

    axes[0].plot(xs, rx_l, label="Left Support Reaction R_L (N)", color="#2563eb", lw=2.2)
    axes[0].plot(xs, rx_r, label="Right Support Reaction R_R (N)", color="#ea580c", lw=2.2)
    axes[0].plot(xs, [a + b for a, b in zip(rx_l, rx_r)], "--", label="Total R_L + R_R (N)", color="#475569", lw=1.4)
    axes[0].set_ylabel("Reaction (N)", fontweight="bold")
    axes[0].set_title(f"{d.title} — Moving 500 g Cart Influence Lines", fontsize=12, fontweight="bold")
    axes[0].legend(loc="best", fontsize=8.5)
    axes[0].grid(True, linestyle=":", alpha=0.5)

    axes[1].plot(xs, defl, color="#0f766e", lw=2.4, label="Mid-Span Deflection (mm)")
    axes[1].fill_between(xs, 0, defl, color="#14b8a6", alpha=0.18)
    axes[1].set_ylabel("Deflection (mm)", fontweight="bold")
    axes[1].legend(loc="best", fontsize=8.5)
    axes[1].grid(True, linestyle=":", alpha=0.5)

    axes[2].plot(xs, comp, color="#dc2626", lw=2.2, label="Peak Member Compression (N)")
    axes[2].plot(xs, tens, color="#1d4ed8", lw=2.2, label="Peak Member Tension (N)")
    gov_env = summary.member_envelopes[summary.governing_member]
    axes[2].axhline(
        gov_env.euler_pcr_n,
        color="#991b1b",
        linestyle="--",
        lw=1.3,
        label=f"Governing Euler Buckling Limit ({summary.governing_member}: {gov_env.euler_pcr_n:.1f} N)",
    )
    axes[2].set_xlabel("Moving Cart Center Position X (cm)", fontweight="bold")
    axes[2].set_ylabel("Axial Force (N)", fontweight="bold")
    axes[2].legend(loc="best", fontsize=8.5)
    axes[2].grid(True, linestyle=":", alpha=0.5)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def export_interactive_3d_html(summary: SimulationSummary, out_path: Path) -> None:
    """Export interactive Plotly 3D HTML model colored by tension/compression with hover member stats."""
    d = summary.design
    mid_sr = summary.midspan_step
    max_abs_f = max(max(abs(v) for v in mid_sr.member_axials_n.values()), 1e-3)
    fcmap = _force_color_cmap()
    fnorm = mcolors.TwoSlopeNorm(vmin=-max_abs_f, vcenter=0.0, vmax=max_abs_f)

    fig = go.Figure()
    for m in d.members:
        ni, nj = d.nodes[m.i_node], d.nodes[m.j_node]
        f_mid = mid_sr.member_axials_n[m.name]
        env = summary.member_envelopes[m.name]
        rgba = fcmap(fnorm(f_mid))
        hex_col = mcolors.to_hex(rgba)
        width = 3.0 + 7.0 * (abs(f_mid) / max_abs_f)
        state = "Compression" if f_mid > 0.01 else ("Tension" if f_mid < -0.01 else "Near-Zero")
        hover = (
            f"<b>{m.name}</b> ({m.role}, {m.bundle_count}x straw)<br>"
            f"Length: {env.length_m*100:.2f} cm<br>"
            f"Mid-span Load Force: {f_mid:+.2f} N ({state})<br>"
            f"Max Comp Envelope: {env.max_comp_n:.2f} N (Euler P_cr={env.euler_pcr_n:.1f} N)<br>"
            f"Max Tens Envelope: {env.max_tens_n:.2f} N<br>"
            f"Governing SF: {env.governing_sf:.2f}x"
        )
        fig.add_trace(
            go.Scatter3d(
                x=[ni.x * 100, nj.x * 100],
                y=[ni.z * 100, nj.z * 100],
                z=[ni.y * 100, nj.y * 100],
                mode="lines",
                line=dict(color=hex_col, width=width),
                hoverinfo="text",
                text=hover,
                showlegend=False,
            )
        )

    # Nodes
    nx = [nd.x * 100 for nd in d.nodes.values()]
    ny = [nd.z * 100 for nd in d.nodes.values()]
    nz = [nd.y * 100 for nd in d.nodes.values()]
    ntxt = [
        f"Node {nd.name}<br>({nd.x*100:.1f}, {nd.y*100:.1f}, {nd.z*100:.1f}) cm"
        + (" [SUPPORT]" if nd.support else "")
        for nd in d.nodes.values()
    ]
    ncolors = ["#16a34a" if nd.support else "#1e293b" for nd in d.nodes.values()]
    fig.add_trace(
        go.Scatter3d(
            x=nx,
            y=ny,
            z=nz,
            mode="markers",
            marker=dict(size=4.5, color=ncolors),
            hoverinfo="text",
            text=ntxt,
            name="Joints / Supports",
        )
    )

    fig.update_layout(
        title=(
            f"{d.title} — Interactive 3D FEA Stress Model "
            f"(Blue=Tension, Red=Compression | Mass={summary.mass_g['total_g']:.1f}g, "
            f"Pred Cap={summary.predicted_failure_cart_g:.0f}g)"
        ),
        scene=dict(
            xaxis_title="Span X (cm)",
            yaxis_title="Width Z (cm)",
            zaxis_title="Height Y (cm)",
            aspectmode="data",
        ),
        margin=dict(l=0, r=0, t=50, b=0),
        template="plotly_white",
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(out_path, include_plotlyjs="cdn")


def export_moving_load_gif(summary: SimulationSummary, out_path: Path) -> None:
    """Render animated GIF of the 500 g cart crossing the bridge with live force colors & deflection."""
    d = summary.design
    front_members = _front_truss_members(summary)
    fcmap = _force_color_cmap()
    max_abs_f = max(
        max(abs(sr.member_axials_n[m.name]) for m in front_members)
        for sr in summary.step_results
    )
    max_abs_f = max(max_abs_f, 1e-3)
    fnorm = mcolors.TwoSlopeNorm(vmin=-max_abs_f, vcenter=0.0, vmax=max_abs_f)
    max_d_m = max(summary.max_global_deflection_mm / 1000.0, 1e-6)
    exag = max(25.0, min(160.0, 0.018 / max_d_m))

    # Sample every 2nd step (26 frames) for smooth, lightweight GIF
    frames_sr = summary.step_results[::2]
    if frames_sr[-1].step_idx != summary.step_results[-1].step_idx:
        frames_sr.append(summary.step_results[-1])

    pil_frames: list[Image.Image] = []
    wb = CART_WHEELBASE_M * 100.0

    for sr in frames_sr:
        fig, ax = plt.subplots(figsize=(9.5, 4.4), dpi=110)
        fig.patch.set_facecolor("#ffffff")

        # Undeformed ghost
        for m in front_members:
            ni, nj = d.nodes[m.i_node], d.nodes[m.j_node]
            ax.plot([ni.x * 100, nj.x * 100], [ni.y * 100, nj.y * 100], ":", color="#cbd5e1", lw=0.9)

        # Deformed colored members
        segs, cols, lws = [], [], []
        for m in front_members:
            ni, nj = d.nodes[m.i_node], d.nodes[m.j_node]
            di, dj = sr.node_displacements_m[m.i_node], sr.node_displacements_m[m.j_node]
            x1 = (ni.x + exag * di[0]) * 100
            y1 = (ni.y + exag * di[1]) * 100
            x2 = (nj.x + exag * dj[0]) * 100
            y2 = (nj.y + exag * dj[1]) * 100
            f_val = sr.member_axials_n[m.name]
            segs.append([(x1, y1), (x2, y2)])
            cols.append(fcmap(fnorm(f_val)))
            lws.append(1.8 + 3.5 * (abs(f_val) / max_abs_f))

        ax.add_collection(LineCollection(segs, colors=cols, linewidths=lws, capstyle="round"))

        # Rolling cart graphic
        cx = sr.cart_center_m * 100.0
        cart_body = FancyBboxPatch(
            (cx - wb * 0.65, 1.3),
            wb * 1.3,
            2.6,
            boxstyle="round,pad=0.2",
            facecolor="#1e293b",
            edgecolor="#0f172a",
        )
        ax.add_patch(cart_body)
        ax.add_patch(Circle((cx - wb * 0.45, 0.7), 0.65, facecolor="#475569", edgecolor="#0f172a"))
        ax.add_patch(Circle((cx + wb * 0.45, 0.7), 0.65, facecolor="#475569", edgecolor="#0f172a"))
        ax.text(cx, 2.6, "500g", color="white", fontsize=8, fontweight="bold", ha="center", va="center")

        # Support triangles & live reaction annotations
        ax.plot([0, d.span_m * 100], [-0.4, -0.4], "^", markersize=10, color="#334155")
        ax.text(0.0, -3.3, f"R_L = {sr.rxn_left_n:.2f} N", fontsize=8.5, ha="center", color="#2563eb", fontweight="bold")
        ax.text(d.span_m * 100, -3.3, f"R_R = {sr.rxn_right_n:.2f} N", fontsize=8.5, ha="center", color="#ea580c", fontweight="bold")

        ax.text(
            0.5,
            0.96,
            f"{d.title} | Cart X = {cx:4.1f} cm | Mid Sag = {sr.midspan_deflection_mm:.3f} mm (shown {exag:.0f}x) | "
            f"Peak Comp = {sr.peak_comp_n:.2f} N | Peak Tens = {sr.peak_tens_n:.2f} N",
            transform=ax.transAxes,
            ha="center",
            va="top",
            fontsize=8.2,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.25", fc="#f8fafc", ec="#cbd5e1"),
        )
        ax.set_xlim(-6, d.span_m * 100 + 6)
        ax.set_ylim(-5.2, d.max_height_m * 100 + 5.5)
        ax.set_aspect("equal", adjustable="box")
        ax.axis("off")

        buf = io.BytesIO()
        fig.savefig(buf, format="png", bbox_inches="tight", dpi=110)
        plt.close(fig)
        buf.seek(0)
        pil_frames.append(Image.open(buf).convert("P", palette=Image.ADAPTIVE))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    pil_frames[0].save(
        out_path,
        save_all=True,
        append_images=pil_frames[1:],
        duration=110,
        loop=0,
    )


def plot_cross_design_comparison(summaries: list[SimulationSummary], out_path: Path) -> None:
    """Create master side-by-side comparison dashboard for all 5 bridge designs."""
    names = [s.design.short_name for s in summaries]
    masses = [s.mass_g["total_g"] for s in summaries]
    defls = [s.max_midspan_deflection_mm for s in summaries]
    sfs = [s.min_buckling_sf for s in summaries]
    caps_kg = [s.predicted_failure_cart_g / 1000.0 for s in summaries]
    effs = [s.predicted_efficiency_ratio for s in summaries]
    colors = ["#64748b", "#2563eb", "#059669", "#d97706", "#7c3aed"]

    fig, axes = plt.subplots(2, 3, figsize=(16, 9.5), dpi=160)
    fig.patch.set_facecolor("#ffffff")

    def _bar(ax, vals, title, ylabel, ref_line=None, ref_label=None):
        bars = ax.bar(names, vals, color=colors, edgecolor="#1e293b", linewidth=0.7)
        for bar, v in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                bar.get_height() * 1.02,
                f"{v:.2f}" if v < 10 else f"{v:.1f}",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
            )
        if ref_line is not None:
            ax.axhline(ref_line, color="#dc2626", linestyle="--", lw=1.4, label=ref_label)
            ax.legend(fontsize=8)
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.set_ylabel(ylabel, fontsize=9)
        ax.tick_params(axis="x", labelsize=8.5, rotation=15)
        ax.set_ylim(0, max(vals) * 1.18 if max(vals) > 0 else 1)
        ax.grid(axis="y", linestyle=":", alpha=0.45)

    _bar(axes[0, 0], masses, "1. Total Bridge Mass (Limit: 150 g)", "Mass (g)", 150.0, "Max Allowed (150 g)")
    _bar(axes[0, 1], defls, "2. Max Mid-Span Deflection (500 g Cart)", "Deflection (mm)")
    _bar(axes[0, 2], sfs, "3. Min Euler Buckling Safety Factor", "Safety Factor (x)", 1.0, "Buckling Threshold (1.0x)")
    _bar(axes[1, 0], caps_kg, "4. Predicted Collapse Cart Mass", "Load (kg)", 0.5, "Required Pass (0.5 kg)")
    _bar(axes[1, 1], effs, "5. Structural Efficiency (Collapse / Mass)", "Load / Weight Ratio")

    # Panel 6: Moving-Load Mid-Span Deflection Curves overlaid
    ax_ov = axes[1, 2]
    for s, col in zip(summaries, colors):
        xs = [sr.cart_center_m * 100.0 for sr in s.step_results]
        ys = [sr.midspan_deflection_mm for sr in s.step_results]
        ax_ov.plot(xs, ys, label=s.design.short_name, color=col, lw=2.0)
    ax_ov.set_title("6. Mid-Span Sag vs. Cart Position", fontsize=10, fontweight="bold")
    ax_ov.set_xlabel("Cart Center X (cm)", fontsize=9)
    ax_ov.set_ylabel("Deflection (mm)", fontsize=9)
    ax_ov.legend(fontsize=8, loc="upper right")
    ax_ov.grid(True, linestyle=":", alpha=0.45)

    fig.suptitle(
        "ENGR002 Straw Bridge — 5-Design 3D FEA Moving-Load Comparison",
        fontsize=14,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
