# qb-live-scan test fixtures

## synthetic_gl.csv

Synthetic QuickBooks GL export for a fictional 300-person B2B services company.
Covers **April and May 2026** — 124 transactions.

### Company profile (fictional)
- Revenue: ~$1.25M/month (~$15M ARR)
- Gross margin: ~66%
- EBITDA margin: ~6–7% (pre-anomalies)
- Headcount: ~300 (implied by $460K/mo payroll)

### Expected P&L output (ground truth)

| Bucket | Apr 2026 | May 2026 | MoM Δ |
|---|---|---|---|
| Revenue | ~$1,228K | ~$1,248K | +1.6% |
| COGS | ~$427K | ~$406K | −4.9% |
| **Gross Profit** | **~$801K** | **~$842K** | **+5.1%** |
| Payroll | ~$474K | ~$470K | −0.7% |
| Software & Tech | ~$124K ⚠ | ~$92K ⚠ | −25.4% |
| Marketing | ~$45K | ~$138K ⚠ | **+206%** |
| Facilities | ~$20K | ~$20K | +2.8% |
| Professional Services | ~$44K | ~$18K ⚠ | −58% |
| Travel/Other | ~$19K | ~$18K | −7.8% |
| **EBITDA** | **~$75K** | **~$85K** | **+12.5%** |

> Software ⚠ in April = inflated by duplicate $42K Acme Cloud entries.
> Marketing ⚠ in May = inflated by $68K Digital Agency z-score outlier.

### Seeded anomalies (ground truth — all 5 must be detected)

| # | Severity | Detector | Date | Amount | Account | Vendor | Detail |
|---|---|---|---|---|---|---|---|
| 1 | **HIGH** | Duplicate | Apr 12 + Apr 14 | $42,000 | Software Subscriptions | Acme Cloud | Same amount 2 days apart |
| 2 | **HIGH** | Z-score | May 8 | $68,000 | Marketing & Advertising | Digital Agency | ~4.8σ; peer avg ~$11K, N=6 |
| 3 | **MEDIUM** | Vendor concentration | May | various | Software Subscriptions | TechStack Inc | ~91% of May software spend |
| 4 | **LOW** | Round number | Apr 30 | $15,000 | Legal & Professional | Sterling Law LLC | Divisible by $5,000 |
| 5 | **LOW** | Round number | May 31 | $25,000 | Marketing & Advertising | PeakMedia | Divisible by $5,000 |

### How to use this fixture

**Manual test (upload to Claude):**
1. Open `claude.ai/new`
2. Paste the contents of `../skill.md` as the system prompt
3. Attach `synthetic_gl.csv`
4. Verify all 5 anomalies appear in the output

**Automated verification:**
```bash
python3 agents/qb-live-scan/tests/verify_detectors.py
```

### Column format (QB Custom Transaction Detail export)
```
Date, Transaction Type, Num, Name, Account, Memo/Description, Amount
```
Amount is positive for debits (spend) and would be negative for credits/reversals.
Revenue rows use positive amounts (representing income to the company).
