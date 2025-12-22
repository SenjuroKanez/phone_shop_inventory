#!/usr/bin/env python3
"""
Decrypt any inventory-YYYY-MM.db.enc file standalone.
Usage:
    python decrypt_standalone.py inventory-2025-12.db.enc  (will ask for master key)
Output: inventory-2025-12.db  (SQLite file)
"""
import getpass
import base64
from pathlib import Path
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend
from cryptography.fernet import Fernet

def derive_key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt,
                    iterations=100_000, backend=default_backend())
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Decrypt PhoneRepairInventory DB')
    parser.add_argument('encrypted', help='*.db.enc file')
    args = parser.parse_args()

    enc_path = Path(args.encrypted)
    salt_path = enc_path.with_suffix('').with_suffix('.salt')  # same name
    if not salt_path.exists():
        salt_path = enc_path.parent / f'.salt-{enc_path.stem.split("-")[-1]}'

    out_path = enc_path.with_suffix('')  # remove .enc

    master_key = getpass.getpass('Master key: ')
    salt = salt_path.read_bytes()
    key = derive_key(master_key, salt)

    try:
        plaintext = Fernet(key).decrypt(enc_path.read_bytes())
        out_path.write_bytes(plaintext)
        print(f'Successfully decrypted → {out_path}')
        print('You can open it with any SQLite browser.')
    except Exception as e:
        print('Decrypt failed:', e)

if __name__ == '__main__':
    main()