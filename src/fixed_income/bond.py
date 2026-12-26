"""Fixed-rate bond pricing, YTM solver, Duration, Convexity, and DV01."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Bond:
    """Fixed-coupon bullet bond."""

    name: str
    face: float
    coupon_rate: float
    maturity_years: float
    freq: int = 2  # Semiannual default (US Treasury / corporate convention)

    def cash_flows(self) -> list[tuple[float, float]]:
        """Return list of (time_in_years, cash_flow) pairs."""
        n_periods = max(1, int(round(self.maturity_years * self.freq)))
        cpn = self.face * (self.coupon_rate / self.freq)
        cfs: list[tuple[float, float]] = []
        for k in range(1, n_periods + 1):
            t = k / self.freq
            cf = cpn + (self.face if k == n_periods else 0.0)
            cfs.append((t, cf))
        return cfs


@dataclass(frozen=True)
class BondAnalytics:
    """Comprehensive bond risk metrics at a given yield."""

    price: float
    ytm: float
    macaulay_duration: float
    modified_duration: float
    convexity: float
    dv01: float


def bond_price_from_ytm(bond: Bond, ytm: float) -> float:
    """Present value of bond cash flows discounted at nominal YTM compounded ``freq`` times/year."""
    r_per = ytm / bond.freq
    pv = 0.0
    for t, cf in bond.cash_flows():
        n = t * bond.freq
        pv += cf / ((1.0 + r_per) ** n)
    return pv


def yield_to_maturity(
    bond: Bond,
    market_price: float,
    tol: float = 1e-10,
    max_iter: int = 100,
) -> float:
    """Solve nominal Yield-to-Maturity (YTM) via safeguarded Newton-Raphson."""
    if market_price <= 0:
        raise ValueError("market_price must be positive.")
    lo, hi = -0.05, 1.0
    y = max(0.005, bond.coupon_rate)
    for _ in range(max_iter):
        p = bond_price_from_ytm(bond, y)
        diff = p - market_price
        if abs(diff) < tol:
            return y
        if diff > 0:
            lo = y
        else:
            hi = y
        # Derivative dP/dy
        dp = 0.0
        r_per = y / bond.freq
        for t, cf in bond.cash_flows():
            n = t * bond.freq
            dp -= t * cf / ((1.0 + r_per) ** (n + 1.0))
        if abs(dp) > 1e-12:
            cand = y - diff / dp
            if lo < cand < hi:
                y = cand
                continue
        y = 0.5 * (lo + hi)
    return y


def analyze_bond(bond: Bond, ytm: float) -> BondAnalytics:
    """Compute price, Macaulay Duration, Modified Duration, Convexity, and DV01."""
    r_per = ytm / bond.freq
    price = 0.0
    mac_num = 0.0
    conv_num = 0.0

    for t, cf in bond.cash_flows():
        n = t * bond.freq
        df = 1.0 / ((1.0 + r_per) ** n)
        pv_cf = cf * df
        price += pv_cf
        mac_num += t * pv_cf
        conv_num += pv_cf * (t * (t + 1.0 / bond.freq)) / ((1.0 + r_per) ** 2)

    mac_dur = mac_num / price
    mod_dur = mac_dur / (1.0 + r_per)
    convexity = conv_num / price
    dv01 = price * mod_dur * 1e-4

    return BondAnalytics(
        price=price,
        ytm=ytm,
        macaulay_duration=mac_dur,
        modified_duration=mod_dur,
        convexity=convexity,
        dv01=dv01,
    )
