"""
Веб-панель администраторов.
- Владелец: тег OWNER, видит заявки и одобряет/отклоняет их
- Администраторы: регистрируются через форму, ждут одобрения
- Вход через email + пароль
"""
import os
import sys
import json
import sqlite3
import time
from datetime import datetime
from functools import wraps
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, jsonify, send_file
)
from werkzeug.security import generate_password_hash, check_password_hash

from checker.db.database import init_db, get_history, get_scan_by_id, get_stats
from checker.reports.report_generator import generate_html, generate_txt

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = os.environ.get("SECRET_KEY", "anticheat-blood-secret-2024")
app.config["PERMANENT_SESSION_LIFETIME"] = 30 * 24 * 3600  # 30 дней

# ─── База данных пользователей ────────────────────────────────────────────────
USERS_DB = Path(__file__).parent.parent / "data" / "users.db"


def get_users_conn():
    USERS_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(USERS_DB))
    conn.row_factory = sqlite3.Row
    return conn


def init_users_db():
    with get_users_conn() as conn:
        # Зарегистрированные администраторы
        conn.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                email      TEXT    NOT NULL UNIQUE,
                username   TEXT    NOT NULL,
                password   TEXT    NOT NULL,
                role       TEXT    NOT NULL DEFAULT 'admin',
                created_at REAL    NOT NULL
            )
        """)
        # Заявки на регистрацию (ожидают одобрения)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pending_admins (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                email      TEXT    NOT NULL UNIQUE,
                username   TEXT    NOT NULL,
                password   TEXT    NOT NULL,
                reason     TEXT    NOT NULL DEFAULT '',
                created_at REAL    NOT NULL,
                status     TEXT    NOT NULL DEFAULT 'pending'
            )
        """)
        conn.commit()

    # Создаём владельца по умолчанию если его нет
    _ensure_owner()


def _ensure_owner():
    """Создаёт аккаунт владельца если он ещё не существует."""
    with get_users_conn() as conn:
        row = conn.execute(
            "SELECT id FROM admins WHERE role='owner' LIMIT 1"
        ).fetchone()
        if not row:
            conn.execute("""
                INSERT INTO admins (email, username, password, role, created_at)
                VALUES (?, ?, ?, 'owner', ?)
            """, (
                "owner@anticheat.local",
                "OWNER",
                generate_password_hash("owner1234"),
                time.time()
            ))
            conn.commit()
            print("=" * 50)
            print("Создан аккаунт владельца:")
            print("  Email:    owner@anticheat.local")
            print("  Пароль:   owner1234")
            print("  Смените пароль после первого входа!")
            print("=" * 50)


# ─── Хелперы аутентификации ───────────────────────────────────────────────────

def get_current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    with get_users_conn() as conn:
        return conn.execute(
            "SELECT * FROM admins WHERE id=?", (uid,)
        ).fetchone()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def owner_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user or user["role"] != "owner":
            flash("Доступ только для владельца", "error")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated


# ─── Маршруты: авторизация ────────────────────────────────────────────────────

