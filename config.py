"""Centralized physical parameters, project constraints, and material properties
for the ENGR002 Fall 2026 Straw Bridge Simulation Suite.

All structural calculations use strict SI units (meters, Newtons, Pascals, kg),
with helper conversion constants for reporting in cm, mm, grams, and MPa.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

G_ACCEL = 9.80665  # m/s^2

# ---------------------------------------------------------------------------
# Project Hard Constraints (ENGR002 Fall 2026 Brief)
# ---------------------------------------------------------------------------
MIN_CLEAR_SPAN_M = 0.500       # >= 50 cm clear span required
DESIGN_SPAN_M = 0.520          # 52.0 cm clear span between support centers
END_BEARING_EXT_M = 0.020      # 2.0 cm end bearing overhang each side (56 cm total)
MAX_BRIDGE_MASS_G = 150.0      # <= 150 g maximum allowed mass
MIN_DECK_WIDTH_M = 0.080       # >= 8 cm minimum deck width
DESIGN_WIDTH_M = 0.100         # 10.0 cm center-to-center truss width (~9.4 cm clear)
MAX_HEIGHT_ABOVE_DECK_M = 0.250  # <= 25 cm maximum height above deck level

# ---------------------------------------------------------------------------
# Moving Cart Load Specification
# ---------------------------------------------------------------------------
CART_MASS_G = 500.0
CART_LOAD_N = (CART_MASS_G / 1000.0) * G_ACCEL  # 4.903325 N total
CART_WHEELBASE_M = 0.080       # 8.0 cm front-to-rear axle spacing
CART_TRACK_WIDTH_M = 0.060     # 6.0 cm left-to-right wheel spacing
MOVING_LOAD_STEPS = 51         # 51 positions from x = 0 to x = DESIGN_SPAN_M

# ---------------------------------------------------------------------------
# Baseline Polypropylene Drinking Straw Properties (Calibrated Template)
# Update these fields once 10 physical straws are measured on a scale.
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class StrawSpec:
    name: str = "Calibrated Black PP Straw (7.5 mm OD, 3.3 kg @ 15 cm)"
    outer_diameter_m: float = 0.0075     # 7.5 mm (measured 0.7-0.8 cm)
    wall_thickness_m: float = 0.00025    # 0.25 mm (matches 12 g / 230 cm = 0.052 g/cm)
    youngs_modulus_pa: float = 1.85e9    # 1.85 GPa (calibrated from 3300 g @ 15 cm test)
    poissons_ratio: float = 0.40
    density_kg_m3: float = 910.0         # 0.91 g/cm^3
    effective_buckling_k: float = 1.0    # Conservative pinned-end buckling factor K=1.0
    local_yield_stress_pa: float = 20.0e6  # 20 MPa conservative local crimp/yield limit
    single_joint_tension_cap_n: float = 45.0  # Conservative glued straw joint capacity

    @property
    def inner_diameter_m(self) -> float:
        return self.outer_diameter_m - 2.0 * self.wall_thickness_m

    @property
    def area_m2(self) -> float:
        return (math.pi / 4.0) * (self.outer_diameter_m**2 - self.inner_diameter_m**2)

    @property
    def moment_of_inertia_m4(self) -> float:
        return (math.pi / 64.0) * (self.outer_diameter_m**4 - self.inner_diameter_m**4)

    @property
    def torsion_constant_m4(self) -> float:
        return 2.0 * self.moment_of_inertia_m4

    @property
    def shear_modulus_pa(self) -> float:
        return self.youngs_modulus_pa / (2.0 * (1.0 + self.poissons_ratio))

    @property
    def linear_mass_g_per_cm(self) -> float:
        # kg/m * 10 = g/cm
        return (self.density_kg_m3 * self.area_m2) * 10.0

    def euler_buckling_n(self, length_m: float, bundle_count: int = 1) -> float:
        """Critical Euler buckling load for `bundle_count` parallel straws.

        Note: Nested/bundled straws act independently in weak-axis bending unless
        continuously bonded along length; using linear `bundle_count * P_cr_single`
        is realistic and conservative compared to composite-section I scaling.
        """
        if length_m <= 0:
            return float("inf")
        p_single = (math.pi**2 * self.youngs_modulus_pa * self.moment_of_inertia_m4) / (
            (self.effective_buckling_k * length_m) ** 2
        )
        return bundle_count * p_single


STRAW = StrawSpec()

# ---------------------------------------------------------------------------
# Deck & Glue Mass Accounting
# ---------------------------------------------------------------------------
DECK_CARDBOARD_AREAL_MASS_G_M2 = 250.0  # Thin cereal-box / bristol card ~250 gsm
STRAW_OVERLAP_FACTOR = 1.10             # +10% length for nested/tabbed joint overlaps
GLUE_MASS_PER_JOINT_G = 0.45            # ~0.45 g glue per structural node


def estimate_deck_mass_g(
    span_m: float = DESIGN_SPAN_M + 2 * END_BEARING_EXT_M,
    width_m: float = DESIGN_WIDTH_M,
) -> float:
    """Mass of the continuous thin-cardboard rolling deck surface."""
    area_m2 = span_m * width_m
    return area_m2 * DECK_CARDBOARD_AREAL_MASS_G_M2
