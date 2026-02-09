# backtest/backtester.py

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
import matplotlib.pyplot as plt
import joblib
import numpy as np
from strategies.sma_crossover import sma_crossover_strategy
from utils.news_fetcher import get_sentiment_score, fetch_crypto_news

def get_latest_data_file(symbol):
    """Get the most comprehensive and recent data file available for a symbol"""
    data_dir = "data"
    
    # Priority order: hourly (most recent) > 2 years > 3 months > 2 months > base file
    file_options = [
        f"{data_dir}/{symbol}_usdt_hourly.csv",  # Most recent data
        f"{data_dir}/{symbol}_usdt_2_years.csv",
        f"{data_dir}/{symbol}_usdt_3_months.csv", 
        f"{data_dir}/{symbol}_usdt_2_months.csv",
        f"{data_dir}/{symbol}_usdt.csv"
    ]
    
    for file_path in file_options:
        if os.path.exists(file_path):
            # Check if hourly file is recent (within last day)
            if "hourly" in file_path and os.path.exists(file_path):
                try:
                    df_check = pd.read_csv(file_path, parse_dates=["timestamp"])
                    latest_date = df_check['timestamp'].max()
                    current_date = pd.Timestamp.now()
                    if (current_date - latest_date).days <= 1:
                        print(f"🕐 Using fresh hourly data (updated today)")
                        return file_path
                except:
                    pass
            return file_path
    
    raise FileNotFoundError(f"No data file found for {symbol}")

def get_comprehensive_data(symbol):
    """Combine historical data with latest hourly data for comprehensive backtesting"""
    data_dir = "data"
    
    # Try to load historical data first (2 years for comprehensive history)
    historical_file = f"{data_dir}/{symbol}_usdt_2_years.csv"
    hourly_file = f"{data_dir}/{symbol}_usdt_hourly.csv"
    
    dfs_to_combine = []
    
    # Load historical data if available
    if os.path.exists(historical_file):
        try:
            df_historical = pd.read_csv(historical_file, parse_dates=["timestamp"])
            dfs_to_combine.append(df_historical)
            print(f"📚 Loaded historical data: {len(df_historical)} points ({df_historical['timestamp'].min()} to {df_historical['timestamp'].max()})")
        except Exception as e:
            print(f"⚠️ Could not load historical data: {e}")
    
    # Load recent hourly data if available
    if os.path.exists(hourly_file):
        try:
            df_hourly = pd.read_csv(hourly_file, parse_dates=["timestamp"])
            dfs_to_combine.append(df_hourly)
            print(f"🕐 Loaded hourly data: {len(df_hourly)} points ({df_hourly['timestamp'].min()} to {df_hourly['timestamp'].max()})")
        except Exception as e:
            print(f"⚠️ Could not load hourly data: {e}")
    
    if not dfs_to_combine:
        # Fallback to any available data
        return pd.read_csv(get_latest_data_file(symbol), parse_dates=["timestamp"])
    
    # Combine data and remove duplicates
    df_combined = pd.concat(dfs_to_combine, ignore_index=True)
    df_combined = df_combined.drop_duplicates(subset=['timestamp']).sort_values('timestamp').reset_index(drop=True)
    
    print(f"📊 Combined dataset: {len(df_combined)} points ({df_combined['timestamp'].min()} to {df_combined['timestamp'].max()})")
    
    return df_combined

ASSETS = {
    "Bitcoin (BTC)": {"symbol": "btc", "model": "models/btc_model.pkl"},
    "Ethereum (ETH)": {"symbol": "eth", "model": "models/eth_model.pkl"}, 
    "Solana (SOL)": {"symbol": "sol", "model": "models/sol_model.pkl"}
}

def generate_features(df):
    df = df.copy()
    df["returns"] = df["close"].pct_change()
    df["sma_short"] = df["close"].rolling(window=10).mean()
    df["sma_long"] = df["close"].rolling(window=30).mean()
    df["position"] = np.where(df["sma_short"] > df["sma_long"], 1, 0)
    df.dropna(inplace=True)
    return df

