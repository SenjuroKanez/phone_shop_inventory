import os
import atexit
import sqlite3
import config
import crypto_utils

_temp_db_path = None
_encryption_key = None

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