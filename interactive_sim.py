"""Generate a self-contained interactive 3D Moving-Cart & Collapse Simulator HTML.

Features:
  - Switch instantly between all 5 simulated 3D bridge designs
  - Live Cart Weight slider (100 g to 8,000 g; default 500 g) + quick presets
  - Live Cart Speed slider (0.2x to 4.0x), Play/Pause, Reset, and Manual Position scrubber
  - Straw Quality / Joint Capacity selector (Standard, Thin/Weak, Thick/Reinforced)
  - 1x (Real Life Scale) vs. Magnified Elastic Deflection toggle & slider
  - True Progressive Collapse / Break Visualization:
      * Buckled compression straws visibly kink/fold outward at mid-length
      * Snapped tension/joint members visibly split open
      * Bridge hinges and drops in real centimeters right at the failed member,
        tilting the 3D rolling cart into the break!
"""

from __future__ import annotations

import json
from pathlib import Path

from config import CART_WHEELBASE_M, MOVING_LOAD_STEPS, STRAW
from decision_matrix import compute_decision_matrix
from designs import get_all_designs
from fea_engine import _axle_tributary_loads, _build_base_model, simulate_design


def _extract_linear_superposition_data() -> list[dict]:
    """Solve Dead + 51 unit-500g Live steps separately so JS can scale cart mass accurately."""
    designs = get_all_designs()
    summaries = [simulate_design(d) for d in designs]
    matrix_rows = compute_decision_matrix(summaries)
    rank_by_key = {r.design_key: (r.rank, r.total_score_10) for r in matrix_rows}

    designs_payload: list[dict] = []

    for d in designs:
        model, nodal_dead_n = _build_base_model(d)
        for node_name, fy_n in nodal_dead_n.items():
            model.add_node_load(node_name, "FY", fy_n, case="Dead")
        model.add_load_combo("DeadOnly", {"Dead": 1.0})

        x_stations = d.deck_x_stations
        cart_centers = [
            (i / max(MOVING_LOAD_STEPS - 1, 1)) * d.span_m for i in range(MOVING_LOAD_STEPS)
        ]
        for idx, xc in enumerate(cart_centers):
            case_name = f"Cart_{idx}"
            st_loads, _ = _axle_tributary_loads(x_stations, xc)
            for st_idx, load_down_n in st_loads.items():
                if load_down_n <= 0.0:
                    continue
                model.add_node_load(f"BF_{st_idx}", "FY", -0.5 * load_down_n, case=case_name)
                model.add_node_load(f"BB_{st_idx}", "FY", -0.5 * load_down_n, case=case_name)
            model.add_load_combo(f"Live_{idx}", {case_name: 1.0})

        model.analyze_linear(check_stability=True, check_statics=False)

        node_names = list(d.nodes.keys())
        node_coords = [
            [
                round(d.nodes[n].x * 100, 3),
                round(d.nodes[n].y * 100, 3),
                round(d.nodes[n].z * 100, 3),
            ]
            for n in node_names
        ]
        node_idx_map = {n: i for i, n in enumerate(node_names)}
        support_flags = [d.nodes[n].support is not None for n in node_names]

        mid_x = d.span_m / 2.0
        bot_nodes = [
            nd for nd in d.nodes.values() if nd.name.startswith("BF_") or nd.name.startswith("BB_")
        ]
        min_dist = min(abs(nd.x - mid_x) for nd in bot_nodes)
        mid_node_indices = [
            node_idx_map[nd.name]
            for nd in bot_nodes
            if abs(abs(nd.x - mid_x) - min_dist) < 1e-6
        ]

        left_sup_names = [
            n for n, nd in d.nodes.items() if nd.support is not None and abs(nd.x) < 1e-6
        ]
        right_sup_names = [
            n
            for n, nd in d.nodes.items()
            if nd.support is not None and abs(nd.x - d.span_m) < 1e-6
        ]

        members_meta = []
        for m in d.members:
            L_m = d.member_length_m(m)
            members_meta.append(
                {
                    "name": m.name,
                    "i": node_idx_map[m.i_node],
                    "j": node_idx_map[m.j_node],
                    "role": m.role,
                    "bundle": m.bundle_count,
                    "length_cm": round(L_m * 100.0, 2),
                    "pcr_base_n": round(STRAW.euler_buckling_n(L_m, m.bundle_count), 4),
                }
            )

        def _read_combo(cname: str):
            disp_cm = [
                [
                    round(float(model.nodes[n].DX[cname]) * 100.0, 6),
                    round(float(model.nodes[n].DY[cname]) * 100.0, 6),
                    round(float(model.nodes[n].DZ[cname]) * 100.0, 6),
                ]
                for n in node_names
            ]
            ax = []
            for m in d.members:
                mem = model.members[m.name]
                L_m = d.member_length_m(m)
                vals = [float(mem.axial(frac * L_m, cname)) for frac in (0.0, 0.5, 1.0)]
                ax.append(round(max(vals, key=abs), 4))
            rl = round(sum(float(model.nodes[n].RxnFY[cname]) for n in left_sup_names), 4)
            rr = round(sum(float(model.nodes[n].RxnFY[cname]) for n in right_sup_names), 4)
            return disp_cm, ax, rl, rr

        dead_disp, dead_ax, dead_rl, dead_rr = _read_combo("DeadOnly")
        live_steps = []
        for idx, xc in enumerate(cart_centers):
            ld, la, lrl, lrr = _read_combo(f"Live_{idx}")
            live_steps.append(
                {
                    "xc_cm": round(xc * 100.0, 2),
                    "disp_cm": ld,
                    "ax_n": la,
                    "rl_n": lrl,
                    "rr_n": lrr,
                }
            )

        mg = d.mass_breakdown_g()
        rank_num, rank_score = rank_by_key[d.key]
        designs_payload.append(
            {
                "key": d.key,
                "rank": rank_num,
                "score_10": round(rank_score, 2),
                "title": d.title,
                "short_name": d.short_name,
                "description": d.description,
                "span_cm": round(d.span_m * 100.0, 2),
                "width_cm": round(d.deck_width_m * 100.0, 2),
                "height_cm": round(d.max_height_m * 100.0, 2),
                "mass_g": round(mg["total_g"], 2),
                "node_count": int(mg["node_count"]),
                "member_count": int(mg["member_count"]),
                "nodes": node_coords,
                "supports": support_flags,
                "mid_node_indices": mid_node_indices,
                "members": members_meta,
                "dead": {
                    "disp_cm": dead_disp,
                    "ax_n": dead_ax,
                    "rl_n": dead_rl,
                    "rr_n": dead_rr,
                },
                "steps": live_steps,
            }
        )

    designs_payload.sort(key=lambda item: item["rank"])
    return designs_payload


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>ENGR002 Straw Bridge — Interactive 3D Moving-Load &amp; Collapse Simulator</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
  * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; }
  body { margin: 0; background: #0f172a; color: #e2e8f0; display: flex; flex-direction: column; height: 100vh; overflow: hidden; }
  header {
    background: #1e293b; border-bottom: 1px solid #334155; padding: 9px 18px;
    display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap;
  }
  header h1 { margin: 0; font-size: 16px; font-weight: 700; color: #f8fafc; }
  header .sub { font-size: 12px; color: #94a3b8; }
  .main { display: flex; flex: 1; min-height: 0; }
  .sidebar {
    width: 375px; min-width: 340px; background: #1e293b; border-right: 1px solid #334155;
    padding: 12px 14px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px;
  }
  .viewport { flex: 1; position: relative; background: #ffffff; }
  #plot3d { width: 100%; height: 100%; }
  .card { background: #0f172a; border: 1px solid #334155; border-radius: 10px; padding: 11px 12px; }
  .card h3 { margin: 0 0 7px 0; font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.06em; color: #94a3b8; }
  label { display: flex; justify-content: space-between; font-size: 12.5px; margin-bottom: 3px; color: #cbd5e1; }
  label span.val { font-weight: 700; color: #38bdf8; }
  select, input[type="range"] { width: 100%; margin-bottom: 7px; accent-color: #38bdf8; }
  select {
    background: #1e293b; color: #f8fafc; border: 1px solid #475569; border-radius: 6px; padding: 6px 8px; font-size: 12.5px;
  }
  .btn-row { display: flex; gap: 6px; flex-wrap: wrap; }
  button {
    flex: 1; min-width: 55px; padding: 6px 8px; border: 1px solid #475569; border-radius: 6px;
    background: #334155; color: #f8fafc; font-weight: 600; font-size: 11.5px; cursor: pointer;
  }
  button:hover { background: #475569; }
  button.primary { background: #0284c7; border-color: #0369a1; }
  button.primary:hover { background: #0369a1; }
  button.danger { background: #be123c; border-color: #9f1239; }
  button.danger:hover { background: #9f1239; }
  button.preset { padding: 4px 5px; font-size: 11px; background: #1e293b; }
  .hint { font-size: 11px; color: #94a3b8; line-height: 1.35; margin: 2px 0 6px 0; }
  .chk-row { display: flex; align-items: center; gap: 7px; font-size: 12px; color: #e2e8f0; margin-top: 4px; cursor: pointer; }
  .chk-row input { width: auto; margin: 0; accent-color: #f43f5e; }
  .status-banner {
    border-radius: 8px; padding: 9px 11px; font-weight: 700; text-align: center; font-size: 12.5px; line-height: 1.35;
  }
  .status-pass { background: #064e3b; color: #6ee7b7; border: 1px solid #10b981; }
  .status-warn { background: #78350f; color: #fcd34d; border: 1px solid #f59e0b; }
  .status-fail { background: #7f1d1d; color: #fecaca; border: 2px solid #f43f5e; }
  .metrics-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 7px; }
  .metric { background: #1e293b; border-radius: 6px; padding: 6px 8px; }
  .metric .k { font-size: 10.5px; color: #94a3b8; }
  .metric .v { font-size: 13.5px; font-weight: 700; color: #f8fafc; margin-top: 2px; }
  table { width: 100%; border-collapse: collapse; font-size: 11px; }
  th, td { padding: 4px 5px; border-bottom: 1px solid #1e293b; text-align: left; }
  th { color: #94a3b8; font-weight: 600; }
  .tag-c { color: #f87171; font-weight: 700; }
  .tag-t { color: #60a5fa; font-weight: 700; }
  .tag-fail { background: #be185d; color: #fdf2f8; padding: 1px 4px; border-radius: 4px; font-weight: 700; }
  .legend-bar { display: flex; align-items: center; gap: 6px; font-size: 11px; margin-top: 6px; }
  .grad { flex: 1; height: 8px; border-radius: 4px; background: linear-gradient(90deg, #1d4ed8, #94a3b8, #dc2626); }
</style>
</head>
<body>
<header>
  <div>
    <h1>ENGR002 Straw Bridge — Interactive 3D Moving-Load &amp; Collapse Simulator</h1>
    <div class="sub">Blue = Tension • Red = Compression • Purple/Kinked = Buckled / Broken (Real Collapse)</div>
  </div>
  <div id="designDesc" class="sub" style="max-width: 560px; text-align: right;"></div>
</header>

<div class="main">
  <aside class="sidebar">
    <div class="card">
      <h3>1. Bridge &amp; Straw Quality</h3>
      <label>Bridge Design</label>
      <select id="designSelect"></select>

      <label>Straw &amp; Joint Profile</label>
      <select id="strawSelect">
        <option value="standard">Standard PP Straw (6.0mm x 0.25mm, E=1.4 GPa, Joint 45N)</option>
        <option value="thin">Thin/Soft Straw &amp; Weak Glue (E_scale=0.45x, Joint 20N)</option>
        <option value="reinforced">Thick/Sleeved Straw &amp; Gusseted Joints (E_scale=1.6x, Joint 65N)</option>
      </select>
    </div>

    <div class="card">
      <h3>2. Moving Cart &amp; Collapse Controls</h3>
      <label>Cart Weight <span class="val" id="weightLabel">500 g (4.90 N)</span></label>
      <input type="range" id="weightSlider" min="100" max="8000" step="50" value="500" />
      <div style="display:grid; grid-template-columns: repeat(5, 1fr); gap:4px; margin-bottom: 9px;">
        <button class="preset" onclick="setWeight(500)">500 g</button>
        <button class="preset" onclick="setWeight(1000)">1.0 kg</button>
        <button class="preset" onclick="setWeight(2000)">2.0 kg</button>
        <button class="preset" onclick="setWeight(3500)">3.5 kg</button>
        <button class="preset" onclick="setWeight(7500)">7.5 kg</button>
      </div>

      <label>Cart Speed <span class="val" id="speedLabel">1.0x</span></label>
      <input type="range" id="speedSlider" min="0.2" max="4.0" step="0.1" value="1.0" />

      <label>Cart Position X <span class="val" id="posLabel">26.0 cm</span></label>
      <input type="range" id="posSlider" min="0" max="50" step="0.1" value="25" />

      <label>Elastic Bend Visual Scale <span class="val" id="exagLabel">1x (Real Life)</span></label>
      <div style="display:flex; gap:6px; align-items:center;">
        <input type="range" id="exagSlider" min="1" max="150" step="1" value="1" style="margin-bottom:0;" />
        <button class="preset" style="flex:0 0 auto; padding:4px 7px;" onclick="setExag(1)">1x Real</button>
        <button class="preset" style="flex:0 0 auto; padding:4px 7px;" onclick="setExag(40)">40x Zoom</button>
      </div>
      <div class="hint">Real elastic sag is ~0.2 mm (invisible at 1x). Use <b>40x Zoom</b> to inspect tiny elastic bend, or <b>1x Real</b> to see true scale vs. real collapse!</div>

      <label class="chk-row">
        <input type="checkbox" id="collapseToggle" checked />
        <span>Simulate physical snap &amp; hinge collapse on failure</span>
      </label>

      <div class="btn-row" style="margin-top:8px;">
        <button id="playBtn" class="primary" onclick="togglePlay()">Pause</button>
        <button id="repairBtn" class="danger" onclick="repairAndReset()">Repair / Reset</button>
        <button onclick="direction *= -1">Reverse Dir</button>
      </div>
    </div>

    <div id="statusBanner" class="status-banner status-pass">PASS — Safe Operating Margin</div>

    <div class="card">
      <h3>3. Live Structural Readout</h3>
      <div class="metrics-grid">
        <div class="metric"><div class="k">Bridge Mass</div><div class="v" id="mMass">-</div></div>
        <div class="metric"><div class="k">True Mid-Span Sag</div><div class="v" id="mSag">-</div></div>
        <div class="metric"><div class="k">Min Safety Factor</div><div class="v" id="mSF">-</div></div>
        <div class="metric"><div class="k">Reactions (L / R)</div><div class="v" id="mRxn">-</div></div>
      </div>
      <div class="legend-bar">
        <span style="color:#60a5fa;font-weight:700;">Tension</span>
        <div class="grad"></div>
        <span style="color:#f87171;font-weight:700;">Compression</span>
        <span style="color:#e879f9;font-weight:700;">| Broken/Kink</span>
      </div>
    </div>

    <div class="card">
      <h3>4. Most Stressed Members (Live)</h3>
      <table>
        <thead><tr><th>Member</th><th>Len</th><th>Force</th><th>Limit</th><th>SF</th></tr></thead>
        <tbody id="topMembersBody"></tbody>
      </table>
    </div>
  </aside>

  <main class="viewport">
    <div id="plot3d"></div>
  </main>
</div>

<script>
const DESIGNS = __DESIGNS_JSON__;
const WHEELBASE_CM = __WHEELBASE_CM__;

const STRAW_PROFILES = {
  standard:   { label: "Standard",   stiffScale: 1.00, pcrScale: 1.00, jointCapN: 45.0 },
  thin:       { label: "Thin/Weak",  stiffScale: 0.45, pcrScale: 0.45, jointCapN: 20.0 },
  reinforced: { label: "Reinforced", stiffScale: 1.60, pcrScale: 1.60, jointCapN: 65.0 }
};

const TENS_COLS = ["#1e3a8a", "#1d4ed8", "#2563eb", "#3b82f6", "#60a5fa", "#93c5fd"];
const NEUT_COL  = "#94a3b8";
const COMP_COLS = ["#fca5a5", "#f87171", "#ef4444", "#dc2626", "#b91c1c", "#7f1d1d"];
const FAIL_COL  = "#d946ef";

let currentIdx = 0; // Sorted by Decision Matrix rank (#1 K-Truss first)
let cartWeightG = 500;
let speedMult = 1.0;
let stepPos = 0.0;
let direction = 1;
let isPlaying = true;
let exag = 1;
let profileKey = "standard";
let collapseEnabled = true;
let collapseProgress = 0.0; // 0 = intact, animates -> 1.0 when snapped
let snappedState = null;    // remembers hinge point & failed member once broken
let plotInitialized = false;
let lastTime = performance.now();

const designSel = document.getElementById("designSelect");
DESIGNS.forEach((d, idx) => {
  const opt = document.createElement("option");
  opt.value = idx;
  opt.textContent = `#${d.rank} | ${d.short_name} — ${d.score_10.toFixed(2)}/10 (${d.mass_g.toFixed(1)} g)`;
  if (idx === currentIdx) opt.selected = true;
  designSel.appendChild(opt);
});

designSel.addEventListener("change", (e) => {
  currentIdx = parseInt(e.target.value, 10);
  snappedState = null;
  collapseProgress = 0.0;
  plotInitialized = false;
  renderFrame();
});
document.getElementById("strawSelect").addEventListener("change", (e) => {
  profileKey = e.target.value;
  snappedState = null;
  collapseProgress = 0.0;
  renderFrame();
});
document.getElementById("weightSlider").addEventListener("input", (e) => {
  cartWeightG = parseFloat(e.target.value);
  if (snappedState && cartWeightG < snappedState.triggerWeightG) {
    snappedState = null;
    collapseProgress = 0.0;
  }
  renderFrame();
});
document.getElementById("speedSlider").addEventListener("input", (e) => {
  speedMult = parseFloat(e.target.value);
  document.getElementById("speedLabel").textContent = speedMult.toFixed(1) + "x";
});
document.getElementById("posSlider").addEventListener("input", (e) => {
  isPlaying = false;
  document.getElementById("playBtn").textContent = "Play";
  stepPos = parseFloat(e.target.value);
  if (!collapseEnabled) { snappedState = null; collapseProgress = 0.0; }
  renderFrame();
});
document.getElementById("exagSlider").addEventListener("input", (e) => setExag(parseFloat(e.target.value)));
document.getElementById("collapseToggle").addEventListener("change", (e) => {
  collapseEnabled = e.target.checked;
  if (!collapseEnabled) {
    snappedState = null;
    collapseProgress = 0.0;
  }
  renderFrame();
});

function setExag(val) {
  exag = val;
  document.getElementById("exagSlider").value = val;
  document.getElementById("exagLabel").textContent = val === 1 ? "1x (Real Life)" : val.toFixed(0) + "x Zoom";
  renderFrame();
}
function setWeight(g) {
  cartWeightG = g;
  document.getElementById("weightSlider").value = g;
  if (snappedState && cartWeightG < snappedState.triggerWeightG) {
    snappedState = null;
    collapseProgress = 0.0;
  }
  renderFrame();
}
function togglePlay() {
  if (snappedState && collapseEnabled) {
    repairAndReset();
    return;
  }
  isPlaying = !isPlaying;
  document.getElementById("playBtn").textContent = isPlaying ? "Pause" : "Play";
}
function repairAndReset() {
  snappedState = null;
  collapseProgress = 0.0;
  stepPos = 0;
  direction = 1;
  isPlaying = true;
  document.getElementById("playBtn").textContent = "Pause";
  renderFrame();
}

function interpStep(d, posFloat) {
  const n = d.steps.length;
  const clamped = Math.max(0, Math.min(n - 1, posFloat));
  const i0 = Math.floor(clamped);
  const i1 = Math.min(n - 1, i0 + 1);
  const t = clamped - i0;
  const s0 = d.steps[i0], s1 = d.steps[i1];
  const xc = s0.xc_cm + t * (s1.xc_cm - s0.xc_cm);
  const rl = s0.rl_n + t * (s1.rl_n - s0.rl_n);
  const rr = s0.rr_n + t * (s1.rr_n - s0.rr_n);

  const disp = s0.disp_cm.map((v0, k) => [
    v0[0] + t * (s1.disp_cm[k][0] - v0[0]),
    v0[1] + t * (s1.disp_cm[k][1] - v0[1]),
    v0[2] + t * (s1.disp_cm[k][2] - v0[2]),
  ]);
  const ax = s0.ax_n.map((a0, k) => a0 + t * (s1.ax_n[k] - a0));
  return { xc, rl, rr, disp, ax };
}

function buildTraces(d, state) {
  const prof = STRAW_PROFILES[profileKey];
  const weightScale = cartWeightG / 500.0;
  const invStiff = 1.0 / prof.stiffScale;

  // Evaluate member forces and buckling / joint checks
  const mStats = [];
  let minSF = Infinity;
  let worstStat = null;
  let failedCount = 0;
  let maxAbsForce = 1e-3;
  d.members.forEach((m, k) => {
    const f = d.dead.ax_n[k] + weightScale * state.ax[k];
    maxAbsForce = Math.max(maxAbsForce, Math.abs(f));
    const pcr = m.pcr_base_n * prof.pcrScale;
    const jcap = prof.jointCapN * m.bundle;
    const limit = f >= 0 ? pcr : jcap;
    const sf = Math.abs(f) > 1e-6 ? limit / Math.abs(f) : 999.0;
    const failed = sf < 1.0;
    if (failed) failedCount++;
    if (sf < minSF) {
      minSF = sf;
      worstStat = { m, f, limit, sf, k };
    }
    mStats.push({ m, f, limit, sf, failed });
  });

  // Trigger permanent break / hinge collapse on first failure when collapseEnabled
  if (collapseEnabled && failedCount > 0 && !snappedState && worstStat) {
    const ni = d.nodes[worstStat.m.i], nj = d.nodes[worstStat.m.j];
    const xHinge = Math.max(6.0, Math.min(d.span_cm - 6.0, 0.5 * (ni[0] + nj[0])));
    snappedState = {
      xHinge,
      triggerX: state.xc,
      triggerWeightG: cartWeightG,
      govMember: worstStat.m.name,
      govMode: worstStat.f >= 0 ? "Compression Buckling (Kink)" : "Tension / Joint Snap",
      govForce: worstStat.f,
      govLimit: worstStat.limit,
    };
    isPlaying = false;
    document.getElementById("playBtn").textContent = "Repair & Play";
  }

  const activeSnap = collapseEnabled && (failedCount > 0 || snappedState !== null);
  const hingeX = snappedState ? snappedState.xHinge : (
    worstStat ? Math.max(6.0, Math.min(d.span_cm - 6.0, 0.5 * (d.nodes[worstStat.m.i][0] + d.nodes[worstStat.m.j][0]))) : d.span_cm * 0.5
  );
  const dropDepthCm = activeSnap ? (collapseProgress > 0 ? collapseProgress : 1.0) * 11.5 : 0.0;
  const thetaL = dropDepthCm / hingeX;
  const thetaR = dropDepthCm / (d.span_cm - hingeX);

  function applyHingeCollapse(x, zWidth, yElev) {
    if (!activeSnap || dropDepthCm <= 0) return [x, zWidth, yElev];
    if (x <= hingeX) {
      // Rigid rotation clockwise around left support (0, 0)
      const dx = x, dy = yElev;
      const c = Math.cos(-thetaL), s = Math.sin(-thetaL);
      return [dx * c - dy * s, zWidth, dx * s + dy * c];
    } else {
      // Rigid rotation counter-clockwise around right support (L, 0)
      const dx = x - d.span_cm, dy = yElev;
      const c = Math.cos(thetaR), s = Math.sin(thetaR);
      return [d.span_cm + dx * c - dy * s, zWidth, dx * s + dy * c];
    }
  }

  // Deformed node coordinates (cm): Plotly X=span, Y=width(Z), Z=height(Y)
  const defNodes = d.nodes.map((c, idx) => {
    const ux = (d.dead.disp_cm[idx][0] + weightScale * state.disp[idx][0]) * invStiff;
    const uy = (d.dead.disp_cm[idx][1] + weightScale * state.disp[idx][1]) * invStiff;
    const uz = (d.dead.disp_cm[idx][2] + weightScale * state.disp[idx][2]) * invStiff;
    const xDef = c[0] + exag * ux;
    const zDef = c[2] + exag * uz;
    const yDef = c[1] + exag * uy;
    return applyHingeCollapse(xDef, zDef, yDef);
  });

  // True physical mid-span sag (mm)
  let midSagMm = 0;
  d.mid_node_indices.forEach((ni) => {
    const uyCm = (d.dead.disp_cm[ni][1] + weightScale * state.disp[ni][1]) * invStiff;
    midSagMm = Math.max(midSagMm, Math.abs(uyCm) * 10.0);
  });

  // Bucket intact members + render buckled/broken members with physical kink or split gap!
  const bucketCols = [...TENS_COLS, NEUT_COL, ...COMP_COLS];
  const bucketWidths = [7, 6, 5.2, 4.4, 3.6, 3.0, 2.5, 3.0, 3.6, 4.4, 5.2, 6, 7];
  const buckets = bucketCols.map(() => ({ x: [], y: [], z: [] }));
  const brokenBucket = { x: [], y: [], z: [] };

  const normRef = Math.max(maxAbsForce, 2.0);
  mStats.forEach((st) => {
    const p1 = defNodes[st.m.i], p2 = defNodes[st.m.j];
    if (st.failed) {
      if (st.f >= 0) {
        // Compression buckle: straw physically folds/kinks sharply outward at midpoint!
        const mx = 0.5 * (p1[0] + p2[0]);
        const my = 0.5 * (p1[1] + p2[1]);
        const mz = 0.5 * (p1[2] + p2[2]);
        const kinkSign = my >= 0 ? 1.0 : -1.0;
        const kinkOut = 2.6 * (activeSnap ? Math.max(0.35, collapseProgress) : 1.0);
        const kx = mx;
        const ky = my + kinkSign * kinkOut;
        const kz = mz - 0.9 * (activeSnap ? Math.max(0.35, collapseProgress) : 1.0);
        brokenBucket.x.push(p1[0], kx, p2[0], null);
        brokenBucket.y.push(p1[1], ky, p2[1], null);
        brokenBucket.z.push(p1[2], kz, p2[2], null);
      } else {
        // Tension / joint snap: visible break gap in the middle of the straw!
        const g1x = p1[0] + 0.40 * (p2[0] - p1[0]), g1y = p1[1] + 0.40 * (p2[1] - p1[1]), g1z = p1[2] + 0.40 * (p2[2] - p1[2]);
        const g2x = p1[0] + 0.60 * (p2[0] - p1[0]), g2y = p1[1] + 0.60 * (p2[1] - p1[1]), g2z = p1[2] + 0.60 * (p2[2] - p1[2]);
        brokenBucket.x.push(p1[0], g1x, null, g2x, p2[0], null);
        brokenBucket.y.push(p1[1], g1y, null, g2y, p2[1], null);
        brokenBucket.z.push(p1[2], g1z, null, g2z, p2[2], null);
      }
      return;
    }

    let bIdx;
    if (Math.abs(st.f) < 0.08 * normRef) {
      bIdx = 6;
    } else if (st.f < 0) {
      const ratio = Math.min(1.0, Math.abs(st.f) / normRef);
      bIdx = Math.max(0, 5 - Math.floor(ratio * 5.99));
    } else {
      const ratio = Math.min(1.0, st.f / normRef);
      bIdx = 7 + Math.min(5, Math.floor(ratio * 5.99));
    }
    buckets[bIdx].x.push(p1[0], p2[0], null);
    buckets[bIdx].y.push(p1[1], p2[1], null);
    buckets[bIdx].z.push(p1[2], p2[2], null);
  });

  const traces = [];
  // Trace 0: Undeformed ghost wireframe
  const gx = [], gy = [], gz = [];
  d.members.forEach((m) => {
    const a = d.nodes[m.i], b = d.nodes[m.j];
    gx.push(a[0], b[0], null);
    gy.push(a[2], b[2], null);
    gz.push(a[1], b[1], null);
  });
  traces.push({
    type: "scatter3d", mode: "lines", x: gx, y: gy, z: gz,
    line: { color: "rgba(148,163,184,0.35)", width: 1.5, dash: "dot" },
    hoverinfo: "skip", name: "Undeformed"
  });

  // Traces 1..13: Intact colored members
  buckets.forEach((b, idx) => {
    traces.push({
      type: "scatter3d", mode: "lines", x: b.x, y: b.y, z: b.z,
      line: { color: bucketCols[idx], width: bucketWidths[idx] },
      hoverinfo: "skip", showlegend: false
    });
  });

  // Trace 14: Buckled / Snapped broken members (kinked / split magenta)
  traces.push({
    type: "scatter3d", mode: "lines", x: brokenBucket.x, y: brokenBucket.y, z: brokenBucket.z,
    line: { color: FAIL_COL, width: 9 },
    hoverinfo: "skip", showlegend: false
  });

  // Trace 15: Nodes & Support pins
  traces.push({
    type: "scatter3d", mode: "markers",
    x: defNodes.map(p => p[0]), y: defNodes.map(p => p[1]), z: defNodes.map(p => p[2]),
    marker: { size: d.supports.map(s => s ? 6.5 : 3.2), color: d.supports.map(s => s ? "#16a34a" : "#1e293b") },
    hoverinfo: "skip", showlegend: false
  });

  // Trace 16: 3D Rolling Cart Box riding & tilting on the deformed/collapsed deck!
  const hw = WHEELBASE_CM / 2.0;
  const cw = Math.min(d.width_cm * 0.55, 6.0) / 2.0;
  const botPts = [];
  d.nodes.forEach((c, idx) => {
    if (Math.abs(c[1]) < 1e-4) botPts.push({ x: defNodes[idx][0], z: defNodes[idx][2] });
  });
  botPts.sort((a, b) => a.x - b.x);
  function deckYAt(xq) {
    for (let i = 0; i < botPts.length - 1; i++) {
      if (xq >= botPts[i].x - 0.5 && xq <= botPts[i + 1].x + 0.5) {
        const spanSeg = botPts[i + 1].x - botPts[i].x;
        const frac = spanSeg > 1e-4 ? Math.max(0, Math.min(1, (xq - botPts[i].x) / spanSeg)) : 0.0;
        return botPts[i].z + frac * (botPts[i + 1].z - botPts[i].z);
      }
    }
    return 0.0;
  }
  const cx0 = state.xc - hw * 1.15, cx1 = state.xc + hw * 1.15;
  const zBack = deckYAt(cx0) + 0.35;
  const zFront = deckYAt(cx1) + 0.35;
  const cartH = 3.2 + Math.min(cartWeightG / 1500.0, 2.5);
  const cartEdges = [
    [cx0,-cw,zBack], [cx1,-cw,zFront], [cx1,cw,zFront], [cx0,cw,zBack], [cx0,-cw,zBack],
    [cx0,-cw,zBack+cartH], [cx1,-cw,zFront+cartH], [cx1,cw,zFront+cartH], [cx0,cw,zBack+cartH], [cx0,-cw,zBack+cartH]
  ];
  const rx = [], ry = [], rz = [];
  for (let i = 0; i < 4; i++) {
    rx.push(cartEdges[i][0], cartEdges[i+1][0], null, cartEdges[i+5][0], cartEdges[i+6][0], null, cartEdges[i][0], cartEdges[i+5][0], null);
    ry.push(cartEdges[i][1], cartEdges[i+1][1], null, cartEdges[i+5][1], cartEdges[i+6][1], null, cartEdges[i][1], cartEdges[i+5][1], null);
    rz.push(cartEdges[i][2], cartEdges[i+1][2], null, cartEdges[i+5][2], cartEdges[i+6][2], null, cartEdges[i][2], cartEdges[i+5][2], null);
  }
  traces.push({
    type: "scatter3d", mode: "lines", x: rx, y: ry, z: rz,
    line: { color: activeSnap ? "#991b1b" : "#0f172a", width: 6.5 },
    hoverinfo: "skip", name: "Moving Cart"
  });

  return { traces, midSagMm, minSF, failedCount, mStats, weightScale, activeSnap, dropDepthCm, hingeX };
}

function updateHUD(d, state, res) {
  document.getElementById("designDesc").textContent = d.description;
  const loadN = (cartWeightG / 1000.0) * 9.80665;
  document.getElementById("weightLabel").textContent = `${cartWeightG.toFixed(0)} g (${loadN.toFixed(2)} N)`;
  document.getElementById("posLabel").textContent = `${state.xc.toFixed(1)} cm / ${d.span_cm.toFixed(0)} cm`;
  document.getElementById("posSlider").value = stepPos;

  const rlTot = d.dead.rl_n + res.weightScale * state.rl;
  const rrTot = d.dead.rr_n + res.weightScale * state.rr;
  document.getElementById("mMass").textContent = `${d.mass_g.toFixed(1)} g`;
  document.getElementById("mSag").textContent = res.activeSnap
    ? `COLLAPSED (-${res.dropDepthCm.toFixed(1)} cm)`
    : `${res.midSagMm.toFixed(3)} mm`;
  document.getElementById("mSF").textContent = res.minSF > 100 ? ">100x" : `${res.minSF.toFixed(2)}x`;
  document.getElementById("mRxn").textContent = `${rlTot.toFixed(2)} / ${rrTot.toFixed(2)} N`;

  const banner = document.getElementById("statusBanner");
  if (snappedState && collapseEnabled) {
    banner.className = "status-banner status-fail";
    banner.innerHTML =
      `BRIDGE SNAPPED at X = ${snappedState.triggerX.toFixed(1)} cm!<br>` +
      `<span style="font-size:11px;font-weight:500;">${snappedState.govMember}: ${snappedState.govMode} ` +
      `(${Math.abs(snappedState.govForce).toFixed(1)} N &ge; ${snappedState.govLimit.toFixed(1)} N limit)</span>`;
  } else if (res.failedCount > 0) {
    banner.className = "status-banner status-fail";
    banner.textContent = `COLLAPSE PREDICTED — ${res.failedCount} member(s) buckled / broken!`;
  } else if (res.minSF < 2.0) {
    banner.className = "status-banner status-warn";
    banner.textContent = `LOW SAFETY MARGIN — Min SF = ${res.minSF.toFixed(2)}x (Near buckling limit)`;
  } else {
    banner.className = "status-banner status-pass";
    banner.textContent = `PASS — Min SF = ${res.minSF.toFixed(2)}x (Eff: ${(cartWeightG / d.mass_g).toFixed(1)}x wt)`;
  }

  const sorted = [...res.mStats].sort((a, b) => a.sf - b.sf).slice(0, 6);
  const tbody = document.getElementById("topMembersBody");
  tbody.innerHTML = sorted.map((st) => {
    const dir = st.f >= 0 ? `<span class="tag-c">${st.f.toFixed(2)}N C</span>` : `<span class="tag-t">${Math.abs(st.f).toFixed(2)}N T</span>`;
    const sfHtml = st.failed ? `<span class="tag-fail">BROKE (${st.sf.toFixed(2)}x)</span>` : `${st.sf.toFixed(2)}x`;
    return `<tr><td>${st.m.name}</td><td>${st.m.length_cm}cm</td><td>${dir}</td><td>${st.limit.toFixed(1)}N</td><td>${sfHtml}</td></tr>`;
  }).join("");
}

function renderFrame() {
  const d = DESIGNS[currentIdx];
  const state = interpStep(d, stepPos);
  const res = buildTraces(d, state);
  updateHUD(d, state, res);

  const layout = {
    margin: { l: 0, r: 0, t: 10, b: 0 },
    showlegend: false,
    scene: {
      xaxis: { title: "Span X (cm)", range: [-4, d.span_cm + 4] },
      yaxis: { title: "Width Z (cm)", range: [-10, 10] },
      zaxis: { title: "Height Y (cm)", range: [-13, Math.max(24, d.height_cm + 4)] },
      aspectmode: "data",
      camera: { eye: { x: 1.90, y: -2.15, z: 0.90 }, center: { x: 0.02, y: 0.0, z: -0.05 } }
    },
    uirevision: d.key
  };

  if (!plotInitialized) {
    Plotly.newPlot("plot3d", res.traces, layout, { responsive: true });
    plotInitialized = true;
  } else {
    Plotly.react("plot3d", res.traces, layout);
  }
}

function tick(now) {
  const dt = Math.min(0.1, (now - lastTime) / 1000.0);
  lastTime = now;
  let dirty = false;

  if (snappedState && collapseEnabled && collapseProgress < 1.0) {
    collapseProgress = Math.min(1.0, collapseProgress + dt * 2.4);
    dirty = true;
  }
  if (isPlaying) {
    const maxStep = DESIGNS[currentIdx].steps.length - 1;
    stepPos += direction * dt * 10.0 * speedMult;
    if (stepPos >= maxStep) { stepPos = maxStep; direction = -1; }
    else if (stepPos <= 0) { stepPos = 0; direction = 1; }
    dirty = true;
  }
  if (dirty) renderFrame();
  requestAnimationFrame(tick);
}

renderFrame();
requestAnimationFrame(tick);
</script>
</body>
</html>
"""


def main() -> None:
    root = Path(__file__).resolve().parent
    payload = _extract_linear_superposition_data()
    html = (
        HTML_TEMPLATE.replace("__DESIGNS_JSON__", json.dumps(payload))
        .replace("__WHEELBASE_CM__", str(round(CART_WHEELBASE_M * 100.0, 2)))
    )
    out_path = root / "interactive" / "bridge_simulator_3d.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    print(f"Generated interactive 3D simulator: {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
