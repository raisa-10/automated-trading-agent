# train_model.py

import pandas as pd
import os
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib

# Ensure this folder exists
os.makedirs("models", exist_ok=True)

asset_files = {
    "btc": "data/btc_usdt_hourly.csv",
    "eth": "data/eth_usdt_hourly.csv",
    "sol": "data/sol_usdt_hourly.csv"
}

def generate_features(df, short_window=10, long_window=30):
    df = df.copy()

    # Basic price changes
    df["returns"] = df["close"].pct_change()

    # SMAs
    df["sma_short"] = df["close"].rolling(window=short_window).mean()
    df["sma_long"] = df["close"].rolling(window=long_window).mean()
    df["position"] = np.where(df["sma_short"] > df["sma_long"], 1, 0)

    # Forward return to label the trade
    df["future_return"] = df["close"].shift(-5) / df["close"] - 1

    # Label: 1 = Buy, -1 = Sell, 0 = Hold
    df["label"] = df["future_return"].apply(lambda r: 1 if r > 0.005 else (-1 if r < -0.005 else 0))

    df.dropna(inplace=True)
    return df

def train_and_save_model(asset_name, filepath):
    print(f"📊 Training model for {asset_name.upper()}")

    df = pd.read_csv(filepath, parse_dates=["timestamp"])
    df = generate_features(df)

    features = ["close", "returns", "sma_short", "sma_long", "position"]  # removed close_inr
    target = "label"

    X = df[features]
    y = df[target]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    print(classification_report(y_test, y_pred, digits=4))

    model_path = f"models/{asset_name}_model.pkl"
    joblib.dump(model, model_path)
    print(f"✅ Model saved to {model_path}\n")

if __name__ == "__main__":
    for name, path in asset_files.items():
        train_and_save_model(name, path)
