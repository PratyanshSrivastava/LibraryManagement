"""
School Library Book Issue System - Flask Application
Handles student book issuance, tracking, and fine calculation
"""

import os
import re
import smtplib
import secrets
from datetime import datetime, timedelta
from functools import wraps
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Dict, Any, Tuple

import pymysql
import requests
from flask import (
    Flask, render_template, request, session, redirect, url_for, 
    flash, jsonify, g
)
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', secrets.token_hex(32))

# Configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'library_system'),
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}

OPEN_LIBRARY_API = 'https://openlibrary.org/api/books'


# ============================================================================
# Database Helpers
# ============================================================================

def get_db() -> pymysql.Connection:
    """Get database connection with dict cursor."""
    if 'db' not in g:
        g.db = pymysql.connect(**DB_CONFIG)
    return g.db


@app.teardown_appcontext
def close_db(error):
    """Close database connection."""
    db = g.pop('db', None)
    if db is not None:
        db.close()


def query_db(sql: str, args: Tuple = (), one: bool = False) -> Any:
    """Execute SELECT query and return results."""
    db = get_db()
    with db.cursor() as cur:
        cur.execute(sql, args)
        rv = cur.fetchall() if not one else cur.fetchone()
    return rv


def execute_db(sql: str, args: Tuple = ()) -> int:
    """Execute INSERT/UPDATE/DELETE and commit."""
    db = get_db()
    with db.cursor() as cur:
        cur.execute(sql, args)
    db.commit()
    return cur.lastrowid


def get_config(key: str) -> Optional[str]:
    """Fetch configuration value by key."""
    result = query_db(
        'SELECT value FROM configuration WHERE `key` = %s',
        (key,),
        one=True
    )
    return result['value'] if result else None


def set_config(key: str, value: str, type_: str = 'string') -> None:
    """Update or insert configuration."""
    existing = query_db(
        'SELECT id FROM configuration WHERE `key` = %s',
        (key,),
        one=True
    )
    if existing:
        execute_db(
            'UPDATE configuration SET value = %s, `type` = %s, updated_at = NOW() WHERE `key` = %s',
            (value, type_, key)
        )
    else:
        execute_db(
            'INSERT INTO configuration (`key`, value, `type`) VALUES (%s, %s, %s)',
            (key, value, type_)
        )


def admin_exists() -> bool:
    """Check if any admin user exists."""
    result = query_db('SELECT COUNT(*) as count FROM admin_users')
    return result[0]['count'] > 0 if result else False


def create_admin(username: str, password: str) -> None:
    """Create default admin user."""
    password_hash = generate_password_hash(password)
    execute_db(
        'INSERT INTO admin_users (username, password_hash) VALUES (%s, %s)',
        (username, password_hash)
    )


def authenticate_admin(username: str, password: str) -> Optional[Dict]:
    """Authenticate admin using credentials stored in configuration table."""
    stored_username = get_config('admin_username')
    stored_password = get_config('admin_password')

    # If not configured yet, deny login
    if not stored_username or not stored_password:
        return None

    if username == stored_username and stored_password == password:
        return {
            "id": 1,
            "username": stored_username
        }
    return None


# ============================================================================
# Email Helper
# ============================================================================

def send_email(subject: str, body: str, to_addr: Optional[str] = None) -> bool:
    """Send email notification if enabled."""
    try:
        email_enabled = get_config('email_enabled')
        if email_enabled != '1':
            return False

        smtp_host = get_config('smtp_host')
        smtp_port = int(get_config('smtp_port') or '587')
        smtp_user = get_config('smtp_user')
        smtp_pass = get_config('smtp_password')
        email_to = to_addr or get_config('email_to')

        if not all([smtp_host, smtp_user, smtp_pass, email_to]):
            return False

        msg = MIMEMultipart()
        msg['From'] = smtp_user
        msg['To'] = email_to
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.send_message(msg)

        return True
    except Exception as e:
        print(f'Email send error: {e}')
        return False


# ============================================================================
# Authentication Decorator
# ============================================================================

