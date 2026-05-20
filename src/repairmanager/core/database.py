"""
Database module for RepairManager.
Handles encrypted SQLite database operations with SQLCipher.
"""

import sqlcipher3 as sqlite
import json
from datetime import datetime, timezone
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass
from repairmanager.core.security import SecurityManager


@dataclass
class InventoryItem:
    """Represents an inventory item."""
    id: int
    type: str  # 'panel' or 'phone'
    model: str
    imei: Optional[str]
    cost: float
    status: str  # 'bought', 'sold-fixed', 'in-repair'


@dataclass
class StorefrontItem:
    """Represents a storefront item."""
    sku: str
    name: str
    price: float
    category: str  # 'phone' or 'repair-part'


class DatabaseManager:
    """Manages encrypted SQLite database operations."""

    DB_FILE = "repair.db"
    SCHEMA_VERSION = 1

    def __init__(self, security_manager: SecurityManager):
        """Initialize database manager."""
        self.security = security_manager
        self.db_path = security_manager.app_root / self.DB_FILE
        self.conn: Optional[sqlite.Connection] = None

    def initialize(self) -> None:
        """Initialize database with schema."""
        self._connect()
        self._create_schema()
        self.conn.close()
        self.conn = None

    def _connect(self) -> sqlite.Connection:
        """Connect to encrypted database."""
        if self.conn:
            return self.conn

        self.conn = sqlite.connect(str(self.db_path))

        # Set encryption key
        master_key = self.security.get_master_key()
        self.conn.execute(f"PRAGMA key = '{master_key}'")

        # Performance optimizations
        self.conn.execute("PRAGMA journal_mode = WAL")
        self.conn.execute("PRAGMA synchronous = NORMAL")
        self.conn.execute("PRAGMA foreign_keys = ON")

        # Verify encryption
        try:
            self.conn.execute("SELECT COUNT(*) FROM sqlite_master")
        except Exception as e:
            raise RuntimeError(f"Database encryption failed: {str(e)}")

        return self.conn

    def _create_schema(self) -> None:
        """Create database schema if it doesn't exist."""
        conn = self._connect()
        cursor = conn.cursor()

        # Inventory table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT CHECK(type IN ('panel', 'phone')) NOT NULL,
                model TEXT NOT NULL,
                imei TEXT,
                cost REAL NOT NULL,
                status TEXT CHECK(status IN ('bought', 'sold-fixed', 'in-repair')) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Storefront table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS storefront (
                sku TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                price REAL NOT NULL,
                category TEXT CHECK(category IN ('phone', 'repair-part')) NOT NULL,
                inventory_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (inventory_id) REFERENCES inventory(id) ON DELETE SET NULL
            )
        """)

        # Schema version
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS schema_info (
                version INTEGER PRIMARY KEY,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Check if schema exists
        cursor.execute("SELECT version FROM schema_info")
        if not cursor.fetchone():
            cursor.execute(f"INSERT INTO schema_info (version) VALUES ({self.SCHEMA_VERSION})")

        conn.commit()

    # Inventory operations

    def add_inventory_item(self, type_: str, model: str, imei: Optional[str],
                          cost: float, status: str = "bought", user: str = "admin") -> int:
        """Add a new inventory item."""
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO inventory (type, model, imei, cost, status)
            VALUES (?, ?, ?, ?, ?)
        """, (type_, model, imei, cost, status))

        item_id = cursor.lastrowid
        conn.commit()

        # Log audit event
        details = f"item_id={item_id}, model={model}, cost={cost}"
        self.security.log_audit_event(
            user=user,
            action="INSERT",
            table="inventory",
            details=details,
            raw_data=json.dumps({
                "type": type_,
                "model": model,
                "imei": imei,
                "cost": cost,
                "status": status
            })
        )

        return item_id

    def get_inventory_item(self, item_id: int) -> Optional[InventoryItem]:
        """Retrieve a single inventory item by ID."""
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, type, model, imei, cost, status FROM inventory WHERE id = ?
        """, (item_id,))

        row = cursor.fetchone()
        if not row:
            return None

        return InventoryItem(*row)

    def get_all_inventory(self) -> List[InventoryItem]:
        """Retrieve all inventory items."""
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, type, model, imei, cost, status FROM inventory
            ORDER BY created_at DESC
        """)

        return [InventoryItem(*row) for row in cursor.fetchall()]

    def update_inventory_item(self, item_id: int, **kwargs) -> bool:
        """Update inventory item fields."""
        conn = self._connect()
        cursor = conn.cursor()

        # Validate fields
        allowed_fields = {'type', 'model', 'imei', 'cost', 'status'}
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}

        if not updates:
            return False

        set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
        values = list(updates.values()) + [item_id]

        cursor.execute(f"""
            UPDATE inventory SET {set_clause}, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, values)

        conn.commit()

        # Log audit event
        details = f"item_id={item_id}, updates={updates}"
        self.security.log_audit_event(
            user="admin",
            action="UPDATE",
            table="inventory",
            details=details,
            raw_data=json.dumps(updates)
        )

        return cursor.rowcount > 0

    def delete_inventory_item(self, item_id: int, user: str = "admin") -> bool:
        """Delete an inventory item."""
        conn = self._connect()
        cursor = conn.cursor()

        # Get item data before deletion for audit
        cursor.execute("SELECT type, model, imei, cost, status FROM inventory WHERE id = ?",
                      (item_id,))
        row = cursor.fetchone()

        if not row:
            return False

        cursor.execute("DELETE FROM inventory WHERE id = ?", (item_id,))
        conn.commit()

        # Log audit event
        details = f"item_id={item_id}"
        self.security.log_audit_event(
            user=user,
            action="DELETE",
            table="inventory",
            details=details,
            raw_data=json.dumps({
                "type": row[0],
                "model": row[1],
                "imei": row[2],
                "cost": row[3],
                "status": row[4]
            })
        )

        return True

    # Storefront operations

    def add_storefront_item(self, sku: str, name: str, price: float,
                           category: str, inventory_id: Optional[int] = None,
                           user: str = "admin") -> None:
        """Add a new storefront item."""
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO storefront (sku, name, price, category, inventory_id)
            VALUES (?, ?, ?, ?, ?)
        """, (sku, name, price, category, inventory_id))

        conn.commit()

        # Log audit event
        details = f"sku={sku}, name={name}, price={price}"
        self.security.log_audit_event(
            user=user,
            action="INSERT",
            table="storefront",
            details=details,
            raw_data=json.dumps({
                "sku": sku,
                "name": name,
                "price": price,
                "category": category
            })
        )

    def get_all_storefront_items(self) -> List[StorefrontItem]:
        """Retrieve all storefront items."""
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT sku, name, price, category FROM storefront
            ORDER BY created_at DESC
        """)

        return [StorefrontItem(*row) for row in cursor.fetchall()]

    def delete_storefront_item(self, sku: str, user: str = "admin") -> bool:
        """Delete a storefront item."""
        conn = self._connect()
        cursor = conn.cursor()

        # Get item data before deletion
        cursor.execute("SELECT name, price, category FROM storefront WHERE sku = ?", (sku,))
        row = cursor.fetchone()

        if not row:
            return False

        cursor.execute("DELETE FROM storefront WHERE sku = ?", (sku,))
        conn.commit()

        # Log audit event
        details = f"sku={sku}"
        self.security.log_audit_event(
            user=user,
            action="DELETE",
            table="storefront",
            details=details,
            raw_data=json.dumps({
                "name": row[0],
                "price": row[1],
                "category": row[2]
            })
        )

        return True

    def export_storefront_json(self) -> Dict:
        """Export storefront as JSON for web publishing."""
        items = self.get_all_storefront_items()

        return {
            "items": [
                {
                    "sku": item.sku,
                    "name": item.name,
                    "price": item.price
                }
                for item in items
            ],
            "exported_at": datetime.now(timezone.utc).isoformat()
        }

    def close(self) -> None:
        """Close database connection."""
        if self.conn:
            self.conn.close()
            self.conn = None

    def __del__(self):
        """Ensure connection is closed."""
        self.close()