@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "on"
        with get_users_conn() as conn:
            user = conn.execute(
                "SELECT * FROM admins WHERE email=?", (email,)
            ).fetchone()
        if user and check_password_hash(user["password"], password):
            session.permanent = remember  # если галочка — сессия живёт 30 дней
            session["user_id"] = user["id"]
            session["role"]    = user["role"]
            return redirect(url_for("dashboard"))
        flash("Неверный email или пароль", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    """Страница подачи заявки на регистрацию администратора."""
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email    = request.form.get("email", "").strip().lower()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        password2= request.form.get("password2", "")
        reason   = request.form.get("reason", "").strip()

        # Валидация
        if not email or "@" not in email:
            flash("Введите корректный email", "error")
            return render_template("register.html")
        if not username or len(username) < 3:
            flash("Имя должно быть не менее 3 символов", "error")
            return render_template("register.html")
        if len(password) < 6:
            flash("Пароль должен быть не менее 6 символов", "error")
            return render_template("register.html")
        if password != password2:
            flash("Пароли не совпадают", "error")
            return render_template("register.html")

        with get_users_conn() as conn:
            # Проверка — нет ли уже такого email
            exists_admin = conn.execute(
                "SELECT id FROM admins WHERE email=?", (email,)
            ).fetchone()
            exists_pending = conn.execute(
                "SELECT id FROM pending_admins WHERE email=? AND status='pending'",
                (email,)
            ).fetchone()

            if exists_admin:
                flash("Этот email уже зарегистрирован", "error")
                return render_template("register.html")
            if exists_pending:
                flash("Заявка с этим email уже на рассмотрении", "error")
                return render_template("register.html")

            # Удаляем старые отклонённые заявки с этим email
            conn.execute(
                "DELETE FROM pending_admins WHERE email=? AND status='rejected'",
                (email,)
            )
            conn.execute("""
                INSERT INTO pending_admins (email, username, password, reason, created_at, status)
                VALUES (?, ?, ?, ?, ?, 'pending')
            """, (email, username, generate_password_hash(password), reason, time.time()))
            conn.commit()

        flash("Заявка отправлена! Ожидайте одобрения владельца.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


# ─── Маршруты: панель ─────────────────────────────────────────────────────────

@app.route("/rules")
@login_required
def rules():
    return render_template("rules.html")


@app.route("/")
@login_required
def dashboard():
    user  = get_current_user()
    stats = get_stats()
    history = get_history(10)
    for row in history:
        row = dict(row)
        row["datetime"] = datetime.fromtimestamp(row["timestamp"]).strftime("%d.%m.%Y %H:%M")

    # Количество ожидающих заявок (только для владельца)
    pending_count = 0
    if user and user["role"] == "owner":
        with get_users_conn() as conn:
            pending_count = conn.execute(
                "SELECT COUNT(*) FROM pending_admins WHERE status='pending'"
            ).fetchone()[0]

    history_rows = get_history(10)
    for row in history_rows:
        row["datetime"] = datetime.fromtimestamp(row["timestamp"]).strftime("%d.%m.%Y %H:%M")

    return render_template(
        "dashboard.html",
        user=dict(user) if user else {},
        stats=stats,
        history=history_rows,
        pending_count=pending_count
    )


@app.route("/history")
@login_required
def history():
    rows = get_history(200)
    for row in rows:
        row["datetime"] = datetime.fromtimestamp(row["timestamp"]).strftime("%d.%m.%Y %H:%M:%S")
    return render_template("history.html", rows=rows)


@app.route("/scan/<int:scan_id>")
@login_required
def scan_detail(scan_id):
    data = get_scan_by_id(scan_id)
    if not data:
        flash("Запись не найдена", "error")
        return redirect(url_for("history"))
    data["datetime"] = datetime.fromtimestamp(data["timestamp"]).strftime("%d.%m.%Y %H:%M:%S")
    return render_template("scan_detail.html", scan=data)


@app.route("/report/<int:scan_id>/<fmt>")
@login_required
def download_report(scan_id, fmt):
    data = get_scan_by_id(scan_id)
    if not data:
        flash("Запись не найдена", "error")
        return redirect(url_for("history"))
    tmp = Path(__file__).parent.parent / "data" / "tmp"
    tmp.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    if fmt == "html":
        path = tmp / f"report_{scan_id}_{ts}.html"
        generate_html(data, path)
    else:
        path = tmp / f"report_{scan_id}_{ts}.txt"
        generate_txt(data, path)
    return send_file(str(path), as_attachment=True)


# ─── Маршруты: управление заявками (только владелец) ─────────────────────────

@app.route("/owner/requests")
@login_required
@owner_required
def owner_requests():
    """Страница владельца — список заявок на регистрацию."""
    with get_users_conn() as conn:
        pending = conn.execute(
            "SELECT * FROM pending_admins WHERE status='pending' ORDER BY created_at DESC"
        ).fetchall()
        rejected = conn.execute(
            "SELECT * FROM pending_admins WHERE status='rejected' ORDER BY created_at DESC LIMIT 20"
        ).fetchall()
        admins = conn.execute(
            "SELECT * FROM admins WHERE role != 'owner' ORDER BY created_at DESC"
        ).fetchall()

    pending  = [dict(r) for r in pending]
    rejected = [dict(r) for r in rejected]
    admins   = [dict(r) for r in admins]

    for row in pending + rejected:
        row["datetime"] = datetime.fromtimestamp(row["created_at"]).strftime("%d.%m.%Y %H:%M")
    for row in admins:
        row["datetime"] = datetime.fromtimestamp(row["created_at"]).strftime("%d.%m.%Y %H:%M")

    return render_template(
        "owner_requests.html",
        pending=pending,
        rejected=rejected,
        admins=admins
    )


@app.route("/owner/approve/<int:req_id>", methods=["POST"])
@login_required
@owner_required
def approve_request(req_id):
    """Одобрить заявку — создать аккаунт администратора."""
    with get_users_conn() as conn:
        req = conn.execute(
            "SELECT * FROM pending_admins WHERE id=? AND status='pending'", (req_id,)
        ).fetchone()
        if not req:
            flash("Заявка не найдена или уже обработана", "error")
            return redirect(url_for("owner_requests"))

        # Создаём аккаунт
        try:
            conn.execute("""
                INSERT INTO admins (email, username, password, role, created_at)
                VALUES (?, ?, ?, 'admin', ?)
            """, (req["email"], req["username"], req["password"], time.time()))
        except sqlite3.IntegrityError:
            flash(f"Email {req['email']} уже зарегистрирован", "error")
            conn.execute(
                "UPDATE pending_admins SET status='rejected' WHERE id=?", (req_id,)
            )
            conn.commit()
            return redirect(url_for("owner_requests"))

        # Помечаем заявку одобренной
        conn.execute(
            "UPDATE pending_admins SET status='approved' WHERE id=?", (req_id,)
        )
        conn.commit()

    flash(f"Администратор одобрен!", "success")
    return redirect(url_for("owner_requests"))


@app.route("/owner/reject/<int:req_id>", methods=["POST"])
@login_required
@owner_required
def reject_request(req_id):
    """Отклонить заявку."""
    with get_users_conn() as conn:
        req = conn.execute(
            "SELECT * FROM pending_admins WHERE id=? AND status='pending'", (req_id,)
        ).fetchone()
        if not req:
            flash("Заявка не найдена", "error")
            return redirect(url_for("owner_requests"))
        conn.execute(
            "UPDATE pending_admins SET status='rejected' WHERE id=?", (req_id,)
        )
        conn.commit()

    flash("Заявка отклонена", "error")
    return redirect(url_for("owner_requests"))


@app.route("/owner/remove_admin/<int:admin_id>", methods=["POST"])
@login_required
@owner_required
def remove_admin(admin_id):
    """Удалить администратора."""
    with get_users_conn() as conn:
        admin = conn.execute(
            "SELECT * FROM admins WHERE id=? AND role='admin'", (admin_id,)
        ).fetchone()
        if not admin:
            flash("Администратор не найден", "error")
            return redirect(url_for("owner_requests"))
        conn.execute("DELETE FROM admins WHERE id=?", (admin_id,))
        conn.commit()
    flash("Администратор удалён", "success")
    return redirect(url_for("owner_requests"))


@app.route("/api/stats")
@login_required
def api_stats():
    return jsonify(get_stats())


if __name__ == "__main__":
    init_db()
    init_users_db()
    print("Веб-панель: http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