def add_ai_signals(df, model):
    df = generate_features(df)
    features = ["close", "returns", "sma_short", "sma_long", "position"]
    if df.empty: return df
    df["AI_Signal"] = model.predict(df[features])
    return df

def run_backtest_sma(df, short_window=10, long_window=30, initial_balance=1000.0):
    df = sma_crossover_strategy(df.copy(), short_window, long_window)
    balance, position, entry_price = initial_balance, 0, 0
    equity_curve = []

    for _, row in df.iterrows():
        price, signal = row["close"], row["Position"]

        if signal == 1 and position == 0:
            entry_price = price
            position = 1
        elif signal == -1 and position == 1:
            balance += price - entry_price
            position = 0

        equity_curve.append(balance + (price - entry_price if position else 0))

    df["sma_equity"] = equity_curve
    return df, balance

def run_backtest_sma_sentiment(df, short_window=10, long_window=30, initial_balance=1000.0):
    df = sma_crossover_strategy(df.copy(), short_window, long_window)
    balance, position, entry_price = initial_balance, 0, 0
    equity_curve = []
    sentiment_score = get_sentiment_score(fetch_crypto_news(limit=5))  # 🔁 only once

    for _, row in df.iterrows():
        price, signal = row["close"], row["Position"]

        if sentiment_score < -0.3:
            equity_curve.append(balance + (price - entry_price if position else 0))
            continue

        if signal == 1 and position == 0:
            entry_price = price
            position = 1
        elif signal == -1 and position == 1:
            balance += price - entry_price
            position = 0

        equity_curve.append(balance + (price - entry_price if position else 0))

    df["sma_sentiment_equity"] = equity_curve
    return df, balance

def run_backtest_ai(df, model, initial_balance=1000.0):
    df = add_ai_signals(df.copy(), model)
    balance, position, entry_price = initial_balance, 0, 0
    equity_curve = []

    for _, row in df.iterrows():
        price, signal = row["close"], row["AI_Signal"]

        if signal == 1 and position == 0:
            entry_price = price
            position = 1
        elif signal == -1 and position == 1:
            balance += price - entry_price
            position = 0

        equity_curve.append(balance + (price - entry_price if position else 0))

    df["ai_equity"] = equity_curve
    return df, balance

def run_backtest_ai_sentiment(df, model, initial_balance=1000.0):
    df = add_ai_signals(df.copy(), model)
    balance, position, entry_price = initial_balance, 0, 0
    equity_curve = []
    sentiment_score = get_sentiment_score(fetch_crypto_news(limit=5))  # 🔁 only once

    for _, row in df.iterrows():
        price, signal = row["close"], row["AI_Signal"]

        if sentiment_score < -0.3:
            equity_curve.append(balance + (price - entry_price if position else 0))
            continue

        if signal == 1 and position == 0:
            entry_price = price
            position = 1
        elif signal == -1 and position == 1:
            balance += price - entry_price
            position = 0

        equity_curve.append(balance + (price - entry_price if position else 0))

    df["ai_sentiment_equity"] = equity_curve
    return df, balance

def plot_equity(df, asset_name):
    plt.figure(figsize=(14, 6))
    if "sma_equity" in df:
        plt.plot(df["timestamp"], df["sma_equity"], label="SMA")
    if "sma_sentiment_equity" in df:
        plt.plot(df["timestamp"], df["sma_sentiment_equity"], label="SMA + Sentiment")
    if "ai_equity" in df:
        plt.plot(df["timestamp"], df["ai_equity"], label="AI")
    if "ai_sentiment_equity" in df:
        plt.plot(df["timestamp"], df["ai_sentiment_equity"], label="AI + Sentiment")

    plt.title(f"Equity Curve Comparison - {asset_name}")
    plt.xlabel("Time")
    plt.ylabel("Equity (USDT)")
    plt.legend()
    plt.grid()
    plt.tight_layout()
    plt.show()

