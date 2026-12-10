"""DXF CAD exporter for all straw bridge designs.

Generates:
  1. 3D structural wireframe DXF (in centimeters, semantic layers for Autodesk Robot / AutoCAD)
  2. 2D front-elevation CAD DXF with span/height dimensions & annotations
"""

from __future__ import annotations

from pathlib import Path

import ezdxf

from config import END_BEARING_EXT_M
from designs import BridgeDesign

ROLE_LAYER_COLORS = {
    "bottom_chord": ("BOTTOM_CHORD", 5),     # Blue
    "top_chord": ("TOP_CHORD", 1),           # Red
    "arch_chord": ("ARCH_CHORD", 1),         # Red
    "diagonal": ("DIAGONALS", 3),            # Green
    "vertical": ("VERTICALS", 6),            # Magenta
    "cross_beam": ("CROSS_BEAMS", 4),        # Cyan
    "top_strut": ("TOP_STRUTS", 2),          # Yellow
    "bracing": ("LATERAL_BRACING", 8),       # Gray
}


def export_design_dxfs(design: BridgeDesign, out_dir: Path) -> tuple[Path, Path]:
    """Export 3D wireframe and 2D elevation DXFs (units = cm) for a BridgeDesign."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path_3d = out_dir / f"{design.key}_3d.dxf"
    path_2d = out_dir / f"{design.key}_2d_elevation.dxf"

    # ---- 1. 3D Wireframe DXF (cm) ----
    doc3 = ezdxf.new("R2010")
    doc3.units = ezdxf.units.CM
    msp3 = doc3.modelspace()

    for layer_name, color_id in ROLE_LAYER_COLORS.values():
        if layer_name not in doc3.layers:
            doc3.layers.add(layer_name, color=color_id)
    doc3.layers.add("SUPPORTS", color=7)
    doc3.layers.add("DECK_OUTLINE", color=30)

    # Note: Autodesk Robot uses Z-up or Y-up depending on template; we export
    # standard CAD X = span (cm), Y = width (cm), Z = elevation (cm) in 3D DXF
    # so it imports directly upright into AutoCAD / Robot 3D frames!
    for m in design.members:
        ni, nj = design.nodes[m.i_node], design.nodes[m.j_node]
        layer_name, _ = ROLE_LAYER_COLORS[m.role]
        p1 = (ni.x * 100.0, ni.z * 100.0, ni.y * 100.0)
        p2 = (nj.x * 100.0, nj.z * 100.0, nj.y * 100.0)
        msp3.add_line(p1, p2, dxfattribs={"layer": layer_name})

    # Support bearing triangles & deck surface outline
    ext_cm = END_BEARING_EXT_M * 100.0
    span_cm = design.span_m * 100.0
    hw_cm = (design.deck_width_m * 100.0) / 2.0
    msp3.add_lwpolyline(
        [
            (-ext_cm, -hw_cm),
            (span_cm + ext_cm, -hw_cm),
            (span_cm + ext_cm, hw_cm),
            (-ext_cm, hw_cm),
            (-ext_cm, -hw_cm),
        ],
        dxfattribs={"layer": "DECK_OUTLINE"},
    )
    for nd in design.nodes.values():
        if nd.support is not None:
            msp3.add_circle(
                (nd.x * 100.0, nd.z * 100.0, nd.y * 100.0),
                radius=0.5,
                dxfattribs={"layer": "SUPPORTS"},
            )

    doc3.saveas(path_3d)

    # ---- 2. 2D Front Elevation DXF (cm) ----
    doc2 = ezdxf.new("R2010")
    doc2.units = ezdxf.units.CM
    msp2 = doc2.modelspace()

    for layer_name, color_id in ROLE_LAYER_COLORS.values():
        if layer_name not in doc2.layers:
            doc2.layers.add(layer_name, color=color_id)
    doc2.layers.add("DIMENSIONS", color=7)

    # Project front-truss members (both endpoints z <= 0) onto 2D X-Y plane
    seen_2d: set[tuple[tuple[float, float], tuple[float, float]]] = set()
    for m in design.members:
        if m.role in ("cross_beam", "top_strut", "bracing") and (
            design.nodes[m.i_node].z * design.nodes[m.j_node].z < 0
        ):
            continue
        ni, nj = design.nodes[m.i_node], design.nodes[m.j_node]
        if ni.z > 1e-6 or nj.z > 1e-6:
            continue
        p1 = (round(ni.x * 100.0, 3), round(ni.y * 100.0, 3))
        p2 = (round(nj.x * 100.0, 3), round(nj.y * 100.0, 3))
        edge_key = (min(p1, p2), max(p1, p2))
        if edge_key in seen_2d:
            continue
        seen_2d.add(edge_key)
        layer_name, _ = ROLE_LAYER_COLORS[m.role]
        msp2.add_line(p1, p2, dxfattribs={"layer": layer_name})

    # Add deck overhang line + dimension callouts
    msp2.add_line((-ext_cm, 0.0), (span_cm + ext_cm, 0.0), dxfattribs={"layer": "BOTTOM_CHORD"})
    msp2.add_text(
        f"{design.title} | Span={span_cm:.1f} cm | H={design.max_height_m*100:.2f} cm | W={design.deck_width_m*100:.1f} cm",
        height=1.2,
        dxfattribs={"layer": "DIMENSIONS", "insert": (0.0, design.max_height_m * 100.0 + 3.0)},
    )
    dim_span = msp2.add_linear_dim(
        base=(span_cm / 2.0, -4.5),
        p1=(0.0, 0.0),
        p2=(span_cm, 0.0),
        dimstyle="Standard",
        override={"dimtxt": 1.4, "dimasz": 0.9},
        dxfattribs={"layer": "DIMENSIONS"},
    )
    dim_span.render()

    doc2.saveas(path_2d)
    return path_3d, path_2d