def login_required(f):
    """Decorator to require login."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            flash('Please log in first.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


# ============================================================================
# Open Library API Helper
# ============================================================================

def fetch_book_by_isbn(isbn: str) -> Optional[Dict[str, str]]:
    """Fetch book metadata from Open Library API."""
    try:
        isbn = re.sub(r'\D', '', isbn)  # Remove non-digits
        if not isbn:
            return None

        url = OPEN_LIBRARY_API
        params = {
            'bibkeys': f'ISBN:{isbn}',
            'format': 'json',
            'jscmd': 'data'
        }

        response = requests.get(url, params=params, timeout=5)
        response.raise_for_status()
        data = response.json()

        if not data:
            return None

        key = list(data.keys())[0]
        book = data[key]

        return {
            'title': book.get('title', ''),
            'author': book.get('authors', [{}])[0].get('name', '') if book.get('authors') else '',
            'publisher': book.get('publishers', [{}])[0].get('name', '') if book.get('publishers') else '',
        }
    except Exception as e:
        print(f'Open Library API error: {e}')
        return None


# ============================================================================
# Routes - Authentication
# ============================================================================

@app.route('/', methods=['GET', 'POST'])
def login():

    

    if 'admin_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash('Username and password required.', 'error')
            return render_template('index.html')

        user = authenticate_admin(username, password)
        if user:
            session['admin_id'] = user['id']
            session['username'] = user['username']
            flash(f'Welcome, {username}!', 'success')
            return redirect(url_for('dashboard'))

        flash('Invalid username or password.', 'error')

    return render_template('index.html')


@app.route('/logout')
def logout():
    """Admin logout."""
    session.clear()
    flash('Logged out successfully.', 'success')
    return redirect(url_for('login'))


# ============================================================================
# Routes - Dashboard
# ============================================================================

@app.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard with action tabs."""
    return render_template('dashboard.html')


# ============================================================================
# Routes - Issue Book (Multi-step)
# ============================================================================

@app.route('/issue-step1', methods=['GET', 'POST'])
@login_required
def issue_step1():
    """Step 1: Enter admission number and ISBN."""
    if request.method == 'POST':
        addm_no = request.form.get('addm_no', '').strip()
        isbn_no = request.form.get('isbn_no', '').strip()

        if not addm_no or not isbn_no:
            flash('Admission number and ISBN required.', 'error')
            return render_template('issue_step1.html')

        # Fetch student
        student = query_db(
            'SELECT * FROM students WHERE addm_no = %s',
            (addm_no,),
            one=True
        )

        if not student:
            flash(f'Student with admission number {addm_no} not found.', 'error')
            return render_template('issue_step1.html')

        # Fetch book metadata
        book = fetch_book_by_isbn(isbn_no)

        session['issue_data'] = {
            'addm_no': addm_no,
            'isbn_no': isbn_no,
            'student': student,
            'book': book
        }

        return redirect(url_for('issue_confirm'))

    return render_template('issue_step1.html')


@app.route('/issue-confirm', methods=['GET', 'POST'])
@login_required
def issue_confirm():
    """Step 2: Confirm issue details and book metadata."""
    issue_data = session.get('issue_data')
    if not issue_data:
        flash('Session expired. Please start again.', 'error')
        return redirect(url_for('issue_step1'))

    if request.method == 'POST':
        addm_no = issue_data['addm_no']
        isbn_no = issue_data['isbn_no']
        title = request.form.get('book_title', '').strip()
        author = request.form.get('book_author', '').strip()
        publisher = request.form.get('book_publisher', '').strip()

        if not title:
            flash('Book title is required.', 'error')
            return render_template('issue_confirm.html', **issue_data)

        default_days = int(get_config('default_loan_days') or '14')
        due_date = datetime.now() + timedelta(days=default_days)

        try:
# CORRECT (uses return_date)
            execute_db(
                '''INSERT INTO issued_books 
                (addm_no, isbn_no, book_title, book_author, book_publisher, 
                    issue_date, due_date, status)
                VALUES (%s, %s, %s, %s, %s, NOW(), %s, 'issued')''',
                (addm_no, isbn_no, title, author, publisher, due_date)
            )


            session.pop('issue_data', None)
            flash(f'Book "{title}" issued to {issue_data["student"]["fullname"]}.', 'success')

            # Send email notification
            student_name = issue_data['student']['fullname']
            email_body = f'''Book Issued
Student: {student_name}
Book: {title}
ISBN: {isbn_no}
Due Date: {due_date.strftime('%Y-%m-%d')}
            '''
            send_email('Book Issued Notification', email_body)

            return redirect(url_for('issued_books'))
        except Exception as e:
            flash(f'Error issuing book: {str(e)}', 'error')

    return render_template('issue_confirm.html', **issue_data)


