"""Generate interactive 3D Step-by-Step Build & Joint Guide HTML (Plotly Mesh3d cylinders)
plus a printable 3-step chart of all 5 joint types and a written build manual.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle

from designs import build_k_truss


def _extract_k_truss_assembly_steps() -> dict:
    """Group all 94 K-Truss members + bearing shoes + deck into 8 clean assembly steps."""
    d = build_k_truss()
    nodes = {
        name: [round(nd.x * 100, 3), round(nd.y * 100, 3), round(nd.z * 100, 3)]
        for name, nd in d.nodes.items()
    }
    # Add 3 cm bearing shoe extension endpoints (-3.0 and +55.0 cm) for real visual length
    for side, z in [("F", -5.0), ("B", 5.0)]:
        nodes[f"SHOE_L_{side}"] = [-3.0, 0.0, z]
        nodes[f"SHOE_R_{side}"] = [55.0, 0.0, z]

    # Classify members into assembly steps 1..7 (Step 8 adds test supports)
    segments = []
    # Continuous bottom & top chords + bearing extensions -> Step 1
    for side, bp, tp in [("F", "BF", "TF"), ("B", "BB", "TB")]:
        segments.append({"p1": nodes[f"SHOE_L_{side}"], "p2": nodes[f"{bp}_0"], "step": 1, "kind": "chord", "r": 0.375, "label": "Bearing Shoe Ext (3 cm)"})
        segments.append({"p1": nodes[f"{bp}_6"], "p2": nodes[f"SHOE_R_{side}"], "step": 1, "kind": "chord", "r": 0.375, "label": "Bearing Shoe Ext (3 cm)"})

    for m in d.members:
        p1, p2 = nodes[m.i_node], nodes[m.j_node]
        if m.role in ("bottom_chord", "top_chord"):
            step, kind = 1, "chord"
        elif m.role == "vertical" or m.name.startswith("EP_L1") or m.name.startswith("EP_L2") or m.name.startswith("EP_R1") or m.name.startswith("EP_R2"):
            step, kind = 2, "post"
        elif m.role == "diagonal":
            step, kind = 3, "k_diag"
        elif m.role == "bracing" and (m.name.startswith("EP_LB") or m.name.startswith("EP_RB")):
            step, kind = 4, "sub_brace"
        elif m.role == "cross_beam" or (m.role == "bracing" and m.name.startswith("BLAT")):
            step, kind = 5, "deck_frame"
        else:  # top_strut or TLAT
            step, kind = 6, "top_frame"

        segments.append({
            "p1": p1,
            "p2": p2,
            "step": step,
            "kind": kind,
            "r": 0.375,
            "label": f"{m.name} ({m.role})",
        })

    # Add collar coordinates for step 2 & step 3 visual rendering
    collars = []
    dx = 52.0 / 6.0
    for z in (-5.0, 5.0):
        for i in range(7):
            collars.append({"p": [i * dx, 0.0, z], "dir": [1.0, 0.0, 0.0], "step": 2})
        for i in range(1, 6):
            collars.append({"p": [i * dx, 15.0, z], "dir": [1.0, 0.0, 0.0], "step": 2})
            collars.append({"p": [i * dx, 7.5, z], "dir": [0.0, 1.0, 0.0], "step": 3})

    # Add 15 cm Easy-Build Support Piers (Left & Right, 51.0 cm clear span, MAX 2 STRAWS/JOINT + 4-Corner L-Cradle!)
    def _build_pier(mirror_x: bool = False) -> list[dict]:
        mx = (lambda x: 52.0 - x) if mirror_x else (lambda x: x)
        # Coordinates [X_span, Y_vert, Z_width]; table = -15.375 (straw bottom), top rail center = -0.75
        # Inner vertical pole at x = +0.1 (right pier at x = +51.9 -> 51.05 cm face-to-face clear span!)
        pier_segs = []
        def add_p(a, b, step, kind):
            pier_segs.append({"p1": a, "p2": b, "step": step, "kind": kind, "r": 0.375})

        # Step 1: Two identical flat A-Frames (z = -5.5 Front & +5.5 Back)
        # Every joint has max 2 straws: diagonal offsets to x=-6.9 on foot & y=-2.75 on vertical leg!
        for z in (-5.5, 5.5):
            add_p([mx(-4.9), -0.75, z], [mx(0.1), -0.75, z], 1, "frame_cap")      # 5.0 cm top cradle cap
            add_p([mx(-11.9), -15.0, z], [mx(0.1), -15.0, z], 1, "frame_foot")    # 12.0 cm anti-tip bottom foot
            add_p([mx(0.1), -15.0, z], [mx(0.1), -0.75, z], 1, "pole")            # 14.3 cm vertical pole
            add_p([mx(-11.9), -15.0, z], [mx(-4.9), -0.75, z], 1, "pole")         # 15.9 cm sloped outer pole
            add_p([mx(-6.9), -15.0, z], [mx(0.1), -2.75, z], 1, "frame_diag")     # 14.1 cm offset diag

        # Step 2: Stand frames 11 cm apart with 2x 15.0 cm wide feet ON TOP of frame feet + 2x 10.2 cm flush top rails
        for xf in (-10.5, -1.5):
            add_p([mx(xf), -14.25, -7.5], [mx(xf), -14.25, 7.5], 2, "wide_foot")  # 15.0 cm anti-tip bars (underside stays flat!)
        for xt in (-3.6, -0.8):
            add_p([mx(xt), -0.75, -5.12], [mx(xt), -0.75, 5.12], 2, "saddle")     # 10.2 cm flush inner bearing rails

        # Step 3: 1x offset cross-width sway diagonal (13.9 cm) + Horizontal L-Corner Cradle Borders (zero bridge glue!)
        add_p([mx(0.1), -13.0, -5.5], [mx(0.1), -4.5, 5.5], 3, "sway_diag")       # 13.9 cm sway brace (max 2/joint)
        add_p([mx(-4.9), -0.05, -5.90], [mx(0.1), -0.05, -5.90], 3, "guide")      # 5.0 cm front side border
        add_p([mx(-4.9), -0.05, 5.90], [mx(0.1), -0.05, 5.90], 3, "guide")        # 5.0 cm back side border
        add_p([mx(-4.35), -0.05, -5.52], [mx(-4.35), -0.05, -3.95], 3, "corner_stop") # 1.6 cm horizontal front L-stop
        add_p([mx(-4.35), -0.05, 3.95], [mx(-4.35), -0.05, 5.52], 3, "corner_stop")   # 1.6 cm horizontal back L-stop (7.9 cm gate open!)
        return pier_segs

    return {
        "segments": segments,
        "collars": collars,
        "piers_left": _build_pier(mirror_x=False),
        "piers_right": _build_pier(mirror_x=True),
    }


HTML_3D_GUIDE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>K-Truss Full 3D Working Build &amp; Joint Guide — ENGR002</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
  * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; }
  body { margin: 0; background: #0f172a; color: #e2e8f0; display: flex; flex-direction: column; height: 100vh; overflow: hidden; }
  header {
    background: #1e293b; border-bottom: 1px solid #334155; padding: 9px 18px;
    display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
  }
  header h1 { margin: 0; font-size: 16px; font-weight: 700; color: #f8fafc; }
  header .sub { font-size: 12px; color: #94a3b8; }
  .nav-pills { display: flex; gap: 8px; align-items: center; }
  .pill {
    padding: 6px 12px; border-radius: 7px; font-size: 12px; font-weight: 700; cursor: pointer;
    border: 1px solid #475569; background: #334155; color: #f8fafc; text-decoration: none;
  }
  .pill.active { background: #0284c7; border-color: #38bdf8; }
  .pill:hover { background: #475569; }
  .main { display: flex; flex: 1; min-height: 0; }
  .sidebar {
    width: 400px; min-width: 340px; background: #1e293b; border-right: 1px solid #334155;
    padding: 14px; overflow-y: auto; display: flex; flex-direction: column; gap: 11px;
  }
  .viewport { flex: 1; position: relative; background: #ffffff; }
  #view3d { width: 100%; height: 100%; }
  .card { background: #0f172a; border: 1px solid #334155; border-radius: 10px; padding: 12px; }
  .card h3 { margin: 0 0 8px 0; font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.06em; color: #94a3b8; }
  .step-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 5px; margin-bottom: 8px; }
  .step-btn {
    padding: 6px 4px; border-radius: 6px; border: 1px solid #475569; background: #1e293b;
    color: #cbd5e1; font-size: 11.5px; font-weight: 700; cursor: pointer;
  }
  .step-btn.active { background: #0284c7; color: #ffffff; border-color: #38bdf8; }
  .joint-step-row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; margin: 8px 0; }
  .btn-nav { display: flex; gap: 8px; margin-top: 6px; }
  .btn-nav button {
    flex: 1; padding: 7px; border-radius: 6px; border: 1px solid #475569; background: #334155;
    color: #fff; font-weight: 700; font-size: 12px; cursor: pointer;
  }
  .btn-nav button.primary { background: #0284c7; border-color: #0369a1; }
  select {
    width: 100%; background: #1e293b; color: #f8fafc; border: 1px solid #475569;
    border-radius: 6px; padding: 7px 8px; font-size: 12.5px; margin-bottom: 6px;
  }
  .instr-title { font-size: 14.5px; font-weight: 700; color: #38bdf8; margin-bottom: 6px; }
  .instr-body { font-size: 12.5px; line-height: 1.48; color: #e2e8f0; }
  .instr-body ul { margin: 6px 0 0 16px; padding: 0; }
  .instr-body li { margin-bottom: 5px; }
  .badge {
    display: inline-block; padding: 2px 7px; border-radius: 4px; font-size: 11px; font-weight: 700;
    margin-right: 4px; margin-bottom: 4px;
  }
  .b-blue { background: #1e3a8a; color: #bfdbfe; }
  .b-green { background: #14532d; color: #bbf7d0; }
  .b-amber { background: #78350f; color: #fde68a; }
  .b-red { background: #7f1d1d; color: #fecaca; }
  .legend-row { display: flex; flex-wrap: wrap; gap: 8px; font-size: 11px; margin-top: 6px; color: #cbd5e1; }
  .dot { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 4px; vertical-align: middle; }
</style>
</head>
<body>
<header>
  <div>
    <h1>Design #1 K-Truss — 3D Step-by-Step Build &amp; Joint Workbench</h1>
    <div class="sub">Real 3D straw cylinders (7.5 mm OD) • Rotate/zoom bridge steps, joint close-ups, and 15 cm Easy-Build Support Piers</div>
  </div>
  <div class="nav-pills">
    <button id="modeBridgeBtn" class="pill active" onclick="setMode('bridge')">1. Full 3D Bridge Steps (1–8)</button>
    <button id="modeJointBtn" class="pill" onclick="setMode('joint')">2. 3D Joint Close-Ups (All 5 Types)</button>
    <button id="modePierBtn" class="pill" onclick="setMode('pier')">3. 15 cm Easy Poles (Max 2/Joint)</button>
    <a class="pill" href="bridge_simulator_3d.html">Open 3D Load Simulator</a>
  </div>
</header>

<div class="main">
  <aside class="sidebar">
    <!-- MODE 1: FULL BRIDGE 8-STEP CONTROLS -->
    <div id="bridgeControls" class="card">
      <h3>Full K-Truss Assembly Step (1 to 8)</h3>
      <div class="step-grid" id="bridgeStepGrid"></div>
      <div class="btn-nav">
        <button onclick="prevBridgeStep()">&larr; Prev Step</button>
        <button class="primary" onclick="nextBridgeStep()">Next Step &rarr;</button>
      </div>
    </div>

    <!-- MODE 2: ZOOMED-IN JOINT TYPE + STEP 1/2/3 CONTROLS -->
    <div id="jointControls" class="card" style="display:none;">
      <h3>Select Joint Type (Covers All 38 Nodes)</h3>
      <select id="jointTypeSelect"></select>
      <h3 style="margin-top:6px;">How to Build This Joint</h3>
      <div class="joint-step-row" id="jointStepRow"></div>
      <div class="btn-nav">
        <button onclick="prevJointStep()">&larr; Prev</button>
        <button class="primary" onclick="nextJointStep()">Next &rarr;</button>
      </div>
    </div>

    <!-- MODE 3: 15 CM EASY-BUILD SUPPORT PIERS (4-STEP BUILD + CORNER CLOSE-UP) -->
    <div id="pierControls" class="card" style="display:none;">
      <h3>15 cm Easy Poles (L-Corner Anti-Slip Cradle, ~8–9 Straws/Pier)</h3>
      <div class="step-grid" id="pierStepGrid"></div>
      <div class="btn-nav">
        <button onclick="prevPierStep()">&larr; Prev</button>
        <button class="primary" onclick="nextPierStep()">Next &rarr;</button>
      </div>
    </div>

    <!-- LIVE INSTRUCTION CARD -->
    <div class="card">
      <div id="instrBadges"></div>
      <div id="instrTitle" class="instr-title"></div>
      <div id="instrBody" class="instr-body"></div>
      <div class="legend-row" id="legendBox"></div>
    </div>

    <!-- UNIVERSAL JOINT RULES REMINDER -->
    <div class="card">
      <h3>Golden Straw-Gluing Rules (ENGR002 Compliant)</h3>
      <div class="instr-body" style="font-size:11.8px;">
        <ul>
          <li><b>Materials ONLY:</b> Straight PP straws + glue (Alteco / low-temp hot glue) + cardboard <i>for deck surface only</i>.</li>
          <li><b>Cut off flex elbows:</b> Never put corrugated bend zones in any bridge straw.</li>
          <li><b>Soldering iron option:</b> Max <code>175–185°C</code> cushioned with parchment paper on overlapping collars only—never burn bare straw holes.</li>
          <li><b>Flat wax-paper jig:</b> Build Side #1 &amp; Side #2 flat over <code>K_Truss_1to1_Printable_Template.pdf</code> before standing them upright.</li>
        </ul>
      </div>
    </div>
  </aside>

  <main class="viewport">
    <div id="view3d"></div>
  </main>
</div>

<script>
const K_DATA = __K_TRUSS_JSON__;

let currentMode = "bridge"; // "bridge" | "joint" | "pier"
let bridgeStep = 1;         // 1..8
let jointTypeIdx = 0;       // 0..4
let jointStep = 1;          // 1..3
let pierStep = 1;           // 1..4

const BRIDGE_STEPS = [
  {
    step: 1,
    short: "1. Chords",
    badges: [["b-blue", "FLAT ON 1:1 JIG"], ["b-amber", "Joint Type 1 (Splice)"]],
    title: "Step 1: Splice Continuous Bottom & Top Chords",
    bullets: [
      "Tape <b>K_Truss_1to1_Printable_Template.pdf</b> flat on a table and cover it with <b>wax/parchment paper</b>.",
      "Splice 3 straight straws per side using <b>Joint Type 1 (Telescope Splice)</b> to make <b>2x continuous 58.0 cm Bottom Chords</b> (extending 3 cm past x=0 and x=52 cm).",
      "Splice 2 straws per side to make <b>2x continuous 34.7 cm Top Chords</b> (spanning x=8.67 to 43.33 cm at y=15.0 cm).",
      "Lay Side #1 chords directly on top of the template lines (hold lightly with painter's tape outside the joint zones)."
    ]
  },
  {
    step: 2,
    short: "2. Posts",
    badges: [["b-blue", "FLAT ON 1:1 JIG"], ["b-green", "Joint Type 2 & 4"]],
    title: "Step 2: Fit Collars, 10x Verticals & 4x End Posts",
    bullets: [
      "Snap <b>1.5 cm cut-straw collars</b> onto the bottom & top chords at every station (x = 0, 8.67, 17.33, 26.0, 34.67, 43.33, 52.0 cm).",
      "Cut <b>10x Verticals (15.0 cm)</b> (mark midpoints at 7.5 cm!) and <b>4x End Posts (17.3 cm, 60° bevel + notch)</b>.",
      "Use <b>Joint Type 2 (Collar + Fish-Mouth Notch)</b> for verticals and <b>Joint Type 4 (Bearing Heel)</b> at x=0 and x=52 cm—keep the underside flat!",
      "Glue Side #1, let cool, peel off wax paper, then repeat Steps 1–2 to build an identical Side #2."
    ]
  },
  {
    step: 3,
    short: "3. K-Diags",
    badges: [["b-blue", "FLAT ON 1:1 JIG"], ["b-amber", "Joint Type 3 (K-Node)"]],
    title: "Step 3: Install 16x Interior K-Diagonals (11.5 cm)",
    bullets: [
      "Snap a <b>1.8 cm split-straw collar</b> onto the midpoint (y=7.5 cm) of every interior vertical (K1–K5).",
      "Cut <b>16x K-Diagonals (11.5 cm)</b> with shallow <b>~41° U-notched ends</b> so they hug the K-collar & chord collars without pinching flat.",
      "Follow <b>Joint Type 3 (3-Step K-Node)</b>: glue upper & lower diagonals symmetrically into K1–K5 while pressed flat on the template.",
      "Check both sides match identically by stacking Side #1 on top of Side #2."
    ]
  },
  {
    step: 4,
    short: "4. End Sub",
    badges: [["b-green", "ANTI-BUCKLING"], ["b-amber", "Joint Type 2 / 3"]],
    title: "Step 4: Add 8x End-Bay Sub-Braces (4.3 cm + 8.7 cm)",
    bullets: [
      "Notice the 17.3 cm inclined end post carries the highest compression reaction!",
      "Add <b>4x Horizontal Sub-Struts (4.3 cm)</b> from K1/K5 outward to the midpoint of the inclined end post.",
      "Add <b>4x Lower Sub-Braces (8.7 cm)</b> from that end-post midpoint down to x=8.67 / x=43.33 cm on the bottom chord.",
      "This cuts the end post's buckling length in half (4x higher Euler capacity!)."
    ]
  },
  {
    step: 5,
    short: "5. 3D Deck",
    badges: [["b-blue", "3D ASSEMBLY"], ["b-amber", "Joint Type 5 (Corner)"]],
    title: "Step 5: Stand Sides 10 cm Apart & Build Deck Frame",
    bullets: [
      "Stand both identical flat K-trusses upright <b>10.0 cm apart</b> (brace them vertically between two heavy books/blocks).",
      "Cut <b>7x Bottom Cross-Beams (10.0 cm)</b>, notch ends slightly, and glue across BF_0..6 to BB_0..6 (flush on top for the cardboard deck!).",
      "Cut <b>6x Bottom Plan Diagonal Braces (13.2 cm, ~49° bevel)</b> and glue them zig-zag inside each bottom rectangle so the deck cannot parallelogram."
    ]
  },
  {
    step: 6,
    short: "6. Top Bracing",
    badges: [["b-blue", "3D STABILITY"], ["b-amber", "Joint Type 5 (Top)"]],
    title: "Step 6: Lock Top Chords with Struts & Plan Bracing",
    bullets: [
      "Cut <b>5x Top Transverse Struts (10.0 cm)</b> and glue between TF_1..5 and TB_1..5.",
      "Glue <b>4x Top Plan Diagonal Braces (13.2 cm)</b> zig-zag across the top frame.",
      "Verify the bridge stays square (check diagonals of the 10x52 cm footprint are equal) and shows zero wobble."
    ]
  },
  {
    step: 7,
    short: "7. Deck Pad",
    badges: [["b-green", "DECK & SHOES"], ["b-red", "Cardboard Deck Only"]],
    title: "Step 7: Mount Flat Cardboard Rolling Deck (58 x 9.4 cm)",
    bullets: [
      "Cut <b>1x thin cardboard strip (58.0 cm × 9.4 cm, ~250 gsm)</b>—remember: cardboard is allowed ONLY for the deck surface!",
      "Run thin glue lines along the top of the 7 bottom cross-beams and press the cardboard flat with a straight book while cooling.",
      "Check cart clearance: roll your test weight/cart end-to-end to confirm zero bumps, glue edges, or rubbing against side verticals."
    ]
  },
  {
    step: 8,
    short: "8. Test + Poles",
    badges: [["b-green", "FINAL AUDIT"], ["b-blue", "Free-Resting on 15 cm Poles"]],
    title: "Step 8: Weigh (< 150 g) & Rest Freely on Two 15 cm Straw Piers",
    bullets: [
      "<b>Weigh Bridge ONLY:</b> Verify bridge mass <= 150.0 g BEFORE placing it on the two piers.",
      "<b>51.0 cm Clear Span:</b> Stand the two <b>15 cm Anti-Tip Piers</b> (<b>Tab 3</b>) on a flat table with their inner vertical poles <b>51.0 cm clear air gap</b> apart (&gt;= 50.0 cm guaranteed!).",
      "<b>Drop Into L-Corner Cradle (ZERO Glue!):</b> Rest both 60° end-post heels + 3.5 cm bearing tails straight inside the 4 horizontal L-corner border stops—loose fit lifts cleanly off for weigh-in!",
      "Roll the 500 g cart smoothly through the 8 cm open center gate while filming &amp; reading deflection."
    ]
  }
];

const PIER_STEPS = [
  {
    step: 1,
    short: "1. A-Frames",
    badges: [["b-blue", "STACK FLAT ON WAX PAPER"], ["b-green", "Max 2 Straws / Joint!"]],
    title: "Pier Step 1: Glue 2 Flat A-Frames Stacked (Identical Height!)",
    bullets: [
      "Cut per A-frame: <b>5.0 cm</b> top cap + <b>12.0 cm</b> bottom foot + <b>14.3 cm</b> vertical pole + <b>15.9 cm</b> sloped outer pole + <b>14.1 cm</b> offset diagonal (x=-6.9 up to 2 cm below top).",
      "<b>Corner Method:</b> Scuff contact zones with <b>140-grit</b> sandpaper, cut shallow <b>U-notches / matching bevels</b>, hold flat on wax paper, and glue front &amp; back pockets with neat low-temp hot glue beads.",
      "<b>Anti-Wobble Trick:</b> Tape wax paper over A-Frame #1 and glue A-Frame #2 directly on top so all 4 legs match identically!"
    ]
  },
  {
    step: 2,
    short: "2. Base & Top",
    badges: [["b-blue", "FLAT FEET & TOP"], ["b-green", "15 cm Wide Anti-Tip Base"]],
    title: "Pier Step 2: Join 11 cm Apart (Keep Both Table & Top Faces Flat!)",
    bullets: [
      "Stand both A-frames upright <b>11.0 cm apart</b>.",
      "<b>Bottom Feet:</b> Glue <b>2× 15.0 cm</b> anti-tip cross-bars <b>ON TOP</b> of the A-frame feet (x=-10.5 &amp; -1.5, +2 cm overhang front/back)—this keeps the underside <b>100% flat on the table</b> so it never rocks!",
      "<b>Flush Top Rails:</b> U-notch and glue <b>2× 10.2 cm</b> bearing rails <b>between</b> the A-frame top caps (not sticking above!) so the bridge lands on a dead-level top platform."
    ]
  },
  {
    step: 3,
    short: "3. L-Borders",
    badges: [["b-green", "DROP-IN CRADLE"], ["b-amber", "8 cm Center Gate Open"]],
    title: "Pier Step 3: Cross Brace + Horizontal L-Corner Anti-Slip Borders",
    bullets: [
      "Glue <b>1× 13.9 cm</b> cross sway diagonal between the two inner vertical poles (y=-13.0 front to y=-4.5 back—max 2 straws/joint!).",
      "Dry-fit your bridge + a <b>1.5 mm folded paper spacer</b> around the ends so it never pinches.",
      "Glue <b>2× 5.0 cm side borders</b> flat along the outer top seams + <b>2× 1.6 cm outer corner end-stops</b> horizontally behind ONLY the two chords—forming locked <b>L-corner pockets</b> with an <b>8.0 cm open gate</b> for the 500 g cart!"
    ]
  },
  {
    step: 4,
    short: "4. Corner Zoom",
    badges: [["b-blue", "CLOSE-UP: ONE TOP CORNER"], ["b-green", "Zero Glue to Bridge!"]],
    title: "Corner Connection Close-Up: How the Flat L-Pocket Glues Together",
    bullets: [
      "<b>Top Cap + Bearing Rail:</b> U-notched <b>10.2 cm</b> rung sits flush inside the <b>5.0 cm</b> top cap, bonded on sanded plastic with orange hot-glue fillets (flat top!).",
      "<b>Side Border (5.0 cm):</b> Lies flat horizontally along the outer top edge—<b>glue on OUTER seam only</b> (keep inside face smooth!).",
      "<b>Corner Stop (1.6 cm):</b> Lies flat horizontally against the outer end &amp; butts tight into the side border (<b>L-joint</b>). Never glue vertical pegs—horizontal L-joints have ~5x more glue area!"
    ]
  }
];

const JOINT_TYPES = [
  {
    key: "splice",
    name: "Joint 1: Sanded Telescope Splice + Alteco (Chords)",
    where: "Bottom Chords (4x straws -> 58 cm) & Top Chords (2x straws -> 34.7 cm)",
    steps: [
      {
        title: "Step 1 of 3 — Lightly Sand 3–4 cm Insertion End (No Slit Needed!)",
        bullets: [
          "Since your 20 cm black straws slide inside each other cleanly without slitting, keep the tube <b>100% round</b>!",
          "Lightly scuff the outer <b>3–4 cm</b> of Straw A (and twist rolled sandpaper inside Straw B's mouth) so Alteco grips slick polypropylene."
        ]
      },
      {
        title: "Step 2 of 3 — Slide 3–4 cm Straight Inside Straw B",
        bullets: [
          "Push Straw A <b>3–4 cm straight inside</b> Straw B while pressed flat against a straight ruler (dead-straight 180° alignment).",
          "Longer 3–4 cm overlap prevents hinging or kinking under load."
        ]
      },
      {
        title: "Step 3 of 3 — Drip Alteco in Seam (Cold!) + Thin Hot-Glue Lip",
        bullets: [
          "Hold off the wax paper and drip <b>2–3 drops of watery Alteco</b> around the seam lip so capillary action pulls it inside the 3–4 cm overlap. Cure cold 2 min.",
          "Seal the outer lip with a <b>thin ring of hot glue</b> (never touch a soldering iron to Alteco!)."
        ]
      }
    ]
  },
  {
    key: "collar_tee",
    name: "Joint 2: Collar + Fish-Mouth T-Joint (Verticals to Chords)",
    where: "Every interior station x = 8.67, 17.33, 26.0, 34.67, 43.33 cm (Top & Bottom)",
    steps: [
      {
        title: "Step 1 of 3 — Snap a 1.5 cm Split-Straw Collar onto Chord",
        bullets: [
          "Cut a <b>1.5 cm ring</b> from scrap straw, slit one side lengthwise, and snap it around the main chord centered at the station line.",
          "Why? The collar doubles the chord wall thickness so vertical compression never crushes the chord!"
        ]
      },
      {
        title: "Step 2 of 3 — Cut U-Notch ('Fish-Mouth') on Vertical End",
        bullets: [
          "Trim a shallow <b>curved U-notch (2–3 mm deep)</b> into the end of the 15.0 cm vertical straw—never pinch it completely flat!",
          "Seat the U-notch snugly over the green collar at an exact <b>90° angle</b> using the 1:1 blueprint lines."
        ]
      },
      {
        title: "Step 3 of 3 — Apply Dual Shoulder Glue Fillets",
        bullets: [
          "Place two <b>small pea-sized beads of low-temp hot glue</b> into the left and right corners where the vertical hugs the collar.",
          "Hold steady 10 seconds on the wax-paper jig until set."
        ]
      }
    ]
  },
  {
    key: "k_node",
    name: "Joint 3: 3-Member Mid-Height K-Node (K1–K5)",
    where: "Midpoint (y = 7.5 cm) of all 10 interior vertical posts",
    steps: [
      {
        title: "Step 1 of 3 — Center a 1.8 cm K-Collar at y = 7.5 cm",
        bullets: [
          "Mark the exact midpoint (<b>7.5 cm</b>) on the continuous 15.0 cm vertical post.",
          "Snap a <b>1.8 cm split-straw collar</b> around the vertical right at that mark (protects the vertical from buckling sideways)."
        ]
      },
      {
        title: "Step 2 of 3 — Bevel & Notch Both 11.5 cm K-Diagonals (~41°)",
        bullets: [
          "Trim the ends of the upper red diagonal (tension/comp) and lower gray diagonal at <b>~41°</b> with a tiny saddle curve.",
          "Seat both diagonals cleanly against the K-collar side-by-side—<b>they touch the collar, not overlap each other flat!</b>"
        ]
      },
      {
        title: "Step 3 of 3 — Lock Symmetric K-Fillets Flat on Jig",
        bullets: [
          "Apply thin glue fillets around upper, middle, and lower pockets of the K-junction while pressed flat against the wax paper.",
          "This clean K-node cuts compression lengths in half for 13.8x buckling safety!"
        ]
      }
    ]
  },
  {
    key: "bearing_heel",
    name: "Joint 4: End-Bearing Heel & 60° End-Post Shoe",
    where: "Left & Right End Supports (x = 0 cm & x = 52.0 cm, +3 cm Bearing Extension)",
    steps: [
      {
        title: "Step 1 of 3 — Snap End Collar Leaving 3 cm Flat Bearing Shoe",
        bullets: [
          "Position the bottom chord so <b>3.0 cm extends cleanly past x = 0</b> (and x = 52 cm) to rest flat on the support block.",
          "Snap a <b>2.0 cm reinforcement collar</b> centered at x = 0—keep the underside clean with zero thick glue lumps!"
        ]
      },
      {
        title: "Step 2 of 3 — Seat 60° Bevel-Notched End Post on Top",
        bullets: [
          "Trim the <b>17.3 cm End Post</b> at a <b>60° angle</b> so its entire wall seats squarely onto the <b>top</b> of the collared chord at x = 0.",
          "Do NOT glue the end post underneath the bottom chord (that would lift the bridge unevenly on the support!)."
        ]
      },
      {
        title: "Step 3 of 3 — Reinforce Heel Pocket (Free-Resting Underside Flat)",
        bullets: [
          "Add neat glue fillets on the front/back and inside wedge of the 60° pocket.",
          "Flip and check that the entire <b>4 cm bearing shoe</b> sits dead flat on the table without rocking."
        ]
      }
    ]
  },
  {
    key: "corner_3d",
    name: "Joint 5: 3D Cross-Beam, Top Strut & Plan Sway Brace",
    where: "Connecting Side Truss #1 & #2 (10.0 cm apart) + Cardboard Deck Surface",
    steps: [
      {
        title: "Step 1 of 3 — Hold Side Trusses Vertical 10.0 cm Apart",
        bullets: [
          "Stand both finished flat K-trusses upright <b>10.0 cm center-to-center</b> between two heavy vertical blocks/books.",
          "Square up all 7 bottom stations so x = 0..52 cm line up symmetrically front-to-back."
        ]
      },
      {
        title: "Step 2 of 3 — Notch & Glue 10.0 cm Cross-Beams & Top Struts",
        bullets: [
          "U-notch both ends of the <b>7x Bottom Cross-Beams (10.0 cm)</b> and <b>5x Top Struts (10.0 cm)</b>.",
          "Glue cross-beams cleanly at chord mid-height (or flush across chord tops) so the cardboard deck sits smoothly without bumps."
        ]
      },
      {
        title: "Step 3 of 3 — Add 13.2 cm Diagonal Plan Bracing & Flat Deck",
        bullets: [
          "Cut <b>10x Plan Braces (13.2 cm, ~49° bevel)</b> and glue zig-zag across bottom bays (6x) and top bays (4x) to stop sideways twist.",
          "Finally, glue the flat <b>58.0 × 9.4 cm thin cardboard deck</b> onto the cross-beams—smooth rolling path from end to end!"
        ]
      }
    ]
  }
];

// ---------- 3D Cylinder Mesh Helper for Plotly Mesh3d ----------
function addCylinder(meshes, p1, p2, r, color, opacity = 1.0, sides = 12) {
  const dx = p2[0] - p1[0], dy = p2[1] - p1[1], dz = p2[2] - p1[2];
  const L = Math.hypot(dx, dy, dz);
  if (L < 1e-5) return;
  const ux = dx / L, uy = dy / L, uz = dz / L;
  // Pick arbitrary vector not parallel to u
  let ax = 0, ay = 0, az = 1;
  if (Math.abs(uz) > 0.9) { ax = 1; ay = 0; az = 0; }
  // v = normalize(u x a)
  let vx = uy * az - uz * ay, vy = uz * ax - ux * az, vz = ux * ay - uy * ax;
  const vL = Math.hypot(vx, vy, vz);
  vx /= vL; vy /= vL; vz /= vL;
  // w = u x v
  const wx = uy * vz - uz * vy, wy = uz * vx - ux * vz, wz = ux * vy - uy * vx;

  const xs = [], ys = [], zs = [];
  for (let k = 0; k < sides; k++) {
    const th = (2 * Math.PI * k) / sides;
    const ct = Math.cos(th) * r, st = Math.sin(th) * r;
    xs.push(p1[0] + ct * vx + st * wx);
    ys.push(p1[1] + ct * vy + st * wy);
    zs.push(p1[2] + ct * vz + st * wz);
  }
  for (let k = 0; k < sides; k++) {
    const th = (2 * Math.PI * k) / sides;
    const ct = Math.cos(th) * r, st = Math.sin(th) * r;
    xs.push(p2[0] + ct * vx + st * wx);
    ys.push(p2[1] + ct * vy + st * wy);
    zs.push(p2[2] + ct * vz + st * wz);
  }
  const ii = [], jj = [], kk = [];
  for (let k = 0; k < sides; k++) {
    const kn = (k + 1) % sides;
    ii.push(k, kn);
    jj.push(kn, kn + sides);
    kk.push(k + sides, k + sides);
    ii.push(k);
    jj.push(k + sides);
    kk.push(kn + sides);
  }
  // Fix clean quad split (avoid duplicate triangles)
  ii.length = 0; jj.length = 0; kk.length = 0;
  for (let k = 0; k < sides; k++) {
    const kn = (k + 1) % sides;
    ii.push(k); jj.push(kn); kk.push(kn + sides);
    ii.push(k); jj.push(kn + sides); kk.push(k + sides);
  }
  meshes.push({
    type: "mesh3d", x: xs, y: ys, z: zs, i: ii, j: jj, k: kk,
    color, opacity, flatshading: false, hoverinfo: "skip", showlegend: false
  });
}

function addBox(meshes, x0, x1, y0, y1, z0, z1, color, opacity = 0.85) {
  const xs = [x0, x1, x1, x0, x0, x1, x1, x0];
  const ys = [y0, y0, y1, y1, y0, y0, y1, y1];
  const zs = [z0, z0, z0, z0, z1, z1, z1, z1];
  const ii = [0,0, 4,4, 0,0, 2,2, 0,0, 1,1];
  const jj = [1,2, 5,6, 1,5, 3,7, 3,7, 2,6];
  const kk = [2,3, 6,7, 5,4, 7,6, 7,4, 6,5];
  meshes.push({
    type: "mesh3d", x: xs, y: ys, z: zs, i: ii, j: jj, k: kk,
    color, opacity, flatshading: true, hoverinfo: "skip", showlegend: false
  });
}

function addGlueBead(traces, p, size = 9, color = "#f59e0b") {
  traces.push({
    type: "scatter3d", mode: "markers",
    x: [p[0]], y: [p[1]], z: [p[2]],
    marker: { size, color, line: { color: "#b45309", width: 1.5 } },
    hoverinfo: "skip", showlegend: false
  });
}

// Convert structural [X_span, Y_vert, Z_width] -> Plotly [X_span, Z_width, Y_vert]
function toP(pt) { return [pt[0], pt[2], pt[1]]; }

// ---------- Render Mode 1: Full 3D Bridge Steps ----------
function renderBridgeMode() {
  const traces = [];
  // Faint template plane outline at Z = -5 in Steps 1..4
  if (bridgeStep <= 4) {
    addBox(traces, -4.5, 56.5, -5.6, -5.2, -0.4, 17.0, "#e2e8f0", 0.35);
  }

  K_DATA.segments.forEach((seg) => {
    if (seg.step > bridgeStep) return;
    const isCurrent = seg.step === bridgeStep;
    let col = "#94a3b8", op = 0.42;
    if (isCurrent) {
      op = 1.0;
      col = seg.kind === "chord" ? "#2563eb"
          : seg.kind === "post" ? "#ef4444"
          : seg.kind === "k_diag" ? "#f97316"
          : seg.kind === "sub_brace" ? "#10b981"
          : seg.kind === "deck_frame" ? "#0284c7"
          : "#8b5cf6";
    } else {
      col = (seg.kind === "chord" || seg.kind === "deck_frame") ? "#93c5fd"
          : (seg.kind === "post" || seg.kind === "k_diag") ? "#fca5a5"
          : "#cbd5e1";
      op = 0.72;
    }
    addCylinder(traces, toP(seg.p1), toP(seg.p2), seg.r, col, op, 8);
  });

  // Render Collars for Step >= 2
  K_DATA.collars.forEach((c) => {
    if (c.step > bridgeStep) return;
    const len = c.step === 3 ? 1.8 : 1.5;
    const d = c.dir;
    const p1 = [c.p[0] - 0.5*len*d[0], c.p[1] - 0.5*len*d[1], c.p[2] - 0.5*len*d[2]];
    const p2 = [c.p[0] + 0.5*len*d[0], c.p[1] + 0.5*len*d[1], c.p[2] + 0.5*len*d[2]];
    addCylinder(traces, toP(p1), toP(p2), 0.48, c.step === bridgeStep ? "#16a34a" : "#86efac", 1.0, 14);
  });

  // Step >= 7: Flat Cardboard Deck Strip (58 cm x 9.1 cm)
  if (bridgeStep >= 7) {
    addBox(traces, -3.0, 55.0, -4.55, 4.55, 0.35, 0.62, "#f59e0b", bridgeStep === 7 ? 0.92 : 0.75);
  }

  // Step 8: Two 15 cm Easy-Build Straw Support Piers (51.05 cm clear span!) + Tabletop + 500 g Cart
  if (bridgeStep === 8) {
    [K_DATA.piers_left, K_DATA.piers_right].forEach((pier) => {
      pier.forEach((s) => {
        const c = s.kind === "frame_foot" || s.kind === "frame_cap" ? "#475569"
                : s.kind === "pole" ? "#0f766e"
                : s.kind === "frame_diag" || s.kind === "sway_diag" ? "#f97316"
                : s.kind === "wide_foot" ? "#0284c7"
                : (s.kind === "guide" || s.kind === "corner_stop") ? "#16a34a"
                : "#d97706";
        addCylinder(traces, toP(s.p1), toP(s.p2), s.r, c, 0.95, 8);
      });
    });
    // Tabletop slab below the 15 cm piers + 500 g moving cart at mid-span
    addBox(traces, -14.5, 66.5, -11.0, 11.0, -16.2, -15.38, "#cbd5e1", 0.55);
    addBox(traces, 22.0, 30.0, -3.0, 3.0, 0.70, 4.2, "#1e293b", 0.95);
  }

  const layout = {
    margin: { l: 0, r: 0, t: 10, b: 0 },
    scene: {
      xaxis: { title: "Span X (cm)", range: [-15, 67] },
      yaxis: { title: "Width Z (cm)", range: [-11, 11] },
      zaxis: { title: "Height Y (cm)", range: bridgeStep === 8 ? [-17, 19] : [-2, 20] },
      aspectmode: "data",
      camera: bridgeStep <= 4
        ? { eye: { x: 0.05, y: -2.65, z: 0.30 }, center: { x: 0, y: 0, z: 0.0 } }
        : (bridgeStep === 8
            ? { eye: { x: 1.85, y: -2.55, z: 0.75 }, center: { x: 0.02, y: 0, z: -0.02 } }
            : { eye: { x: 1.95, y: -2.35, z: 1.05 }, center: { x: 0.02, y: 0, z: -0.02 } })
    },
    uirevision: "bridge_" + (bridgeStep <= 4 ? "side" : (bridgeStep === 8 ? "piers15" : "3d"))
  };
  Plotly.react("view3d", traces, layout, { responsive: true });

  // Update sidebar instructions
  const info = BRIDGE_STEPS[bridgeStep - 1];
  document.getElementById("instrBadges").innerHTML = info.badges.map(([cls, txt]) => `<span class="badge ${cls}">${txt}</span>`).join("");
  document.getElementById("instrTitle").textContent = info.title;
  document.getElementById("instrBody").innerHTML = "<ul>" + info.bullets.map(b => `<li>${b}</li>`).join("") + "</ul>";
  document.getElementById("legendBox").innerHTML =
    `<span><i class="dot" style="background:#38bdf8;"></i>New straws this step</span>` +
    `<span><i class="dot" style="background:#16a34a;"></i>Cut-straw collars</span>` +
    `<span><i class="dot" style="background:#f59e0b;"></i>Cardboard deck</span>` +
    `<span><i class="dot" style="background:#94a3b8;"></i>Previous steps</span>`;
}

// ---------- Render Mode 2: Zoomed-In 3D Joint Workbench (All 5 Joint Types, Step 1/2/3) ----------
function renderJointMode() {
  const jt = JOINT_TYPES[jointTypeIdx];
  const traces = [];

  if (jt.key === "splice") {
    // Straw A [-5..0], Straw B [0..5] with 3.2 cm un-slit sanded overlap
    if (jointStep === 1) {
      addCylinder(traces, [-5.0, 0, 0], [-3.2, 0, 0], 0.30, "#38bdf8", 1.0, 16);
      // Sanded 3-4 cm zone (round, no slit needed)
      addCylinder(traces, [-3.2, 0, 0], [0.0, 0, 0], 0.28, "#0284c7", 1.0, 16);
      addCylinder(traces, [1.5, 0, 0], [5.8, 0, 0], 0.30, "#facc15", 0.90, 16);
    } else {
      addCylinder(traces, [-5.0, 0, 0], [-0.05, 0, 0], 0.30, "#38bdf8", 1.0, 16);
      addCylinder(traces, [0.0, 0, 0], [3.2, 0, 0], 0.27, "#0284c7", 0.95, 16);
      addCylinder(traces, [0.0, 0, 0], [5.5, 0, 0], 0.32, "#facc15", 0.65, 16);
      if (jointStep === 3) {
        addCylinder(traces, [-0.18, 0, 0], [0.18, 0, 0], 0.37, "#f59e0b", 1.0, 16);
      }
    }
  } else if (jt.key === "collar_tee") {
    // Horizontal bottom chord [-4.5..4.5]
    addCylinder(traces, [-4.5, 0, 0], [4.5, 0, 0], 0.30, "#38bdf8", 1.0, 16);
    // Step 1+: Split-straw collar around chord
    addCylinder(traces, [-0.9, 0, 0], [0.9, 0, 0], 0.42, "#16a34a", 1.0, 16);
    if (jointStep === 1) {
      addCylinder(traces, [0, 0, 1.3], [0, 0, 5.2], 0.30, "#ef4444", 0.45, 16);
    } else {
      // Vertical post seated on collar (z = 0.32..4.5)
      addCylinder(traces, [0, 0, 0.32], [0, 0, 4.5], 0.30, "#ef4444", 1.0, 16);
      if (jointStep === 3) {
        addGlueBead(traces, [-0.36, 0, 0.38], 10);
        addGlueBead(traces, [0.36, 0, 0.38], 10);
        addGlueBead(traces, [0, -0.32, 0.38], 8);
        addGlueBead(traces, [0, 0.32, 0.38], 8);
      }
    }
  } else if (jt.key === "k_node") {
    // Continuous vertical post at x=0, z=[-4.0..4.0]
    addCylinder(traces, [0, 0, -4.0], [0, 0, 4.0], 0.30, "#38bdf8", 1.0, 16);
    // K-collar at center [-1.0..1.0]
    addCylinder(traces, [0, 0, -1.0], [0, 0, 1.0], 0.42, "#16a34a", 1.0, 16);
    if (jointStep === 1) {
      addCylinder(traces, [1.2, 0, 1.1], [4.2, 0, 3.8], 0.30, "#ef4444", 0.45, 16);
      addCylinder(traces, [1.2, 0, -1.1], [4.2, 0, -3.8], 0.30, "#64748b", 0.45, 16);
    } else {
      // Both K-diagonals seated neatly at +/- 41 deg into collar
      addCylinder(traces, [0.32, 0, 0.35], [4.0, 0, 3.6], 0.30, "#ef4444", 1.0, 16);
      addCylinder(traces, [0.32, 0, -0.35], [4.0, 0, -3.6], 0.30, "#64748b", 1.0, 16);
      if (jointStep === 3) {
        addGlueBead(traces, [0.36, 0, 0.80], 10);
        addGlueBead(traces, [0.42, 0, 0.0], 10);
        addGlueBead(traces, [0.36, 0, -0.80], 10);
      }
    }
  } else if (jt.key === "bearing_heel") {
    // Support block below bearing shoe (x=[-3.5..1.2], z=[-2.6..-0.35])
    addBox(traces, -3.8, 1.2, -2.0, 2.0, -2.6, -0.34, "#d97706", 0.72);
    // Bottom chord with 3 cm bearing shoe extension [-3.0..5.0]
    addCylinder(traces, [-3.0, 0, 0], [5.0, 0, 0], 0.30, "#38bdf8", 1.0, 16);
    // Collar centered at x = 0 [-1.0..1.0]
    addCylinder(traces, [-1.0, 0, 0], [1.0, 0, 0], 0.42, "#16a34a", 1.0, 16);
    if (jointStep === 1) {
      addCylinder(traces, [0.6, 0, 1.3], [3.0, 0, 5.4], 0.30, "#ef4444", 0.45, 16);
    } else {
      // 60 deg End Post seated cleanly on TOP of collared chord at x=0
      addCylinder(traces, [0.15, 0, 0.32], [2.75, 0, 4.8], 0.30, "#ef4444", 1.0, 16);
      if (jointStep === 3) {
        addGlueBead(traces, [-0.25, 0, 0.42], 10);
        addGlueBead(traces, [0.65, 0, 0.45], 11);
      }
    }
  } else if (jt.key === "corner_3d") {
    // Front & back bottom chords (y_width = -5 and +5) + verticals
    addCylinder(traces, [-4.0, -5.0, 0], [4.0, -5.0, 0], 0.30, "#38bdf8", 1.0, 12);
    addCylinder(traces, [-4.0, 5.0, 0], [4.0, 5.0, 0], 0.30, "#38bdf8", 1.0, 12);
    addCylinder(traces, [0, -5.0, 0], [0, -5.0, 5.0], 0.30, "#94a3b8", 0.75, 12);
    addCylinder(traces, [0, 5.0, 0], [0, 5.0, 5.0], 0.30, "#94a3b8", 0.75, 12);
    addCylinder(traces, [3.8, -5.0, 0], [3.8, -5.0, 5.0], 0.30, "#94a3b8", 0.65, 12);
    addCylinder(traces, [3.8, 5.0, 0], [3.8, 5.0, 5.0], 0.30, "#94a3b8", 0.65, 12);
    if (jointStep >= 2) {
      // Transverse cross-beams (10.0 cm)
      addCylinder(traces, [0, -5.0, 0], [0, 5.0, 0], 0.30, "#0284c7", 1.0, 14);
      addCylinder(traces, [3.8, -5.0, 0], [3.8, 5.0, 0], 0.30, "#0284c7", 0.9, 14);
      addGlueBead(traces, [0, -4.7, 0.15], 9);
      addGlueBead(traces, [0, 4.7, 0.15], 9);
    }
    if (jointStep === 3) {
      // Diagonal plan sway brace + cardboard deck overlay
      addCylinder(traces, [0, -4.8, 0], [3.8, 4.8, 0], 0.28, "#10b981", 1.0, 14);
      addBox(traces, -3.5, 4.0, -4.6, 4.6, 0.30, 0.52, "#f59e0b", 0.65);
    }
  }

  const is3dCorner = jt.key === "corner_3d";
  const layout = {
    margin: { l: 0, r: 0, t: 10, b: 0 },
    scene: {
      xaxis: { title: "X (cm)", range: [-5.5, 6.0] },
      yaxis: { title: "Width Z (cm)", range: is3dCorner ? [-6.5, 6.5] : [-2.5, 2.5] },
      zaxis: { title: "Y (cm)", range: [-4.5, 6.0] },
      aspectmode: "data",
      camera: is3dCorner
        ? { eye: { x: 1.75, y: -1.85, z: 1.25 }, center: { x: 0, y: 0, z: -0.02 } }
        : { eye: { x: 0.45, y: -2.65, z: 0.45 }, center: { x: 0, y: 0, z: -0.02 } }
    },
    uirevision: "joint_" + jt.key
  };
  Plotly.react("view3d", traces, layout, { responsive: true });

  const stInfo = jt.steps[jointStep - 1];
  document.getElementById("instrBadges").innerHTML =
    `<span class="badge b-blue">${jt.where}</span><span class="badge b-amber">Step ${jointStep} / 3</span>`;
  document.getElementById("instrTitle").textContent = stInfo.title;
  document.getElementById("instrBody").innerHTML = "<ul>" + stInfo.bullets.map(b => `<li>${b}</li>`).join("") + "</ul>";
  document.getElementById("legendBox").innerHTML =
    `<span><i class="dot" style="background:#38bdf8;"></i>Main chord / post</span>` +
    `<span><i class="dot" style="background:#16a34a;"></i>Cut-straw collar</span>` +
    `<span><i class="dot" style="background:#ef4444;"></i>Connecting straw</span>` +
    `<span><i class="dot" style="background:#f59e0b;"></i>Glue bead / deck</span>`;
}

// ---------- Render Mode 3: 15 cm Support Pier (Steps 1..3 Full + Step 4 Zoomed L-Corner Joint!) ----------
function renderPierMode() {
  const traces = [];
  let layout;

  if (pierStep < 4) {
    // Table surface outline below -15.0 (bottom of straws = -15.375)
    addBox(traces, -14.0, 3.5, -10.0, 10.0, -15.85, -15.38, "#e2e8f0", 0.65);

    K_DATA.piers_left.forEach((s) => {
      if (s.step > pierStep) return;
      const isCurrent = s.step === pierStep;
      const col = isCurrent
        ? (s.kind === "pole" || s.kind === "frame_cap" || s.kind === "frame_foot" ? "#ef4444"
           : s.kind === "frame_diag" || s.kind === "sway_diag" ? "#f97316"
           : s.kind === "wide_foot" ? "#0284c7"
           : s.kind === "guide" ? "#16a34a"
           : s.kind === "corner_stop" ? "#22c55e"
           : "#d97706")
        : "#94a3b8";
      addCylinder(traces, toP(s.p1), toP(s.p2), s.r, col, isCurrent ? 1.0 : 0.72, 12);
    });

    // In Step 3, render ghost outline of left end of K-Truss Bridge resting freely inside L-corner cradle!
    if (pierStep === 3) {
      K_DATA.segments.forEach((seg) => {
        if (seg.p1[0] > 9.5 && seg.p2[0] > 9.5) return;
        const p1 = [Math.min(seg.p1[0], 6.5), seg.p1[1], seg.p1[2]];
        const p2 = [Math.min(seg.p2[0], 6.5), seg.p2[1], seg.p2[2]];
        if (Math.hypot(p2[0]-p1[0], p2[1]-p1[1], p2[2]-p1[2]) > 0.2) {
          addCylinder(traces, toP(p1), toP(p2), 0.36, "#38bdf8", 0.35, 8);
        }
      });
    }

    layout = {
      margin: { l: 0, r: 0, t: 10, b: 0 },
      scene: {
        xaxis: { title: "Span X (cm)", range: [-14.0, 7.5] },
        yaxis: { title: "Width Z (cm)", range: [-10.5, 10.5] },
        zaxis: { title: "Height Y (cm)", range: [-16.5, 9.0] },
        aspectmode: "data",
        camera: { eye: { x: 1.85, y: -2.05, z: 0.95 }, center: { x: 0.0, y: 0.0, z: -0.02 } }
      },
      uirevision: "pier_mode_15_full"
    };
  } else {
    // Step 4: Zoomed-in 3D Close-Up of ONE Outer Top Corner (Back corner z=+5.5, x=-4.9..0.1)
    addCylinder(traces, toP([0.1, -4.8, 5.5]), toP([0.1, -0.75, 5.5]), 0.375, "#475569", 1.0, 14);
    addCylinder(traces, toP([-6.89, -4.8, 5.5]), toP([-4.9, -0.75, 5.5]), 0.375, "#dc2626", 1.0, 14);
    addCylinder(traces, toP([-4.9, -0.75, 5.5]), toP([0.1, -0.75, 5.5]), 0.375, "#0284c7", 1.0, 16);
    addCylinder(traces, toP([-3.6, -0.75, 1.8]), toP([-3.6, -0.75, 5.12]), 0.375, "#d97706", 1.0, 14);
    addCylinder(traces, toP([-0.8, -0.75, 1.8]), toP([-0.8, -0.75, 5.12]), 0.375, "#d97706", 1.0, 14);

    // Horizontal L-Corner Cradle Borders (Side border z=5.90 + End-stop z=3.95..5.52)
    addCylinder(traces, toP([-4.9, -0.05, 5.90]), toP([0.1, -0.05, 5.90]), 0.375, "#16a34a", 1.0, 16);
    addCylinder(traces, toP([-4.35, -0.05, 3.95]), toP([-4.35, -0.05, 5.52]), 0.375, "#22c55e", 1.0, 16);

    // Orange Low-Temp Hot-Glue Fillet Beads (corner pockets + flush rungs + OUTER border seams only!)
    [
      [0.1, -1.12, 5.12], [0.1, -1.12, 5.88], [-4.9, -1.12, 5.12], [-4.9, -1.12, 5.88],
      [-3.6, -0.75, 5.12], [-0.8, -0.75, 5.12],
      [-4.2, -0.38, 6.18], [-2.4, -0.38, 6.18], [-0.6, -0.38, 6.18],
      [-4.35, -0.40, 4.75], [-4.68, -0.05, 5.52]
    ].forEach((pt) => addGlueBead(traces, toP(pt), 9));

    // Temporary 1.5 mm Folded Paper Spacer Shims (pull out after glue cools!)
    addBox(traces, -3.5, 0.2, 5.38, 5.52, -0.35, 0.35, "#fde047", 0.72);
    addBox(traces, -3.97, -3.82, 4.45, 5.38, -0.35, 0.35, "#fde047", 0.72);

    // Ghost Blue Bridge Corner resting loosely inside L-Cradle (3.5 cm tail + 60 deg post + cross-beam)
    addCylinder(traces, toP([-3.5, 0.0, 5.0]), toP([1.8, 0.0, 5.0]), 0.375, "#38bdf8", 0.42, 12);
    addCylinder(traces, toP([0.0, 0.0, 5.0]), toP([1.3, 2.25, 5.0]), 0.375, "#38bdf8", 0.42, 12);
    addCylinder(traces, toP([0.0, 0.0, 1.8]), toP([0.0, 0.0, 5.0]), 0.375, "#38bdf8", 0.35, 10);

    layout = {
      margin: { l: 0, r: 0, t: 10, b: 0 },
      scene: {
        xaxis: { title: "Span X (cm)", range: [-7.2, 2.2] },
        yaxis: { title: "Width Z (cm)", range: [1.5, 7.6] },
        zaxis: { title: "Height Y (cm)", range: [-5.2, 2.6] },
        aspectmode: "data",
        camera: { eye: { x: -1.45, y: 1.65, z: 1.20 }, center: { x: 0.0, y: 0.0, z: -0.02 } }
      },
      uirevision: "pier_mode_15_zoom"
    };
  }
  Plotly.react("view3d", traces, layout, { responsive: true });

  const st = PIER_STEPS[pierStep - 1];
  document.getElementById("instrBadges").innerHTML = st.badges.map(([cls, txt]) => `<span class="badge ${cls}">${txt}</span>`).join("");
  document.getElementById("instrTitle").textContent = st.title;
  document.getElementById("instrBody").innerHTML = "<ul>" + st.bullets.map(b => `<li>${b}</li>`).join("") + "</ul>";
  document.getElementById("legendBox").innerHTML = pierStep < 4
    ? `<span><i class="dot" style="background:#ef4444;"></i>Side A-Frames</span>` +
      `<span><i class="dot" style="background:#f97316;"></i>Offset Diagonals (2/joint)</span>` +
      `<span><i class="dot" style="background:#0284c7;"></i>15 cm Feet & Saddle</span>` +
      `<span><i class="dot" style="background:#16a34a;"></i>L-Corner Borders</span>`
    : `<span><i class="dot" style="background:#0284c7;"></i>Top Cap & Bearing Rails</span>` +
      `<span><i class="dot" style="background:#16a34a;"></i>Side & End L-Borders</span>` +
      `<span><i class="dot" style="background:#f59e0b;"></i>Hot-Glue Fillets (Outer!)</span>` +
      `<span><i class="dot" style="background:#fde047;"></i>1.5 mm Paper Shim</span>`;
}

// ---------- UI Wiring ----------
const bridgeGrid = document.getElementById("bridgeStepGrid");
BRIDGE_STEPS.forEach((s) => {
  const btn = document.createElement("button");
  btn.className = "step-btn" + (s.step === bridgeStep ? " active" : "");
  btn.textContent = s.short;
  btn.onclick = () => { bridgeStep = s.step; syncUI(); };
  bridgeGrid.appendChild(btn);
});

const jtSel = document.getElementById("jointTypeSelect");
JOINT_TYPES.forEach((jt, idx) => {
  const opt = document.createElement("option");
  opt.value = idx;
  opt.textContent = jt.name;
  jtSel.appendChild(opt);
});
jtSel.onchange = (e) => { jointTypeIdx = parseInt(e.target.value, 10); jointStep = 1; syncUI(); };

const jStepRow = document.getElementById("jointStepRow");
[1, 2, 3].forEach((n) => {
  const btn = document.createElement("button");
  btn.className = "step-btn" + (n === jointStep ? " active" : "");
  btn.textContent = `Step ${n}`;
  btn.onclick = () => { jointStep = n; syncUI(); };
  jStepRow.appendChild(btn);
});

const pierGrid = document.getElementById("pierStepGrid");
PIER_STEPS.forEach((s) => {
  const btn = document.createElement("button");
  btn.className = "step-btn" + (s.step === pierStep ? " active" : "");
  btn.textContent = s.short;
  btn.onclick = () => { pierStep = s.step; syncUI(); };
  pierGrid.appendChild(btn);
});

function setMode(m) {
  currentMode = m;
  document.getElementById("modeBridgeBtn").classList.toggle("active", m === "bridge");
  document.getElementById("modeJointBtn").classList.toggle("active", m === "joint");
  document.getElementById("modePierBtn").classList.toggle("active", m === "pier");
  document.getElementById("bridgeControls").style.display = m === "bridge" ? "block" : "none";
  document.getElementById("jointControls").style.display = m === "joint" ? "block" : "none";
  document.getElementById("pierControls").style.display = m === "pier" ? "block" : "none";
  syncUI();
}
function prevBridgeStep() { bridgeStep = Math.max(1, bridgeStep - 1); syncUI(); }
function nextBridgeStep() { bridgeStep = Math.min(8, bridgeStep + 1); syncUI(); }
function prevJointStep() { jointStep = Math.max(1, jointStep - 1); syncUI(); }
function nextJointStep() { jointStep = Math.min(3, jointStep + 1); syncUI(); }
function prevPierStep() { pierStep = Math.max(1, pierStep - 1); syncUI(); }
function nextPierStep() { pierStep = Math.min(4, pierStep + 1); syncUI(); }

function syncUI() {
  Array.from(bridgeGrid.children).forEach((b, i) => b.classList.toggle("active", i + 1 === bridgeStep));
  Array.from(jStepRow.children).forEach((b, i) => b.classList.toggle("active", i + 1 === jointStep));
  Array.from(pierGrid.children).forEach((b, i) => b.classList.toggle("active", i + 1 === pierStep));
  if (currentMode === "bridge") renderBridgeMode();
  else if (currentMode === "joint") renderJointMode();
  else renderPierMode();
}

Plotly.newPlot("view3d", [], {}, { responsive: true }).then((gd) => {
  syncUI();
});
</script>
</body>
</html>
"""


