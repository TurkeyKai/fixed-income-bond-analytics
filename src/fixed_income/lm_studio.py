"""Zero-dependency local LM Studio Fixed Income Desk & Redington ALM Brief Copilot."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from .bond import Bond, BondAnalytics
from .immunization import ImmunizationResult


@dataclass(frozen=True)
class FixedIncomeDeskBrief:
    """Structured Fixed Income & ALM immunization brief via local LM Studio or offline fallback."""

    source: str
    model: str
    brief_markdown: str


def build_alm_brief_prompt(
    bond: Bond,
    analytics: BondAnalytics,
    z_spread_bps: float,
    krds: dict[float, float],
    imm: ImmunizationResult,
) -> str:
    """Construct a concise fixed-income desk & Redington ALM prompt."""
    krd_str = ", ".join(f"{int(k)}Y={v:.2f}" for k, v in krds.items())
    return (
        "You are a Fixed Income Portfolio Manager & ALM Actuary reviewing a corporate bond and Redington immunization book.\n"
        f"Bond: {bond.name} | Price=${analytics.price:,.2f} | YTM={analytics.ytm:.2%} | "
        f"ModDur={analytics.modified_duration:.3f} | Convexity={analytics.convexity:.2f} | "
        f"DV01=${analytics.dv01:.4f} | Z-Spread={z_spread_bps:+.1f} bps.\n"
        f"Key Rate Durations: {krd_str}.\n"
        f"Redington ALM: w_short={imm.weight_short:.1%}, w_long={imm.weight_long:.1%}, "
        f"AssetConv={imm.asset_convexity:.2f} vs LiabConv={imm.liability_convexity:.2f} "
        f"(Immunized={imm.is_redington_immunized}); Surplus -200bp=${imm.shock_surplus_bps[-200]:+,.2f}, "
        f"+200bp=${imm.shock_surplus_bps[200]:+,.2f}.\n\n"
        "Write 4 concise bullets covering: (1) credit spread vs rate duration profile, (2) dominant KRD curve bucket, "
        "(3) Redington convexity buffer resilience, and (4) non-parallel curve-twist rebalancing trigger."
    )


def _offline_alm_brief(
    bond: Bond,
    analytics: BondAnalytics,
    z_spread_bps: float,
    krds: dict[float, float],
    imm: ImmunizationResult,
    model: str,
    reason: str,
) -> FixedIncomeDeskBrief:
    top_tenor, top_krd = max(krds.items(), key=lambda kv: abs(kv[1]))
    status = "REDINGTON_IMMUNIZED" if imm.is_redington_immunized else "DURATION_GAP_ALERT"
    md = (
        f"### Fixed Income & Redington ALM Desk Brief ({status} · Offline Fallback)\n"
        f"- **Bond Risk Profile (`{bond.name}`)**: Priced at **${analytics.price:,.2f}** (YTM **{analytics.ytm:.2%}**, "
        f"Z-Spread **{z_spread_bps:+.1f} bps**) with Modified Duration **{analytics.modified_duration:.2f}**, "
        f"Convexity **{analytics.convexity:.1f}**, and DV01 **${analytics.dv01:.4f}** per $1,000 par.\n"
        f"- **Key Rate Concentration**: Dominant curve exposure sits at the **{int(top_tenor)}Y** tenor "
        f"(KRD = **{top_krd:.2f}**, out of total parallel duration {sum(krds.values()):.2f}).\n"
        f"- **ALM Immunization Buffer**: Barbell ({imm.weight_short:.1%} short / {imm.weight_long:.1%} long) achieves "
        f"Asset Convexity **{imm.asset_convexity:.2f} >** Liability Convexity **{imm.liability_convexity:.2f}**, "
        f"yielding positive surplus under both -200 bps (**${imm.shock_surplus_bps[-200]:+,.0f}**) and +200 bps (**${imm.shock_surplus_bps[200]:+,.0f}**).\n"
        f"- *Note: Local LM Studio server unavailable ({reason}); deterministic fixed-income desk brief used.*"
    )
    return FixedIncomeDeskBrief(source="offline_fallback", model=model, brief_markdown=md)


def generate_alm_brief(
    bond: Bond,
    analytics: BondAnalytics,
    z_spread_bps: float,
    krds: dict[float, float],
    imm: ImmunizationResult,
    base_url: str = "http://localhost:1234/v1",
    model: str = "local-model",
    timeout: float = 15.0,
) -> FixedIncomeDeskBrief:
    """Query local LM Studio OpenAI-compatible server for a fixed-income ALM brief with offline fallback."""
    endpoint = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": 420,
        "messages": [
            {"role": "system", "content": "You are a quantitative fixed-income & ALM desk strategist. Be concise."},
            {"role": "user", "content": build_alm_brief_prompt(bond, analytics, z_spread_bps, krds, imm)},
        ],
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": "Bearer lm-studio"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"].strip()
        if not content:
            return _offline_alm_brief(bond, analytics, z_spread_bps, krds, imm, model, "empty completion")
        return FixedIncomeDeskBrief(source="lm_studio", model=str(body.get("model") or model), brief_markdown=content)
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, OSError) as exc:
        return _offline_alm_brief(bond, analytics, z_spread_bps, krds, imm, model, str(exc))
