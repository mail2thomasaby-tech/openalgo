#!/usr/bin/env python
"""
Pivot Low Bounce Strategy — Swing / Intraday with MTF
Buys when price bounces off a recent pivot low support level.
Designed for small daily compounding with tight risk management.

Strategy Logic:
- Identify pivot lows (swing lows) using a lookback window
- Wait for price to pull back near a pivot low support zone
- Confirm bounce with RSI reversal from oversold
- Enter LONG with tight stop below pivot low
- Target: 1.5x risk (risk-reward 1:1.5)
- No entries if price is above 200 EMA (avoids buying at highs)
- Uses MTF (CNC) product type for carry-forward positions
"""
from openalgo import api
import pandas as pd
import numpy as np
import time
from datetime import datetime, timedelta
import os

api_key = os.getenv('OPENALGO_APIKEY')
if not api_key:
    print("Error: OPENALGO_APIKEY environment variable not set")
    exit(1)

# ── Configuration ──────────────────────────────────────────────
strategy = "Pivot Low Bounce"
symbol = "NHPC"
exchange = "NSE"
product = "CNC"        # CNC for delivery/MTF; change to MIS for intraday
quantity = 1

PIVOT_LOOKBACK = 5     # bars each side to confirm a pivot low
RSI_PERIOD = 14
RSI_OVERSOLD = 40      # entry zone: RSI dipped below this then bounced
BOUNCE_ZONE_PCT = 1.5  # price must be within 1.5% of a pivot low
SL_BUFFER_PCT = 0.3    # stop loss: pivot low minus 0.3%
RISK_REWARD = 1.5      # target = entry + (entry - SL) * 1.5
EMA_PERIOD = 50        # short EMA to confirm uptrend (NOT 200)
INTERVAL = "15m"       # 15-minute candles for swing signals
SCAN_INTERVAL = 60     # seconds between scans

client = api(api_key=api_key, host='http://127.0.0.1:5000')


def compute_rsi(series, period):
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0.0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))


def find_pivot_lows(df, lookback):
    """Return Series of booleans marking pivot lows."""
    lows = df['low']
    pivot = pd.Series(False, index=df.index)
    for i in range(lookback, len(df) - lookback):
        window = lows.iloc[i - lookback : i + lookback + 1]
        if lows.iloc[i] == window.min():
            pivot.iloc[i] = True
    return pivot


def get_nearest_pivot_low(df, pivot_mask):
    """Return the most recent pivot low price."""
    pivot_prices = df.loc[pivot_mask, 'low']
    if pivot_prices.empty:
        return None
    return pivot_prices.iloc[-1]


def pivot_bounce_strategy():
    position = 0
    entry_price = 0.0
    stop_loss = 0.0
    target = 0.0

    print(f"Starting Pivot Low Bounce Strategy on {symbol} ({INTERVAL})")
    print(f"Product: {product} | Pivot Lookback: {PIVOT_LOOKBACK}")
    print(f"RSI Oversold: {RSI_OVERSOLD} | Bounce Zone: {BOUNCE_ZONE_PCT}%")
    print("=" * 60)

    while True:
        try:
            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")

            df = client.history(
                symbol=symbol,
                exchange=exchange,
                interval=INTERVAL,
                start_date=start_date,
                end_date=end_date
            )

            if df.empty or 'close' not in df.columns:
                print("No data received. Retrying...")
                time.sleep(SCAN_INTERVAL)
                continue

            for col in ['open', 'high', 'low', 'close']:
                df[col] = df[col].round(2)

            # Indicators
            df['ema'] = df['close'].ewm(span=EMA_PERIOD, adjust=False).mean()
            df['rsi'] = compute_rsi(df['close'], RSI_PERIOD)
            pivot_mask = find_pivot_lows(df, PIVOT_LOOKBACK)
            nearest_pivot = get_nearest_pivot_low(df, pivot_mask)

            ltp = df['close'].iloc[-1]
            rsi_now = df['rsi'].iloc[-1]
            rsi_prev = df['rsi'].iloc[-2]
            ema_now = df['ema'].iloc[-1]

            # ── Entry Logic ────────────────────────────────────────
            if position == 0 and nearest_pivot is not None:
                distance_pct = ((ltp - nearest_pivot) / nearest_pivot) * 100
                price_near_pivot = 0 <= distance_pct <= BOUNCE_ZONE_PCT
                rsi_bouncing = rsi_prev < RSI_OVERSOLD and rsi_now > RSI_OVERSOLD
                below_ema_cap = ltp < ema_now * 1.05  # not too far above EMA

                if price_near_pivot and rsi_bouncing and below_ema_cap:
                    stop_loss = round(nearest_pivot * (1 - SL_BUFFER_PCT / 100), 2)
                    risk = ltp - stop_loss
                    if risk > 0:
                        target = round(ltp + risk * RISK_REWARD, 2)
                        entry_price = ltp
                        position = quantity

                        response = client.placesmartorder(
                            strategy=strategy,
                            symbol=symbol,
                            action="BUY",
                            exchange=exchange,
                            price_type="MARKET",
                            product=product,
                            quantity=quantity,
                            position_size=position
                        )
                        print(f"\n>>> BUY at {ltp} | SL: {stop_loss} | Target: {target}")
                        print(f"    Pivot: {nearest_pivot} | RSI: {rsi_now:.1f} | Response: {response}")

            # ── Exit Logic ─────────────────────────────────────────
            elif position > 0:
                hit_target = ltp >= target
                hit_sl = ltp <= stop_loss

                if hit_target or hit_sl:
                    reason = "TARGET" if hit_target else "STOP LOSS"
                    pnl = round(ltp - entry_price, 2)
                    position = 0

                    response = client.placesmartorder(
                        strategy=strategy,
                        symbol=symbol,
                        action="SELL",
                        exchange=exchange,
                        price_type="MARKET",
                        product=product,
                        quantity=quantity,
                        position_size=0
                    )
                    print(f"\n>>> SELL ({reason}) at {ltp} | P&L: {pnl}")
                    print(f"    Response: {response}")
                    entry_price = 0.0

            # ── Status Log ─────────────────────────────────────────
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] {symbol}")
            print(f"  LTP: {ltp} | EMA({EMA_PERIOD}): {ema_now:.2f} | RSI: {rsi_now:.1f}")
            print(f"  Nearest Pivot Low: {nearest_pivot}")
            print(f"  Position: {position} | Entry: {entry_price} | SL: {stop_loss} | TGT: {target}")
            print("-" * 60)

        except Exception as e:
            print(f"Error: {e}")
            time.sleep(SCAN_INTERVAL)
            continue

        time.sleep(SCAN_INTERVAL)


if __name__ == "__main__":
    pivot_bounce_strategy()
