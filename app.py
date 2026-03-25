import streamlit as st
import pandas as pd
import sqlite3
import threading
import time
import plotly.graph_objects as go
import plotly.express as px
from agent import run_query
from realtime_sync import sync_live_prices

# ─── PAGE CONFIG ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Nifty 50 AI Terminal",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── PREMIUM CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

    /* ── Root Variables ── */
    :root {
        --bg-primary: #0a0e1a;
        --bg-secondary: #111827;
        --bg-card: rgba(17, 24, 39, 0.6);
        --bg-hover: rgba(56, 189, 248, 0.05);
        --border: rgba(255, 255, 255, 0.06);
        --border-glow: rgba(56, 189, 248, 0.15);
        --text-primary: #f1f5f9;
        --text-secondary: #94a3b8;
        --accent-blue: #38bdf8;
        --accent-violet: #818cf8;
        --accent-emerald: #34d399;
        --accent-rose: #fb7185;
        --accent-amber: #fbbf24;
    }

    /* ── Global Reset ── */
    [data-testid="stAppViewContainer"] {
        background: var(--bg-primary);
        color: var(--text-primary);
        font-family: 'Inter', -apple-system, sans-serif;
    }
    [data-testid="stHeader"] {
        background: transparent;
    }
    [data-testid="stToolbar"] {
        display: none;
    }

    /* ── Animated top accent bar ── */
    [data-testid="stAppViewContainer"]::before {
        content: '';
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        height: 3px;
        background: linear-gradient(90deg, var(--accent-blue), var(--accent-violet), var(--accent-emerald), var(--accent-blue));
        background-size: 300% 100%;
        animation: shimmer 4s ease infinite;
        z-index: 9999;
    }
    @keyframes shimmer {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d1321 0%, #111827 100%);
        border-right: 1px solid var(--border);
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: var(--text-secondary);
        font-size: 13px;
    }

    /* ── Headers ── */
    h1 {
        font-family: 'Inter', sans-serif !important;
        font-weight: 800 !important;
        background: linear-gradient(135deg, var(--accent-blue), var(--accent-violet));
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: -0.03em;
        font-size: 2rem !important;
    }
    h2, h3, h4 {
        font-family: 'Inter', sans-serif !important;
        font-weight: 700 !important;
        color: var(--text-primary) !important;
        letter-spacing: -0.02em;
    }

    /* ── Tabs ── */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0;
        background: var(--bg-secondary);
        border-radius: 12px;
        padding: 4px;
        border: 1px solid var(--border);
    }
    .stTabs [data-baseweb="tab"] {
        color: var(--text-secondary);
        background: transparent;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        font-size: 14px;
        padding: 10px 20px;
        transition: all 0.2s ease;
    }
    .stTabs [aria-selected="true"] {
        color: var(--accent-blue) !important;
        background: rgba(56, 189, 248, 0.1) !important;
        border: none !important;
        box-shadow: 0 0 20px rgba(56, 189, 248, 0.08);
    }
    .stTabs [data-baseweb="tab-highlight"] {
        display: none;
    }
    .stTabs [data-baseweb="tab-border"] {
        display: none;
    }

    /* ── Cards / DataFrames / Charts ── */
    .stDataFrame, .stPlotlyChart {
        background: var(--bg-card);
        border-radius: 12px;
        border: 1px solid var(--border);
        overflow: hidden;
    }

    /* ── Metrics ── */
    [data-testid="stMetric"] {
        background: var(--bg-card);
        padding: 18px 20px;
        border-radius: 14px;
        border: 1px solid var(--border);
        transition: all 0.25s ease;
    }
    [data-testid="stMetric"]:hover {
        border-color: var(--border-glow);
        box-shadow: 0 0 25px rgba(56, 189, 248, 0.06);
        transform: translateY(-2px);
    }
    [data-testid="stMetricValue"] {
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 24px !important;
        font-weight: 700 !important;
        color: var(--text-primary) !important;
    }
    [data-testid="stMetricLabel"] {
        color: var(--text-secondary) !important;
        font-size: 12px !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    [data-testid="stMetricDelta"] svg {
        display: none;
    }

    /* ── Chat ── */
    [data-testid="stChatMessage"] {
        background: var(--bg-card);
        border-radius: 16px;
        border: 1px solid var(--border);
        margin-bottom: 12px;
        padding: 16px 20px;
        backdrop-filter: blur(12px);
    }
    .stChatInputContainer {
        border-radius: 16px !important;
        background: var(--bg-secondary) !important;
        border: 1px solid var(--border-glow) !important;
    }
    .stChatInputContainer:focus-within {
        border-color: var(--accent-blue) !important;
        box-shadow: 0 0 20px rgba(56, 189, 248, 0.1) !important;
    }

    /* ── Buttons ── */
    .stButton>button {
        background: linear-gradient(135deg, var(--accent-blue), var(--accent-violet));
        color: white !important;
        border: none;
        border-radius: 10px;
        font-weight: 600;
        font-size: 13px;
        padding: 8px 18px;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        letter-spacing: 0.01em;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(56, 189, 248, 0.25);
    }
    .stButton>button:active {
        transform: translateY(0);
    }

    /* ── Select boxes / Inputs ── */
    [data-testid="stSelectbox"], [data-testid="stNumberInput"], [data-testid="stTextInput"] {
        background: transparent;
    }
    .stSelectbox > div > div, .stNumberInput > div > div > input,
    .stTextInput > div > div > input {
        background: var(--bg-secondary) !important;
        border: 1px solid var(--border) !important;
        border-radius: 10px !important;
        color: var(--text-primary) !important;
    }
    /* Widget labels (sidebar + main) */
    .stTextInput label, .stSelectbox label, .stNumberInput label {
        color: var(--text-secondary) !important;
        font-size: 13px !important;
        font-weight: 500 !important;
    }
    /* Sidebar-specific overrides */
    [data-testid="stSidebar"] label {
        color: #94a3b8 !important;
    }
    [data-testid="stSidebar"] .stTextInput > div > div > input {
        background: rgba(15, 23, 42, 0.8) !important;
        border: 1px solid rgba(56, 189, 248, 0.2) !important;
    }
    [data-testid="stSidebar"] .stTextInput > div > div > input:focus {
        border-color: var(--accent-blue) !important;
        box-shadow: 0 0 12px rgba(56, 189, 248, 0.15) !important;
    }

    /* ── Custom Scrollbar ── */
    ::-webkit-scrollbar {
        width: 6px;
        height: 6px;
    }
    ::-webkit-scrollbar-track {
        background: var(--bg-primary);
    }
    ::-webkit-scrollbar-thumb {
        background: rgba(255, 255, 255, 0.1);
        border-radius: 3px;
    }
    ::-webkit-scrollbar-thumb:hover {
        background: rgba(255, 255, 255, 0.2);
    }

    /* ── Expander ── */
    .streamlit-expanderHeader {
        background: var(--bg-card) !important;
        border-radius: 10px !important;
        color: var(--text-secondary) !important;
        font-weight: 500;
    }

    /* ── Info/Warning/Error ── */
    .stAlert {
        background: var(--bg-card);
        border-radius: 10px;
        border: 1px solid var(--border);
    }

    /* ── Live Pulse ── */
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.4; }
    }
    .live-dot {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: var(--accent-emerald);
        animation: pulse 2s ease-in-out infinite;
        margin-right: 6px;
        vertical-align: middle;
        box-shadow: 0 0 8px rgba(52, 211, 153, 0.5);
    }

    /* ── Heatmap cell ── */
    .heatmap-cell {
        display: inline-flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        border-radius: 8px;
        padding: 8px 4px;
        margin: 3px;
        min-width: 90px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        transition: all 0.2s ease;
        border: 1px solid transparent;
    }
    .heatmap-cell:hover {
        transform: scale(1.05);
        border-color: rgba(255,255,255,0.15);
    }
    .heatmap-cell .symbol {
        font-weight: 700;
        font-size: 12px;
        margin-bottom: 2px;
    }
    .heatmap-cell .price {
        font-size: 10px;
        opacity: 0.85;
    }

    /* ── Quick Prompt Buttons ── */
    .quick-prompt-btn {
        display: inline-block;
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 20px;
        padding: 8px 16px;
        color: var(--text-secondary);
        font-size: 13px;
        font-family: 'Inter', sans-serif;
        cursor: pointer;
        transition: all 0.2s ease;
        margin: 4px;
    }
    .quick-prompt-btn:hover {
        border-color: var(--accent-blue);
        color: var(--accent-blue);
        background: rgba(56, 189, 248, 0.05);
    }

    /* ── Section Divider ── */
    hr {
        border: none;
        border-top: 1px solid var(--border);
        margin: 24px 0;
    }

    /* ── Stat Card ── */
    .stat-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 20px;
        text-align: center;
        transition: all 0.25s ease;
    }
    .stat-card:hover {
        border-color: var(--border-glow);
        box-shadow: 0 4px 20px rgba(56, 189, 248, 0.06);
    }
    .stat-card .label {
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--text-secondary);
        margin-bottom: 6px;
    }
    .stat-card .value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 22px;
        font-weight: 700;
        color: var(--text-primary);
    }
