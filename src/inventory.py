from typing import List, Tuple
import db_manager
import logger

def add_item(name: str, category: str, stock_quantity: int, purchase_price: float, selling_price: float, description: str = "") -> bool:
    try:
        with db_manager._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO items (name, category, stock_quantity, purchase_price, selling_price, description)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (name, category, stock_quantity, purchase_price, selling_price, description))
            conn.commit()
        logger.log_action("ADD_ITEM", f"{name} ({category}) - Qty: {stock_quantity}")
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def update_stock(item_id: int, quantity_change: int, notes: str = "") -> bool:
    try:
        with db_manager._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM items WHERE id = ?", (item_id,))
            item = cursor.fetchone()
            if not item:
                return False
            
            cursor.execute("""
                UPDATE items SET stock_quantity = stock_quantity + ?
                WHERE id = ?
            """, (quantity_change, item_id))
            conn.commit()
        
        logger.log_action("UPDATE_STOCK", f"ID:{item_id} '{item[0]}' Change:{quantity_change} Notes:{notes}")
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def get_all_items() -> List[Tuple]:
    with db_manager._get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, name, category, stock_quantity, purchase_price, selling_price, description
            FROM items ORDER BY category, name
        """)
        return cursor.fetchall()

def get_low_stock_items(threshold: int = 5) -> List[Tuple]:
    with db_manager._get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, stock_quantity FROM items WHERE stock_quantity < ? ORDER BY stock_quantity", (threshold,))
        return cursor.fetchall()

def get_item_by_id(item_id: int) -> Tuple:
    with db_manager._get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM items WHERE id = ?", (item_id,))
        return cursor.fetchone()