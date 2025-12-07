import sys
import os
import subprocess

# Ensure current directory is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Auto-install dependencies
def setup():
    try:
        import cryptography
        import bottle
    except ImportError:
        print("📦 Installing required libraries...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Ready to go!\n")

setup()

from web_ui import start_server
from db_manager import initialize_database
from crypto_utils import prompt_master_key

def main():
    print("📱 Phone Repair Shop Inventory System - Web Mode")
    print("=" * 55)
    
    master_key = prompt_master_key()
    if not master_key:
        print("❌ Master key required!")
        return
    
    try:
        initialize_database(master_key)
        print("✅ Database unlocked successfully!")
    except ValueError as e:
        print(f"❌ {e}")
        return
    except Exception as e:
        print(f"⚠️ Error: {e}")
        return
    
    # Start web server
    try:
        start_server()
    except KeyboardInterrupt:
        print("\n\n🛑 Shutting down...")
    finally:
        print("Goodbye!")

if __name__ == "__main__":
    main()