</style>
""", unsafe_allow_html=True)


# ─── HELPER: DB CONNECTION ─────────────────────────────────────────────────────
def get_db_connection():
    conn = sqlite3.connect('market_data.db', timeout=10)
    conn.execute('PRAGMA journal_mode=WAL')
    return conn


# ─── HELPER: PLOTLY THEME ──────────────────────────────────────────────────────
PLOTLY_LAYOUT = dict(
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    font=dict(family='Inter, sans-serif', color='#94a3b8', size=12),
    margin=dict(l=20, r=20, t=40, b=20),
    xaxis=dict(
        gridcolor='rgba(255,255,255,0.04)',
        zerolinecolor='rgba(255,255,255,0.04)',
    ),
    yaxis=dict(
        gridcolor='rgba(255,255,255,0.04)',
        zerolinecolor='rgba(255,255,255,0.04)',
    ),
    hoverlabel=dict(
        bgcolor='#1e293b',
        bordercolor='rgba(255,255,255,0.1)',
        font=dict(color='#f1f5f9', family='Inter')
    ),
    legend=dict(
        bgcolor='rgba(0,0,0,0)',
        font=dict(color='#94a3b8'),
    ),
)


# ─── HELPER: HEATMAP CELL HTML ─────────────────────────────────────────────────
def heatmap_cell_html(symbol, price, change_pct):
    """Generate a colored heatmap cell for the market grid."""
    short_sym = symbol.replace('.NS', '')
    if change_pct > 2:
        bg = 'rgba(34, 197, 94, 0.35)'
        clr = '#4ade80'
    elif change_pct > 0:
        bg = 'rgba(34, 197, 94, 0.15)'
        clr = '#86efac'
    elif change_pct > -2:
        bg = 'rgba(239, 68, 68, 0.15)'
        clr = '#fca5a5'
    else:
        bg = 'rgba(239, 68, 68, 0.35)'
        clr = '#f87171'
    sign = '+' if change_pct >= 0 else ''
    return f"""<div class="heatmap-cell" style="background:{bg}; color:{clr};">
        <span class="symbol">{short_sym}</span>
        <span class="price">₹{price:,.1f}</span>
        <span>{sign}{change_pct:.2f}%</span>
    </div>"""


# ─── HELPER: SPARKLINE CHART (mini SVG) ────────────────────────────────────────
def make_sparkline(prices, color='#38bdf8'):
    """Generate a tiny inline Plotly sparkline figure."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        y=prices, mode='lines',
        line=dict(color=color, width=2),
        fill='tozeroy',
        fillcolor='rgba(56,189,248,0.08)',
        hoverinfo='skip',
    ))
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=0, r=0, t=0, b=0),
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        height=80, width=None,
        showlegend=False,
    )
    return fig


