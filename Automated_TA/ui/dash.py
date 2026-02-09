import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import threading
import json
import websocket
import requests
from datetime import datetime, timedelta
import joblib
import numpy as np
import os
from utils.loader import load_data
from strategies.sma_crossover import sma_crossover_strategy
from streamlit_autorefresh import st_autorefresh
from io import StringIO
from utils.news_fetcher import fetch_crypto_news, get_sentiment_score
import os
import json

# Page configuration with custom theme
st.set_page_config(
    page_title="CryptoTrader Pro | Advanced Trading Platform",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for a more professional look
def apply_custom_css():
    st.markdown("""
    <style>
        /* Main theme colors */
        :root {
            --primary-color: #1E88E5;
            --background-color: #f5f7fa;
            --card-bg-color: white;
            --text-color: #333;
            --success-color: #4CAF50;
            --warning-color: #FFC107;
            --danger-color: #F44336;
            --neutral-color: #607D8B;
        }
        
        /* Global styles */
        .main {
            background-color: var(--background-color);
            padding: 1rem;
        }
        
        h1, h2, h3 {
            color: #1E3A8A;
            font-weight: 600;
        }
        
        /* Card components */
        .card {
            border-radius: 10px;
            background-color: var(--card-bg-color);
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            padding: 1.5rem;
            margin-bottom: 1rem;
        }
        
        .metric-card {
            text-align: center;
            border-radius: 8px;
            padding: 1rem;
            background-color: white;
            box-shadow: 0 2px 5px rgba(0, 0, 0, 0.1);
            transition: transform 0.3s;
        }
        
        .metric-card:hover {
            transform: translateY(-5px);
        }
        
        .metric-value {
            font-size: 1.8rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
        }
        
        .metric-label {
            font-size: 1rem;
            color: #64748B;
        }
        
        /* Status indicators */
        .status-indicator {
            display: inline-block;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 8px;
        }
        
        .status-active {
            background-color: #4CAF50;
            box-shadow: 0 0 8px #4CAF50;
        }
        
        .status-inactive {
            background-color: #F44336;
        }
        
        /* Button styles */
        .custom-button {
            border-radius: 8px;
            padding: 0.5rem 1rem;
            font-weight: 600;
            transition: all 0.3s;
            margin: 0.5rem 0;
        }
        
        /* News item styling */
        .news-item {
            padding: 1rem;
            border-radius: 8px;
            background-color: white;
            margin-bottom: 1rem;
            border-left: 4px solid #1E88E5;
        }
        
        .news-item.positive {
            border-left-color: #4CAF50;
        }
        
        .news-item.negative {
            border-left-color: #F44336;
        }
        
        .news-item.neutral {
            border-left-color: #FFC107;
        }
        
        .news-title {
            font-weight: 600;
            font-size: 1.1rem;
            margin-bottom: 0.5rem;
        }
        
        .news-meta {
            font-size: 0.8rem;
            color: #64748B;
            margin-bottom: 0.5rem;
        }
        
        /* Dataframe styling */
        .dataframe-container {
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 2px 5px rgba(0, 0, 0, 0.1);
        }
        
        /* Dashboard header */
        .dashboard-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1rem;
        }
        
        .dashboard-title {
            font-size: 2rem;
            font-weight: 700;
            background: linear-gradient(90deg, #1E3A8A, #3B82F6);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        
        /* Trade signals */
        .signal-buy {
            color: #4CAF50;
            font-weight: 700;
        }
        
        .signal-sell {
            color: #F44336;
            font-weight: 700;
        }
        
        /* Chart container */
        .chart-container {
            background-color: white;
            border-radius: 10px;
            padding: 1rem;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }
        
        /* Tab styling */
        .tab-container {
            margin-top: 1rem;
        }
        
        /* Make the streamlit footer less prominent */
        footer {
            visibility: hidden;
        }
    </style>
    """, unsafe_allow_html=True)

# Apply custom CSS
apply_custom_css()

# Constants
MAX_POINTS = 500
USDT_TO_INR = 83.0  # Will be updated with API call

asset_symbol_map = {
    "Bitcoin (BTC)": "btcusdt",
    "Ethereum (ETH)": "ethusdt", 
    "Solana (SOL)": "solusdt"
}

# File paths for backtesting data
BACKTEST_DATA = {
    "btcusdt": {"file": "data/btc_usdt_hourly.csv", "model": "models/btc_model.pkl"},
    "ethusdt": {"file": "data/eth_usdt_hourly.csv", "model": "models/eth_model.pkl"},
    "solusdt": {"file": "data/sol_usdt_hourly.csv", "model": "models/sol_model.pkl"}
}

# Helper Functions
def load_trades_from_file(symbol, source):
    path = f"trades/{symbol}_{source.lower()}.json"
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return []

def save_trades_to_file(symbol, trade_log, source):
    path = f"trades/{symbol}_{source.lower()}.json"
    os.makedirs("trades", exist_ok=True)
    with open(path, "w") as f:
        json.dump(trade_log, f, indent=2)

def fetch_usdt_inr():
    try:
        res = requests.get("https://api.exchangerate-api.com/v4/latest/USD")
        return res.json().get("rates", {}).get("INR", 83.0)  # fallback to ~₹83
    except:
        return 83.0

# Initialize session state
def init_session_state():
    global USDT_TO_INR
    USDT_TO_INR = fetch_usdt_inr()
    
    os.makedirs("trades", exist_ok=True)

    for asset in asset_symbol_map:
        key = asset_symbol_map[asset]

        for state_key, default in {
            f"{key}_price_data": pd.DataFrame(columns=["timestamp", "close", "close_inr"]),
            f"{key}_ws_thread": None,
            f"{key}_ws": None,
            f"{key}_is_live": False,
            f"{key}_is_holding": False,
            f"{key}_entry_price": 0.0,
            f"{key}_total_pnl": 0.0,
            f"{key}_auto_trade_ai": False,
            f"{key}_last_signal": 0,
            f"{key}_backtest_results": None,
            f"{key}_chart_timeframe": "1D"  # New state for chart timeframe
        }.items():
            if state_key not in st.session_state:
                st.session_state[state_key] = default

        # Initialize and load trade log
        trade_log_key = f"{key}_trade_log"
        if trade_log_key not in st.session_state:
            sma_trades = load_trades_from_file(key, "SMA")
            ai_trades = load_trades_from_file(key, "AI")
            st.session_state[trade_log_key] = sma_trades + ai_trades

# WebSocket Functions
def on_message_generator(symbol):
    def on_message(ws, message):
        try:
            data = json.loads(message)
            price = float(data['p'])
            timestamp = pd.to_datetime(data['T'], unit='ms')
            price_inr = round(price * USDT_TO_INR, 2)
            new_row = pd.DataFrame({"timestamp": [timestamp], "close": [price], "close_inr": [price_inr]})
            
            # Update the session state with the new price data
            df = st.session_state.get(f"{symbol}_price_data", pd.DataFrame(columns=["timestamp", "close", "close_inr"]))
            df = pd.concat([df, new_row]).tail(MAX_POINTS)
            st.session_state[f"{symbol}_price_data"] = df
        except Exception as e:
            print(f"Error processing message for {symbol}: {e}")
    return on_message

def on_error(ws, error):
    print(f"WebSocket error: {error}")

def on_close(ws, close_status_code, close_msg):
    print("WebSocket closed")

def start_websocket(symbol='btcusdt'):
    url = f"wss://stream.binance.com:9443/ws/{symbol}@trade"
    
    # First ensure any existing connection is closed
    if st.session_state.get(f"{symbol}_ws"):
        st.session_state[f"{symbol}_ws"].close()
    
    ws = websocket.WebSocketApp(
        url,
        on_message=on_message_generator(symbol),
        on_error=on_error,
        on_close=on_close
    )
    st.session_state[f"{symbol}_ws"] = ws

    def run_ws():
        try:
            print(f"Starting WebSocket for {symbol}")
            ws.run_forever()
            print(f"WebSocket for {symbol} stopped")
        except Exception as e:
            print(f"Error in WebSocket thread for {symbol}: {e}")

    thread = threading.Thread(target=run_ws, daemon=True)
    thread.start()
    st.session_state[f"{symbol}_ws_thread"] = thread
    print(f"WebSocket for {symbol} initialized and thread started")

def stop_websocket(symbol):
    if st.session_state.get(f"{symbol}_ws"):
        try:
            st.session_state[f"{symbol}_ws"].close()
            print(f"WebSocket for {symbol} closed")
        except Exception as e:
            print(f"Error closing WebSocket for {symbol}: {e}")
        finally:
            st.session_state[f"{symbol}_ws"] = None
            st.session_state[f"{symbol}_ws_thread"] = None
            st.session_state[f"{symbol}_is_live"] = False

# Data Fetching Functions
def fetch_historical_prices(symbol="btcusdt", interval="1h", limit=1000):
    url = f"https://api.binance.com/api/v3/klines"
    end_time = int(datetime.now().timestamp() * 1000)
    start_time = end_time - limit * 60 * 60 * 1000
    params = {"symbol": symbol.upper(), "interval": interval, "limit": limit, "startTime": start_time}
    try:
        response = requests.get(url, params=params)
        data = response.json()

        timestamps = [datetime.fromtimestamp(item[0] / 1000) for item in data]
        prices = [float(item[4]) for item in data]
        prices_inr = [round(p * USDT_TO_INR, 2) for p in prices]

        return pd.DataFrame({"timestamp": timestamps, "close": prices, "close_inr": prices_inr})
    except Exception as e:
        st.error(f"Error fetching historical prices: {e}")
        return pd.DataFrame(columns=["timestamp", "close", "close_inr"])

@st.cache_data(ttl=300)  # Cache news for 5 minutes
def get_cached_news(limit=5):
    return fetch_crypto_news(limit=limit)

# AI Model Functions
def load_model_for_asset(symbol):
    name = symbol.split("usdt")[0]
    model_path = f"models/{name}_model.pkl"
    if os.path.exists(model_path):
        return joblib.load(model_path)
    return None

def predict_ai_signal(df, model):
    if df.shape[0] < 30 or model is None:
        return None, None
    try:
        df = df.copy()
        df["returns"] = df["close"].pct_change()
        df["sma_short"] = df["close"].rolling(window=10).mean()
        df["sma_long"] = df["close"].rolling(window=30).mean()
        df["position"] = np.where(df["sma_short"] > df["sma_long"], 1, 0)
        df.dropna(inplace=True)
        
        if df.empty:
            return None, None
            
        features = ["close", "returns", "sma_short", "sma_long", "position"]
        latest = df.iloc[-1:]
        prediction = model.predict(latest[features])[0]
        probabilities = model.predict_proba(latest[features])[0]
        return prediction, probabilities
    except Exception as e:
        print(f"Error predicting signal: {e}")
        return None, None

# Trading Functions
def simulate_trades(df, symbol, source="AI", ai_signal=None, buy_thresh=0.6, sell_thresh=0.6, probs=None):
    if df.empty or df.shape[0] < 2:
        return

    position_signal = df.iloc[-1].get('Position', 0)
    last_signal = st.session_state.get(f"{symbol}_last_signal", 0)
    
    if position_signal != 0 and position_signal != last_signal:
        recent_news = fetch_crypto_news(limit=5)
        sentiment_score = get_sentiment_score(recent_news)

        sentiment_threshold = -0.2 if source == "AI" else -0.3

        if sentiment_score < sentiment_threshold:
            print(f"{symbol} - Trade skipped due to sentiment score ({sentiment_score} < {sentiment_threshold})")
            return

        is_holding = st.session_state[f"{symbol}_is_holding"]
        entry_price = st.session_state[f"{symbol}_entry_price"]
        trade_log = st.session_state[f"{symbol}_trade_log"]
        total_pnl = st.session_state[f"{symbol}_total_pnl"]

        price = df.iloc[-1]['close']
        timestamp = df.iloc[-1]['timestamp']

        if source == "SMA":
            if position_signal == 1 and not is_holding:
                print(f"{symbol} - Executing BUY signal at {price}")
                st.session_state[f"{symbol}_is_holding"] = True
                st.session_state[f"{symbol}_entry_price"] = price
                trade_log.append({
                    "Action": "Buy (SMA)", 
                    "Price": price, 
                    "Timestamp": str(timestamp), 
                    "Sentiment": sentiment_score
                })
                save_trades_to_file(symbol, trade_log, source)
                from utils.telegram_notifier import send_telegram_message
                send_telegram_message(f"🚀 *BUY Alert ({source})*\nAsset: `{symbol.upper()}`\nPrice: `{price}`\nSentiment Score: `{sentiment_score}`")

            elif position_signal == -1 and is_holding:
                pnl = price - entry_price
                print(f"{symbol} - Executing SELL signal at {price}, PnL: {pnl:.2f}")
                total_pnl += pnl
                st.session_state[f"{symbol}_is_holding"] = False
                st.session_state[f"{symbol}_entry_price"] = 0.0
                trade_log.append({
                    "Action": "Sell (SMA)", 
                    "Price": price, 
                    "Timestamp": str(timestamp), 
                    "PnL": round(pnl, 2), 
                    "Sentiment": sentiment_score
                })
                save_trades_to_file(symbol, trade_log, source)
                from utils.telegram_notifier import send_telegram_message
                send_telegram_message(f"🔻 *SELL Alert ({source})*\nAsset: `{symbol.upper()}`\nPrice: `{price}`\nPnL: `{pnl:.2f}`\nSentiment Score: `{sentiment_score}`")

        elif source == "AI" and probs is not None:
            try:
                model = load_model_for_asset(symbol)
                if model:
                    prob_buy = probs[list(model.classes_).index(1)]
                    prob_sell = probs[list(model.classes_).index(-1)]

                    if ai_signal == 1 and prob_buy >= buy_thresh and not is_holding:
                        print(f"{symbol} - Executing AI BUY signal at {price}")
                        st.session_state[f"{symbol}_is_holding"] = True
                        st.session_state[f"{symbol}_entry_price"] = price
                        trade_log.append({
                            "Action": "Buy (AI)", 
                            "Price": price, 
                            "Timestamp": str(timestamp), 
                            "Confidence": f"{prob_buy:.2f}",
                            "Sentiment": sentiment_score
                        })
                        save_trades_to_file(symbol, trade_log, source)
                        from utils.telegram_notifier import send_telegram_message
                        send_telegram_message(f"🚀 *BUY Alert ({source})*\nAsset: `{symbol.upper()}`\nPrice: `{price}`\nConfidence: `{prob_buy:.2f}`\nSentiment Score: `{sentiment_score}`")

                    elif ai_signal == -1 and prob_sell >= sell_thresh and is_holding:
                        pnl = price - entry_price
                        print(f"{symbol} - Executing AI SELL signal at {price}, PnL: {pnl:.2f}")
                        total_pnl += pnl
                        st.session_state[f"{symbol}_is_holding"] = False
                        st.session_state[f"{symbol}_entry_price"] = 0.0
                        trade_log.append({
                            "Action": "Sell (AI)", 
                            "Price": price,
                            "Timestamp": str(timestamp), 
                            "PnL": round(pnl, 2),
                            "Confidence": f"{prob_sell:.2f}",
                            "Sentiment": sentiment_score
                        })
                        save_trades_to_file(symbol, trade_log, source)
                        from utils.telegram_notifier import send_telegram_message
                        send_telegram_message(f"🔻 *SELL Alert ({source})*\nAsset: `{symbol.upper()}`\nPrice: `{price}`\nPnL: `{pnl:.2f}`\nConfidence: `{prob_sell:.2f}`\nSentiment Score: `{sentiment_score}`")
            except Exception as e:
                print(f"Error processing AI signal: {e}")

        st.session_state[f"{symbol}_trade_log"] = trade_log
        st.session_state[f"{symbol}_total_pnl"] = total_pnl
        st.session_state[f"{symbol}_last_signal"] = position_signal

# Backtesting Functions
def load_backtest_data(symbol):
    """Load historical data for backtesting."""
    try:
        file_path = BACKTEST_DATA[symbol]["file"]
        return pd.read_csv(file_path, parse_dates=["timestamp"])
    except Exception as e:
        st.error(f"Error loading backtest data: {e}")
        return pd.DataFrame(columns=["timestamp", "close"])

def run_strategy_backtest(symbol, strategies=None):
    """Run backtest for selected strategies and return results."""
    if not strategies:
        strategies = ["sma"]
    
    results = {}
    
    try:
        # Load data and model
        df = load_backtest_data(symbol)
        if df.empty:
            st.error(f"No backtest data available for {symbol}")
            return None
            
        model_path = BACKTEST_DATA[symbol]["model"]
        model = None
        if os.path.exists(model_path):
            model = joblib.load(model_path)
        
        initial_balance = 1000.0  # Starting with 1000 USDT
        
        # Run selected strategies
        if "sma" in strategies:
            from backtest.backtester import run_backtest_sma
            df_sma, balance_sma = run_backtest_sma(df, initial_balance=initial_balance)
            results["SMA"] = {"data": df_sma, "balance": balance_sma, "equity": "sma_equity"}
            
        if "sma_sentiment" in strategies:
            from backtest.backtester import run_backtest_sma_sentiment
            df_sma_sent, balance_sma_sent = run_backtest_sma_sentiment(df, initial_balance=initial_balance)
            results["SMA+Sentiment"] = {"data": df_sma_sent, "balance": balance_sma_sent, "equity": "sma_sentiment_equity"}
            
        if "ai" in strategies and model:
            from backtest.backtester import run_backtest_ai
            df_ai, balance_ai = run_backtest_ai(df, model, initial_balance=initial_balance)
            results["AI"] = {"data": df_ai, "balance": balance_ai, "equity": "ai_equity"}
            
        if "ai_sentiment" in strategies and model:
            from backtest.backtester import run_backtest_ai_sentiment
            df_ai_sent, balance_ai_sent = run_backtest_ai_sentiment(df, model, initial_balance=initial_balance)
            results["AI+Sentiment"] = {"data": df_ai_sent, "balance": balance_ai_sent, "equity": "ai_sentiment_equity"}
            
        return results
    except Exception as e:
        st.error(f"Error running backtest: {e}")
        return None

# UI Components
def create_metric_card(label, value, delta=None, delta_suffix="%", prefix="", suffix=""):
    """Create a styled metric card"""
    delta_html = ""
    if delta is not None:
        color = "green" if delta >= 0 else "red"
        arrow = "↑" if delta >= 0 else "↓"
        delta_html = f"""
        <div style="color: {color}; font-size: 1rem; margin-top: 0.25rem;">
            {arrow} {abs(delta):.2f}{delta_suffix}
        </div>
        """
    
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-value">{prefix}{value}{suffix}</div>
        {delta_html}
        <div class="metric-label">{label}</div>
    </div>
    """, unsafe_allow_html=True)

def display_news_item(item):
    sentiment = item.get('sentiment', 'Neutral')
    sentiment_score = item.get('sentiment_score', 0)
    
    sentiment_class = "neutral"
    if sentiment_score > 0.1:
        sentiment_class = "positive"
    elif sentiment_score < -0.1:
        sentiment_class = "negative"
    
    st.markdown(f"""
    <div class="news-item {sentiment_class}">
        <div class="news-title">{item.get('title', 'No Title')}</div>
        <div class="news-meta">
            Source: {item.get('source', 'Unknown')} | Published: {item.get('published', 'N/A')[:10]} | 
            Sentiment: {sentiment} ({sentiment_score:.2f})
        </div>
        <div>{item.get('summary', 'No summary available')}</div>
    </div>
    """, unsafe_allow_html=True)

def create_advanced_price_chart(df, symbol, asset_name, short_window, long_window):
    """Create an advanced price chart with indicators"""
    if df.empty or len(df) < long_window:
        return None
    
    # Add indicators
    df = df.copy()
    df['SMA_Short'] = df['close'].rolling(window=short_window).mean()
    df['SMA_Long'] = df['close'].rolling(window=long_window).mean()
    df['Upper_Band'] = df['close'].rolling(window=20).mean() + (df['close'].rolling(window=20).std() * 2)
    df['Lower_Band'] = df['close'].rolling(window=20).mean() - (df['close'].rolling(window=20).std() * 2)
    df['Volume_MA'] = df['close'].rolling(window=10).mean()  # Using price as proxy for volume
    
    # Create subplots
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, 
                       vertical_spacing=0.03, 
                       row_heights=[0.7, 0.3],
                       subplot_titles=(f"{asset_name} Price", "Relative Strength"))
    
    # Add price candlesticks
    fig.add_trace(go.Scatter(
        x=df['timestamp'], 
        y=df['close'],
        line=dict(color='#1E88E5', width=2),
        name='Price',
        hovertemplate='%{y:$,.2f}<extra></extra>'
    ), row=1, col=1)
    
    # Add moving averages
    fig.add_trace(go.Scatter(
        x=df['timestamp'], 
        y=df['SMA_Short'],
        line=dict(color='#26A69A', width=1.5, dash='dash'),
        name=f'SMA {short_window}'
    ), row=1, col=1)
    
    fig.add_trace(go.Scatter(
        x=df['timestamp'], 
        y=df['SMA_Long'],
        line=dict(color='#EF5350', width=1.5, dash='dash'),
        name=f'SMA {long_window}'
    ), row=1, col=1)
    
    # Add Bollinger Bands
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['Upper_Band'],
        line=dict(color='rgba(0,0,0,0)'),
        hoverinfo='none',
        showlegend=False
    ), row=1, col=1)
    
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['Lower_Band'],
        line=dict(color='rgba(0,0,0,0)'),
        fill='tonexty',
        fillcolor='rgba(126, 189, 194, 0.2)',
        hoverinfo='none',
        name='Bollinger Bands'
    ), row=1, col=1)
    
    # Add a simple RSI indicator in the second subplot
    # Calculate a proxy RSI since we don't have OHLC data
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['RSI'],
        line=dict(color='#673AB7', width=1.5),
        name='RSI'
    ), row=2, col=1)
    
    # Add RSI guidelines
    fig.add_trace(go.Scatter(
        x=[df['timestamp'].iloc[0], df['timestamp'].iloc[-1]],
        y=[70, 70],
        line=dict(color='red', width=1, dash='dash'),
        hoverinfo='none',
        showlegend=False
    ), row=2, col=1)
    
    fig.add_trace(go.Scatter(
        x=[df['timestamp'].iloc[0], df['timestamp'].iloc[-1]],
        y=[30, 30],
        line=dict(color='green', width=1, dash='dash'),
        hoverinfo='none',
        showlegend=False
    ), row=2, col=1)
    
    # Add buy/sell signals
    df['Position'] = np.where(df['SMA_Short'] > df['SMA_Long'], 1, np.where(df['SMA_Short'] < df['SMA_Long'], -1, 0))
    df['Signal'] = df['Position'].diff()
    
    buy_signals = df[df['Signal'] == 1]
    sell_signals = df[df['Signal'] == -1]
    
    if not buy_signals.empty:
        fig.add_trace(go.Scatter(
            x=buy_signals['timestamp'], 
            y=buy_signals['close'],
            mode='markers',
            marker=dict(symbol='triangle-up', size=12, color='green'),
            name='Buy Signal',
            hovertemplate='Buy: %{y:$,.2f}<extra></extra>'
        ), row=1, col=1)
    
    if not sell_signals.empty:
        fig.add_trace(go.Scatter(
            x=sell_signals['timestamp'], 
            y=sell_signals['close'],
            mode='markers',
            marker=dict(symbol='triangle-down', size=12, color='red'),
            name='Sell Signal',
            hovertemplate='Sell: %{y:$,.2f}<extra></extra>'
        ), row=1, col=1)
    
    # Update layout
    fig.update_layout(
        height=800,
        title=f"{asset_name} - Advanced Price Analysis",
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        margin=dict(l=20, r=20, t=80, b=20),
        plot_bgcolor='rgba(240,240,240,0.9)',
        paper_bgcolor='rgba(240,240,240,0)'
    )
    
    # Update y-axis titles
    fig.update_yaxes(title_text="Price (USDT)", row=1, col=1)
    fig.update_yaxes(title_text="RSI", row=2, col=1)
    
    return fig


    # Main Dashboard Layout
def main():
    init_session_state()
    
    # Auto-refresh every 60 seconds
    st_autorefresh(interval=60 * 1000, key="data_refresh")
    
    # Dashboard Header
    st.markdown("""
    <div class="dashboard-header">
        <h1 class="dashboard-title">CryptoTrader Pro</h1>
        <div>
            <span class="status-indicator status-active"></span>
            <span>Live Trading Platform</span>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Get news data
    news = get_cached_news(limit=5)
    
    # Main tabs
    main_tabs = st.tabs(["📈 Live Trading", "🔬 Backtesting", "📰 Market News", "⚙️ Settings"])
    
    with main_tabs[0]:  # Live Trading Tab
        st.header("Real-Time Trading Dashboard")
        
        # Quick stats row
        st.markdown("### Market Overview")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            create_metric_card("BTC Price", f"${st.session_state.get('btcusdt_price_data', pd.DataFrame()).iloc[-1]['close']:,.2f}" 
                             if not st.session_state.get('btcusdt_price_data', pd.DataFrame()).empty else "$-", 
                             delta=2.5)
        with col2:
            create_metric_card("ETH Price", f"${st.session_state.get('ethusdt_price_data', pd.DataFrame()).iloc[-1]['close']:,.2f}" 
                             if not st.session_state.get('ethusdt_price_data', pd.DataFrame()).empty else "$-", 
                             delta=-1.2)
        with col3:
            create_metric_card("SOL Price", f"${st.session_state.get('solusdt_price_data', pd.DataFrame()).iloc[-1]['close']:,.2f}" 
                             if not st.session_state.get('solusdt_price_data', pd.DataFrame()).empty else "$-", 
                             delta=3.8)
        with col4:
            create_metric_card("USDT/INR", f"₹{USDT_TO_INR:.2f}", delta=0.5)
        
        # News summary on top
        with st.expander("📰 Latest Market News with Sentiment", expanded=False):
            if news:
                for item in news:
                    display_news_item(item)
            else:
                st.warning("Could not fetch news right now. Try again later.")

        # Create tabs for each asset
        asset_tabs = st.tabs(list(asset_symbol_map.keys()))

        # Process each asset in its respective tab
        for i, (asset_name, symbol) in enumerate(asset_symbol_map.items()):
            with asset_tabs[i]:
                st.subheader(f"{asset_name} Trading Dashboard")

                # Strategy controls in columns
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("#### 📊 SMA Strategy")
                    short_window = st.slider(f"Short SMA Window", 5, 30, 10, key=f"{symbol}_short")
                    long_window = st.slider(f"Long SMA Window", 20, 100, 30, key=f"{symbol}_long")
                
                with col2:
                    st.markdown("#### 🤖 AI Strategy")
                    st.toggle("Enable Auto-Trade by AI", key=f"{symbol}_auto_trade_ai")
                    buy_thresh = st.slider("Buy Confidence Threshold", 0.0, 1.0, 0.6, step=0.01, key=f"{symbol}_buy_thresh")
                    sell_thresh = st.slider("Sell Confidence Threshold", 0.0, 1.0, 0.6, step=0.01, key=f"{symbol}_sell_thresh")

                # Start/Stop feed controls
                col1, col2 = st.columns(2)
                with col1:
                    if st.button(f"🚀 Start {asset_name} Feed", key=f"{symbol}_start", 
                                type="primary" if not st.session_state[f"{symbol}_is_live"] else "secondary"):
                        if not st.session_state[f"{symbol}_is_live"]:
                            # Fetch initial historical data
                            initial_data = fetch_historical_prices(symbol)
                            if not initial_data.empty:
                                st.session_state[f"{symbol}_price_data"] = initial_data
                                # Start the websocket in a separate thread
                                start_websocket(symbol)
                                st.session_state[f"{symbol}_is_live"] = True
                                st.toast(f"{asset_name} feed started!")
                            else:
                                st.error(f"Failed to fetch historical data for {asset_name}")
                with col2:
                    if st.button(f"🛑 Stop {asset_name} Feed", key=f"{symbol}_stop",
                               type="primary" if st.session_state[f"{symbol}_is_live"] else "secondary"):
                        stop_websocket(symbol)
                        st.toast(f"{asset_name} feed stopped!")

                # Set up auto-refresh only if this specific asset's feed is live
                if st.session_state[f"{symbol}_is_live"]:
                    st_autorefresh(interval=10000, key=f"{symbol}_refresh_{i}", limit=None)
                    
                    # Display current price if available
                    df = st.session_state[f"{symbol}_price_data"]
                    if not df.empty:
                        latest_price = df.iloc[-1]['close']
                        latest_price_inr = df.iloc[-1]['close_inr']
                        col1, col2 = st.columns(2)
                        with col1:
                            create_metric_card(f"Current {asset_name} (USDT)", f"${latest_price:,.2f}")
                        with col2:
                            create_metric_card(f"Current {asset_name} (INR)", f"₹{latest_price_inr:,.2f}")

                # Create a chart placeholder specific to this tab
                st.markdown("### Price Chart with Signals")
                chart_placeholder = st.empty()
                
                # Get the data for this specific asset
                df = st.session_state[f"{symbol}_price_data"]

                # Only proceed if we have enough data points
                if len(df) >= long_window:
                    # Apply SMA strategy to the data
                    df_with_strategy = sma_crossover_strategy(df.copy(), short_window, long_window)
                    
                    # Simulate trades based on the signals
                    simulate_trades(df_with_strategy, symbol, source="SMA")

                    # Create the advanced chart
                    fig = create_advanced_price_chart(df_with_strategy, symbol, asset_name, short_window, long_window)
                    
                    if fig:
                        # Display the chart in this tab's placeholder
                        with st.container():
                            st.plotly_chart(fig, use_container_width=True)

                    # AI model predictions
                    model = load_model_for_asset(symbol)
                    if model:
                        prediction, probs = predict_ai_signal(df_with_strategy, model)

                        if probs is not None:
                            st.markdown("### AI Trade Confidence")
                            class_labels = list(model.classes_)
                            
                            # Display confidence levels in columns
                            conf_col1, conf_col2, conf_col3 = st.columns(3)
                            with conf_col1:
                                st.metric("BUY Confidence", f"{probs[class_labels.index(1)]*100:.1f}%",
                                         delta=f"{(probs[class_labels.index(1)] - 0.5)*100:.1f}%" if probs[class_labels.index(1)] > 0.5 else None,
                                         delta_color="normal")
                            with conf_col2:
                                st.metric("HOLD Confidence", f"{probs[class_labels.index(0)]*100:.1f}%")
                            with conf_col3:
                                st.metric("SELL Confidence", f"{probs[class_labels.index(-1)]*100:.1f}%",
                                         delta=f"{(probs[class_labels.index(-1)] - 0.5)*100:.1f}%" if probs[class_labels.index(-1)] > 0.5 else None,
                                         delta_color="inverse")

                            if st.session_state[f"{symbol}_auto_trade_ai"]:
                                simulate_trades(df_with_strategy, symbol, source="AI", ai_signal=prediction,
                                              buy_thresh=buy_thresh, sell_thresh=sell_thresh, probs=probs)

                    # Trade log and position information
                    st.markdown("### Trading Activity")
                    
                    # Current position card
                    if st.session_state[f"{symbol}_is_holding"]:
                        entry_price = st.session_state[f"{symbol}_entry_price"]
                        current_price = df.iloc[-1]['close'] if not df.empty else 0
                        unrealized_pnl = current_price - entry_price if entry_price > 0 else 0
                        pnl_pct = (unrealized_pnl / entry_price) * 100 if entry_price > 0 else 0
                        
                        st.markdown("#### 📊 Current Position")
                        pos_col1, pos_col2, pos_col3 = st.columns(3)
                        with pos_col1:
                            create_metric_card("Entry Price", f"${entry_price:.2f}")
                        with pos_col2:
                            create_metric_card("Current Price", f"${current_price:.2f}")
                        with pos_col3:
                            create_metric_card("Unrealized PnL", 
                                            f"${unrealized_pnl:.2f}",
                                            delta=f"{pnl_pct:.2f}%")
                    
                    # Trade history
                    st.markdown("#### 📜 Trade History")
                    trade_df = pd.DataFrame(st.session_state[f"{symbol}_trade_log"])
                    if not trade_df.empty:
                        st.dataframe(
                            trade_df.style.applymap(
                                lambda x: 'color: green' if 'Buy' in str(x) else 'color: red' if 'Sell' in str(x) else '',
                                subset=['Action']
                            ),
                            use_container_width=True,
                            hide_index=True
                        )
                        
                        # PnL summary
                        total_pnl = st.session_state[f"{symbol}_total_pnl"]
                        col1, col2 = st.columns(2)
                        with col1:
                            create_metric_card("Total PnL (USDT)", f"${total_pnl:.2f}",
                                             delta=(total_pnl / 1000) * 100 if total_pnl != 0 else None)
                        with col2:
                            create_metric_card("Total PnL (INR)", f"₹{total_pnl * USDT_TO_INR:.2f}")

                        # Add download button
                        csv = trade_df.to_csv(index=False).encode('utf-8')
                        st.download_button(
                            "📥 Download Trade Log", csv,
                            file_name=f"{symbol}_trade_log_{datetime.now().date()}.csv",
                            mime="text/csv"
                        )
                    else:
                        st.info("No trades executed yet.")
                else:
                    st.info(f"Waiting for enough data... (need {long_window} data points, have {len(df)})")
    
    with main_tabs[1]:  # Backtesting Tab
        st.header("Strategy Backtesting Laboratory")
        st.markdown("Test different trading strategies against historical data to evaluate performance.")
        
        # Select asset for backtesting
        asset_name = st.selectbox("Select Asset for Backtesting", 
                                list(asset_symbol_map.keys()),
                                key="backtest_asset")
        symbol = asset_symbol_map[asset_name]
        
        # Strategy selection cards
        st.markdown("### Strategy Selection")
        col1, col2 = st.columns(2)
        with col1:
            with st.container(border=True):
                use_sma = st.checkbox("Simple Moving Average (SMA)", value=True, key="use_sma")
                if use_sma:
                    st.caption("Basic SMA crossover strategy without sentiment filtering")
                
                use_sma_sent = st.checkbox("SMA + Sentiment Filter", value=True, key="use_sma_sent")
                if use_sma_sent:
                    st.caption("SMA strategy that avoids trades during negative sentiment")
        
        with col2:
            with st.container(border=True):
                use_ai = st.checkbox("AI Model", value=True, key="use_ai")
                if use_ai:
                    st.caption("Machine learning model predicting optimal trades")
                
                use_ai_sent = st.checkbox("AI + Sentiment Filter", value=True, key="use_ai_sent")
                if use_ai_sent:
                    st.caption("AI model that incorporates sentiment analysis")
        
        # Backtest parameters
        st.markdown("### Backtest Parameters")
        with st.container(border=True):
            backtest_initial = st.number_input("Initial Balance (USDT)", value=1000.0, min_value=100.0, step=100.0)
            st.caption("Starting capital for the backtest simulation")
        
        # Run backtest button
        if st.button("🚀 Run Backtest", type="primary"):
            with st.spinner(f"Running backtest for {asset_name}..."):
                # Determine which strategies to run
                strategies = []
                if use_sma:
                    strategies.append("sma")
                if use_sma_sent:
                    strategies.append("sma_sentiment")
                if use_ai:
                    strategies.append("ai")
                if use_ai_sent:
                    strategies.append("ai_sentiment")
                
                # Run backtest
                results = run_strategy_backtest(symbol, strategies)
                
                if results:
                    st.session_state[f"{symbol}_backtest_results"] = results
                    st.toast("Backtest completed successfully!")
                else:
                    st.error("Failed to run backtest. Check logs for details.")
        
        # Display backtest results if available
        if f"{symbol}_backtest_results" in st.session_state and st.session_state[f"{symbol}_backtest_results"]:
            results = st.session_state[f"{symbol}_backtest_results"]
            
            # Create equity curve chart
            st.markdown("### Equity Curve Comparison")
            fig = go.Figure()
            
            # Combine all equity curves in one dataframe
            combined_data = None
            
            for strategy_name, strategy_result in results.items():
                data = strategy_result["data"]
                equity_column = strategy_result["equity"]
                
                if combined_data is None:
                    combined_data = data[["timestamp", equity_column]].rename(columns={equity_column: strategy_name})
                else:
                    combined_data = combined_data.merge(
                        data[["timestamp", equity_column]].rename(columns={equity_column: strategy_name}),
                        on="timestamp",
                        how="outer"
                    )
                
                # Add to chart
                fig.add_trace(go.Scatter(
                    x=data["timestamp"], 
                    y=data[equity_column],
                    name=strategy_name,
                    line=dict(width=2)
                ))
            
            fig.update_layout(
                height=500,
                title=f"{asset_name} - Strategy Performance Comparison",
                xaxis_title="Time",
                yaxis_title="Equity (USDT)",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
                hovermode="x unified",
                template="plotly_white"
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Display performance metrics
            st.markdown("### Strategy Performance Metrics")
            
            metrics = []
            for strategy_name, strategy_result in results.items():
                initial_balance = backtest_initial
                final_balance = strategy_result["balance"]
                profit = final_balance - initial_balance
                profit_pct = (profit / initial_balance) * 100
                
                metrics.append({
                    "Strategy": strategy_name,
                    "Initial Balance": f"${initial_balance:,.2f}",
                    "Final Balance": f"${final_balance:,.2f}",
                    "Profit/Loss": f"${profit:,.2f}",
                    "Return": f"{profit_pct:.2f}%",
                    "Return Color": "green" if profit_pct >= 0 else "red"
                })
            
            # Display as styled dataframe
            st.dataframe(
                pd.DataFrame(metrics).style.apply(
                    lambda x: ['background-color: lightgreen' if x['Return Color'] == 'green' 
                             else 'background-color: lightcoral' for _ in x], 
                    axis=1
                ).hide(axis="index"),
                use_container_width=True,
                column_config={
                    "Return Color": st.column_config.Column(disabled=True),
                    "Strategy": st.column_config.Column(width="medium"),
                    "Initial Balance": st.column_config.Column(width="small"),
                    "Final Balance": st.column_config.Column(width="small"),
                    "Profit/Loss": st.column_config.Column(width="small"),
                    "Return": st.column_config.Column(width="small")
                }
            )
            
            # Download backtest results
            if combined_data is not None:
                csv = combined_data.to_csv(index=False).encode('utf-8')
                st.download_button(
                    "📥 Download Backtest Results", 
                    csv,
                    file_name=f"{symbol}_backtest_results_{datetime.now().date()}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
    
    with main_tabs[2]:  # News Tab
        st.header("Cryptocurrency Market News")
        st.markdown("Stay updated with the latest news and market sentiment.")
        
        if news:
            # Overall sentiment gauge
            st.markdown("### Market Sentiment Analysis")
            sentiment_scores = [item['sentiment_score'] for item in news if 'sentiment_score' in item]
            if sentiment_scores:
                avg_sentiment = sum(sentiment_scores) / len(sentiment_scores)
                
                # Create columns for gauge and interpretation
                col1, col2 = st.columns([1, 2])
                with col1:
                    # Gauge chart
                    fig = go.Figure(go.Indicator(
                        mode = "gauge+number",
                        value = avg_sentiment,
                        domain = {'x': [0, 1], 'y': [0, 1]},
                        title = {'text': "Current Sentiment"},
                        gauge = {
                            'axis': {'range': [-1, 1]},
                            'bar': {'color': "darkblue"},
                            'steps': [
                                {'range': [-1, -0.5], 'color': "#EF5350"},
                                {'range': [-0.5, -0.1], 'color': "#FFA726"},
                                {'range': [-0.1, 0.1], 'color': "#FFEE58"},
                                {'range': [0.1, 0.5], 'color': "#66BB6A"},
                                {'range': [0.5, 1], 'color': "#42A5F5"}
                            ],
                            'threshold': {
                                'line': {'color': "black", 'width': 4},
                                'thickness': 0.75,
                                'value': avg_sentiment
                            }
                        }
                    ))
                    fig.update_layout(height=300, margin=dict(t=50, b=10))
                    st.plotly_chart(fig, use_container_width=True)
                
                with col2:
                    # Text interpretation
                    if avg_sentiment < -0.5:
                        sentiment_text = "Extremely Bearish"
                        sentiment_color = "#EF5350"
                        recommendation = "⚠️ High risk environment. Consider reducing positions or staying out of the market."
                    elif avg_sentiment < -0.1:
                        sentiment_text = "Bearish"
                        sentiment_color = "#FFA726"
                        recommendation = "⚠️ Caution advised. Negative sentiment may lead to downward pressure."
                    elif avg_sentiment < 0.1:
                        sentiment_text = "Neutral"
                        sentiment_color = "#FFEE58"
                        recommendation = "ℹ️ Market sentiment is balanced. Trade with normal risk parameters."
                    elif avg_sentiment < 0.5:
                        sentiment_text = "Bullish"
                        sentiment_color = "#66BB6A"
                        recommendation = "✅ Positive sentiment. Favorable conditions for long positions."
                    else:
                        sentiment_text = "Extremely Bullish"
                        sentiment_color = "#42A5F5"
                        recommendation = "🚀 Strong positive sentiment. Market likely to continue upward trend."
                    
                    st.markdown(f"""
                    <div style="background-color:{sentiment_color}20; padding:1rem; border-radius:10px; border-left:4px solid {sentiment_color}">
                        <h3 style="color:{sentiment_color}; margin-top:0;">Current Sentiment: <strong>{sentiment_text}</strong></h3>
                        <p>{recommendation}</p>
                    </div>
                    """, unsafe_allow_html=True)
            
            # News articles
            st.markdown("### Latest News Articles")
            for item in news:
                display_news_item(item)
        else:
            st.warning("Could not fetch news at this time. Please try again later.")
    
    with main_tabs[3]:  # Settings Tab
        st.header("Platform Settings")
        
        st.markdown("### API Configuration")
        with st.form("api_settings"):
            binance_api_key = st.text_input("Binance API Key", type="password")
            binance_api_secret = st.text_input("Binance API Secret", type="password")
            telegram_bot_token = st.text_input("Telegram Bot Token", type="password")
            telegram_chat_id = st.text_input("Telegram Chat ID")
            
            if st.form_submit_button("Save API Settings"):
                # Here you would typically save these to a config file or environment variables
                st.success("API settings saved! (Note: This is a demo - settings aren't actually persisted)")
        
        st.markdown("### Trading Parameters")
        with st.form("trading_params"):
            default_sma_short = st.number_input("Default Short SMA Window", value=10, min_value=5, max_value=50)
            default_sma_long = st.number_input("Default Long SMA Window", value=30, min_value=10, max_value=100)
            default_buy_thresh = st.slider("Default Buy Confidence Threshold", 0.5, 1.0, 0.6, step=0.01)
            default_sell_thresh = st.slider("Default Sell Confidence Threshold", 0.5, 1.0, 0.6, step=0.01)
            
            if st.form_submit_button("Save Trading Parameters"):
                st.success("Trading parameters saved!")
        
        st.markdown("### System Information")
        with st.expander("Platform Status"):
            st.write(f"**WebSocket Connections:**")
            for asset in asset_symbol_map.values():
                status = "🟢 Active" if st.session_state.get(f"{asset}_is_live") else "🔴 Inactive"
                st.write(f"- {asset.upper()}: {status}")
            
            st.write("\n**Memory Usage:**")
            # This would be more accurate with psutil or similar
            st.write(f"- Approx. data points in memory: {sum(len(st.session_state.get(f'{asset}_price_data', pd.DataFrame())) for asset in asset_symbol_map.values())}")
            
            st.write("\n**Last Updated:**")
            st.write(f"- {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == "__main__":
    main()