# ============================================================================
# Routes - Issued Books List
# ============================================================================

@app.route('/issued-books')
@login_required
def issued_books():
    """List issued books with filtering and pagination."""
    status_filter = request.args.get('status', 'all')
    page = request.args.get('page', 1, type=int)
    per_page = 20

    query_sql = 'SELECT * FROM issued_books WHERE 1=1'
    query_params = []

    # Status filter
    if status_filter == 'returned':
        query_sql += ' AND status = %s'
        query_params.append('returned')
    elif status_filter == 'overdue':
        query_sql += ' AND status = %s AND return_date < NOW()'
        query_params.append('issued')
    elif status_filter == 'fined':
        query_sql += ' AND fine_rs > 0'

    # Count total
    count_result = query_db(
        f'SELECT COUNT(*) as total FROM ({query_sql}) as subquery',
        tuple(query_params),
        one=True
    )
    total = count_result['total'] if count_result else 0
    total_pages = (total + per_page - 1) // per_page

    # Paginate
    offset = (page - 1) * per_page
    query_sql += f' ORDER BY issue_date DESC LIMIT {per_page} OFFSET {offset}'

    books = query_db(query_sql, tuple(query_params))

    # Calculate fine for each
# Calculate fine for each book SAFELY
    fine_per_day = float(get_config('fine_per_day') or '5')
    for book in books:
        book['calculated_fine'] = 0
        book['days_late'] = 0
        
        # Only check overdue if status is 'issued' AND due_date exists
        if (book['status'] == 'issued' and 
            book.get('due_date') and 
            book.get('return_date')):
            
            due_date = datetime.fromisoformat(book['due_date'].replace('Z', '+00:00') 
                                            if isinstance(book['due_date'], str) 
                                            else book['due_date'])
            
            if due_date < datetime.now():
                days_late = (datetime.now() - due_date).days
                book['calculated_fine'] = days_late * fine_per_day
                book['days_late'] = days_late
                book['status'] = 'overdue'

    return render_template(
        'issued.html',
        books=books,
        status_filter=status_filter,
        page=page,
        total_pages=total_pages,
        total=total
    )


# ============================================================================
# Routes - Extend Due Date
# ============================================================================

@app.route('/extend/<int:book_id>', methods=['GET', 'POST'])
@login_required
def extend_book(book_id: int):
    """Extend due date for issued book."""
    book = query_db(
        'SELECT * FROM issued_books WHERE id = %s',
        (book_id,),
        one=True
    )

    if not book:
        flash('Book record not found.', 'error')
        return redirect(url_for('issued_books'))

    if request.method == 'POST':
        extension_days = request.form.get('extension_days', type=int)

        if not extension_days or extension_days < 1 or extension_days > 30:
            flash('Extension must be between 1 and 30 days.', 'error')
            return render_template('extend.html', book=book)

        old_due = book['return_date']
        new_due = old_due + timedelta(days=extension_days)

        try:
            execute_db(
                'UPDATE issued_books SET return_date = %s, extended_date = NOW() WHERE id = %s',
                (new_due, book_id)
            )

            execute_db(
                '''INSERT INTO extension_history 
                   (issued_book_id, old_due_date, new_due_date, extended_by, extension_date)
                   VALUES (%s, %s, %s, %s, NOW())''',
                (book_id, old_due, new_due, extension_days)
            )

            flash(f'Due date extended to {new_due.strftime("%Y-%m-%d")}.', 'success')

            # Send email notification
            student = query_db(
                'SELECT fullname FROM students WHERE addm_no = %s',
                (book['addm_no'],),
                one=True
            )
            if student:
                email_body = f'''Book Loan Extended
Student: {student['fullname']}
Book: {book['book_title']}
New Due Date: {new_due.strftime('%Y-%m-%d')}
Extension Days: {extension_days}
                '''
                send_email('Book Extension Notification', email_body)

            return redirect(url_for('issued_books'))
        except Exception as e:
            flash(f'Error extending due date: {str(e)}', 'error')

    return render_template('extend.html', book=book)


