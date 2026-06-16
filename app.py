"""Главный модуль веб-приложения с регистрацией и загрузкой файлов"""

import sqlite3
import os
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, abort

from watermark import embed_watermark, extract_watermark
from logger import EventLogger
from analyzer import SuspicionAnalyzer

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'

# Конфигурация загрузки файлов
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'txt'}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

DB_PATH = 'instance/logs.db'

# Инициализация модулей
logger = EventLogger()
analyzer = SuspicionAnalyzer()


def get_db():
    """Получение соединения с базой данных"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_additional_tables():
    """Создание дополнительных таблиц (если не существуют)"""
    conn = get_db()
    # Добавляем колонку user_id в таблицу documents (если её нет)
    try:
        conn.execute("ALTER TABLE documents ADD COLUMN user_id INTEGER DEFAULT 1")
        conn.execute("ALTER TABLE documents ADD COLUMN is_public INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass  # колонка уже существует
    conn.commit()
    conn.close()


init_additional_tables()


def login_required(f):
    """Декоратор для проверки авторизации"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """Декоратор для проверки прав администратора"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('user_id') != 1:
            return "Доступ запрещён", 403
        return f(*args, **kwargs)
    return decorated_function


def allowed_file(filename):
    """Проверка разрешённого расширения файла"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_user_by_id(user_id):
    """Получение пользователя по ID"""
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    return user


def get_user_by_username(username):
    """Получение пользователя по имени"""
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    conn.close()
    return user


def create_user(username, password):
    """Создание нового пользователя"""
    password_hash = generate_password_hash(password)
    conn = get_db()
    try:
        conn.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)', 
                    (username, password_hash))
        conn.commit()
        user_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
        conn.close()
        return user_id
    except sqlite3.IntegrityError:
        conn.close()
        return None


def get_documents_by_user(user_id):
    """Получение документов пользователя (свои + публичные)"""
    conn = get_db()
    docs = conn.execute('''
        SELECT * FROM documents 
        WHERE user_id = ? OR is_public = 1
        ORDER BY id DESC
    ''', (user_id,)).fetchall()
    conn.close()
    return docs


def get_document_by_id_and_user(doc_id, user_id):
    """Получение документа по ID и проверка доступа"""
    conn = get_db()
    doc = conn.execute('''
        SELECT * FROM documents 
        WHERE id = ? AND (user_id = ? OR is_public = 1)
    ''', (doc_id, user_id)).fetchone()
    conn.close()
    return doc


def add_document(title, content, user_id, is_public=0):
    """Добавление нового документа"""
    conn = get_db()
    cursor = conn.execute('''
        INSERT INTO documents (title, content, user_id, is_public, created_at)
        VALUES (?, ?, ?, ?, datetime('now'))
    ''', (title, content, user_id, is_public))
    conn.commit()
    doc_id = cursor.lastrowid
    conn.close()
    return doc_id


def delete_document(doc_id, user_id):
    """Удаление документа (только свой)"""
    conn = get_db()
    conn.execute('DELETE FROM documents WHERE id = ? AND user_id = ?', (doc_id, user_id))
    conn.commit()
    conn.close()


# ==================== МАРШРУТЫ ====================

@app.route('/')
@login_required
def index():
    """Главная страница со списком документов"""
    user_id = session.get('user_id')
    documents = get_documents_by_user(user_id)
    return render_template('index.html', documents=documents)


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Страница входа"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = get_user_by_username(username)
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['is_admin'] = (user['id'] == 1)
            return redirect(url_for('index'))
        else:
            return render_template('login.html', error='Неверное имя пользователя или пароль')
    
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Страница регистрации"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # Проверки
        if not username or not password:
            return render_template('register.html', error='Заполните все поля')
        
        if password != confirm_password:
            return render_template('register.html', error='Пароли не совпадают')
        
        if len(password) < 4:
            return render_template('register.html', error='Пароль должен быть не менее 4 символов')
        
        # Создание пользователя
        user_id = create_user(username, password)
        
        if user_id:
            # Автоматический вход после регистрации
            session['user_id'] = user_id
            session['username'] = username
            session['is_admin'] = (user_id == 1)
            return redirect(url_for('index'))
        else:
            return render_template('register.html', error='Пользователь с таким именем уже существует')
    
    return render_template('register.html')


@app.route('/logout')
def logout():
    """Выход из системы"""
    session.clear()
    return redirect(url_for('login'))


@app.route('/document/<int:doc_id>')
@login_required
def view_document(doc_id):
    """Страница просмотра документа с защитой"""
    user_id = session.get('user_id')
    
    # Получение документа с проверкой доступа
    doc = get_document_by_id_and_user(doc_id, user_id)
    if not doc:
        abort(404)
    
    # Проверка подозрительности
    is_suspicious, suspicion_score = analyzer.is_suspicious(user_id)
    
    # Внедрение водяного знака
    protected_content = embed_watermark(doc['content'], user_id, doc_id)
    
    # Если пользователь подозрительный, ограничиваем выдачу
    if is_suspicious:
        original_length = len(protected_content)
        protected_content = protected_content[:int(original_length * 0.1)]
        protected_content += f"\n\n[ДОСТУП ОГРАНИЧЕН: Обнаружена подозрительная активность. Для получения полного текста обратитесь к администратору.]"
        logger.log_event(user_id, 'countermeasure_applied', f'/document/{doc_id}')
    
    return render_template('document.html',
                          title=doc['title'],
                          content=protected_content,
                          suspicion_score=suspicion_score,
                          is_suspicious=is_suspicious,
                          doc_id=doc_id,
                          is_owner=(doc['user_id'] == user_id))


@app.route('/document/add', methods=['GET', 'POST'])
@login_required
def add_document_route():
    """Добавление нового документа (текстом или файлом)"""
    user_id = session.get('user_id')
    
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        is_public = 1 if request.form.get('is_public') else 0
        
        # Проверка на загрузку файла
        file = request.files.get('file')
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            content = file.read().decode('utf-8')
            if not title:
                title = filename.rsplit('.', 1)[0]
        
        if not title:
            return render_template('add_document.html', error='Введите название документа')
        
        if not content:
            return render_template('add_document.html', error='Введите текст документа или загрузите файл')
        
        doc_id = add_document(title, content, user_id, is_public)
        return redirect(url_for('view_document', doc_id=doc_id))
    
    return render_template('add_document.html')


@app.route('/document/<int:doc_id>/delete', methods=['POST'])
@login_required
def delete_document_route(doc_id):
    """Удаление документа"""
    user_id = session.get('user_id')
    delete_document(doc_id, user_id)
    return redirect(url_for('index'))


@app.route('/log_event', methods=['POST'])
@login_required
def log_event():
    """API для логирования событий с клиента"""
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'unauthorized'}), 401
    
    data = request.json
    event_type = data.get('event_type')
    page_url = data.get('page_url', '')
    additional_data = data.get('additional_data', '')
    
    if isinstance(additional_data, dict):
        import json
        additional_data = json.dumps(additional_data)
    
    success = logger.log_event(user_id, event_type, page_url, additional_data)
    return jsonify({'status': 'ok' if success else 'error'})


@app.route('/admin/logs')
@login_required
@admin_required
def admin_logs():
    """Страница администратора: просмотр логов"""
    events = logger.get_all_events(hours=24)
    return render_template('admin_logs.html', events=events)


@app.route('/admin/analyze')
@login_required
@admin_required
def admin_analyze():
    """Страница администратора: анализ подозрительных пользователей"""
    scores = analyzer.get_user_scores()
    return render_template('admin_analyze.html', scores=scores, threshold=analyzer.suspicion_threshold)


@app.route('/admin/extract', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_extract():
    """Страница для извлечения водяного знака из подозрительного текста"""
    result = None
    if request.method == 'POST':
        suspicious_text = request.form.get('suspicious_text', '')
        doc_id = request.form.get('doc_id', type=int)
        
        if suspicious_text and doc_id:
            extracted_user_id = extract_watermark(suspicious_text, doc_id)
            if extracted_user_id:
                user = get_user_by_id(extracted_user_id)
                username = user['username'] if user else f"ID {extracted_user_id}"
                result = f"✅ Водяной знак извлечён! Пользователь: {username} (ID: {extracted_user_id})"
            else:
                result = "❌ Не удалось извлечь водяной знак. Возможно, текст был изменён."
    
    documents = get_documents_by_user(1)  # админ видит все документы
    return render_template('admin_extract.html', result=result, documents=documents)


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)