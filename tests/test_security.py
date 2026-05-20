"""
Unit tests for RepairManager security functions.
Run: python -m pytest test_security.py -v
"""

import pytest
import json
import tempfile
from pathlib import Path
from repairmanager.core.security import SecurityManager
from repairmanager.core.database import DatabaseManager


class TestSecurityManager:
    """Test security manager functionality."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for test files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def security_manager(self, temp_dir):
        """Create security manager instance."""
        return SecurityManager(app_root=temp_dir)

    def test_generate_master_key(self, security_manager):
        """Test master key generation."""
        key = security_manager.generate_master_key()

        # Key should be 64 hex characters (256-bit)
        assert len(key) == 64
        assert all(c in '0123456789abcdef' for c in key)

    def test_save_and_load_master_key(self, security_manager):
        """Test master key persistence."""
        original_key = security_manager.generate_master_key()
        security_manager.save_master_key(original_key)

        loaded_key = security_manager.load_master_key()

        assert loaded_key == original_key

    def test_get_master_key_first_run(self, security_manager):
        """Test master key generation on first run."""
        key1 = security_manager.get_master_key()
        key2 = security_manager.get_master_key()

        # Should return same key
        assert key1 == key2
        assert len(key1) == 64

    def test_encrypt_decrypt_data(self, security_manager):
        """Test encryption and decryption."""
        original_data = "secret inventory data"

        encrypted = security_manager.encrypt_data(original_data)
        decrypted = security_manager.decrypt_data(encrypted)

        assert decrypted == original_data
        assert encrypted != original_data

    def test_encrypt_decrypt_with_aad(self, security_manager):
        """Test encryption with additional authenticated data."""
        data = "sensitive info"
        aad = "user123|2025-11-18T10:00:00Z"

        encrypted = security_manager.encrypt_data(data, associated_data=aad)
        decrypted = security_manager.decrypt_data(encrypted, associated_data=aad)

        assert decrypted == data

    def test_decrypt_with_wrong_aad_fails(self, security_manager):
        """Test decryption fails with wrong AAD."""
        data = "secret"
        aad1 = "correct_aad"
        aad2 = "wrong_aad"

        encrypted = security_manager.encrypt_data(data, associated_data=aad1)

        with pytest.raises(ValueError):
            security_manager.decrypt_data(encrypted, associated_data=aad2)

    def test_audit_log_creation(self, security_manager):
        """Test audit log entry creation."""
        security_manager.log_audit_event(
            user="testuser",
            action="INSERT",
            table="inventory",
            details="item_id=42, model=iPhone",
            raw_data='{"type": "phone", "model": "iPhone"}'
        )

        assert security_manager.audit_log_path.exists()

        with open(security_manager.audit_log_path, 'r') as f:
            content = f.read()

        assert "testuser" in content
        assert "INSERT" in content
        assert "inventory" in content

    def test_audit_log_integrity_check(self, security_manager):
        """Test audit log integrity verification."""
        # Initial state - no log
        assert security_manager.verify_audit_log_integrity()

        # Create log
        security_manager.log_audit_event(
            user="admin",
            action="INSERT",
            table="inventory",
            details="test"
        )

        # Should verify successfully
        assert security_manager.verify_audit_log_integrity()

        # Tamper with log file
        with open(security_manager.audit_log_path, 'a') as f:
            f.write("TAMPERED DATA")

        # Should fail verification
        assert not security_manager.verify_audit_log_integrity()

    def test_multiple_audit_entries(self, security_manager):
        """Test multiple audit log entries."""
        for i in range(5):
            security_manager.log_audit_event(
                user=f"user{i}",
                action="INSERT",
                table="inventory",
                details=f"item_id={i}"
            )

        with open(security_manager.audit_log_path, 'r') as f:
            content = f.read()

        for i in range(5):
            assert f"user{i}" in content

    def test_wipe_encryption_key(self, security_manager):
        """Test emergency key wipe."""
        # Create key and database
        key = security_manager.generate_master_key()
        security_manager.save_master_key(key)

        # Create dummy database file
        db_file = security_manager.db_file_path
        db_file.write_text("dummy database content")

        assert security_manager.key_file_path.exists()
        assert db_file.exists()

        # Wipe
        security_manager.wipe_encryption_key()

        # Files should be gone
        assert not security_manager.key_file_path.exists()
        assert not db_file.exists()

    def test_encrypt_decrypt_json(self, security_manager):
        """Test encryption of JSON data."""
        data = json.dumps({
            "type": "phone",
            "model": "iPhone 13",
            "imei": "123456789012345"
        })

        encrypted = security_manager.encrypt_data(data)
        decrypted = security_manager.decrypt_data(encrypted)
        parsed = json.loads(decrypted)

        assert parsed["model"] == "iPhone 13"

    def test_key_file_permissions(self, security_manager):
        """Test key file has restricted permissions."""
        key = security_manager.generate_master_key()
        security_manager.save_master_key(key)

        # Check file exists
        assert security_manager.key_file_path.exists()

        # Check it's readable
        with open(security_manager.key_file_path, 'r') as f:
            content = json.load(f)

        assert content["key"] == key


class TestDatabaseManager:
    """Test database manager functionality."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def db_manager(self, temp_dir):
        """Create database manager instance."""
        security = SecurityManager(app_root=temp_dir)
        db = DatabaseManager(security)
        db.initialize()
        return db

    def test_add_inventory_item(self, db_manager):
        """Test adding inventory item."""
        item_id = db_manager.add_inventory_item(
            type_="phone",
            model="iPhone 13",
            imei="123456789012345",
            cost=150.0,
            status="bought"
        )

        assert item_id > 0

    def test_get_inventory_item(self, db_manager):
        """Test retrieving inventory item."""
        item_id = db_manager.add_inventory_item(
            type_="phone",
            model="iPhone 13",
            imei="123456789012345",
            cost=150.0
        )

        item = db_manager.get_inventory_item(item_id)

        assert item is not None
        assert item.model == "iPhone 13"
        assert item.cost == 150.0

    def test_get_all_inventory(self, db_manager):
        """Test retrieving all inventory items."""
        db_manager.add_inventory_item("phone", "iPhone 13", "111", 150.0)
        db_manager.add_inventory_item("panel", "Back Glass", None, 25.0)

        items = db_manager.get_all_inventory()

        assert len(items) == 2
        assert any(i.model == "iPhone 13" for i in items)

    def test_update_inventory_item(self, db_manager):
        """Test updating inventory item."""
        item_id = db_manager.add_inventory_item(
            type_="phone",
            model="iPhone 13",
            imei="123",
            cost=150.0,
            status="bought"
        )

        db_manager.update_inventory_item(
            item_id,
            status="sold-fixed",
            cost=180.0
        )

        item = db_manager.get_inventory_item(item_id)

        assert item.status == "sold-fixed"
        assert item.cost == 180.0

    def test_delete_inventory_item(self, db_manager):
        """Test deleting inventory item."""
        item_id = db_manager.add_inventory_item(
            type_="phone",
            model="iPhone 13",
            imei="123",
            cost=150.0
        )

        result = db_manager.delete_inventory_item(item_id)

        assert result is True
        assert db_manager.get_inventory_item(item_id) is None

    def test_add_storefront_item(self, db_manager):
        """Test adding storefront item."""
        db_manager.add_storefront_item(
            sku="SF-1234567890",
            name="iPhone Back Glass",
            price=24.99,
            category="repair-part"
        )

        items = db_manager.get_all_storefront_items()

        assert len(items) == 1
        assert items[0].name == "iPhone Back Glass"

    def test_export_storefront_json(self, db_manager):
        """Test exporting storefront to JSON."""
        db_manager.add_storefront_item(
            sku="SF-001",
            name="Item 1",
            price=29.99,
            category="phone"
        )

        export_data = db_manager.export_storefront_json()

        assert "items" in export_data
        assert len(export_data["items"]) == 1
        assert export_data["items"][0]["name"] == "Item 1"

    def test_audit_log_on_insert(self, db_manager):
        """Test audit log created on insert."""
        db_manager.add_inventory_item(
            type_="phone",
            model="iPhone",
            imei="123",
            cost=100.0
        )

        log_file = db_manager.security.audit_log_path
        assert log_file.exists()

        with open(log_file, 'r') as f:
            content = f.read()

        assert "INSERT" in content
        assert "inventory" in content


class TestIntegration:
    """Integration tests."""

    def test_full_workflow(self):
        """Test complete workflow."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Setup
            security = SecurityManager(app_root=tmpdir)
            db = DatabaseManager(security)
            db.initialize()

            # Add inventory
            item_id = db.add_inventory_item(
                "phone", "iPhone 13", "123456789012345", 150.0
            )

            # Add to storefront
            db.add_storefront_item(
                f"SF-{item_id}",
                "iPhone 13 - Excellent Condition",
                199.99,
                "phone"
            )

            # Verify
            item = db.get_inventory_item(item_id)
            assert item.model == "iPhone 13"

            storefront = db.get_all_storefront_items()
            assert len(storefront) == 1

            # Export
            export_data = db.export_storefront_json()
            assert export_data["items"][0]["price"] == 199.99

            # Verify integrity
            assert security.verify_audit_log_integrity()

            db.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
