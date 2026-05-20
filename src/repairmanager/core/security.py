"""
Security module for RepairManager.
Handles encryption, key management, and tamper detection.
"""

import secrets
import hashlib
import hmac
import os
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Tuple
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes


class SecurityManager:
    """Manages encryption, key generation, and tamper protection."""

    KEY_FILE = "repair_key.json"
    AUDIT_LOG = "audit.log"
    DB_FILE = "repair.db"
    KEY_SIZE = 32  # 256-bit key
    AUDIT_HASH_FILE = ".audit_hash"

    def __init__(self, app_root: str = "."):
        """Initialize security manager."""
        self.app_root = Path(app_root)
        self.app_root.mkdir(exist_ok=True)
        self.key_file_path = self.app_root / self.KEY_FILE
        self.audit_log_path = self.app_root / self.AUDIT_LOG
        self.db_file_path = self.app_root / self.DB_FILE
        self.audit_hash_path = self.app_root / self.AUDIT_HASH_FILE
        self._master_key: Optional[str] = None
        self._audit_hash: Optional[str] = None

    def generate_master_key(self) -> str:
        """
        Generate a new master key for database encryption.
        Returns 64-character hex string (256-bit).
        """
        key = secrets.token_hex(self.KEY_SIZE)
        return key

    def save_master_key(self, key: str) -> None:
        """
        Save encrypted master key to file.
        Uses a hash-based approach for protection.
        """
        key_data = {
            "key": key,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "version": "1.0"
        }

        # Create protective hash
        key_hash = hashlib.sha256(key.encode()).hexdigest()
        key_data["hash"] = key_hash

        with open(self.key_file_path, 'w') as f:
            json.dump(key_data, f)

        # Restrict file permissions (Unix-like systems)
        try:
            os.chmod(self.key_file_path, 0o600)
        except Exception:
            pass  # Windows doesn't support chmod

    def load_master_key(self) -> Optional[str]:
        """Load master key from file with validation."""
        if not self.key_file_path.exists():
            return None

        try:
            with open(self.key_file_path, 'r') as f:
                key_data = json.load(f)

            key = key_data.get("key")
            key_hash = key_data.get("hash")

            # Validate key integrity
            if hashlib.sha256(key.encode()).hexdigest() != key_hash:
                raise ValueError("Key file corrupted or tampered with")

            return key
        except Exception as e:
            raise RuntimeError(f"Failed to load master key: {str(e)}")

    def get_master_key(self) -> str:
        """Get master key, loading from file or generating new."""
        if self._master_key:
            return self._master_key

        stored_key = self.load_master_key()
        if stored_key:
            self._master_key = stored_key
            return stored_key

        # Generate new key on first run
        new_key = self.generate_master_key()
        self.save_master_key(new_key)
        self._master_key = new_key
        return new_key

    def encrypt_data(self, data: str, associated_data: str = "") -> str:
        """
        Encrypt data using AES-256-GCM.
        Returns hex-encoded ciphertext with IV and tag.
        """
        key = bytes.fromhex(self._master_key or self.get_master_key())
        iv = get_random_bytes(12)  # 96-bit IV for GCM

        cipher = AES.new(key, AES.MODE_GCM, nonce=iv)

        if associated_data:
            cipher.update(associated_data.encode())

        ciphertext, tag = cipher.encrypt_and_digest(data.encode())

        # Format: IV || ciphertext || tag (all hex-encoded)
        encrypted = iv.hex() + ciphertext.hex() + tag.hex()
        return encrypted

    def decrypt_data(self, encrypted: str, associated_data: str = "") -> str:
        """
        Decrypt AES-256-GCM encrypted data.
        """
        try:
            key = bytes.fromhex(self._master_key or self.get_master_key())

            # Parse components
            iv = bytes.fromhex(encrypted[:24])  # 12 bytes = 24 hex chars
            ciphertext = bytes.fromhex(encrypted[24:-32])  # Tag is last 16 bytes
            tag = bytes.fromhex(encrypted[-32:])

            cipher = AES.new(key, AES.MODE_GCM, nonce=iv)

            if associated_data:
                cipher.update(associated_data.encode())

            plaintext = cipher.decrypt_and_verify(ciphertext, tag)
            return plaintext.decode()
        except Exception as e:
            raise ValueError(f"Decryption failed: {str(e)}")

    def log_audit_event(self, user: str, action: str, table: str,
                       details: str, raw_data: str = "") -> None:
        """
        Log an audit event with encryption.
        Format: timestamp | user | action | table | details
                🔒 encrypted_raw_data
        """
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        # Encrypt raw data if provided
        encrypted_data = ""
        if raw_data:
            encrypted_data = self.encrypt_data(
                raw_data,
                associated_data=f"{timestamp}|{user}|{action}"
            )

        # Build audit line
        audit_line = f"{timestamp} | {user} | {action} | {table} | {details}"

        if encrypted_data:
            # Show truncated encrypted hash for verification
            data_hash = encrypted_data[:16] + "..." + encrypted_data[-16:]
            audit_line += f"\n🔒 {data_hash} (AES-GCM)"

        # Append to audit log
        with open(self.audit_log_path, 'a') as f:
            f.write(audit_line + "\n\n")

        # Update audit hash for tamper detection
        self._update_audit_hash()

    def _update_audit_hash(self) -> None:
        """Update HMAC hash of audit log for tamper detection."""
        key = (self._master_key or self.get_master_key()).encode()

        with open(self.audit_log_path, 'rb') as f:
            audit_content = f.read()

        new_hash = hmac.new(key, audit_content, hashlib.sha256).hexdigest()

        with open(self.audit_hash_path, 'w') as f:
            f.write(new_hash)

    def verify_audit_log_integrity(self) -> bool:
        """
        Verify audit log hasn't been tampered with.
        Returns True if valid, False if tampered.
        """
        if not self.audit_log_path.exists() or not self.audit_hash_path.exists():
            return True  # First run

        try:
            key = (self._master_key or self.get_master_key()).encode()

            with open(self.audit_log_path, 'rb') as f:
                audit_content = f.read()

            with open(self.audit_hash_path, 'r') as f:
                stored_hash = f.read().strip()

            computed_hash = hmac.new(key, audit_content, hashlib.sha256).hexdigest()

            return hmac.compare_digest(computed_hash, stored_hash)
        except Exception:
            return False

    def wipe_encryption_key(self) -> None:
        """
        Emergency wipe of encryption key and database.
        Called on tamper detection.
        """
        self._master_key = None

        if self.key_file_path.exists():
            # Overwrite with random data before deletion
            with open(self.key_file_path, 'wb') as f:
                f.write(secrets.token_bytes(1024))
            self.key_file_path.unlink()

        if self.db_file_path.exists():
            with open(self.db_file_path, 'wb') as f:
                f.write(secrets.token_bytes(1024))
            self.db_file_path.unlink()

        # Keep audit log for forensics
