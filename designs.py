"""Parametric 3D bridge definitions for the 5 candidate straw bridge designs.

Coordinate System (strict SI meters):
  X: Longitudinal along span, 0.0 (left support) -> DESIGN_SPAN_M (right support)
  Y: Vertical upward, 0.0 (deck surface) -> <= 0.250 m
  Z: Transverse across deck width, centered at z = 0

Every design is built as a true 3D structural frame/truss model so lateral bracing,
support reactions, out-of-plane behavior, and moving 2-axle wheel loads are simulated.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Literal

from config import (
    DESIGN_SPAN_M,
    DESIGN_WIDTH_M,
    END_BEARING_EXT_M,
    GLUE_MASS_PER_JOINT_G,
    STRAW,
    STRAW_OVERLAP_FACTOR,
    estimate_deck_mass_g,
)

MemberRole = Literal[
    "bottom_chord",
    "top_chord",
    "arch_chord",
    "diagonal",
    "vertical",
    "cross_beam",
    "top_strut",
    "bracing",
]


@dataclass(frozen=True)
class NodeDef:
    name: str
    x: float
    y: float
    z: float
    support: tuple[bool, bool, bool, bool, bool, bool] | None = None


@dataclass(frozen=True)
class MemberDef:
    name: str
    i_node: str
    j_node: str
    role: MemberRole
    bundle_count: int = 1
    pin_ends: bool = True  # True for secondary web/bracing, False for continuous chords


@dataclass
class BridgeDesign:
    key: str
    title: str
    short_name: str
    description: str
    span_m: float
    deck_width_m: float
    max_height_m: float
    nodes: dict[str, NodeDef] = field(default_factory=dict)
    members: list[MemberDef] = field(default_factory=list)
    deck_x_stations: list[float] = field(default_factory=list)
    creativity_score: float = 7.0  # 1-10 engineering creativity rating

    def add_node(
        self,
        name: str,
        x: float,
        y: float,
        z: float,
        support: tuple[bool, bool, bool, bool, bool, bool] | None = None,
    ) -> str:
        self.nodes[name] = NodeDef(name=name, x=x, y=y, z=z, support=support)
        return name

    def add_member(
        self,
        name: str,
        i_node: str,
        j_node: str,
        role: MemberRole,
        bundle_count: int = 1,
        pin_ends: bool = True,
    ) -> None:
        if i_node not in self.nodes or j_node not in self.nodes:
            raise KeyError(f"Unknown node in member {name}: {i_node} -> {j_node}")
        self.members.append(
            MemberDef(
                name=name,
                i_node=i_node,
                j_node=j_node,
                role=role,
                bundle_count=bundle_count,
                pin_ends=pin_ends,
            )
        )

    def member_length_m(self, m: MemberDef) -> float:
        ni, nj = self.nodes[m.i_node], self.nodes[m.j_node]
        return math.sqrt((nj.x - ni.x) ** 2 + (nj.y - ni.y) ** 2 + (nj.z - ni.z) ** 2)

    def total_straw_length_cm(self) -> float:
        # Include end-bearing overhang longitudinal extensions (2 cm each corner)
        core_m = sum(self.member_length_m(m) * m.bundle_count for m in self.members)
        overhang_m = 4.0 * (2.0 * END_BEARING_EXT_M)
        return (core_m + overhang_m) * 100.0

    def mass_breakdown_g(self) -> dict[str, float]:
        raw_straw_g = self.total_straw_length_cm() * STRAW.linear_mass_g_per_cm
        straw_with_overlap_g = raw_straw_g * STRAW_OVERLAP_FACTOR
        deck_g = estimate_deck_mass_g(
            span_m=self.span_m + 2.0 * END_BEARING_EXT_M,
            width_m=self.deck_width_m,
        )
        glue_g = len(self.nodes) * GLUE_MASS_PER_JOINT_G
        total_g = straw_with_overlap_g + deck_g + glue_g
        return {
            "straw_g": straw_with_overlap_g,
            "deck_g": deck_g,
            "glue_g": glue_g,
            "total_g": total_g,
            "node_count": float(len(self.nodes)),
            "member_count": float(len(self.members)),
        }

    def max_node_degree(self) -> int:
        deg: dict[str, int] = {k: 0 for k in self.nodes}
        for m in self.members:
            deg[m.i_node] += 1
            deg[m.j_node] += 1
        return max(deg.values()) if deg else 0


def _support_for_corner(is_left: bool, is_front: bool) -> tuple[bool, bool, bool, bool, bool, bool]:
    """Minimal statically determinate 3D support conditions (free resting, no clamping).

    Restraints: (DX, DY, DZ, RX, RY, RZ).
    - All 4 support corners carry vertical reaction (DY=True).
    - Front-left (x=0, z<0) fixes DX and DZ.
    - Front-right (x=L, z<0) fixes DZ (prevents yaw without constraining longitudinal Poisson/strain).
    """
    dx = is_left and is_front
    dy = True
    dz = is_front
    return (dx, dy, dz, False, False, False)


def _add_deck_frame(
    b: BridgeDesign,
    x_list: list[float],
    z_half: float,
    pin_chords: bool = False,
) -> None:
    """Add bottom chord nodes (with 4 corner supports), longitudinal bottom chords,
    transverse cross-beams, and zig-zag bottom lateral plan bracing."""
    n = len(x_list)
    for i, x in enumerate(x_list):
        is_end = i == 0 or i == n - 1
        is_left = i == 0
        sup_f = _support_for_corner(is_left, True) if is_end else None
        sup_b = _support_for_corner(is_left, False) if is_end else None
        b.add_node(f"BF_{i}", x, 0.0, -z_half, support=sup_f)
        b.add_node(f"BB_{i}", x, 0.0, +z_half, support=sup_b)

    for i in range(n - 1):
        b.add_member(f"BC_F_{i}", f"BF_{i}", f"BF_{i+1}", "bottom_chord", pin_ends=pin_chords)
        b.add_member(f"BC_B_{i}", f"BB_{i}", f"BB_{i+1}", "bottom_chord", pin_ends=pin_chords)
        # Alternating bottom lateral plan bracing against lateral twist/racking
        if i % 2 == 0:
            b.add_member(f"BLAT_{i}", f"BF_{i}", f"BB_{i+1}", "bracing", pin_ends=True)
        else:
            b.add_member(f"BLAT_{i}", f"BB_{i}", f"BF_{i+1}", "bracing", pin_ends=True)

    for i in range(n):
        b.add_member(f"CB_{i}", f"BF_{i}", f"BB_{i}", "cross_beam", pin_ends=False)


def _add_top_lateral_bracing(
    b: BridgeDesign,
    top_indices: list[int],
    prefix_f: str = "TF",
    prefix_b: str = "TB",
) -> None:
    """Add transverse top struts and top plan zig-zag lateral bracing."""
    for idx in top_indices:
        b.add_member(f"TS_{idx}", f"{prefix_f}_{idx}", f"{prefix_b}_{idx}", "top_strut", pin_ends=False)

    for k in range(len(top_indices) - 1):
        i0, i1 = top_indices[k], top_indices[k + 1]
        if k % 2 == 0:
            b.add_member(f"TLAT_{k}", f"{prefix_f}_{i0}", f"{prefix_b}_{i1}", "bracing", pin_ends=True)
        else:
            b.add_member(f"TLAT_{k}", f"{prefix_b}_{i0}", f"{prefix_f}_{i1}", "bracing", pin_ends=True)


# ---------------------------------------------------------------------------
# Design 1: Classic Equilateral Warren Truss (4 bays, 60-degree triangles)
# ---------------------------------------------------------------------------
def build_warren() -> BridgeDesign:
    L = DESIGN_SPAN_M
    W = DESIGN_WIDTH_M
    z_h = W / 2.0
    n_bays = 4
    dx = L / n_bays  # 0.130 m
    H = dx * math.sqrt(3.0) / 2.0  # 0.11258 m (60 deg)

    x_bot = [i * dx for i in range(n_bays + 1)]
    x_top = [(i + 0.5) * dx for i in range(n_bays)]

    b = BridgeDesign(
        key="warren",
        title="Design 1 — Classic Equilateral Warren Truss",
        short_name="1. Warren",
        description=(
            "4-bay 60-degree equilateral Warren truss (13.0 cm bays, 11.26 cm height). "
            "Uniform member lengths and minimal node congestion; classic baseline."
        ),
        span_m=L,
        deck_width_m=W,
        max_height_m=H,
        deck_x_stations=x_bot,
        creativity_score=5.5,
    )
    _add_deck_frame(b, x_bot, z_h, pin_chords=False)

    for i, x in enumerate(x_top):
        b.add_node(f"TF_{i}", x, H, -z_h)
        b.add_node(f"TB_{i}", x, H, +z_h)

    for i in range(len(x_top) - 1):
        b.add_member(f"TC_F_{i}", f"TF_{i}", f"TF_{i+1}", "top_chord", pin_ends=False)
        b.add_member(f"TC_B_{i}", f"TB_{i}", f"TB_{i+1}", "top_chord", pin_ends=False)

    for i in range(n_bays):
        for side, bp, tp in [("F", "BF", "TF"), ("B", "BB", "TB")]:
            b.add_member(f"D1_{side}_{i}", f"{bp}_{i}", f"{tp}_{i}", "diagonal", pin_ends=True)
            b.add_member(f"D2_{side}_{i}", f"{tp}_{i}", f"{bp}_{i+1}", "diagonal", pin_ends=True)

    _add_top_lateral_bracing(b, list(range(len(x_top))))
    return b


# ---------------------------------------------------------------------------
# Design 2: 6-Bay Pratt Truss (Long Diagonals in Tension, Verticals in Comp)
# ---------------------------------------------------------------------------
def build_pratt() -> BridgeDesign:
    L = DESIGN_SPAN_M
    W = DESIGN_WIDTH_M
    z_h = W / 2.0
    n_bays = 6
    dx = L / n_bays  # 0.08667 m
    H = 0.140        # 14.0 cm

    x_bot = [i * dx for i in range(n_bays + 1)]
    b = BridgeDesign(
        key="pratt",
        title="Design 2 — 6-Bay Pratt Truss (Tension Diagonals)",
        short_name="2. Pratt",
        description=(
            "6-bay Pratt truss (8.67 cm bays, 14.0 cm height). Long diagonals slope "
            "down toward mid-span to carry tension while shorter verticals carry compression."
        ),
        span_m=L,
        deck_width_m=W,
        max_height_m=H,
        deck_x_stations=x_bot,
        creativity_score=6.5,
    )
    _add_deck_frame(b, x_bot, z_h, pin_chords=False)

    top_idx = list(range(1, n_bays))  # 1..5
    for i in top_idx:
        b.add_node(f"TF_{i}", x_bot[i], H, -z_h)
        b.add_node(f"TB_{i}", x_bot[i], H, +z_h)

    for k in range(len(top_idx) - 1):
        i0, i1 = top_idx[k], top_idx[k + 1]
        b.add_member(f"TC_F_{i0}", f"TF_{i0}", f"TF_{i1}", "top_chord", pin_ends=False)
        b.add_member(f"TC_B_{i0}", f"TB_{i0}", f"TB_{i1}", "top_chord", pin_ends=False)

    for side, bp, tp in [("F", "BF", "TF"), ("B", "BB", "TB")]:
        # Inclined end posts
        b.add_member(f"EP_L_{side}", f"{bp}_0", f"{tp}_1", "diagonal", pin_ends=True)
        b.add_member(f"EP_R_{side}", f"{bp}_{n_bays}", f"{tp}_{n_bays-1}", "diagonal", pin_ends=True)
        # Verticals
        for i in top_idx:
            b.add_member(f"V_{side}_{i}", f"{bp}_{i}", f"{tp}_{i}", "vertical", pin_ends=True)
        # Tension diagonals sloping down toward mid-span (node 3)
        b.add_member(f"DP_L1_{side}", f"{tp}_1", f"{bp}_2", "diagonal", pin_ends=True)
        b.add_member(f"DP_L2_{side}", f"{tp}_2", f"{bp}_3", "diagonal", pin_ends=True)
        b.add_member(f"DP_R1_{side}", f"{tp}_5", f"{bp}_4", "diagonal", pin_ends=True)
        b.add_member(f"DP_R2_{side}", f"{tp}_4", f"{bp}_3", "diagonal", pin_ends=True)

    _add_top_lateral_bracing(b, top_idx)
    return b


# ---------------------------------------------------------------------------
# Design 3: 6-Bay Anti-Buckling K-Truss (Halved Compression Lengths)
# ---------------------------------------------------------------------------
def build_k_truss() -> BridgeDesign:
    L = DESIGN_SPAN_M
    W = DESIGN_WIDTH_M
    z_h = W / 2.0
    n_bays = 6
    dx = L / n_bays  # 0.08667 m
    H = 0.150        # 15.0 cm
    H_mid = H / 2.0  # 7.5 cm mid-height K-node

    x_bot = [i * dx for i in range(n_bays + 1)]
    b = BridgeDesign(
        key="k_truss",
        title="Design 3 — Anti-Buckling K-Truss",
        short_name="3. K-Truss",
        description=(
            "6-bay K-truss (8.67 cm bays, 15.0 cm height). Splits vertical posts and "
            "diagonals at mid-height (7.5 cm), raising Euler buckling resistance dramatically."
        ),
        span_m=L,
        deck_width_m=W,
        max_height_m=H,
        deck_x_stations=x_bot,
        creativity_score=8.0,
    )
    _add_deck_frame(b, x_bot, z_h, pin_chords=False)

    top_idx = list(range(1, n_bays))  # 1..5
    for i in top_idx:
        b.add_node(f"TF_{i}", x_bot[i], H, -z_h)
        b.add_node(f"TB_{i}", x_bot[i], H, +z_h)
        b.add_node(f"KF_{i}", x_bot[i], H_mid, -z_h)
        b.add_node(f"KB_{i}", x_bot[i], H_mid, +z_h)

    # End-post midpoint nodes to brace inclined end compression posts in half
    for side, z in [("F", -z_h), ("B", +z_h)]:
        b.add_node(f"EPM_L_{side}", 0.5 * dx, H_mid, z)
        b.add_node(f"EPM_R_{side}", L - 0.5 * dx, H_mid, z)

    for k in range(len(top_idx) - 1):
        i0, i1 = top_idx[k], top_idx[k + 1]
        b.add_member(f"TC_F_{i0}", f"TF_{i0}", f"TF_{i1}", "top_chord", pin_ends=False)
        b.add_member(f"TC_B_{i0}", f"TB_{i0}", f"TB_{i1}", "top_chord", pin_ends=False)

    for side, bp, kp, tp in [("F", "BF", "KF", "TF"), ("B", "BB", "KB", "TB")]:
        # Split inclined end posts + internal K brace
        b.add_member(f"EP_L1_{side}", f"{bp}_0", f"EPM_L_{side}", "diagonal", pin_ends=False)
        b.add_member(f"EP_L2_{side}", f"EPM_L_{side}", f"{tp}_1", "diagonal", pin_ends=False)
        b.add_member(f"EP_LB1_{side}", f"EPM_L_{side}", f"{kp}_1", "bracing", pin_ends=True)
        b.add_member(f"EP_LB2_{side}", f"EPM_L_{side}", f"{bp}_1", "bracing", pin_ends=True)

        b.add_member(f"EP_R1_{side}", f"{bp}_6", f"EPM_R_{side}", "diagonal", pin_ends=False)
        b.add_member(f"EP_R2_{side}", f"EPM_R_{side}", f"{tp}_5", "diagonal", pin_ends=False)
        b.add_member(f"EP_RB1_{side}", f"EPM_R_{side}", f"{kp}_5", "bracing", pin_ends=True)
        b.add_member(f"EP_RB2_{side}", f"EPM_R_{side}", f"{bp}_5", "bracing", pin_ends=True)

        # Continuous vertical straw running through mid-height K-node
        for i in top_idx:
            b.add_member(f"VL_{side}_{i}", f"{bp}_{i}", f"{kp}_{i}", "vertical", pin_ends=False)
            b.add_member(f"VU_{side}_{i}", f"{kp}_{i}", f"{tp}_{i}", "vertical", pin_ends=False)

        # K-diagonals meeting at mid-height K-nodes (symmetric about mid-span i=3)
        # Left interior bays: (1->2) and (2->3)
        for i in [1, 2]:
            b.add_member(f"KL_D_{side}_{i}", f"{kp}_{i}", f"{bp}_{i+1}", "diagonal", pin_ends=True)
            b.add_member(f"KL_U_{side}_{i}", f"{kp}_{i}", f"{tp}_{i+1}", "diagonal", pin_ends=True)
        # Right interior bays: (5->4) and (4->3)
        for i in [5, 4]:
            b.add_member(f"KR_D_{side}_{i}", f"{kp}_{i}", f"{bp}_{i-1}", "diagonal", pin_ends=True)
            b.add_member(f"KR_U_{side}_{i}", f"{kp}_{i}", f"{tp}_{i-1}", "diagonal", pin_ends=True)

    _add_top_lateral_bracing(b, top_idx)
    return b


# ---------------------------------------------------------------------------
# Design 4: Tied-Arch / Bowstring Polygonal Truss (Parabolic Compression Arch)
# ---------------------------------------------------------------------------
def build_tied_arch() -> BridgeDesign:
    L = DESIGN_SPAN_M
    W = DESIGN_WIDTH_M
    z_h = W / 2.0
    n_bays = 6
    dx = L / n_bays  # 0.08667 m
    H_max = 0.180    # 18.0 cm at mid-span

    x_bot = [i * dx for i in range(n_bays + 1)]
    b = BridgeDesign(
        key="tied_arch",
        title="Design 4 — Tied-Arch / Bowstring Polygonal Truss",
        short_name="4. Tied-Arch",
        description=(
            "6-bay segmented parabolic arch (18.0 cm crown) tied by continuous tension "
            "deck chords with vertical hangers and light web diagonals for moving-load shear."
        ),
        span_m=L,
        deck_width_m=W,
        max_height_m=H_max,
        deck_x_stations=x_bot,
        creativity_score=8.8,
    )
    _add_deck_frame(b, x_bot, z_h, pin_chords=False)

    top_idx = list(range(1, n_bays))  # 1..5
    for i in top_idx:
        x = x_bot[i]
        y_arch = 4.0 * H_max * (x / L) * (1.0 - x / L)  # 10.0, 16.0, 18.0, 16.0, 10.0 cm
        b.add_node(f"TF_{i}", x, y_arch, -z_h)
        b.add_node(f"TB_{i}", x, y_arch, +z_h)

    for side, bp, tp in [("F", "BF", "TF"), ("B", "BB", "TB")]:
        # Arch rib segments from left end (0) -> 1 -> 2 -> 3 -> 4 -> 5 -> right end (6)
        b.add_member(f"AR_0_{side}", f"{bp}_0", f"{tp}_1", "arch_chord", pin_ends=False)
        for i in range(1, n_bays - 1):
            b.add_member(f"AR_{i}_{side}", f"{tp}_{i}", f"{tp}_{i+1}", "arch_chord", pin_ends=False)
        b.add_member(f"AR_{n_bays-1}_{side}", f"{tp}_{n_bays-1}", f"{bp}_{n_bays}", "arch_chord", pin_ends=False)

        # Vertical hangers
        for i in top_idx:
            b.add_member(f"HG_{side}_{i}", f"{bp}_{i}", f"{tp}_{i}", "vertical", pin_ends=True)

        # Light web diagonals for asymmetrical moving-cart load stability
        b.add_member(f"WD_L1_{side}", f"{tp}_1", f"{bp}_2", "diagonal", pin_ends=True)
        b.add_member(f"WD_L2_{side}", f"{tp}_2", f"{bp}_3", "diagonal", pin_ends=True)
        b.add_member(f"WD_R1_{side}", f"{tp}_5", f"{bp}_4", "diagonal", pin_ends=True)
        b.add_member(f"WD_R2_{side}", f"{tp}_4", f"{bp}_3", "diagonal", pin_ends=True)

    _add_top_lateral_bracing(b, top_idx)
    return b


# ---------------------------------------------------------------------------
# Design 5: Variable-Depth Parabolic Tapered Space-Truss (Unique Concept)
# ---------------------------------------------------------------------------
def build_camelback_space() -> BridgeDesign:
    L = DESIGN_SPAN_M
    W_bot = 0.110  # 11.0 cm wide deck base for overturning stability & cart room
    W_top = 0.080  # 8.0 cm narrower top chord (inward-canted 3D trapezoidal truss)
    z_bot = W_bot / 2.0
    z_top = W_top / 2.0
    n_bays = 6
    dx = L / n_bays  # 0.08667 m

    H_min = 0.065
    H_max = 0.190  # 19.0 cm at mid-span (well under 25 cm rule)

    x_bot = [i * dx for i in range(n_bays + 1)]
    b = BridgeDesign(
        key="camelback_space",
        title="Design 5 — Variable-Depth Tapered Space-Truss (Camelback 3D)",
        short_name="5. Camelback 3D",
        description=(
            "Unique 3D inward-canted trapezoidal space truss (11.0 cm deck -> 8.0 cm top) "
            "with parabolic variable depth (13.4 -> 19.0 cm) matching the bending moment "
            "envelope, plus 2x nested central top compression chords and Pratt tension diagonals."
        ),
        span_m=L,
        deck_width_m=W_bot,
        max_height_m=H_max,
        deck_x_stations=x_bot,
        creativity_score=9.6,
    )
    _add_deck_frame(b, x_bot, z_bot, pin_chords=False)

    top_idx = list(range(1, n_bays))  # 1..5
    for i in top_idx:
        x = x_bot[i]
        y_top = H_min + (H_max - H_min) * (4.0 * (x / L) * (1.0 - x / L))
        b.add_node(f"TF_{i}", x, y_top, -z_top)
        b.add_node(f"TB_{i}", x, y_top, +z_top)

    for k in range(len(top_idx) - 1):
        i0, i1 = top_idx[k], top_idx[k + 1]
        # Double-nested (2x) top compression spine along all 4 upper chords
        b.add_member(f"TC_F_{i0}", f"TF_{i0}", f"TF_{i1}", "top_chord", bundle_count=2, pin_ends=False)
        b.add_member(f"TC_B_{i0}", f"TB_{i0}", f"TB_{i1}", "top_chord", bundle_count=2, pin_ends=False)

    for side, bp, tp in [("F", "BF", "TF"), ("B", "BB", "TB")]:
        # Double-nested inclined end compression posts (high axial thrust at portals)
        b.add_member(f"EP_L_{side}", f"{bp}_0", f"{tp}_1", "diagonal", bundle_count=2, pin_ends=True)
        b.add_member(f"EP_R_{side}", f"{bp}_{n_bays}", f"{tp}_{n_bays-1}", "diagonal", bundle_count=2, pin_ends=True)

        # Canted compression verticals
        for i in top_idx:
            b.add_member(f"V_{side}_{i}", f"{bp}_{i}", f"{tp}_{i}", "vertical", bundle_count=1, pin_ends=True)

        # Tension-oriented diagonals sloping downward toward mid-span
        b.add_member(f"DP_L1_{side}", f"{tp}_1", f"{bp}_2", "diagonal", bundle_count=1, pin_ends=True)
        b.add_member(f"DP_L2_{side}", f"{tp}_2", f"{bp}_3", "diagonal", bundle_count=1, pin_ends=True)
        b.add_member(f"DP_R1_{side}", f"{tp}_5", f"{bp}_4", "diagonal", bundle_count=1, pin_ends=True)
        b.add_member(f"DP_R2_{side}", f"{tp}_4", f"{bp}_3", "diagonal", bundle_count=1, pin_ends=True)

    _add_top_lateral_bracing(b, top_idx)
    return b


def get_all_designs() -> list[BridgeDesign]:
    return [
        build_warren(),
        build_pratt(),
        build_k_truss(),
        build_tied_arch(),
        build_camelback_space(),
    ]
