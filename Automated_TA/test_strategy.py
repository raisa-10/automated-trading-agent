# test_strategy.py
from utils.loader import load_data
from strategies.sma_crossover import sma_crossover_strategy

df = load_data('data/btc_usdt.csv')
df = sma_crossover_strategy(df)

# Print buy/sell signals
print(df[df['Position'] == 1][['timestamp', 'close', 'Position']].head())  # Buy
print(df[df['Position'] == -1][['timestamp', 'close', 'Position']].head())  # Sell