# ─── SIDEBAR ───────────────────────────────────────────────────────────────────
if "gemini_api_key" not in st.session_state:
    st.session_state.gemini_api_key = ""

with st.sidebar:
    st.markdown("""
    <div style="text-align:center; padding: 20px 0 10px 0;">
        <div style="font-size: 36px; margin-bottom: 4px;">⚡</div>
        <div style="font-family: 'Inter', sans-serif; font-weight: 800; font-size: 18px;
                    background: linear-gradient(135deg, #38bdf8, #818cf8);
                    -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
            NIFTY 50 AI
        </div>
        <div style="font-size: 11px; color: #64748b; letter-spacing: 0.1em; text-transform: uppercase;">
            Intelligence Terminal
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("---")

    # Sidebar API Key input
    key_set = bool(st.session_state.gemini_api_key)
    st.markdown(
        f"<div style='font-size:12px; margin-bottom:6px; color:"
        f"{'#34d399' if key_set else '#f87171'};'>"
        f"{'✓ API key active' if key_set else '✗ No API key — paste below'}</div>",
        unsafe_allow_html=True
    )
    sidebar_key = st.text_input("🔑 Gemini API Key", type="password",
                               placeholder="Paste your key here...",
                               value=st.session_state.gemini_api_key,
                               key="sidebar_key_input")
    if sidebar_key != st.session_state.gemini_api_key:
        st.session_state.gemini_api_key = sidebar_key
        st.rerun()

    st.caption("[Get API Key →](https://aistudio.google.com/app/apikey)")
    st.markdown("---")

    # Quick Stats
    try:
        conn = get_db_connection()
        total_stocks = pd.read_sql("SELECT COUNT(DISTINCT symbol) as c FROM stock_master", conn).iloc[0, 0]
        total_records = pd.read_sql("SELECT COUNT(*) as c FROM daily_prices", conn).iloc[0, 0]
        latest_date = pd.read_sql("SELECT MAX(trade_date) as d FROM daily_prices", conn).iloc[0, 0]
        live_count = pd.read_sql("SELECT COUNT(*) as c FROM live_prices", conn).iloc[0, 0]
        last_sync = pd.read_sql("SELECT MAX(last_updated) as t FROM live_prices", conn).iloc[0, 0]
        conn.close()
    except Exception:
        total_stocks = total_records = live_count = 0
        latest_date = last_sync = "N/A"

    st.markdown(f"""
    <div style="padding: 12px 0;">
        <div style="font-size: 11px; color: #64748b; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 12px;">System Status</div>
        <div style="display: flex; align-items: center; margin-bottom: 8px;">
            <span class="live-dot"></span>
            <span style="color: #34d399; font-size: 12px; font-weight: 600;">LIVE SYNC ACTIVE</span>
        </div>
        <div style="font-size: 12px; color: #94a3b8; line-height: 2;">
            📊 <b>{total_stocks}</b> stocks tracked<br>
            📁 <b>{total_records:,}</b> price records<br>
            🔄 <b>{live_count}</b> live feeds<br>
            📅 Latest: <b>{latest_date}</b><br>
            ⏱️ Sync: <b>{last_sync or 'Pending'}</b>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("""
    <div style="font-size: 11px; color: #475569; text-align: center; padding: 8px 0;">
        Powered by <b style="color:#94a3b8;">Gemini 2.5 Flash</b><br>
        LangChain · Plotly · Streamlit
    </div>
    """, unsafe_allow_html=True)


# ─── BACKGROUND SYNC THREAD ───────────────────────────────────────────────────
if "sync_thread" not in st.session_state:
    def background_sync():
        while True:
            try:
                sync_live_prices()
            except Exception as e:
                print(f"Background sync error: {e}")
            time.sleep(300)
    thread = threading.Thread(target=background_sync, daemon=True)
    thread.start()
    st.session_state.sync_thread = True


# ─── MAIN HEADER ──────────────────────────────────────────────────────────────
st.markdown("""
<div style="display: flex; align-items: center; gap: 12px; margin-bottom: 4px;">
    <h1 style="margin: 0; padding: 0;">Nifty 50 AI Terminal</h1>
</div>
<p style="color: #64748b; font-size: 14px; margin-top: 2px; margin-bottom: 20px;">
    Real-time market intelligence · AI-powered analysis · Advanced screening
    <span style="margin-left: 10px;"><span class="live-dot"></span><span style="color: #34d399; font-weight: 600; font-size: 12px;">MARKET DATA LIVE</span></span>
</p>
""", unsafe_allow_html=True)


# ─── TABS ─────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["📊 Dashboard", "💬 AI Chatbot", "🔎 Screener"])


# ═══════════════════════════════════════════════════════════════════════════════
#  TAB 1 — DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════
with tab1:
    try:
        conn = get_db_connection()

        # ── Check for live prices, fall back to daily ──
        live_df = pd.read_sql("SELECT * FROM live_prices", conn)
        has_live = not live_df.empty

        daily_latest = pd.read_sql("""
            SELECT m.symbol, m.company_name, m.sector, d.trade_date,
                   d.open_price, d.high_price, d.low_price, d.close_price, d.volume,
                   ROUND((d.close_price - d.open_price) / d.open_price * 100, 2) as daily_change
            FROM stock_master m
            JOIN daily_prices d ON m.symbol = d.symbol
            WHERE d.trade_date = (SELECT MAX(trade_date) FROM daily_prices)
            ORDER BY daily_change DESC
        """, conn)

        if daily_latest.empty:
            st.info("No market data found. Please run `data_ingestion.py` first to seed the database.")
        else:
            # ── Summary Metrics ──
            st.markdown("#### Market Overview")
            total_vol = daily_latest['volume'].sum()
            avg_change = daily_latest['daily_change'].mean()
            advancers = len(daily_latest[daily_latest['daily_change'] > 0])
            decliners = len(daily_latest[daily_latest['daily_change'] < 0])
            top_gainer = daily_latest.iloc[0]
            top_loser = daily_latest.iloc[-1]

            m1, m2, m3, m4, m5 = st.columns(5)
            m1.metric("Total Volume", f"{total_vol / 1e6:,.0f}M")
            m2.metric("Avg Change", f"{avg_change:+.2f}%")
            m3.metric("Advancers", f"{advancers}", f"{advancers}/{len(daily_latest)}")
            m4.metric("Top Gainer", top_gainer['symbol'].replace('.NS', ''), f"{top_gainer['daily_change']:+.2f}%")
            m5.metric("Top Loser", top_loser['symbol'].replace('.NS', ''), f"{top_loser['daily_change']:+.2f}%")

            st.markdown("---")

            # ── Market Heatmap ──
            st.markdown("#### 🗺️ Market Heatmap")
            st.caption("Color intensity reflects magnitude of daily price change")
            heatmap_html = '<div style="display: flex; flex-wrap: wrap; gap: 2px; justify-content: center;">'
            for _, row in daily_latest.iterrows():
                heatmap_html += heatmap_cell_html(row['symbol'], row['close_price'], row['daily_change'])
            heatmap_html += '</div>'
            st.markdown(heatmap_html, unsafe_allow_html=True)

            st.markdown("---")

            # ── Sector Performance ──
            st.markdown("#### 📈 Top Gainers vs Losers")
            col_gain, col_lose = st.columns(2)

            with col_gain:
                top5 = daily_latest.head(5)
                fig_gain = go.Figure()
                colors = ['#22c55e' if x >= 0 else '#ef4444' for x in top5['daily_change']]
                fig_gain.add_trace(go.Bar(
                    x=top5['daily_change'],
                    y=top5['symbol'].apply(lambda s: s.replace('.NS', '')),
                    orientation='h',
                    marker=dict(color=colors, cornerradius=6),
                    text=[f"{v:+.2f}%" for v in top5['daily_change']],
                    textposition='outside',
                    textfont=dict(color='#4ade80', size=12, family='JetBrains Mono'),
                ))
                fig_gain.update_layout(
                    **PLOTLY_LAYOUT,
                    title=dict(text='Top 5 Gainers', font=dict(size=14, color='#4ade80')),
                    height=260,
                    yaxis_autorange='reversed',
                    xaxis_visible=False,
                    showlegend=False,
                )
                st.plotly_chart(fig_gain, width='stretch', key='dashboard_gain_chart')

            with col_lose:
                bottom5 = daily_latest.tail(5).sort_values('daily_change')
                fig_lose = go.Figure()
                colors_l = ['#22c55e' if x >= 0 else '#ef4444' for x in bottom5['daily_change']]
                fig_lose.add_trace(go.Bar(
                    x=bottom5['daily_change'],
                    y=bottom5['symbol'].apply(lambda s: s.replace('.NS', '')),
                    orientation='h',
                    marker=dict(color=colors_l, cornerradius=6),
                    text=[f"{v:+.2f}%" for v in bottom5['daily_change']],
                    textposition='outside',
                    textfont=dict(color='#f87171', size=12, family='JetBrains Mono'),
                ))
                fig_lose.update_layout(
                    **PLOTLY_LAYOUT,
                    title=dict(text='Top 5 Losers', font=dict(size=14, color='#f87171')),
                    height=260,
                    yaxis_autorange='reversed',
                    xaxis_visible=False,
                    showlegend=False,
                )
                st.plotly_chart(fig_lose, width='stretch', key='dashboard_lose_chart')

            st.markdown("---")

            # ── Volume Leaders ──
            st.markdown("#### 📊 Volume Leaders")
            vol_top = daily_latest.sort_values('volume', ascending=False).head(10)
            fig_vol = go.Figure()
            fig_vol.add_trace(go.Bar(
                x=vol_top['symbol'].apply(lambda s: s.replace('.NS', '')),
                y=vol_top['volume'],
                marker=dict(
                    color=vol_top['daily_change'],
                    colorscale=[[0, '#ef4444'], [0.5, '#64748b'], [1, '#22c55e']],
                    cornerradius=6,
                    colorbar=dict(
                        title=dict(text='Change %', font=dict(color='#94a3b8', size=11)),
                        tickfont=dict(color='#94a3b8', size=10),
                        bgcolor='rgba(0,0,0,0)',
                        bordercolor='rgba(255,255,255,0.05)',
                        thickness=12, len=0.6,
                    ),
                ),
                text=[f"{v/1e6:.1f}M" for v in vol_top['volume']],
                textposition='outside',
                textfont=dict(color='#94a3b8', size=11, family='JetBrains Mono'),
            ))
            fig_vol.update_layout(
                **PLOTLY_LAYOUT,
                height=340,
                yaxis_visible=False,
                showlegend=False,
            )
            st.plotly_chart(fig_vol, width='stretch', key='dashboard_vol_chart')

        conn.close()

    except Exception as e:
        st.error(f"Dashboard Error: {e}")


# ═══════════════════════════════════════════════════════════════════════════════
#  TAB 2 — AI CHATBOT
# ═══════════════════════════════════════════════════════════════════════════════
with tab2:
    # ── Inline API Key (fallback if sidebar is unnoticed) ──
    if not st.session_state.gemini_api_key:
        with st.container():
            st.markdown("""
            <div style="background: rgba(56, 189, 248, 0.06); border: 1px solid rgba(56, 189, 248, 0.2);
                        border-radius: 12px; padding: 16px 20px; margin-bottom: 16px;
                        display: flex; align-items: center; gap: 12px;">
                <span style="font-size: 20px;">🔑</span>
                <span style="color: #94a3b8; font-size: 13px;">Enter your Gemini API key below or in the sidebar to use the AI chatbot.</span>
            </div>
            """, unsafe_allow_html=True)
            inline_key = st.text_input("Gemini API Key", type="password", 
                                      placeholder="Paste your API key here...", 
                                      key="inline_api_key", # Keep original key but sync to session_state
                                      label_visibility="collapsed")
            if inline_key:
                st.session_state.gemini_api_key = inline_key
                st.rerun()
            st.caption("[Get a free API Key →](https://aistudio.google.com/app/apikey)")
            st.markdown("---")

    st.markdown("""
    <div style="margin-bottom: 16px;">
        <span style="color: #64748b; font-size: 13px;">
            Ask questions in natural language — the AI translates them into SQL queries on your Nifty 50 database.
        </span>
    </div>
    """, unsafe_allow_html=True)

    # ── Quick Prompts ──
    quick_prompts = [
        "🔥 Top 5 gainers today",
        "📉 Worst performing stocks this week",
        "🏦 Compare HDFC Bank vs ICICI Bank",
        "📊 Highest volume stocks",
        "💰 Reliance price trend",
        "🏭 IT sector performance",
    ]

    qp_cols = st.columns(len(quick_prompts))
    selected_prompt = None
    for i, prompt in enumerate(quick_prompts):
        if qp_cols[i].button(prompt, key=f"qp_{i}", width='stretch'):
            selected_prompt = prompt

    st.markdown("---")

    # ── Chat State ──
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Display Chat History (Reversed: latest at top)
    for msg in reversed(st.session_state.messages):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("data") is not None:
                df = msg["data"]
                if len(df) > 1:
                    num_cols = df.select_dtypes(include=['number']).columns.tolist()
                    if len(num_cols) > 0:
                        chart_col = num_cols[0]
                        label_col = df.columns[0]
                        fig = go.Figure()
                        fig.add_trace(go.Scatter(
                            x=df[label_col], y=df[chart_col],
                            mode='lines+markers',
                            line=dict(color='#38bdf8', width=2.5),
                            marker=dict(size=5, color='#818cf8'),
                            fill='tozeroy',
                            fillcolor='rgba(56, 189, 248, 0.06)',
                            name=chart_col,
                        ))
                        fig.update_layout(**PLOTLY_LAYOUT, height=300, showlegend=False,
                                          title=dict(text=chart_col.replace('_', ' ').title(),
                                                     font=dict(size=13, color='#94a3b8')))
                        st.plotly_chart(fig, width='stretch', key=f"chat_hist_{hash(msg['content'])}_{msg.get('sql', i)}")
                with st.expander("🔍 View Raw Data & SQL"):
                    st.dataframe(df, width='stretch')
                    st.code(msg.get("sql", "-- No SQL"), language="sql")

    # ── Chat Input ──
    chat_input = st.chat_input("Ask about Reliance trends, highest volume stocks, sector comparisons...")

    # Use quick prompt if selected
    active_prompt = selected_prompt or chat_input

    if active_prompt:
        # Clean emoji prefix from quick prompts
        clean_prompt = active_prompt
        for emoji in ['🔥', '📉', '🏦', '📊', '💰', '🏭']:
            clean_prompt = clean_prompt.replace(emoji, '').strip()

        if not st.session_state.gemini_api_key:
            st.warning("⚠️ Please enter your Gemini API key in the sidebar.")
        else:
            st.session_state.messages.append({"role": "user", "content": clean_prompt})
            with st.spinner("⚡ Analyzing your query..."):
                result = run_query(clean_prompt, st.session_state.gemini_api_key)
            if isinstance(result, dict):
                answer = result.get("answer", "No answer found.")
                df = result.get("data")
                sql = result.get("sql")
                st.session_state.messages.append({
                    "role": "assistant", "content": answer, "data": df, "sql": sql,
                })
            else:
                st.session_state.messages.append({
                    "role": "assistant", "content": f"Error: {result}", "data": None, "sql": None,
                })
            st.rerun()


# ═══════════════════════════════════════════════════════════════════════════════
#  TAB 3 — SCREENER
# ═══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown("#### 🔎 Intelligent Market Screener")
    st.caption("Filter, sort, and analyze Nifty 50 stocks with real-time data")

    try:
        conn = get_db_connection()
        master_df = pd.read_sql("SELECT symbol, company_name, sector FROM stock_master", conn)

        # ── Filters ──
        st.markdown("")
        f1, f2, f3, f4 = st.columns(4)
        with f1:
            sector_filter = st.selectbox("Sector", options=["All Sectors"] + sorted(master_df['sector'].unique().tolist()))
        with f2:
            min_vol = st.number_input("Min Volume", min_value=0, value=0, step=100_000, format="%d")
        with f3:
            min_price = st.number_input("Min Price (₹)", min_value=0.0, value=0.0, step=100.0, format="%.0f")
        with f4:
            sort_by = st.selectbox("Sort By", options=["Daily Change %", "Volume", "Close Price", "Symbol"])

        sort_col_map = {
            "Daily Change %": "daily_change",
            "Volume": "volume",
            "Close Price": "close_price",
            "Symbol": "symbol",
        }

        # ── Query ──
        query = """
            SELECT m.symbol, m.company_name, m.sector, d.trade_date,
                   d.open_price, d.high_price, d.low_price, d.close_price, d.volume,
                   ROUND((d.close_price - d.open_price) / d.open_price * 100, 2) as daily_change
            FROM stock_master m
            JOIN daily_prices d ON m.symbol = d.symbol
            WHERE d.trade_date = (SELECT MAX(trade_date) FROM daily_prices)
        """
        screen_df = pd.read_sql(query, conn)

        # ── Fetch sparkline data (last 7 trading days per stock) ──
        sparkline_query = """
            SELECT symbol, close_price, trade_date
            FROM daily_prices
            WHERE trade_date >= (SELECT date(MAX(trade_date), '-10 days') FROM daily_prices)
            ORDER BY trade_date
        """
        spark_raw = pd.read_sql(sparkline_query, conn)
        conn.close()

        if not screen_df.empty:
            # Apply filters
            if sector_filter != "All Sectors":
                screen_df = screen_df[screen_df['sector'] == sector_filter]
            screen_df = screen_df[(screen_df['volume'] >= min_vol) & (screen_df['close_price'] >= min_price)]

            sort_col = sort_col_map[sort_by]
            ascending = sort_by == "Symbol"
            screen_df = screen_df.sort_values(by=sort_col, ascending=ascending)

            # ── Top Performers ──
            st.markdown("---")
            st.markdown("##### 🏆 Top Performers in Selection")
            top3 = screen_df.sort_values('daily_change', ascending=False).head(3)
            tc1, tc2, tc3 = st.columns(3)
            for col, (_, row) in zip([tc1, tc2, tc3], top3.iterrows()):
                delta_color = "normal" if row['daily_change'] >= 0 else "inverse"
                col.metric(
                    label=row['symbol'].replace('.NS', ''),
                    value=f"₹{row['close_price']:,.1f}",
                    delta=f"{row['daily_change']:+.2f}%",
                )

            st.markdown("---")

            # ── Results Table with Sparklines ──
            st.markdown(f"##### Showing {len(screen_df)} stocks")

            # Build display dataframe
            display_df = screen_df[['symbol', 'company_name', 'sector', 'close_price', 'volume', 'daily_change']].copy()
            display_df.columns = ['Symbol', 'Company', 'Sector', 'Close (₹)', 'Volume', 'Change %']
            display_df['Symbol'] = display_df['Symbol'].apply(lambda s: s.replace('.NS', ''))
            display_df['Volume'] = display_df['Volume'].apply(lambda v: f"{v/1e6:.1f}M" if v >= 1e6 else f"{v/1e3:.0f}K")

            # Color the change column using styled dataframe
            def color_change(val):
                try:
                    v = float(str(val).replace('%', ''))
                    if v > 0:
                        return 'color: #4ade80; font-weight: 600'
                    elif v < 0:
                        return 'color: #f87171; font-weight: 600'
                except:
                    pass
                return 'color: #94a3b8'

            styled = display_df.style.map(color_change, subset=['Change %'])
            st.dataframe(styled, width='stretch', hide_index=True, height=450)

            # ── Sparkline Gallery ──
            st.markdown("---")
            st.markdown("##### 📈 Price Trends (Last 7 Days)")
            spark_symbols = screen_df['symbol'].head(12).tolist()
            spark_cols = st.columns(4)
            for i, sym in enumerate(spark_symbols):
                sym_data = spark_raw[spark_raw['symbol'] == sym]
                if not sym_data.empty:
                    prices = sym_data['close_price'].tolist()
                    change = screen_df[screen_df['symbol'] == sym]['daily_change'].values
                    clr = '#4ade80' if (len(change) > 0 and change[0] >= 0) else '#f87171'
                    fig = make_sparkline(prices, clr)
                    with spark_cols[i % 4]:
                        st.markdown(f"<div style='text-align:center; font-size:12px; font-weight:600; color:#94a3b8; font-family:JetBrains Mono;'>{sym.replace('.NS','')}</div>", unsafe_allow_html=True)
                        st.plotly_chart(fig, width='stretch', key=f"spark_{sym}")

        else:
            st.info("No data found. Please run `data_ingestion.py` to seed the database.")

    except Exception as e:
        st.error(f"Screener Error: {e}")
