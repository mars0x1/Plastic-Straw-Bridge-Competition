"""Generate visual build instructions, 1:1 printable K-Truss A4 PDF template,
and step-by-step Build Guide PowerPoint (.pptx) for ENGR002 Straw Bridge.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt


def make_constraints_and_supports_diagram(out_path: Path) -> None:
    """Diagram 1: Exact meaning of Clear Span (50 cm), Total Length (58 cm), Supports, and Envelope."""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.5, 8.2), dpi=170, gridspec_kw={"height_ratios": [1.35, 1.0]})
    fig.patch.set_facecolor("#ffffff")

    # ---- Top Panel: Side Elevation of Clear Span vs Total Bridge Length & Supports ----
    ax1.set_xlim(-14, 72)
    ax1.set_ylim(-17, 29)
    ax1.set_aspect("equal")

    # Table surface
    ax1.add_patch(Rectangle((-14, -16), 86, 4, facecolor="#cbd5e1", edgecolor="#64748b", lw=1.2))
    ax1.text(26, -14.2, "TESTING TABLE / FLOOR SURFACE (Bridge may NOT be glued or clamped here!)",
             ha="center", va="center", fontsize=9.5, fontweight="bold", color="#334155")

    # Left & Right Home Test Supports (12 cm tall, 10 cm deep)
    ax1.add_patch(Rectangle((-10, -12), 11.0, 12.0, facecolor="#fef3c7", edgecolor="#b45309", lw=1.8))
    ax1.add_patch(Rectangle((51.0, -12), 11.0, 12.0, facecolor="#fef3c7", edgecolor="#b45309", lw=1.8))
    ax1.text(-4.5, -4.0, "Left Support\n(Books / Wood)\n10-15 cm tall", ha="center", va="center", fontsize=8.3, fontweight="bold", color="#78350f")
    ax1.text(56.5, -4.0, "Right Support\n(Books / Wood)\n10-15 cm tall", ha="center", va="center", fontsize=8.3, fontweight="bold", color="#78350f")

    # 50 cm Clear Span dimension arrow (inner face x=1 to inner face x=51)
    ax1.plot([1.0, 1.0], [-12, 0], "--", color="#dc2626", lw=1.2)
    ax1.plot([51.0, 51.0], [-12, 0], "--", color="#dc2626", lw=1.2)
    ax1.annotate("", xy=(1.0, -10.2), xytext=(51.0, -10.2), arrowprops=dict(arrowstyle="<->", color="#dc2626", lw=2.2))
    ax1.text(26.0, -8.8, "MINIMUM CLEAR SPAN >= 50.0 cm (Empty Air Gap Between Support Inner Faces)",
             ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#b91c1c",
             bbox=dict(boxstyle="round,pad=0.22", fc="#fef2f2", ec="#ef4444"))

    # K-Truss Outline (x = 0 to 52 cm, height = 15 cm) + 3 cm bearing shoe ends (x = -3 to 55 cm)
    dx = 52.0 / 6.0
    xs = [i * dx for i in range(7)]
    # Bearing extension bottom chord (-3 to 55)
    ax1.plot([-3.0, 55.0], [0, 0], color="#1d4ed8", lw=4.5, solid_capstyle="round")
    ax1.plot([xs[1], xs[5]], [15, 15], color="#dc2626", lw=4.5, solid_capstyle="round")
    ax1.plot([0, xs[1]], [0, 15], color="#dc2626", lw=4.0)
    ax1.plot([52, xs[5]], [0, 15], color="#dc2626", lw=4.0)
    for i in range(1, 6):
        ax1.plot([xs[i], xs[i]], [0, 15], color="#2563eb", lw=2.8)
    for i in [1, 2]:
        ax1.plot([xs[i], xs[i+1]], [7.5, 0], color="#64748b", lw=2.5)
        ax1.plot([xs[i], xs[i+1]], [7.5, 15], color="#dc2626", lw=2.5)
    for i in [5, 4]:
        ax1.plot([xs[i], xs[i-1]], [7.5, 0], color="#64748b", lw=2.5)
        ax1.plot([xs[i], xs[i-1]], [7.5, 15], color="#dc2626", lw=2.5)
    # End braces
    ax1.plot([0.5*dx, xs[1]], [7.5, 7.5], color="#64748b", lw=2.0)
    ax1.plot([0.5*dx, xs[1]], [7.5, 0], color="#64748b", lw=2.0)
    ax1.plot([52-0.5*dx, xs[5]], [7.5, 7.5], color="#64748b", lw=2.0)
    ax1.plot([52-0.5*dx, xs[5]], [7.5, 0], color="#64748b", lw=2.0)

    # Bearing pad highlights (4 cm contact on each support!)
    ax1.add_patch(Rectangle((-3.0, -0.7), 4.0, 1.4, facecolor="#22c55e", edgecolor="#15803d", lw=1.5, alpha=0.85))
    ax1.add_patch(Rectangle((51.0, -0.7), 4.0, 1.4, facecolor="#22c55e", edgecolor="#15803d", lw=1.5, alpha=0.85))
    ax1.annotate("4 cm Bearing Shoe\nrests freely on support", xy=(-1.0, 0.7), xytext=(-12.5, 8.0),
                 fontsize=8.2, fontweight="bold", color="#15803d",
                 arrowprops=dict(arrowstyle="->", color="#15803d", lw=1.6))
    ax1.annotate("4 cm Bearing Shoe\n(NO glue/tape!)", xy=(53.0, 0.7), xytext=(55.5, 8.0),
                 fontsize=8.2, fontweight="bold", color="#15803d",
                 arrowprops=dict(arrowstyle="->", color="#15803d", lw=1.6))

    # Total length dimension
    ax1.plot([-3.0, -3.0], [0, 20.5], ":", color="#0f172a", lw=1.0)
    ax1.plot([55.0, 55.0], [0, 20.5], ":", color="#0f172a", lw=1.0)
    ax1.annotate("", xy=(-3.0, 19.5), xytext=(55.0, 19.5), arrowprops=dict(arrowstyle="<->", color="#0f172a", lw=1.8))
    ax1.text(26.0, 20.3, "TOTAL BRIDGE LENGTH = 58.0 cm  (52.0 cm Truss Span + 3.0 cm Bearing Shoe per End)",
             ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#0f172a")

    # Max height limit line (25 cm) vs K-Truss 15 cm
    ax1.axhline(25.0, color="#9333ea", linestyle="--", lw=1.6)
    ax1.text(26.0, 25.5, "MAX ALLOWED HEIGHT = 25.0 cm above deck level (K-Truss = 15.0 cm -> Safe!)",
             ha="center", va="bottom", fontsize=9, fontweight="bold", color="#7e22ce")
    ax1.annotate("", xy=(53.5, 0.0), xytext=(53.5, 15.0), arrowprops=dict(arrowstyle="<->", color="#0284c7", lw=1.8))
    ax1.plot([43.3, 54.0], [15.0, 15.0], ":", color="#0284c7", lw=1.0)
    ax1.text(54.3, 12.0, "15.0 cm\nHeight", va="center", fontsize=8.2, fontweight="bold", color="#0369a1")

    ax1.set_title("1. Clear Span vs. Total Bridge Length & Support Placement (Side View)", fontsize=11.5, fontweight="bold", pad=8)
    ax1.axis("off")

    # ---- Bottom Panel: Top/Cross-Section View of Deck Width, Cart Clearance & Free Bearing ----
    ax2.set_xlim(-6, 62)
    ax2.set_ylim(-9, 13)
    ax2.set_aspect("equal")

    # Left: Cross-Section End View (Width >= 8 cm)
    ax2.add_patch(Rectangle((2, -3.5), 14, 3.0, facecolor="#fef3c7", edgecolor="#b45309", lw=1.5))
    ax2.text(9, -2.0, "Support Block\n(Width >= 10 cm)", ha="center", va="center", fontsize=8, fontweight="bold", color="#78350f")
    ax2.plot([4, 14], [0, 0], color="#1d4ed8", lw=4)
    ax2.plot([4, 4], [0, 10], color="#2563eb", lw=3.5)
    ax2.plot([14, 14], [0, 10], color="#2563eb", lw=3.5)
    ax2.plot([4, 14], [10, 10], color="#dc2626", lw=3.5)
    ax2.add_patch(Rectangle((4.3, 0.2), 9.4, 0.5, facecolor="#f59e0b", edgecolor="#b45309", lw=1))
    ax2.add_patch(Rectangle((6.0, 1.0), 6.0, 3.8, facecolor="#334155", edgecolor="#0f172a", lw=1.4))
    ax2.text(9.0, 2.9, "500 g\nCart", ha="center", va="center", color="white", fontsize=8, fontweight="bold")
    ax2.annotate("", xy=(4.0, -5.5), xytext=(14.0, -5.5), arrowprops=dict(arrowstyle="<->", color="#0f172a", lw=1.6))
    ax2.text(9.0, -7.2, "10.0 cm Center-to-Center\n(~9.1 cm clear deck >= 8 cm req!)", ha="center", va="center", fontsize=8.2, fontweight="bold")
    ax2.text(9.0, 11.4, "End Cross-Section (Rolling Clearance)", ha="center", fontsize=9.5, fontweight="bold")

    # Right: Summary Compliance Checklist Box
    checklist = (
        "ENGR002 HARD COMPLIANCE CHECKLIST\n"
        "• Clear Span: 50.0 cm min gap between support inner faces  ->  Ours: 52.0 cm truss / 58.0 cm overall (4 cm/end rests safely)\n"
        "• Max Weight: <= 150.0 g  ->  K-Truss calibrated model: 82.2 g (~67.8 g margin below limit!)\n"
        "• Deck Width: >= 8.0 cm continuous flat cardboard  ->  Ours: ~9.1 cm clear inner track (10.0 cm c/c)\n"
        "• Max Height: <= 25.0 cm above deck  ->  Ours: 15.0 cm tall (10.0 cm margin)\n"
        "• Supports: Free resting ONLY — NO glue, tape, or clamps to supports/table.\n"
        "• Allowed Materials: Plastic straws + glue + paper/thin cardboard FOR DECK SURFACE ONLY."
    )
    ax2.text(
        20.5, 3.2, checklist, va="center", ha="left", fontsize=8.7, linespacing=1.55,
        bbox=dict(boxstyle="round,pad=0.6", fc="#f8fafc", ec="#475569", lw=1.4),
        color="#0f172a",
    )
    ax2.axis("off")

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight", dpi=170)
    plt.close(fig)


def make_joint_connections_diagram(out_path: Path) -> None:
    """Diagram 2: Visual guide for straw connections, soldering iron vs glue, and what NOT to do."""
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.2), dpi=170)
    fig.patch.set_facecolor("#ffffff")
    fig.suptitle("How to Connect Plastic Straws Strongly (Without Kinking, Melting, or Breaking Rules)",
                 fontsize=13, fontweight="bold", y=0.98)

    # Panel 1: Sanded Telescope Chord Splice (3-4 cm un-slit overlap + Alteco + Hot Glue lip)
    ax = axes[0, 0]
    ax.set_xlim(0, 10); ax.set_ylim(0, 6)
    ax.add_patch(Rectangle((0.8, 3.3), 4.0, 0.9, facecolor="#bae6fd", edgecolor="#0284c7", lw=1.8))
    ax.add_patch(Rectangle((4.8, 3.33), 1.8, 0.84, facecolor="#7dd3fc", edgecolor="#0369a1", lw=1.5, hatch="..."))
    ax.add_patch(Rectangle((4.8, 3.25), 4.4, 1.0, facecolor="#fef08a", edgecolor="#ca8a04", lw=1.8, alpha=0.80))
    ax.add_patch(Rectangle((4.68, 3.16), 0.24, 1.18, facecolor="#f59e0b", edgecolor="#b45309", lw=1.3))
    ax.annotate("Sand 3-4 cm & slide straight\ninside next straw (no slit needed!)", xy=(5.6, 3.3), xytext=(2.6, 1.35),
                fontsize=8.3, fontweight="bold", color="#0369a1",
                arrowprops=dict(arrowstyle="->", color="#0369a1", lw=1.5))
    ax.annotate("Drip Alteco into seam (cold!)\n+ thin hot-glue outer ring", xy=(4.8, 4.32), xytext=(5.6, 5.1),
                fontsize=8.1, fontweight="bold", color="#b45309",
                arrowprops=dict(arrowstyle="->", color="#b45309", lw=1.5))
    ax.text(5.0, 0.45, "4x black 20 cm straws -> 58 cm bottom chord | 2x -> 34.7 cm top chord", ha="center", fontsize=8.2, fontweight="bold", color="#0f172a")
    ax.set_title("A. Sanded Telescope Splice + Alteco (Continuous Chords)", fontsize=10.5, fontweight="bold")
    ax.axis("off")

    # Panel 2: Cut-Straw Collar + Fish-Mouth Diagonal Saddle
    ax = axes[0, 1]
    ax.set_xlim(0, 10); ax.set_ylim(0, 6)
    # Main chord
    ax.add_patch(Rectangle((0.8, 1.5), 8.4, 0.9, facecolor="#bae6fd", edgecolor="#0284c7", lw=1.8))
    # Cut-straw reinforcement collar wrapped around chord
    ax.add_patch(Rectangle((4.0, 1.38), 2.0, 1.14, facecolor="#bbf7d0", edgecolor="#15803d", lw=2.0, alpha=0.9))
    # Angled diagonal with fish-mouth saddle notch (NOT pinched flat!)
    diag = Polygon([(5.0, 2.52), (5.7, 2.52), (7.9, 5.4), (7.1, 5.4)], facecolor="#fecaca", edgecolor="#dc2626", lw=1.8)
    ax.add_patch(diag)
    # Glue fillet blobs
    ax.add_patch(Circle((4.9, 2.55), 0.22, facecolor="#f59e0b", edgecolor="#b45309"))
    ax.add_patch(Circle((5.75, 2.55), 0.22, facecolor="#f59e0b", edgecolor="#b45309"))
    ax.annotate("1.5 cm slit straw COLLAR\nprevents diagonal from crushing chord wall!", xy=(4.4, 1.4), xytext=(1.0, 0.4),
                fontsize=8.2, fontweight="bold", color="#15803d",
                arrowprops=dict(arrowstyle="->", color="#15803d", lw=1.5))
    ax.annotate("U-Notch ('Fish-Mouth') cut:\nhugs round straw without pinching flat!", xy=(5.35, 3.0), xytext=(0.7, 4.5),
                fontsize=8.2, fontweight="bold", color="#b91c1c",
                arrowprops=dict(arrowstyle="->", color="#b91c1c", lw=1.5))
    ax.set_title("B. Cut-Straw Collar + Fish-Mouth Saddle Joint", fontsize=10.5, fontweight="bold")
    ax.axis("off")

    # Panel 3: Exact Glue & Heat Plan
    ax = axes[1, 0]
    ax.set_xlim(0, 10); ax.set_ylim(0, 6)
    ax.text(
        5.0, 3.0,
        "FINAL ADHESIVE PLAN (Using Your 20 cm Black Straws + Glue)\n\n"
        "1. JOINT 1 (3-4 cm Telescope Chord Splices):\n"
        "   • Sand overlap -> slide 3-4 cm inside -> drip ALTECO in seam.\n"
        "   • Seal outer lip with a thin ring of LOW-TEMP HOT GLUE.\n\n"
        "2. JOINTS 2, 3, 4 & 5 (T-Joints, K-Nodes, Heels, Deck):\n"
        "   • Use HOT GLUE in small pea-sized beads (fills curved gaps!).\n"
        "   • Keep underside of 4 cm bearing heels completely flat.\n\n"
        "3. SOLDERING IRON WARNING:\n"
        "   • NEVER heat over Alteco (toxic fumes + charred bond!).\n"
        "   • Only use iron (175-185°C + parchment) on glue-free plastic.",
        ha="center", va="center", fontsize=8.2, linespacing=1.35,
        bbox=dict(boxstyle="round,pad=0.45", fc="#f8fafc", ec="#0284c7", lw=1.5),
    )
    ax.set_title("C. Final Adhesive Plan & Safety Rules", fontsize=10.5, fontweight="bold")
    ax.axis("off")

    # Panel 4: Common Straw Mistakes to Avoid
    ax = axes[1, 1]
    ax.set_xlim(0, 10); ax.set_ylim(0, 6)
    # Bad 1: Accordion elbow
    ax.add_patch(Rectangle((0.7, 4.4), 2.5, 0.55, facecolor="#fecaca", edgecolor="#dc2626", lw=1.5))
    ax.text(2.0, 4.68, "~ ~ ~", ha="center", va="center", fontsize=12, fontweight="bold", color="#991b1b")
    ax.text(3.7, 4.65, "X  NEVER include bendy/accordion elbows\n    (cut them off — they collapse immediately!)", va="center", fontsize=8.4, color="#991b1b", fontweight="bold")
    # Bad 2: Flat pinched end
    ax.add_patch(Polygon([(0.7, 2.7), (2.5, 2.9), (3.2, 2.95), (2.5, 3.05), (0.7, 3.25)], facecolor="#fecaca", edgecolor="#dc2626", lw=1.5))
    ax.text(3.7, 2.95, "X  NEVER pinch compression straw ends flat\n    (loses >70% of buckling strength at joint!)", va="center", fontsize=8.4, color="#991b1b", fontweight="bold")
    # Bad 3: Huge glue blobs
    ax.add_patch(Circle((1.95, 1.25), 0.55, facecolor="#fca5a5", edgecolor="#dc2626", lw=1.5))
    ax.text(1.95, 1.25, "GLUE", ha="center", va="center", fontsize=7.5, fontweight="bold", color="#7f1d1d")
    ax.text(3.7, 1.25, "X  NEVER pile big hot-glue blobs\n    (melts PP walls & wastes 150 g budget!)", va="center", fontsize=8.4, color="#991b1b", fontweight="bold")
    ax.set_title("D. Top 3 Mistakes That Break Straw Bridges", fontsize=10.5, fontweight="bold")
    ax.axis("off")

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight", dpi=170)
    plt.close(fig)


def make_k_truss_assembly_diagram(out_path: Path) -> None:
    """Diagram 3: Complete 6-Step K-Truss Fabrication Plan + Exact Continuous-Chord Cut List."""
    fig = plt.figure(figsize=(14.5, 8.6), dpi=170)
    fig.patch.set_facecolor("#ffffff")
    gs = fig.add_gridspec(2, 2, hspace=0.28, wspace=0.26, height_ratios=[1.05, 1.0])

    # Top-Left: Labeled K-Truss Side Elevation with Exact Cut Lengths
    ax1 = fig.add_subplot(gs[0, 0])
    dx = 52.0 / 6.0
    xs = [i * dx for i in range(7)]
    ax1.plot([-3, 55], [0, 0], color="#1d4ed8", lw=4)
    ax1.plot([xs[1], xs[5]], [15, 15], color="#dc2626", lw=4)
    ax1.plot([0, xs[1]], [0, 15], color="#dc2626", lw=3.8)
    ax1.plot([52, xs[5]], [0, 15], color="#dc2626", lw=3.8)
    for i in range(1, 6):
        ax1.plot([xs[i], xs[i]], [0, 15], color="#2563eb", lw=2.6)
    for i in [1, 2]:
        ax1.plot([xs[i], xs[i+1]], [7.5, 0], color="#64748b", lw=2.2)
        ax1.plot([xs[i], xs[i+1]], [7.5, 15], color="#dc2626", lw=2.2)
    for i in [5, 4]:
        ax1.plot([xs[i], xs[i-1]], [7.5, 0], color="#64748b", lw=2.2)
        ax1.plot([xs[i], xs[i-1]], [7.5, 15], color="#dc2626", lw=2.2)
    ax1.plot([0.5*dx, xs[1]], [7.5, 7.5], color="#059669", lw=2.0)
    ax1.plot([0.5*dx, xs[1]], [7.5, 0], color="#059669", lw=2.0)
    ax1.plot([52-0.5*dx, xs[5]], [7.5, 7.5], color="#059669", lw=2.0)
    ax1.plot([52-0.5*dx, xs[5]], [7.5, 0], color="#059669", lw=2.0)

    ax1.text(26, 16.0, "Continuous Top Chord: 34.7 cm (x2)", ha="center", fontsize=8.5, fontweight="bold", color="#b91c1c")
    ax1.text(26, -2.2, "Continuous Bottom Chord: 58.0 cm incl. 3 cm bearing ends (x2)", ha="center", fontsize=8.5, fontweight="bold", color="#1d4ed8")
    ax1.text(2.5, 9.5, "17.3 cm\nEnd Post", ha="center", fontsize=7.5, fontweight="bold", color="#b91c1c")
    ax1.text(13.0, 11.8, "11.5 cm", ha="center", fontsize=7.5, fontweight="bold", color="#dc2626")
    ax1.text(13.0, 3.2, "11.5 cm", ha="center", fontsize=7.5, fontweight="bold", color="#475569")
    ax1.text(26.0, 7.5, "15.0 cm\nVerticals\n(x10)", ha="center", va="center", fontsize=7.5, fontweight="bold", color="#1d4ed8",
             bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="#93c5fd"))
    ax1.set_xlim(-5, 57); ax1.set_ylim(-4, 19)
    ax1.set_aspect("equal")
    ax1.set_title("1. Side Girder Geometry (Build 2 Identical Flat Sides)", fontsize=10.5, fontweight="bold")
    ax1.axis("off")

    # Top-Right: Top & Deck 3D Bracing Plan View
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.plot([0, 52], [0, 0], color="#1d4ed8", lw=3.5)
    ax2.plot([0, 52], [10, 10], color="#1d4ed8", lw=3.5)
    for i, x in enumerate(xs):
        ax2.plot([x, x], [0, 10], color="#0284c7", lw=2.5)
        if i < 6:
            if i % 2 == 0:
                ax2.plot([xs[i], xs[i+1]], [0, 10], color="#64748b", lw=1.8, linestyle="--")
            else:
                ax2.plot([xs[i], xs[i+1]], [10, 0], color="#64748b", lw=1.8, linestyle="--")
    ax2.text(26, 11.2, "7 Bottom Cross-Beams (10.0 cm) + 6 Bottom Diagonal Braces (13.2 cm)", ha="center", fontsize=8.5, fontweight="bold", color="#0f172a")
    ax2.text(26, -3.0, "Repeat on TOP Chord: 5 Top Struts (10.0 cm) + 4 Top Diagonal Braces (13.2 cm)\n(Prevents sideways twist & keeps 9.4 cm clear deck width!)",
             ha="center", va="top", fontsize=8.2, fontweight="bold", color="#0369a1")
    ax2.set_xlim(-3, 55); ax2.set_ylim(-6.5, 14)
    ax2.set_aspect("equal")
    ax2.set_title("2. 3D Plan Bracing (Deck & Top Frame — Top View)", fontsize=10.5, fontweight="bold")
    ax2.axis("off")

    # Bottom-Left: Smart Continuous-Straw Cut List
    ax3 = fig.add_subplot(gs[1, 0])
    cut_text = (
        "EXACT CUT LIST (20 cm Black Straws, ~45-50 Straws Total)\n\n"
        "• Bottom Chords (cont.):   2x @ 58.0 cm (4 straws, 3-4 cm splice)\n"
        "• Top Chords (cont.):      2x @ 34.7 cm (2 straws, 3-4 cm splice)\n"
        "• Inclined End Posts:      4x @ 17.3 cm (1 straw each, 60° cut)\n"
        "• Vertical Posts (cont.): 10x @ 15.0 cm (mark mid @ 7.5 cm)\n"
        "• Interior K-Diagonals:   16x @ 11.5 cm (notch + K-collars)\n"
        "• End-Bay Sub-Braces:      4x @  4.3 cm + 4x @ 8.7 cm\n"
        "• Transverse Beams/Struts:12x @ 10.0 cm (7 deck + 5 top)\n"
        "• Top & Deck Plan Braces: 10x @ 13.2 cm (6 deck + 4 top)\n"
        "• Cardboard Deck Strip:    1x @ 58.0 x 9.4 cm (250 gsm ONLY)"
    )
    ax3.text(0.01, 0.5, cut_text, va="center", ha="left", fontsize=7.9, family="monospace", linespacing=1.42,
             bbox=dict(boxstyle="round,pad=0.45", fc="#f8fafc", ec="#334155", lw=1.3))
    ax3.set_title("3. Smart Cut List (Continuous Chords = Fewer Weak Joints)", fontsize=10.5, fontweight="bold")
    ax3.axis("off")

    # Bottom-Right: 6-Stage Team Assembly Sequence
    ax4 = fig.add_subplot(gs[1, 1])
    steps_text = (
        "6-STAGE TEAM ASSEMBLY WORKFLOW (4-6 Members)\n\n"
        "Stage 1: Print K_Truss_1to1_Printable_Template.pdf at 100% scale,\n"
        "         tape pages together flat, and cover with WAX PAPER.\n"
        "Stage 2: Cut all pieces to exact lengths; remove any flex elbows.\n"
        "Stage 3: Build Side Truss #1 flat on the 1:1 template using\n"
        "         slotted splices, collars & tiny glue beads. Peel off.\n"
        "Stage 4: Build Side Truss #2 on the same template (identical!).\n"
        "Stage 5: Stand sides upright (10.0 cm apart); glue 7 bottom\n"
        "         cross-beams + 5 top struts + zig-zag lateral braces.\n"
        "Stage 6: Glue flat cardboard deck onto bottom cross-beams,\n"
        "         weigh (<150 g), & test free-resting over 50 cm gap!"
    )
    ax4.text(0.01, 0.5, steps_text, va="center", ha="left", fontsize=8.0, linespacing=1.38,
             bbox=dict(boxstyle="round,pad=0.45", fc="#f0fdf4", ec="#16a34a", lw=1.3))
    ax4.set_title("4. Step-by-Step Team Assembly Sequence", fontsize=10.5, fontweight="bold")
    ax4.axis("off")

    fig.suptitle("Design #1 Winner: Anti-Buckling K-Truss — Fabrication Blueprint & Assembly Guide",
                 fontsize=13, fontweight="bold", y=0.98)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight", dpi=170)
    plt.close(fig)


def make_1to1_printable_pdf(out_path: Path) -> None:
    """Create a true 1:1 full-scale 6-page A4 Landscape PDF template:
      - Exact 6.0 mm (0.60 cm) straw thickness & 8.0 mm (0.80 cm) green collar thickness
      - Exact collar lengths (2.0 cm end heels, 1.5 cm chord T-collars, 1.8 cm K-node collars)
      - Edge-to-edge collar gap dimensions (7.17 cm interior, 6.92 cm end bay) + Joint 1 splice zones
      - Pages 1-2: Side Elevation (Left & Right halves)
      - Pages 3-4: Bottom / Deck Plan View (Left & Right halves, 10.0 cm wide)
      - Pages 5-6: Top Frame Plan View (Left & Right halves, 10.0 cm wide)
    """
    import math
    from matplotlib.backends.backend_pdf import PdfPages

    # A4 landscape dimensions in cm: 29.7 cm x 21.0 cm
    A4_W_CM = 29.7
    A4_H_CM = 21.0
    A4_W_IN = A4_W_CM / 2.54
    A4_H_IN = A4_H_CM / 2.54

    STRAW_OD = 0.60   # 6.0 mm straw outer diameter in cm
    COLLAR_OD = 0.80  # 8.0 mm split-straw collar outer diameter in cm
    dx = 52.0 / 6.0   # 8.6667 cm bay spacing
    xs = [i * dx for i in range(7)]

    def _draw_straw(ax, p1, p2, od_cm=STRAW_OD, fc="#38bdf8", ec="#0369a1",
                    lw=0.85, alpha=0.88, zorder=2, centerline=True):
        x1, y1 = p1
        x2, y2 = p2
        L = math.hypot(x2 - x1, y2 - y1)
        if L < 1e-6:
            return
        nx = -(y2 - y1) / L * (0.5 * od_cm)
        ny = (x2 - x1) / L * (0.5 * od_cm)
        pts = [(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)]
        ax.add_patch(Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, lw=lw, alpha=alpha, zorder=zorder))
        if centerline:
            ax.plot([x1, x2], [y1, y2], color=ec, lw=0.45, linestyle="--", alpha=0.65, zorder=zorder + 0.1)

    def _draw_collar(ax, center, direction, length_cm, od_cm=COLLAR_OD,
                     fc="#16a34a", ec="#14532d", zorder=5):
        cx, cy = center
        ux, uy = direction
        L = math.hypot(ux, uy)
        ux, uy = ux / L, uy / L
        p1 = (cx - 0.5 * length_cm * ux, cy - 0.5 * length_cm * uy)
        p2 = (cx + 0.5 * length_cm * ux, cy + 0.5 * length_cm * uy)
        _draw_straw(ax, p1, p2, od_cm=od_cm, fc=fc, ec=ec, lw=1.05, alpha=0.92, zorder=zorder, centerline=False)
        # Draw crisp end ticks for collar length alignment
        nx, ny = -uy * (0.5 * od_cm + 0.15), ux * (0.5 * od_cm + 0.15)
        ax.plot([p1[0] - nx, p1[0] + nx], [p1[1] - ny, p1[1] + ny], color="#14532d", lw=0.9, zorder=zorder + 0.2)
        ax.plot([p2[0] - nx, p2[0] + nx], [p2[1] - ny, p2[1] + ny], color="#14532d", lw=0.9, zorder=zorder + 0.2)

    def _draw_scale_bars(ax, y_bar: float):
        ax.plot([2.0, 12.0], [y_bar, y_bar], marker="|", linestyle="-", color="#0f172a", lw=2.0, markersize=11, zorder=8)
        ax.text(7.0, y_bar + 0.42, "SCALE CHECK: Measure with real ruler -> MUST equal 10.0 cm (Print 100% Actual Size!)",
                ha="center", fontsize=7.6, fontweight="bold", color="#0f172a")
        ax.plot([40.0, 50.0], [y_bar, y_bar], marker="|", linestyle="-", color="#0f172a", lw=2.0, markersize=11, zorder=8)
        ax.text(45.0, y_bar + 0.42, "SCALE CHECK: 10.0 cm (100 mm)", ha="center", fontsize=7.6, fontweight="bold", color="#0f172a")

    def _draw_side_elevation(ax):
        # Bearing shoe support zones
        ax.axvspan(-3.0, 1.0, ymin=0, ymax=0.14, color="#dcfce7", alpha=0.65, zorder=0)
        ax.axvspan(51.0, 55.0, ymin=0, ymax=0.14, color="#dcfce7", alpha=0.65, zorder=0)
        ax.text(-1.0, 1.25, "3 cm Shoe\n(Flat!)", ha="center", fontsize=6.8, fontweight="bold", color="#15803d")
        ax.text(53.0, 1.25, "3 cm Shoe\n(Flat!)", ha="center", fontsize=6.8, fontweight="bold", color="#15803d")

        # 1:1 Bottom Chord (58.0 cm, 6 mm OD) & Top Chord (34.7 cm, 6 mm OD)
        _draw_straw(ax, (-3.0, 0.0), (55.0, 0.0), od_cm=STRAW_OD, fc="#bae6fd", ec="#0284c7", zorder=2)
        _draw_straw(ax, (xs[1], 15.0), (xs[5], 15.0), od_cm=STRAW_OD, fc="#fecaca", ec="#dc2626", zorder=2)

        # Joint 1 Telescope Splice zones (3.5 cm sanded overlap inside chords)
        for sx in [15.5, 36.5]:
            _draw_straw(ax, (sx - 1.75, 0.0), (sx + 1.75, 0.0), od_cm=0.68, fc="#fde68a", ec="#b45309", lw=0.9, alpha=0.85, zorder=3, centerline=False)
            ax.text(sx, 0.68, "J1 Splice\n(3-4 cm sanded)", ha="center", va="bottom", fontsize=6.2, fontweight="bold", color="#92400e")
        _draw_straw(ax, (24.25, 15.0), (27.75, 15.0), od_cm=0.68, fc="#fde68a", ec="#b45309", lw=0.9, alpha=0.85, zorder=3, centerline=False)
        ax.text(23.7, 14.35, "J1 Top Splice (3-4 cm)", ha="right", va="top", fontsize=6.3, fontweight="bold", color="#92400e")

        # 60-deg End Posts (17.3 cm, 6 mm OD)
        _draw_straw(ax, (0.0, 0.0), (xs[1], 15.0), od_cm=STRAW_OD, fc="#fca5a5", ec="#dc2626", zorder=3)
        _draw_straw(ax, (52.0, 0.0), (xs[5], 15.0), od_cm=STRAW_OD, fc="#fca5a5", ec="#dc2626", zorder=3)

        # 5x Verticals (15.0 cm, 6 mm OD)
        for i in range(1, 6):
            _draw_straw(ax, (xs[i], 0.0), (xs[i], 15.0), od_cm=STRAW_OD, fc="#93c5fd", ec="#1d4ed8", zorder=3)

        # K-Diagonals (Upper = red, Lower = slate gray, 6 mm OD)
        for i in [1, 2]:
            _draw_straw(ax, (xs[i], 7.5), (xs[i + 1], 0.0), od_cm=STRAW_OD, fc="#cbd5e1", ec="#475569", zorder=2.5)
            _draw_straw(ax, (xs[i], 7.5), (xs[i + 1], 15.0), od_cm=STRAW_OD, fc="#fca5a5", ec="#dc2626", zorder=2.5)
        for i in [5, 4]:
            _draw_straw(ax, (xs[i], 7.5), (xs[i - 1], 0.0), od_cm=STRAW_OD, fc="#cbd5e1", ec="#475569", zorder=2.5)
            _draw_straw(ax, (xs[i], 7.5), (xs[i - 1], 15.0), od_cm=STRAW_OD, fc="#fca5a5", ec="#dc2626", zorder=2.5)

        # End Sub-Struts (emerald, 6 mm OD)
        _draw_straw(ax, (0.5 * dx, 7.5), (xs[1], 7.5), od_cm=STRAW_OD, fc="#a7f3d0", ec="#059669", zorder=2.5)
        _draw_straw(ax, (0.5 * dx, 7.5), (xs[1], 0.0), od_cm=STRAW_OD, fc="#a7f3d0", ec="#059669", zorder=2.5)
        _draw_straw(ax, (52.0 - 0.5 * dx, 7.5), (xs[5], 7.5), od_cm=STRAW_OD, fc="#a7f3d0", ec="#059669", zorder=2.5)
        _draw_straw(ax, (52.0 - 0.5 * dx, 7.5), (xs[5], 0.0), od_cm=STRAW_OD, fc="#a7f3d0", ec="#059669", zorder=2.5)

        # ALL GREEN CUT-STRAW COLLARS (8 mm OD, exact 1:1 length!)
        # Bottom chord: 2.0 cm at x=0 & x=52, 1.5 cm at interior stations
        for i, x in enumerate(xs):
            c_len = 2.0 if i in (0, 6) else 1.5
            _draw_collar(ax, (x, 0.0), (1.0, 0.0), c_len, od_cm=COLLAR_OD, zorder=6)
            ax.text(x, -0.78, f"x={x:.2f}\n({c_len:.1f}x0.8cm)", ha="center", va="top",
                    fontsize=6.5, fontweight="bold", color="#14532d")

        # Top chord: 1.5 cm collars at x1..x5
        for i in range(1, 6):
            _draw_collar(ax, (xs[i], 15.0), (1.0, 0.0), 1.5, od_cm=COLLAR_OD, zorder=6)
            ax.text(xs[i], 15.65, "1.5x0.8 cm", ha="center", va="bottom",
                    fontsize=6.4, fontweight="bold", color="#14532d")

        # K-Node mid-height collars: 1.8 cm vertical collars centered at y=7.5 cm
        for i in range(1, 6):
            _draw_collar(ax, (xs[i], 7.5), (0.0, 1.0), 1.8, od_cm=COLLAR_OD, zorder=6)
            ax.text(xs[i] + 0.52, 7.5, f"K{i}\n1.8x0.8", ha="left", va="center",
                    fontsize=6.4, fontweight="bold", color="#14532d",
                    bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="#16a34a", lw=0.6, alpha=0.85))

        # Edge-to-edge collar gap callouts on bottom chord (1:1 spacing check!)
        for i in range(6):
            l_half = 1.0 if i == 0 else 0.75
            r_half = 1.0 if i == 5 else 0.75
            gx1 = xs[i] + l_half
            gx2 = xs[i + 1] - r_half
            gap = gx2 - gx1
            ax.annotate("", xy=(gx2, -0.52), xytext=(gx1, -0.52),
                        arrowprops=dict(arrowstyle="<->", color="#0284c7", lw=0.9), zorder=7)
            ax.text(0.5 * (gx1 + gx2), -0.62, f"gap {gap:.2f} cm", ha="center", va="top",
                    fontsize=6.1, fontweight="bold", color="#0369a1")

        # Color & Collar Spec Legend (cleanly positioned in upper-left/right empty corner)
        ax.text(1.5, 13.7,
                "1:1 TRUE THICKNESS & COLLAR KEY\n"
                "• All Straws: 6.0 mm (0.60 cm) OD\n"
                "• Green Collars: 8.0 mm (0.80 cm) OD\n"
                "  - End Heels (x=0,52): 2.0 cm long\n"
                "  - Top/Bottom T-Joints: 1.5 cm long\n"
                "  - K1-K5 Mid Collars: 1.8 cm long",
                ha="left", va="top", fontsize=6.7, color="#0f172a",
                bbox=dict(boxstyle="round,pad=0.3", fc="#f8fafc", ec="#16a34a", lw=1.0, alpha=0.92), zorder=8)

        ax.axvline(26.0, color="#9333ea", linestyle="--", lw=1.4, zorder=7)
        _draw_scale_bars(ax, 17.3)

    def _draw_bottom_plan(ax):
        # Cardboard deck outline (-3.0 to 55.0, z in [-4.7, +4.7])
        ax.add_patch(Rectangle((-3.0, -4.7), 58.0, 9.4, facecolor="#fef3c7", edgecolor="#d97706", lw=1.2, linestyle=":", alpha=0.55, zorder=1))
        # Front & back bottom chords (6 mm OD)
        _draw_straw(ax, (-3.0, -5.0), (55.0, -5.0), od_cm=STRAW_OD, fc="#bae6fd", ec="#0284c7", zorder=2)
        _draw_straw(ax, (-3.0, +5.0), (55.0, +5.0), od_cm=STRAW_OD, fc="#bae6fd", ec="#0284c7", zorder=2)

        for i, x in enumerate(xs):
            # Transverse cross-beams (10.0 cm, 6 mm OD)
            _draw_straw(ax, (x, -5.0), (x, +5.0), od_cm=STRAW_OD, fc="#7dd3fc", ec="#0369a1", zorder=3)
            # Green collars on front & back chords
            c_len = 2.0 if i in (0, 6) else 1.5
            _draw_collar(ax, (x, -5.0), (1.0, 0.0), c_len, od_cm=COLLAR_OD, zorder=6)
            _draw_collar(ax, (x, +5.0), (1.0, 0.0), c_len, od_cm=COLLAR_OD, zorder=6)
            ax.text(x, -6.05, f"x={x:.2f} cm\n({c_len:.1f}cm collar)", ha="center", va="top",
                    fontsize=6.6, fontweight="bold", color="#14532d")
            if i < 6:
                if i % 2 == 0:
                    _draw_straw(ax, (xs[i], -5.0), (xs[i + 1], +5.0), od_cm=STRAW_OD, fc="#a7f3d0", ec="#059669", alpha=0.80, zorder=2.5)
                else:
                    _draw_straw(ax, (xs[i], +5.0), (xs[i + 1], -5.0), od_cm=STRAW_OD, fc="#a7f3d0", ec="#059669", alpha=0.80, zorder=2.5)

        ax.text(13.0, 0.0, "BOTTOM DECK PLAN 1:1 (6 mm Straws + 8 mm Collars)\n7x Cross-Beams (10.0 cm) + 6x Plan Braces (13.2 cm) + 58x9.4 cm Deck",
                ha="center", va="center", fontsize=7.6, fontweight="bold", color="#78350f",
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#f59e0b", alpha=0.90), zorder=7)
        ax.text(39.0, 0.0, "WIDTH = 10.0 cm center-to-center\n(Clear flat deck ~9.4 cm)",
                ha="center", va="center", fontsize=7.8, fontweight="bold", color="#0369a1",
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#0284c7", alpha=0.90), zorder=7)
        ax.axvline(26.0, color="#9333ea", linestyle="--", lw=1.4, zorder=7)
        _draw_scale_bars(ax, 7.6)

    def _draw_top_plan(ax):
        # Dashed footprint of outer slope down to x=0 and x=52 for alignment
        ax.plot([0.0, xs[1]], [-5.0, -5.0], ":", color="#94a3b8", lw=1.6, zorder=1)
        ax.plot([0.0, xs[1]], [+5.0, +5.0], ":", color="#94a3b8", lw=1.6, zorder=1)
        ax.plot([xs[5], 52.0], [-5.0, -5.0], ":", color="#94a3b8", lw=1.6, zorder=1)
        ax.plot([xs[5], 52.0], [+5.0, +5.0], ":", color="#94a3b8", lw=1.6, zorder=1)

        # Front & back top chords (34.7 cm, 6 mm OD)
        _draw_straw(ax, (xs[1], -5.0), (xs[5], -5.0), od_cm=STRAW_OD, fc="#fecaca", ec="#dc2626", zorder=2)
        _draw_straw(ax, (xs[1], +5.0), (xs[5], +5.0), od_cm=STRAW_OD, fc="#fecaca", ec="#dc2626", zorder=2)

        for i in range(1, 6):
            x = xs[i]
            _draw_straw(ax, (x, -5.0), (x, +5.0), od_cm=STRAW_OD, fc="#fca5a5", ec="#b91c1c", zorder=3)
            _draw_collar(ax, (x, -5.0), (1.0, 0.0), 1.5, od_cm=COLLAR_OD, zorder=6)
            _draw_collar(ax, (x, +5.0), (1.0, 0.0), 1.5, od_cm=COLLAR_OD, zorder=6)
            ax.text(x, -6.05, f"x={x:.2f} cm\n(1.5cm collar)", ha="center", va="top",
                    fontsize=6.6, fontweight="bold", color="#14532d")
            if i < 5:
                if (i - 1) % 2 == 0:
                    _draw_straw(ax, (xs[i], -5.0), (xs[i + 1], +5.0), od_cm=STRAW_OD, fc="#ddd6fe", ec="#6d28d9", alpha=0.82, zorder=2.5)
                else:
                    _draw_straw(ax, (xs[i], +5.0), (xs[i + 1], -5.0), od_cm=STRAW_OD, fc="#ddd6fe", ec="#6d28d9", alpha=0.82, zorder=2.5)

        ax.text(17.33, 0.0, "TOP FRAME PLAN 1:1 (6 mm Straws + 1.5 cm Collars)\n2x Top Chords (34.7 cm) + 5x Top Struts (10.0 cm)",
                ha="center", va="center", fontsize=7.6, fontweight="bold", color="#991b1b",
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#dc2626", alpha=0.90), zorder=7)
        ax.text(34.67, 0.0, "4x Top Plan Diagonals\n(13.2 cm each, 6 mm OD)",
                ha="center", va="center", fontsize=7.8, fontweight="bold", color="#6d28d9",
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#8b5cf6", alpha=0.90), zorder=7)
        ax.axvline(26.0, color="#9333ea", linestyle="--", lw=1.4, zorder=7)
        _draw_scale_bars(ax, 7.6)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(out_path) as pdf:
        pages_spec = [
            (_draw_side_elevation, -3.2, -2.5, 16.0, "PAGE 1/6: SIDE VIEW 1:1 — 6mm Straws & Green Collars (LEFT)", True),
            (_draw_side_elevation, 25.5, -2.5, 16.0, "PAGE 2/6: SIDE VIEW 1:1 — 6mm Straws & Green Collars (RIGHT)", False),
            (_draw_bottom_plan, -3.2, -10.5, 6.1, "PAGE 3/6: BOTTOM / DECK PLAN VIEW 1:1 (LEFT)", True),
            (_draw_bottom_plan, 25.5, -10.5, 6.1, "PAGE 4/6: BOTTOM / DECK PLAN VIEW 1:1 (RIGHT)", False),
            (_draw_top_plan, -3.2, -10.5, 6.1, "PAGE 5/6: TOP FRAME PLAN VIEW 1:1 (LEFT)", True),
            (_draw_top_plan, 25.5, -10.5, 6.1, "PAGE 6/6: TOP FRAME PLAN VIEW 1:1 (RIGHT)", False),
        ]
        for draw_fn, x0, y0, y_tape, footer, is_left in pages_spec:
            fig = plt.figure(figsize=(A4_W_IN, A4_H_IN))
            ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
            draw_fn(ax)
            ax.set_xlim(x0, x0 + A4_W_CM)
            ax.set_ylim(y0, y0 + A4_H_CM)
            if is_left:
                ax.text(25.6, y_tape, "TAPE LINE (x=26.0 cm) ->", ha="right", fontsize=8.0, fontweight="bold", color="#7e22ce")
            else:
                ax.text(26.4, y_tape, "<- TAPE LINE (x=26.0 cm)", ha="left", fontsize=8.0, fontweight="bold", color="#7e22ce")
            ax.text(x0 + 0.5 * A4_W_CM, y0 + 0.65,
                    f"{footer}  —  Align dashed x=26.0 cm line with matching half (100% Actual Size)",
                    ha="center", fontsize=8.0, fontweight="bold", color="#0f172a")
            ax.axis("off")
            pdf.savefig(fig)
            plt.close(fig)


def make_build_guide_pptx(diagrams_dir: Path, plots_dir: Path, out_pptx: Path) -> None:
    """Create a visual 7-slide step-by-step Build Guide PowerPoint (.pptx)."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    NAVY = RGBColor(0x0F, 0x17, 0x2A)
    SLATE = RGBColor(0x33, 0x41, 0x55)
    BLUE = RGBColor(0x02, 0x84, 0xC7)
    GREEN = RGBColor(0x16, 0xA3, 0x4A)
    AMBER = RGBColor(0xB4, 0x53, 0x09)
    RED = RGBColor(0xDC, 0x26, 0x26)
    WHITE = RGBColor(0xFF, 0xFF, 0xFF)
    LIGHT_BG = RGBColor(0xF8, 0xFA, 0xFC)
    MUTED = RGBColor(0x64, 0x74, 0x8B)

    def _add_title(slide, title_txt, sub_txt="", dark=False):
        tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.35), Inches(12.1), Inches(0.9))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        r = p.add_run()
        r.text = title_txt
        r.font.name = "Cambria"
        r.font.size = Pt(30)
        r.font.bold = True
        r.font.color.rgb = WHITE if dark else NAVY
        if sub_txt:
            p2 = tf.add_paragraph()
            r2 = p2.add_run()
            r2.text = sub_txt
            r2.font.name = "Calibri"
            r2.font.size = Pt(14)
            r2.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8) if dark else MUTED

    def _add_card(slide, x, y, w, h, title_txt, body_lines, fill=LIGHT_BG, border=RGBColor(0xCB, 0xD5, 0xE1), title_col=NAVY):
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
        shp.line.color.rgb = border
        shp.line.width = Pt(1.2)
        shp.adjustments[0] = 0.04
        tb = slide.shapes.add_textbox(Inches(x + 0.2), Inches(y + 0.15), Inches(w - 0.4), Inches(h - 0.3))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p0 = tf.paragraphs[0]
        r0 = p0.add_run()
        r0.text = title_txt
        r0.font.name = "Calibri"
        r0.font.size = Pt(16)
        r0.font.bold = True
        r0.font.color.rgb = title_col
        for line in body_lines:
            p = tf.add_paragraph()
            p.space_before = Pt(6)
            r = p.add_run()
            r.text = line
            r.font.name = "Calibri"
            r.font.size = Pt(13)
            r.font.color.rgb = SLATE

    # Slide 1: Cover Slide (Dark Navy)
    s1 = prs.slides.add_slide(blank)
    bg1 = s1.background.fill
    bg1.solid()
    bg1.fore_color.rgb = NAVY
    _add_title(
        s1,
        "ENGR002 Straw Bridge — Visual Build & Fabrication Guide",
        "Winning Design #1: Anti-Buckling K-Truss (Score: 8.36/10 | Target Weight: ~72 g | Clear Span: 52 cm)",
        dark=True,
    )
    k_img = plots_dir / "k_truss_analysis.png"
    if k_img.exists():
        s1.shapes.add_picture(str(k_img), Inches(0.6), Inches(1.55), width=Inches(7.7))
    _add_card(
        s1, 8.6, 1.55, 4.1, 5.2,
        "Key Project Specs (100% Compliant)",
        [
            "• Total Bridge Length: 58.0 cm (52.0 cm truss + 3 cm bearing shoe each end)",
            "• Clear Span Gap: >= 50.0 cm (4 cm rests freely on each support block)",
            "• Bridge Height: 15.0 cm (well below 25.0 cm limit)",
            "• Deck Width: 10.0 cm outer / 9.4 cm clear flat cardboard track",
            "• Target Mass: ~72 g (less than half the 150 g limit!)",
            "• Predicted Buckling Capacity: ~7.39 kg (13.8x SF at 500 g)",
        ],
        fill=RGBColor(0x1E, 0x29, 0x3B),
        border=BLUE,
        title_col=WHITE,
    )
    # Fix text color to light on dark card
    for para in s1.shapes[-1].text_frame.paragraphs[1:]:
        for run in para.runs:
            run.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

    # Slide 2: Clear Span, Supports & Constraints Diagram
    s2 = prs.slides.add_slide(blank)
    _add_title(s2, "Step 1: Clear Span, Support Geometry & Hard Rules",
               "Why 50 cm clear span is the air gap (NOT total length) and how your bridge sits freely")
    s2.shapes.add_picture(str(diagrams_dir / "01_constraints_and_supports.png"), Inches(0.55), Inches(1.3), width=Inches(12.2))

    # Slide 3: How to Connect Straws + Soldering Iron & Glue Rules
    s3 = prs.slides.add_slide(blank)
    _add_title(s3, "Step 2: Joining Straws Properly (Zero Kinks, Rule-Safe Adhesives)",
               "Telescope splices, cut-straw collars, low-temp hot glue, and soldering-iron caution")
    s3.shapes.add_picture(str(diagrams_dir / "02_joint_connections_and_welding.png"), Inches(0.55), Inches(1.3), width=Inches(12.2))

    # Slide 4: Complete K-Truss Cut List & 6-Stage Assembly Sequence
    s4 = prs.slides.add_slide(blank)
    _add_title(s4, "Step 3: K-Truss Cut List & 6-Stage Build Sequence",
               "Using continuous spliced chords + 1:1 wax-paper jig saves time and doubles joint reliability")
    s4.shapes.add_picture(str(diagrams_dir / "03_k_truss_assembly_and_cutlist.png"), Inches(0.55), Inches(1.3), width=Inches(12.2))

    # Slide 5: 1:1 Printable Blueprint Instructions + Home Test Setup
    s5 = prs.slides.add_slide(blank)
    _add_title(s5, "Step 4: Using the 6-Page 1:1 Printable Blueprint & Testing at Home",
               "Print K_Truss_1to1_Printable_Template.pdf at 100% Actual Size on A4 sheets")
    _add_card(
        s5, 0.6, 1.5, 5.9, 5.3,
        "How to Use the 6-Page 1:1 Blueprint",
        [
            "1. Print at 100% Actual Size (disable 'Fit to Page') and verify the 10.0 cm ruler bar.",
            "2. Pages 1-2 (Side View): Tape at x=26.0 cm, cover with wax paper, build both flat K-truss sides.",
            "3. Pages 3-4 (Bottom Deck Plan 1:1): Set upright sides 10.0 cm apart directly over the lines to align 7 cross-beams & 6 sway braces.",
            "4. Pages 5-6 (Top Frame Plan 1:1): Align 5 top struts & 4 top sway braces.",
        ],
        border=BLUE,
        title_col=BLUE,
    )
    _add_card(
        s5, 6.8, 1.5, 5.9, 5.3,
        "How to Set Up Your Home Testing Rig",
        [
            "1. Make two equal support stacks (books/wood blocks) 10-15 cm tall and >= 10 cm wide.",
            "2. Place them on a flat table so the EMPTY GAP between inner faces is exactly 50.0 cm.",
            "3. Set your bridge freely across the gap (~4 cm flat bearing on each support, NO tape/clamps).",
            "4. Weigh the finished bridge on a 0.1 g kitchen scale (must be <= 150.0 g).",
            "5. Tape a millimeter ruler vertically behind mid-span and record video as the 500 g cart crosses.",
        ],
        border=GREEN,
        title_col=GREEN,
    )

    # Slide 6: Decision Matrix Comparison (for team alignment & presentation prep)
    s6 = prs.slides.add_slide(blank)
    _add_title(s6, "Why We Chose K-Truss: 5-Design Decision Matrix",
               "Objective ranking from 3D FEA (verified in Autodesk Robot 2027) & Sensitivity Check")
    dm_img = plots_dir / "01_decision_matrix.png"
    if dm_img.exists():
        s6.shapes.add_picture(str(dm_img), Inches(0.55), Inches(1.45), width=Inches(12.2))

    # Slide 7: Pre-Submission Day Checklist
    s7 = prs.slides.add_slide(blank)
    bg7 = s7.background.fill
    bg7.solid()
    bg7.fore_color.rgb = NAVY
    _add_title(s7, "Pre-Submission Quality & Disqualification Checklist",
               "Verify every item before bringing your bridge to ENGR002 testing week", dark=True)
    _add_card(
        s7, 0.7, 1.6, 5.8, 5.1,
        "Physical Rule Audit",
        [
            "• Clear span between supports >= 50.0 cm (measured!)",
            "• Total bridge weight <= 150.0 g (target ~70-85 g)",
            "• Usable flat deck width >= 8.0 cm, zero glue bumps in wheel path",
            "• Maximum height above deck <= 25.0 cm (K-Truss = 15.0 cm)",
            "• Free-resting on two supports (zero glue/anchors/clamps)",
            "• Only plastic straws, glue, & cardboard deck surface used",
        ],
        fill=RGBColor(0x1E, 0x29, 0x3B),
        border=GREEN,
        title_col=WHITE,
    )
    for para in s7.shapes[-1].text_frame.paragraphs[1:]:
        for run in para.runs:
            run.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

    _add_card(
        s7, 6.8, 1.6, 5.8, 5.1,
        "Report & Video Prep",
        [
            "• Weigh 10 straws & do 15 cm single-straw buckling test on kitchen scale",
            "• Take clear photos of: joint tests, 1:1 jig assembly, scale weight, mid-span sag",
            "• Record slow-motion video of the 500 g cart crossing from left to right",
            "• Test progressive bonus weights on Prototype v1 before finalizing v2",
            "• Search YouTube for: 'STEM how to make a straw truss bridge' / 'K truss straw bridge' for quick gluing visuals",
        ],
        fill=RGBColor(0x1E, 0x29, 0x3B),
        border=BLUE,
        title_col=WHITE,
    )
    for para in s7.shapes[-1].text_frame.paragraphs[1:]:
        for run in para.runs:
            run.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

    out_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out_pptx)


def main() -> None:
    root = Path(__file__).resolve().parent
    guide_dir = root / "build_guide"
    plots_dir = root / "plots"

    d1 = guide_dir / "01_constraints_and_supports.png"
    d2 = guide_dir / "02_joint_connections_and_welding.png"
    d3 = guide_dir / "03_k_truss_assembly_and_cutlist.png"
    pdf_path = guide_dir / "K_Truss_1to1_Printable_Template.pdf"
    pptx_path = guide_dir / "ENGR002_K_Truss_Build_Guide.pptx"

    make_constraints_and_supports_diagram(d1)
    make_joint_connections_diagram(d2)
    make_k_truss_assembly_diagram(d3)
    make_1to1_printable_pdf(pdf_path)
    make_build_guide_pptx(guide_dir, plots_dir, pptx_path)
    print("Generated all build diagrams, 1:1 A4 PDF blueprint, and Build Guide PPTX!")


if __name__ == "__main__":
    main()
