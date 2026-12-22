
import streamlit as st
import pandas as pd
import requests
from datetime import datetime, timezone

# =========================================================
# PAGE SETTINGS
# =========================================================

st.set_page_config(
    page_title="Sniper AI",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed"
)

API_BASE = "https://biquote.io/api"
TIMEFRAME = "15m"
CANDLE_LIMIT = 192

# Candidate names are checked against the API.
# These are NOT FBS symbol names or FBS prices.
MARKETS = [
    ("XAUUSD", "Gold vs USD", ["XAUUSD"]),
    ("XAUGBP", "Gold vs GBP", ["XAUGBP"]),
    ("XAUEUR", "Gold vs EUR", ["XAUEUR"]),
    ("XAUAUD", "Gold vs AUD", ["XAUAUD"]),
    ("XAGUSD", "Silver vs USD", ["XAGUSD"]),
    ("XAGEUR", "Silver vs EUR", ["XAGEUR"]),
    ("NAS100", "US Tech 100", ["NAS100", "USTEC"]),
    ("US30", "Dow Jones 30", ["US30", "US30_X10"]),
    ("US500", "S&P 500", ["US500"]),
]

# =========================================================
# DESIGN
# =========================================================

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
    min-height: 205px;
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
.buy { background: #00a83b; }
.sell { background: #d9233a; }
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


# =========================================================
# API DATA
# =========================================================

@st.cache_data(ttl=60, show_spinner=False)
def get_candles(symbol):
    """Download 15-minute candles from the external API."""

    url = f"{API_BASE}/{symbol}/ohlc"

    response = requests.get(
        url,
        params={"interval": TIMEFRAME, "limit": CANDLE_LIMIT},
        timeout=15
    )
    response.raise_for_status()

    payload = response.json()

    if isinstance(payload, dict):
        bars = payload.get("bars", [])
    elif isinstance(payload, list):
        bars = payload
    else:
        bars = []

    if not bars:
        raise ValueError("No candle data returned.")

    df = pd.DataFrame(bars)

    required = [
        "openTime", "open", "high", "low", "close"
    ]

    if not all(column in df.columns for column in required):
        raise ValueError("API candle format is incomplete.")

    df["openTime"] = pd.to_datetime(
        df["openTime"], utc=True, errors="coerce"
    )

    for column in ["open", "high", "low", "close"]:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

    df = df.dropna(
        subset=["openTime", "open", "high", "low", "close"]
    )

    # Remove the unfinished candle.
    if "isOpen" in df.columns:
        df = df[df["isOpen"] != True]

    df = df.sort_values("openTime").reset_index(drop=True)

    if len(df) < 60:
        raise ValueError("Not enough completed candles.")

    # Reject stale data.
    last_open = df.iloc[-1]["openTime"]
    last_close_time = last_open + pd.Timedelta(minutes=15)

    now = pd.Timestamp.now(tz="UTC")
    age_minutes = (now - last_close_time).total_seconds() / 60

    if age_minutes > 45:
        raise ValueError(
            f"Data is stale ({int(age_minutes)} minutes old)."
        )

    if age_minutes < -15:
        raise ValueError("Candle timestamp is in the future.")

    # Reject impossible candle values.
    if (
        (df["high"] < df["low"]).any()
        or (df["high"] < df["open"]).any()
        or (df["high"] < df["close"]).any()
        or (df["low"] > df["open"]).any()
        or (df["low"] > df["close"]).any()
    ):
        raise ValueError("Invalid candle prices.")

    return df


# =========================================================
# ICT ANALYSIS - 15 MINUTES ONLY
# =========================================================

def analyze_ict(df):
    """
    Conservative educational ICT-style sequence:
    liquidity sweep -> displacement/MSS -> FVG -> retest.
    """

    result = {
        "signal": "WAIT",
        "entry": None,
        "stop": None,
        "target": None,
        "reason": "No complete ICT setup confirmed."
    }

    if df is None or len(df) < 60:
        result["reason"] = "Insufficient candle history."
        return result

    data = df.reset_index(drop=True)
    n = len(data)

    # Search recent candles for a liquidity sweep.
    start = max(20, n - 18)

    for sweep_index in range(start, n - 4):
        previous = data.iloc[sweep_index - 20:sweep_index]
        sweep = data.iloc[sweep_index]

        prior_high = float(previous["high"].max())
        prior_low = float(previous["low"].min())

        bullish_sweep = (
            float(sweep["low"]) < prior_low
            and float(sweep["close"]) > prior_low
        )

        bearish_sweep = (
            float(sweep["high"]) > prior_high
            and float(sweep["close"]) < prior_high
        )

        if not bullish_sweep and not bearish_sweep:
            continue

        direction = "BUY" if bullish_sweep else "SELL"

        # Look for displacement and structure break after the sweep.
        for displacement_index in range(
            sweep_index + 1, min(sweep_index + 7, n - 2)
        ):
            candle = data.iloc[displacement_index]

            previous_bodies = (
                data.iloc[max(0, displacement_index - 10):
                          displacement_index]
                .apply(
                    lambda row: abs(
                        float(row["close"]) - float(row["open"])
                    ),
                    axis=1
                )
            )

            average_body = (
                float(previous_bodies.mean())
                if len(previous_bodies) else 0
            )

            body = abs(
                float(candle["close"]) - float(candle["open"])
            )

            if average_body <= 0 or body < average_body * 1.3:
                continue

            structure_window = data.iloc[
                max(sweep_index + 1, displacement_index - 5):
                displacement_index
            ]

            if structure_window.empty:
                continue

            if direction == "BUY":
                mss = (
                    float(candle["close"])
                    > float(structure_window["high"].max())
                    and float(candle["close"]) > float(candle["open"])
                )
            else:
                mss = (
                    float(candle["close"])
                    < float(structure_window["low"].min())
                    and float(candle["close"]) < float(candle["open"])
                )

            if not mss:
                continue

            # Check for a fair value gap after displacement.
            for fvg_index in range(
                displacement_index + 1, min(displacement_index + 5, n)
            ):
                first = data.iloc[fvg_index - 2]
                third = data.iloc[fvg_index]

                if direction == "BUY":
                    gap_bottom = float(first["high"])
                    gap_top = float(third["low"])
                    valid_gap = gap_top > gap_bottom
                else:
                    gap_bottom = float(third["high"])
                    gap_top = float(first["low"])
                    valid_gap = gap_top < gap_bottom

                if not valid_gap:
                    continue

                # The latest completed candle must retest the gap.
                latest = data.iloc[-1]
                latest_low = float(latest["low"])
                latest_high = float(latest["high"])
                latest_close = float(latest["close"])

                if direction == "BUY":
                    retest = (
                        latest_low <= gap_top
                        and latest_close >= gap_bottom
                    )
                    stop = float(
                        data.iloc[sweep_index]["low"]
                    )
                else:
                    retest = (
                        latest_high >= gap_bottom
                        and latest_close <= gap_top
                    )
                    stop = float(
                        data.iloc[sweep_index]["high"]
                    )

                if not retest:
                    continue

                entry = latest_close

                if direction == "BUY":
                    risk = entry - stop
                    target = entry + (risk * 2)
                else:
                    risk = stop - entry
                    target = entry - (risk * 2)

                if risk <= 0:
                    continue

                result.update({
                    "signal": direction,
                    "entry": entry,
                    "stop": stop,
                    "target": target,
                    "reason": (
                        "Sweep + displacement + MSS + FVG retest."
                    )
                })

                return result

    return result


# =========================================================
# MARKET SCAN
# =========================================================

def scan_market(display_symbol, candidates):
    errors = []

    for api_symbol in candidates:
        try:
            df = get_candles(api_symbol)
            analysis = analyze_ict(df)

            analysis["api_symbol"] = api_symbol
            analysis["last_price"] = float(df.iloc[-1]["close"])
            analysis["last_candle"] = df.iloc[-1]["openTime"]

            return analysis

        except requests.RequestException as error:
            errors.append(f"{api_symbol}: API connection error")
        except (ValueError, KeyError, TypeError) as error:
            errors.append(f"{api_symbol}: {str(error)}")
        except Exception:
            errors.append(f"{api_symbol}: Unexpected data error")

    return {
        "signal": "WAIT",
        "entry": None,
        "stop": None,
        "target": None,
        "last_price": None,
        "api_symbol": None,
        "last_candle": None,
        "reason": (
            "No supported live 15M data found. "
            + "; ".join(errors[:2])
        )
    }


# =========================================================
# HEADER
# =========================================================

header_left, header_right = st.columns([3, 1])

with header_left:
    st.markdown(
        '<div class="main-title">🎯 SNIPER '
        '<span style="color:#f4dc00">AI</span></div>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<div class="subtitle">ICT 9-Market Scanner | '
        '15-Minute Analysis | Signals Only</div>',
        unsafe_allow_html=True
    )

with header_right:
    st.markdown(
        '<div style="text-align:right;color:#ffbd45;'
        'font-weight:bold;">● EXTERNAL DATA FEED</div>',
        unsafe_allow_html=True
    )

st.divider()

st.markdown("""
<div class="status-box">
<b>DATA SOURCE: BIQUOTE EXTERNAL INDICATIVE MARKET DATA</b><br>
This is not a direct FBS account feed. Prices and candles may differ
from FBS MT5. Only completed 15-minute candles are analysed.
Unsupported, missing or stale data produces WAIT.
</div>
""", unsafe_allow_html=True)

# =========================================================
# SCAN BUTTON
# =========================================================

left, right = st.columns([2, 1])

with left:
    st.caption(
        "Nine instruments | ICT analysis | 15-minute timeframe only"
    )

with right:
    refresh = st.button(
        "🔄 SCAN MARKETS NOW",
        use_container_width=True
    )

if refresh:
    get_candles.clear()

# Scan on first page load and when button is pressed.
market_results = {}

with st.spinner("Loading 15-minute market candles and checking ICT setups..."):
    for symbol, description, candidates in MARKETS:
        market_results[symbol] = scan_market(symbol, candidates)

# =========================================================
# MARKET CARDS
# =========================================================

st.markdown(
    '<div class="section-title">⚡ LIVE MARKET SCANNER</div>',
    unsafe_allow_html=True
)

buy_count = 0
sell_count = 0
wait_count = 0

for row in range(3):
    columns = st.columns(3)

    for col_index in range(3):
        market_index = row * 3 + col_index
        symbol, description, candidates = MARKETS[market_index]
        info = market_results[symbol]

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

        entry = (
            f'{info["entry"]:.5f}'
            if info["entry"] is not None else "—"
        )
        stop = (
            f'{info["stop"]:.5f}'
            if info["stop"] is not None else "—"
        )
        target = (
            f'{info["target"]:.5f}'
            if info["target"] is not None else "—"
        )
        price = (
            f'{info["last_price"]:.5f}'
            if info["last_price"] is not None else "Unavailable"
        )

        with columns[col_index]:
            st.markdown(f"""
            <div class="market-card">
                <div style="display:flex;justify-content:space-between;
                            align-items:center;">
                    <div>
                        <div class="market-name">{symbol}</div>
                        <div class="market-type">{description}</div>
                    </div>
                    <span class="signal {signal_class}">{signal}</span>
                </div>
                <div class="details">
                    Last price: <b>{price}</b><br>
                    Entry: <b>{entry}</b><br>
                    Stop Loss: <b>{stop}</b><br>
                    Take Profit: <b>{target}</b><br>
                    <span style="color:#9fb3cc;">
                        {info["reason"]}
                    </span>
                </div>
            </div>
            """, unsafe_allow_html=True)

            if info["api_symbol"]:
                st.caption(
                    f'API symbol: {info["api_symbol"]} | '
                    f'15M completed candles'
                )

# =========================================================
# SIGNAL SUMMARY
# =========================================================

st.markdown(
    '<div class="section-title">📊 SNIPER SIGNAL SUMMARY</div>',
    unsafe_allow_html=True
)

c1, c2, c3 = st.columns(3)

with c1:
    st.markdown(
        f'<div class="summary"><h2 style="color:#00e65c">'
        f'{buy_count}</h2>BUY SETUPS</div>',
        unsafe_allow_html=True
    )

with c2:
    st.markdown(
        f'<div class="summary"><h2 style="color:#ff334b">'
        f'{sell_count}</h2>SELL SETUPS</div>',
        unsafe_allow_html=True
    )

with c3:
    st.markdown(
        f'<div class="summary"><h2 style="color:#aabbd0">'
        f'{wait_count}</h2>WAITING</div>',
        unsafe_allow_html=True
    )

# =========================================================
# ICT ENGINE STATUS
# =========================================================

st.markdown(
    '<div class="section-title">🧠 ICT ANALYSIS ENGINE</div>',
    unsafe_allow_html=True
)

st.markdown("""
<div class="market-card">
    <div class="details">
        ✅ Liquidity sweep detection<br>
        ✅ Displacement check<br>
        ✅ Market Structure Shift (MSS)<br>
        ✅ Fair Value Gap (FVG)<br>
        ✅ FVG retest confirmation<br><br>
        <b>Analysis timeframe:</b> 15M only<br>
        <b>Trading mode:</b> Signals only<br>
        <b>Automatic execution:</b> Disabled
    </div>
</div>
""", unsafe_allow_html=True)

# =========================================================
# DISCLAIMER AND FOOTER
# =========================================================

st.warning(
    "Development-stage ICT rules. Signals are not verified trading "
    "recommendations. Test the logic on historical data and compare "
    "prices with FBS MT5 before considering any live trade."
)

st.markdown("""
<div class="footer">
    🎯 SNIPER AI | ICT 15-MINUTE MARKET SCANNER<br>
    EXTERNAL INDICATIVE DATA — NOT DIRECT FBS PRICING
</div>
""", unsafe_allow_html=True)
