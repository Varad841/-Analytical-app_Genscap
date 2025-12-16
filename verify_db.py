from database import get_connection
import pandas as pd

try:
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM trades LIMIT 10", conn)
    print("Raw Data Sample:")
    print(df)
    
    c = conn.cursor()
    c.execute("SELECT count(*) FROM trades")
    total = c.fetchone()[0]
    print(f"Total Rows: {total}")
    
    c.execute("SELECT DISTINCT symbol FROM trades")
    syms = c.fetchall()
    print(f"Symbols found: {syms}")
    
    conn.close()
except Exception as e:
    print(f"Error: {e}")
