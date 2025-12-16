import sqlite3
import pandas as pd
from datetime import datetime

DB_NAME = "market_data.db"

def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def init_db():
    conn = get_connection()
    c = conn.cursor()
    # Table for raw ticks
    c.execute('''
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME,
            symbol TEXT,
            price REAL,
            quantity REAL
        )
    ''')
    # Table for 1s aggregated bars (optional logic later, or we build on fly)
    # Keeping it simple: Raw ticks only for now as requested "ingest stream... and store it"
    
    conn.commit()
    conn.close()

def insert_trades(trades_data):
    """
    trades_data: list of tuples (timestamp, symbol, price, quantity)
    """
    if not trades_data:
        return
    conn = get_connection()
    c = conn.cursor()
    c.executemany('INSERT INTO trades (timestamp, symbol, price, quantity) VALUES (?, ?, ?, ?)', trades_data)
    conn.commit()
    conn.close()

def load_trades(symbol, start_time=None):
    conn = get_connection()
    query = "SELECT timestamp, price, quantity FROM trades WHERE symbol = ?"
    params = [symbol]
    if start_time:
        query += " AND timestamp >= ?"
        params.append(start_time)
    
    df = pd.read_sql(query, conn, params=params)
    df['timestamp'] = pd.to_datetime(df['timestamp'], format='mixed')
    conn.close()
    return df
