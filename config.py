import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_ENCRYPTED_PATH = os.path.join(BASE_DIR, "inventory.db.enc")
SALT_PATH = os.path.join(BASE_DIR, ".salt")
TEMP_DB_PATH = os.path.join(BASE_DIR, ".inventory.db.tmp")