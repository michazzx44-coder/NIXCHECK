@echo off
cd /d "c:\MEBT\anticheat-checker"

:: Запускаем Flask в фоне
start /min python start_web.py

:: Ждём 3 секунды пока Flask поднимется
timeout /t 3 /nobreak >nul

:: Открываем сайт в Firefox
start firefox "http://127.0.0.1:5000"
