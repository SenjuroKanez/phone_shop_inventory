import os
import pathlib
from datetime import datetime, timedelta

# ---------- monthly DB ----------
BASE_DATA_DIR = pathlib.Path(os.environ.get(
    'PHONE_SHOP_DATA',
    pathlib.Path(os.environ['ProgramData']) / 'PhoneRepairInventory'
))
BASE_DATA_DIR.mkdir(parents=True, exist_ok=True)

def current_month() -> str:
    return datetime.utcnow().strftime('%Y-%m')

def db_paths_for_month(month: str):
    """Return (encrypted_path, salt_path) for a given YYYY-MM."""
    return (
        BASE_DATA_DIR / f'inventory-{month}.db.enc',
        BASE_DATA_DIR / f'.salt-{month}'
    )

# Active files
DB_ENCRYPTED_PATH, SALT_PATH = db_paths_for_month(current_month())
TEMP_DB_PATH = BASE_DATA_DIR / f'.inventory-{current_month()}.db.tmp'