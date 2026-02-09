# fetch_binance_data.py

import requests
import pandas as pd
import time
import os
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def fetch_usdt_inr():
    try:
        api_key = os.getenv('EXCHANGE_RATE_API_KEY')
        if api_key:
            # Use premium API with key
            premium_url = os.getenv('EXCHANGE_RATE_PREMIUM_URL', 'https://v6.exchangerate-api.com/v6')
            url = f"{premium_url}/{api_key}/latest/USD"
        else:
            # Use free API
            url = os.getenv('EXCHANGE_RATE_API_URL', 'https://api.exchangerate-api.com/v4/latest/USD')
        
        res = requests.get(url)
        return res.json().get("rates", {}).get("INR", float(os.getenv('DEFAULT_USDT_TO_INR_RATE', '83.0')))
    except:
        return float(os.getenv('DEFAULT_USDT_TO_INR_RATE', '83.0'))  # fallback

def fetch_binance_klines(symbol="BTCUSDT", interval=None, limit=1000, lookback_days=60):
    if interval is None:
        interval = os.getenv('DEFAULT_CHART_INTERVAL', '1h')
    
    print(f"Fetching {symbol} data...")
    rate = fetch_usdt_inr()

    # Use environment variable for API base URL
    base_url = os.getenv('BINANCE_API_BASE_URL', 'https://api.binance.com')
    if os.getenv('BINANCE_TESTNET', 'false').lower() == 'true':
        base_url = os.getenv('BINANCE_TESTNET_URL', 'https://testnet.binance.vision')
    
    url = f"{base_url}/api/v3/klines"
    end_time = int(time.time() * 1000)
    start_time = end_time - lookback_days * 24 * 60 * 60 * 1000

    all_data = []

    while start_time < end_time:
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
            "startTime": start_time
        }
        response = requests.get(url, params=params)
        data = response.json()

        if not data:
            break

        for d in data:
            close = float(d[4])
            all_data.append([
                datetime.fromtimestamp(d[0] / 1000),  # open time
                float(d[1]),  # open
                float(d[2]),  # high
                float(d[3]),  # low
                close,        # close in USDT
                float(d[5]),  # volume
                round(close * rate, 2)  # close in INR
            ])

        start_time = data[-1][0] + 1
        time.sleep(0.5)

    df = pd.DataFrame(all_data, columns=[
        "timestamp", "open", "high", "low", "close", "volume", "close_inr"
    ])
    print(f"Fetched {len(df)} rows for {symbol}")
    return df

if __name__ == "__main__":
    # Load asset configuration from environment
    asset_symbols = os.getenv('ASSET_SYMBOLS', 'BTCUSDT,ETHUSDT,SOLUSDT').split(',')
    data_dir = os.getenv('DATA_DIR', 'data')
    
    # Create data directory if it doesn't exist
    os.makedirs(data_dir, exist_ok=True)
    
    # Map asset symbols to filenames
    asset_files = {}
    for symbol in asset_symbols:
        symbol = symbol.strip()
        filename = f"{symbol.replace('USDT', '').lower()}_usdt"
        asset_files[filename] = symbol

    for filename, symbol in asset_files.items():
        df = fetch_binance_klines(symbol, lookback_days=90)
        output_path = f"{data_dir}/{filename}_hourly.csv"
        df.to_csv(output_path, index=False)
        print(f"✅ Saved {output_path}\\n")
