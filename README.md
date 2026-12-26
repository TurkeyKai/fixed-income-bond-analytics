# Fixed Income Desk & Redington Immunization Toolkit

[![CI](https://github.com/TurkeyKai/fixed-income-bond-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/TurkeyKai/fixed-income-bond-analytics/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)

A practical, zero-dependency Python **Fixed Income & ALM Desk Toolkit** for bond valuation, Yield-to-Maturity (YTM), Duration, Convexity, DV01, Z-Spread, **Key Rate Durations (KRD)**, and **Redington Immunization**.

Built by **Kai Teng** (University of Toronto — Actuarial Science Specialist & SOA Exam FM / Quantitative Finance).

---

## Key Capabilities

- **Bond Pricing & Risk (`bond.py`)**: Exact cash-flow discounting, safeguarded Newton-Raphson **YTM solver**, **Macaulay Duration**, **Modified Duration**, **Convexity**, and **DV01 / PV01**.
- **Term Structure & Non-Parallel Curve Risk (`curve_risk.py`)**:
  - **Z-Spread solver** over any benchmark zero-coupon Treasury curve.
  - **Key Rate Durations (KRD)** via triangular tent-shaped zero-rate shifts across 2Y / 5Y / 10Y / 20Y / 30Y buckets (verified to sum to effective parallel duration).
- **Redington ALM Immunization (`immunization.py`)**: Solves for exact two-bond barbell weights matching Liability PV & Modified Duration with positive **Convexity Surplus** ($C_A > C_L$), and stress-tests net surplus across $\pm 200$ bps parallel rate shocks.
- **Standalone HTML Desk Report (`report.py`)**: Generates a dark-mode report with SVG Key Rate Duration bar chart and Redington immunization stress-test table (`docs/sample_report.html`).

---

## Quick Start

```bash
PYTHONPATH=src python3 -m fixed_income --report docs/sample_report.html
```

### Sample Verified Output

```text
=== IG Corporate 10Y 5.25% ===
Price=$969.76 | YTM=5.65% | ModDur=7.651 | Conv=71.64 | DV01=$0.7420
Z-Spread=+126.0 bps | KRDs=2Y:0.30, 5Y:0.88, 10Y:6.67, 20Y:0.00, 30Y:0.00
Redington ALM (7Y $1M Liab): w_short=49.5%, w_long=50.5%, AssetConv=78.63 > LiabConv=50.21 (Immunized=True)
Shock Surplus: -200bp=$+4,935.14 | 0bp=$+0.00 | +200bp=$+3,523.59
```

## Running Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
