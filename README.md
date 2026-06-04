# Prismatics Finance Analyzer

A free, browser-based tool that turns a QuickBooks GL export into a P&L summary, top-vendor spend report, expense ratios, and a 4-detector anomaly scan — using Claude.

**Live tool:** https://prismaticsfinance.github.io/Fin-Analyzer/

## How it works

1. Export your QuickBooks GL as CSV (Reports → Custom Transaction Detail → Export).
2. Open the [Finance Analyzer](https://prismaticsfinance.github.io/Fin-Analyzer/).
3. Answer 4 quick questions (industry, threshold, revenue band, accounts to skip).
4. Click **Open Claude** — the tool deep-links into claude.ai with the analysis prompt pre-loaded.
5. Attach your CSV and hit send.

Zero backend. Your file goes directly to Claude (Anthropic). Prismatics never sees or stores your data.

## What you get

- **P&L summary** — Revenue, COGS, Gross Margin, EBITDA, MoM movement
- **Top 10 vendors** by spend with % of OpEx and MoM Δ
- **Expense ratios** — Payroll, Software, Marketing as % of revenue, with industry thresholds
- **Anomaly scan** — 4 detectors:
  - Leave-one-out z-score outliers
  - Duplicate entries (same vendor + amount within 3 days)
  - Round-number heuristic ($10K+ divisible by $1K/$5K)
  - Vendor concentration (>80% of an account's spend)

## Works for any business

Industry-calibrated thresholds for: SaaS/Tech, Retail/E-commerce, Professional Services, Healthcare, Manufacturing, and a general fallback.

## What's in this repo

| Path | Purpose |
|---|---|
| `index.html` | The Finance Analyzer tool (client-side prompt generator) |
| `skill.md` | The full analysis prompt sent to Claude |
| `tests/synthetic_gl.csv` | 122-row synthetic GL for a fictional $15M-ARR services company, with 5 seeded anomalies |
| `tests/verify_detectors.py` | Standalone Python verifier — all 5 seeded anomalies must be detected |
| `tests/README.md` | Test fixture documentation (ground truth, expected output) |

## Verify the detectors

```bash
python3 tests/verify_detectors.py
```

Expected: `5/5 checks passed`.

## About Prismatics

Prismatics is building the finance agent for VC-backed mid-market companies — automated daily anomaly scans, budget vs. actual variance, cross-system reporting (Stripe + Salesforce + payroll), and board-ready narrative.

This Finance Analyzer is a free preview of the anomaly engine. The full product is in development.
