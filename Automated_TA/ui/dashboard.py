import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import threading
import time
import json
import websocket
import requests
from datetime import datetime
import joblib
import numpy as np
import os
from dotenv import load_dotenv
from utils.loader import load_data
from strategies.sma_crossover import sma_crossover_strategy
from streamlit_autorefresh import st_autorefresh
from io import StringIO
from utils.news_fetcher import fetch_crypto_news, get_sentiment_score
from utils.telegram_notifier import send_telegram_message
import os
import json
import sys
from backtest.backtester import (
    run_backtest_sma, 
    run_backtest_sma_sentiment, 
    run_backtest_ai, 
    run_backtest_ai_sentiment,
    generate_features,
    add_ai_signals
)

# Load environment variables
load_dotenv()

# Environment Configuration
BINANCE_API_KEY = os.getenv('BINANCE_API_KEY')
BINANCE_SECRET_KEY = os.getenv('BINANCE_SECRET_KEY')
BINANCE_TESTNET = os.getenv('BINANCE_TESTNET', 'true').lower() == 'true'

TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')
TELEGRAM_ENABLED = os.getenv('TELEGRAM_ENABLED', 'true').lower() == 'true'

DEFAULT_INITIAL_BALANCE = float(os.getenv('DEFAULT_INITIAL_BALANCE', '1000.0'))
DEFAULT_TRADE_AMOUNT = float(os.getenv('DEFAULT_TRADE_AMOUNT', '100.0'))
AI_CONFIDENCE_THRESHOLD = float(os.getenv('AI_CONFIDENCE_THRESHOLD', '0.7'))

EXCHANGE_RATE_API_KEY = os.getenv('EXCHANGE_RATE_API_KEY')
NEWS_API_KEY = os.getenv('NEWS_API_KEY')

ENVIRONMENT = os.getenv('ENVIRONMENT', 'development')
DEBUG = os.getenv('DEBUG', 'true').lower() == 'true'

# Trading Configuration
SMA_SHORT_WINDOW = int(os.getenv('SMA_SHORT_WINDOW', '10'))
SMA_LONG_WINDOW = int(os.getenv('SMA_LONG_WINDOW', '30'))
MAX_POSITION_SIZE = float(os.getenv('MAX_POSITION_SIZE', '0.1'))
MAX_DAILY_LOSS = float(os.getenv('MAX_DAILY_LOSS', '0.05'))

