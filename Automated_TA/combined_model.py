import numpy as np
import pandas as pd
import os
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_squared_error
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.optimizers import Adam
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Load and preprocess data
def load_data(filename):
    data = pd.read_csv(filename)
    data['Date'] = pd.to_datetime(data['Date'])
    data.set_index('Date', inplace=True)
    return data

# Create features and target
def create_features(data, window_size=None):
    if window_size is None:
        window_size = int(os.getenv('FEATURE_WINDOW_SIZE', '60'))
    
    # Get SMA windows from environment
    sma_short = int(os.getenv('SMA_SHORT_WINDOW', '20'))
    sma_long = int(os.getenv('SMA_LONG_WINDOW', '50'))
    ema_period = int(os.getenv('SMA_SHORT_WINDOW', '20'))  # Use short window for EMA
    
    # Price features
    data['Returns'] = data['Close'].pct_change()
    data[f'SMA_{sma_short}'] = data['Close'].rolling(window=sma_short).mean()
    data[f'SMA_{sma_long}'] = data['Close'].rolling(window=sma_long).mean()
    data[f'EMA_{ema_period}'] = data['Close'].ewm(span=ema_period, adjust=False).mean()
    
    # Volatility features
    data['Volatility'] = data['Returns'].rolling(window=window_size).std()
    
    # Momentum features
    data['Momentum_5'] = data['Close'] / data['Close'].shift(5) - 1
    data['Momentum_10'] = data['Close'] / data['Close'].shift(10) - 1
    
    # Drop NA values
    data.dropna(inplace=True)
    
    return data

# Prepare data for LSTM
def prepare_lstm_data(data, target_col='Close', n_steps=None):
    if n_steps is None:
        n_steps = int(os.getenv('FEATURE_WINDOW_SIZE', '60'))
    
    scaler = MinMaxScaler(feature_range=(0, 1))
    scaled_data = scaler.fit_transform(data[[target_col]])
    
    X, y = [], []
    for i in range(n_steps, len(scaled_data)):
        X.append(scaled_data[i-n_steps:i, 0])
        y.append(scaled_data[i, 0])
    
    X, y = np.array(X), np.array(y)
    X = np.reshape(X, (X.shape[0], X.shape[1], 1))
    
    return X, y, scaler

# Build LSTM model
def build_lstm_model(input_shape):
    model = Sequential()
    model.add(LSTM(units=50, return_sequences=True, input_shape=input_shape))
    model.add(Dropout(0.2))
    model.add(LSTM(units=50, return_sequences=True))
    model.add(Dropout(0.2))
    model.add(LSTM(units=50))
    model.add(Dropout(0.2))
    model.add(Dense(units=1))
    
    model.compile(optimizer=Adam(learning_rate=0.001), loss='mean_squared_error')
    return model

# Train and evaluate models
def train_models(data):
    # Split data
    train_size = int(len(data) * 0.8)
    train_data = data.iloc[:train_size]
    test_data = data.iloc[train_size:]
    
    # Prepare LSTM data
    X_train_lstm, y_train_lstm, scaler = prepare_lstm_data(train_data)
    X_test_lstm, y_test_lstm, _ = prepare_lstm_data(test_data)
    
    # Train LSTM
    lstm_model = build_lstm_model((X_train_lstm.shape[1], 1))
    lstm_model.fit(X_train_lstm, y_train_lstm, epochs=50, batch_size=32)
    
    # Get LSTM predictions
    train_pred_lstm = lstm_model.predict(X_train_lstm)
    test_pred_lstm = lstm_model.predict(X_test_lstm)
    
    # Inverse transform predictions
    train_pred_lstm = scaler.inverse_transform(train_pred_lstm)
    test_pred_lstm = scaler.inverse_transform(test_pred_lstm)
    
    # Prepare RFR data
    features = ['SMA_20', 'SMA_50', 'EMA_20', 'Volatility', 'Momentum_5', 'Momentum_10']
    X_train_rfr = train_data[features]
    y_train_rfr = train_data['Close']
    X_test_rfr = test_data[features]
    y_test_rfr = test_data['Close']
    
    # Add LSTM predictions as feature
    X_train_rfr['LSTM_Pred'] = train_pred_lstm[:-1]  # Align shapes
    X_test_rfr['LSTM_Pred'] = test_pred_lstm[:-1]
    
    # Train RFR
    rfr_model = RandomForestRegressor(n_estimators=100, random_state=42)
    rfr_model.fit(X_train_rfr, y_train_rfr)
    
    # Get combined predictions
    train_pred_rfr = rfr_model.predict(X_train_rfr)
    test_pred_rfr = rfr_model.predict(X_test_rfr)
    
    return lstm_model, rfr_model, scaler, features

# Trading strategy
def trading_strategy(data, lstm_model, rfr_model, scaler, features, initial_capital=10000):
    # Prepare data
    X_lstm, _, _ = prepare_lstm_data(data)
    lstm_pred = lstm_model.predict(X_lstm)
    lstm_pred = scaler.inverse_transform(lstm_pred)
    
    # Prepare RFR input
    X_rfr = data[features].copy()
    X_rfr['LSTM_Pred'] = lstm_pred[:-1]  # Align shapes
    
    # Get predictions
    predictions = rfr_model.predict(X_rfr)
    
    # Implement simple strategy
    positions = []
    capital = initial_capital
    shares = 0
    returns = []
    
    for i in range(1, len(predictions)):
        if predictions[i] > data['Close'].iloc[i-1]:  # Predicted price increase
            if shares == 0:  # Buy
                shares = capital / data['Close'].iloc[i]
                capital = 0
        else:  # Predicted price decrease
            if shares > 0:  # Sell
                capital = shares * data['Close'].iloc[i]
                shares = 0
        
        # Calculate current portfolio value
        if shares > 0:
            portfolio_value = shares * data['Close'].iloc[i]
        else:
            portfolio_value = capital
        
        returns.append(portfolio_value / initial_capital - 1)
        positions.append(1 if shares > 0 else 0)
    
    return returns, positions

# Main execution
if __name__ == "__main__":
    # Load and prepare data
    data = load_data('your_stock_data.csv')
    data = create_features(data)
    
    # Train models
    lstm_model, rfr_model, scaler, features = train_models(data)
    
    # Run trading strategy
    returns, positions = trading_strategy(data, lstm_model, rfr_model, scaler, features)
    
    # Evaluate performance
    cumulative_returns = (np.array(returns) + 1).cumprod()
    print(f"Final portfolio value: {cumulative_returns[-1] * 10000:.2f}")