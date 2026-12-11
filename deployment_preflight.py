from pathlib import Path

ROOT = Path(__file__).resolve().parent
REQUIRED = [
    "05_Corrected_Analysis_Outputs/TRI_Aligned_Daily_Returns_10bps.csv",
    "05_Corrected_Analysis_Outputs/Corrected_Cost_Sensitivity_Metrics.csv",
    "08_Stock_Attribution_Data/stock_level_strategy_summary_10bps.csv",
]
OPTIONAL = [
    "05_Corrected_Analysis_Outputs/Corrected_TRI_Aligned_Daily_Returns_5bps.csv",
    "05_Corrected_Analysis_Outputs/Corrected_TRI_Aligned_Daily_Returns_20bps.csv",
    "05_Corrected_Analysis_Outputs/Corrected_TRI_Aligned_Daily_Returns_30bps.csv",
    "05_Corrected_Analysis_Outputs/FMP_V4_Corrected_Holm_Tests_10bps.csv",
    "05_Corrected_Analysis_Outputs/Holm_Tests_10bps.csv",
    "06_Audit_and_Quality_Reports/FMP_V4_Market_Regime_Analysis_10bps.csv",
    "06_Audit_and_Quality_Reports/README_Final_Audit.txt",
    "06_Audit_and_Quality_Reports/universe_eligibility_report.csv",
    "06_Audit_and_Quality_Reports/Universe_Eligibility_Report.csv",
    "08_Stock_Attribution_Data/stock_level_daily_returns_10bps.csv.gz",
]

print("FMP V15 deployment preflight")
print("=" * 32)
missing = []
for item in REQUIRED:
    ok = (ROOT / item).is_file()
    print(f"{'OK      ' if ok else 'MISSING '} REQUIRED  {item}")
    if not ok:
        missing.append(item)
for item in OPTIONAL:
    ok = (ROOT / item).is_file()
    print(f"{'PRESENT ' if ok else 'OPTIONAL '}          {item}")
print()
if missing:
    print("Preflight NOT READY. Add the missing required files after data-rights review.")
    raise SystemExit(1)
print("Required app data files are present. This check does not validate data licences or numerical correctness.")
