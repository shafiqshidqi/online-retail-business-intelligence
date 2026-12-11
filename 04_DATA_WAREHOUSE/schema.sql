-- Star Schema DDL for Retail Sales & Customer Intelligence System
-- Engine: SQLite 3 (PostgreSQL/MySQL not available in local environment)
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_sales;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_geography;

CREATE TABLE dim_date (
    date_key INTEGER PRIMARY KEY,          -- YYYYMMDD
    full_date TEXT NOT NULL UNIQUE,        -- YYYY-MM-DD
    day INTEGER NOT NULL,
    month INTEGER NOT NULL,
    month_name TEXT NOT NULL,
    quarter INTEGER NOT NULL,
    year INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL,          -- 0=Monday .. 6=Sunday
    day_name TEXT NOT NULL,
    is_weekend INTEGER NOT NULL
);

CREATE TABLE dim_product (
    product_key INTEGER PRIMARY KEY AUTOINCREMENT,
    stock_code TEXT NOT NULL UNIQUE,
    description TEXT,                      -- NULL if not available in source
    is_non_product_code INTEGER NOT NULL
);

CREATE TABLE dim_customer (
    customer_key INTEGER PRIMARY KEY,      -- -1 reserved for Unidentified Customer
    customer_id INTEGER UNIQUE             -- NULL for unidentified transactions
);

CREATE TABLE dim_geography (
    geography_key INTEGER PRIMARY KEY AUTOINCREMENT,
    country TEXT NOT NULL UNIQUE
);

CREATE TABLE fact_sales (
    sales_key INTEGER PRIMARY KEY AUTOINCREMENT,
    date_key INTEGER NOT NULL,
    product_key INTEGER NOT NULL,
    customer_key INTEGER NOT NULL,
    geography_key INTEGER NOT NULL,
    invoice TEXT NOT NULL,
    stock_code TEXT NOT NULL,
    invoice_timestamp TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL,
    revenue REAL NOT NULL,
    gross_sales REAL NOT NULL,
    cancellation_amount REAL NOT NULL,
    return_amount REAL NOT NULL,
    transaction_status TEXT NOT NULL,
    is_cancellation_invoice INTEGER NOT NULL,
    source_sheet TEXT,
    FOREIGN KEY (date_key) REFERENCES dim_date(date_key),
    FOREIGN KEY (product_key) REFERENCES dim_product(product_key),
    FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
    FOREIGN KEY (geography_key) REFERENCES dim_geography(geography_key)
);

CREATE INDEX idx_fact_date ON fact_sales(date_key);
CREATE INDEX idx_fact_product ON fact_sales(product_key);
CREATE INDEX idx_fact_customer ON fact_sales(customer_key);
CREATE INDEX idx_fact_geography ON fact_sales(geography_key);
CREATE INDEX idx_fact_status ON fact_sales(transaction_status);
CREATE INDEX idx_fact_invoice ON fact_sales(invoice);
CREATE INDEX idx_fact_ts ON fact_sales(invoice_timestamp DESC);
