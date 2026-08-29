"""Запуск веб-панели администратора."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from checker.db.database import init_db
from web.app import init_users_db, app

init_db()
init_users_db()

print("=" * 50)
print("  ☠  ANTICHEAT CHECKER — Веб-панель")
print("=" * 50)
print("  URL:    http://127.0.0.1:5000")
print("  Владелец: owner@anticheat.local / owner1234")
print("  Ctrl+C для остановки")
print("=" * 50)

app.run(host="127.0.0.1", port=5000, debug=False)
