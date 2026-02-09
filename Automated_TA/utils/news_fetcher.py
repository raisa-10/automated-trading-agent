import requests
import os
import time
import json
from datetime import datetime, timedelta
from dotenv import load_dotenv
from utils.sentiment_analyzer import analyze_sentiment
import random

# Load environment variables
load_dotenv()

# Cache and rate limiting - Updated for CryptoPanic API v2 Developer Plan
NEWS_CACHE = {}
LAST_API_CALL = 0
MIN_API_INTERVAL = int(os.getenv('NEWS_API_INTERVAL', '30'))  # Developer plan: 30 seconds minimum (2 req/sec max)
CACHE_DURATION = int(os.getenv('NEWS_CACHE_DURATION', '1800'))  # Cache for 30 minutes due to 24h delay
MAX_RETRIES = int(os.getenv('NEWS_MAX_RETRIES', '2'))  # Fewer retries for limited quota
RETRY_DELAY = int(os.getenv('NEWS_RETRY_DELAY', '10'))  # Longer delay between retries

def fetch_crypto_news(limit=10):
    """Fetch crypto news with caching, rate limiting for CryptoPanic API v2 Developer Plan"""
    global NEWS_CACHE, LAST_API_CALL
    
    # Check cache first (longer cache due to 24h delay in developer plan)
    cache_key = f"crypto_news_{limit}"
    current_time = time.time()
    
    if (cache_key in NEWS_CACHE and 
        current_time - NEWS_CACHE[cache_key]['timestamp'] < CACHE_DURATION):
        cache_age = int((current_time - NEWS_CACHE[cache_key]['timestamp']) / 60)
        print(f"📰 Using cached news data (cached {cache_age} minutes ago)")
        return NEWS_CACHE[cache_key]['data']
    
    # Check rate limiting (Developer plan: 2 req/sec, 100 req/month)
    time_since_last_call = current_time - LAST_API_CALL
    if time_since_last_call < MIN_API_INTERVAL:
        print(f"⏱️ Rate limit: Using cached/fallback data (last call {int(time_since_last_call)}s ago)")
        print(f"ℹ️  Developer plan allows 2 req/sec with 30s minimum interval to preserve quota")
        return get_cached_or_fallback_news(limit)
    
    # Try API with conservative retry strategy for limited quota
    for attempt in range(MAX_RETRIES):
        try:
            print(f"🌐 Fetching news from CryptoPanic API v2 (attempt {attempt + 1}/{MAX_RETRIES})")
            print(f"ℹ️  Note: Developer plan has 24-hour news delay")
            news_data = fetch_cryptopanic_news(limit)
            
            # Cache successful result for longer duration
            NEWS_CACHE[cache_key] = {
                'data': news_data,
                'timestamp': current_time
            }
            LAST_API_CALL = current_time
            
            print(f"✅ Successfully fetched {len(news_data)} news articles from API v2")
            return news_data
            
        except requests.exceptions.RequestException as e:
            print(f"❌ API request failed (attempt {attempt + 1}): {e}")
            if attempt < MAX_RETRIES - 1:
                delay = RETRY_DELAY * (2 ** attempt)  # Exponential backoff
                print(f"⏳ Retrying in {delay} seconds... (preserving API quota)")
                time.sleep(delay)
            else:
                print(f"🔄 API quota preserved: Using fallback news (Developer plan: 100 req/month)")
                
        except Exception as e:
            print(f"⚠️ Unexpected error (attempt {attempt + 1}): {e}")
            if attempt == MAX_RETRIES - 1:
                break
    
    # Fallback: Generate mock news for demo
    fallback_news = generate_fallback_news(limit)
    
    # Cache fallback data with longer duration
    NEWS_CACHE[cache_key] = {
        'data': fallback_news,
        'timestamp': current_time
    }
    
    return fallback_news

def get_cached_or_fallback_news(limit=10):
    """Get cached news or fallback if no cache available"""
    cache_key = f"crypto_news_{limit}"
    
    if cache_key in NEWS_CACHE:
        return NEWS_CACHE[cache_key]['data']
    
    return generate_fallback_news(limit)

