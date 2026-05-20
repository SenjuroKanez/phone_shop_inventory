#!/usr/bin/env python3
"""
RepairManager - Main Entry Point
Military-grade encrypted inventory management for phone repair shops.

This is the root entry point. It adds src/ to the Python path and launches the application.
"""

import sys
import os
from pathlib import Path

# Add src directory to Python path
project_root = Path(__file__).parent
src_path = project_root / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

if __name__ == "__main__":
    try:
        from repairmanager.main import main
        main()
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
