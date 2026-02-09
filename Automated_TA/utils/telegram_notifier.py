# utils/telegram_notifier.py

import requests
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def send_telegram_message(message: str):
    """Send message to Telegram using environment variables for credentials."""
    
    # Get credentials from environment
    TELEGRAM_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
    CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')
    
    # Validate credentials
    if not TELEGRAM_TOKEN or not CHAT_ID:
        print("Telegram credentials not configured in environment variables")
        return False
    
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }
    
    try:
        response = requests.post(url, data=payload, timeout=10)
        if response.status_code == 200:
            print("Telegram message sent successfully")
            return True
        else:
            error_data = response.json() if response.content else {}
            print(f"Telegram API error [{response.status_code}]: {error_data.get('description', response.text)}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"Network error sending Telegram message: {e}")
        return False
    except Exception as e:
        print(f"Unexpected error sending Telegram message: {e}")
        return False