@app.route('/return-book/<int:book_id>', methods=['POST'])
@login_required
def return_book(book_id: int):
    """Mark book as returned."""
    book = query_db(
        'SELECT * FROM issued_books WHERE id = %s',
        (book_id,),
        one=True
    )

    if not book:
        flash('Book record not found.', 'error')
        return redirect(url_for('issued_books'))

    try:
        execute_db(
            'UPDATE issued_books SET status = %s, return_confirmed_date = NOW() WHERE id = %s',
            ('returned', book_id)
        )
        flash('Book marked as returned.', 'success')
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')

    return redirect(url_for('issued_books'))


# ============================================================================
# Routes - Settings
# ============================================================================

@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    """Admin settings page."""
    config = {}
    for key in ['fine_per_day', 'default_loan_days', 'email_enabled', 
                'email_to', 'smtp_host', 'smtp_port', 'smtp_user']:
        config[key] = get_config(key)

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'update_config':
            fine_per_day = request.form.get('fine_per_day', '5')
            loan_days = request.form.get('default_loan_days', '14')
            email_enabled = '1' if request.form.get('email_enabled') else '0'
            email_to = request.form.get('email_to', 'admin@example.com')
            smtp_host = request.form.get('smtp_host', '')
            smtp_port = request.form.get('smtp_port', '587')
            smtp_user = request.form.get('smtp_user', '')
            smtp_pass = request.form.get('smtp_password', '')

            try:
                set_config('fine_per_day', fine_per_day, 'int')
                set_config('default_loan_days', loan_days, 'int')
                set_config('email_enabled', email_enabled, 'bool')
                set_config('email_to', email_to, 'string')
                set_config('smtp_host', smtp_host, 'string')
                set_config('smtp_port', smtp_port, 'int')
                set_config('smtp_user', smtp_user, 'string')
                if smtp_pass:
                    set_config('smtp_password', smtp_pass, 'string')

                flash('Configuration updated.', 'success')
                return redirect(url_for('settings'))
            except Exception as e:
                flash(f'Error updating config: {str(e)}', 'error')

        elif action == 'change_password':
            old_password = request.form.get('old_password', '')
            new_password = request.form.get('new_password', '')
            confirm_password = request.form.get('confirm_password', '')

            if not all([old_password, new_password, confirm_password]):
                flash('All password fields required.', 'error')
                return render_template('settings.html', config=config)

            if new_password != confirm_password:
                flash('New passwords do not match.', 'error')
                return render_template('settings.html', config=config)

            if len(new_password) < 6:
                flash('Password must be at least 6 characters.', 'error')
                return render_template('settings.html', config=config)

            # Get current plain password from configuration
            current_password = get_config('admin_password')
            if current_password is None or current_password != old_password:
                flash('Current password is incorrect.', 'error')
                return render_template('settings.html', config=config)

            # Save new plain password into configuration
            set_config('admin_password', new_password, 'string')

            flash('Password changed successfully.', 'success')
            return redirect(url_for('settings'))


    return render_template('settings.html', config=config)


# ============================================================================
# Error Handlers
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return render_template('error.html', code=404, message='Page not found'), 404


@app.errorhandler(500)
def server_error(error):
    """Handle 500 errors."""
    return render_template('error.html', code=500, message='Internal server error'), 500


# ============================================================================
# Context Processors
# ============================================================================

@app.context_processor
def inject_config():
    """Inject configuration into all templates."""
    return {
        'app_name': 'Library Book Issue System',
        'current_year': datetime.now().year
    }


# ============================================================================
# Initialization
# ============================================================================

def init_app():
    """Initialize application with default admin."""
    try:
        db = pymysql.connect(**DB_CONFIG)
        
        # Create admin if none exists
        with db.cursor() as cur:
            cur.execute('SELECT COUNT(*) as count FROM admin_users')
            result = cur.fetchone()
            if result['count'] == 0:
                admin_user = os.getenv('ADMIN_USERNAME', 'admin')
                admin_pass = os.getenv('ADMIN_PASSWORD', 'password123')
                password_hash = generate_password_hash(admin_pass)
                cur.execute(
                    'INSERT INTO admin_users (username, password_hash) VALUES (%s, %s)',
                    (admin_user, password_hash)
                )
        db.commit()
        db.close()
        print(f'✓ Admin user initialized (username: {admin_user})')
    except Exception as e:
        print(f'⚠ Init warning: {e}')


if __name__ == '__main__':
    init_app()
    app.run(host='0.0.0.0', port=5000, debug=False)