def fetch_cryptopanic_news(limit=10):
    """Fetch news from CryptoPanic API v2 with improved error handling for Developer Plan"""
    # Updated API key and endpoint for v2
    API_KEY = os.getenv('CRYPTO_NEWS_API_KEY', '4a496e49613e46d58538428a3979b0a0686e60ca')
    
    # Use the correct API v2 endpoint
    API_URL = os.getenv('CRYPTO_PANIC_API_URL', 'https://cryptopanic.com/api/v2/posts')
    
    # Build request parameters for v2 API
    params = {
        'auth_token': API_KEY,
        'public': 'true',
        'filter': 'rising',  # Use 'rising' instead of 'hot' for better developer plan content
        'limit': min(limit, 20)  # Developer plan limit
    }
    
    headers = {
        'User-Agent': 'CryptoTrader-Dashboard/1.0 (Automated Trading Bot)',
        'Accept': 'application/json',
        'Accept-Language': 'en-US,en;q=0.9',
        'Connection': 'keep-alive'
    }
    
    timeout = int(os.getenv('NEWS_API_TIMEOUT', '20'))  # Longer timeout for developer plan
    
    try:
        response = requests.get(API_URL, params=params, headers=headers, timeout=timeout)
        
        # Handle specific status codes for v2 API
        if response.status_code == 429:
            raise requests.exceptions.RequestException(
                f"Rate limit exceeded (429). Developer plan: 2 req/sec, 100/month. Try again in {MIN_API_INTERVAL} seconds."
            )
        elif response.status_code == 401:
            raise requests.exceptions.RequestException(
                "Authentication failed (401). Please check your API key for v2 endpoint."
            )
        elif response.status_code == 403:
            raise requests.exceptions.RequestException(
                "Access forbidden (403). Check if you have sufficient quota (100 req/month for Developer plan)."
            )
        elif response.status_code == 404:
            raise requests.exceptions.RequestException(
                "Endpoint not found (404). Verify you're using the correct v2 API URL."
            )
        
        response.raise_for_status()
        data = response.json()
        
        # v2 API response structure
        if 'results' not in data:
            raise Exception(f"Invalid API v2 response format: {list(data.keys())}")
        
        articles = data.get("results", [])
        if not articles:
            print("ℹ️  No articles found - this is normal for Developer plan (24h delay)")
            raise Exception("No articles in API v2 response - using fallback")
            
        headlines = []
        for item in articles[:limit]:
            try:
                title = item.get("title", "No title available")
                if not title or title.strip() == "":
                    continue
                    
                # v2 API may have different sentiment structure
                sentiment_data = item.get("votes", {})
                sentiment_label, sentiment_tag = analyze_sentiment(title)
                
                headlines.append({
                    "title": title,
                    "published": item.get("created_at", datetime.now().isoformat()),  # v2 uses 'created_at'
                    "url": item.get("url", "#"),
                    "sentiment": sentiment_tag,
                    "sentiment_score": get_sentiment_score_for_text(title),
                    "source": item.get("source", {}).get("title", "CryptoPanic"),
                    "panic_score": item.get("panic_score", 0)  # New in v2
                })
            except Exception as e:
                print(f"⚠️ Error processing v2 article: {e}")
                continue
        
        if not headlines:
            raise Exception("No valid articles could be processed from v2 API")
            
        print(f"📊 API v2 quota usage: Developer plan (24h delay, 100 req/month)")
        return headlines
        
    except requests.exceptions.Timeout:
        raise requests.exceptions.RequestException(f"Request timeout after {timeout} seconds")
    except requests.exceptions.ConnectionError:
        raise requests.exceptions.RequestException("Connection error - check internet connection")
    except json.JSONDecodeError:
        raise requests.exceptions.RequestException("Invalid JSON response from API v2")

