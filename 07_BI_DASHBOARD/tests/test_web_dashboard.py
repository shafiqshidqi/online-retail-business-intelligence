"""Automated tests for the FastAPI BI Dashboard Backend, Frontend Assets, and KPI Parity."""
import json
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
import pytest

DASHBOARD_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = DASHBOARD_DIR.parent
DB_PATH = PROJECT_ROOT / "04_DATA_WAREHOUSE" / "retail_dw.db"
BASE_URL = "http://127.0.0.1:8765"


@pytest.fixture(scope="module")
def live_server():
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8765"],
        cwd=str(DASHBOARD_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    # Wait for server to be ready
    for _ in range(30):
        try:
            with urllib.request.urlopen(f"{BASE_URL}/api/health", timeout=2) as resp:
                if resp.status == 200:
                    break
        except Exception:
            time.sleep(0.5)
    else:
        proc.terminate()
        raise RuntimeError("Uvicorn server failed to start within 15s")

    yield BASE_URL
    proc.terminate()
    proc.wait(timeout=5)


def _get_json(url: str):
    with urllib.request.urlopen(url, timeout=30) as resp:
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))


def test_frontend_and_assets_served(live_server):
    with urllib.request.urlopen(f"{live_server}/", timeout=10) as r:
        assert r.status == 200
        html = r.read().decode("utf-8")
        assert "Retail Sales &amp; Customer Intelligence System" in html
    with urllib.request.urlopen(f"{live_server}/assets/plotly.min.js", timeout=10) as r:
        assert r.status == 200


def test_health_and_metadata(live_server):
    h = _get_json(f"{live_server}/api/health")
    assert h["status"] == "ok"
    assert h["database_connected"] is True
    assert h["fact_sales_rows"] == 1033036

    m = _get_json(f"{live_server}/api/metadata")
    assert m["min_date"] == "2009-12-01"
    assert m["max_date"] == "2011-12-09"
    assert len(m["countries"]) == 43
    assert len(m["rfm_segments"]) == 7


def test_monitoring_kpi_parity_with_dw(live_server):
    mon = _get_json(f"{live_server}/api/monitoring")
    k = mon["kpis"]

    conn = sqlite3.connect(DB_PATH)
    dw_gross, dw_cancel, dw_ret, dw_orders, dw_custs = conn.execute(
        """
        SELECT
            ROUND(SUM(gross_sales), 2),
            ROUND(SUM(cancellation_amount), 2),
            ROUND(SUM(return_amount), 2),
            COUNT(DISTINCT CASE WHEN transaction_status = 'SALE' THEN invoice END),
            COUNT(DISTINCT CASE WHEN transaction_status = 'SALE' AND customer_key != -1 THEN customer_key END)
        FROM fact_sales
        """
    ).fetchone()
    conn.close()
    dw_net = round(dw_gross - dw_cancel - dw_ret, 2)

    assert k["net_revenue"] == dw_net
    assert k["gross_sales"] == dw_gross
    assert k["cancellations"] == dw_cancel
    assert k["total_orders"] == dw_orders
    assert k["unique_customers"] == dw_custs
    assert len(mon["top_products"]) == 10
    assert len(mon["top_countries"]) == 10


def test_filters_and_analysis(live_server):
    # Filter by United Kingdom
    mon_uk = _get_json(f"{live_server}/api/monitoring?countries=United%20Kingdom")
    assert 0 < mon_uk["kpis"]["net_revenue"] < 19013836.27

    ana = _get_json(f"{live_server}/api/analysis")
    assert len(ana["sales_by_year"]) == 3
    assert ana["customer_intelligence"]["total_scored_customers"] == 5837
    assert len(ana["customer_intelligence"]["kmeans_evaluation"]) == 5


def test_transactions_pagination_and_sql_safety(live_server):
    tx = _get_json(f"{live_server}/api/transactions?page=1&page_size=25&status=CANCELLATION")
    assert tx["page"] == 1
    assert len(tx["rows"]) == 25
    assert all(r["transaction_status"] == "CANCELLATION" for r in tx["rows"])

    # SQL injection attempt in search & invalid date check
    q = urllib.parse.quote("'; DROP TABLE fact_sales; --")
    tx_inj = _get_json(f"{live_server}/api/transactions?search={q}")
    assert tx_inj["total_count"] == 0

    with pytest.raises(urllib.error.HTTPError) as exc_info:
        urllib.request.urlopen(f"{live_server}/api/monitoring?start_date=invalid-date", timeout=10)
    assert exc_info.value.code == 422
