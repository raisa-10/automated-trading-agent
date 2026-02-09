"""
Configuration Management for Automated Trading Agent
"""
import os
from dotenv import load_dotenv
from typing import Union, Dict, Any

class Config:
    """Configuration manager for the trading application"""
    
    def __init__(self):
        # Load environment variables
        load_dotenv()
        
        # API Configuration
        self.BINANCE_API_KEY = os.getenv('BINANCE_API_KEY')
        self.BINANCE_SECRET_KEY = os.getenv('BINANCE_SECRET_KEY')
        self.BINANCE_TESTNET = self._get_bool('BINANCE_TESTNET', True)
        self.BINANCE_API_BASE_URL = os.getenv('BINANCE_API_BASE_URL', 'https://api.binance.com')
        self.BINANCE_TESTNET_URL = os.getenv('BINANCE_TESTNET_URL', 'https://testnet.binance.vision')
        self.BINANCE_WS_URL = os.getenv('BINANCE_WS_URL', 'wss://stream.binance.com:9443/ws')
        self.BINANCE_TESTNET_WS_URL = os.getenv('BINANCE_TESTNET_WS_URL', 'wss://testnet.binance.vision/ws')
        
        # Telegram Configuration
        self.TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
        self.TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')
        self.TELEGRAM_ENABLED = self._get_bool('TELEGRAM_ENABLED', True)
        
        # Trading Configuration
        self.DEFAULT_INITIAL_BALANCE = self._get_float('DEFAULT_INITIAL_BALANCE', 1000.0)
        self.DEFAULT_TRADE_AMOUNT = self._get_float('DEFAULT_TRADE_AMOUNT', 100.0)
        self.AI_CONFIDENCE_THRESHOLD = self._get_float('AI_CONFIDENCE_THRESHOLD', 0.7)
        self.DEFAULT_BUY_THRESHOLD = self._get_float('DEFAULT_BUY_THRESHOLD', 0.6)
        self.DEFAULT_SELL_THRESHOLD = self._get_float('DEFAULT_SELL_THRESHOLD', 0.6)
        self.AI_COOLDOWN_PERIOD = self._get_int('AI_COOLDOWN_PERIOD', 60)
        self.MAX_POSITION_SIZE = self._get_float('MAX_POSITION_SIZE', 0.1)
        self.MAX_DAILY_LOSS = self._get_float('MAX_DAILY_LOSS', 0.05)
        
        # Technical Indicators
        self.SMA_SHORT_WINDOW = self._get_int('SMA_SHORT_WINDOW', 10)
        self.SMA_LONG_WINDOW = self._get_int('SMA_LONG_WINDOW', 30)
        self.RSI_PERIOD = self._get_int('RSI_PERIOD', 14)
        self.RSI_OVERSOLD = self._get_int('RSI_OVERSOLD', 30)
        self.RSI_OVERBOUGHT = self._get_int('RSI_OVERBOUGHT', 70)
        
        # UI Configuration
        self.MAX_CHART_POINTS = self._get_int('MAX_CHART_POINTS', 500)
        self.DEFAULT_CHART_INTERVAL = os.getenv('DEFAULT_CHART_INTERVAL', '1h')
        self.CHART_UPDATE_INTERVAL = self._get_int('CHART_UPDATE_INTERVAL', 5)
        
        # Data Configuration
        self.DATA_DIR = os.getenv('DATA_DIR', 'data')
        self.MODELS_DIR = os.getenv('MODELS_DIR', 'models')
        self.TRADES_DIR = os.getenv('TRADES_DIR', 'trades')
        self.LOGS_DIR = os.getenv('LOGS_DIR', 'logs')
        
        # Asset Configuration
        self.ASSET_SYMBOLS = os.getenv('ASSET_SYMBOLS', 'BTCUSDT,ETHUSDT,SOLUSDT').split(',')
        self.ASSET_NAMES = os.getenv('ASSET_NAMES', 'Bitcoin (BTC),Ethereum (ETH),Solana (SOL)').split(',')
        self.ASSET_ICONS = os.getenv('ASSET_ICONS', '₿,Ξ,◎').split(',')
        self.ASSET_COLORS = os.getenv('ASSET_COLORS', '#F7931A,#627EEA,#14F195').split(',')
        
        # Currency Configuration
        self.DEFAULT_USDT_TO_INR_RATE = self._get_float('DEFAULT_USDT_TO_INR_RATE', 83.0)
        self.CURRENCY_UPDATE_INTERVAL = self._get_int('CURRENCY_UPDATE_INTERVAL', 300)
        
        # News Configuration
        self.CRYPTO_NEWS_API_KEY = os.getenv('CRYPTO_NEWS_API_KEY')
        self.CRYPTO_PANIC_API_URL = os.getenv('CRYPTO_PANIC_API_URL', 'https://cryptopanic.com/api/v1/posts')
        self.NEWS_CACHE_TTL = self._get_int('NEWS_CACHE_TTL', 300)
        
        # Sentiment Configuration
        self.SENTIMENT_ENABLED = self._get_bool('SENTIMENT_ENABLED', True)
        self.SENTIMENT_THRESHOLD = self._get_float('SENTIMENT_THRESHOLD', -0.3)
        self.AI_SENTIMENT_THRESHOLD = self._get_float('AI_SENTIMENT_THRESHOLD', -0.2)
        self.SENTIMENT_POSITIVE = self._get_float('SENTIMENT_POSITIVE', 1.0)
        self.SENTIMENT_NEUTRAL = self._get_float('SENTIMENT_NEUTRAL', 0.0)
        self.SENTIMENT_NEGATIVE = self._get_float('SENTIMENT_NEGATIVE', -1.0)
        
        # Exchange Rate Configuration
        self.EXCHANGE_RATE_API_KEY = os.getenv('EXCHANGE_RATE_API_KEY')
        self.EXCHANGE_RATE_API_URL = os.getenv('EXCHANGE_RATE_API_URL', 'https://api.exchangerate-api.com/v4/latest/USD')
        self.EXCHANGE_RATE_PREMIUM_URL = os.getenv('EXCHANGE_RATE_PREMIUM_URL', 'https://v6.exchangerate-api.com/v6')
        
        # Environment Settings
        self.ENVIRONMENT = os.getenv('ENVIRONMENT', 'development')
        self.DEBUG = self._get_bool('DEBUG', True)
        self.TESTING = self._get_bool('TESTING', False)
        
        # Streamlit Configuration
        self.STREAMLIT_SERVER_PORT = self._get_int('STREAMLIT_SERVER_PORT', 8501)
        self.STREAMLIT_THEME_PRIMARY_COLOR = os.getenv('STREAMLIT_THEME_PRIMARY_COLOR', '#667eea')
        
        # Data Configuration
        self.DATA_UPDATE_INTERVAL = self._get_int('DATA_UPDATE_INTERVAL', 5)
        self.HISTORICAL_DATA_DAYS = self._get_int('HISTORICAL_DATA_DAYS', 365)
        self.CACHE_EXPIRY_MINUTES = self._get_int('CACHE_EXPIRY_MINUTES', 5)
        
        # Model Paths
        self.MODEL_PATHS = {
            'btc': os.getenv('BTC_MODEL_FILE', 'models/btc_model.pkl'),
            'eth': os.getenv('ETH_MODEL_FILE', 'models/eth_model.pkl'),
            'sol': os.getenv('SOL_MODEL_FILE', 'models/sol_model.pkl'),
        }
        
        self.LSTM_MODEL_PATHS = {
            'btc': os.getenv('BTC_LSTM_MODEL', 'models/btc_lstm_final.h5'),
            'eth': os.getenv('ETH_LSTM_MODEL', 'models/eth_lstm_final.h5'),
            'sol': os.getenv('SOL_LSTM_MODEL', 'models/sol_lstm_final.h5'),
        }
        
        # Data File Paths
        self.DATA_FILE_PATHS = {
            'btc': os.getenv('BTC_DATA_FILE', 'data/btc_usdt_3_months.csv'),
            'eth': os.getenv('ETH_DATA_FILE', 'data/eth_usdt_2_years.csv'),
            'sol': os.getenv('SOL_DATA_FILE', 'data/sol_usdt_2_years.csv'),
        }
        
        # Logging Configuration
        self.LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
        self.LOG_FILE_PATH = os.getenv('LOG_FILE_PATH', 'logs/trading_bot.log')
        
        # Feature Engineering
        self.FEATURE_WINDOW_SIZE = self._get_int('FEATURE_WINDOW_SIZE', 50)
        
    def _get_bool(self, key: str, default: bool = False) -> bool:
        """Get boolean environment variable"""
        value = os.getenv(key, str(default))
        return value.lower() in ('true', '1', 'yes', 'on')
    
    def _get_int(self, key: str, default: int = 0) -> int:
        """Get integer environment variable"""
        try:
            return int(os.getenv(key, str(default)))
        except (ValueError, TypeError):
            return default
    
    def _get_float(self, key: str, default: float = 0.0) -> float:
        """Get float environment variable"""
        try:
            return float(os.getenv(key, str(default)))
        except (ValueError, TypeError):
            return default
    
    def validate_configuration(self) -> Dict[str, Any]:
        """Validate configuration and return status"""
        issues = []
        warnings = []
        
        # Check critical API keys
        if not self.BINANCE_API_KEY:
            issues.append("BINANCE_API_KEY is not set")
        
        if not self.BINANCE_SECRET_KEY:
            issues.append("BINANCE_SECRET_KEY is not set")
        
        # Check Telegram configuration
        if self.TELEGRAM_ENABLED:
            if not self.TELEGRAM_BOT_TOKEN:
                warnings.append("TELEGRAM_BOT_TOKEN is not set but Telegram is enabled")
            if not self.TELEGRAM_CHAT_ID:
                warnings.append("TELEGRAM_CHAT_ID is not set but Telegram is enabled")
        
        # Check trading parameters
        if self.AI_CONFIDENCE_THRESHOLD < 0.5 or self.AI_CONFIDENCE_THRESHOLD > 1.0:
            warnings.append("AI_CONFIDENCE_THRESHOLD should be between 0.5 and 1.0")
        
        if self.MAX_POSITION_SIZE > 1.0:
            warnings.append("MAX_POSITION_SIZE should not exceed 1.0 (100%)")
        
        # Check model files
        for asset, path in self.MODEL_PATHS.items():
            if not os.path.exists(path):
                warnings.append(f"Model file for {asset.upper()} not found: {path}")
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings,
            'environment': self.ENVIRONMENT,
            'debug_mode': self.DEBUG
        }
    
    def get_binance_config(self) -> Dict[str, str]:
        """Get Binance API configuration"""
        return {
            'apiKey': self.BINANCE_API_KEY,
            'secret': self.BINANCE_SECRET_KEY,
            'testnet': self.BINANCE_TESTNET,
            'enableRateLimit': True,
        }
    
    def get_telegram_config(self) -> Dict[str, Union[str, bool]]:
        """Get Telegram configuration"""
        return {
            'bot_token': self.TELEGRAM_BOT_TOKEN,
            'chat_id': self.TELEGRAM_CHAT_ID,
            'enabled': self.TELEGRAM_ENABLED and bool(self.TELEGRAM_BOT_TOKEN) and bool(self.TELEGRAM_CHAT_ID)
        }
    
    def get_trading_config(self) -> Dict[str, Union[float, int]]:
        """Get trading configuration"""
        return {
            'initial_balance': self.DEFAULT_INITIAL_BALANCE,
            'trade_amount': self.DEFAULT_TRADE_AMOUNT,
            'ai_confidence_threshold': self.AI_CONFIDENCE_THRESHOLD,
            'buy_threshold': self.DEFAULT_BUY_THRESHOLD,
            'sell_threshold': self.DEFAULT_SELL_THRESHOLD,
            'max_position_size': self.MAX_POSITION_SIZE,
            'max_daily_loss': self.MAX_DAILY_LOSS,
            'sma_short': self.SMA_SHORT_WINDOW,
            'sma_long': self.SMA_LONG_WINDOW,
            'cooldown_period': self.AI_COOLDOWN_PERIOD,
        }
    
    def get_asset_config(self) -> Dict[str, Any]:
        """Get asset configuration"""
        return {
            'symbols': self.ASSET_SYMBOLS,
            'names': self.ASSET_NAMES,
            'icons': self.ASSET_ICONS,
            'colors': self.ASSET_COLORS,
            'symbol_map': {name.strip(): symbol.lower() for name, symbol in zip(self.ASSET_NAMES, self.ASSET_SYMBOLS)},
            'icon_map': {symbol.lower(): icon.strip() for symbol, icon in zip(self.ASSET_SYMBOLS, self.ASSET_ICONS)},
            'color_map': {symbol.lower(): color.strip() for symbol, color in zip(self.ASSET_SYMBOLS, self.ASSET_COLORS)},
        }
    
    def get_api_urls(self) -> Dict[str, str]:
        """Get API URLs based on testnet setting"""
        if self.BINANCE_TESTNET:
            return {
                'rest_api': self.BINANCE_TESTNET_URL,
                'websocket': self.BINANCE_TESTNET_WS_URL,
            }
        else:
            return {
                'rest_api': self.BINANCE_API_BASE_URL,
                'websocket': self.BINANCE_WS_URL,
            }
    
    def get_data_paths(self) -> Dict[str, str]:
        """Get data file paths"""
        return {
            'data_dir': self.DATA_DIR,
            'models_dir': self.MODELS_DIR,
            'trades_dir': self.TRADES_DIR,
            'logs_dir': self.LOGS_DIR,
            'data_files': self.DATA_FILE_PATHS,
            'model_files': self.MODEL_PATHS,
            'lstm_models': self.LSTM_MODEL_PATHS,
        }
    
    def get_sentiment_config(self) -> Dict[str, Union[float, bool]]:
        """Get sentiment analysis configuration"""
        return {
            'enabled': self.SENTIMENT_ENABLED,
            'threshold': self.SENTIMENT_THRESHOLD,
            'ai_threshold': self.AI_SENTIMENT_THRESHOLD,
            'positive_value': self.SENTIMENT_POSITIVE,
            'neutral_value': self.SENTIMENT_NEUTRAL,
            'negative_value': self.SENTIMENT_NEGATIVE,
        }
    
    def is_production(self) -> bool:
        """Check if running in production environment"""
        return self.ENVIRONMENT.lower() == 'production'
    
    def is_development(self) -> bool:
        """Check if running in development environment"""
        return self.ENVIRONMENT.lower() == 'development'

# Global configuration instance
config = Config()