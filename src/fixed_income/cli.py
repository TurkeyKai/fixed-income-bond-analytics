"""CLI entrypoint for fixed-income-bond-analytics."""

from __future__ import annotations

import argparse
from typing import Sequence

from .bond import Bond, analyze_bond
from .curve_risk import ZeroCurve, key_rate_durations, z_spread
from .immunization import solve_redington_immunization
from .lm_studio import generate_alm_brief
from .report import generate_html_report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bond-analytics", description="Fixed Income Desk & Redington Immunization CLI.")
    parser.add_argument("--report", type=str, default=None)
    parser.add_argument("--lm-studio", action="store_true", help="Generate Fixed Income ALM brief via local LM Studio")
    parser.add_argument("--lm-studio-url", type=str, default="http://localhost:1234/v1")
    parser.add_argument("--model", type=str, default="local-model")
    args = parser.parse_args(argv)

    curve = ZeroCurve(
        maturities=(0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 30.0),
        spot_rates=(0.043, 0.042, 0.0405, 0.0410, 0.0435, 0.0460, 0.0455),
    )
    corp = Bond("IG Corporate 10Y 5.25%", face=1000.0, coupon_rate=0.0525, maturity_years=10.0, freq=2)
    ana = analyze_bond(corp, ytm=0.0565)
    z_bps = z_spread(corp, ana.price, curve) * 1e4
    krds = key_rate_durations(corp, curve, spread=z_bps / 1e4)

    short_b = Bond("UST 3Y 4.0%", face=1000.0, coupon_rate=0.04, maturity_years=3.0, freq=2)
    long_b = Bond("UST 15Y 4.5%", face=1000.0, coupon_rate=0.045, maturity_years=15.0, freq=2)
    imm = solve_redington_immunization(
        liability_amount=1_000_000.0,
        liability_maturity=7.0,
        yield_rate=0.045,
        short_bond=short_b,
        long_bond=long_b,
    )

    print(f"=== {corp.name} ===")
    print(f"Price=${ana.price:,.2f} | YTM={ana.ytm:.2%} | ModDur={ana.modified_duration:.3f} | Conv={ana.convexity:.2f} | DV01=${ana.dv01:.4f}")
    print(f"Z-Spread={z_bps:+.1f} bps | KRDs=" + ", ".join(f"{int(k)}Y:{v:.2f}" for k, v in krds.items()))
    print(
        f"Redington ALM (7Y $1M Liab): w_short={imm.weight_short:.1%}, w_long={imm.weight_long:.1%}, "
        f"AssetConv={imm.asset_convexity:.2f} > LiabConv={imm.liability_convexity:.2f} (Immunized={imm.is_redington_immunized})"
    )
    print(
        f"Shock Surplus: -200bp=${imm.shock_surplus_bps[-200]:+,.2f} | "
        f"0bp=${imm.shock_surplus_bps[0]:+,.2f} | +200bp=${imm.shock_surplus_bps[200]:+,.2f}"
    )

    if args.lm_studio:
        brief = generate_alm_brief(corp, ana, z_bps, krds, imm, base_url=args.lm_studio_url, model=args.model)
        print(f"\n--- Fixed Income ALM Brief [{brief.source} / {brief.model}] ---")
        print(brief.brief_markdown)

    if args.report:
        generate_html_report(corp, ana, z_bps, krds, imm, output_path=args.report)
        print(f"Saved HTML report to {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
