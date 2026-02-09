# utils/data_fetcher.py
import ccxt
import pandas as pd
import os
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def fetch_binance_data(symbol='BTC/USDT', timeframe=None, limit=500):
    if timeframe is None:
        timeframe = os.getenv('DEFAULT_CHART_INTERVAL', '1h')
    
    print(f"[⏳] Fetching {symbol} data from Binance...")
    
    # Configure exchange with environment variables
    exchange_config = {}
    if os.getenv('BINANCE_API_KEY'):
        exchange_config['apiKey'] = os.getenv('BINANCE_API_KEY')
    if os.getenv('BINANCE_SECRET_KEY'):
        exchange_config['secret'] = os.getenv('BINANCE_SECRET_KEY')
    if os.getenv('BINANCE_TESTNET', 'false').lower() == 'true':
        exchange_config['sandbox'] = True
        
    binance = ccxt.binance(exchange_config)
    ohlcv = binance.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    print(f"[✅] {symbol} data fetched. Rows: {len(df)}")
    return df

def save_data_to_csv(df, filename):
    # Ensure data directory exists
    data_dir = os.path.dirname(filename)
    if data_dir:
        os.makedirs(data_dir, exist_ok=True)
    
    df.to_csv(filename, index=False)
    print(f"[💾] Data saved to {filename}")

def fetch_and_save_all():
    # Load asset configuration from environment
    asset_symbols = os.getenv('ASSET_SYMBOLS', 'BTCUSDT,ETHUSDT,SOLUSDT').split(',')
    data_dir = os.getenv('DATA_DIR', 'data')
    
    # Create data directory if it doesn't exist
    os.makedirs(data_dir, exist_ok=True)
    
    # Map asset symbols to trading pairs and filenames
    assets = {}
    for symbol in asset_symbols:
        symbol = symbol.strip()
        trading_pair = f"{symbol[:3]}/USDT"  # Convert BTCUSDT -> BTC/USDT
        filename = f"{data_dir}/{symbol.replace('USDT', '').lower()}_usdt.csv"
        assets[trading_pair] = filename

    for symbol, filename in assets.items():
        df = fetch_binance_data(symbol)
        save_data_to_csv(df, filename)

if __name__ == "__main__":
    fetch_and_save_all()