def generate_fallback_news(limit=10):
    """Generate enhanced fallback demo news when API fails or for Developer plan demo"""
    print("🔄 Generating fallback news data (Developer plan backup)...")
    
    fallback_news_pool = [
        {
            "title": "Bitcoin reaches new all-time high as institutional adoption accelerates",
            "sentiment": "🟢 Bullish",
            "sentiment_score": 0.8,
            "source": "CryptoNews"
        },
        {
            "title": "Ethereum network upgrade significantly improves transaction throughput",
            "sentiment": "🟢 Bullish",
            "sentiment_score": 0.6,
            "source": "EthereumToday"
        },
        {
            "title": "Major banking institution announces cryptocurrency custody services",
            "sentiment": "🟢 Bullish",
            "sentiment_score": 0.7,
            "source": "FinanceDaily"
        },
        {
            "title": "Regulatory clarity boosts investor confidence in digital assets",
            "sentiment": "⚫ Neutral",
            "sentiment_score": 0.3,
            "source": "RegulatoryNews"
        },
        {
            "title": "DeFi protocols report record-breaking total value locked",
            "sentiment": "🟢 Bullish",
            "sentiment_score": 0.5,
            "source": "DeFiPulse"
        },
        {
            "title": "Central bank digital currencies gain momentum worldwide",
            "sentiment": "⚫ Neutral",
            "sentiment_score": 0.2,
            "source": "CentralBankNews"
        },
        {
            "title": "Cryptocurrency exchange reports increased institutional trading volume",
            "sentiment": "🟢 Bullish",
            "sentiment_score": 0.4,
            "source": "ExchangeReport"
        },
        {
            "title": "NFT marketplace introduces new creator royalty mechanism",
            "sentiment": "⚫ Neutral",
            "sentiment_score": 0.1,
            "source": "NFTNews"
        },
        {
            "title": "Layer 2 scaling solutions show promising transaction cost reductions",
            "sentiment": "🟢 Bullish",
            "sentiment_score": 0.6,
            "source": "Layer2Today"
        },
        {
            "title": "Stablecoin market capitalization reaches new milestone",
            "sentiment": "⚫ Neutral",
            "sentiment_score": 0.3,
            "source": "StablecoinReport"
        },
        {
            "title": "Web3 gaming platforms attract significant venture capital investment",
            "sentiment": "🟢 Bullish",
            "sentiment_score": 0.5,
            "source": "GameFi Weekly"
        },
        {
            "title": "Cross-chain bridge technology enhances blockchain interoperability",
            "sentiment": "⚫ Neutral",
            "sentiment_score": 0.2,
            "source": "BlockchainTech"
        }
    ]
    
    # Randomly select and shuffle news items
    selected_news = random.sample(fallback_news_pool, min(limit, len(fallback_news_pool)))
    
    # Add timestamps and URLs
    current_time = datetime.now()
    for i, news_item in enumerate(selected_news):
        # Create realistic timestamps (within last 24 hours)
        hours_ago = random.randint(1, 24)
        timestamp = current_time - timedelta(hours=hours_ago)
        
        news_item.update({
            "published": timestamp.isoformat(),
            "url": f"#fallback-news-{i+1}",
        })
    
    # Sort by timestamp (most recent first)
    selected_news.sort(key=lambda x: x["published"], reverse=True)
    
    return selected_news[:limit]

def get_sentiment_score_for_text(text):
    """Get numerical sentiment score for text"""
    try:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        analyzer = SentimentIntensityAnalyzer()
        scores = analyzer.polarity_scores(text)
        return round(scores['compound'], 2)
    except ImportError:
        # Fallback to simple keyword analysis
        positive_words = ['bullish', 'positive', 'rise', 'gain', 'high', 'growth', 'adoption']
        negative_words = ['bearish', 'negative', 'fall', 'loss', 'low', 'crash', 'decline']
        
        text_lower = text.lower()
        positive_score = sum(1 for word in positive_words if word in text_lower)
        negative_score = sum(1 for word in negative_words if word in text_lower)
        
        if positive_score > negative_score:
            return 0.5
        elif negative_score > positive_score:
            return -0.5
        else:
            return 0.0

def get_sentiment_score(news):
    # Load sentiment mapping from environment variables
    positive_val = float(os.getenv('SENTIMENT_POSITIVE', '1'))
    neutral_val = float(os.getenv('SENTIMENT_NEUTRAL', '0'))
    negative_val = float(os.getenv('SENTIMENT_NEGATIVE', '-1'))
    
    mapping = {
        "positive": positive_val,
        "neutral": neutral_val,
        "negative": negative_val,
        "🟢 Bullish": positive_val,
        "⚫ Neutral": neutral_val,
        "🟠 Bearish": negative_val
    }

    sentiments = [mapping.get(item.get("sentiment", "neutral"), neutral_val) for item in news]
    if sentiments:
        return round(sum(sentiments) / len(sentiments), 2)
    return 0.0

