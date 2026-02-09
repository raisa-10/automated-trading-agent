# utils/data_fetcher.py
import ccxt
import pandas as pd
import time
from datetime import datetime, timedelta
import os

def fetch_historical_data(symbol='BTC/USDT', timeframe='1h', since=None, until=None, max_limit=1000):
    print(f"[⏳] Fetching {symbol} data from {since} to {until}...")
    exchange = ccxt.binance()
    all_data = []
    since_ms = int(since.timestamp() * 1000)
    until_ms = int(until.timestamp() * 1000)

    while since_ms < until_ms:
        try:
            ohlcv = exchange.fetch_ohlcv(symbol, timeframe=timeframe, since=since_ms, limit=max_limit)
            if not ohlcv:
                break

            last_timestamp = ohlcv[-1][0]
            all_data.extend(ohlcv)

            if last_timestamp == since_ms:
                break  # Avoid infinite loop

            since_ms = last_timestamp + 1
            time.sleep(exchange.rateLimit / 1000)

        except Exception as e:
            print(f"[⚠️] Error fetching {symbol}: {e}")
            break

    df = pd.DataFrame(all_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    print(f"[✅] {symbol} data fetched. Rows: {len(df)}")
    return df

def save_data_to_csv(df, filename):
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    df.to_csv(filename, index=False)
    print(f"[💾] Data saved to {filename}")

def fetch_and_save_all():
    assets = {
        "BTC/USDT": "btc_usdt",
        "ETH/USDT": "eth_usdt",
        "SOL/USDT": "sol_usdt"
    }

    now = datetime.utcnow()

    ranges = {
        "2_years": (datetime(2022, 1, 1), datetime(2024, 1, 1)),
        "3_months": (now - timedelta(days=90), now),
        "2_months": (now - timedelta(days=60), now),
    }

    for symbol, name in assets.items():
        for label, (start, end) in ranges.items():
            print(f"\n➡️ Fetching {label} data for {symbol}...")
            df = fetch_historical_data(symbol, since=start, until=end)
            filename = f"data/{name}_{label}.csv"
            save_data_to_csv(df, filename)

if __name__ == "__main__":
    fetch_and_save_all()
