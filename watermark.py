"""Модуль для внедрения и извлечения невидимых цифровых водяных знаков"""

import sqlite3
from typing import Optional, List, Tuple

DB_PATH = 'instance/logs.db'


def user_id_to_bits(user_id: int, bits: int = 32) -> str:
    """Преобразование user_id в битовую строку фиксированной длины"""
    binary_str = bin(user_id)[2:]  # убираем префикс '0b'
    return binary_str.zfill(bits)


def bits_to_user_id(bits_str: str) -> int:
    """Преобразование битовой строки обратно в user_id"""
    return int(bits_str, 2)


def find_suitable_positions(text: str, num_positions: int) -> List[int]:
    """Поиск позиций пробелов для встраивания битов"""
    positions = []
    for i, char in enumerate(text):
        # Обычный пробел, табуляция, перевод строки или неразрывный пробел
        if char in (' ', '\t', '\n', '\u00A0'):
            positions.append(i)
        if len(positions) >= num_positions:
            break
    return positions


def embed_watermark(text: str, user_id: int, doc_id: int) -> str:
    print(f"=== ВНЕДРЕНИЕ ВОДЯНОГО ЗНАКА ===")
    print(f"user_id={user_id}, doc_id={doc_id}")
    
    bits = user_id_to_bits(user_id)
    print(f"Биты: {bits[:16]}... (всего {len(bits)})")
    
    positions = find_suitable_positions(text, len(bits))
    print(f"Найдено позиций пробелов: {len(positions)}")
    
    if not positions:
        print("Нет пробелов для встраивания!")
        return text
    
    text_chars = list(text)
    replaced_count = 0
    
    for i, pos in enumerate(positions):
        if bits[i] == '1':
            if text_chars[pos] == ' ':
                text_chars[pos] = '\u00A0'
                replaced_count += 1
                print(f"  Позиция {pos}: замена пробела на неразрывный (бит=1)")
            else:
                print(f"  Позиция {pos}: символ '{text_chars[pos]}' не пробел")
        else:
            print(f"  Позиция {pos}: пропуск (бит=0)")
    
    print(f"Заменено пробелов: {replaced_count}")
    
    # Сохраняем маппинг
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO watermark_mapping (doc_id, user_id, positions, created_at)
            VALUES (?, ?, ?, datetime('now'))
        ''', (doc_id, user_id, ','.join(map(str, positions))))
        conn.commit()
        conn.close()
        print(f"Маппинг сохранён: {len(positions)} позиций")
    except Exception as e:
        print(f"Ошибка сохранения маппинга: {e}")
    
    result = ''.join(text_chars)
    print(f"=== ВНЕДРЕНИЕ ЗАВЕРШЕНО ===")
    return result


def extract_watermark(text: str, doc_id: int) -> Optional[int]:
    """Извлечение user_id из текста по сохранённому маппингу"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT user_id, positions FROM watermark_mapping 
            WHERE doc_id = ? ORDER BY created_at DESC LIMIT 1
        ''', (doc_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            print(f"DEBUG: Маппинг не найден для doc_id {doc_id}")
            return None
        
        user_id, positions_str = result
        positions = [int(p) for p in positions_str.split(',')]
        
        # 🔧 ВОТ ЭТА СТРОКА — заменяем &nbsp; на неразрывный пробел
        text = text.replace('&nbsp;', '\u00A0')
        
        bits_extracted = []
        for pos in positions[:32]:
            if pos < len(text):
                if text[pos] == '\u00A0':
                    bits_extracted.append('1')
                else:
                    bits_extracted.append('0')
            else:
                bits_extracted.append('0')
        
        bits_str = ''.join(bits_extracted)
        extracted_user_id = bits_to_user_id(bits_str)
        
        return extracted_user_id if extracted_user_id == user_id else None
        
    except Exception as e:
        print(f"Ошибка извлечения водяного знака: {e}")
        return None