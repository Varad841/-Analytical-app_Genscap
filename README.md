# Quantitative Analytics Dashboard

## Overview
This is a full-stack real-time analytical application designed for quantitative traders. It ingests live tick data from Binance Futures, stores it in a local SQLite database, and creates a real-time dashboard for monitoring statistical arbitrage opportunities (Spread, Z-Score, Hedge Ratios).

## Features
- **Real-time Data Ingestion:** Connects to Binance WebSocket (`btcusdt`, `ethusdt`, etc.) and stores tick-level data.
- **Persistent Storage:** SQLite database (`market_data.db`) for efficient local storage and retrieval.
- **Analytics Engine:**
    - Dynamic Hedge Ratio calculation (OLS).
    - Real-time Spread & Z-Score monitoring.
    - Stationarity testing (ADF Test).
    - Rolling Window configuration.
- **Interactive Dashboard:** built with Streamlit & Plotly.
    - Live Price Charts.
    - Visual Spread & Z-Score tracking.
    - Configurable Alerts.
    - Data Export to CSV.

## Quick Start

### Prerequisites
- Python 3.8+
- Internet connection (for Binance WebSocket)

### Installation
1.  Clone the repository or navigate to the project folder.
2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

### Usage

1.  **Start Data Ingestion** (Run in a separate terminal):
    ```bash
    python ingestion.py
    ```
    *Note: Let this run for a few minutes to collect initial data.*

2.  **Launch Dashboard**:
    ```bash
    streamlit run app.py
    ```

## Architecture Design

### Components
1.  **Data Source:** Binance WebSocket API (Futures).
2.  **Ingestion Layer (`ingestion.py`):**
    - Threaded WebSocket client.
    - In-memory buffering (1s flush) to minimize I/O.
3.  **Storage Layer (`database.py`):**
    - SQLite database.
    - `trades` table for raw high-frequency data.
4.  **Analytics Layer (`analytics.py`):**
    - `calculate_hedge_ratio`: OLS regression for beta.
    - `calculate_zscore`: Rolling mean/std deviation.
    - `perform_adf_test`: Augmented Dickey-Fuller test for stationarity.
5.  **Frontend (`app.py`):**
    - Streamlit for UI.
    - Plotly for interactive charting.
    - Polling mechanism to fetch fresh data from DB.

### Design Decisions
- **Modularity:** Ingestion is decoupled from the dashboard. The dashboard reads from the DB, allowing the ingestion to run independently and robustly.
- **SQLite:** Chosen for simplicity and "runnable" single-file deliverable. Easy to swap for TimescaleDB or KDB+ in production.
- **Streamlit:** Rapid development of interactive data apps. Chosen for its native support for Python data science libraries.
- **Raw Data Storage:** Storing raw ticks allows for maximum flexibility in resampling (1s, 1m, 5n) at query time.

## Transparency Note
See `TRANSPARENCY.md` for details on AI tool usage during development.