def run_comparisons():
    for asset_name, details in ASSETS.items():
        print(f"\n🔍 Running backtest for: {asset_name}")
        
        try:
            # Get comprehensive data (historical + recent)
            df = get_comprehensive_data(details["symbol"])
            
            # Load model
            model_file = details["model"]
            if not os.path.exists(model_file):
                print(f"⚠️ Model file not found: {model_file}")
                print(f"🔄 Skipping AI backtests for {asset_name}")
                
                # Run only SMA backtests
                df_sma, balance_sma = run_backtest_sma(df)
                df_sma_sent, balance_sma_sent = run_backtest_sma_sentiment(df)
                
                # Merge SMA equity columns
                df_merged = df_sma.merge(df_sma_sent[["timestamp", "sma_sentiment_equity"]], on="timestamp", how="inner")
                
                plot_equity(df_merged, asset_name)
                
                print(f"💰 Final SMA Balance: ${balance_sma:.2f}")
                print(f"💰 Final SMA+Sentiment Balance: ${balance_sma_sent:.2f}")
                print(f"ℹ️ AI backtests skipped due to missing model")
                continue
                
            model = joblib.load(model_file)
            print(f"🤖 Model loaded: {model_file}")

            # Run all backtests
            print("🔄 Running SMA strategy backtest...")
            df_sma, balance_sma = run_backtest_sma(df)
            
            print("🔄 Running SMA + Sentiment strategy backtest...")
            df_sma_sent, balance_sma_sent = run_backtest_sma_sentiment(df)
            
            print("🔄 Running AI strategy backtest...")
            df_ai, balance_ai = run_backtest_ai(df, model)
            
            print("🔄 Running AI + Sentiment strategy backtest...")
            df_ai_sent, balance_ai_sent = run_backtest_ai_sentiment(df, model)

            # Merge all equity columns by timestamp
            df_merged = df_sma.merge(df_sma_sent[["timestamp", "sma_sentiment_equity"]], on="timestamp", how="inner")
            df_merged = df_merged.merge(df_ai[["timestamp", "ai_equity"]], on="timestamp", how="inner")
            df_merged = df_merged.merge(df_ai_sent[["timestamp", "ai_sentiment_equity"]], on="timestamp", how="inner")

            print("📈 Generating equity curve plot...")
            plot_equity(df_merged, asset_name)

            print(f"\n💰 FINAL RESULTS for {asset_name}:")
            print(f"{'='*50}")
            print(f"💰 Final SMA Balance: ${balance_sma:.2f}")
            print(f"💰 Final SMA+Sentiment Balance: ${balance_sma_sent:.2f}")
            print(f"🤖 Final AI Balance: ${balance_ai:.2f}")
            print(f"🤖 Final AI+Sentiment Balance: ${balance_ai_sent:.2f}")
            
            # Calculate performance metrics
            initial_investment = 1000.0
            returns_sma = (balance_sma - initial_investment) / initial_investment * 100
            returns_sma_sent = (balance_sma_sent - initial_investment) / initial_investment * 100
            returns_ai = (balance_ai - initial_investment) / initial_investment * 100
            returns_ai_sent = (balance_ai_sent - initial_investment) / initial_investment * 100
            
            print(f"\n📊 PERFORMANCE COMPARISON:")
            print(f"📊 SMA Strategy Return: {returns_sma:+.2f}%")
            print(f"📊 SMA+Sentiment Return: {returns_sma_sent:+.2f}%")
            print(f"🤖 AI Strategy Return: {returns_ai:+.2f}%")
            print(f"🤖 AI+Sentiment Return: {returns_ai_sent:+.2f}%")
            
            # Determine best strategy
            strategies = [
                ("SMA", returns_sma),
                ("SMA+Sentiment", returns_sma_sent),
                ("AI", returns_ai),
                ("AI+Sentiment", returns_ai_sent)
            ]
            best_strategy = max(strategies, key=lambda x: x[1])
            print(f"\n🏆 Best Strategy: {best_strategy[0]} with {best_strategy[1]:+.2f}% return")
            
        except Exception as e:
            print(f"❌ Error processing {asset_name}: {e}")
            import traceback
            traceback.print_exc()
            continue

if __name__ == "__main__":
    run_comparisons()
