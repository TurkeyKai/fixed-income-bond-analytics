"""Redington Asset-Liability Immunization solver and parallel shock stress test."""

from __future__ import annotations

from dataclasses import dataclass

from .bond import Bond, analyze_bond, bond_price_from_ytm


@dataclass
class ImmunizationResult:
    """Two-bond Redington immunization solution and rate-shock stress test."""

    liability_pv: float
    liability_mod_duration: float
    liability_convexity: float
    weight_short: float
    weight_long: float
    units_short: float
    units_long: float
    asset_pv: float
    asset_mod_duration: float
    asset_convexity: float
    is_redington_immunized: bool
    shock_surplus_bps: dict[int, float]


def solve_redington_immunization(
    liability_amount: float,
    liability_maturity: float,
    yield_rate: float,
    short_bond: Bond,
    long_bond: Bond,
) -> ImmunizationResult:
    """Construct a two-bond portfolio immunizing a single-sum liability against rate shifts.

    Satisfies Redington's three conditions:
      1. PV(Assets) == PV(Liability)
      2. Modified Duration(Assets) == Modified Duration(Liability)
      3. Convexity(Assets) > Convexity(Liability)
    """
    freq = short_bond.freq
    r_per = yield_rate / freq
    n_liab = liability_maturity * freq
    liab_pv = liability_amount / ((1.0 + r_per) ** n_liab)
    liab_mod_d = liability_maturity / (1.0 + r_per)
    liab_conv = (liability_maturity * (liability_maturity + 1.0 / freq)) / ((1.0 + r_per) ** 2)

    a_short = analyze_bond(short_bond, yield_rate)
    a_long = analyze_bond(long_bond, yield_rate)

    if not (a_short.modified_duration < liab_mod_d < a_long.modified_duration):
        raise ValueError("Liability duration must lie strictly between short and long bond durations.")

    w_long = (liab_mod_d - a_short.modified_duration) / (
        a_long.modified_duration - a_short.modified_duration
    )
    w_short = 1.0 - w_long

    units_short = (w_short * liab_pv) / a_short.price
    units_long = (w_long * liab_pv) / a_long.price
    asset_pv = units_short * a_short.price + units_long * a_long.price
    asset_mod_d = w_short * a_short.modified_duration + w_long * a_long.modified_duration
    asset_conv = w_short * a_short.convexity + w_long * a_long.convexity

    # Stress-test net surplus = PV(Assets) - PV(Liability) across parallel shocks
    shocks: dict[int, float] = {}
    for bps in (-200, -100, -50, 0, 50, 100, 200):
        y_sh = yield_rate + bps * 1e-4
        r_sh = y_sh / freq
        l_pv_sh = liability_amount / ((1.0 + r_sh) ** n_liab)
        a_pv_sh = (
            units_short * bond_price_from_ytm(short_bond, y_sh)
            + units_long * bond_price_from_ytm(long_bond, y_sh)
        )
        shocks[bps] = a_pv_sh - l_pv_sh

    return ImmunizationResult(
        liability_pv=liab_pv,
        liability_mod_duration=liab_mod_d,
        liability_convexity=liab_conv,
        weight_short=w_short,
        weight_long=w_long,
        units_short=units_short,
        units_long=units_long,
        asset_pv=asset_pv,
        asset_mod_duration=asset_mod_d,
        asset_convexity=asset_conv,
        is_redington_immunized=(asset_conv > liab_conv),
        shock_surplus_bps=shocks,
    )
