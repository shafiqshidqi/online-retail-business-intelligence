"""Pydantic schemas and filter parameter models for the BI Dashboard API."""
from typing import List, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    database_connected: bool
    fact_sales_rows: int


class MetadataResponse(BaseModel):
    system_name: str
    subtitle: str
    min_date: str
    max_date: str
    last_data_refresh: str
    total_fact_rows: int
    countries: List[str]
    years: List[int]
    rfm_segments: List[str]
    transaction_statuses: List[str]


class TransactionQueryParams(BaseModel):
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    countries: Optional[List[str]] = None
    product_kw: Optional[str] = None
    exclude_non_product: bool = False
    status: str = "ALL"
    search: Optional[str] = None
    sort_by: str = "invoice_timestamp"
    sort_dir: str = "desc"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=25, ge=5, le=200)
