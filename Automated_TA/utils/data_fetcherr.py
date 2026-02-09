# utils/data_fetcher.py

import requests
import pandas as pd
import time
from datetime import datetime, timedelta

def fetch_live_data(symbol, start_date, end_date, interval='1h'):
    """
    Fetch live cryptocurrency data from an exchange API
    
    Parameters:
    -----------
    symbol : str
        Cryptocurrency symbol (e.g., 'btc', 'eth', 'sol')
    start_date : datetime
        Start date for data fetching
    end_date : datetime
        End date for data fetching
    interval : str
        Time interval (default: '1h')
        
    Returns:
    --------
    pandas.DataFrame
        DataFrame containing the fetched data
    """
    try:
        # Convert symbol to uppercase for API compatibility
        symbol_upper = symbol.upper()
        
        # Convert datetime to milliseconds timestamp
        start_ts = int(start_date.timestamp() * 1000)
        end_ts = int(end_date.timestamp() * 1000)
        
        # Map interval to API format
        interval_map = {
            '1m': '1m',
            '5m': '5m',
            '15m': '15m',
            '30m': '30m',
            '1h': '1h',
            '4h': '4h',
            '1d': '1d',
            '1w': '1w'
        }
        
        api_interval = interval_map.get(interval, '1h')
        
        # Use Binance API to fetch historical data
        url = f"https://api.binance.com/api/v3/klines"
        
        # Initialize empty dataframe
        all_data = []
        
        # Binance API has limits, so we may need to fetch data in chunks
        current_start = start_ts
        while current_start < end_ts:
            # Parameters for API request
            params = {
                'symbol': f"{symbol_upper}USDT",
                'interval': api_interval,
                'startTime': current_start,
                'endTime': end_ts,
                'limit': 1000  # Maximum number of candles per request
            }
            
            # Make API request
            response = requests.get(url, params=params)
            data = response.json()
            
            if not data or isinstance(data, dict):
                if isinstance(data, dict) and 'code' in data:
                    print(f"API Error: {data.get('msg', 'Unknown error')}")
                break
            
            # Process data
            for candle in data:
                candle_data = {
                    'timestamp': datetime.fromtimestamp(candle[0] / 1000),
                    'open': float(candle[1]),
                    'high': float(candle[2]),
                    'low': float(candle[3]),
                    'close': float(candle[4]),
                    'volume': float(candle[5]),
                    'close_time': datetime.fromtimestamp(candle[6] / 1000),
                    'quote_asset_volume': float(candle[7]),
                    'number_of_trades': int(candle[8]),
                    'taker_buy_base_asset_volume': float(candle[9]),
                    'taker_buy_quote_asset_volume': float(candle[10])
                }
                all_data.append(candle_data)
            
            # Update start time for next batch
            if data:
                # Move to the next timeframe after the last received candle
                current_start = int(data[-1][0]) + 1
            else:
                break
            
            # Respect API rate limits
            time.sleep(0.5)
        
        # Convert to DataFrame
        df = pd.DataFrame(all_data)
        
        # If no data was returned, create an empty dataframe with the right columns
        if df.empty:
            df = pd.DataFrame(columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_asset_volume', 'number_of_trades',
                'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume'
            ])
            return df
        
        # Sort by timestamp to ensure chronological order
        df = df.sort_values('timestamp')
        
        # Reset index
        df = df.reset_index(drop=True)
        
        print(f"Successfully fetched {len(df)} {interval} candles for {symbol_upper}/USDT")
        return df
        
    except Exception as e:
        print(f"Error fetching live data: {e}")
        # Return empty DataFrame with the expected columns
        return pd.DataFrame(columns=[
            'timestamp', 'open', 'high', 'low', 'close', 'volume',
            'close_time', 'quote_asset_volume', 'number_of_trades',
            'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume'
        ])
    
def fetch_latest_price(symbol):
    """
    Fetch the latest price for a cryptocurrency
    
    Parameters:
    -----------
    symbol : str
        Cryptocurrency symbol (e.g., 'btc', 'eth', 'sol')
        
    Returns:
    --------
    float
        Latest price or None if error
    """
    try:
        # Convert symbol to uppercase for API compatibility
        symbol_upper = symbol.upper()
        
        # Use Binance API to fetch ticker price
        url = f"https://api.binance.com/api/v3/ticker/price"
        params = {'symbol': f"{symbol_upper}USDT"}
        
        response = requests.get(url, params=params)
        data = response.json()
        
        if 'price' in data:
            return float(data['price'])
        else:
            print(f"Error fetching price: {data.get('msg', 'Unknown error')}")
            return None
            
    except Exception as e:
        print(f"Error fetching latest price: {e}")
        return None