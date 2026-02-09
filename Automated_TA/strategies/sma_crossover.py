import pandas as pd
import numpy as np

def sma_crossover_strategy(df, short_window=10, long_window=30):
    df = df.copy()

    # Calculate SMAs
    df['SMA_Short'] = df['close'].rolling(window=short_window, min_periods=short_window).mean()
    df['SMA_Long'] = df['close'].rolling(window=long_window, min_periods=long_window).mean()

    # Generate crossover conditions
    df['SMA_Buy'] = (
        (df['SMA_Short'] > df['SMA_Long']) &
        (df['SMA_Short'].shift(1) > df['SMA_Long'].shift(1))
    )
    df['SMA_Sell'] = (
        (df['SMA_Short'] < df['SMA_Long']) &
        (df['SMA_Short'].shift(1) < df['SMA_Long'].shift(1))
    )

    # Generate buy/sell signals
    df['Signal'] = np.where(df['SMA_Buy'], 1, np.where(df['SMA_Sell'], -1, 0))

    # Maintain position until opposite signal (fixed deprecated method parameter)
    df['Position'] = df['Signal'].replace(0, np.nan).fillna(method='ffill').fillna(0)

    # Optional PnL calculations
    df['Entry_Price'] = np.where(df['Signal'] == 1, df['close'], np.nan)
    df['Exit_Price'] = np.where(df['Signal'] == -1, df['close'], np.nan)
    df['Entry_Price'] = df['Entry_Price'].ffill()
    df['Trade_PnL'] = np.where(df['Signal'] == -1, df['Exit_Price'] - df['Entry_Price'], 0)

    return df
