"""Создаёт тестовую заявку и тестового администратора для проверки системы."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from web.app import init_users_db, get_users_conn
from werkzeug.security import generate_password_hash

init_users_db()

with get_users_conn() as conn:
    # Тестовая заявка (ожидает одобрения)
    try:
        conn.execute("""
            INSERT INTO pending_admins (email, username, password, reason, created_at, status)
            VALUES (?, ?, ?, ?, ?, 'pending')
        """, (
            "test_pending@example.com",
            "TestAdmin",
            generate_password_hash("test123"),
            "Хочу помогать администрировать сервер",
            time.time()
        ))
        print("✓ Создана заявка: test_pending@example.com")
    except Exception as e:
        print(f"Заявка уже есть: {e}")

    # Уже одобренный администратор
    try:
        conn.execute("""
            INSERT INTO admins (email, username, password, role, created_at)
            VALUES (?, ?, ?, 'admin', ?)
        """, (
            "admin_test@example.com",
            "AdminTest",
            generate_password_hash("admin123"),
            time.time()
        ))
        print("✓ Создан администратор: admin_test@example.com / admin123")
    except Exception as e:
        print(f"Администратор уже есть: {e}")

    conn.commit()

print("\nГотово. Теперь:")
print("1. Зайди на сайт под владельцем")
print("2. Перейди в раздел 'Заявки'")
print("3. Увидишь заявку от TestAdmin — одобри или отклони")
