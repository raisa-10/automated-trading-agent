import os
import re
from typing import Tuple, Optional
import warnings

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore')

# Simple keyword-based sentiment analysis as fallback
POSITIVE_KEYWORDS = [
    'bullish', 'bull', 'positive', 'rise', 'gain', 'high', 'growth', 'adoption',
    'surge', 'pump', 'moon', 'rally', 'breakout', 'uptrend', 'breakthrough',
    'milestone', 'success', 'profit', 'institutional', 'optimistic', 'upgrade'
]

NEGATIVE_KEYWORDS = [
    'bearish', 'bear', 'negative', 'fall', 'loss', 'low', 'crash', 'decline',
    'dump', 'correction', 'pullback', 'downtrend', 'regulatory', 'ban',
    'hack', 'scam', 'bubble', 'pessimistic', 'warning', 'concern'
]

# Global variables for model caching
_model = None
_tokenizer = None
_model_loaded = False

def load_finbert_model():
    """Attempt to load FinBERT model with fallback"""
    global _model, _tokenizer, _model_loaded
    
    if _model_loaded:
        return _model is not None
    
    try:
        # Only try to load if transformers is available
        from transformers import AutoTokenizer, AutoModelForSequenceClassification
        import torch
        
        print("Loading FinBERT model...")
        _tokenizer = AutoTokenizer.from_pretrained("ProsusAI/finbert")
        _model = AutoModelForSequenceClassification.from_pretrained("ProsusAI/finbert")
        _model_loaded = True
        print("✅ FinBERT model loaded successfully!")
        return True
        
    except Exception as e:
        print(f"⚠️  Could not load FinBERT model: {e}")
        print("📝 Using keyword-based sentiment analysis as fallback")
        _model = None
        _tokenizer = None
        _model_loaded = True
        return False

def analyze_sentiment_finbert(text: str) -> Tuple[str, str]:
    """Analyze sentiment using FinBERT model"""
    try:
        import torch
        
        inputs = _tokenizer(text, return_tensors="pt", truncation=True, padding=True, max_length=512)
        
        with torch.no_grad():
            outputs = _model(**inputs)
            probs = torch.nn.functional.softmax(outputs.logits, dim=1)
            pred = torch.argmax(probs, dim=1).item()
        
        labels = ['negative', 'neutral', 'positive']
        emoji_map = {
            'positive': '🟢 Bullish', 
            'neutral': '⚫ Neutral', 
            'negative': '🟠 Bearish'
        }
        
        sentiment = labels[pred]
        return sentiment, emoji_map[sentiment]
        
    except Exception as e:
        print(f"Error in FinBERT analysis: {e}")
        return analyze_sentiment_keywords(text)

def analyze_sentiment_keywords(text: str) -> Tuple[str, str]:
    """Analyze sentiment using keyword matching"""
    text_lower = text.lower()
    
    # Clean text for better analysis
    text_clean = re.sub(r'[^a-zA-Z0-9\s]', ' ', text_lower)
    words = text_clean.split()
    
    positive_score = 0
    negative_score = 0
    
    for word in words:
        if word in POSITIVE_KEYWORDS:
            positive_score += 1
        elif word in NEGATIVE_KEYWORDS:
            negative_score += 1
    
    # Check for specific patterns
    if any(phrase in text_lower for phrase in ['all-time high', 'ath', 'new high']):
        positive_score += 2
    if any(phrase in text_lower for phrase in ['market crash', 'bear market', 'sell off']):
        negative_score += 2
    
    # Determine sentiment
    if positive_score > negative_score:
        sentiment = 'positive'
        emoji = '🟢 Bullish'
    elif negative_score > positive_score:
        sentiment = 'negative'
        emoji = '🟠 Bearish'
    else:
        sentiment = 'neutral'
        emoji = '⚫ Neutral'
    
    return sentiment, emoji

def analyze_sentiment(text: str) -> Tuple[str, str]:
    """
    Main sentiment analysis function with automatic fallback
    
    Args:
        text: Text to analyze
        
    Returns:
        Tuple of (sentiment_label, emoji_representation)
    """
    if not text or not isinstance(text, str):
        return 'neutral', '⚫ Neutral'
    
    # Load model if not already attempted
    if not _model_loaded:
        load_finbert_model()
    
    # Use FinBERT if available, otherwise use keywords
    if _model is not None and _tokenizer is not None:
        return analyze_sentiment_finbert(text)
    else:
        return analyze_sentiment_keywords(text)

def get_sentiment_score(text: str) -> float:
    """
    Get numerical sentiment score (-1 to 1)
    
    Args:
        text: Text to analyze
        
    Returns:
        Float between -1 (very negative) and 1 (very positive)
    """
    sentiment, _ = analyze_sentiment(text)
    
    sentiment_scores = {
        'positive': 0.8,
        'neutral': 0.0,
        'negative': -0.8
    }
    
    return sentiment_scores.get(sentiment, 0.0)

# Initialize model on import (optional)
if os.getenv('PRELOAD_SENTIMENT_MODEL', 'false').lower() == 'true':
    load_finbert_model()
