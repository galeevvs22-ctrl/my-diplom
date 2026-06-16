import sqlite3
import os

DB_PATH = 'instance/logs.db'

def init_database():
    """Создание всех таблиц базы данных"""
    
    # Убеждаемся, что папка instance существует
    os.makedirs('instance', exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            is_blocked INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Таблица документов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Таблица событий (логи)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            page_url TEXT,
            additional_data TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # Таблица маппинга водяных знаков
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS watermark_mapping (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            positions TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (doc_id) REFERENCES documents(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # Таблица оценок подозрительности
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS suspicion_scores (
            user_id INTEGER PRIMARY KEY,
            score INTEGER DEFAULT 0,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    
    # Создаём тестового пользователя (пароль: password123)
    cursor.execute('''
        INSERT OR IGNORE INTO users (id, username, password_hash)
        VALUES (1, 'testuser', 'scrypt:32768:8:1$sZ6yK7xVqBmNpLrT$5f8d9e2a1b3c4d5e6f7g8h9i0j1k2l3m4n5o6p7q8r9s0t1u2v3w4x5y6z7A8B')
    ''')
    
    # Создаём тестовый документ
    test_content = """Введение в компьютерную безопасность

Компьютерная безопасность является одной из ключевых областей современной информатики. Ежедневно миллиарды пользователей взаимодействуют с цифровыми системами, и защита их данных становится критически важной задачей.

Основные угрозы включают вредоносное программное обеспечение, фишинговые атаки, перехват трафика и несанкционированный доступ к данным. Для противодействия этим угрозам разрабатываются различные методы защиты.

Цифровые водяные знаки представляют собой технологию встраивания скрытой информации в цифровой контент. Они могут использоваться для защиты авторских прав и отслеживания источников утечек.

Парсинг веб-страниц — это процесс автоматического сбора данных с сайтов. Владельцы контента часто сталкиваются с проблемой незаконного копирования их материалов через парсинг.

Данный документ создан для тестирования системы защиты от кражи контента. Пожалуйста, не копируйте этот текст без разрешения."""
    
    cursor.execute('''
        INSERT OR IGNORE INTO documents (id, title, content)
        VALUES (1, 'Лекция 1: Введение в компьютерную безопасность', ?)
    ''', (test_content,))
    
    conn.commit()
    conn.close()
    print("База данных успешно инициализирована!")

if __name__ == '__main__':
    init_database()