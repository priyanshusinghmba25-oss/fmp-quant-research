from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
APP = ROOT / "app.py"
REQUIRED = ["app.py", "requirements.txt", ".streamlit/config.toml", "DATA_FILE_MANIFEST.csv"]
FORBIDDEN_DIRS = ["05_Corrected_Analysis_Outputs", "06_Audit_and_Quality_Reports", "08_Stock_Attribution_Data", "02_Raw_Input_Data", "03_Source_Code", "04_Raw_Backtest_Outputs"]
FORBIDDEN_FILES = [".env", ".streamlit/secrets.toml"]

print("FMP V16 public deployment preflight")
print("=" * 40)
failed = False
for rel in REQUIRED:
    ok = (ROOT / rel).is_file()
    print(f"{'OK      ' if ok else 'MISSING '} {rel}")
    failed |= not ok
for rel in FORBIDDEN_DIRS:
    exists = (ROOT / rel).exists()
    print(f"{'BLOCKED ' if exists else 'CLEAR   '} private folder: {rel}")
    failed |= exists
for rel in FORBIDDEN_FILES:
    exists = (ROOT / rel).exists()
    print(f"{'BLOCKED ' if exists else 'CLEAR   '} secret file: {rel}")
    failed |= exists
if APP.exists():
    source = APP.read_text(encoding="utf-8")
    checks = {
        "fixed synthetic mode": "IS_DEMO = True" in source,
        "no audited-mode selector": "Audited research (local files)" not in source,
        "synthetic data folder only": "public_demo_data" in source,
        "no private research folder paths": not any(x in source for x in FORBIDDEN_DIRS),
    }
    for label, ok in checks.items():
        print(f"{'OK      ' if ok else 'FAILED  '} source check: {label}")
        failed |= not ok
print()
if failed:
    print("PREFLIGHT FAILED. Remove private files/folders and review the source before deployment.")
    sys.exit(1)
print("PREFLIGHT PASSED. This verifies package hygiene only; it does not validate market-data rights or numerical correctness.")
