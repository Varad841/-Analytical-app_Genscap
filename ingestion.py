import json
import threading
import time
import websocket
import datetime
from database import init_db, insert_trades

# Symbols to track
SYMBOLS = ['btcusdt', 'ethusdt', 'solusdt', 'bnbusdt']

# Buffer settings
BUFFER = []
BUFFER_LOCK = threading.Lock()
FLUSH_INTERVAL = 1.0  # seconds

def on_message(ws, message):
    try:
        data = json.loads(message)
        
        # Handle Combined Streams wrapper
        if 'stream' in data and 'data' in data:
            data = data['data']
            
        # Event type 'trade'
        if data.get('e') == 'trade':
            # Extract standard fields
            # T: Trade time, s: Symbol, p: Price, q: Quantity
            ts = datetime.datetime.fromtimestamp(data['T'] / 1000.0)
            sym = data['s'].lower()
            price = float(data['p'])
            qty = float(data['q'])
            
            with BUFFER_LOCK:
                BUFFER.append((ts, sym, price, qty))
                
    except Exception as e:
        print(f"Error processing message: {e}")

def on_error(ws, error):
    print(f"WebSocket Error: {error}")

def on_close(ws, close_status_code, close_msg):
    print("WebSocket Closed")

def on_open(ws):
    print(f"Connected to Binance WebSocket for {SYMBOLS}")

def run_db_flusher():
    while True:
        time.sleep(FLUSH_INTERVAL)
        with BUFFER_LOCK:
            if not BUFFER:
                continue
            data_to_insert = BUFFER.copy()
            BUFFER.clear()
        
        try:
            insert_trades(data_to_insert)
            print(f"Inserted {len(data_to_insert)} trades.", end='\r')
        except Exception as e:
            print(f"DB Insert Error: {e}")

def start_ingestion():
    # Construct stream URL
    # Format: wss://fstream.binance.com/ws/<symbol>@trade
    # Combined: wss://fstream.binance.com/stream?streams=<symbol>@trade/<symbol>@trade...
    
    # Using fstream (Futures) as per user provided HTML example
    base_url = "wss://fstream.binance.com/stream?streams="
    streams = [f"{s}@trade" for s in SYMBOLS]
    url = base_url + "/".join(streams)
    
    print(f"Connecting to {url}")
    
    ws = websocket.WebSocketApp(
        url,
        on_open=on_open,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close
    )
    
    # Start DB flusher thread
    flusher = threading.Thread(target=run_db_flusher, daemon=True)
    flusher.start()
    
    # Run WebSocket (blocking)
    while True:
        try:
            ws.run_forever()
            time.sleep(2) # Reconnect delay
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Connection error: {e}")
            time.sleep(5)

if __name__ == "__main__":
    init_db()
    try:
        start_ingestion()
    except KeyboardInterrupt:
        print("\nStopping ingestion...")
