#!/usr/bin/env python3
"""
RepairManager - Main entry point
Military-grade encrypted inventory management for phone repair shops.
"""

import sys
import os

def main():
    """Entry point for RepairManager application."""
    try:
        from repairmanager.ui.main import main as app_main
        app_main()
    except ImportError as e:
        print(f"Error: Missing dependencies - {str(e)}")
        print("\nPlease install dependencies:")
        print("  pip install -r requirements.txt")
        sys.exit(1)
    except Exception as e:
        print(f"Error starting application: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
