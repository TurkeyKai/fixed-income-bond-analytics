"""Zero-coupon yield curve, Z-Spread solver, and Key Rate Duration (KRD) risk."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from .bond import Bond


@dataclass(frozen=True)
class ZeroCurve:
    """Continuously compounded benchmark zero-coupon spot curve."""

    maturities: tuple[float, ...]
    spot_rates: tuple[float, ...]

    def spot_rate(self, t: float) -> float:
        if t <= self.maturities[0]:
            return self.spot_rates[0]
        if t >= self.maturities[-1]:
            return self.spot_rates[-1]
        for i in range(len(self.maturities) - 1):
            t0, t1 = self.maturities[i], self.maturities[i + 1]
            if t0 <= t <= t1:
                w = (t - t0) / (t1 - t0)
                return self.spot_rates[i] * (1.0 - w) + self.spot_rates[i + 1] * w
        return self.spot_rates[-1]


def price_on_zero_curve(bond: Bond, curve: ZeroCurve, spread: float = 0.0) -> float:
    """Discount bond cash flows using zero curve plus a constant continuous Z-spread."""
    return sum(
        cf * math.exp(-(curve.spot_rate(t) + spread) * t)
        for t, cf in bond.cash_flows()
    )


def z_spread(
    bond: Bond,
    market_price: float,
    curve: ZeroCurve,
    tol: float = 1e-10,
) -> float:
    """Solve constant Z-spread (in decimal; multiply by 1e4 for bps) over benchmark curve."""
    lo, hi = -0.10, 0.50
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        p = price_on_zero_curve(bond, curve, spread=mid)
        if abs(p - market_price) < tol:
            return mid
        if p > market_price:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def key_rate_durations(
    bond: Bond,
    curve: ZeroCurve,
    key_tenors: Sequence[float] = (2.0, 5.0, 10.0, 20.0, 30.0),
    bump_bps: float = 1.0,
    spread: float = 0.0,
) -> dict[float, float]:
    """Compute Key Rate Durations (KRD) via triangular tent-shaped zero-curve bumps."""
    base_price = price_on_zero_curve(bond, curve, spread=spread)
    dy = bump_bps * 1e-4
    tenors = list(key_tenors)
    krds: dict[float, float] = {}

    def _tent(t: float, idx: int) -> float:
        k = tenors[idx]
        if idx == 0 and t <= k:
            return 1.0
        if idx == len(tenors) - 1 and t >= k:
            return 1.0
        if t == k:
            return 1.0
        if t < k and idx > 0:
            left = tenors[idx - 1]
            return max(0.0, (t - left) / (k - left))
        if t > k and idx < len(tenors) - 1:
            right = tenors[idx + 1]
            return max(0.0, (right - t) / (right - k))
        return 0.0

    for idx, k in enumerate(tenors):
        p_up = sum(
            cf * math.exp(-(curve.spot_rate(t) + spread + dy * _tent(t, idx)) * t)
            for t, cf in bond.cash_flows()
        )
        p_dn = sum(
            cf * math.exp(-(curve.spot_rate(t) + spread - dy * _tent(t, idx)) * t)
            for t, cf in bond.cash_flows()
        )
        krds[k] = (p_dn - p_up) / (2.0 * base_price * dy)

    return krds
