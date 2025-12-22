from typing import List, Tuple
import db_manager

def log_action(action: str, details: str):
    with db_manager._get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("INSERT INTO logs (action, details) VALUES (?, ?)", (action, details))
        conn.commit()

def get_logs(limit: int = 100) -> List[Tuple]:
    with db_manager._get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, action, timestamp, details FROM logs ORDER BY timestamp DESC LIMIT ?", (limit,))
        return cursor.fetchall()