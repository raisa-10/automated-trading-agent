#!/usr/bin/env python3
"""
Enhanced Dashboard Launcher with Error Handling
"""

import sys
import os
import warnings
import traceback
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore')
os.environ['PYTHONWARNINGS'] = 'ignore'

def check_dependencies():
    """Check and install missing dependencies"""
    required_packages = [
        'streamlit',
        'pandas', 
        'numpy',
        'plotly',
        'requests',
        'python-dotenv',
        'scikit-learn',
        'websocket-client'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print(f"❌ Missing packages: {', '.join(missing_packages)}")
        print("💡 Install with: pip install " + " ".join(missing_packages))
        return False
    
    return True

def setup_environment():
    """Setup environment variables and configurations"""
    try:
        from dotenv import load_dotenv
        load_dotenv()
        
        # Create necessary directories
        directories = ['data', 'models', 'trades', 'logs']
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
        
        return True
    except Exception as e:
        print(f"⚠️  Environment setup warning: {e}")
        return True  # Continue anyway

def check_models():
    """Check if models exist and are compatible"""
    try:
        from fix_models import check_model_compatibility
        issues = check_model_compatibility()
        
        if issues:
            print(f"⚠️  Model compatibility issues detected: {len(issues)} files")
            print("🔧 Run 'python fix_models.py' to fix these issues")
            
        return True
    except Exception as e:
        print(f"⚠️  Model check warning: {e}")
        return True

def run_dashboard():
    """Run the main dashboard with error handling"""
    try:
        print("🚀 Starting Automated Trading Agent...")
        
        # Import and run dashboard
        from ui.dashboard import run_dashboard
        run_dashboard()
        
    except ImportError as e:
        print(f"❌ Import Error: {e}")
        print("💡 Make sure all dependencies are installed")
        print("💡 Run: pip install -r requirements.txt")
        
    except ModuleNotFoundError as e:
        print(f"❌ Module Not Found: {e}")
        print("💡 Check if all project files are in place")
        
    except Exception as e:
        print(f"❌ Unexpected Error: {e}")
        print("🐛 Full error traceback:")
        traceback.print_exc()

def main():
    """Main launcher function"""
    print("🎯 Automated Trading Agent - Enhanced Launcher")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        return
    
    # Setup environment
    setup_environment()
    
    # Check models
    check_models()
    
    # Run dashboard
    run_dashboard()

if __name__ == "__main__":
    main()