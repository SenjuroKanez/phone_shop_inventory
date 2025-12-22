import os
import atexit
import sqlite3
import config
import crypto_utils
import os, sqlite3, atexit, shutil, threading
from datetime import datetime, timedelta
from config import DB_ENCRYPTED_PATH, SALT_PATH, TEMP_DB_PATH, current_month, db_paths_for_month
from crypto_utils import generate_salt, derive_key, encrypt_data, decrypt_data
from gdrive_backup import nightly_backup, month_end_backup

_temp_db_path = None
_encryption_key = None


# ---------- rollover check ----------
def _should_roll_over() -> bool:
    """True if current DB is older than the last day of its month."""
    today = datetime.utcnow()
    first_of_next = (today.replace(day=1) + timedelta(days=32)).replace(day=1)
    last_day_this_month = first_of_next - timedelta(days=1)
    db_mtime = datetime.fromtimestamp(DB_ENCRYPTED_PATH.stat().st_mtime) \
               if DB_ENCRYPTED_PATH.exists() else today
    return db_mtime.date() >= last_day_this_month.date()

def _perform_roll_over():
    """Encrypt current DB, then point to new month."""
    global DB_ENCRYPTED_PATH, SALT_PATH, TEMP_DB_PATH
    encrypt_and_save()          # finish old month
    month_end_backup()          # Google-Drive month-end copy
    # switch to new month
    new_month = current_month()
    DB_ENCRYPTED_PATH, SALT_PATH = db_paths_for_month(new_month)
    TEMP_DB_PATH = BASE_DATA_DIR / f'.inventory-{new_month}.db.tmp'
    # create empty new DB
    open(TEMP_DB_PATH, 'w').close()
    _create_schema()
    print(f'[ROLL-OVER] New monthly DB created: {DB_ENCRYPTED_PATH.name}')

# ---------- init ----------
def initialize_database(master_key: str):
    global _temp_db_path, _encryption_key
    _temp_db_path = TEMP_DB_PATH
    _encryption_key = derive_key(master_key, _get_or_create_salt())
    if _should_roll_over():
        _perform_roll_over()
    # normal startup
    if DB_ENCRYPTED_PATH.exists():
        _decrypt_to_temp()
    else:
        open(_temp_db_path, 'w').close()
    _create_schema()
    atexit.register(_cleanup)
    # background nightly backup
    threading.Timer(86400, _nightly_loop).start()   # 24 h

def _nightly_loop():
    nightly_backup()
    threading.Timer(86400, _nightly_loop).start()

# ---------- existing helpers (unchanged) ----------
def _get_or_create_salt():
    if SALT_PATH.exists():
        return SALT_PATH.read_bytes()
    salt = generate_salt()
    SALT_PATH.write_bytes(salt)
    return salt

def _decrypt_to_temp():
    encrypted = DB_ENCRYPTED_PATH.read_bytes()
    decrypted = decrypt_data(encrypted, _encryption_key)
    TEMP_DB_PATH.write_bytes(decrypted)

def encrypt_and_save():
    if not (_temp_db_path and _temp_db_path.exists()):
        return
    data = _temp_db_path.read_bytes()
    enc = encrypt_data(data, _encryption_key)
    DB_ENCRYPTED_PATH.write_bytes(enc)
    # secure wipe temp
    _temp_db_path.write_bytes(b'\0'*len(data))
    _temp_db_path.unlink()

def initialize_database(master_key: str):
    global _temp_db_path, _encryption_key
    
    if not os.path.exists(config.SALT_PATH):
        salt = crypto_utils.generate_salt()
        with open(config.SALT_PATH, 'wb') as f:
            f.write(salt)
        print("✓ First run detected. Master key configured.")
    else:
        with open(config.SALT_PATH, 'rb') as f:
            salt = f.read()
    
    _encryption_key = crypto_utils.derive_key(master_key, salt)
    _temp_db_path = config.TEMP_DB_PATH
    
    if os.path.exists(config.DB_ENCRYPTED_PATH):
        try:
            with open(config.DB_ENCRYPTED_PATH, 'rb') as f:
                encrypted_data = f.read()
            decrypted_data = crypto_utils.decrypt_data(encrypted_data, _encryption_key)
            with open(_temp_db_path, 'wb') as f:
                f.write(decrypted_data)
        except Exception:
            raise ValueError("❌ Invalid master key or corrupted database!")
    else:
        open(_temp_db_path, 'w').close()
    
    _create_schema()
    atexit.register(_cleanup)

def _create_schema():
    with _get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                stock_quantity INTEGER NOT NULL DEFAULT 0,
                purchase_price REAL,
                selling_price REAL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY,
                item_id INTEGER NOT NULL,
                quantity_sold INTEGER NOT NULL,
                sale_price REAL NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                notes TEXT,
                FOREIGN KEY (item_id) REFERENCES items(id)
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY,
                action TEXT NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                details TEXT
            )
        """)
        conn.commit()

def _get_connection():
    if not _temp_db_path:
        raise RuntimeError("Database not initialized!")
    return sqlite3.connect(_temp_db_path)

def encrypt_and_save():
    global _temp_db_path, _encryption_key
    
    if not (_temp_db_path and os.path.exists(_temp_db_path)):
        return False
    
    try:
        with open(_temp_db_path, 'rb') as f:
            data = f.read()
        
        encrypted_data = crypto_utils.encrypt_data(data, _encryption_key)
        
        with open(config.DB_ENCRYPTED_PATH, 'wb') as f:
            f.write(encrypted_data)
        
        with open(_temp_db_path, 'wb') as f:
            f.write(b'\0' * len(data))
        os.unlink(_temp_db_path)
        
        print("✓ Database encrypted and saved securely.")
        return True
    except Exception as e:
        print(f"⚠️ ERROR: Failed to encrypt database! {e}")
        return False

def _cleanup():
    encrypt_and_save()