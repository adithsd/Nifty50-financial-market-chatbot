# ⚡ Nifty 50 AI Terminal

A real-time market intelligence app for Nifty 50 stocks, powered by a LangChain + Gemini 2.5 Flash agent that translates natural language into SQL queries on a live SQLite database.

![Python](https://img.shields.io/badge/Python-3.10+-blue?style=flat-square&logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-1.x-red?style=flat-square&logo=streamlit)
![LangChain](https://img.shields.io/badge/LangChain-0.x-green?style=flat-square)
![SQLite](https://img.shields.io/badge/SQLite-3-lightgrey?style=flat-square&logo=sqlite)

---
## Preview

![Dashboard](assets/dashboard.png)
![Chatbot](assets/chatbot.png)
![Screener](assets/screener.png)
## What it does

- **Dashboard** — Live heatmap, top gainers/losers, volume leaders, and market overview metrics for all 50 Nifty stocks
- **AI Chatbot** — Ask questions in plain English ("Which IT stocks gained the most this week?") and get answers backed by live SQL queries
- **Screener** — Filter and sort stocks by price, volume, sector, and daily change; includes 7-day sparkline charts for each stock

The app runs a background sync thread that refreshes live prices from yfinance every 5 minutes while the Streamlit session is active.

---

## Architecture

```
yfinance API
    │
    ├── data_ingestion.py   → Seeds SQLite DB with 1-month historical data (run once)
    └── realtime_sync.py    → Refreshes live prices every 5 min (background thread)
                                        │
                                  market_data.db (SQLite)
                                  ├── stock_master    (50 rows)
                                  ├── daily_prices    (~980+ rows)
                                  └── live_prices     (50 rows, updated live)
                                        │
                                   agent.py
                                   ├── LangChain SQLDatabase
                                   └── Gemini 2.5 Flash → SQL → Answer
                                        │
                                     app.py (Streamlit UI)
```

---

## Tech Stack

| Layer | Tool |
|---|---|
| UI | Streamlit + Plotly |
| AI Agent | LangChain + Gemini 2.5 Flash |
| Data Source | yfinance (NSE via Yahoo Finance) |
| Database | SQLite (WAL mode) |
| Styling | Custom CSS (dark terminal theme) |

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/indian-financial-market-chatbot.git
cd indian-financial-market-chatbot
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Seed the database

Run this once to fetch 1 month of historical data for all 50 Nifty stocks:

```bash
python data_ingestion.py
```

### 5. Run the app

```bash
streamlit run app.py
```

Enter your [Gemini API key](https://aistudio.google.com/app/apikey) in the sidebar to enable the AI chatbot.

---

## Environment Variables

No `.env` file required — the Gemini API key is entered at runtime via the Streamlit UI. If you prefer to hardcode it for local development, you can set:

```bash
export GOOGLE_API_KEY=your_key_here
```

---

## Project Structure

```
├── app.py               # Streamlit UI — Dashboard, Chatbot, Screener tabs
├── agent.py             # LangChain + Gemini SQL agent
├── data_ingestion.py    # One-time DB seeding script
├── realtime_sync.py     # Background live price sync worker
├── market_data.db       # SQLite database (auto-created by data_ingestion.py)
├── requirements.txt
└── README.md
```

---

## Sample Queries

The chatbot understands natural language and routes to the correct table automatically:

- *"Show me the top 5 gainers today"*
- *"What is the current price of Reliance?"*
- *"Compare HDFC Bank and ICICI Bank closing prices over the last week"*
- *"Which stocks had the highest trading volume?"*
- *"What was Infosys's high and low price yesterday?"*

---

## Notes

- Market data is sourced from Yahoo Finance via `yfinance`. Since yfinance scrapes 
  Yahoo Finance's backend rather than using an official API, it occasionally breaks 
  when Yahoo changes their endpoints. If you see unexpected errors from yfinance, run:
```bash
  pip install --upgrade yfinance
```
  This fixes most issues within minutes of the yfinance maintainers pushing a patch.

- The app is intended for personal use and learning — not for trading decisions.

- Live sync runs only while the Streamlit app is active. For continuous background 
  sync, run `realtime_sync.py` as a separate process.
