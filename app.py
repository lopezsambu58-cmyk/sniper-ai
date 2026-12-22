
import streamlit as st
import pandas as pd
from ict_engine import analyze_ict

st.set_page_config(
    page_title="Sniper AI",
    page_icon="🎯",
    layout="wide"
)

st.title("🎯 SNIPER AI")
st.caption("ICT Trading Intelligence | 15-Minute Analysis | Signals Only")

st.info(
    "Development mode: FBS live data is not connected yet. "
    "Upload genuine 15-minute OHLC candles to test the ICT engine."
)

st.subheader("Market Selection")

symbol = st.selectbox(
    "Select trading instrument",
    [
        "XAUUSD",
        "XAUGBP",
        "XAUEUR",
        "XAUAUD",
        "XAGUSD",
        "XAGEUR",
        "NAS100",
        "US30",
        "US500"
    ]
)

st.subheader("15-Minute Market Data")

st.write(
    "Upload a CSV file containing 15-minute candle data. "
    "Required columns: datetime, open, high, low, close, volume."
)

uploaded_file = st.file_uploader(
    "Upload 15M candles CSV",
    type=["csv"]
)

if uploaded_file is not None:
    try:
        candles = pd.read_csv(uploaded_file)

        candles.columns = [
            str(column).strip().lower()
            for column in candles.columns
        ]

        required_columns = [
            "datetime", "open", "high",
            "low", "close", "volume"
        ]

        missing = [
            column for column in required_columns
            if column not in candles.columns
        ]

        if missing:
            st.error(
                "Missing required columns: "
                + ", ".join(missing)
            )
            st.stop()

        candles["datetime"] = pd.to_datetime(
            candles["datetime"], errors="coerce"
        )

        for column in ["open", "high", "low", "close", "volume"]:
            candles[column] = pd.to_numeric(
                candles[column], errors="coerce"
            )

        candles = candles.dropna(
            subset=required_columns
        ).sort_values("datetime").reset_index(drop=True)

        if len(candles) < 30:
            st.error(
                "Please upload at least 30 valid 15-minute candles."
            )
            st.stop()

        invalid = (
            (candles["high"] < candles["low"]) |
            (candles["high"] < candles["open"]) |
            (candles["high"] < candles["close"]) |
            (candles["low"] > candles["open"]) |
            (candles["low"] > candles["close"])
        )

        if invalid.any():
            st.error("The CSV contains invalid candle prices.")
            st.stop()

        st.success(
            f"Loaded {len(candles)} candles for {symbol}."
        )

        st.subheader("Market Chart")
        chart_data = candles.set_index("datetime")[
            ["open", "high", "low", "close"]
        ]
        st.line_chart(chart_data[["close"]])

        with st.expander("View uploaded candle data"):
            st.dataframe(candles.tail(30), use_container_width=True)

        st.divider()
        st.subheader("ICT Analysis Engine")

        minimum_rr = st.selectbox(
            "Minimum risk-to-reward",
            [1.5, 2.0, 2.5, 3.0],
            index=1
        )

        if st.button(
            "🎯 ANALYZE MARKET NOW",
            type="primary",
            use_container_width=True
        ):
            with st.spinner("Analyzing 15-minute ICT market structure..."):
                result = analyze_ict(
                    candles,
                    min_rr=minimum_rr
                )

            signal = result.get("signal", "WAIT")

            if signal == "BUY":
                st.success("BUY SIGNAL")
            elif signal == "SELL":
                st.error("SELL SIGNAL")
            else:
                st.warning("WAIT — NO CONFIRMED SETUP")

            st.metric("Market", symbol)
            st.metric("Timeframe", "15 MINUTES")
            st.metric("Signal", signal)

            st.subheader("Trade Plan")

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric(
                    "Entry",
                    result.get("entry", "N/A")
                )

            with col2:
                st.metric(
                    "Stop Loss",
                    result.get("stop_loss", "N/A")
                )

            with col3:
                st.metric(
                    "Take Profit",
                    result.get("take_profit", "N/A")
                )

            st.write(
                "Risk-to-reward:",
                result.get("risk_reward", "N/A")
            )

            st.subheader("ICT Conditions")

            checks = result.get("checks", {})

            for name, passed in checks.items():
                if passed:
                    st.write(f"✅ {name}")
                else:
                    st.write(f"❌ {name}")

            st.subheader("Analysis Explanation")
            st.write(
                result.get(
                    "reason",
                    "No complete ICT setup confirmed."
                )
            )

            st.caption(
                "Signals are analytical outputs, not guarantees. "
                "Verify every setup before making a trading decision."
            )

    except Exception as error:
        st.error(f"Analysis error: {error}")

else:
    st.warning(
        "Waiting for 15-minute candle data. "
        "No live prices or trading signals are being invented."
    )

st.divider()
st.caption(
    "SNIPER AI | ICT ONLY | 15M ONLY | SIGNALS ONLY"
)
