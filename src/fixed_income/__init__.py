"""Fixed Income Bond Pricing, Curve Risk & Redington Immunization Toolkit."""

from .bond import Bond, BondAnalytics, analyze_bond, bond_price_from_ytm, yield_to_maturity
from .curve_risk import ZeroCurve, key_rate_durations, price_on_zero_curve, z_spread
from .immunization import ImmunizationResult, solve_redington_immunization
from .report import generate_html_report

__all__ = [
    "Bond",
    "BondAnalytics",
    "bond_price_from_ytm",
    "yield_to_maturity",
    "analyze_bond",
    "ZeroCurve",
    "price_on_zero_curve",
    "z_spread",
    "key_rate_durations",
    "ImmunizationResult",
    "solve_redington_immunization",
    "generate_html_report",
]
