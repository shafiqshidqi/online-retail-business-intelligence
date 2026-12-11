# BI Web Dashboard — Quickstart

Aplikasi web **Retail Sales & Customer Intelligence System** berbasis FastAPI + HTML/CSS/JS + Plotly.js.

## Menjalankan Aplikasi Web
```bash
pip install -r requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
Akses di browser: `http://127.0.0.1:8000/`

## Menjalankan Pengujian Web & API
```bash
python -m pytest tests/test_web_dashboard.py -v
```

## Versi Arsip (Streamlit)
`app.py` dipertahankan sebagai arsip versi sebelumnya:
```bash
streamlit run app.py
```
