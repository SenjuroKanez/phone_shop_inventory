"""
Main PyQt6 application for RepairManager.
Provides inventory management, storefront, and audit log interfaces.
"""

import sys
import json
from pathlib import Path
from datetime import datetime
from typing import Optional
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTableWidget, QTableWidgetItem, QPushButton, QLineEdit, QComboBox,
    QLabel, QDialog, QFormLayout, QMessageBox, QFileDialog, QTabWidget,
    QHeaderView, QSplitter, QTextEdit, QSpinBox, QDoubleSpinBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QSize, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QIcon, QColor, QFont, QKeySequence
from PyQt6.QtCore import QTimer
import qrcode
from PIL import Image

from repairmanager.core.security import SecurityManager
from repairmanager.core.database import DatabaseManager
from repairmanager.ui.styles import get_stylesheet, get_font_families


class KeyDisplayDialog(QDialog):
    """Display master key and QR code on first run."""

    def __init__(self, key: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("RepairManager - Master Key Setup")
        self.setModal(True)
        self.setMinimumWidth(600)
        self.key = key

        layout = QVBoxLayout()

        # Warning
        warning = QLabel("⚠️ WARNING: Save this key securely. It will never be shown again.")
        warning.setStyleSheet("color: #FF9500; font-weight: bold; padding: 12px;")
        layout.addWidget(warning)

        # Key display
        key_label = QLabel("Master Key (256-bit):")
        key_label.setStyleSheet("font-weight: 600;")
        layout.addWidget(key_label)

        key_text = QTextEdit()
        key_text.setPlainText(key)
        key_text.setReadOnly(True)
        key_text.setMaximumHeight(60)
        layout.addWidget(key_text)

        # QR Code
        qr_label = QLabel("Scan with secure storage app (e.g., 1Password, Vaultwarden):")
        qr_label.setStyleSheet("font-weight: 600; margin-top: 12px;")
        layout.addWidget(qr_label)

        qr = qrcode.QRCode(version=1, box_size=5, border=2)
        qr.add_data(key)
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="black", back_color="white")

        # Convert to PNG and display
        qr_path = Path.home() / ".temp_qr.png"
        qr_img.save(str(qr_path))

        qr_display = QLabel()
        qr_display.setPixmap(qr_img.toqpixmap() if hasattr(qr_img, 'toqpixmap') else
                            self._pil_to_qpixmap(qr_img))
        qr_display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(qr_display)

        # Acknowledge button
        ack_button = QPushButton("I Have Saved My Key Securely")
        ack_button.clicked.connect(self.accept)
        layout.addWidget(ack_button)

        self.setLayout(layout)

    @staticmethod
    def _pil_to_qpixmap(pil_image):
        """Convert PIL image to QPixmap."""
        from PyQt6.QtGui import QPixmap, QImage
        rgb_image = pil_image.convert('RGB')
        data = rgb_image.tobytes()
        image = QImage(data, rgb_image.width, rgb_image.height, QImage.Format.Format_RGB888)
        return QPixmap.fromImage(image)