def make_all_joints_3step_chart(out_path: Path) -> None:
    """Create a crisp printable 5-row x 3-column visual diagram of Step 1 -> Step 2 -> Step 3 for ALL 5 joint types."""
    fig, axes = plt.subplots(5, 3, figsize=(14.5, 16.5), dpi=165)
    fig.patch.set_facecolor("#ffffff")
    fig.suptitle(
        "ENGR002 K-Truss — Step 1, Step 2, Step 3 Visual Manual for ALL 5 Joint Types",
        fontsize=15,
        fontweight="bold",
        y=0.99,
    )

    row_titles = [
        "Joint 1: Inline Splice\n(58 cm / 34.7 cm Chords)",
        "Joint 2: Collar + T-Joint\n(Verticals onto Chords)",
        "Joint 3: Mid-Height K-Node\n(K1-K5, 3-Straw Hub)",
        "Joint 4: Bearing Heel\n(60° End Post + 3 cm Shoe)",
        "Joint 5: 3D Box & Deck\n(Cross-Beam + Sway + Deck)",
    ]
    col_headers = ["STEP 1: PREP & COLLAR", "STEP 2: FIT & ALIGN", "STEP 3: GLUE & LOCK"]

    for r in range(5):
        for c in range(3):
            ax = axes[r, c]
            ax.set_xlim(0, 10)
            ax.set_ylim(0, 6)
            ax.set_aspect("equal")
            ax.axis("off")
            ax.add_patch(FancyBboxPatch((0.2, 0.2), 9.6, 5.4, boxstyle="round,pad=0.1", fc="#f8fafc", ec="#cbd5e1", lw=1.0))
            if r == 0:
                ax.set_title(col_headers[c], fontsize=11, fontweight="bold", color="#0f172a", pad=8)
            if c == 0:
                ax.text(-0.35, 3.0, row_titles[r], ha="right", va="center", fontsize=9.5, fontweight="bold", color="#0369a1")

    # ---- Row 0: Joint 1 Sanded Telescope Splice + Alteco ----
    # S1
    ax = axes[0, 0]
    ax.add_patch(Rectangle((0.8, 2.7), 3.0, 0.9, fc="#bae6fd", ec="#0284c7", lw=1.6))
    ax.add_patch(Rectangle((3.8, 2.72), 2.0, 0.86, fc="#7dd3fc", ec="#0369a1", lw=1.5, hatch="..."))
    ax.add_patch(Rectangle((6.5, 2.68), 2.7, 0.94, fc="#fef08a", ec="#ca8a04", lw=1.6))
    ax.text(5.0, 1.1, "Sand 3-4 cm end (no slit needed\nif it slides cleanly inside!)", ha="center", fontsize=8.2, fontweight="bold")
    # S2
    ax = axes[0, 1]
    ax.add_patch(Rectangle((0.8, 2.7), 3.2, 0.9, fc="#bae6fd", ec="#0284c7", lw=1.6))
    ax.add_patch(Rectangle((4.0, 2.78), 2.3, 0.74, fc="#7dd3fc", ec="#0369a1", lw=1.2))
    ax.add_patch(Rectangle((4.0, 2.66), 5.0, 0.98, fc="#fef08a", ec="#ca8a04", lw=1.6, alpha=0.8))
    ax.text(5.0, 1.1, "Slide 3-4 cm straight inside\nnext straw (180° straight!)", ha="center", fontsize=8.3, fontweight="bold")
    # S3
    ax = axes[0, 2]
    ax.add_patch(Rectangle((0.8, 2.7), 3.2, 0.9, fc="#bae6fd", ec="#0284c7", lw=1.6))
    ax.add_patch(Rectangle((4.0, 2.66), 5.0, 0.98, fc="#fef08a", ec="#ca8a04", lw=1.6))
    ax.add_patch(Rectangle((3.85, 2.55), 0.32, 1.2, fc="#f59e0b", ec="#b45309", lw=1.3))
    ax.text(5.0, 1.1, "Drip Alteco inside seam (cold!)\n+ thin hot-glue outer ring", ha="center", fontsize=8.2, fontweight="bold")

    # ---- Row 1: Joint 2 Collar + T-Joint ----
    ax = axes[1, 0]
    ax.add_patch(Rectangle((1.0, 1.6), 8.0, 0.9, fc="#bae6fd", ec="#0284c7", lw=1.6))
    ax.add_patch(Rectangle((4.0, 1.48), 2.0, 1.14, fc="#bbf7d0", ec="#15803d", lw=1.8))
    ax.text(5.0, 4.1, "Snap 1.5 cm split collar\naround chord at station mark", ha="center", fontsize=8.5, fontweight="bold", color="#15803d")
    ax = axes[1, 1]
    ax.add_patch(Rectangle((1.0, 1.6), 8.0, 0.9, fc="#bae6fd", ec="#0284c7", lw=1.6))
    ax.add_patch(Rectangle((4.0, 1.48), 2.0, 1.14, fc="#bbf7d0", ec="#15803d", lw=1.8))
    ax.add_patch(Rectangle((4.55, 2.62), 0.9, 2.6, fc="#fecaca", ec="#dc2626", lw=1.6))
    ax.text(5.0, 0.7, "U-notch vertical end & seat at 90°", ha="center", fontsize=8.4, fontweight="bold")
    ax = axes[1, 2]
    ax.add_patch(Rectangle((1.0, 1.6), 8.0, 0.9, fc="#bae6fd", ec="#0284c7", lw=1.6))
    ax.add_patch(Rectangle((4.0, 1.48), 2.0, 1.14, fc="#bbf7d0", ec="#15803d", lw=1.8))
    ax.add_patch(Rectangle((4.55, 2.62), 0.9, 2.6, fc="#fecaca", ec="#dc2626", lw=1.6))
    ax.add_patch(Circle((4.48, 2.72), 0.23, fc="#f59e0b", ec="#b45309"))
    ax.add_patch(Circle((5.52, 2.72), 0.23, fc="#f59e0b", ec="#b45309"))
    ax.text(5.0, 0.7, "Add 2 pea-sized glue beads on sides", ha="center", fontsize=8.4, fontweight="bold")

    # ---- Row 2: Joint 3 Mid-Height K-Node ----
    ax = axes[2, 0]
    ax.add_patch(Rectangle((2.5, 0.6), 0.9, 4.8, fc="#bae6fd", ec="#0284c7", lw=1.6))
    ax.add_patch(Rectangle((2.38, 2.2), 1.14, 1.6, fc="#bbf7d0", ec="#15803d", lw=1.8))
    ax.text(6.3, 3.0, "Snap 1.8 cm K-collar\nat exact 7.5 cm midpoint\non continuous vertical", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#15803d")
    ax = axes[2, 1]
    ax.add_patch(Rectangle((2.2, 0.6), 0.9, 4.8, fc="#bae6fd", ec="#0284c7", lw=1.6))
    ax.add_patch(Rectangle((2.08, 2.2), 1.14, 1.6, fc="#bbf7d0", ec="#15803d", lw=1.8))
    ax.add_patch(Polygon([(3.22, 3.1), (3.22, 3.7), (7.5, 5.2), (7.9, 4.7)], fc="#fecaca", ec="#dc2626", lw=1.5))
    ax.add_patch(Polygon([(3.22, 2.9), (3.22, 2.3), (7.5, 0.8), (7.9, 1.3)], fc="#cbd5e1", ec="#475569", lw=1.5))
    ax.text(6.6, 3.0, "~41° bevel + notch;\nseat side-by-side\non K-collar", ha="center", va="center", fontsize=8.2, fontweight="bold")
    ax = axes[2, 2]
    ax.add_patch(Rectangle((2.2, 0.6), 0.9, 4.8, fc="#bae6fd", ec="#0284c7", lw=1.6))
    ax.add_patch(Rectangle((2.08, 2.2), 1.14, 1.6, fc="#bbf7d0", ec="#15803d", lw=1.8))
    ax.add_patch(Polygon([(3.22, 3.1), (3.22, 3.7), (7.5, 5.2), (7.9, 4.7)], fc="#fecaca", ec="#dc2626", lw=1.5))
    ax.add_patch(Polygon([(3.22, 2.9), (3.22, 2.3), (7.5, 0.8), (7.9, 1.3)], fc="#cbd5e1", ec="#475569", lw=1.5))
    for gy in (3.75, 3.0, 2.25):
        ax.add_patch(Circle((3.32, gy), 0.22, fc="#f59e0b", ec="#b45309"))
    ax.text(6.6, 3.0, "Lock 3 pockets flat\non wax paper jig", ha="center", va="center", fontsize=8.4, fontweight="bold")

    # ---- Row 3: Joint 4 End-Bearing Heel ----
    ax = axes[3, 0]
    ax.add_patch(Rectangle((0.6, 0.6), 4.0, 1.1, fc="#fef3c7", ec="#b45309", lw=1.4))
    ax.add_patch(Rectangle((1.0, 1.72), 7.8, 0.85, fc="#bae6fd", ec="#0284c7", lw=1.6))
    ax.add_patch(Rectangle((3.4, 1.62), 1.9, 1.05, fc="#bbf7d0", ec="#15803d", lw=1.8))
    ax.text(5.2, 4.1, "Leave 3 cm flat shoe past x=0;\nsnap 2 cm collar (flat bottom!)", ha="center", fontsize=8.3, fontweight="bold", color="#15803d")
    ax = axes[3, 1]
    ax.add_patch(Rectangle((0.6, 0.6), 4.0, 1.1, fc="#fef3c7", ec="#b45309", lw=1.4))
    ax.add_patch(Rectangle((1.0, 1.72), 7.8, 0.85, fc="#bae6fd", ec="#0284c7", lw=1.6))
    ax.add_patch(Rectangle((3.4, 1.62), 1.9, 1.05, fc="#bbf7d0", ec="#15803d", lw=1.8))
    ax.add_patch(Polygon([(4.1, 2.68), (5.0, 2.68), (7.3, 5.2), (6.4, 5.2)], fc="#fecaca", ec="#dc2626", lw=1.6))
    ax.text(5.5, 0.9, "Seat 60° beveled end post ON TOP", ha="center", fontsize=8.3, fontweight="bold")
    ax = axes[3, 2]
    ax.add_patch(Rectangle((0.6, 0.6), 4.0, 1.1, fc="#fef3c7", ec="#b45309", lw=1.4))
    ax.add_patch(Rectangle((1.0, 1.72), 7.8, 0.85, fc="#bae6fd", ec="#0284c7", lw=1.6))
    ax.add_patch(Rectangle((3.4, 1.62), 1.9, 1.05, fc="#bbf7d0", ec="#15803d", lw=1.8))
    ax.add_patch(Polygon([(4.1, 2.68), (5.0, 2.68), (7.3, 5.2), (6.4, 5.2)], fc="#fecaca", ec="#dc2626", lw=1.6))
    ax.add_patch(Circle((4.05, 2.75), 0.22, fc="#f59e0b", ec="#b45309"))
    ax.add_patch(Circle((5.08, 2.75), 0.24, fc="#f59e0b", ec="#b45309"))
    ax.text(5.5, 0.9, "Glue upper pocket; keep base flat", ha="center", fontsize=8.3, fontweight="bold")

    # ---- Row 4: Joint 5 3D Corner & Deck ----
    ax = axes[4, 0]
    ax.add_patch(Rectangle((1.5, 1.4), 7.0, 0.7, fc="#bae6fd", ec="#0284c7", lw=1.5))
    ax.add_patch(Rectangle((1.5, 4.0), 7.0, 0.7, fc="#bae6fd", ec="#0284c7", lw=1.5))
    ax.text(5.0, 2.9, "Stand Side #1 & #2 upright\n10.0 cm apart (top plan view)", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#0369a1")
    ax = axes[4, 1]
    ax.add_patch(Rectangle((1.5, 1.4), 7.0, 0.7, fc="#bae6fd", ec="#0284c7", lw=1.5))
    ax.add_patch(Rectangle((1.5, 4.0), 7.0, 0.7, fc="#bae6fd", ec="#0284c7", lw=1.5))
    ax.add_patch(Rectangle((2.5, 2.1), 0.75, 1.9, fc="#7dd3fc", ec="#0284c7", lw=1.5))
    ax.add_patch(Rectangle((6.8, 2.1), 0.75, 1.9, fc="#7dd3fc", ec="#0284c7", lw=1.5))
    ax.text(5.0, 0.7, "Glue 10 cm cross-beams & top struts", ha="center", fontsize=8.3, fontweight="bold")
    ax = axes[4, 2]
    ax.add_patch(Rectangle((1.5, 1.4), 7.0, 0.7, fc="#bae6fd", ec="#0284c7", lw=1.5))
    ax.add_patch(Rectangle((1.5, 4.0), 7.0, 0.7, fc="#bae6fd", ec="#0284c7", lw=1.5))
    ax.add_patch(Rectangle((2.5, 2.1), 0.75, 1.9, fc="#7dd3fc", ec="#0284c7", lw=1.5))
    ax.add_patch(Rectangle((6.8, 2.1), 0.75, 1.9, fc="#7dd3fc", ec="#0284c7", lw=1.5))
    ax.plot([3.2, 6.8], [2.1, 4.0], color="#10b981", lw=4.5)
    ax.add_patch(Rectangle((1.7, 2.2), 6.6, 1.7, fc="#fde68a", ec="#d97706", lw=1.2, alpha=0.55))
    ax.text(5.0, 0.7, "Add 13.2 cm sway braces + flat deck", ha="center", fontsize=8.3, fontweight="bold")

    fig.tight_layout(rect=[0.13, 0.01, 1.0, 0.96])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight", dpi=165)
    plt.close(fig)


def make_high_pole_piers_chart(out_path: Path) -> None:
    """Create a crisp visual blueprint + cut list for the 2x 15 cm Easy-Build Straw Support Piers."""
    fig = plt.figure(figsize=(14.0, 8.2), dpi=180)
    fig.patch.set_facecolor("#ffffff")
    fig.suptitle(
        "ENGR002 Easy-Build 15 cm Support Piers — 12 cm Base + L-Corner Anti-Slip Cradle (Zero Glue to Bridge)",
        fontsize=13.2,
        fontweight="bold",
        y=0.97,
    )
    gs = fig.add_gridspec(2, 2, hspace=0.28, wspace=0.22, height_ratios=[1.2, 1.0])

    # Panel 1 (Top Left): Side View of Bridge resting freely on two 15 cm Piers (51.05 cm clear air gap)
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.axhline(-15.0, color="#334155", lw=2.5)
    ax1.fill_between([-15, 67], [-16.6, -16.6], [-15.0, -15.0], color="#e2e8f0")
    dx = 52.0 / 6.0
    xs = [i * dx for i in range(7)]
    ax1.plot([-3.5, 55.5], [0.0, 0.0], color="#0284c7", lw=3.2)
    ax1.plot([xs[1], xs[5]], [15.0, 15.0], color="#dc2626", lw=3.0)
    ax1.plot([0.0, xs[1]], [0.0, 15.0], color="#dc2626", lw=2.6)
    ax1.plot([52.0, xs[5]], [0.0, 15.0], color="#dc2626", lw=2.6)
    for i in range(1, 6):
        ax1.plot([xs[i], xs[i]], [0.0, 15.0], color="#2563eb", lw=1.8)
    for p_in, p_top_out, p_bot_out, p_d, stop_x in [
        (0.1, -4.9, -11.9, -6.9, -4.35),
        (51.9, 56.9, 63.9, 58.9, 56.35),
    ]:
        ax1.plot([p_bot_out, p_in], [-15.0, -15.0], color="#475569", lw=2.8)
        ax1.plot([p_top_out, p_in], [-0.75, -0.75], color="#d97706", lw=3.2)
        ax1.plot([p_in, p_in], [-15.0, -0.75], color="#0f766e", lw=2.8)
        ax1.plot([p_bot_out, p_top_out], [-15.0, -0.75], color="#dc2626", lw=2.8)
        ax1.plot([p_d, p_in], [-15.0, -2.75], color="#f97316", lw=2.4)
        # Green L-border + outer corner stop silhouette
        ax1.plot([p_top_out, p_in], [-0.05, -0.05], color="#16a34a", lw=2.6)
        ax1.add_patch(Circle((stop_x, 0.0), 0.42, fc="#22c55e", ec="#15803d", lw=1.0, zorder=5))
    ax1.annotate("", xy=(51.9, -10.8), xytext=(0.1, -10.8),
                 arrowprops=dict(arrowstyle="<->", color="#15803d", lw=2.0))
    ax1.text(26.0, -9.8, "51.0+ cm CLEAR AIR GAP\n(>= 50.0 cm everywhere + heels over poles!)",
             ha="center", va="bottom", fontsize=8.2, fontweight="bold", color="#15803d",
             bbox=dict(boxstyle="round,pad=0.25", fc="#dcfce7", ec="#16a34a"))
    ax1.annotate("", xy=(-13.2, -0.75), xytext=(-13.2, -15.0),
                 arrowprops=dict(arrowstyle="<->", color="#0f172a", lw=1.6))
    ax1.text(-13.8, -7.9, "15 cm\nHigh", ha="right", va="center", fontsize=8.3, fontweight="bold")
    ax1.set_title("1. Side View: 12 cm Base + End Heels Sit Straight Over Poles", fontsize=10.3, fontweight="bold")
    ax1.set_xlim(-17.8, 67.0)
    ax1.set_ylim(-18.0, 17.5)
    ax1.set_aspect("equal")
    ax1.axis("off")

    # Panel 2 (Top Right): Front View showing wide 15 cm base + open 8 cm gate + side guides
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.axhline(-15.0, color="#334155", lw=2.5)
    ax2.fill_between([-11, 11], [-16.5, -16.5], [-15.0, -15.0], color="#e2e8f0")
    ax2.add_patch(Rectangle((-5.0, 0.0), 10.0, 15.0, fc="#dbeafe", ec="#2563eb", lw=1.6, alpha=0.55))
    ax2.text(0.0, 7.6, "Bridge End (10.0 cm c/c)\nRESTS FREELY IN L-POCKET", ha="center", va="center",
             fontsize=8.3, fontweight="bold", color="#1e40af")
    ax2.plot([-5.90, -5.90], [-0.55, 0.38], color="#16a34a", lw=3.6)
    ax2.plot([5.90, 5.90], [-0.55, 0.38], color="#16a34a", lw=3.6)
    ax2.plot([-5.52, -3.95], [0.05, 0.05], color="#22c55e", lw=3.6)
    ax2.plot([3.95, 5.52], [0.05, 0.05], color="#22c55e", lw=3.6)
    ax2.text(0.0, 1.45, "Side Borders + Corner Stops (8 cm center open for 500g cart!)", ha="center", va="bottom",
             fontsize=7.5, fontweight="bold", color="#15803d",
             bbox=dict(boxstyle="round,pad=0.18", fc="#f0fdf4", ec="#16a34a", lw=0.8, alpha=0.92))
    ax2.plot([-7.5, 7.5], [-14.25, -14.25], color="#0284c7", lw=3.6)
    ax2.plot([-5.12, 5.12], [-0.75, -0.75], color="#d97706", lw=3.4)
    ax2.plot([-5.5, -5.5], [-15.0, -0.75], color="#dc2626", lw=3.2)
    ax2.plot([5.5, 5.5], [-15.0, -0.75], color="#dc2626", lw=3.2)
    ax2.plot([-5.5, 5.5], [-13.0, -4.5], color="#f97316", lw=2.6)
    ax2.annotate("", xy=(7.5, -16.1), xytext=(-7.5, -16.1),
                 arrowprops=dict(arrowstyle="<->", color="#0f172a", lw=1.6))
    ax2.text(0.0, -17.1, "15.0 cm Wide Anti-Tip Bars (Glued ON TOP of Flat Feet!)", ha="center", va="top", fontsize=8.0, fontweight="bold")
    ax2.set_title("2. Front View: Offset Sway Brace + Flat Foot + L-Cradle Top", fontsize=10.3, fontweight="bold")
    ax2.set_xlim(-11.5, 11.5)
    ax2.set_ylim(-19.5, 17.0)
    ax2.set_aspect("equal")
    ax2.axis("off")

    # Panel 3 (Bottom Left): Cut List per 15 cm Pier (~8-9 Straws of 23-25 cm)
    ax3 = fig.add_subplot(gs[1, 0])
    cut_txt = (
        "CUT LIST PER 15 CM PIER (~8-9 Straws of 23-25 cm Each!)\n"
        "Max 2 straws per joint • Zero splices • L-Corner Pocket\n\n"
        "• Step 1 (Build 2 Stacked Flat Side A-Frames):\n"
        "    2× 14.3 cm vertical poles   |  2× 15.9 cm outer sloped poles\n"
        "    2×  5.0 cm top cradle caps  |  2× 12.0 cm anti-tip bottom feet\n"
        "    2× 14.1 cm offset diagonals (x=-6.9 up to 2 cm below top)\n"
        "• Step 2 (Connect 11 cm Apart — Both Surfaces Flat):\n"
        "    2× 15.0 cm wide cross-bars  |  2× 10.2 cm flush top rungs\n"
        "• Step 3 (Sway Brace + Horizontal L-Corner Cradle):\n"
        "    1× 13.9 cm cross diagonal   |  2×  5.0 cm side borders\n"
        "    2×  1.6 cm corner stops (leave 7.9 cm gate open!)"
    )
    ax3.text(0.02, 0.94, cut_txt, va="top", fontsize=8.5, family="monospace",
             bbox=dict(boxstyle="round,pad=0.45", fc="#f8fafc", ec="#94a3b8", lw=1.3))
    ax3.set_title("3. Cut List (~8-9 Straws/Pier, Zero Splices Needed!)", fontsize=10.3, fontweight="bold")
    ax3.axis("off")

    # Panel 4 (Bottom Right): Why Upgraded 12 cm Base + L-Cradle Wins
    ax4 = fig.add_subplot(gs[1, 1])
    rules_txt = (
        "WHY THIS UPGRADED STAND WORKS FOR THE EXAM:\n\n"
        "1. SUPPORTS END HINGES + 3.5 CM SHOE TAILS CLEANLY:\n"
        "   5.0 cm top cradle puts your 60° end-post corners directly over\n"
        "   the vertical poles while keeping a >= 51.0 cm clear air gap.\n\n"
        "2. 12 x 15 CM FOOT + FLAT TABLE CONTACT = NO TIPPING:\n"
        "   Gluing 15 cm cross-bars ON TOP of A-frame feet keeps table contact\n"
        "   flat; stacked wax-paper glue-up makes all 4 legs identical height.\n\n"
        "3. HORIZONTAL L-CORNER BORDERS STOP ALL SLIPPING:\n"
        "   Leave 1–2 mm paper-shim gap + open 8 cm gate; bridge lifts free!"
    )
    ax4.text(0.02, 0.94, rules_txt, va="top", fontsize=8.8,
             bbox=dict(boxstyle="round,pad=0.48", fc="#ecfdf5", ec="#16a34a", lw=1.3))
    ax4.set_title("4. Trim Extra 4.5 -> 3.5 cm Overhang? Yes (Keep 3.5 cm Both Ends!)", fontsize=10.3, fontweight="bold")
    ax4.axis("off")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight", dpi=180)
    plt.close(fig)


def make_stand_corners_cradle_chart(out_path: Path) -> None:
    """Create a 4-panel close-up fabrication chart showing HOW to connect every corner on the 15 cm stands & L-cradle."""
    fig = plt.figure(figsize=(14.5, 9.8), dpi=180)
    fig.patch.set_facecolor("#ffffff")
    fig.suptitle(
        "Visual Corner Guide: How to Connect Every Joint on Your 15 cm Stands & L-Corner Cradle",
        fontsize=13.8,
        fontweight="bold",
        y=0.975,
    )
    gs = fig.add_gridspec(2, 2, hspace=0.30, wspace=0.20, height_ratios=[1.0, 1.15])

    # ---- Panel 1 (Top Left): A-Frame Corner Techniques (U-Notch + Sand + Stacked Flat) ----
    ax1 = fig.add_subplot(gs[0, 0])
    # Sub-panel A: 90 deg corner
    ax1.add_patch(FancyBboxPatch((0.2, 1.5), 4.5, 4.6, boxstyle="round,pad=0.1", fc="#f8fafc", ec="#94a3b8", lw=1.2))
    ax1.add_patch(Rectangle((0.6, 4.7), 3.6, 0.72, fc="#bae6fd", ec="#0284c7", lw=1.6))
    ax1.add_patch(Rectangle((2.8, 1.85), 0.72, 2.85, fc="#fecaca", ec="#dc2626", lw=1.6))
    ax1.add_patch(Rectangle((2.55, 4.68), 1.2, 0.16, fc="#fde047", ec="#ca8a04", lw=0.8, hatch="///"))
    ax1.add_patch(Circle((2.70, 4.55), 0.21, fc="#f59e0b", ec="#b45309", zorder=5))
    ax1.add_patch(Circle((3.62, 4.55), 0.21, fc="#f59e0b", ec="#b45309", zorder=5))
    ax1.text(2.45, 5.75, "A. 90° Pole-to-Cap Corner", ha="center", va="center", fontsize=8.6, fontweight="bold", color="#0f172a")
    ax1.text(1.55, 3.0, "1. Sand 140-grit\n2. 3 mm U-notch\n3. 2 hot-glue beads", ha="center", va="center", fontsize=7.8, fontweight="bold", color="#334155")

    # Sub-panel B: Sloped leg bevel + Offset diag
    ax1.add_patch(FancyBboxPatch((5.1, 1.5), 4.7, 4.6, boxstyle="round,pad=0.1", fc="#f8fafc", ec="#94a3b8", lw=1.2))
    ax1.add_patch(Rectangle((5.4, 2.1), 4.1, 0.70, fc="#cbd5e1", ec="#475569", lw=1.6))
    ax1.add_patch(Polygon([(5.75, 2.80), (6.52, 2.80), (7.65, 5.4), (6.92, 5.4)], fc="#fecaca", ec="#dc2626", lw=1.5))
    ax1.add_patch(Polygon([(7.65, 2.80), (8.35, 2.80), (9.35, 5.0), (8.65, 5.0)], fc="#fed7aa", ec="#ea580c", lw=1.5))
    ax1.add_patch(Circle((5.72, 2.88), 0.18, fc="#f59e0b", ec="#b45309", zorder=5))
    ax1.add_patch(Circle((6.56, 2.88), 0.18, fc="#f59e0b", ec="#b45309", zorder=5))
    ax1.add_patch(Circle((7.62, 2.88), 0.18, fc="#f59e0b", ec="#b45309", zorder=5))
    ax1.text(7.45, 5.75, "B. Sloped Leg + Offset Brace", ha="center", va="center", fontsize=8.6, fontweight="bold", color="#0f172a")
    ax1.annotate("2 cm offset\n(MAX 2/joint!)", xy=(7.85, 3.25), xytext=(8.72, 2.90),
                 ha="center", fontsize=7.1, fontweight="bold", color="#c2410c",
                 arrowprops=dict(arrowstyle="->", color="#c2410c", lw=1.1))

    # Bottom trick strip
    ax1.add_patch(FancyBboxPatch((0.2, 0.15), 9.6, 1.05, boxstyle="round,pad=0.08", fc="#ecfdf5", ec="#16a34a", lw=1.2))
    ax1.text(5.0, 0.67, "PRO TRICK: Glue A-Frame #2 stacked ON TOP of #1 (wax paper between)\nso all 4 stand legs finish identical height with zero wobble!",
             ha="center", va="center", fontsize=7.6, fontweight="bold", color="#166534")
    ax1.set_title("1. Step 1 Corners: Sand + Notch/Bevel + Double Hot-Glue", fontsize=10.2, fontweight="bold")
    ax1.set_xlim(0, 10)
    ax1.set_ylim(0, 6.4)
    ax1.axis("off")

    # ---- Panel 2 (Top Right): Keep Table Bottom & Bearing Top 100% Flat! ----
    ax2 = fig.add_subplot(gs[0, 1])
    # Left = WRONG
    ax2.add_patch(FancyBboxPatch((0.15, 0.25), 4.55, 5.75, boxstyle="round,pad=0.1", fc="#fef2f2", ec="#ef4444", lw=1.3))
    ax2.text(2.42, 5.62, "AVOID: Bumpy / Rocking", ha="center", va="center", fontsize=8.8, fontweight="bold", color="#b91c1c")
    ax2.add_patch(Rectangle((0.9, 3.9), 0.6, 1.1, fc="#fca5a5", ec="#dc2626", lw=1.4))
    ax2.add_patch(Rectangle((3.4, 3.9), 0.6, 1.1, fc="#fca5a5", ec="#dc2626", lw=1.4))
    ax2.add_patch(Rectangle((0.7, 4.65), 3.5, 0.45, fc="#fdba74", ec="#c2410c", lw=1.4))
    ax2.text(2.42, 3.38, "Rail ON TOP -> bump tilts bridge!", ha="center", va="center", fontsize=7.1, fontweight="bold", color="#991b1b")
    ax2.axhline(1.05, color="#334155", lw=2.0)
    ax2.add_patch(Circle((1.2, 1.30), 0.25, fc="#7dd3fc", ec="#0284c7", lw=1.3))
    ax2.add_patch(Circle((3.7, 1.30), 0.25, fc="#7dd3fc", ec="#0284c7", lw=1.3))
    ax2.add_patch(Rectangle((0.8, 1.55), 3.3, 0.45, fc="#cbd5e1", ec="#475569", lw=1.3))
    ax2.text(2.42, 0.62, "Bar UNDER legs -> stand rocks!", ha="center", va="center", fontsize=7.1, fontweight="bold", color="#991b1b")

    # Right = BEST
    ax2.add_patch(FancyBboxPatch((5.05, 0.25), 4.80, 5.75, boxstyle="round,pad=0.1", fc="#f0fdf4", ec="#16a34a", lw=1.5))
    ax2.text(7.45, 5.62, "BEST: Flush Top & Flat Feet!", ha="center", va="center", fontsize=8.8, fontweight="bold", color="#15803d")
    ax2.add_patch(Rectangle((5.7, 3.85), 0.65, 1.25, fc="#bae6fd", ec="#0284c7", lw=1.5))
    ax2.add_patch(Rectangle((8.55, 3.85), 0.65, 1.25, fc="#bae6fd", ec="#0284c7", lw=1.5))
    ax2.add_patch(Rectangle((6.35, 4.50), 2.20, 0.60, fc="#fde68a", ec="#d97706", lw=1.5))
    ax2.plot([5.4, 9.5], [5.13, 5.13], color="#16a34a", lw=2.2, ls="--")
    ax2.add_patch(Circle((6.35, 4.80), 0.16, fc="#f59e0b", ec="#b45309", zorder=5))
    ax2.add_patch(Circle((8.55, 4.80), 0.16, fc="#f59e0b", ec="#b45309", zorder=5))
    ax2.text(7.45, 3.38, "10.2 cm rung U-notched FLUSH\n-> 100% level bearing plane!", ha="center", va="center", fontsize=7.1, fontweight="bold", color="#166534")
    ax2.axhline(1.05, color="#334155", lw=2.2)
    ax2.add_patch(Circle((6.1, 1.30), 0.25, fc="#cbd5e1", ec="#475569", lw=1.4))
    ax2.add_patch(Circle((8.8, 1.30), 0.25, fc="#cbd5e1", ec="#475569", lw=1.4))
    ax2.add_patch(Rectangle((5.35, 1.55), 4.2, 0.48, fc="#7dd3fc", ec="#0284c7", lw=1.5))
    ax2.add_patch(Circle((5.85, 1.55), 0.14, fc="#f59e0b", ec="#b45309", zorder=5))
    ax2.add_patch(Circle((9.05, 1.55), 0.14, fc="#f59e0b", ec="#b45309", zorder=5))
    ax2.text(7.45, 0.62, "15 cm bar glued ON TOP of feet\n-> flat A-frame soles grip table!", ha="center", va="center", fontsize=7.1, fontweight="bold", color="#166534")

    ax2.set_title("2. Step 2 Cross-Bars: Flush Top Rungs + Flat Table Feet", fontsize=10.2, fontweight="bold")
    ax2.set_xlim(0, 10)
    ax2.set_ylim(0, 6.4)
    ax2.axis("off")

    # ---- Panel 3 (Bottom Left): Top-Down Aerial Plan of L-Corner Pocket ----
    ax3 = fig.add_subplot(gs[1, 0])
    ax3.add_patch(Rectangle((-4.9, -5.875), 5.0, 0.75, fc="#e0f2fe", ec="#0284c7", lw=1.3))
    ax3.add_patch(Rectangle((-4.9, 5.125), 5.0, 0.75, fc="#e0f2fe", ec="#0284c7", lw=1.3))
    ax3.add_patch(Rectangle((-3.975, -5.125), 0.75, 10.25, fc="#fef3c7", ec="#d97706", lw=1.2))
    ax3.add_patch(Rectangle((-1.175, -5.125), 0.75, 10.25, fc="#fef3c7", ec="#d97706", lw=1.2))

    # Inner vertical pole span line kept neatly inside the bridge height
    ax3.plot([0.1, 0.1], [-6.45, 6.45], color="#0f766e", lw=1.6, ls=":")
    ax3.text(1.7, 0.0, "51.0+ cm\nOpen Air Gap\n(-> Right Stand)", ha="center", va="center",
             fontsize=7.6, fontweight="bold", color="#0f766e",
             bbox=dict(boxstyle="round,pad=0.22", fc="#f0fdfa", ec="#0f766e", lw=0.8))

    # Bridge bottom chords + deck coming from the right
    ax3.add_patch(Rectangle((-3.5, -4.55), 6.5, 9.10, fc="#fde68a", ec="#b45309", lw=1.0, alpha=0.40))
    ax3.add_patch(Rectangle((-3.5, -5.375), 6.5, 0.75, fc="#93c5fd", ec="#2563eb", lw=1.5, alpha=0.72))
    ax3.add_patch(Rectangle((-3.5, 4.625), 6.5, 0.75, fc="#93c5fd", ec="#2563eb", lw=1.5, alpha=0.72))
    ax3.add_patch(Circle((0.0, -5.0), 0.42, fc="#ef4444", ec="#991b1b", lw=1.3, zorder=6))
    ax3.add_patch(Circle((0.0, 5.0), 0.42, fc="#ef4444", ec="#991b1b", lw=1.3, zorder=6))
    ax3.annotate("60° End-Post Heel\n(over vertical pole!)", xy=(0.0, 5.0), xytext=(1.75, 2.75),
                 ha="center", fontsize=7.4, fontweight="bold", color="#991b1b",
                 arrowprops=dict(arrowstyle="->", color="#991b1b", lw=1.3))

    # Yellow 1.5 mm Paper Shim Gaps
    ax3.add_patch(Rectangle((-3.6, 5.38), 3.7, 0.14, fc="#fde047", ec="#eab308", lw=0.6))
    ax3.add_patch(Rectangle((-3.6, -5.52), 3.7, 0.14, fc="#fde047", ec="#eab308", lw=0.6))
    ax3.add_patch(Rectangle((-3.97, 4.55), 0.15, 0.85, fc="#fde047", ec="#eab308", lw=0.6))
    ax3.add_patch(Rectangle((-3.97, -5.40), 0.15, 0.85, fc="#fde047", ec="#eab308", lw=0.6))

    # GREEN HORIZONTAL L-CORNER BORDERS
    ax3.add_patch(Rectangle((-4.9, 5.525), 5.0, 0.75, fc="#86efac", ec="#15803d", lw=1.8, zorder=7))
    ax3.add_patch(Rectangle((-4.9, -6.275), 5.0, 0.75, fc="#86efac", ec="#15803d", lw=1.8, zorder=7))
    ax3.add_patch(Rectangle((-4.725, 3.95), 0.75, 1.57, fc="#4ade80", ec="#15803d", lw=1.8, zorder=8))
    ax3.add_patch(Rectangle((-4.725, -5.52), 0.75, 1.57, fc="#4ade80", ec="#15803d", lw=1.8, zorder=8))

    for gx, gy in [(-4.3, 6.32), (-2.4, 6.32), (-0.5, 6.32), (-4.3, -6.32), (-2.4, -6.32), (-0.5, -6.32),
                   (-4.72, 5.52), (-4.72, -5.52), (-4.75, 4.65), (-4.75, -4.65)]:
        ax3.add_patch(Circle((gx, gy), 0.18, fc="#f59e0b", ec="#b45309", zorder=9))

    ax3.annotate("", xy=(-5.6, 3.90), xytext=(-5.6, -3.90),
                 arrowprops=dict(arrowstyle="<->", color="#15803d", lw=2.0))
    ax3.text(-6.0, 0.0, "7.9 cm OPEN\nCART GATE\n(No middle bar!)", ha="right", va="center",
             fontsize=7.6, fontweight="bold", color="#15803d",
             bbox=dict(boxstyle="round,pad=0.22", fc="#dcfce7", ec="#16a34a"))
    ax3.text(-2.2, 6.90, "5.0 cm Side Border (glue OUTER seam only!)", ha="center", va="bottom",
             fontsize=7.8, fontweight="bold", color="#166534")
    ax3.text(-2.2, -6.90, "1.5 mm Paper Shim inside -> zero pinching, lifts free!", ha="center", va="top",
             fontsize=7.8, fontweight="bold", color="#b45309")

    ax3.set_title("3. Top-Down View: L-Corner Drop-In Cradle", fontsize=10.2, fontweight="bold")
    ax3.set_xlim(-10.2, 4.0)
    ax3.set_ylim(-8.0, 8.0)
    ax3.set_aspect("equal")
    ax3.axis("off")

    # ---- Panel 4 (Bottom Right): Magnified 3D Corner Glue-Up Sequence ----
    ax4 = fig.add_subplot(gs[1, 1])
    ax4.add_patch(Polygon([(6.7, 1.0), (7.5, 1.0), (7.5, 3.6), (6.7, 3.6)], fc="#cbd5e1", ec="#475569", lw=1.6))
    ax4.add_patch(Polygon([(1.3, 1.0), (2.15, 1.0), (3.05, 3.6), (2.2, 3.6)], fc="#fecaca", ec="#dc2626", lw=1.6))
    ax4.add_patch(Polygon([(2.2, 3.4), (7.6, 3.4), (7.6, 4.1), (2.2, 4.1)], fc="#bae6fd", ec="#0284c7", lw=1.7))
    ax4.add_patch(Polygon([(5.0, 3.4), (5.8, 3.4), (4.4, 1.8), (3.6, 1.8)], fc="#fde68a", ec="#d97706", lw=1.6))
    ax4.add_patch(Polygon([(2.2, 4.12), (7.6, 4.12), (8.0, 4.78), (2.6, 4.78)], fc="#86efac", ec="#15803d", lw=1.9))
    ax4.add_patch(Polygon([(2.2, 4.10), (3.0, 4.10), (1.8, 2.75), (1.0, 2.75)], fc="#4ade80", ec="#15803d", lw=1.9))
    ax4.add_patch(Polygon([(3.2, 4.15), (7.2, 4.15), (6.9, 3.65), (2.9, 3.65)], fc="#93c5fd", ec="#2563eb", lw=1.4, ls="--", alpha=0.55))

    for gx, gy in [(6.75, 3.35), (7.45, 3.35), (2.85, 3.35), (5.05, 3.42),
                   (3.9, 4.78), (5.7, 4.78), (7.2, 4.78), (2.5, 4.12), (1.95, 3.35)]:
        ax4.add_patch(Circle((gx, gy), 0.14, fc="#f59e0b", ec="#b45309", zorder=9))

    ax4.annotate("Side Border lies FLAT\n(5 cm parallel seam!)", xy=(6.2, 4.75), xytext=(6.6, 5.70),
                 ha="center", fontsize=7.9, fontweight="bold", color="#15803d",
                 arrowprops=dict(arrowstyle="->", color="#15803d", lw=1.4))
    ax4.annotate("Horizontal Corner Stop\nbutts tight into Side Border\n(Locked L-Pocket!)", xy=(1.7, 3.4), xytext=(0.2, 5.30),
                 fontsize=7.8, fontweight="bold", color="#166534",
                 arrowprops=dict(arrowstyle="->", color="#166534", lw=1.4))

    step_box = (
        "5-STEP CRADLE GLUE SEQUENCE:\n"
        "1. Sand stand top & border straws (140-grit).\n"
        "2. Set bridge over 51+ cm gap + 1.5 mm paper shims.\n"
        "3. Glue 5 cm side borders on OUTER seams only.\n"
        "4. Glue 1.6 cm stops flat into L-corners.\n"
        "5. Pull paper & lift bridge out — ZERO sticking!"
    )
    ax4.text(5.15, 0.22, step_box, ha="left", va="bottom", fontsize=7.25,
             bbox=dict(boxstyle="round,pad=0.34", fc="#fffbeb", ec="#d97706", lw=1.2))
    ax4.set_title("4. Magnified L-Corner Pocket (Horizontal L-Joint)", fontsize=10.2, fontweight="bold")
    ax4.set_xlim(0, 10)
    ax4.set_ylim(0, 6.4)
    ax4.axis("off")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight", dpi=180)
    plt.close(fig)


def main() -> None:
    root = Path(__file__).resolve().parent
    payload = _extract_k_truss_assembly_steps()
    html = HTML_3D_GUIDE.replace("__K_TRUSS_JSON__", json.dumps(payload))

    out_html = root / "interactive" / "k_truss_build_guide_3d.html"
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html, encoding="utf-8")

    out_png = root / "build_guide" / "04_all_joints_3step_visual.png"
    make_all_joints_3step_chart(out_png)
    out_piers_png = root / "build_guide" / "06_high_pole_piers_guide.png"
    make_high_pole_piers_chart(out_piers_png)
    out_corners_png = root / "build_guide" / "07_stand_corners_and_cradle.png"
    make_stand_corners_cradle_chart(out_corners_png)
    print(f"Generated 3D Build & Joint Guide: {out_html} ({out_html.stat().st_size / 1024:.1f} KB)")
    print(f"Generated 3-Step All-Joints Chart: {out_png}")
    print(f"Generated High-Pole Piers Guide: {out_piers_png}")
    print(f"Generated Stand Corners & L-Cradle Guide: {out_corners_png}")


if __name__ == "__main__":
    main()
