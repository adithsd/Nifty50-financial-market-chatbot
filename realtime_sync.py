import yfinance as yf
import sqlite3
import datetime
import time
import pandas as pd

NIFTY_50_TICKERS = [
    "ADANIENT.NS", "ADANIPORTS.NS", "APOLLOHOSP.NS", "ASIANPAINT.NS", "AXISBANK.NS",
    "BAJAJ-AUTO.NS", "BAJFINANCE.NS", "BAJAJFINSV.NS", "BPCL.NS", "BHARTIARTL.NS",
    "BRITANNIA.NS", "CIPLA.NS", "COALINDIA.NS", "DIVISLAB.NS", "DRREDDY.NS",
    "EICHERMOT.NS", "GRASIM.NS", "HCLTECH.NS", "HDFCBANK.NS", "HDFCLIFE.NS",
    "HEROMOTOCO.NS", "HINDALCO.NS", "HINDUNILVR.NS", "ICICIBANK.NS", "ITC.NS",
    "INDUSINDBK.NS", "INFY.NS", "JSWSTEEL.NS", "KOTAKBANK.NS", "LT.NS",
    "LTIM.NS", "M&M.NS", "MARUTI.NS", "NTPC.NS", "NESTLEIND.NS",
    "ONGC.NS", "POWERGRID.NS", "RELIANCE.NS", "SBILIFE.NS", "SBIN.NS",
    "SUNPHARMA.NS", "TCS.NS", "TATACONSUM.NS", "TATAMOTORS.NS", "TATASTEEL.NS",
    "TECHM.NS", "TITAN.NS", "ULTRACEMCO.NS", "WIPRO.NS", "SHRIRAMFIN.NS"
]

def sync_live_prices():
    """Fetches LTP for all tickers and updates the live_prices table."""
    conn = sqlite3.connect('market_data.db', timeout=10)
    conn.execute('PRAGMA journal_mode=WAL')
    cursor = conn.cursor()
    
    print(f"[{datetime.datetime.now()}] Starting live price sync...")
    
    try:
        # Fetch data for all tickers in bulk for efficiency
        # Using yfinance to get the latest info
        # Note: yfinance .info can be slow, but it provides the 'regularMarketPrice'
        
        for ticker in NIFTY_50_TICKERS:
            try:
                stock = yf.Ticker(ticker)
                # fast_info is better for just price and change
                info = stock.fast_info
                
                last_price = info.last_price
                # Calculate change % if possible (some fast_info may vary)
                # Fallback to 0 if not available
                prev_close = info.previous_close
                change_pct = ((last_price - prev_close) / prev_close * 100) if prev_close else 0
                
                cursor.execute('''
                    INSERT OR REPLACE INTO live_prices (symbol, last_price, change_pct, last_updated)
                    VALUES (?, ?, ?, ?)
                ''', (ticker, float(last_price), float(change_pct), datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
                
                # Commit after each ticker to avoid long locks during the 50-stock loop
                conn.commit()
                time.sleep(0.1) # Small delay to reduce contention
            except Exception as e:
                print(f"Error syncing {ticker}: {e}")
        
        print(f"[{datetime.datetime.now()}] Sync complete.")
    except Exception as e:
        print(f"Sync failed: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    # RUN THIS AS A BACKGROUND WORKER OR LOOP
    while True:
        sync_live_prices()
        print("Sleeping for 5 minutes...")
        time.sleep(300) # Sync every 5 minutes