class InventoryTab(QWidget):
    """Tab for inventory management."""

    def __init__(self, db_manager: DatabaseManager):
        super().__init__()
        self.db = db_manager
        self.init_ui()
        self.load_data()

    def init_ui(self):
        """Initialize inventory tab UI."""
        layout = QVBoxLayout()

        # Header
        header_label = QLabel("Inventory Management")
        header_label.setObjectName("headingLabel")
        layout.addWidget(header_label)

        # Search bar
        search_layout = QHBoxLayout()
        search_input = QLineEdit()
        search_input.setPlaceholderText("Search by model or IMEI...")
        search_input.textChanged.connect(self.filter_table)
        search_layout.addWidget(search_input)
        self.search_input = search_input
        layout.addLayout(search_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["ID", "Type", "Model", "IMEI", "Cost", "Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        layout.addWidget(self.table)

        # Buttons
        button_layout = QHBoxLayout()

        add_button = QPushButton("Add Item")
        add_button.clicked.connect(self.show_add_dialog)
        button_layout.addWidget(add_button)

        edit_button = QPushButton("Edit Selected")
        edit_button.clicked.connect(self.show_edit_dialog)
        button_layout.addWidget(edit_button)

        delete_button = QPushButton("Delete Selected")
        delete_button.setObjectName("dangerButton")
        delete_button.clicked.connect(self.delete_selected)
        button_layout.addWidget(delete_button)

        layout.addLayout(button_layout)

        self.setLayout(layout)

    def load_data(self):
        """Load inventory data into table."""
        self.table.setRowCount(0)
        items = self.db.get_all_inventory()

        for item in items:
            row = self.table.rowCount()
            self.table.insertRow(row)

            self.table.setItem(row, 0, QTableWidgetItem(str(item.id)))
            self.table.setItem(row, 1, QTableWidgetItem(item.type))
            self.table.setItem(row, 2, QTableWidgetItem(item.model))
            self.table.setItem(row, 3, QTableWidgetItem(item.imei or ""))
            self.table.setItem(row, 4, QTableWidgetItem(f"${item.cost:.2f}"))
            self.table.setItem(row, 5, QTableWidgetItem(item.status))

    def filter_table(self, text: str):
        """Filter table by search text."""
        for row in range(self.table.rowCount()):
            match = False
            for col in range(self.table.columnCount()):
                item = self.table.item(row, col)
                if item and text.lower() in item.text().lower():
                    match = True
                    break
            self.table.setRowHidden(row, not match)

    def show_add_dialog(self):
        """Show dialog to add new inventory item."""
        dialog = QDialog(self)
        dialog.setWindowTitle("Add Inventory Item")
        dialog.setMinimumWidth(400)

        form = QFormLayout()

        type_combo = QComboBox()
        type_combo.addItems(["panel", "phone"])
        form.addRow("Type:", type_combo)

        model_input = QLineEdit()
        form.addRow("Model:", model_input)

        imei_input = QLineEdit()
        imei_input.setPlaceholderText("Optional")
        form.addRow("IMEI:", imei_input)

        cost_spin = QDoubleSpinBox()
        cost_spin.setMinimum(0)
        cost_spin.setMaximum(10000)
        cost_spin.setValue(0)
        form.addRow("Cost ($):", cost_spin)

        status_combo = QComboBox()
        status_combo.addItems(["bought", "in-repair", "sold-fixed"])
        form.addRow("Status:", status_combo)

        # Buttons
        button_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("secondaryButton")

        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        form.addRow(button_layout)

        dialog.setLayout(form)

        def save_item():
            if not model_input.text():
                QMessageBox.warning(dialog, "Error", "Model is required")
                return

            self.db.add_inventory_item(
                type_=type_combo.currentText(),
                model=model_input.text(),
                imei=imei_input.text() or None,
                cost=float(cost_spin.value()),
                status=status_combo.currentText()
            )
            self.load_data()
            dialog.accept()

        save_btn.clicked.connect(save_item)
        cancel_btn.clicked.connect(dialog.reject)

        dialog.exec()

    def show_edit_dialog(self):
        """Show dialog to edit selected inventory item."""
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Error", "Please select an item to edit")
            return

        row = selected_rows[0].row()
        item_id = int(self.table.item(row, 0).text())
        item = self.db.get_inventory_item(item_id)

        if not item:
            QMessageBox.warning(self, "Error", "Item not found")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Edit Item #{item_id}")
        dialog.setMinimumWidth(400)

        form = QFormLayout()

        type_combo = QComboBox()
        type_combo.addItems(["panel", "phone"])
        type_combo.setCurrentText(item.type)
        form.addRow("Type:", type_combo)

        model_input = QLineEdit()
        model_input.setText(item.model)
        form.addRow("Model:", model_input)

        imei_input = QLineEdit()
        imei_input.setText(item.imei or "")
        form.addRow("IMEI:", imei_input)

        cost_spin = QDoubleSpinBox()
        cost_spin.setValue(item.cost)
        form.addRow("Cost ($):", cost_spin)

        status_combo = QComboBox()
        status_combo.addItems(["bought", "in-repair", "sold-fixed"])
        status_combo.setCurrentText(item.status)
        form.addRow("Status:", status_combo)

        # Buttons
        button_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("secondaryButton")

        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        form.addRow(button_layout)

        dialog.setLayout(form)

        def save_changes():
            self.db.update_inventory_item(
                item_id,
                type=type_combo.currentText(),
                model=model_input.text(),
                imei=imei_input.text() or None,
                cost=float(cost_spin.value()),
                status=status_combo.currentText()
            )
            self.load_data()
            dialog.accept()

        save_btn.clicked.connect(save_changes)
        cancel_btn.clicked.connect(dialog.reject)

        dialog.exec()

    def delete_selected(self):
        """Delete selected inventory items."""
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Error", "Please select an item to delete")
            return

        reply = QMessageBox.question(
            self, "Confirm Delete",
            "Are you sure? This action is logged and cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            for row in sorted(selected_rows, reverse=True):
                item_id = int(self.table.item(row.row(), 0).text())
                self.db.delete_inventory_item(item_id)

            self.load_data()


class StorefrontTab(QWidget):
    """Tab for storefront management and export."""

    def __init__(self, db_manager: DatabaseManager):
        super().__init__()
        self.db = db_manager
        self.init_ui()
        self.load_data()

    def init_ui(self):
        """Initialize storefront tab UI."""
        layout = QVBoxLayout()

        # Header
        header_label = QLabel("Storefront Management")
        header_label.setObjectName("headingLabel")
        layout.addWidget(header_label)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["SKU", "Name", "Price", "Category"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table)

        # Buttons
        button_layout = QHBoxLayout()

        add_button = QPushButton("Add Item")
        add_button.clicked.connect(self.show_add_dialog)
        button_layout.addWidget(add_button)

        delete_button = QPushButton("Delete Selected")
        delete_button.setObjectName("dangerButton")
        delete_button.clicked.connect(self.delete_selected)
        button_layout.addWidget(delete_button)

        export_button = QPushButton("Export as JSON")
        export_button.clicked.connect(self.export_json)
        button_layout.addWidget(export_button)

        layout.addLayout(button_layout)

        self.setLayout(layout)

    def load_data(self):
        """Load storefront data into table."""
        self.table.setRowCount(0)
        items = self.db.get_all_storefront_items()

        for item in items:
            row = self.table.rowCount()
            self.table.insertRow(row)

            self.table.setItem(row, 0, QTableWidgetItem(item.sku))
            self.table.setItem(row, 1, QTableWidgetItem(item.name))
            self.table.setItem(row, 2, QTableWidgetItem(f"${item.price:.2f}"))
            self.table.setItem(row, 3, QTableWidgetItem(item.category))

    def show_add_dialog(self):
        """Show dialog to add new storefront item."""
        dialog = QDialog(self)
        dialog.setWindowTitle("Add Storefront Item")
        dialog.setMinimumWidth(400)

        form = QFormLayout()

        sku_input = QLineEdit()
        sku_input.setPlaceholderText(f"e.g., SF-{int(datetime.now().timestamp())}")
        form.addRow("SKU:", sku_input)

        name_input = QLineEdit()
        form.addRow("Name:", name_input)

        price_spin = QDoubleSpinBox()
        price_spin.setMinimum(0)
        price_spin.setMaximum(10000)
        form.addRow("Price ($):", price_spin)

        category_combo = QComboBox()
        category_combo.addItems(["phone", "repair-part"])
        form.addRow("Category:", category_combo)

        # Buttons
        button_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("secondaryButton")

        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        form.addRow(button_layout)

        dialog.setLayout(form)

        def save_item():
            if not sku_input.text() or not name_input.text():
                QMessageBox.warning(dialog, "Error", "SKU and Name are required")
                return

            self.db.add_storefront_item(
                sku=sku_input.text(),
                name=name_input.text(),
                price=float(price_spin.value()),
                category=category_combo.currentText()
            )
            self.load_data()
            dialog.accept()

        save_btn.clicked.connect(save_item)
        cancel_btn.clicked.connect(dialog.reject)

        dialog.exec()

    def delete_selected(self):
        """Delete selected storefront items."""
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            QMessageBox.warning(self, "Error", "Please select an item to delete")
            return

        reply = QMessageBox.question(
            self, "Confirm Delete",
            "Are you sure?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            for row in sorted(selected_rows, reverse=True):
                sku = self.table.item(row.row(), 0).text()
                self.db.delete_storefront_item(sku)

            self.load_data()

    def export_json(self):
        """Export storefront to JSON file."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Storefront",
            f"storefront_{int(datetime.now().timestamp())}.json",
            "JSON Files (*.json)"
        )

        if not file_path:
            return

        data = self.db.export_storefront_json()

        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)

        QMessageBox.information(self, "Success", f"Exported to {file_path}")


class LogsTab(QWidget):
    """Tab for viewing audit logs."""

    def __init__(self, security_manager: SecurityManager):
        super().__init__()
        self.security = security_manager
        self.init_ui()
        self.load_logs()

    def init_ui(self):
        """Initialize logs tab UI."""
        layout = QVBoxLayout()

        # Header
        header_label = QLabel("Audit Logs")
        header_label.setObjectName("headingLabel")
        layout.addWidget(header_label)

        # Info
        info_label = QLabel("Showing audit trail. Raw data is encrypted.")
        info_label.setObjectName("secondaryLabel")
        layout.addWidget(info_label)

        # Logs display
        self.logs_text = QTextEdit()
        self.logs_text.setReadOnly(True)
        self.logs_text.setFont(QFont("Courier", 11))
        layout.addWidget(self.logs_text)

        # Buttons
        button_layout = QHBoxLayout()

        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.load_logs)
        button_layout.addWidget(refresh_button)

        verify_button = QPushButton("Verify Integrity")
        verify_button.clicked.connect(self.verify_integrity)
        button_layout.addWidget(verify_button)

        layout.addLayout(button_layout)

        self.setLayout(layout)

    def load_logs(self):
        """Load and display audit logs."""
        log_file = self.security.audit_log_path

        if not log_file.exists():
            self.logs_text.setText("No audit logs yet.")
            return

        with open(log_file, 'r') as f:
            content = f.read()

        self.logs_text.setText(content)

    def verify_integrity(self):
        """Verify audit log integrity."""
        is_valid = self.security.verify_audit_log_integrity()

        if is_valid:
            QMessageBox.information(
                self, "Verification Passed",
                "Audit log integrity verified. No tampering detected."
            )
        else:
            QMessageBox.critical(
                self, "Verification Failed",
                "Audit log has been tampered with!"
            )


class RepairManagerApp(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("RepairManager")
        self.setMinimumSize(1200, 700)

        # Initialize managers
        self.security = SecurityManager()

        # Check tamper protection
        if not self.security.verify_audit_log_integrity():
            QMessageBox.critical(
                self, "SECURITY ALERT",
                "Audit log has been tampered with! Database key is being wiped."
            )
            self.security.wipe_encryption_key()
            sys.exit(1)

        self.db = DatabaseManager(self.security)

        # First run: show master key
        if not self.security.key_file_path.exists():
            key = self.security.generate_master_key()
            key_dialog = KeyDisplayDialog(key, self)
            key_dialog.exec()
            self.security.save_master_key(key)

        # Initialize database
        self.db.initialize()

        # Create UI
        self.init_ui()
        self.apply_styling()

        # Auto-refresh logs
        self.log_refresh_timer = QTimer()
        self.log_refresh_timer.timeout.connect(self.refresh_logs)
        self.log_refresh_timer.start(5000)  # Refresh every 5 seconds

    def init_ui(self):
        """Initialize main UI."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QHBoxLayout()

        # Sidebar
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar_layout = QVBoxLayout()
        sidebar_layout.setSpacing(0)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)

        # App title
        title_label = QLabel("RepairManager")
        title_label.setStyleSheet("font-weight: 700; font-size: 18px; padding: 12px;")
        sidebar_layout.addWidget(title_label)

        # Tabs buttons
        self.tab_widget = QTabWidget()

        inventory_tab = InventoryTab(self.db)
        storefront_tab = StorefrontTab(self.db)
        logs_tab = LogsTab(self.security)
        self.logs_tab = logs_tab

        self.tab_widget.addTab(inventory_tab, "Inventory")
        self.tab_widget.addTab(storefront_tab, "Storefront")
        self.tab_widget.addTab(logs_tab, "Logs")

        layout.addWidget(self.tab_widget)

        central_widget.setLayout(layout)

    def refresh_logs(self):
        """Refresh logs tab."""
        if self.tab_widget.currentIndex() == 2:
            self.logs_tab.load_logs()

    def apply_styling(self):
        """Apply stylesheet to application."""
        stylesheet = get_stylesheet(dark_mode=False)
        self.setStyleSheet(stylesheet)

    def closeEvent(self, event):
        """Clean up on close."""
        self.log_refresh_timer.stop()
        self.db.close()
        event.accept()


def main():
    """Run the application."""
    app = QApplication(sys.argv)

    window = RepairManagerApp()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
