
import pandas as pd


def analyze_ict(candles, min_rr=2.0):
    """
    Sniper AI - ICT 15M signal engine.
    Signals only: BUY, SELL, or WAIT.
    No trade execution.
    """

    data = candles.copy()

    required = ["open", "high", "low", "close"]

    for column in required:
        if column not in data.columns:
            return {
                "signal": "WAIT",
                "reason": f"Missing column: {column}",
                "checks": {}
            }

    data = data.dropna(subset=required).reset_index(drop=True)

    if len(data) < 30:
        return {
            "signal": "WAIT",
            "reason": "At least 30 candles are required.",
            "checks": {}
        }

    for column in required:
        data[column] = pd.to_numeric(data[column], errors="coerce")

    data = data.dropna(subset=required).reset_index(drop=True)

    if len(data) < 30:
        return {
            "signal": "WAIT",
            "reason": "Not enough valid candles.",
            "checks": {}
        }

    current = data.iloc[-1]
    previous = data.iloc[-2]

    recent = data.iloc[-21:-1]

    # ----------------------------------
    # 1. LIQUIDITY LEVELS
    # ----------------------------------

    buy_side_liquidity = recent["high"].max()
    sell_side_liquidity = recent["low"].min()

    # ----------------------------------
    # 2. LIQUIDITY SWEEPS
    # ----------------------------------

    bullish_sweep = (
        previous["low"] < sell_side_liquidity
        and previous["close"] > sell_side_liquidity
    )

    bearish_sweep = (
        previous["high"] > buy_side_liquidity
        and previous["close"] < buy_side_liquidity
    )

    # ----------------------------------
    # 3. MARKET STRUCTURE SHIFT
    # ----------------------------------

    structure = data.iloc[-8:-2]

    bullish_mss = (
        current["close"] > structure["high"].max()
        and current["close"] > current["open"]
    )

    bearish_mss = (
        current["close"] < structure["low"].min()
        and current["close"] < current["open"]
    )

    # ----------------------------------
    # 4. DISPLACEMENT
    # ----------------------------------

    candle_range = current["high"] - current["low"]

    average_range = (
        data.iloc[-21:-1]["high"]
        - data.iloc[-21:-1]["low"]
    ).mean()

    bullish_displacement = (
        current["close"] > current["open"]
        and candle_range > average_range * 1.5
        and candle_range > 0
    )

    bearish_displacement = (
        current["close"] < current["open"]
        and candle_range > average_range * 1.5
        and candle_range > 0
    )

    # ----------------------------------
    # 5. FAIR VALUE GAP
    # ----------------------------------

    candle_a = data.iloc[-3]
    candle_c = data.iloc[-1]

    bullish_fvg = candle_a["high"] < candle_c["low"]
    bearish_fvg = candle_a["low"] > candle_c["high"]

    # ----------------------------------
    # 6. PREMIUM AND DISCOUNT
    # ----------------------------------

    dealing_high = data.iloc[-21:]["high"].max()
    dealing_low = data.iloc[-21:]["low"].min()

    equilibrium = (dealing_high + dealing_low) / 2

    in_discount = current["close"] < equilibrium
    in_premium = current["close"] > equilibrium

    # ----------------------------------
    # 7. SIGNAL CONDITIONS
    # ----------------------------------

    buy_conditions = {
        "Sell-side liquidity swept": bullish_sweep,
        "Bullish MSS": bullish_mss,
        "Bullish displacement": bullish_displacement,
        "Bullish FVG": bullish_fvg,
        "Price in discount": in_discount
    }

    sell_conditions = {
        "Buy-side liquidity swept": bearish_sweep,
        "Bearish MSS": bearish_mss,
        "Bearish displacement": bearish_displacement,
        "Bearish FVG": bearish_fvg,
        "Price in premium": in_premium
    }

    # ----------------------------------
    # 8. ENTRY AND RISK CALCULATION
    # ----------------------------------

    signal = "WAIT"
    entry = None
    stop_loss = None
    take_profit = None
    risk_reward = None

    if all(buy_conditions.values()):
        signal = "BUY"

        entry = float(current["close"])
        stop_loss = float(previous["low"])

        risk = entry - stop_loss

        if risk <= 0:
            signal = "WAIT"
        else:
            take_profit = entry + (risk * min_rr)
            risk_reward = min_rr

    elif all(sell_conditions.values()):
        signal = "SELL"

        entry = float(current["close"])
        stop_loss = float(previous["high"])

        risk = stop_loss - entry

        if risk <= 0:
            signal = "WAIT"
        else:
            take_profit = entry - (risk * min_rr)
            risk_reward = min_rr

    checks = {
        **buy_conditions,
        **sell_conditions
    }

    if signal == "BUY":
        reason = "Bullish ICT conditions aligned."
    elif signal == "SELL":
        reason = "Bearish ICT conditions aligned."
    else:
        reason = (
            "No complete ICT setup. "
            "Wait for liquidity, displacement, MSS and FVG alignment."
        )

    return {
        "signal": signal,
        "entry": round(entry, 5) if entry is not None else "N/A",
        "stop_loss": round(stop_loss, 5) if stop_loss is not None else "N/A",
        "take_profit": round(take_profit, 5) if take_profit is not None else "N/A",
        "risk_reward": f"1:{risk_reward}" if risk_reward is not None else "N/A",
        "checks": checks,
        "reason": reason,
        "timeframe": "15M"
    }
