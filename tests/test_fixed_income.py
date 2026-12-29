"""Unit tests for fixed-income-bond-analytics."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fixed_income import (
    Bond,
    ZeroCurve,
    analyze_bond,
    bond_price_from_ytm,
    generate_html_report,
    key_rate_durations,
    price_on_zero_curve,
    solve_redington_immunization,
    yield_to_maturity,
    z_spread,
)


class TestFixedIncome(unittest.TestCase):
    def test_par_bond_pricing_and_ytm_roundtrip(self) -> None:
        b = Bond("Par Bond", face=1000.0, coupon_rate=0.05, maturity_years=10.0, freq=2)
        self.assertAlmostEqual(bond_price_from_ytm(b, 0.05), 1000.0, places=8)
        ana = analyze_bond(b, ytm=0.062)
        self.assertAlmostEqual(yield_to_maturity(b, ana.price), 0.062, places=8)

    def test_dv01_matches_central_finite_difference(self) -> None:
        b = Bond("Corp 10Y", face=1000.0, coupon_rate=0.05, maturity_years=10.0, freq=2)
        ana = analyze_bond(b, ytm=0.062)
        p_up = bond_price_from_ytm(b, 0.062 + 1e-4)
        p_dn = bond_price_from_ytm(b, 0.062 - 1e-4)
        self.assertAlmostEqual(ana.dv01, 0.5 * (p_dn - p_up), places=3)

    def test_zero_coupon_macaulay_duration_equals_maturity(self) -> None:
        zcb = Bond("Zero 7Y", face=1000.0, coupon_rate=0.0, maturity_years=7.0, freq=2)
        ana = analyze_bond(zcb, ytm=0.045)
        self.assertAlmostEqual(ana.macaulay_duration, 7.0, places=6)
        self.assertGreater(ana.convexity, 0.0)

    def test_price_yield_inverse_monotonicity_and_positive_convexity(self) -> None:
        b = Bond("Treasury 15Y", face=1000.0, coupon_rate=0.045, maturity_years=15.0, freq=2)
        p_low = bond_price_from_ytm(b, 0.03)
        p_mid = bond_price_from_ytm(b, 0.05)
        p_high = bond_price_from_ytm(b, 0.07)
        self.assertGreater(p_low, p_mid)
        self.assertGreater(p_mid, p_high)
        # Strict convexity: midpoint price < average of symmetric yield shocks
        self.assertGreater(0.5 * (p_low + p_high), p_mid)

    def test_z_spread_and_krd_sum_equals_effective_duration(self) -> None:
        curve = ZeroCurve(
            maturities=(1.0, 2.0, 5.0, 10.0, 20.0, 30.0),
            spot_rates=(0.04, 0.041, 0.042, 0.044, 0.046, 0.046),
        )
        b = Bond("Corp 10Y", face=1000.0, coupon_rate=0.055, maturity_years=10.0, freq=2)
        true_z = 0.0125
        px = price_on_zero_curve(b, curve, spread=true_z)
        self.assertAlmostEqual(z_spread(b, px, curve), true_z, places=7)

        krds = key_rate_durations(b, curve, spread=true_z)
        dy = 1e-4
        eff_dur = (
            price_on_zero_curve(b, curve, spread=true_z - dy)
            - price_on_zero_curve(b, curve, spread=true_z + dy)
        ) / (2.0 * px * dy)
        self.assertAlmostEqual(sum(krds.values()), eff_dur, places=4)

    def test_redington_immunization_and_warm_svg_report(self) -> None:
        short_b = Bond("3Y", 1000.0, 0.04, 3.0, 2)
        long_b = Bond("15Y", 1000.0, 0.045, 15.0, 2)
        imm = solve_redington_immunization(1_000_000.0, 7.0, 0.045, short_b, long_b)

        self.assertTrue(imm.is_redington_immunized)
        self.assertAlmostEqual(imm.asset_pv, imm.liability_pv, places=4)
        self.assertAlmostEqual(imm.asset_mod_duration, imm.liability_mod_duration, places=6)
        self.assertGreater(imm.asset_convexity, imm.liability_convexity)
        self.assertGreater(imm.shock_surplus_bps[-200], 0.0)
        self.assertGreater(imm.shock_surplus_bps[200], 0.0)

        curve = ZeroCurve((2.0, 5.0, 10.0, 30.0), (0.04, 0.041, 0.044, 0.046))
        ana = analyze_bond(long_b, 0.045)
        krds = key_rate_durations(long_b, curve)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "fi.html"
            doc = generate_html_report(long_b, ana, 25.0, krds, imm, output_path=out)
            self.assertTrue(out.exists())
            self.assertIn("<svg", doc)

    def test_modified_macaulay_relation_and_coupon_duration_ordering(self) -> None:
        ytm = 0.055
        low_c = Bond("Low Coupon 10Y", 1000.0, 0.02, 10.0, 2)
        high_c = Bond("High Coupon 10Y", 1000.0, 0.08, 10.0, 2)
        a_low = analyze_bond(low_c, ytm=ytm)
        a_high = analyze_bond(high_c, ytm=ytm)
        self.assertAlmostEqual(a_low.modified_duration, a_low.macaulay_duration / (1.0 + ytm / 2.0), places=8)
        self.assertGreater(a_low.macaulay_duration, a_high.macaulay_duration)


if __name__ == "__main__":
    unittest.main()
