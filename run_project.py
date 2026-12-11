"""End-to-end reproducible runner for Retail Sales & Customer Intelligence System."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run_step(label: str, cmd: list[str]) -> None:
    print(f"\n=== {label} ===")
    res = subprocess.run(cmd, cwd=ROOT)
    if res.returncode != 0:
        raise RuntimeError(f"Step failed: {label}")


def main() -> None:
    py = sys.executable
    run_step("1. ETL Pipeline", [py, "03_ETL_PIPELINE/run_etl.py"])
    run_step("2. Data Warehouse Seed", [py, "04_DATA_WAREHOUSE/seed.py"])
    run_step("3. Data Warehouse Integrity Check", [py, "04_DATA_WAREHOUSE/validate_integrity.py"])
    run_step("4. RFM & K-Means Customer Intelligence", [py, "05_CUSTOMER_INTELLIGENCE/rfm_analysis.py"])
    run_step("5. Dashboard Layer Previews", [py, "07_BI_DASHBOARD/generate_dashboard_previews.py"])
    run_step("6. Automated Tests (pytest)", [py, "-m", "pytest", "tests/test_dw_and_etl.py", "-v"])
    print("\nAll pipeline stages and automated tests completed successfully.")


if __name__ == "__main__":
    main()
