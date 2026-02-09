#!/usr/bin/env python3
"""
Environment Setup Script for Automated Trading Agent
This script helps users configure their environment variables interactively.
"""

import os
import shutil
from pathlib import Path

def setup_environment():
    """Interactive environment setup"""
    print("🚀 Automated Trading Agent - Environment Setup")
    print("=" * 50)
    
    # Check if .env already exists
    if os.path.exists('.env'):
        overwrite = input("⚠️  .env file already exists. Overwrite? (y/N): ")
        if overwrite.lower() != 'y':
            print("Setup cancelled.")
            return
    
    # Copy example file
    if os.path.exists('.env.example'):
        shutil.copy('.env.example', '.env')
        print("✅ Created .env file from template")
    else:
        print("❌ .env.example file not found!")
        return
    
    print("\n🔧 Let's configure your environment variables:")
    print("(Press Enter to skip optional fields)\n")
    
    # API Configuration
    print("📡 API Configuration:")
    binance_api = input("Enter your Binance API Key: ").strip()
    binance_secret = input("Enter your Binance API Secret: ").strip()
    testnet = input("Use Binance Testnet? (y/N): ").strip().lower() == 'y'
    
    # Telegram Configuration
    print("\n📱 Telegram Notifications:")
    telegram_token = input("Enter Telegram Bot Token (optional): ").strip()
    telegram_chat = input("Enter Telegram Chat ID (optional): ").strip()
    
    # Trading Configuration
    print("\n💰 Trading Configuration:")
    initial_balance = input("Initial Balance (default: 1000): ").strip() or "1000"
    ai_confidence = input("AI Confidence Threshold 0.5-1.0 (default: 0.7): ").strip() or "0.7"
    
    # Update .env file
    env_updates = {
        'BINANCE_API_KEY': binance_api,
        'BINANCE_SECRET_KEY': binance_secret,
        'BINANCE_TESTNET': str(testnet).lower(),
        'DEFAULT_INITIAL_BALANCE': initial_balance,
        'AI_CONFIDENCE_THRESHOLD': ai_confidence,
    }
    
    if telegram_token:
        env_updates['TELEGRAM_BOT_TOKEN'] = telegram_token
        env_updates['TELEGRAM_ENABLED'] = 'true'
    
    if telegram_chat:
        env_updates['TELEGRAM_CHAT_ID'] = telegram_chat
    
    # Read current .env file
    with open('.env', 'r') as f:
        env_content = f.read()
    
    # Update environment variables
    for key, value in env_updates.items():
        if f"{key}=" in env_content:
            # Replace existing value
            lines = env_content.split('\n')
            for i, line in enumerate(lines):
                if line.startswith(f"{key}="):
                    lines[i] = f"{key}={value}"
                    break
            env_content = '\n'.join(lines)
        else:
            # Add new variable
            env_content += f"\n{key}={value}"
    
    # Write updated .env file
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print("\n✅ Environment setup complete!")
    print("🔒 Important Security Notes:")
    print("- Never commit your .env file to version control")
    print("- Keep your API keys secure")
    print("- Use testnet for development and testing")
    print("- Enable 2FA on your exchange accounts")
    
    print(f"\n📁 Configuration saved to: {os.path.abspath('.env')}")

def validate_environment():
    """Validate current environment setup"""
    print("🔍 Validating Environment Configuration...")
    
    try:
        from config import config
        validation_result = config.validate_configuration()
        
        if validation_result['valid']:
            print("✅ Configuration is valid!")
        else:
            print("❌ Configuration issues found:")
            for issue in validation_result['issues']:
                print(f"   - {issue}")
        
        if validation_result['warnings']:
            print("\n⚠️  Warnings:")
            for warning in validation_result['warnings']:
                print(f"   - {warning}")
        
        print(f"\n🌍 Environment: {validation_result['environment']}")
        print(f"🐛 Debug Mode: {validation_result['debug_mode']}")
        
    except ImportError as e:
        print(f"❌ Error importing config: {e}")
    except Exception as e:
        print(f"❌ Error validating configuration: {e}")

def create_directories():
    """Create necessary directories"""
    print("📁 Creating project directories...")
    
    directories = [
        'data',
        'models', 
        'trades',
        'logs',
        'backtest_results'
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"   ✅ {directory}/")
    
    print("📁 All directories created successfully!")

def main():
    """Main setup function"""
    while True:
        print("\\n" + "="*50)
        print("🚀 Automated Trading Agent Setup")
        print("="*50)
        print("1. 🔧 Interactive Environment Setup")
        print("2. 🔍 Validate Current Configuration")  
        print("3. 📁 Create Project Directories")
        print("4. 📋 Show Environment Template")
        print("5. 🚪 Exit")
        
        choice = input("\\nSelect an option (1-5): ").strip()
        
        if choice == '1':
            setup_environment()
        elif choice == '2':
            validate_environment()
        elif choice == '3':
            create_directories()
        elif choice == '4':
            if os.path.exists('.env.example'):
                with open('.env.example', 'r') as f:
                    print("\\n📋 Environment Template:")
                    print("-" * 30)
                    print(f.read())
            else:
                print("❌ .env.example file not found!")
        elif choice == '5':
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid option. Please try again.")

if __name__ == "__main__":
    main()