# ========== PAGE CONFIG ==========
st.set_page_config(
    page_title="CryptoTraderPro | Trading Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ========== CUSTOM CSS ==========
def apply_custom_css():
    st.markdown("""
    <style>
        /* Main page styling with modern dark gradient background */
    .main {
        background: linear-gradient(135deg, #0f1419 0%, #1a2332 25%, #2d3748 50%, #1a202c 75%, #0f1419 100%);
        color: #ffffff;
        min-height: 100vh;
    }
    
    .stApp {
        background: linear-gradient(135deg, #0f1419 0%, #1a2332 25%, #2d3748 50%, #1a202c 75%, #0f1419 100%);
    }

    /* Make st.info text dark */
    div[data-testid="stNotification"] div.stAlert {
        color: #212529 !important;
    }
    
    /* Optional: Make the info icon dark too */
    div[data-testid="stNotification"] div.stAlert svg {
        fill: #212529 !important;
    }

    /* Header styling with emerald-teal gradient text and glow effects */
    h1, h2, h3, h4, h5, h6 {
        background: linear-gradient(45deg, #10b981, #06d6a0, #0891b2, #059669);
        background-size: 300% 300%;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-weight: 700 !important;
        letter-spacing: -0.01em;
        animation: gradientShift 3s ease infinite;
        text-shadow: 0 0 30px rgba(16, 185, 129, 0.4);
    }
    
    @keyframes gradientShift {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }

    /* Card styling with dark glass morphism and hover effects */
    .css-12w0qpk {
        background: rgba(16, 185, 129, 0.08);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border-radius: 20px;
        padding: 1.5rem;
        box-shadow: 0 8px 32px rgba(16, 185, 129, 0.15);
        margin-bottom: 1.5rem;
        border: 1px solid rgba(16, 185, 129, 0.2);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
    }
    
    .css-12w0qpk:hover {
        transform: translateY(-5px) scale(1.02);
        box-shadow: 0 20px 40px rgba(16, 185, 129, 0.25);
        border: 1px solid rgba(16, 185, 129, 0.4);
    }
    
    .css-12w0qpk::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(16, 185, 129, 0.1), transparent);
        transition: left 0.5s;
    }
    
    .css-12w0qpk:hover::before {
        left: 100%;
    }

    /* Button styling with emerald-teal gradients and animations */
    .stButton>button {
        background: linear-gradient(45deg, #059669, #0891b2);
        color: white;
        border-radius: 25px;
        border: none;
        padding: 0.75rem 2rem;
        font-weight: 600;
        font-size: 1rem;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
        box-shadow: 0 8px 25px rgba(5, 150, 105, 0.4);
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    .stButton>button::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.2), transparent);
        transition: left 0.5s;
    }

    .stButton>button:hover {
        background: linear-gradient(45deg, #10b981, #06d6a0);
        box-shadow: 0 15px 35px rgba(16, 185, 129, 0.5);
        transform: translateY(-3px) scale(1.05);
    }
    
    .stButton>button:hover::before {
        left: 100%;
    }
    
    .stButton>button:active {
        transform: translateY(-1px) scale(1.02);
    }

    /* Buy button with vibrant emerald gradient and glow */
    .buy-button button {
        background: linear-gradient(45deg, #10b981, #059669) !important;
        box-shadow: 0 8px 25px rgba(16, 185, 129, 0.5) !important;
    }

    .buy-button button:hover {
        background: linear-gradient(45deg, #34d399, #10b981) !important;
        box-shadow: 0 15px 35px rgba(52, 211, 153, 0.7) !important;
        transform: translateY(-3px) scale(1.05) !important;
    }

    /* Sell button with deep red gradient and glow */
    .sell-button button {
        background: linear-gradient(45deg, #dc2626, #991b1b) !important;
        box-shadow: 0 8px 25px rgba(220, 38, 38, 0.5) !important;
    }

    .sell-button button:hover {
        background: linear-gradient(45deg, #ef4444, #dc2626) !important;
        box-shadow: 0 15px 35px rgba(239, 68, 68, 0.7) !important;
        transform: translateY(-3px) scale(1.05) !important;
    }

    /* Metrics styling with dark glass morphism and hover effects */
    .metric-card {
        background: rgba(16, 185, 129, 0.12);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border-radius: 20px;
        padding: 2rem;
        box-shadow: 0 8px 32px rgba(16, 185, 129, 0.2);
        text-align: center;
        border: 2px solid transparent;
        background-image: linear-gradient(rgba(16, 185, 129, 0.12), rgba(16, 185, 129, 0.12)), 
                          linear-gradient(45deg, #10b981, #06d6a0, #0891b2, #059669);
        background-origin: border-box;
        background-clip: content-box, border-box;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
    }
    
    .metric-card:hover {
        transform: translateY(-8px) rotateX(5deg);
        box-shadow: 0 20px 40px rgba(16, 185, 129, 0.3);
    }
    
    .metric-card::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(16, 185, 129, 0.2), transparent);
        transition: left 0.6s;
    }
    
    .metric-card:hover::before {
        left: 100%;
    }

    .metric-value {
        font-size: 2.2rem;
        font-weight: 800;
        color: #ffffff;
        margin-bottom: 0.5rem;
        text-shadow: 0 2px 10px rgba(0, 0, 0, 0.3);
    }

    .metric-label {
        font-size: 1rem;
        color: rgba(255, 255, 255, 0.8);
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 1px;
    }

    .positive-value {
        color: #10b981 !important;
    }

    .negative-value {
        color: #ef4444 !important;
    }

    /* Dataframe styling with dark theme */
    .dataframe-container {
        border-radius: 8px;
        overflow: hidden;
        border: 1px solid rgba(16, 185, 129, 0.3);
        background: rgba(16, 185, 129, 0.05);
    }

    .stDataFrame table {
        background-color: rgba(26, 35, 50, 0.8);
        color: #ffffff;
    }

    .stDataFrame th {
        background-color: rgba(16, 185, 129, 0.2) !important;
        color: #ffffff !important;
        font-weight: 600 !important;
        border-bottom: 1px solid rgba(16, 185, 129, 0.4) !important;
    }

    .stDataFrame td {
        border-bottom: 1px solid rgba(16, 185, 129, 0.2) !important;
        color: rgba(255, 255, 255, 0.9) !important;
        background-color: rgba(26, 35, 50, 0.4) !important;
    }
    
    .stDataFrame tr:hover td {
        background-color: rgba(16, 185, 129, 0.15) !important;
    }

    /* Tab styling with dark glass morphism and hover effects */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: rgba(16, 185, 129, 0.1);
        backdrop-filter: blur(20px);
        padding: 8px;
        border-radius: 25px;
        border: 1px solid rgba(16, 185, 129, 0.2);
    }

    .stTabs [data-baseweb="tab"] {
        background: rgba(16, 185, 129, 0.08);
        border-radius: 20px;
        padding: 12px 24px;
        border: none;
        color: rgba(255, 255, 255, 0.8);
        font-weight: 600;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        background: rgba(16, 185, 129, 0.15);
        color: rgba(255, 255, 255, 0.95);
        transform: translateY(-2px);
    }

    .stTabs [aria-selected="true"] {
        background: linear-gradient(45deg, #059669, #0891b2) !important;
        color: white !important;
        box-shadow: 0 8px 25px rgba(5, 150, 105, 0.4);
        transform: translateY(-2px);
    }

    /* Custom badge styling */
    .badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 30px;
        font-weight: 500;
        font-size: 0.8rem;
        margin-right: 0.5rem;
    }

    .badge-green {
        background-color: rgba(34, 197, 94, 0.2);
        color: #4ade80;
        border: 1px solid rgba(34, 197, 94, 0.4);
    }

    .badge-red {
        background-color: rgba(239, 68, 68, 0.2);
        color: #f87171;
        border: 1px solid rgba(239, 68, 68, 0.4);
    }

    .badge-blue {
        background-color: rgba(71, 85, 105, 0.3);
        color: #94a3b8;
        border: 1px solid rgba(71, 85, 105, 0.5);
    }

    .badge-yellow {
        background-color: rgba(245, 158, 11, 0.2);
        color: #fbbf24;
        border: 1px solid rgba(245, 158, 11, 0.4);
    }

    .badge-purple {
        background-color: rgba(71, 85, 105, 0.2);
        color: #cbd5e1;
        border: 1px solid rgba(71, 85, 105, 0.4);
    }

    /* Custom news card with elegant dark theme */
    .news-card {
        background: rgba(15, 23, 42, 0.95);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border-radius: 20px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
        border-left: 4px solid transparent;
        background-image: linear-gradient(rgba(15, 23, 42, 0.95), rgba(15, 23, 42, 0.95)), 
                          linear-gradient(45deg, #1e293b, #334155);
        background-origin: border-box;
        background-clip: content-box, border-box;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
        border: 1px solid rgba(71, 85, 105, 0.4);
        position: relative;
        overflow: hidden;
    }
    
    .news-card::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(71, 85, 105, 0.2), transparent);
        transition: left 0.5s;
    }

    .news-card:hover {
        transform: translateY(-8px) scale(1.02);
        box-shadow: 0 20px 40px rgba(0, 0, 0, 0.4);
        border: 1px solid rgba(16, 185, 129, 0.6);
        background-image: linear-gradient(rgba(15, 23, 42, 0.95), rgba(15, 23, 42, 0.95)), 
                          linear-gradient(45deg, #1e293b, #10b981);
    }
    
    .news-card:hover::before {
        left: 100%;
    }

    .news-source {
        font-size: 0.8rem;
        color: rgba(255, 255, 255, 0.8);
        font-weight: 500;
    }

    .news-title {
        font-weight: 600;
        margin: 0.5rem 0;
        color: #ffffff;
    }

    .news-summary {
        font-size: 0.9rem;
        color: rgba(255, 255, 255, 0.9);
        line-height: 1.5;
    }

    /* Live indicator */
    .live-indicator {
        display: inline-flex;
        align-items: center;
        font-weight: 600;
        color: #34d399;
    }

    .live-dot {
        height: 8px;
        width: 8px;
        background-color: #10b981;
        border-radius: 50%;
        display: inline-block;
        margin-right: 6px;
        animation: pulse 1.5s infinite;
    }

    @keyframes pulse {
        0% {
            transform: scale(0.95);
            box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7);
        }
        
        70% {
            transform: scale(1);
            box-shadow: 0 0 0 6px rgba(16, 185, 129, 0);
        }
        
        100% {
            transform: scale(0.95);
            box-shadow: 0 0 0 0 rgba(16, 185, 129, 0);
        }
    }

    /* Tooltip styling */
    .tooltip {
        position: relative;
        display: inline-block;
        border-bottom: 1px dotted rgba(255, 255, 255, 0.6);
        cursor: help;
    }

    .tooltip .tooltiptext {
        visibility: hidden;
        width: 200px;
        background-color: rgba(26, 35, 50, 0.95);
        color: #ffffff;
        text-align: left;
        border-radius: 6px;
        padding: 12px;
        position: absolute;
        z-index: 1;
        bottom: 125%;
        left: 50%;
        margin-left: -100px;
        opacity: 0;
        transition: opacity 0.3s;
        font-size: 0.8rem;
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.3);
        border: 1px solid rgba(16, 185, 129, 0.4);
    }

    .tooltip:hover .tooltiptext {
        visibility: visible;
        opacity: 1;
    }

    /* Price change indicators */
    .price-change-up {
        color: #34d399;
        display: flex;
        align-items: center;
        font-weight: 600;
    }

    .price-change-down {
        color: #f87171;
        display: flex;
        align-items: center;
        font-weight: 600;
    }

    .arrow-up {
        width: 0; 
        height: 0; 
        border-left: 5px solid transparent;
        border-right: 5px solid transparent;
        border-bottom: 5px solid #10b981;
        margin-right: 4px;
    }

    .arrow-down {
        width: 0; 
        height: 0; 
        border-left: 5px solid transparent;
        border-right: 5px solid transparent;
        border-top: 5px solid #ef4444;
        margin-right: 4px;
    }

    /* Custom select box styling with dark theme */
    .stSelectbox div[data-baseweb="select"] {
        background-color: rgba(26, 35, 50, 0.8);
        border-radius: 6px;
        border: 1px solid rgba(16, 185, 129, 0.3);
        color: #ffffff;
    }

    .stSelectbox div[data-baseweb="popover"] {
        background-color: rgba(26, 35, 50, 0.95);
        border: 1px solid rgba(16, 185, 129, 0.4);
        border-radius: 6px;
    }

    .stSelectbox [role="listbox"] {
        background-color: rgba(26, 35, 50, 0.95);
    }

    .stSelectbox [role="option"] {
        color: #ffffff;
        background-color: rgba(26, 35, 50, 0.95);
    }

    .stSelectbox [role="option"]:hover {
        background-color: rgba(16, 185, 129, 0.2);
    }

    /* Custom slider styling with dark theme */
    .stSlider div[data-baseweb="slider"] {
        background-color: rgba(26, 35, 50, 0.8);
        border-radius: 10px;
        padding: 1rem;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }

    .stSlider [data-baseweb="slider"] [data-testid="stThumbValue"] {
        background-color: #10b981;
        border-color: #10b981;
        color: #ffffff;
    }

    .stSlider [data-baseweb="slider"] [data-testid="stTrackActive"] {
        background-color: #10b981;
    }

    /* Custom checkbox styling with dark theme */
    .stCheckbox div[data-baseweb="checkbox"] {
        background-color: rgba(26, 35, 50, 0.8);
        border-color: rgba(16, 185, 129, 0.5);
        border-radius: 4px;
    }

    .stCheckbox [data-baseweb="checkbox"] [data-baseweb="checkbox__checkmark"] {
        background-color: #10b981;
    }
    
    .stCheckbox label {
        color: rgba(255, 255, 255, 0.9) !important;
    }

    /* Custom radio button styling with dark theme */
    .stRadio div[role="radiogroup"] {
        background-color: rgba(16, 185, 129, 0.1);
        border-radius: 6px;
        padding: 10px;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }

    .stRadio [role="radio"] {
        color: rgba(255, 255, 255, 0.9);
    }

    .stRadio [role="radio"][aria-checked="true"] {
        color: #10b981;
        font-weight: 600;
    }

    /* Enhanced sidebar styling with dark glass morphism */
    /* Main sidebar container */
    .css-1d391kg, [data-testid="stSidebar"] {
        background: rgba(16, 185, 129, 0.08);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border-right: 1px solid rgba(16, 185, 129, 0.2);
        box-shadow: 4px 0 20px rgba(16, 185, 129, 0.1);
    }

    /* Sidebar text color */
    [data-testid="stSidebar"] .css-hxt7ib, 
    [data-testid="stSidebar"] .css-pkbazv, 
    [data-testid="stSidebar"] .css-10trblm, 
    [data-testid="stSidebar"] div,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] p {
        color: rgba(255, 255, 255, 0.9) !important;
    }
    
    /* Sidebar input labels */
    [data-testid="stSidebar"] .stSelectbox label,
    [data-testid="stSidebar"] .stSlider label,
    [data-testid="stSidebar"] .stNumberInput label {
        color: #ffffff !important;
        font-weight: 500;
    }

    /* Sidebar header styling */
    [data-testid="stSidebar"] h1, 
    [data-testid="stSidebar"] h2, 
    [data-testid="stSidebar"] h3, 
    [data-testid="stSidebar"] h4, 
    [data-testid="stSidebar"] h5, 
    [data-testid="stSidebar"] h6 {
        color: #10b981 !important;
        font-weight: 600 !important;
        letter-spacing: -0.01em;
        margin-top: 1rem;
        margin-bottom: 0.75rem;
    }

    /* Sidebar section dividers */
    [data-testid="stSidebar"] hr {
        border-color: rgba(0, 0, 0, 0.1);
        margin: 1.5rem 0;
    }

    /* Sidebar form elements (better contrast) */
    [data-testid="stSidebar"] .stTextInput input,
    [data-testid="stSidebar"] .stTextArea textarea,
    [data-testid="stSidebar"] .stNumberInput input {
        background-color: rgba(26, 35, 50, 0.9);
        border-color: rgba(16, 185, 129, 0.4);
        color: #ffffff;
    }
    
    [data-testid="stSidebar"] .stTextInput input::placeholder,
    [data-testid="stSidebar"] .stTextArea textarea::placeholder,
    [data-testid="stSidebar"] .stNumberInput input::placeholder {
        color: rgba(255, 255, 255, 0.6);
    }

    /* Improve sidebar select boxes */
    [data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] {
        background-color: rgba(26, 35, 50, 0.9);
        border-color: rgba(16, 185, 129, 0.4);
        color: #ffffff;
    }

    [data-testid="stSidebar"] .stSelectbox label {
        color: #ffffff !important;
        font-weight: 500;
    }

    /* Make sidebar dropdown text white */
    [data-testid="stSidebar"] .stSelectbox [role="option"] {
        color: #ffffff !important;
        background-color: rgba(26, 35, 50, 0.9) !important;
        font-weight: 500;
    }

    [data-testid="stSidebar"] .stSelectbox [role="option"]:hover {
        background-color: rgba(16, 185, 129, 0.2) !important;
    }

    [data-testid="stSidebar"] .stSelectbox [data-baseweb="popover"] div {
        color: #ffffff !important;
        background-color: rgba(26, 35, 50, 0.95) !important;
    }

    [data-testid="stSidebar"] .stSelectbox [data-baseweb="select"] [data-testid="stMarkdownContainer"] p {
        color: #ffffff !important;
    }

    /* Sidebar sliders */
    [data-testid="stSidebar"] .stSlider [data-testid="stThumbValue"] {
        background-color: #10b981;
        color: white;
    }

    [data-testid="stSidebar"] .stSlider [data-testid="stTrackActive"] {
        background-color: #10b981;
    }

    /* Sidebar checkboxes improve visibility */  
    [data-testid="stSidebar"] .stCheckbox [data-baseweb="checkbox"] {
        border-color: rgba(0, 0, 0, 0.25);
    }

    /* Add subtle hover highlights for sidebar elements */
    [data-testid="stSidebar"] .stButton>button:hover,
    [data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"]:hover,
    [data-testid="stSidebar"] .stCheckbox:hover {
        transform: translateY(-1px);
        transition: all 0.2s ease;
    }

    /* Sidebar expander arrow */
    [data-testid="stSidebar"] [data-testid="baseButton-headerNoPadding"] {
        background-color: #ffffff !important;
        border-radius: 50%;
        color: #495057 !important;
    }

    /* Input fields styling with dark theme */
    .stTextInput input, 
    .stTextArea textarea, 
    .stNumberInput input {
        background-color: rgba(26, 35, 50, 0.8);
        border: 1px solid rgba(16, 185, 129, 0.3);
        border-radius: 6px;
        color: #ffffff;
    }
    
    .stTextInput input::placeholder,
    .stTextArea textarea::placeholder,
    .stNumberInput input::placeholder {
        color: rgba(255, 255, 255, 0.5);
    }

    .stTextInput input:focus, 
    .stTextArea textarea:focus, 
    .stNumberInput input:focus {
        border-color: #10b981;
        box-shadow: 0 0 0 1px rgba(16, 185, 129, 0.5);
    }

    /* Progress bar styling with light text */
    .stProgress > div > div {
        background-color: #10b981;
    }
    
    .stProgress [data-testid="stProgressBar"] {
        color: #ffffff !important;
    }

    /* Alert/info box styling with dark theme */
    .stAlert {
        background-color: rgba(26, 35, 50, 0.9);
        border-left-color: #10b981;
        border-radius: 8px;
        color: #ffffff;
    }

    .stAlert [data-testid="stAlert"] {
        background-color: transparent;
        color: #ffffff;
    }

    /* Success message styling - light text */
    .stSuccess, .stSuccess > div {
        color: #ffffff !important;
        background-color: rgba(16, 185, 129, 0.2) !important;
        border-color: #10b981 !important;
    }

    /* Warning message styling - light text */
    .stWarning, .stWarning > div {
        color: #ffffff !important;
        background-color: rgba(245, 158, 11, 0.2) !important;
        border-color: #f59e0b !important;
    }
    
    /* Error message styling - light text */
    .stError, .stError > div {
        color: #ffffff !important;
        background-color: rgba(239, 68, 68, 0.2) !important;
        border-color: #ef4444 !important;
    }

    /* File uploader styling */
    .stFileUploader {
        background: rgba(16, 185, 129, 0.08);
        backdrop-filter: blur(20px);
        border: 2px dashed rgba(16, 185, 129, 0.3);
        border-radius: 20px;
        transition: all 0.3s ease;
    }
    
    .stFileUploader:hover {
        border-color: rgba(16, 185, 129, 0.6);
        background: rgba(16, 185, 129, 0.15);
    }
    
    /* Custom scrollbar styling */
    ::-webkit-scrollbar {
        width: 12px;
    }
    
    ::-webkit-scrollbar-track {
        background: rgba(16, 185, 129, 0.1);
        border-radius: 10px;
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(45deg, #059669, #0891b2);
        border-radius: 10px;
        transition: all 0.3s ease;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(45deg, #10b981, #06d6a0);
    }
    
    /* Global text overrides for dark theme */
    .stMarkdown p, 
    .stMarkdown span,
    .stText,
    [data-testid="stText"],
    .stCaption {
        color: rgba(255, 255, 255, 0.9) !important;
    }
    
    /* Fix metric labels and values */
    [data-testid="metric-container"] {
        color: #ffffff;
    }
    
    [data-testid="metric-container"] [data-testid="stMetricLabel"] {
        color: rgba(255, 255, 255, 0.8) !important;
    }
    
    [data-testid="metric-container"] [data-testid="stMetricValue"] {
        color: #ffffff !important;
    }
    
    /* Fix expander text */
    .stExpander [data-testid="stExpander"] summary {
        color: #ffffff !important;
        font-weight: 600;
    }
    
    /* Add floating animation for important elements */
    @keyframes float {
        0% { transform: translateY(0px); }
        50% { transform: translateY(-10px); }
        100% { transform: translateY(0px); }
    }
    
    .metric-card:nth-child(odd) {
        animation: float 3s ease-in-out infinite;
    }
    
    .metric-card:nth-child(even) {
        animation: float 3s ease-in-out infinite reverse;
    }
    
    /* Additional text visibility fixes */
    .stNumberInput label,
    .stTextInput label,
    .stTextArea label,
    .stSelectbox label,
    .stSlider label {
        color: rgba(255, 255, 255, 0.9) !important;
        font-weight: 500;
    }
    
    /* Enhance input field styling */
    .stSelectbox > div > div {
        background: rgba(16, 185, 129, 0.08) !important;
        backdrop-filter: blur(20px) !important;
        border: 1px solid rgba(16, 185, 129, 0.2) !important;
        border-radius: 15px !important;
        color: white !important;
    }
    
    .stSlider > div {
        background: rgba(16, 185, 129, 0.08) !important;
        backdrop-filter: blur(20px) !important;
        border-radius: 15px !important;
        padding: 1rem !important;
    }
    
    /* Add glow effect to active elements */
    .stButton>button:focus,
    .stSelectbox:focus-within,
    .stSlider:focus-within {
        box-shadow: 0 0 20px rgba(16, 185, 129, 0.5) !important;
    }
    
    </style>
    """, unsafe_allow_html=True)

               



# ========== GLOBAL VARIABLES ==========
MAX_POINTS = int(os.getenv('MAX_CHART_POINTS', '500'))
USDT_TO_INR = float(os.getenv('DEFAULT_USDT_TO_INR_RATE', '83.0'))
CHART_UPDATE_INTERVAL = int(os.getenv('CHART_UPDATE_INTERVAL', '5'))

# Load asset configuration from environment
asset_symbols = os.getenv('ASSET_SYMBOLS', 'BTCUSDT,ETHUSDT,SOLUSDT').split(',')
asset_names = os.getenv('ASSET_NAMES', 'Bitcoin (BTC),Ethereum (ETH),Solana (SOL)').split(',')
asset_icons_list = os.getenv('ASSET_ICONS', '₿,Ξ,◎').split(',')
asset_colors_list = os.getenv('ASSET_COLORS', '#F7931A,#627EEA,#14F195').split(',')

# Create mappings
asset_symbol_map = {name.strip(): symbol.lower() for name, symbol in zip(asset_names, asset_symbols)}
asset_icons = {symbol.lower(): icon.strip() for symbol, icon in zip(asset_symbols, asset_icons_list)}
asset_colors = {symbol.lower(): color.strip() for symbol, color in zip(asset_symbols, asset_colors_list)}

BACKTEST_DATA = {
    "btcusdt": {
        "file": os.getenv('BTC_DATA_FILE', 'data/btc_usdt_3_months.csv'), 
        "model": os.getenv('BTC_MODEL_FILE', 'models/btc_model.pkl')
    },
    "ethusdt": {
        "file": os.getenv('ETH_DATA_FILE', 'data/eth_usdt_2_years.csv'), 
        "model": os.getenv('ETH_MODEL_FILE', 'models/eth_model.pkl')
    },
    "solusdt": {
        "file": os.getenv('SOL_DATA_FILE', 'data/sol_usdt_2_years.csv'), 
        "model": os.getenv('SOL_MODEL_FILE', 'models/sol_model.pkl')
    }
}

# ========== UTILITY FUNCTIONS ==========
def fetch_usdt_inr():
    try:
        if EXCHANGE_RATE_API_KEY:
            # Use premium API with key
            res = requests.get(
                f"https://v6.exchangerate-api.com/v6/{EXCHANGE_RATE_API_KEY}/latest/USD"
            )
        else:
            # Use free API
            res = requests.get("https://api.exchangerate-api.com/v4/latest/USD")
        
        return res.json().get("rates", {}).get("INR", 83.0)
    except:
        return 83.0

def load_trades_from_file(symbol, source):
    trades_dir = os.getenv('TRADES_DIR', 'trades')
    path = f"{trades_dir}/{symbol}_{source.lower()}.json"
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return []

def save_trades_to_file(symbol, trade_log, source):
    trades_dir = os.getenv('TRADES_DIR', 'trades')
    path = f"{trades_dir}/{symbol}_{source.lower()}.json"
    os.makedirs(trades_dir, exist_ok=True)
    with open(path, "w") as f:
        json.dump(trade_log, f, indent=2)

def save_ai_state(symbol):
    """Save AI trading state (position, entry price, total P&L) to file"""
    try:
        trades_dir = os.getenv('TRADES_DIR', 'trades')
        state_path = f"{trades_dir}/{symbol}_ai_state.json"
        os.makedirs(trades_dir, exist_ok=True)
        
        # Safely get last trade time
        last_trade_time = st.session_state.get(f"{symbol}_last_ai_trade_time")
        last_trade_time_str = None
        if last_trade_time:
            try:
                last_trade_time_str = last_trade_time.isoformat()
            except AttributeError:
                last_trade_time_str = None
        
        state = {
            "is_holding": st.session_state.get(f"{symbol}_ai_is_holding", False),
            "entry_price": st.session_state.get(f"{symbol}_ai_entry_price", 0.0),
            "total_pnl": st.session_state.get(f"{symbol}_ai_total_pnl", 0.0),
            "last_signal": st.session_state.get(f"{symbol}_last_ai_signal", 0),
            "last_trade_time": last_trade_time_str
        }
        
        with open(state_path, "w") as f:
            json.dump(state, f, indent=2)
    except Exception as e:
        print(f"Error saving AI state for {symbol}: {e}")

def load_ai_state(symbol):
    """Load AI trading state from file"""
    trades_dir = os.getenv('TRADES_DIR', 'trades')
    state_path = f"{trades_dir}/{symbol}_ai_state.json"
    
    if os.path.exists(state_path):
        try:
            with open(state_path, "r") as f:
                state = json.load(f)
            
            # Load state into session state
            st.session_state[f"{symbol}_ai_is_holding"] = state.get("is_holding", False)
            st.session_state[f"{symbol}_ai_entry_price"] = state.get("entry_price", 0.0)
            st.session_state[f"{symbol}_ai_total_pnl"] = state.get("total_pnl", 0.0)
            st.session_state[f"{symbol}_last_ai_signal"] = state.get("last_signal", 0)
            
            # Handle datetime parsing
            last_trade_time_str = state.get("last_trade_time")
            if last_trade_time_str:
                st.session_state[f"{symbol}_last_ai_trade_time"] = datetime.fromisoformat(last_trade_time_str)
            else:
                st.session_state[f"{symbol}_last_ai_trade_time"] = None
                
        except Exception as e:
            print(f"Error loading AI state for {symbol}: {e}")
            # Initialize with defaults if loading fails
            st.session_state[f"{symbol}_ai_is_holding"] = False
            st.session_state[f"{symbol}_ai_entry_price"] = 0.0
            st.session_state[f"{symbol}_ai_total_pnl"] = 0.0
            st.session_state[f"{symbol}_last_ai_signal"] = 0
            st.session_state[f"{symbol}_last_ai_trade_time"] = None
    else:
        # Initialize with defaults if file doesn't exist
        st.session_state[f"{symbol}_ai_is_holding"] = False
        st.session_state[f"{symbol}_ai_entry_price"] = 0.0
        st.session_state[f"{symbol}_ai_total_pnl"] = 0.0
        st.session_state[f"{symbol}_last_ai_signal"] = 0
        st.session_state[f"{symbol}_last_ai_trade_time"] = None

def load_model_for_asset(symbol):
    name = symbol.split("usdt")[0]
    models_dir = os.getenv('MODELS_DIR', 'models')
    model_path = f"{models_dir}/{name}_model.pkl"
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

@st.cache_data(ttl=int(os.getenv('NEWS_CACHE_TTL', '300')))
def get_cached_news(limit=5):
    return fetch_crypto_news(limit=limit)

def format_number(num, prefix="", suffix=""):
    if num is None:
        return ""
    elif isinstance(num, float):
        return f"{prefix}{num:,.2f}{suffix}"
    else:
        return f"{prefix}{num:,}{suffix}"
        
def create_metric_card(label, value, delta=None, delta_color="normal", help_text=None):
    delta_html = ""
    if delta is not None:
        # Handle complex delta strings like "Realized: $0.00 | Unrealized: $0.00"
        if "|" in delta or "Realized:" in delta:
            # For complex deltas, just show the text without color coding
            delta_html = f'<div class="neutral-value">{delta}</div>'
        else:
            try:
                # Extract numeric value from delta
                delta_clean = delta.replace("%", "").replace("$", "").replace("+", "").replace(",", "")
                delta_num = float(delta_clean)
                
                if delta_color == "normal":
                    color_class = "positive-value" if delta_num > 0 else "negative-value"
                elif delta_color == "inverse":
                    color_class = "negative-value" if delta_num > 0 else "positive-value"
                else:
                    color_class = "neutral-value"
                    
                arrow = '<div class="arrow-up"></div>' if delta_num > 0 else '<div class="arrow-down"></div>'
                delta_html = f'<div class="{color_class}">{arrow} {delta}</div>'
            except (ValueError, AttributeError):
                # If parsing fails, show as neutral
                delta_html = f'<div class="neutral-value">{delta}</div>'
    
    tooltip = f'<div class="tooltip"><span>ⓘ</span><span class="tooltiptext">{help_text}</span></div>' if help_text else ""
    
    html = f"""
    <div class="metric-card">
        <div class="metric-label">{label} {tooltip}</div>
        <div class="metric-value">{value}</div>
        {delta_html}
    </div>
    """
    return st.markdown(html, unsafe_allow_html=True)

def display_live_tag():
    return st.markdown("""
        <div class="live-indicator">
            <span class="live-dot"></span> LIVE
        </div>
    """, unsafe_allow_html=True)

def render_news_card(news_item):
    sentiment = news_item.get('sentiment', 'Neutral')
    sentiment_score = news_item.get('sentiment_score', 0)
    
    if sentiment_score > 0.3:
        badge_class = "badge-green"
        sentiment_text = "Bullish"
    elif sentiment_score > 0:
        badge_class = "badge-blue"
        sentiment_text = "Slightly Bullish"
    elif sentiment_score > -0.3:
        badge_class = "badge-yellow"
        sentiment_text = "Slightly Bearish"
    else:
        badge_class = "badge-red"
        sentiment_text = "Bearish"
    
    html = f"""
    <div class="news-card">
        <div class="news-source">
            <span class="badge {badge_class}">{sentiment_text}</span>
            {news_item.get('published', '')}
        </div>
        <div class="news-title">{news_item.get('title', '')}</div>
        <div class="news-summary">Sentiment Score: {sentiment_score:.2f}</div>
        <a href="{news_item.get('url', '')}" target="_blank">Read more →</a>
    </div>
    """
    return st.markdown(html, unsafe_allow_html=True)

# ========== DATA FUNCTIONS ==========
def fetch_live_data(symbol, start_date, end_date):
    """Fetch live data from Binance API for backtesting"""
    try:
        base_url = os.getenv('BINANCE_API_BASE_URL', 'https://api.binance.com')
        if BINANCE_TESTNET:
            base_url = os.getenv('BINANCE_TESTNET_URL', 'https://testnet.binance.vision')
        
        url = f"{base_url}/api/v3/klines"
        start_time = int(start_date.timestamp() * 1000)
        end_time = int(end_date.timestamp() * 1000)
        params = {
            "symbol": symbol.upper(),
            "interval": os.getenv('DEFAULT_CHART_INTERVAL', '1h'),
            "startTime": start_time,
            "endTime": end_time,
            "limit": 1000
        }
        
        response = requests.get(url, params=params)
        data = response.json()
        
        df = pd.DataFrame(data, columns=[
            'timestamp', 'open', 'high', 'low', 'close', 'volume',
            'close_time', 'quote_asset_volume', 'number_of_trades',
            'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'
        ])
        
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df['close'] = df['close'].astype(float)
        
        return df[['timestamp', 'close']]
    except Exception as e:
        print(f"Error fetching live data: {e}")
        return pd.DataFrame(columns=['timestamp', 'close'])

def simulate_trade(symbol, action, price, amount, confidence=None, source="AI"):
    """Simulate a trade execution"""
    try:
        trade_data = {
            "symbol": symbol,
            "action": action,
            "price": price,
            "amount": amount,
            "timestamp": datetime.now().isoformat(),
            "confidence": confidence,
            "source": source
        }
        
        # In a real implementation, this would execute the trade
        print(f"Simulated {action} trade: {symbol} at ${price:.2f}")
        return {"status": "success", "data": trade_data}
    except Exception as e:
        print(f"Error simulating trade: {e}")
        return {"status": "error", "message": str(e)}

def fetch_historical_prices(symbol="btcusdt", interval=None, limit=1000):
    if interval is None:
        interval = os.getenv('DEFAULT_CHART_INTERVAL', '1h')
    
    base_url = os.getenv('BINANCE_API_BASE_URL', 'https://api.binance.com')
    if BINANCE_TESTNET:
        base_url = os.getenv('BINANCE_TESTNET_URL', 'https://testnet.binance.vision')
    
    url = f"{base_url}/api/v3/klines"
    end_time = int(datetime.now().timestamp() * 1000)
    start_time = end_time - limit * 60 * 60 * 1000
    params = {"symbol": symbol.upper(), "interval": interval, "limit": limit, "startTime": start_time}
    try:
        response = requests.get(url, params=params)
        data = response.json()

        timestamps = [datetime.fromtimestamp(item[0] / 1000) for item in data]
        prices = [float(item[4]) for item in data]
        prices_inr = [round(p * USDT_TO_INR, 2) for p in prices]

        df = pd.DataFrame({"timestamp": timestamps, "close": prices, "close_inr": prices_inr})
        
        if len(df) > 24:
            price_now = df.iloc[-1]['close']
            price_24h_ago = df.iloc[-25]['close']
            pct_change = ((price_now - price_24h_ago) / price_24h_ago) * 100
            st.session_state[f"{symbol}_price_change_24h"] = pct_change
        
        return df
    except Exception as e:
        st.error(f"Error fetching historical prices: {e}")
        return pd.DataFrame(columns=["timestamp", "close", "close_inr"])

def on_message_generator(symbol):
    def on_message(ws, message):
        try:
            data = json.loads(message)
            price = float(data['p'])
            timestamp = pd.to_datetime(data['T'], unit='ms')
            price_inr = round(price * USDT_TO_INR, 2)
            new_row = pd.DataFrame({"timestamp": [timestamp], "close": [price], "close_inr": [price_inr]})
            
            df = st.session_state.get(f"{symbol}_price_data", pd.DataFrame(columns=["timestamp", "close", "close_inr"]))
            df = pd.concat([df, new_row]).tail(MAX_POINTS)
            st.session_state[f"{symbol}_price_data"] = df
        except Exception as e:
            print(f"Error processing message for {symbol}: {e}")
    return on_message

def start_websocket(symbol='btcusdt'):
    ws_base_url = os.getenv('BINANCE_WS_URL', 'wss://stream.binance.com:9443/ws')
    if BINANCE_TESTNET:
        ws_base_url = os.getenv('BINANCE_TESTNET_WS_URL', 'wss://testnet.binance.vision/ws')
    
    url = f"{ws_base_url}/{symbol}@trade"
    
    if st.session_state.get(f"{symbol}_ws"):
        st.session_state[f"{symbol}_ws"].close()
    
    ws = websocket.WebSocketApp(
        url,
        on_message=on_message_generator(symbol),
        on_error=lambda ws, error: print(f"WebSocket error for {symbol}: {error}"),
        on_close=lambda ws, close_status_code, close_msg: print(f"WebSocket for {symbol} closed: {close_status_code}")
    )
    st.session_state[f"{symbol}_ws"] = ws

    def run_ws():
        reconnect_count = 0
        max_reconnects = 5
        
        while reconnect_count < max_reconnects:
            try:
                print(f"Starting WebSocket for {symbol} (attempt {reconnect_count + 1})")
                ws.run_forever(
                    ping_interval=60,  # Send ping every 60 seconds
                    ping_timeout=10,   # Timeout after 10 seconds
                    reconnect=3        # Retry 3 times on disconnect
                )
                print(f"WebSocket for {symbol} stopped normally")
                break
            except Exception as e:
                reconnect_count += 1
                print(f"Error in WebSocket thread for {symbol}: {e}")
                if reconnect_count < max_reconnects:
                    print(f"Reconnecting in 5 seconds... (attempt {reconnect_count + 1}/{max_reconnects})")
                    time.sleep(5)
                else:
                    print(f"Max reconnection attempts reached for {symbol}")
                    break

    thread = threading.Thread(target=run_ws, daemon=True)
    thread.start()
    st.session_state[f"{symbol}_ws_thread"] = thread
    st.session_state[f"{symbol}_is_live"] = True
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

enable_telegram = TELEGRAM_ENABLED and TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID

def execute_manual_trade(symbol, action, df, source="Manual"):
    """Execute a manual trade simulation when button is clicked"""
    try:
        # Initialize session state if needed
        if f"{symbol}_trade_log" not in st.session_state:
            st.session_state[f"{symbol}_trade_log"] = []
        if f"{symbol}_is_holding" not in st.session_state:
            st.session_state[f"{symbol}_is_holding"] = False
        if f"{symbol}_entry_price" not in st.session_state:
            st.session_state[f"{symbol}_entry_price"] = 0.0
        if f"{symbol}_total_pnl" not in st.session_state:
            st.session_state[f"{symbol}_total_pnl"] = 0.0
            
        # Get current state
        is_holding = st.session_state[f"{symbol}_is_holding"]
        entry_price = st.session_state[f"{symbol}_entry_price"]
        trade_log = st.session_state[f"{symbol}_trade_log"]
        total_pnl = st.session_state[f"{symbol}_total_pnl"]
        
        # Get current price and timestamp
        if df.empty:
            st.error("No data available for trade simulation")
            return False
            
        current_price = df.iloc[-1]['close']
        timestamp = df.iloc[-1].get('timestamp', datetime.now())
        
        # Get recent news for sentiment
        try:
            recent_news = get_cached_news(limit=3)
            sentiment_score = get_sentiment_score(recent_news)
        except:
            sentiment_score = 0.0
        
        # Execute trade based on action
        if action.upper() == "BUY":
            if is_holding:
                st.warning(f"Already holding {symbol.upper()}! Current entry price: ${entry_price:.2f}")
                return False
                
            # Execute buy trade
            st.session_state[f"{symbol}_is_holding"] = True
            st.session_state[f"{symbol}_entry_price"] = current_price
            
            new_trade = {
                "Action": f"Buy ({source})",
                "Price": current_price,
                "Timestamp": str(timestamp),
                "Sentiment": round(sentiment_score, 6),
                "Mode": "Manual Simulation"
            }
            st.session_state[f"{symbol}_trade_log"].append(new_trade)
            
            # Save to file
            save_trades_to_file(symbol, st.session_state[f"{symbol}_trade_log"], "manual")
            
            # Send notification if enabled and properly configured
            if enable_telegram and TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
                try:
                    send_telegram_message(
                        f"🚀 *MANUAL BUY*\n"
                        f"Asset: `{symbol.upper()}`\n"
                        f"Price: `${current_price:.2f}`\n"
                        f"Sentiment: `{sentiment_score:.3f}`\n"
                        f"Mode: `Manual Simulation`"
                    )
                except Exception as e:
                    print(f"Telegram notification failed: {e}")
                    # Don't show error to user, just log it
                    
            st.success(f"✅ Manual BUY executed for {symbol.upper()} at ${current_price:.2f}")
            return True
            
        elif action.upper() == "SELL":
            if not is_holding:
                st.warning(f"Not currently holding {symbol.upper()}! No position to sell.")
                return False
                
            # Calculate P&L
            pnl = current_price - entry_price
            pnl_percentage = (pnl / entry_price) * 100
            
            # Update total P&L
            st.session_state[f"{symbol}_total_pnl"] = total_pnl + pnl
            st.session_state[f"{symbol}_is_holding"] = False
            st.session_state[f"{symbol}_entry_price"] = 0.0
            
            new_trade = {
                "Action": f"Sell ({source})",
                "Price": current_price,
                "Timestamp": str(timestamp),
                "PnL": round(pnl, 2),
                "Sentiment": round(sentiment_score, 6),
                "Mode": "Manual Simulation"
            }
            st.session_state[f"{symbol}_trade_log"].append(new_trade)
            
            # Save to file
            save_trades_to_file(symbol, st.session_state[f"{symbol}_trade_log"], "manual")
            
            # Send notification if enabled and properly configured
            if enable_telegram and TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
                try:
                    send_telegram_message(
                        f"🔻 *MANUAL SELL*\n"
                        f"Asset: `{symbol.upper()}`\n"
                        f"Price: `${current_price:.2f}`\n"
                        f"Entry: `${entry_price:.2f}`\n"
                        f"P&L: `${pnl:.2f}` (`{pnl_percentage:+.2f}%`)\n"
                        f"Mode: `Manual Simulation`"
                    )
                except Exception as e:
                    print(f"Telegram notification failed: {e}")
                    # Don't show error to user, just log it
                    
            # Show success message with P&L info and debug
            print(f"DEBUG: Trade executed - Entry: ${entry_price:.2f}, Exit: ${current_price:.2f}, P&L: ${pnl:.2f}")
            print(f"DEBUG: Total P&L before: ${total_pnl:.2f}, after: ${st.session_state[f'{symbol}_total_pnl']:.2f}")
            
            if pnl > 0:
                st.success(f"✅ Manual SELL executed for {symbol.upper()} at ${current_price:.2f}\n💰 Profit: ${pnl:.2f} (+{pnl_percentage:.2f}%)")
            else:
                st.error(f"✅ Manual SELL executed for {symbol.upper()} at ${current_price:.2f}\n📉 Loss: ${pnl:.2f} ({pnl_percentage:.2f}%)")
            return True
            
        else:
            st.error(f"Invalid action: {action}. Use 'BUY' or 'SELL'.")
            return False
            
    except Exception as e:
        st.error(f"Trade execution failed: {str(e)}")
        print(f"Manual trade error: {e}")
        return False

# ========== TRADING FUNCTIONS ==========
def simulate_trades(df, symbol, source="AI", ai_signal=None, buy_thresh=None, sell_thresh=None, probs=None,web3_connected=False):
    if df.empty or df.shape[0] < 2:
        return

    # Use environment variables for thresholds if not provided
    if buy_thresh is None:
        buy_thresh = float(os.getenv('DEFAULT_BUY_THRESHOLD', '0.6'))
    if sell_thresh is None:
        sell_thresh = float(os.getenv('DEFAULT_SELL_THRESHOLD', '0.6'))

    position_signal = df.iloc[-1].get('Position', 0)
    last_signal = st.session_state.get(f"{symbol}_last_signal", 0)
    
    if position_signal != 0 and position_signal != last_signal:
        recent_news = fetch_crypto_news(limit=5)
        sentiment_score = get_sentiment_score(recent_news)
        
        # Use environment variables for sentiment thresholds
        sentiment_threshold = float(os.getenv('AI_SENTIMENT_THRESHOLD', '-0.2')) if source == "AI" else float(os.getenv('SENTIMENT_THRESHOLD', '-0.3'))

        if sentiment_score < sentiment_threshold:
            return

        # Initialize session state variables if they don't exist
        if f"{symbol}_is_holding" not in st.session_state:
            st.session_state[f"{symbol}_is_holding"] = False
        if f"{symbol}_entry_price" not in st.session_state:
            st.session_state[f"{symbol}_entry_price"] = 0.0
        if f"{symbol}_trade_log" not in st.session_state:
            st.session_state[f"{symbol}_trade_log"] = []
        if f"{symbol}_total_pnl" not in st.session_state:
            st.session_state[f"{symbol}_total_pnl"] = 0.0

        is_holding = st.session_state[f"{symbol}_is_holding"]
        entry_price = st.session_state[f"{symbol}_entry_price"]
        trade_log = st.session_state[f"{symbol}_trade_log"]
        total_pnl = st.session_state[f"{symbol}_total_pnl"]

        price = df.iloc[-1]['close']
        timestamp = df.iloc[-1]['timestamp']

        if source == "SMA":
            if position_signal == 1 and not is_holding:
                st.session_state[f"{symbol}_is_holding"] = True
                st.session_state[f"{symbol}_entry_price"] = price
                new_trade = {
                    "Action": "Buy (SMA)", 
                    "Price": price, 
                    "Timestamp": str(timestamp), 
                    "Sentiment": sentiment_score,
                    "Mode": "Web3" if web3_connected else "Simulation"
                }
                st.session_state[f"{symbol}_trade_log"] = trade_log + [new_trade]
                save_trades_to_file(symbol, st.session_state[f"{symbol}_trade_log"], source)
                if enable_telegram:
                    send_telegram_message(f"🚀 *BUY Alert ({source})*\nAsset: `{symbol.upper()}`\nPrice: `{price}`\nMode: `{'Web3' if web3_connected else 'Simulation'}`")
                st.success(f"Simulated BUY order executed! Mode: {'Web3' if web3_connected else 'Simulation'}")

            elif position_signal == -1 and is_holding:
                pnl = price - entry_price
                st.session_state[f"{symbol}_total_pnl"] = total_pnl + pnl
                st.session_state[f"{symbol}_is_holding"] = False
                st.session_state[f"{symbol}_entry_price"] = 0.0
                new_trade = {
                    "Action": "Sell (SMA)", 
                    "Price": price, 
                    "Timestamp": str(timestamp), 
                    "PnL": round(pnl, 2), 
                    "Sentiment": sentiment_score,
                    "Mode": "Web3" if web3_connected else "Simulation"
                }
                st.session_state[f"{symbol}_trade_log"] = trade_log + [new_trade]
                save_trades_to_file(symbol, st.session_state[f"{symbol}_trade_log"], source)
                if enable_telegram:
                    send_telegram_message(f"🔻 *SELL Alert ({source})*\nAsset: `{symbol.upper()}`\nPrice: `{price}`\nPnL: `{pnl:.2f}`\nMode: `{'Web3' if web3_connected else 'Simulation'}`")
                st.success(f"Simulated SELL order executed! Mode: {'Web3' if web3_connected else 'Simulation'}")

        if source == "AI" and probs is not None:
            try:
                model = load_model_for_asset(symbol)
                if model:
                    prob_buy = probs[list(model.classes_).index(1)]
                    prob_sell = probs[list(model.classes_).index(-1)]

                    if ai_signal == 1 and prob_buy >= buy_thresh and not is_holding:
                        st.session_state[f"{symbol}_is_holding"] = True
                        st.session_state[f"{symbol}_entry_price"] = price
                        new_trade = {
                            "Action": "Buy (AI)", 
                            "Price": price, 
                            "Timestamp": str(timestamp), 
                            "Confidence": f"{prob_buy:.2f}",
                            "Sentiment": sentiment_score,
                            "Mode": "Web3" if web3_connected else "Simulation"
                        }
                        # Add to AI-specific trade log
                        st.session_state[f"{symbol}_ai_trade_log"] = st.session_state[f"{symbol}_ai_trade_log"] + [new_trade]
                        save_trades_to_file(symbol, st.session_state[f"{symbol}_ai_trade_log"], "AI")
                        if enable_telegram:
                            send_telegram_message(f"🚀 *BUY Alert ({source})*\nAsset: `{symbol.upper()}`\nPrice: `{price}`\nConfidence: `{prob_buy:.2f}`\nMode: `{'Web3' if web3_connected else 'Simulation'}`")
                        st.success(f"AI BUY order executed! Mode: {'Web3' if web3_connected else 'Simulation'}")

                    elif ai_signal == -1 and prob_sell >= sell_thresh and is_holding:
                        pnl = price - entry_price
                        st.session_state[f"{symbol}_total_pnl"] = total_pnl + pnl
                        st.session_state[f"{symbol}_is_holding"] = False
                        st.session_state[f"{symbol}_entry_price"] = 0.0
                        new_trade = {
                            "Action": "Sell (AI)", 
                            "Price": price,
                            "Timestamp": str(timestamp), 
                            "PnL": round(pnl, 2),
                            "Confidence": f"{prob_sell:.2f}",
                            "Sentiment": sentiment_score,
                            "Mode": "Web3" if web3_connected else "Simulation"
                        }
                        # Add to AI-specific trade log
                        st.session_state[f"{symbol}_ai_trade_log"] = st.session_state[f"{symbol}_ai_trade_log"] + [new_trade]
                        save_trades_to_file(symbol, st.session_state[f"{symbol}_ai_trade_log"], "AI")
                        if enable_telegram:
                            send_telegram_message(f"🔻 *SELL Alert ({source})*\nAsset: `{symbol.upper()}`\nPrice: `{price}`\nPnL: `{pnl:.2f}`\nConfidence: `{prob_sell:.2f}`\nMode: `{'Web3' if web3_connected else 'Simulation'}`")
                        st.success(f"AI SELL order executed! Mode: {'Web3' if web3_connected else 'Simulation'}")
            except Exception as e:
                print(f"Error processing AI signal: {e}")


# ========== BACKTESTING FUNCTIONS ==========
def load_backtest_data(symbol, use_live_data=False, days_back=30):
    """Load backtest data from file or fetch live data"""
    try:
        if use_live_data:
            # Fetch live data
            end_date = datetime.now()
            start_date = end_date - datetime.timedelta(days=days_back)
            df = fetch_live_data(symbol.upper(), start_date, end_date)
            if df.empty:
                st.warning(f"Could not fetch live data for {symbol}")
                return pd.DataFrame(columns=["timestamp", "close"])
            return df
        else:
            # Load historical data
            file_path = BACKTEST_DATA[symbol]["file"]
            return pd.read_csv(file_path, parse_dates=["timestamp"])
    except Exception as e:
        st.error(f"Error loading backtest data: {e}")
        return pd.DataFrame(columns=["timestamp", "close"])

def run_strategy_backtest(symbol, strategies=None, use_live_data=False, days_back=30):
    """Run backtest for specified strategies with time period adjustment"""
    if not strategies:
        strategies = ["sma"]
    
    results = {}
    metrics = {}
    
    try:
        # Load data (either historical or live)
        df = load_backtest_data(symbol, use_live_data, days_back)
        if df.empty:
            st.error(f"No backtest data available for {symbol}")
            return None, None
            
        # Load model
        model_path = BACKTEST_DATA[symbol]["model"]
        model = joblib.load(model_path) if os.path.exists(model_path) else None
        
        initial_balance = 1000.0
        
        # Run selected strategies
        if "sma" in strategies:
            sma_result = run_backtest_sma(df, initial_balance=initial_balance)
            results["SMA"] = {
                "data": sma_result.df,
                "balance": sma_result.final_balance,
                "equity": "sma_equity",
                "trades": "sma_trades"
            }
            metrics["SMA"] = sma_result.metrics
            
        if "sma_sentiment" in strategies:
            sma_sent_result = run_backtest_sma_sentiment(df, initial_balance=initial_balance)
            results["SMA+Sentiment"] = {
                "data": sma_sent_result.df,
                "balance": sma_sent_result.final_balance,
                "equity": "sma_sentiment_equity",
                "trades": "sma_sentiment_trades"
            }
            metrics["SMA+Sentiment"] = sma_sent_result.metrics
            
        if "ai" in strategies and model:
            ai_result = run_backtest_ai(df, model, initial_balance=initial_balance)
            results["AI"] = {
                "data": ai_result.df,
                "balance": ai_result.final_balance,
                "equity": "ai_equity",
                "trades": "ai_trades"
            }
            metrics["AI"] = ai_result.metrics
            
        if "ai_sentiment" in strategies and model:
            ai_sent_result = run_backtest_ai_sentiment(df, model, initial_balance=initial_balance)
            results["AI+Sentiment"] = {
                "data": ai_sent_result.df,
                "balance": ai_sent_result.final_balance,
                "equity": "ai_sentiment_equity",
                "trades": "ai_sentiment_trades"
            }
            metrics["AI+Sentiment"] = ai_sent_result.metrics
            
        # Create merged dataframe for plotting
        df_merged = df[["timestamp"]].copy()
        for strategy, result in results.items():
            equity_col = result["equity"]
            if equity_col in result["data"].columns:
                df_merged = pd.merge(
                    df_merged,
                    result["data"][["timestamp", equity_col]],
                    on="timestamp",
                    how="left"
                )
        
        return results, metrics, df_merged
        
    except Exception as e:
        st.error(f"Error running backtest: {e}")
        import traceback
        traceback.print_exc()
        return None, None, None

# ========== SESSION STATE INITIALIZATION ==========
def init_session_state():
    trades_dir = os.getenv('TRADES_DIR', 'trades')
    os.makedirs(trades_dir, exist_ok=True)
    USDT_TO_INR = fetch_usdt_inr()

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
            f"{key}_price_change_24h": 0.0,
            f"{key}_ai_trade_log": []  # New: Separate log for AI trades
        }.items():
            if state_key not in st.session_state:
                st.session_state[state_key] = default

        # Initialize trade logs
        trade_log_key = f"{key}_trade_log"
        ai_trade_log_key = f"{key}_ai_trade_log"
        
        if trade_log_key not in st.session_state:
            sma_trades = load_trades_from_file(key, "SMA")
            st.session_state[trade_log_key] = sma_trades
            
        if ai_trade_log_key not in st.session_state:
            ai_trades = load_trades_from_file(key, "AI")
            st.session_state[ai_trade_log_key] = ai_trades

