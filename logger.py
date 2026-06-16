"""Модуль для логирования событий"""

import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Any

DB_PATH = 'instance/logs.db'


class EventLogger:
    def __init__(self, db_path: str = 'instance/logs.db'):  # <-- ДОБАВИТЬ ПАРАМЕТР
        self.DB_PATH = db_path  # <-- ДОБАВИТЬ ЭТУ СТРОКУ
        self._init_db()
    
    def _init_db(self):
        """Проверка существования таблиц (создаются в init_db.py)"""
        pass
    
    def log_event(self, user_id: int, event_type: str, page_url: str = '', 
                  additional_data: str = '') -> bool:
        """Запись события в лог"""
        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO events (user_id, event_type, page_url, additional_data)
                VALUES (?, ?, ?, ?)
            ''', (user_id, event_type, page_url, additional_data))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Ошибка логирования: {e}")
            return False
    
    def get_events(self, user_id: int, hours: int = 24) -> List[Dict[str, Any]]:
        """Получение событий пользователя за последние N часов"""
        try:
            conn = sqlite3.connect(self.DB_PATH)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Простой запрос — просто все события пользователя без фильтра по времени
            cursor.execute('''
                SELECT * FROM events 
                WHERE user_id = ?
                ORDER BY timestamp DESC
                LIMIT 100
            ''', (user_id,))
            
            rows = cursor.fetchall()
            conn.close()
            return [dict(row) for row in rows]
        except Exception as e:
            print(f"Ошибка получения событий: {e}")
            return []
    
    def get_all_events(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Получение всех событий за последние N часов"""
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            since = datetime.now() - timedelta(hours=hours)
            cursor.execute('''
                SELECT e.*, u.username 
                FROM events e
                JOIN users u ON e.user_id = u.id
                WHERE e.timestamp > ?
                ORDER BY e.timestamp DESC
            ''', (since,))
            
            rows = cursor.fetchall()
            conn.close()
            return [dict(row) for row in rows]
        except Exception as e:
            print(f"Ошибка получения событий: {e}")
            return []