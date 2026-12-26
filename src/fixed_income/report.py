"""Standalone HTML Fixed Income Desk Report with SVG Price-Yield & KRD charts."""

from __future__ import annotations

from pathlib import Path

from .bond import Bond, BondAnalytics, bond_price_from_ytm
from .immunization import ImmunizationResult


def _krd_svg(krds: dict[float, float], width: int = 700, height: int = 210) -> str:
    pad_l, pad_r, pad_t, pad_b = 52, 20, 20, 34
    pw, ph = width - pad_l - pad_r, height - pad_t - pad_b
    items = list(krds.items())
    max_v = max(max(v for _, v in items), 1.0) * 1.15
    bw = (pw / len(items)) * 0.52
    step = pw / len(items)

    bars = []
    for i, (tenor, val) in enumerate(items):
        bh = (max(0.0, val) / max_v) * ph
        x = pad_l + i * step + (step - bw) * 0.5
        y = pad_t + ph - bh
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="4" fill="#ea580c" />'
            f'<text x="{x + bw * 0.5:.1f}" y="{y - 6:.1f}" fill="#292524" font-size="11" text-anchor="middle">{val:.2f}</text>'
            f'<text x="{x + bw * 0.5:.1f}" y="{height - 10}" fill="#78716c" font-size="11" text-anchor="middle">{tenor:.0f}Y</text>'
        )
    return (
        f'<svg viewBox="0 0 {width} {height}" width="100%" height="auto" '
        f'style="background:#fffaf3;border-radius:12px;border:1px solid rgba(180,83,9,0.16)">'
        f'<line x1="{pad_l}" y1="{pad_t + ph}" x2="{width - pad_r}" y2="{pad_t + ph}" stroke="#d6ccc2" />'
        + "".join(bars)
        + "</svg>"
    )


def generate_html_report(
    bond: Bond,
    analytics: BondAnalytics,
    z_spd_bps: float,
    krds: dict[float, float],
    imm: ImmunizationResult,
    output_path: str | Path | None = None,
) -> str:
    shock_rows = "".join(
        f"<tr><td>{bps:+d} bps</td><td style='color:{'#22c55e' if val >= -1e-6 else '#ef4444'}'>${val:+,.2f}</td></tr>"
        for bps, val in imm.shock_surplus_bps.items()
    )
    # Exact vs Duration-only price at +100 bps
    p_up_exact = bond_price_from_ytm(bond, analytics.ytm + 0.01)
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Fixed Income Desk &amp; Immunization Report</title>
  <style>
    body {{ font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: linear-gradient(155deg, #fdfaf5 0%, #fff4e6 55%, #fae8d0 100%); color: #292524; margin: 0; padding: 32px; }}
    .wrap {{ max-width: 1040px; margin: 0 auto; }}
    h1 {{ font-size: 1.85rem; margin: 0 0 6px; color: #7c2d12; }}
    .sub {{ color: #78716c; margin-bottom: 22px; }}
    .card {{ background: rgba(255, 254, 251, 0.9); border: 1px solid rgba(180, 83, 9, 0.16); border-radius: 16px; padding: 24px; margin-bottom: 18px; box-shadow: 0 10px 26px rgba(124, 45, 18, 0.06); }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap: 12px; }}
    .kpi {{ background: #fff7ed; border: 1px solid rgba(234, 88, 12, 0.16); border-radius: 12px; padding: 13px 15px; }}
    .kpi span {{ display: block; font-size: 0.78rem; color: #78716c; margin-bottom: 4px; }}
    .kpi strong {{ font-size: 1.15rem; color: #c2410c; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 0.9rem; }}
    th, td {{ padding: 9px 12px; border-bottom: 1px solid rgba(180, 83, 9, 0.12); text-align: right; }}
    th:first-child, td:first-child {{ text-align: left; }}
    th {{ color: #78716c; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Fixed Income Desk &amp; Redington Immunization Report</h1>
    <div class="sub">{bond.name} · Coupon {bond.coupon_rate:.2%} · Maturity {bond.maturity_years:.1f}Y · +100bp Exact Price: ${p_up_exact:,.2f}</div>

    <section class="card">
      <div class="kpi-grid">
        <div class="kpi"><span>Bond Price / YTM</span><strong>${analytics.price:,.2f} / {analytics.ytm:.2%}</strong></div>
        <div class="kpi"><span>Mod. Duration / Convexity</span><strong>{analytics.modified_duration:.3f} / {analytics.convexity:.2f}</strong></div>
        <div class="kpi"><span>DV01 (per $1,000 Face)</span><strong>${analytics.dv01:.4f}</strong></div>
        <div class="kpi"><span>Z-Spread vs Treasury</span><strong>{z_spd_bps:+.1f} bps</strong></div>
      </div>
    </section>

    <section class="card">
      <h2>Key Rate Duration (KRD) Risk Profile (Sum = {sum(krds.values()):.3f})</h2>
      {_krd_svg(krds)}
    </section>

    <section class="card">
      <h2>Redington ALM Immunization Stress Test (Convexity Surplus: {imm.asset_convexity - imm.liability_convexity:+.2f})</h2>
      <div class="kpi-grid" style="margin-bottom:12px">
        <div class="kpi"><span>Immunized Weights (Short / Long)</span><strong>{imm.weight_short:.1%} / {imm.weight_long:.1%}</strong></div>
        <div class="kpi"><span>Asset vs Liability Mod. Dur</span><strong>{imm.asset_mod_duration:.3f} vs {imm.liability_mod_duration:.3f}</strong></div>
        <div class="kpi"><span>Redington Conditions Met</span><strong>{'YES' if imm.is_redington_immunized else 'NO'}</strong></div>
      </div>
      <table>
        <thead><tr><th>Parallel Yield Shock</th><th>Net Surplus (PV Assets &minus; PV Liability)</th></tr></thead>
        <tbody>{shock_rows}</tbody>
      </table>
    </section>
  </div>
</body>
</html>
"""
    if output_path is not None:
        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(doc, encoding="utf-8")
    return doc
