"""FastAPI application for Retail Sales & Customer Intelligence BI Dashboard."""
from pathlib import Path
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import queries
from .schemas import HealthResponse, MetadataResponse

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = FastAPI(
    title="Retail Sales & Customer Intelligence API",
    description="Backend API connecting SQLite Star Schema Data Warehouse (retail_dw.db) and RFM outputs to the Editorial Enterprise BI Web Dashboard.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse, tags=["System"])
def health_check():
    """Verify Data Warehouse SQLite connectivity."""
    try:
        return queries.get_health()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc


@app.get("/api/metadata", response_model=MetadataResponse, tags=["System"])
def metadata():
    """Return dataset period, actual last ETL refresh, and available filter options."""
    try:
        return queries.get_metadata()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load metadata: {exc}") from exc


@app.get("/api/monitoring", tags=["Layer 1 - Monitoring"])
def monitoring_overview(
    start_date: Optional[str] = Query(default=None, description="Start date YYYY-MM-DD"),
    end_date: Optional[str] = Query(default=None, description="End date YYYY-MM-DD"),
    countries: Optional[List[str]] = Query(default=None, description="Filter by country names"),
    product_kw: Optional[str] = Query(default=None, description="Search StockCode or Description"),
    exclude_non_product: bool = Query(default=False, description="Exclude non-merchandise codes (POST, DOT, M, etc.)"),
):
    """Layer 1: Executive KPIs, monthly revenue trend, top 10 products, and top 10 countries."""
    try:
        return queries.get_monitoring_data(start_date, end_date, countries, product_kw, exclude_non_product)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Monitoring query failed: {exc}") from exc


@app.get("/api/analysis", tags=["Layer 2 - Analysis"])
def analysis_view(
    start_date: Optional[str] = Query(default=None, description="Start date YYYY-MM-DD"),
    end_date: Optional[str] = Query(default=None, description="End date YYYY-MM-DD"),
    countries: Optional[List[str]] = Query(default=None, description="Filter by country names"),
    product_kw: Optional[str] = Query(default=None, description="Search StockCode or Description"),
    exclude_non_product: bool = Query(default=False, description="Exclude non-merchandise codes"),
    segments: Optional[List[str]] = Query(default=None, description="Filter RFM customer segments"),
):
    """Layer 2: Sales, Product, Geographic, and Customer Intelligence (RFM + K-Means)."""
    try:
        return queries.get_analysis_data(start_date, end_date, countries, product_kw, exclude_non_product, segments)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis query failed: {exc}") from exc


@app.get("/api/transactions", tags=["Layer 3 - Management"])
def transactions_list(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    countries: Optional[List[str]] = Query(default=None),
    product_kw: Optional[str] = Query(default=None),
    exclude_non_product: bool = Query(default=False),
    status: str = Query(default="ALL"),
    search: Optional[str] = Query(default=None),
    sort_by: str = Query(default="invoice_timestamp"),
    sort_dir: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=5, le=200),
):
    """Layer 3: Server-side paginated, searchable, and sortable transaction detail rows."""
    try:
        return queries.get_transactions(
            start_date, end_date, countries, product_kw, exclude_non_product,
            status, search, sort_by, sort_dir, page, page_size
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Transaction query failed: {exc}") from exc


if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
