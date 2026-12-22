
import pandas as pd


def analyze_ict(candles, min_rr=2.0):
    """
    SNIPER AI
    ICT-only analysis
    15-minute candles only
    Signals: BUY, SELL, WAIT
    No automatic trade execution.
    """

    required = ["open", "high", "low", "close"]

    def wait(reason, checks=None):
        return {
            "signal": "WAIT",
            "entry": "N/A",
            "stop_loss": "N/A",
            "take_profit": "N/A",
            "risk_reward": "N/A",
            "checks": checks or {},
            "reason": reason,
            "timeframe": "15M"
        }

    # Validate input
    if not isinstance(candles, pd.DataFrame):
        return wait("Invalid candle data.")

    if any(column not in candles.columns for column in required):
        return wait("Missing required OHLC columns.")

    data = candles.copy()

    for column in required:
        data[column] = pd.to_numeric(
            data[column], errors="coerce"
        )

    data = data.dropna(subset=required).reset_index(drop=True)

    if len(data) < 35:
        return wait("At least 35 valid 15-minute candles are required.")

    if (
        (data["high"] < data["low"]).any()
        or (data["high"] < data["open"]).any()
        or (data["high"] < data["close"]).any()
        or (data["low"] > data["open"]).any()
        or (data["low"] > data["close"]).any()
    ):
        return wait("Invalid OHLC candle values detected.")

    current = data.iloc[-1]

    # Use the last 20 completed candles to define the dealing range.
    range_data = data.iloc[-21:-1]

    dealing_high = float(range_data["high"].max())
    dealing_low = float(range_data["low"].min())
    equilibrium = (dealing_high + dealing_low) / 2

    in_discount = float(current["close"]) < equilibrium
    in_premium = float(current["close"]) > equilibrium

    # Search recent candles for a complete ICT sequence.
    start = max(20, len(data) - 16)
    end = len(data) - 3

    bullish_setup = None
    bearish_setup = None

    for sweep_index in range(start, end):

        sweep = data.iloc[sweep_index]

        # Liquidity levels must exist before the sweep.
        prior = data.iloc[sweep_index - 20:sweep_index]

        if len(prior) < 10:
            continue

        buy_side = float(prior["high"].max())
        sell_side = float(prior["low"].min())

        bullish_sweep = (
            float(sweep["low"]) < sell_side
            and float(sweep["close"]) > sell_side
        )

        bearish_sweep = (
            float(sweep["high"]) > buy_side
            and float(sweep["close"]) < buy_side
        )

        if not bullish_sweep and not bearish_sweep:
            continue

        # Search for displacement AFTER the liquidity sweep.
        for displacement_index in range(
            sweep_index + 1, len(data) - 2
        ):

            displacement = data.iloc[displacement_index]

            before = data.iloc[
                max(sweep_index + 1, displacement_index - 5):
                displacement_index
            ]

            if len(before) < 2:
                continue

            # Average candle range before displacement.
            average_range = (
                data.iloc[max(0, displacement_index - 20):
                          displacement_index]["high"]
                -
                data.iloc[max(0, displacement_index - 20):
                          displacement_index]["low"]
            ).mean()

            candle_range = (
                float(displacement["high"])
                - float(displacement["low"])
            )

            if pd.isna(average_range) or average_range <= 0:
                continue

            strong_candle = candle_range >= average_range * 1.3

            # Three-candle Fair Value Gap.
            candle_a = data.iloc[displacement_index - 1]
            candle_c = data.iloc[displacement_index + 1]

            bullish_fvg = (
                float(candle_a["high"])
                < float(candle_c["low"])
            )

            bearish_fvg = (
                float(candle_a["low"])
                > float(candle_c["high"])
            )

            # Bullish sequence.
            if bullish_sweep:

                bullish_mss = (
                    float(displacement["close"])
                    > float(before["high"].max())
                )

                bullish_displacement = (
                    float(displacement["close"])
                    > float(displacement["open"])
                    and strong_candle
                )

                if not (
                    bullish_mss
                    and bullish_displacement
                    and bullish_fvg
                ):
                    continue

                # Bullish FVG boundaries.
                gap_low = float(candle_a["high"])
                gap_high = float(candle_c["low"])

                # Latest candle must retest and reject the FVG.
                retest = (
                    float(current["low"]) <= gap_high
                    and float(current["high"]) >= gap_low
                    and float(current["close"]) > gap_low
                    and float(current["close"]) > float(current["open"])
                )

                if retest:
                    bullish_setup = {
                        "entry": float(current["close"]),
                        "stop": float(sweep["low"]),
                        "sweep": True,
                        "mss": True,
                        "displacement": True,
                        "fvg": True,
                        "retest": True,
                        "discount": in_discount
                    }

            # Bearish sequence.
            if bearish_sweep:

                bearish_mss = (
                    float(displacement["close"])
                    < float(before["low"].min())
                )

                bearish_displacement = (
                    float(displacement["close"])
                    < float(displacement["open"])
                    and strong_candle
                )

                if not (
                    bearish_mss
                    and bearish_displacement
                    and bearish_fvg
                ):
                    continue

                # Bearish FVG boundaries.
                gap_low = float(candle_c["high"])
                gap_high = float(candle_a["low"])

                # Latest candle must retest and reject the FVG.
                retest = (
                    float(current["high"]) >= gap_low
                    and float(current["low"]) <= gap_high
                    and float(current["close"]) < gap_high
                    and float(current["close"]) < float(current["open"])
                )

                if retest:
                    bearish_setup = {
                        "entry": float(current["close"]),
                        "stop": float(sweep["high"]),
                        "sweep": True,
                        "mss": True,
                        "displacement": True,
                        "fvg": True,
                        "retest": True,
                        "premium": in_premium
                    }

    # Only issue a signal when all conditions align.
    signal = "WAIT"
    entry = None
    stop_loss = None
    take_profit = None
    risk_reward = None

    checks = {
        "Bullish liquidity sweep": False,
        "Bullish displacement": False,
        "Bullish MSS": False,
        "Bullish FVG": False,
        "Bullish FVG retest": False,
        "Price in discount": in_discount,
        "Bearish liquidity sweep": False,
        "Bearish displacement": False,
        "Bearish MSS": False,
        "Bearish FVG": False,
        "Bearish FVG retest": False,
        "Price in premium": in_premium
    }

    if bullish_setup and in_discount:
        entry = bullish_setup["entry"]
        stop_loss = bullish_setup["stop"]
        risk = entry - stop_loss

        if risk > 0:
            signal = "BUY"
            take_profit = entry + risk * min_rr
            risk_reward = min_rr

            checks.update({
                "Bullish liquidity sweep": True,
                "Bullish displacement": True,
                "Bullish MSS": True,
                "Bullish FVG": True,
                "Bullish FVG retest": True
            })

    elif bearish_setup and in_premium:
        entry = bearish_setup["entry"]
        stop_loss = bearish_setup["stop"]
        risk = stop_loss - entry

        if risk > 0:
            signal = "SELL"
            take_profit = entry - risk * min_rr
            risk_reward = min_rr

            checks.update({
                "Bearish liquidity sweep": True,
                "Bearish displacement": True,
                "Bearish MSS": True,
                "Bearish FVG": True,
                "Bearish FVG retest": True
            })

    if signal == "BUY":
        reason = (
            "Bullish ICT sequence detected: liquidity sweep, "
            "displacement, MSS, FVG and retest in discount."
        )

    elif signal == "SELL":
        reason = (
            "Bearish ICT sequence detected: liquidity sweep, "
            "displacement, MSS, FVG and retest in premium."
        )

    else:
        reason = (
            "No complete confirmed ICT setup. "
            "Waiting for the full sequence and correct dealing range."
        )

    return {
        "signal": signal,
        "entry": round(entry, 5) if entry is not None else "N/A",
        "stop_loss": round(stop_loss, 5) if stop_loss is not None else "N/A",
        "take_profit": round(take_profit, 5) if take_profit is not None else "N/A",
        "risk_reward": (
            f"1:{risk_reward}" if risk_reward is not None else "N/A"
        ),
        "checks": checks,
        "reason": reason,
        "timeframe": "15M"
    }
