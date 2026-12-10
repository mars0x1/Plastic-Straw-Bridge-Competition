"""Autodesk Robot Structural Analysis 2027 (RobotOM) native builder, solver & cross-checker.

Builds all 5 bridge designs natively inside Robot 2027 with exact polypropylene
hollow-tube sections, pin-end bar releases, 3D supports, dead load, mid-span and
quarter-span 500 g moving-cart load cases, runs Robot's FEA CalcEngine, extracts
displacements, axial forces, and reactions, cross-checks them against PyNiteFEA,
and saves native solved .rtd project files.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from config import DESIGN_SPAN_M, STRAW
from designs import BridgeDesign, get_all_designs
from fea_engine import _axle_tributary_loads, _build_base_model, simulate_design


def detect_robot_installation() -> dict[str, Any]:
    """Check whether Autodesk Robot Structural Analysis is installed on disk/registry."""
    autodesk_dir = Path("C:/Program Files/Autodesk")
    robot_dirs: list[str] = []
    if autodesk_dir.exists():
        for entry in autodesk_dir.iterdir():
            if "robot" in entry.name.lower():
                robot_dirs.append(str(entry))

    progid_exists = False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "Robot.Application"):
            progid_exists = True
    except Exception:
        progid_exists = False

    return {
        "autodesk_root_exists": autodesk_dir.exists(),
        "robot_dirs": robot_dirs,
        "com_progid_registered": progid_exists,
    }


def _apply_cart_load_to_case(
    case_obj: Any,
    design: BridgeDesign,
    node_map: dict[str, int],
    cart_center_m: float,
    constants: Any,
) -> None:
    st_loads, _ = _axle_tributary_loads(design.deck_x_stations, cart_center_m)
    for st_idx, load_down_n in st_loads.items():
        if load_down_n <= 0.0:
            continue
        for prefix in ("BF", "BB"):
            nid = node_map[f"{prefix}_{st_idx}"]
            rec_idx = case_obj.Records.New(constants.I_LRT_NODE_FORCE)
            rec = case_obj.Records.Get(rec_idx)
            rec.Objects.FromText(str(nid))
            rec.SetValue(constants.I_NFRV_FZ, -0.5 * load_down_n)


def build_and_solve_in_robot(
    designs: list[BridgeDesign],
    out_dir: Path,
) -> list[dict[str, Any]]:
    """Build, calculate, cross-check against PyNiteFEA, and save .rtd files for all designs."""
    from win32com.client import constants, gencache  # type: ignore

    rob = gencache.EnsureDispatch("Robot.Application")
    rob.Visible = False
    rob.Interactive = 0

    out_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []

    for d in designs:
        print(f"Building & solving in Autodesk Robot 2027: {d.title}...")
        pynite_sum = simulate_design(d)
        _, nodal_dead_n = _build_base_model(d)

        rob.Project.New(constants.I_PT_FRAME_3D)
        proj = rob.Project
        s = proj.Structure
        lbls = s.Labels

        # 1. Material
        mat = lbls.Create(constants.I_LT_MATERIAL, "PP_STRAW")
        md = mat.Data
        md.Type = constants.I_MT_USER
        md.E = STRAW.youngs_modulus_pa
        md.NU = STRAW.poissons_ratio
        md.RO = STRAW.density_kg_m3 * 9.80665
        md.RE = STRAW.local_yield_stress_pa
        lbls.Store(mat)

        # 2. Hollow straw sections (1x, 2x, etc.) with full geometry (Vy, Vpy, Vz, Vpz, Ay, Az)
        bundles = sorted({m.bundle_count for m in d.members})
        r_outer = STRAW.outer_diameter_m / 2.0
        for bcnt in bundles:
            sec_name = f"STRAW_{bcnt}X"
            sec = lbls.Create(constants.I_LT_BAR_SECTION, sec_name)
            sd = sec.Data
            sd.Type = constants.I_BST_NS_TUBE
            sd.ShapeType = constants.I_BSST_USER_TUBE
            sd.MaterialName = "PP_STRAW"
            ns = sd.CreateNonstd(0.0)
            ns.SetValue(constants.I_BSNDV_TUBE_D, STRAW.outer_diameter_m)
            ns.SetValue(constants.I_BSNDV_TUBE_T, STRAW.wall_thickness_m)
            sd.CalcNonstdGeometry()
            if bcnt != 1:
                sd.SetValue(constants.I_BSDV_AX, STRAW.area_m2 * bcnt)
                sd.SetValue(constants.I_BSDV_AY, 0.5 * STRAW.area_m2 * bcnt)
                sd.SetValue(constants.I_BSDV_AZ, 0.5 * STRAW.area_m2 * bcnt)
                sd.SetValue(constants.I_BSDV_IY, STRAW.moment_of_inertia_m4 * bcnt)
                sd.SetValue(constants.I_BSDV_IZ, STRAW.moment_of_inertia_m4 * bcnt)
                sd.SetValue(constants.I_BSDV_IX, STRAW.torsion_constant_m4 * bcnt)
                sd.SetValue(constants.I_BSDV_VY, r_outer)
                sd.SetValue(constants.I_BSDV_VPY, r_outer)
                sd.SetValue(constants.I_BSDV_VZ, r_outer)
                sd.SetValue(constants.I_BSDV_VPZ, r_outer)
                sd.SetValue(constants.I_BSDV_WY, (STRAW.moment_of_inertia_m4 * bcnt) / r_outer)
                sd.SetValue(constants.I_BSDV_WZ, (STRAW.moment_of_inertia_m4 * bcnt) / r_outer)
            lbls.Store(sec)

        # 3. Pin-end bar release (RY & RZ released, RX kept fixed against spinning)
        rel = lbls.Create(constants.I_LT_BAR_RELEASE, "PIN_ENDS")
        rel.Data.StartNode.RY = 1
        rel.Data.StartNode.RZ = 1
        rel.Data.EndNode.RY = 1
        rel.Data.EndNode.RZ = 1
        lbls.Store(rel)

        # 4. Create Nodes & Supports (Robot 3D: X=span, Y=width, Z=elevation)
        node_map: dict[str, int] = {}
        support_cache: dict[tuple[bool, bool, bool], str] = {}
        for idx, (n_name, nd) in enumerate(d.nodes.items(), start=1):
            s.Nodes.Create(idx, nd.x, nd.z, nd.y)
            node_map[n_name] = idx
            if nd.support is not None:
                # PyNite (DX, DY_vert, DZ_trans) -> Robot (UX, UY_trans, UZ_vert)
                key_sup = (nd.support[0], nd.support[2], nd.support[1])
                if key_sup not in support_cache:
                    sup_name = f"SUP_{int(key_sup[0])}{int(key_sup[1])}{int(key_sup[2])}"
                    sup_lbl = lbls.Create(constants.I_LT_NODE_SUPPORT, sup_name)
                    sdata = sup_lbl.Data
                    sdata.UX = int(key_sup[0])
                    sdata.UY = int(key_sup[1])
                    sdata.UZ = int(key_sup[2])
                    sdata.RX = 0
                    sdata.RY = 0
                    sdata.RZ = 0
                    lbls.Store(sup_lbl)
                    support_cache[key_sup] = sup_name
                s.Nodes.Get(idx).SetLabel(constants.I_LT_NODE_SUPPORT, support_cache[key_sup])

        # 5. Create Bars
        bar_map: dict[str, int] = {}
        for b_idx, m in enumerate(d.members, start=1):
            s.Bars.Create(b_idx, node_map[m.i_node], node_map[m.j_node])
            bar = s.Bars.Get(b_idx)
            bar.SetLabel(constants.I_LT_BAR_SECTION, f"STRAW_{m.bundle_count}X")
            bar.SetLabel(constants.I_LT_MATERIAL, "PP_STRAW")
            if m.pin_ends:
                bar.SetLabel(constants.I_LT_BAR_RELEASE, "PIN_ENDS")
            bar_map[m.name] = b_idx

        # 6. Load Cases & Combinations
        # Case 1: Dead load
        c_dead = s.Cases.CreateSimple(1, "DEAD", constants.I_CN_PERMANENT, constants.I_CAT_STATIC_LINEAR)
        for n_name, fy_n in nodal_dead_n.items():
            rec_idx = c_dead.Records.New(constants.I_LRT_NODE_FORCE)
            rec = c_dead.Records.Get(rec_idx)
            rec.Objects.FromText(str(node_map[n_name]))
            rec.SetValue(constants.I_NFRV_FZ, fy_n)

        # Case 2: 500 g cart at mid-span (x = L/2)
        c_mid = s.Cases.CreateSimple(2, "CART_MID", constants.I_CN_EXPLOATATION, constants.I_CAT_STATIC_LINEAR)
        _apply_cart_load_to_case(c_mid, d, node_map, DESIGN_SPAN_M * 0.50, constants)

        # Case 3: 500 g cart at quarter-span (x = L/4)
        c_qtr = s.Cases.CreateSimple(3, "CART_QTR", constants.I_CN_EXPLOATATION, constants.I_CAT_STATIC_LINEAR)
        _apply_cart_load_to_case(c_qtr, d, node_map, DESIGN_SPAN_M * 0.25, constants)

        # Combination 4: DEAD + CART_MID
        comb_mid = s.Cases.CreateCombination(
            4, "ULS_MID", constants.I_CBT_ULS, constants.I_CN_EXPLOATATION, constants.I_CAT_COMB
        )
        comb_mid.CaseFactors.New(1, 1.0)
        comb_mid.CaseFactors.New(2, 1.0)

        # Combination 5: DEAD + CART_QTR
        comb_qtr = s.Cases.CreateCombination(
            5, "ULS_QTR", constants.I_CBT_ULS, constants.I_CN_EXPLOATATION, constants.I_CAT_COMB
        )
        comb_qtr.CaseFactors.New(1, 1.0)
        comb_qtr.CaseFactors.New(3, 1.0)

        # 7. Calculate in Autodesk Robot 2027
        calc_ok = bool(proj.CalcEngine.Calculate())

        # 8. Extract results for ULS_MID (Case 4) & compare with PyNiteFEA mid-span step
        mid_x = d.span_m / 2.0
        bot_nodes = [nd for nd in d.nodes.values() if nd.name.startswith("BF_") or nd.name.startswith("BB_")]
        min_dist = min(abs(nd.x - mid_x) for nd in bot_nodes)
        mid_nodes = [nd.name for nd in bot_nodes if abs(abs(nd.x - mid_x) - min_dist) < 1e-6]

        rob_mid_defl_mm = max(
            abs(float(s.Results.Nodes.Displacements.Value(node_map[n], 4).UZ)) for n in mid_nodes
        ) * 1000.0

        rob_comp_4, rob_tens_4 = 0.0, 0.0
        rob_comp_5, rob_tens_5 = 0.0, 0.0
        for m in d.members:
            b_idx = bar_map[m.name]
            f4 = float(s.Results.Bars.Forces.Value(b_idx, 4, 0.5).FX)
            f5 = float(s.Results.Bars.Forces.Value(b_idx, 5, 0.5).FX)
            if f4 > 0:
                rob_comp_4 = max(rob_comp_4, f4)
            else:
                rob_tens_4 = max(rob_tens_4, -f4)
            if f5 > 0:
                rob_comp_5 = max(rob_comp_5, f5)
            else:
                rob_tens_5 = max(rob_tens_5, -f5)

        sup_rxn_sum = sum(
            float(s.Results.Nodes.Reactions.Value(node_map[n], 4).FZ)
            for n, nd in d.nodes.items()
            if nd.support is not None
        )

        rtd_path = str((out_dir / f"{d.key}.rtd").resolve())
        try:
            proj.SaveAs(rtd_path)
        except Exception:
            rtd_path = str((out_dir / f"{d.key}_fixed.rtd").resolve())
            proj.SaveAs(rtd_path)

        py_mid = pynite_sum.midspan_step
        row = {
            "key": d.key,
            "title": d.title,
            "robot_calc_ok": calc_ok,
            "rtd_path": rtd_path,
            "robot_mid_defl_mm": round(rob_mid_defl_mm, 4),
            "pynite_mid_defl_mm": round(py_mid.midspan_deflection_mm, 4),
            "defl_diff_mm": round(abs(rob_mid_defl_mm - py_mid.midspan_deflection_mm), 5),
            "robot_mid_peak_comp_n": round(rob_comp_4, 4),
            "pynite_mid_peak_comp_n": round(py_mid.peak_comp_n, 4),
            "robot_mid_peak_tens_n": round(rob_tens_4, 4),
            "pynite_mid_peak_tens_n": round(py_mid.peak_tens_n, 4),
            "robot_qtr_peak_comp_n": round(rob_comp_5, 4),
            "robot_mid_rxn_sum_n": round(sup_rxn_sum, 4),
            "pynite_mid_rxn_sum_n": round(py_mid.rxn_left_n + py_mid.rxn_right_n, 4),
        }
        results.append(row)
        print(
            f"  OK={calc_ok} | Robot Mid Sag={row['robot_mid_defl_mm']} mm vs PyNite={row['pynite_mid_defl_mm']} mm "
            f"| Robot PeakC={row['robot_mid_peak_comp_n']} N vs PyNite={row['pynite_mid_peak_comp_n']} N"
        )

    return results


def main() -> None:
    root = Path(__file__).resolve().parent
    robot_dir = root / "robot"
    designs = get_all_designs()
    res = build_and_solve_in_robot(designs, robot_dir)
    out_json = root / "results" / "robot_verification.json"
    out_json.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"Saved {len(res)} solved Robot .rtd projects and {out_json}")


if __name__ == "__main__":
    main()
