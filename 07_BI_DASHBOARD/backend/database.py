"""SQLite Data Warehouse connection and configuration."""
import sqlite3
from pathlib import Path
from contextlib import contextmanager

DASHBOARD_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = DASHBOARD_DIR.parent
DB_PATH = PROJECT_ROOT / "04_DATA_WAREHOUSE" / "retail_dw.db"
CLEANING_LOG_PATH = PROJECT_ROOT / "03_ETL_PIPELINE" / "cleaning_log.json"
RFM_CUST_PATH = PROJECT_ROOT / "05_CUSTOMER_INTELLIGENCE" / "rfm_customer_segments.csv"
RFM_SUM_PATH = PROJECT_ROOT / "05_CUSTOMER_INTELLIGENCE" / "rfm_segment_summary.csv"
KMEANS_EVAL_PATH = PROJECT_ROOT / "05_CUSTOMER_INTELLIGENCE" / "kmeans_evaluation.csv"


@contextmanager
def get_db_connection():
    """Yield a read-only/safe SQLite connection to retail_dw.db."""
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Data Warehouse not found at {DB_PATH}")
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()
