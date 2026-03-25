import yfinance as yf
import datetime
import sqlite3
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

def initialize_database():
    conn = sqlite3.connect('market_data.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS stock_master (
            symbol TEXT PRIMARY KEY,
            company_name TEXT,
            sector TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS daily_prices (
            trade_date DATE,
            symbol TEXT,
            open_price REAL,
            high_price REAL,
            low_price REAL,
            close_price REAL,
            volume INTEGER,
            PRIMARY KEY (trade_date, symbol),
            FOREIGN KEY (symbol) REFERENCES stock_master (symbol)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS live_prices (
            symbol TEXT PRIMARY KEY,
            last_price REAL,
            change_pct REAL,
            last_updated DATETIME,
            FOREIGN KEY (symbol) REFERENCES stock_master (symbol)
        )
    ''')
    
    conn.commit()
    return conn

def fetch_and_store_data(conn):
    cursor = conn.cursor()
    for ticker in NIFTY_50_TICKERS:
        print(f"Fetching data for {ticker}...")
        try:
            # Add to stock_master
            company_name = ticker.replace('.NS', '')
            cursor.execute('''
                INSERT OR IGNORE INTO stock_master (symbol, company_name, sector) 
                VALUES (?, ?, ?)
            ''', (ticker, company_name, 'Nifty 50'))

            # Fetch 1 month historical data
            stock = yf.Ticker(ticker)
            hist = stock.history(period="1mo")
            
            for date, row in hist.iterrows():
                trade_date = date.strftime('%Y-%m-%d')
                cursor.execute('''
                    INSERT OR REPLACE INTO daily_prices 
                    (trade_date, symbol, open_price, high_price, low_price, close_price, volume)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    trade_date,
                    ticker,
                    float(row['Open']),
                    float(row['High']),
                    float(row['Low']),
                    float(row['Close']),
                    int(row['Volume'])
                ))
            conn.commit()
        except Exception as e:
            print(f"Failed to process {ticker}: {e}")

if __name__ == '__main__':
    print("Initializing Database...")
    conn = initialize_database()
    print("Fetching and Storing Data...")
    fetch_and_store_data(conn)
    print("Data ingestion complete!")
    conn.close()
