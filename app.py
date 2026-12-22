
import streamlit as st

st.set_page_config(
    page_title="Sniper AI",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# -----------------------------
# SNIPER AI DESIGN
# -----------------------------

st.markdown("""
<style>
.stApp {
    background: #080d16;
    color: #f4f7ff;
}
.block-container {
    padding: 1.2rem 1rem;
    max-width: 1400px;
}
.main-title {
    font-size: 42px;
    font-weight: 900;
    color: white;
    letter-spacing: 1px;
}
.subtitle {
    color: #9fb3cc;
    font-size: 15px;
}
.market-card {
    background: linear-gradient(145deg,#172233,#0c1420);
    border: 1px solid #34465e;
    border-radius: 13px;
    padding: 15px;
    margin-bottom: 12px;
    min-height: 175px;
}
.market-name {
    font-size: 21px;
    font-weight: 800;
    color: white;
}
.market-type {
    font-size: 12px;
    color: #aabbd0;
}
.signal {
    display: inline-block;
    padding: 5px 13px;
    border-radius: 20px;
    font-weight: 900;
    font-size: 14px;
    color: white;
}
.wait { background: #52647b; }
.buy { background: #00b83f; }
.sell { background: #e6293e; }
.details {
    color: #e0e8f5;
    font-size: 13px;
    line-height: 1.8;
    margin-top: 12px;
}
.section-title {
    font-size: 22px;
    font-weight: 800;
    color: white;
    margin-top: 18px;
}
.status-box {
    background: #172438;
    border: 1px solid #29486d;
    padding: 13px;
    border-radius: 12px;
    color: #9bc8ff;
}
.summary {
    background: #111c2b;
    border: 1px solid #34465e;
    padding: 15px;
    border-radius: 13px;
    text-align: center;
}
.footer {
    text-align: center;
    color: #8fa5bf;
    font-size: 12px;
    padding: 20px 0;
}
</style>
""", unsafe_allow_html=True)

# -----------------------------
# MARKETS
# -----------------------------

MARKETS = [
    ("XAUUSD", "Gold vs USD"),
    ("XAUGBP", "Gold vs GBP"),
    ("XAUEUR", "Gold vs EUR"),
    ("XAUAUD", "Gold vs AUD"),
    ("XAGUSD", "Silver vs USD"),
    ("XAGEUR", "Silver vs EUR"),
    ("NAS100", "US Tech 100"),
    ("US30", "Dow Jones 30"),
    ("US500", "S&P 500")
]

# No live feed is connected yet.
# Never invent prices or signals.
MARKET_DATA = {
    symbol: {
        "signal": "WAIT",
        "entry": None,
        "stop": None,
        "target": None,
        "reason": "Waiting for FBS data connection."
    }
    for symbol, description in MARKETS
}

# -----------------------------
# HEADER
# -----------------------------

header_left, header_right = st.columns([3, 1])

with header_left:
    st.markdown(
        '<div class="main-title">🎯 SNIPER <span style="color:#f4dc00">AI</span></div>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<div class="subtitle">ICT 9-Market Scanner | 15-Minute Analysis | Signals Only</div>',
        unsafe_allow_html=True
    )

with header_right:
    st.markdown(
        '<div style="text-align:right;color:#ffbd45;font-weight:bold;">● FBS DISCONNECTED</div>',
        unsafe_allow_html=True
    )

st.divider()

# -----------------------------
# CONNECTION STATUS
# -----------------------------

st.markdown("""
<div class="status-box">
<b>MARKET DATA STATUS: NOT CONNECTED</b><br>
The nine-market dashboard is ready. Connect the FBS live data feed
before enabling real BUY and SELL signals.
</div>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="section-title">⚡ LIVE MARKET SCANNER</div>',
    unsafe_allow_html=True
)

st.caption("All nine instruments | ICT strategy | 15-minute timeframe only")

# -----------------------------
# MARKET CARDS
# -----------------------------

buy_count = 0
sell_count = 0
wait_count = 0

for row in range(3):
    columns = st.columns(3)

    for col_index in range(3):
        market_index = row * 3 + col_index
        symbol, description = MARKETS[market_index]
        info = MARKET_DATA[symbol]

        signal = info["signal"]

        if signal == "BUY":
            signal_class = "buy"
            buy_count += 1
        elif signal == "SELL":
            signal_class = "sell"
            sell_count += 1
        else:
            signal_class = "wait"
            wait_count += 1

        entry = info["entry"] if info["entry"] is not None else "—"
        stop = info["stop"] if info["stop"] is not None else "—"
        target = info["target"] if info["target"] is not None else "—"

        with columns[col_index]:
            st.markdown(f"""
            <div class="market-card">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <div>
                        <div class="market-name">{symbol}</div>
                        <div class="market-type">{description}</div>
                    </div>
                    <span class="signal {signal_class}">{signal}</span>
                </div>
                <div class="details">
                    Entry: <b>{entry}</b><br>
                    Stop Loss: <b>{stop}</b><br>
                    Take Profit: <b>{target}</b><br>
                    <span style="color:#9fb3cc;">{info["reason"]}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

# -----------------------------
# SIGNAL SUMMARY
# -----------------------------

st.markdown(
    '<div class="section-title">📊 SNIPER SIGNAL SUMMARY</div>',
    unsafe_allow_html=True
)

c1, c2, c3 = st.columns(3)

with c1:
    st.markdown(
        f'<div class="summary"><h2 style="color:#00e65c">{buy_count}</h2>BUY SETUPS</div>',
        unsafe_allow_html=True
    )

with c2:
    st.markdown(
        f'<div class="summary"><h2 style="color:#ff334b">{sell_count}</h2>SELL SETUPS</div>',
        unsafe_allow_html=True
    )

with c3:
    st.markdown(
        f'<div class="summary"><h2 style="color:#aabbd0">{wait_count}</h2>WAITING</div>',
        unsafe_allow_html=True
    )

# -----------------------------
# ICT ENGINE STATUS
# -----------------------------

st.markdown(
    '<div class="section-title">🧠 ICT ANALYSIS ENGINE</div>',
    unsafe_allow_html=True
)

st.markdown("""
<div class="market-card">
    <div class="details">
        ✅ Liquidity sweeps<br>
        ✅ Market Structure Shift (MSS)<br>
        ✅ Displacement<br>
        ✅ Fair Value Gaps (FVG)<br>
        ✅ Premium and Discount<br>
        ✅ FVG Retest Confirmation<br><br>
        <b>Analysis timeframe:</b> 15M only<br>
        <b>Trading mode:</b> Signals only<br>
        <b>Automatic execution:</b> Disabled
    </div>
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="footer">
    🎯 SNIPER AI | PROFESSIONAL ICT TRADING INTELLIGENCE<br>
    TRADE SMARTER. NOT HARDER.
</div>
""", unsafe_allow_html=True)
