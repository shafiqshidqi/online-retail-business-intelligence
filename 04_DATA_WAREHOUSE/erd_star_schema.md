# Entity-Relationship Diagram (ERD) — Star Schema

## Arsitektur Data Warehouse
- **Engine:** SQLite 3 (`04_DATA_WAREHOUSE/retail_dw.db`)
- **Alasan Pemilihan:** PostgreSQL dan MySQL tidak terpasang pada environment lokal. SQLite 3.50.4 bersifat *embedded*, mendukung transaksi ACID, *foreign key enforcement* (`PRAGMA foreign_keys = ON`), serta dapat langsung dikonsumsi oleh Python/Streamlit tanpa server terpisah. Skema DDL (`schema.sql`) tetap dirancang standar SQL sehingga mudah dimigrasikan ke PostgreSQL.
- **Grain `fact_sales`:** Satu baris merepresentasikan satu *line item* produk (`stock_code`) pada satu transaksi invoice (`invoice`), lengkap dengan status klasifikasi (`SALE`, `CANCELLATION`, `RETURN_OR_NEG_QTY`, `INVALID_OR_ZERO_PRICE`).

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_SALES : "date_key"
    DIM_PRODUCT ||--o{ FACT_SALES : "product_key"
    DIM_CUSTOMER ||--o{ FACT_SALES : "customer_key"
    DIM_GEOGRAPHY ||--o{ FACT_SALES : "geography_key"

    DIM_DATE {
        INTEGER date_key PK
        TEXT full_date
        INTEGER day
        INTEGER month
        TEXT month_name
        INTEGER quarter
        INTEGER year
        INTEGER day_of_week
        TEXT day_name
        INTEGER is_weekend
    }

    DIM_PRODUCT {
        INTEGER product_key PK
        TEXT stock_code
        TEXT description
        INTEGER is_non_product_code
    }

    DIM_CUSTOMER {
        INTEGER customer_key PK
        INTEGER customer_id
    }

    DIM_GEOGRAPHY {
        INTEGER geography_key PK
        TEXT country
    }

    FACT_SALES {
        INTEGER sales_key PK
        INTEGER date_key FK
        INTEGER product_key FK
        INTEGER customer_key FK
        INTEGER geography_key FK
        TEXT invoice
        TEXT stock_code
        TEXT invoice_timestamp
        INTEGER quantity
        REAL unit_price
        REAL revenue
        REAL gross_sales
        REAL cancellation_amount
        REAL return_amount
        TEXT transaction_status
        INTEGER is_cancellation_invoice
        TEXT source_sheet
    }
```
