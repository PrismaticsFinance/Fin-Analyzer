"""
verify_detectors.py — validate the 5 seeded anomalies in synthetic_gl.csv
using the same logic described in skill.md.

Run from repo root:
    python3 agents/qb-live-scan/tests/verify_detectors.py

All 5 checks must pass (exit 0). Any failure exits non-zero.
"""

import csv
import math
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

CSV = Path(__file__).parent / "synthetic_gl.csv"
PASS = "✅"
FAIL = "❌"
errors = []


def load(path):
    rows = []
    with open(path) as f:
        for r in csv.DictReader(f):
            rows.append({
                "date":    datetime.strptime(r["Date"], "%m/%d/%Y").date(),
                "account": r["Account"].strip(),
                "vendor":  r["Name"].strip(),
                "amount":  float(r["Amount"]),
                "num":     r["Num"],
                "memo":    r["Memo/Description"],
            })
    return rows


def check(label, condition, detail=""):
    sym = PASS if condition else FAIL
    print(f"  {sym}  {label}")
    if detail:
        print(f"       {detail}")
    if not condition:
        errors.append(label)


def run_zscore(rows):
    """Leave-one-out z-score: for each row, compute mean/std of all OTHER rows
    in the same (account, vendor) group. Flags |z| > 3.0 with group N >= 5."""
    groups = defaultdict(list)
    for r in rows:
        groups[(r["account"], r["vendor"])].append(r)

    flagged = []
    for (acct, vendor), group_rows in groups.items():
        if len(group_rows) < 5:
            continue
        for i, r in enumerate(group_rows):
            peers = [p["amount"] for j, p in enumerate(group_rows) if j != i]
            mean = sum(peers) / len(peers)
            variance = sum((a - mean) ** 2 for a in peers) / len(peers)
            std = math.sqrt(variance)
            if std == 0:
                continue
            z = abs((r["amount"] - mean) / std)
            if z > 3.0:
                flagged.append((r, z, mean, std))
    return flagged


def run_duplicates(rows):
    """Return pairs within 3 days with same account+vendor+amount."""
    pairs = []
    for i, a in enumerate(rows):
        for b in rows[i+1:]:
            if (a["account"] == b["account"]
                    and a["vendor"] == b["vendor"]
                    and abs(a["amount"] - b["amount"]) < 0.01):
                days_apart = abs((a["date"] - b["date"]).days)
                if days_apart <= 3:
                    pairs.append((a, b, days_apart))
    return pairs


def run_round_numbers(rows, floor=10000):
    """Return rows where amount >= floor and divisible by 1000 or 5000."""
    flagged = []
    for r in rows:
        amt = r["amount"]
        if amt >= floor and (amt % 1000 == 0 or amt % 5000 == 0):
            flagged.append(r)
    return flagged


def run_vendor_concentration(rows, threshold=0.80, min_vendors=3):
    """Return (account, vendor, share) where vendor share > threshold."""
    # Group by month + account
    by_acct_mo = defaultdict(lambda: defaultdict(float))
    for r in rows:
        key = (r["account"], r["date"].month)
        by_acct_mo[key][r["vendor"]] += r["amount"]

    flagged = []
    for (acct, mo), vendors in by_acct_mo.items():
        if len(vendors) <= min_vendors:
            continue
        total = sum(vendors.values())
        for vendor, spend in vendors.items():
            share = spend / total if total else 0
            if share > threshold:
                flagged.append((acct, mo, vendor, share, total))
    return flagged


def main():
    print(f"\nPrismatics GL Scanner — detector verification")
    print(f"Fixture: {CSV.name}  ({CSV.stat().st_size // 1024}KB)\n")

    rows = load(CSV)
    print(f"Loaded {len(rows)} rows spanning "
          f"{min(r['date'] for r in rows)} → {max(r['date'] for r in rows)}\n")

    # ── Check 1: Duplicate Acme Cloud $42,000 ────────────────────────────────
    print("1. Duplicate detection — Acme Cloud $42,000 (Apr 12 + Apr 14)")
    dups = run_duplicates(rows)
    acme_dup = [
        (a, b, d) for a, b, d in dups
        if a["vendor"] == "Acme Cloud" and abs(a["amount"] - 42000) < 0.01
    ]
    check("Acme Cloud $42,000 duplicate detected",
          len(acme_dup) >= 1,
          f"Found {len(acme_dup)} pair(s): "
          + (f"dates {acme_dup[0][0]['date']} + {acme_dup[0][1]['date']} "
             f"({acme_dup[0][2]} days apart)" if acme_dup else "none"))

    # ── Check 2: Z-score Digital Agency $68,000 ──────────────────────────────
    print("\n2. Z-score outlier — Digital Agency $68,000 (May 8)")
    zs = run_zscore(rows)
    da_flag = [
        (r, z, mu, sd) for r, z, mu, sd in zs
        if r["vendor"] == "Digital Agency" and abs(r["amount"] - 68000) < 0.01
    ]
    check("Digital Agency $68,000 flagged as z-score outlier",
          len(da_flag) >= 1,
          f"z={da_flag[0][1]:.1f}, mean=${da_flag[0][2]:,.0f}, "
          f"std=${da_flag[0][3]:,.0f}" if da_flag else "not found")

    # ── Check 3: TechStack vendor concentration in May ───────────────────────
    print("\n3. Vendor concentration — TechStack Inc in May (Software Subscriptions)")
    vc = run_vendor_concentration(rows)
    ts_flag = [
        (acct, mo, v, share, total) for acct, mo, v, share, total in vc
        if v == "TechStack Inc" and mo == 5
    ]
    check("TechStack Inc concentration > 80% of May Software Subscriptions",
          len(ts_flag) >= 1,
          f"Share: {ts_flag[0][3]*100:.1f}% of ${ts_flag[0][4]:,.0f}" if ts_flag else "not found")

    # ── Check 4: Round number Sterling Law $15,000 Apr 30 ────────────────────
    print("\n4. Round-number heuristic — Sterling Law $15,000 (Apr 30)")
    rn = run_round_numbers(rows)
    sl_flag = [r for r in rn
               if r["vendor"] == "Sterling Law LLC" and abs(r["amount"] - 15000) < 0.01]
    check("Sterling Law LLC $15,000 flagged as round number",
          len(sl_flag) >= 1,
          f"Date: {sl_flag[0]['date']}, Amount: ${sl_flag[0]['amount']:,.0f}" if sl_flag else "not found")

    # ── Check 5: Round number PeakMedia $25,000 May 31 ───────────────────────
    print("\n5. Round-number heuristic — PeakMedia $25,000 (May 31)")
    pm_flag = [r for r in rn
               if r["vendor"] == "PeakMedia" and abs(r["amount"] - 25000) < 0.01]
    check("PeakMedia $25,000 flagged as round number",
          len(pm_flag) >= 1,
          f"Date: {pm_flag[0]['date']}, Amount: ${pm_flag[0]['amount']:,.0f}" if pm_flag else "not found")

    # ── Summary ──────────────────────────────────────────────────────────────
    print(f"\n{'─'*50}")
    total = 5
    passed = total - len(errors)
    print(f"Result: {passed}/{total} checks passed")

    if errors:
        print(f"\nFailed checks:")
        for e in errors:
            print(f"  • {e}")
        sys.exit(1)
    else:
        print("\nAll 5 seeded anomalies detected correctly. Phase 1 is ready.")
        sys.exit(0)


if __name__ == "__main__":
    main()