# ========== MAIN DASHBOARD ==========
def run_dashboard():
    apply_custom_css()
    init_session_state()
    
    # Update exchange rate
    USDT_TO_INR = fetch_usdt_inr()
    
    # Main header
    st.title("🚀 Automated Trading Agent")
    st.markdown("""
    <div style="margin-bottom: 30px;">
        <p style="color: #a1a1a1; font-size: 16px;">
        Advanced trading strategies with live data, AI predictions, sentiment analysis, and Web3 execution.
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Main tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📈 Live Trading", "🤖 AI Strategy", "📰 Market News", "🔬 Backtesting"])
    
    # Sidebar controls
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        asset = st.selectbox(
            "Select Asset", 
            list(asset_symbol_map.keys()),
            help="Choose the cryptocurrency to analyze"
        )
        
        symbol = asset_symbol_map[asset]
        asset_color = asset_colors[symbol]
        
        # Data source selection
        data_source = st.radio(
            "Data Source",
            options=["Live Data (Binance)", "Historical Data"],
            horizontal=True
        )
        
        # SMA parameters
        st.subheader("SMA Parameters")
        col1, col2 = st.columns(2)
        with col1:
            short_window = st.slider(
                "Short SMA Window", 
                5, 30, 10,
                help="Days/periods for the shorter moving average"
            )
        with col2:
            long_window = st.slider(
                "Long SMA Window", 
                20, 100, 30,
                help="Days/periods for the longer moving average"
            )
        
        # AI parameters
        st.subheader("AI Parameters")
        ai_confidence = st.slider(
            "Minimum Confidence Threshold",
            0.5, 1.0, 0.7, 0.05,
            help="Minimum probability required to execute a trade"
        )
        
        # Telegram notifications
        st.subheader("Notifications")
        enable_telegram = st.checkbox("Enable Telegram Alerts", value=False, help="⚠️ Configure valid TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env file first. Currently disabled due to invalid chat ID.")
        
        # Web3 connection
        st.subheader("Web3 Connection")
        web3_connected = st.checkbox("Enable Web3 Execution (Advanced)", value=False,
                           help="Only enable if you want real blockchain transactions")
        
        st.markdown("---")
        st.markdown("""
        <div style="font-size: 14px; color: #a1a1a1;">
        <b>Note:</b> Web3 execution requires wallet connection.<br>
        Test on a testnet before using real funds.
        </div>
        """, unsafe_allow_html=True)
    
    # ========== LIVE TRADING TAB ==========
    with tab1:
        st.header(f"{asset} Trading Dashboard")
        
        # Data loading
        with st.spinner(f"Loading {data_source} for {asset}..."):
            if "Live" in data_source:
                if not st.session_state.get(f"{symbol}_is_live", False):
                    start_websocket(symbol)
                    df = fetch_historical_prices(symbol)
                    st.session_state[f"{symbol}_price_data"] = df
                else:
                    df = st.session_state.get(f"{symbol}_price_data", pd.DataFrame())

                if df.empty:
                    df = fetch_historical_prices(symbol)
            else:
                df = load_data(f"data/{symbol}_usdt.csv")
                stop_websocket(symbol)
        
        if df.empty:
            st.error("Failed to load data. Please try again.")
            return

        # Apply strategy
        df = sma_crossover_strategy(df, short_window, long_window)
        
        # Display live indicator
        if st.session_state.get(f"{symbol}_is_live", False):
            display_live_tag()
        
        # Price metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            latest_price = df.iloc[-1]['close'] if not df.empty else 0
            price_change = st.session_state.get(f"{symbol}_price_change_24h", 0)
            change_display = f"{price_change:.2f}%"
            create_metric_card(
                "Current Price (USDT)",
                f"${latest_price:,.2f}",
                delta=change_display,
                delta_color="normal" if price_change >= 0 else "normal"
            )
        
        with col2:
            # Check if 'close_inr' exists in the dataframe before accessing it
            if 'close_inr' in df.columns:
                latest_price_inr = df.iloc[-1]['close_inr'] if not df.empty else 0
                create_metric_card(
                    "Current Price (INR)",
                    f"₹{latest_price_inr:,.2f}"
                )
            else:
                st.warning("INR data not available.")
        
        with col3:
            # Calculate total P&L from trade history instead of just session state
            trade_log = st.session_state.get(f"{symbol}_trade_log", [])
            total_pnl = 0.0
            
            # Calculate P&L from completed trades (sells)
            for trade in trade_log:
                if "PnL" in trade and trade["PnL"] is not None:
                    try:
                        total_pnl += float(trade["PnL"])
                    except (ValueError, TypeError):
                        continue
            
            # Update session state with calculated total
            st.session_state[f"{symbol}_total_pnl"] = total_pnl
            
            # Add unrealized P&L if currently holding
            is_holding = st.session_state.get(f"{symbol}_is_holding", False)
            unrealized_pnl = 0.0
            if is_holding and not df.empty:
                entry_price = st.session_state.get(f"{symbol}_entry_price", 0)
                current_price = df.iloc[-1]['close']
                unrealized_pnl = current_price - entry_price if entry_price > 0 else 0
            
            # Display total P&L with color coding
            total_display_pnl = total_pnl + unrealized_pnl
            pnl_color = "normal" if total_display_pnl >= 0 else "inverse"
            pnl_symbol = "+" if total_display_pnl > 0 else ""
            
            create_metric_card(
                "Total PnL (USDT)",
                f"{pnl_symbol}${total_display_pnl:,.2f}",
                delta=f"Realized: ${total_pnl:.2f} | Unrealized: ${unrealized_pnl:.2f}" if is_holding else None,
                delta_color=pnl_color
            )
        
        # Main chart
        fig = go.Figure()
        
        # Price line
        fig.add_trace(go.Scatter(
            x=df['timestamp'], 
            y=df['close'], 
            mode='lines', 
            name='Price',
            line=dict(color=asset_color, width=2)
        ))
        
        # SMAs
        fig.add_trace(go.Scatter(
            x=df['timestamp'], 
            y=df['SMA_Short'], 
            mode='lines', 
            name=f'SMA {short_window}',
            line=dict(color='#f39c12', width=1.5)
        ))
        
        fig.add_trace(go.Scatter(
            x=df['timestamp'], 
            y=df['SMA_Long'], 
            mode='lines', 
            name=f'SMA {long_window}',
            line=dict(color='#9b59b6', width=1.5)
        ))
        
        # Signals
        buy_signals = df[df['Position'] == 1]
        fig.add_trace(go.Scatter(
            x=buy_signals['timestamp'], 
            y=buy_signals['close'],
            mode='markers', 
            name='Buy Signal', 
            marker=dict(
                symbol='triangle-up', 
                size=12, 
                color='#00c853',
                line=dict(width=1, color='DarkSlateGrey')
            )
        ))

        sell_signals = df[df['Position'] == -1]
        fig.add_trace(go.Scatter(
            x=sell_signals['timestamp'], 
            y=sell_signals['close'],
            mode='markers', 
            name='Sell Signal', 
            marker=dict(
                symbol='triangle-down', 
                size=12, 
                color='#ff3d00',
                line=dict(width=1, color='DarkSlateGrey')
            )
        ))
        
        # Layout configuration
        fig.update_layout(
            title=f"{asset} - SMA Crossover Strategy ({short_window}/{long_window})",
            xaxis_title="Time",
            yaxis_title="Price (USDT)",
            height=600,
            hovermode="x unified",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            ),
            plot_bgcolor='rgba(42, 46, 53, 0.9)',
            paper_bgcolor='rgba(42, 46, 53, 0)',
            margin=dict(l=20, r=20, t=60, b=20),
            font=dict(color='#f0f0f0')
        )
        
        st.plotly_chart(fig, width='stretch')
        
        # Trade execution
        st.subheader("Trade Execution")
        
        latest_signal = df.iloc[-1]['Position'] if not df.empty else 0
        
        # Display trade execution UI based on signal
        if latest_signal == 1:  # Buy signal
            col1, col2 = st.columns([1, 3])
            with col1:
                st.markdown('<div class="buy-button">', unsafe_allow_html=True)
                if st.button("Simulate Buy Trade", key=f"buy_{symbol}"):
                    execute_manual_trade(symbol, "BUY", df, "SMA")
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)
            with col2:
                st.warning("🟢 Latest signal: BUY - Simulated trade would execute")
        
        elif latest_signal == -1:  # Sell signal
            col1, col2 = st.columns([1, 3])
            with col1:
                st.markdown('<div class="sell-button">', unsafe_allow_html=True)
                if st.button("Simulate Sell Trade", key=f"sell_{symbol}"):
                    execute_manual_trade(symbol, "SELL", df, "SMA")
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)
            with col2:
                st.warning("🔴 Latest signal: SELL - Simulated trade would execute")

        # Emergency/Override Trade Buttons (always available)
        st.markdown("---")
        st.subheader("🚨 Manual Override Controls")
        st.write("Execute trades manually regardless of signals")
        
        col1, col2, col3 = st.columns([1, 1, 2])
        
        with col1:
            st.markdown('<div class="buy-button">', unsafe_allow_html=True)
            if st.button("🚀 Force Buy", key=f"force_buy_{symbol}", help="Execute buy trade immediately"):
                execute_manual_trade(symbol, "BUY", df, "Override")
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col2:
            st.markdown('<div class="sell-button">', unsafe_allow_html=True)
            if st.button("🔻 Force Sell", key=f"force_sell_{symbol}", help="Execute sell trade immediately"):
                execute_manual_trade(symbol, "SELL", df, "Override")
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col3:
            # Show account summary with detailed trade info
            trade_log = st.session_state.get(f"{symbol}_trade_log", [])
            total_pnl = st.session_state.get(f"{symbol}_total_pnl", 0.0)
            is_holding = st.session_state.get(f"{symbol}_is_holding", False)
            
            # Count trades
            buy_trades = len([t for t in trade_log if "Buy" in t.get("Action", "")])
            sell_trades = len([t for t in trade_log if "Sell" in t.get("Action", "")])
            
            st.write(f"**📊 Trading Summary**")
            st.write(f"Buy trades: {buy_trades}")
            st.write(f"Sell trades: {sell_trades}")
            st.write(f"Position: {'LONG' if is_holding else 'FLAT'}")
            
            if total_pnl != 0:
                if total_pnl > 0:
                    st.success(f"💰 Total P&L: +${total_pnl:.2f}")
                else:
                    st.error(f"📉 Total P&L: ${total_pnl:.2f}")
            else:
                st.info("📊 Total P&L: $0.00")
        
        # Trade history
        st.subheader("Trade History")
        trade_df = pd.DataFrame(st.session_state.get(f"{symbol}_trade_log", []))
        if not trade_df.empty:
            st.dataframe(
                trade_df.style.format({
                    "Price": "{:,.2f}",
                    "PnL": "{:,.2f}" if "PnL" in trade_df.columns else None
                }),
                width='stretch'
            )
        else:
            st.info("No trades executed yet.")
    
    # ========== AI STRATEGY TAB ==========
    with tab2:
        st.header("🤖 AI-Powered Trading")
        
        model = load_model_for_asset(symbol)
        
        if model is None:
            st.error("AI model could not be loaded. Please check:")
            st.error(f"- Model file exists at: models/{symbol.split('usdt')[0]}_model.pkl")
            st.error("- You have required dependencies installed")
        else:
            st.success("AI Model loaded successfully!")
            
            # Generate features for AI prediction
            df_ai = add_ai_signals(df.copy(), model)
            
            # Get latest AI signal
            latest_ai_signal = df_ai.iloc[-1]['AI_Signal'] if not df_ai.empty else 0
            signal_text = "BUY" if latest_ai_signal == 1 else "SELL" if latest_ai_signal == -1 else "HOLD"
            signal_color = "#00c853" if latest_ai_signal == 1 else "#ff3d00" if latest_ai_signal == -1 else "#ffc107"
            
            # Display AI signal
            col1, col2 = st.columns([1, 3])
            with col1:
                st.markdown(f"""
                <div class="metric-card" style="border-left: 4px solid {signal_color};">
                    <div class="metric-label">Current AI Signal</div>
                    <div class="metric-value" style="color: {signal_color};">{signal_text}</div>
                </div>
                """, unsafe_allow_html=True)
            
            with col2:
                prediction, probs = predict_ai_signal(df_ai, model)
                if probs is not None:
                    st.write("AI Confidence Levels:")
                    col3, col4, col5 = st.columns(3)
                    with col3:
                        st.metric("BUY", f"{probs[1]*100:.1f}%")
                    with col4:
                        st.metric("HOLD", f"{probs[0]*100:.1f}%")
                    with col5:
                        st.metric("SELL", f"{probs[-1]*100:.1f}%")
            
            # AI Signals Chart
            fig_ai = go.Figure()
            
            fig_ai.add_trace(go.Scatter(
                x=df_ai['timestamp'], 
                y=df_ai['close'], 
                mode='lines', 
                name='Price',
                line=dict(color=asset_color, width=2)
            ))
            
            # AI Buy signals
            ai_buy_signals = df_ai[df_ai['AI_Signal'] == 1]
            fig_ai.add_trace(go.Scatter(
                x=ai_buy_signals['timestamp'], 
                y=ai_buy_signals['close'],
                mode='markers', 
                name='AI Buy Signal', 
                marker=dict(
                    symbol='triangle-up', 
                    size=12, 
                    color='#00c853',
                    line=dict(width=1, color='DarkSlateGrey')
                )
            ))

            # AI Sell signals
            ai_sell_signals = df_ai[df_ai['AI_Signal'] == -1]
            fig_ai.add_trace(go.Scatter(
                x=ai_sell_signals['timestamp'], 
                y=ai_sell_signals['close'],
                mode='markers', 
                name='AI Sell Signal', 
                marker=dict(
                    symbol='triangle-down', 
                    size=12, 
                    color='#ff3d00',
                    line=dict(width=1, color='DarkSlateGrey')
                )
            ))
            
            fig_ai.update_layout(
                title=f"{asset} - AI Trading Signals",
                xaxis_title="Time",
                yaxis_title="Price (USDT)",
                height=500,
                plot_bgcolor='rgba(42, 46, 53, 0.9)',
                paper_bgcolor='rgba(42, 46, 53, 0)',
                font=dict(color='#f0f0f0')
            )
            
            st.plotly_chart(fig_ai, width='stretch')
            
            # AI Execution Controls
            st.subheader("AI Trade Execution")

            # Initialize session state variables if they don't exist
            if f"{symbol}_ai_trade_log" not in st.session_state:
                # Load existing AI trades from file
                ai_trades = load_trades_from_file(symbol, "ai_auto")
                st.session_state[f"{symbol}_ai_trade_log"] = ai_trades
            
            # Load AI state (position, P&L, etc.) from file
            if f"{symbol}_ai_is_holding" not in st.session_state:
                load_ai_state(symbol)

            auto_execute = st.checkbox("Enable Auto-Execution", value=False, help="Automatically execute trades when AI signal changes")

            # Set default confidence threshold if not defined elsewhere
            if 'ai_confidence' not in locals():
                ai_confidence = 0.7  # Default confidence threshold
            
            # Display confidence threshold slider
            ai_confidence = st.slider("AI Confidence Threshold", 0.5, 0.95, ai_confidence, 0.05)

            current_time = datetime.now()
            
            # For debugging
            debug_mode = st.checkbox("Enable Debug Mode", value=False)
            
            if auto_execute:
                if web3_connected:
                    st.warning("⚡ Web3 connected - Trades will execute on blockchain")
                else:
                    st.info("🎮 Simulation mode - Trades will be simulated locally")
                
                if probs is not None and latest_ai_signal is not None:
                    # Check for signal changes
                    last_signal = st.session_state[f"{symbol}_last_ai_signal"]
                    current_signal = latest_ai_signal
                    is_new_signal = (last_signal != current_signal)
                    
                    # Cooldown to prevent rapid trading
                    cooldown_period = 60  # seconds
                    has_cooldown_passed = True
                    
                    if st.session_state[f"{symbol}_last_ai_trade_time"]:
                        elapsed = (current_time - st.session_state[f"{symbol}_last_ai_trade_time"]).total_seconds()
                        has_cooldown_passed = elapsed > cooldown_period
                    
                    # Get current holding status
                    is_holding = st.session_state[f"{symbol}_ai_is_holding"]
                    current_price = df.iloc[-1]['close']
                    
                    # Debug information
                    if debug_mode:
                        st.write(f"**Debug Info:**")
                        st.write(f"- Latest AI Signal: {current_signal}")
                        st.write(f"- Last AI Signal: {last_signal}")
                        st.write(f"- Is New Signal: {is_new_signal}")
                        st.write(f"- Cooldown Passed: {has_cooldown_passed}")
                        st.write(f"- Currently Holding: {is_holding}")
                        st.write(f"- Buy Confidence: {probs[1]:.2f}, Threshold: {ai_confidence}")
                        st.write(f"- Sell Confidence: {probs[-1]:.2f}, Threshold: {ai_confidence}")
                        st.write(f"- Current Price: ${current_price:.2f}")
                    
                    # Execute trades based on signal changes
                    executed = False
                    trade_message = None
                    
                    if is_new_signal and has_cooldown_passed:
                        # BUY Signal: Execute if we have a buy signal, confidence is high, and not currently holding
                        if current_signal == 1 and probs[1] >= ai_confidence and not is_holding:
                            # Execute AI BUY trade
                            trade_entry = {
                                "Time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                                "Action": "AI BUY",
                                "Price": current_price,
                                "Amount": 100,
                                "Confidence": f"{probs[1]:.2f}",
                                "Source": "AI Auto",
                                "Symbol": symbol
                            }
                            
                            # Update holding status
                            st.session_state[f"{symbol}_ai_is_holding"] = True
                            st.session_state[f"{symbol}_ai_entry_price"] = current_price
                            st.session_state[f"{symbol}_ai_trade_log"].append(trade_entry)
                            st.session_state[f"{symbol}_last_ai_trade_time"] = current_time
                            st.session_state[f"{symbol}_last_ai_signal"] = current_signal
                            
                            # Save trades to file for persistence
                            save_trades_to_file(symbol, st.session_state[f"{symbol}_ai_trade_log"], "ai_auto")
                            save_ai_state(symbol)
                            
                            trade_message = f"🤖 **AI AUTO-BUY** executed at **${current_price:.2f}** (Confidence: {probs[1]:.2f})"
                            executed = True
                            
                            # Send Telegram notification
                            if 'enable_telegram' in locals() and enable_telegram:
                                try:
                                    send_telegram_message(
                                        f"🤖 *AI Auto-Trade Alert*\n"
                                        f"Asset: `{symbol.upper()}`\n"
                                        f"Signal: `BUY`\n"
                                        f"Price: `${current_price:.2f}`\n"
                                        f"Confidence: `{probs[1]:.2f}`\n"
                                        f"Mode: `{'Blockchain' if web3_connected else 'Simulation'}`"
                                    )
                                except Exception as e:
                                    print(f"Telegram notification failed: {e}")
                            
                        # SELL Signal: Execute if we have a sell signal, confidence is high, and currently holding
                        elif current_signal == -1 and probs[-1] >= ai_confidence and is_holding:
                            # Calculate P&L
                            entry_price = st.session_state[f"{symbol}_ai_entry_price"]
                            pnl = current_price - entry_price
                            pnl_percentage = ((current_price - entry_price) / entry_price) * 100 if entry_price > 0 else 0
                            
                            # Update total P&L
                            current_total_pnl = st.session_state[f"{symbol}_ai_total_pnl"]
                            st.session_state[f"{symbol}_ai_total_pnl"] = current_total_pnl + pnl
                            
                            # Execute AI SELL trade
                            trade_entry = {
                                "Time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                                "Action": "AI SELL",
                                "Price": current_price,
                                "Entry Price": entry_price,
                                "PnL": pnl,
                                "PnL %": f"{pnl_percentage:+.2f}%",
                                "Amount": 100,
                                "Confidence": f"{probs[-1]:.2f}",
                                "Source": "AI Auto",
                                "Symbol": symbol
                            }
                            
                            # Update holding status
                            st.session_state[f"{symbol}_ai_is_holding"] = False
                            st.session_state[f"{symbol}_ai_entry_price"] = 0.0
                            st.session_state[f"{symbol}_ai_trade_log"].append(trade_entry)
                            st.session_state[f"{symbol}_last_ai_trade_time"] = current_time
                            st.session_state[f"{symbol}_last_ai_signal"] = current_signal
                            
                            # Save trades to file for persistence
                            save_trades_to_file(symbol, st.session_state[f"{symbol}_ai_trade_log"], "ai_auto")
                            save_ai_state(symbol)
                            
                            pnl_emoji = "📈" if pnl > 0 else "📉"
                            trade_message = f"🤖 **AI AUTO-SELL** executed at **${current_price:.2f}** {pnl_emoji} P&L: **${pnl:.2f}** ({pnl_percentage:+.2f}%) (Confidence: {probs[-1]:.2f})"
                            executed = True
                            
                            # Send Telegram notification
                            if 'enable_telegram' in locals() and enable_telegram:
                                try:
                                    send_telegram_message(
                                        f"🤖 *AI Auto-Trade Alert*\n"
                                        f"Asset: `{symbol.upper()}`\n"
                                        f"Signal: `SELL`\n"
                                        f"Price: `${current_price:.2f}`\n"
                                        f"Entry: `${entry_price:.2f}`\n"
                                        f"P&L: `${pnl:.2f}` (`{pnl_percentage:+.2f}%`)\n"
                                        f"Confidence: `{probs[-1]:.2f}`\n"
                                        f"Mode: `{'Blockchain' if web3_connected else 'Simulation'}`"
                                    )
                                except Exception as e:
                                    print(f"Telegram notification failed: {e}")
                    
                    # Show execution message
                    if executed and trade_message:
                        if "SELL" in trade_message and "P&L:" in trade_message:
                            if "📈" in trade_message:
                                st.success(trade_message)
                            else:
                                st.error(trade_message)
                        else:
                            st.success(trade_message)
                    
                    # Display current AI trading status
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        if is_holding:
                            st.info(f"🤖 **AI Position:** LONG\n📍 Entry: ${st.session_state[f'{symbol}_ai_entry_price']:.2f}")
                        else:
                            st.info("🤖 **AI Position:** FLAT")
                    
                    with col2:
                        ai_total_pnl = st.session_state[f"{symbol}_ai_total_pnl"]
                        if ai_total_pnl > 0:
                            st.success(f"🤖 **AI Total P&L:** +${ai_total_pnl:.2f}")
                        elif ai_total_pnl < 0:
                            st.error(f"🤖 **AI Total P&L:** ${ai_total_pnl:.2f}")
                        else:
                            st.info(f"🤖 **AI Total P&L:** $0.00")
                    
                    with col3:
                        ai_trade_count = len(st.session_state[f"{symbol}_ai_trade_log"])
                        st.info(f"🤖 **AI Trades:** {ai_trade_count}")

            # Display AI Trade Log
            if st.session_state[f"{symbol}_ai_trade_log"]:
                st.subheader("🤖 AI Auto-Trade History")
                
                # Create DataFrame from trade log
                ai_trade_df = pd.DataFrame(st.session_state[f"{symbol}_ai_trade_log"])
                
                # Display recent trades (last 10)
                recent_trades = ai_trade_df.tail(10).iloc[::-1]  # Reverse to show newest first
                
                for idx, trade in recent_trades.iterrows():
                    # Color code based on action and P&L
                    if "BUY" in trade['Action']:
                        color = "🟢"
                    elif "SELL" in trade['Action']:
                        if 'PnL' in trade and float(str(trade.get('PnL', 0)).replace('$', '').replace(',', '')) > 0:
                            color = "🟢"
                        else:
                            color = "🔴"
                    else:
                        color = "🟡"
                    
                    # Format trade info
                    trade_info = f"{color} **{trade['Action']}** at **${trade['Price']:.2f}** - {trade['Time']}"
                    
                    if 'PnL' in trade:
                        trade_info += f" | P&L: **${trade['PnL']:.2f}** ({trade.get('PnL %', 'N/A')})"
                    
                    if 'Confidence' in trade:
                        trade_info += f" | Confidence: **{trade['Confidence']}**"
                    
                    st.write(trade_info)
                
                if len(ai_trade_df) > 10:
                    st.caption(f"Showing 10 most recent trades out of {len(ai_trade_df)} total AI trades.")
            else:
                if auto_execute:
                    st.info("🤖 AI auto-trading is enabled. Trades will appear here when signals change.")
            
           
    
    # ========== MARKET NEWS TAB ==========
    with tab3:
        st.header("📰 Latest Crypto News & Sentiment")
        
        # Load news without spinner to avoid immediate popup
        news = get_cached_news(limit=10)
        sentiment_score = get_sentiment_score(news)
        
        if news:
            # Sentiment analysis
            col1, col2 = st.columns([1, 2])
            with col1:
                st.markdown("""
                <div class="metric-card">
                    <div class="metric-label">Market Sentiment</div>
                    <div class="metric-value">{:.2f}</div>
                </div>
                """.format(sentiment_score), unsafe_allow_html=True)
                
                # Sentiment gauge
                fig_gauge = go.Figure(go.Indicator(
                    mode = "gauge+number",
                    value = sentiment_score,
                    domain = {'x': [0, 1], 'y': [0, 1]},
                    gauge = {
                        'axis': {'range': [-1, 1]},
                        'bar': {'color': "#00c3ff"},
                        'steps': [
                            {'range': [-1, -0.5], 'color': "#ff3d00"},
                            {'range': [-0.5, -0.1], 'color': "#ff9999"},
                            {'range': [-0.1, 0.1], 'color': "#ffc107"},
                            {'range': [0.1, 0.5], 'color': "#99ff99"},
                            {'range': [0.5, 1], 'color': "#00c853"}
                        ],
                    }
                ))
                
                fig_gauge.update_layout(
                    height=300,
                    margin=dict(l=30, r=30, t=50, b=10),
                    font=dict(color='#f0f0f0')
                )
                
                st.plotly_chart(fig_gauge, width='stretch')
            
            with col2:
                # News cards
                for item in news:
                    render_news_card(item)
        else:
            st.warning("Could not fetch news at this time. Please try again later.")
    
    # ========== BACKTESTING TAB ==========
    # ========== BACKTESTING TAB ==========
    with tab4:
        st.header("🔬 Strategy Backtesting")

        # Backtest configuration
        initial_balance = st.number_input(
            "Initial Balance (USDT)", 
            min_value=100.0, 
            value=1000.0, 
            step=100.0
        )

        strategies = st.multiselect(
            "Select Strategies to Compare",
            options=["SMA", "SMA+Sentiment", "AI", "AI+Sentiment"],
            default=["SMA", "AI"]
        )

        if st.button("🏃‍♂️ Run Backtest"):
            with st.spinner("Running backtests..."):

                results = {}

                try:
                    # Load data
                    df = load_backtest_data(symbol)
                    if df.empty:
                        st.error("Failed to load data")
                        st.stop()

                    # Load model if needed
                    model = None
                    if any("AI" in s for s in strategies):
                        model_path = BACKTEST_DATA[symbol]["model"]
                        model = joblib.load(model_path)

                    # Run selected strategies
                    for strategy in strategies:
                        try:
                            if strategy == "SMA":
                                df_strat, balance = run_backtest_sma(df.copy(), initial_balance=initial_balance)
                                equity_column = "sma_equity"
                            elif strategy == "SMA+Sentiment":
                                df_strat, balance = run_backtest_sma_sentiment(df.copy(), initial_balance=initial_balance)
                                equity_column = "sma_sentiment_equity"
                            elif strategy == "AI" and model:
                                df_strat, balance = run_backtest_ai(df.copy(), model, initial_balance=initial_balance)
                                equity_column = "ai_equity"
                            elif strategy == "AI+Sentiment" and model:
                                df_strat, balance = run_backtest_ai_sentiment(df.copy(), model, initial_balance=initial_balance)
                                equity_column = "ai_sentiment_equity"
                            else:
                                continue

                            # Ensure timestamp exists
                            if "timestamp" not in df_strat.columns:
                                df_strat["timestamp"] = df_strat.index

                            results[strategy] = {
                                "data": df_strat,
                                "balance": balance,
                                "equity": equity_column
                            }

                        except Exception as e:
                            st.error(f"{strategy} failed: {str(e)}")

                    if not results:
                        st.error("No strategies completed successfully")
                        st.stop()

                    # Show success
                    st.success("Backtest completed successfully!")

                    # Styled Plotly Chart
                    st.subheader("📈 Equity Curve Comparison")
                    fig = go.Figure()

                    colors = {
                        "SMA": "#00BFFF",
                        "SMA+Sentiment": "#FFD700",
                        "AI": "#32CD32",
                        "AI+Sentiment": "#FF4500"
                    }

                    for strategy in results:
                        df_result = results[strategy]["data"]
                        equity_column = results[strategy]["equity"]

                        if equity_column in df_result.columns:
                            fig.add_trace(go.Scatter(
                                x=df_result['timestamp'],
                                y=df_result[equity_column],
                                name=strategy,
                                mode='lines',
                                line=dict(width=2.5, color=colors.get(strategy, "#FFFFFF")),
                                hovertemplate='%{x}<br>%{y:.2f} USDT<extra></extra>',
                            ))

                    fig.update_layout(
                        title=dict(
                            text="💰 Strategy Performance Comparison",
                            font=dict(size=22),
                            x=0.5
                        ),
                        xaxis_title="Date",
                        yaxis_title="Balance (USDT)",
                        height=550,
                        plot_bgcolor='#1e1e1e',
                        paper_bgcolor='#1e1e1e',
                        font=dict(color='#F8F8F8', size=14),
                        xaxis=dict(showgrid=False),
                        yaxis=dict(showgrid=True, gridcolor="#333333"),
                        legend=dict(
                            bgcolor='rgba(0,0,0,0)',
                            bordercolor='gray',
                            borderwidth=0.5,
                            font=dict(size=12)
                        )
                    )
                    st.plotly_chart(fig, width='stretch')

                    # Show performance summary
                    st.subheader("📊 Performance Summary")
                    performance_data = []
                    for strategy in results:
                        final_balance = results[strategy]["balance"]
                        pnl = final_balance - initial_balance
                        return_pct = (pnl / initial_balance) * 100

                        performance_data.append({
                            "Strategy": strategy,
                            "Initial Balance": f"${initial_balance:,.2f}",
                            "Final Balance": f"${final_balance:,.2f}",
                            "PnL": f"${pnl:,.2f}",
                            "Return": f"{return_pct:.2f}%"
                        })

                    df_perf = pd.DataFrame(performance_data)
                    st.dataframe(df_perf, width='stretch')

                    # Add download button
                    csv = df_perf.to_csv(index=False).encode('utf-8')
                    st.download_button(
                        label="Download Results",
                        data=csv,
                        file_name=f"{symbol}_backtest_results.csv",
                        mime="text/csv"
                    )

                except Exception as e:
                    st.error(f"Backtest failed: {str(e)}")


    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #a1a1a1; font-size: 14px;">
        <p>© 2023 Crypto Trading Dashboard | Data: Binance API | Analytics: AI & Sentiment</p>
    </div>
    """, unsafe_allow_html=True)

# Run the dashboard
if __name__ == "__main__":
    run_dashboard()