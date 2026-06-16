"""Модуль анализа подозрительной активности пользователей"""

import sqlite3
from logger import EventLogger
from typing import Tuple, Dict, List

DB_PATH = 'instance/logs.db'


class SuspicionAnalyzer:
    def __init__(self):
        self.logger = EventLogger()
        # Веса событий
        self.event_weights = {
            'copy_attempt': 1,
            'large_selection': 2,
            'rapid_exit': 3,
            'countermeasure_applied': 0
        }
        self.suspicion_threshold = 5  # порог подозрительности
        self.analysis_hours = 0.1       # анализируем за последний час
    
    def compute_score(self, user_id: int) -> int:
        """Вычисление суммы баллов подозрительности для пользователя"""
        events = self.logger.get_events(user_id, self.analysis_hours)
        score = 0
        copy_count = 0
        
        print(f"DEBUG: Найдено событий для user {user_id}: {len(events)}")  # ДОБАВИТЬ
        
        for event in events:
            event_type = event['event_type']
            print(f"DEBUG: Событие: {event_type}")  # ДОБАВИТЬ
            if event_type in self.event_weights:
                score += self.event_weights[event_type]
                if event_type == 'copy_attempt':
                    copy_count += 1
        
        print(f"DEBUG: Итоговый score: {score}, copy_count: {copy_count}")  # ДОБАВИТЬ
        
        if copy_count >= 5:
            score += 3
        elif copy_count >= 3:
            score += 1
        
        print(f"DEBUG: Score после бонуса: {score}")  # ДОБАВИТЬ
        return score
    
    def is_suspicious(self, user_id: int) -> Tuple[bool, int]:
        """Проверка, является ли пользователь подозрительным"""
        score = self.compute_score(user_id)
        return score >= self.suspicion_threshold, score
    
    def get_user_scores(self) -> List[Dict]:
        """Получение оценок подозрительности для всех пользователей"""
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT u.id, u.username, u.is_blocked
                FROM users u
            ''')
            
            users = cursor.fetchall()
            conn.close()
            
            results = []
            for user in users:
                score = self.compute_score(user['id'])
                results.append({
                    'user_id': user['id'],
                    'username': user['username'],
                    'score': score,
                    'is_blocked': user['is_blocked'],
                    'is_suspicious': score >= self.suspicion_threshold
                })
            
            return sorted(results, key=lambda x: x['score'], reverse=True)
            
        except Exception as e:
            print(f"Ошибка получения оценок: {e}")
            return []