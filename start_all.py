"""
Запускает Flask + ngrok.
Автоматически получает публичную ссылку и сохраняет в ССЫЛКА.txt рядом с EXE.
"""
import subprocess
import threading
import time
import sys
import os
from pathlib import Path

try:
    import requests
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "requests", "-q"])
    import requests

# Папка рядом с EXE (или рядом со скриптом если запуск через python)
if getattr(sys, "frozen", False):
    BASE = Path(sys.executable).parent
else:
    BASE = Path(__file__).parent

LINK_FILE = BASE / "ССЫЛКА.txt"
NGROK_EXE = BASE / "ngrok.exe"


def write_link(url: str):
    with open(LINK_FILE, "w", encoding="utf-8") as f:
        f.write(
            f"☠ ANTICHEAT CHECKER — ПУБЛИЧНАЯ ССЫЛКА\n"
            f"{'='*45}\n\n"
            f"  {url}\n\n"
            f"{'='*45}\n"
            f"Обновлено: {time.strftime('%d.%m.%Y %H:%M:%S')}\n"
            f"Локальная панель: http://127.0.0.1:5000\n"
        )
    print(f"\n{'='*45}")
    print(f"  ССЫЛКА: {url}")
    print(f"{'='*45}\n")


def get_ngrok_url(retries: int = 20) -> str:
    for _ in range(retries):
        try:
            resp = requests.get("http://127.0.0.1:4040/api/tunnels", timeout=2)
            for t in resp.json().get("tunnels", []):
                if t.get("proto") == "https":
                    return t["public_url"]
        except Exception:
            pass
        time.sleep(1)
    return "не удалось получить ссылку"


def run_flask():
    sys.path.insert(0, str(BASE))
    from checker.db.database import init_db
    from web.app import init_users_db, app
    init_db()
    init_users_db()
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)


def run_ngrok():
    if not NGROK_EXE.exists():
        write_link("ngrok.exe не найден рядом с программой")
        return

    subprocess.Popen(
        [str(NGROK_EXE), "http", "5000"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    print("Ожидаем ngrok...")
    url = get_ngrok_url()
    write_link(url)

    # Обновляем каждые 6 часов
    while True:
        time.sleep(6 * 3600)
        new_url = get_ngrok_url(retries=5)
        if new_url and new_url != url:
            url = new_url
            write_link(url)


if __name__ == "__main__":
    print("☠ ANTICHEAT CHECKER запускается...")

    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    time.sleep(2)

    ngrok_thread = threading.Thread(target=run_ngrok, daemon=True)
    ngrok_thread.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Остановлено.")
