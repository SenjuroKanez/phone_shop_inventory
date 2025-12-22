from typing import List, Tuple
import db_manager
import logger

def record_sale(item_id: int, quantity_sold: int, sale_price: float, notes: str = "") -> bool:
    try:
        with db_manager._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name, stock_quantity FROM items WHERE id = ?", (item_id,))
            item = cursor.fetchone()
            if not item:
                return False
            
            name, stock = item
            if stock < quantity_sold:
                return False
            
            cursor.execute("""
                INSERT INTO sales (item_id, quantity_sold, sale_price, notes)
                VALUES (?, ?, ?, ?)
            """, (item_id, quantity_sold, sale_price, notes))
            
            cursor.execute("UPDATE items SET stock_quantity = stock_quantity - ? WHERE id = ?", (quantity_sold, item_id))
            conn.commit()
        
        logger.log_action("RECORD_SALE", f"{name} - Qty:{quantity_sold} Price:${sale_price:.2f}")
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

def get_sales_history(limit: int = 50) -> List[Tuple]:
    with db_manager._get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT s.id, i.name, s.quantity_sold, s.sale_price, s.timestamp, s.notes
            FROM sales s
            JOIN items i ON s.item_id = i.id
            ORDER BY s.timestamp DESC
            LIMIT ?
        """, (limit,))
        return cursor.fetchall()