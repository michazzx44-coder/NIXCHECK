"""
Главное окно приложения Античит-Чекер — кровавый интерфейс.
"""
import os
import sys
import time
import json
from datetime import datetime
from pathlib import Path

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QComboBox, QTabWidget, QTableWidget, QTableWidgetItem,
    QProgressBar, QFileDialog, QHeaderView, QFrame, QSplitter,
    QMessageBox, QApplication, QSizePolicy, QGridLayout, QTextEdit
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QColor, QIcon, QPalette

from checker.core.scanner import Scanner, ScanResult
from checker.db.database import init_db, save_scan, get_history, get_scan_by_id, get_stats
from checker.reports.report_generator import generate_txt, generate_html
from checker.gui.styles import DARK_THEME, STATUS_COLORS, RISK_COLORS, GAMES
from checker.gui.blood_widget import BloodSideWidget

ASCII_BANNER = "☠  A N T I C H E A T  C H E C K E R  ☠"


class ScanThread(QThread):
    progress = pyqtSignal(int, int, str, float)
    finished = pyqtSignal(object)

    def __init__(self, game: str, scan_type: str, custom_folder: str = None):
        super().__init__()
        self.game = game
        self.scan_type = scan_type
        self.custom_folder = custom_folder
        self._scanner = None

    def run(self):
        self._scanner = Scanner(
            game=self.game,
            scan_type=self.scan_type,
            progress_callback=lambda c, t, f, s: self.progress.emit(c, t, f, s),
            custom_folder=self.custom_folder
        )
        result = self._scanner.run()
        self.finished.emit(result)

    def cancel(self):
        if self._scanner:
            self._scanner.cancel()


class StatCard(QFrame):
    def __init__(self, label: str, value: str = "—", color: str = "#cc0000"):
        super().__init__()
        self.setObjectName("card")
        self.setMinimumWidth(110)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        lbl = QLabel(label.upper())
        lbl.setStyleSheet(
            "color:#440000;font-size:10px;letter-spacing:2px;"
            "font-family:'Consolas',monospace;font-weight:bold"
        )
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(lbl)

        self.val_label = QLabel(value)
        self.val_label.setStyleSheet(
            f"font-size:20px;font-weight:bold;color:{color};"
            "font-family:'Consolas',monospace;"
        )
        self.val_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.val_label)

    def set_value(self, value: str, color: str = None):
        self.val_label.setText(value)
        if color:
            self.val_label.setStyleSheet(
                f"font-size:20px;font-weight:bold;color:{color};"
                "font-family:'Consolas',monospace;"
            )


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        init_db()
        self.scan_thread: ScanThread = None
        self.current_result: ScanResult = None
        self._scan_start = 0.0
        self._blink_state = False
        self._setup_ui()

    def _setup_ui(self):
        self.setWindowTitle("☠ ANTICHEAT CHECKER — Никто не спрячется")
        self.setMinimumSize(1150, 720)
        self.setStyleSheet(DARK_THEME)

        # Корневой виджет с горизонтальным layout:
        # [кровь слева] | [основной контент] | [кровь справа]
        root_widget = QWidget()
        self.setCentralWidget(root_widget)
        root_h = QHBoxLayout(root_widget)
        root_h.setContentsMargins(0, 0, 0, 0)
        root_h.setSpacing(0)

        # Кровь слева
        self._blood_left = BloodSideWidget()
        root_h.addWidget(self._blood_left)

        # Основной контент
        content = QWidget()
        root_h.addWidget(content, 1)

        # Кровь справа
        self._blood_right = BloodSideWidget()
        root_h.addWidget(self._blood_right)

        # Теперь всё в content
        root = QVBoxLayout(content)
        root.setSpacing(6)
        root.setContentsMargins(10, 10, 10, 10)

        # === Кровавый заголовок ===
        header_frame = QFrame()
        header_frame.setObjectName("card")
        header_frame.setMaximumHeight(64)
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(16, 8, 16, 8)

        skull_l = QLabel("▓▒░")
        skull_l.setStyleSheet("color:#440000;font-size:16px;font-family:'Consolas',monospace")
        header_layout.addWidget(skull_l)

        title = QLabel(ASCII_BANNER)
        title.setObjectName("label_title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.addWidget(title, 1)

        skull_r = QLabel("░▒▓")
        skull_r.setStyleSheet("color:#440000;font-size:16px;font-family:'Consolas',monospace")
        header_layout.addWidget(skull_r)

        ver = QLabel("v1.0")
        ver.setStyleSheet("color:#330000;font-size:11px;font-family:'Consolas',monospace")
        header_layout.addWidget(ver)

        root.addWidget(header_frame)

        # === Панель управления ===
        ctrl_frame = QFrame()
        ctrl_frame.setObjectName("card")
        ctrl_layout = QHBoxLayout(ctrl_frame)
        ctrl_layout.setContentsMargins(12, 8, 12, 8)
        ctrl_layout.setSpacing(8)

        game_lbl = QLabel("// ЦЕЛЬ:")
        game_lbl.setStyleSheet(
            "color:#660000;font-family:'Consolas',monospace;font-size:12px;font-weight:bold"
        )
        ctrl_layout.addWidget(game_lbl)

        self.combo_game = QComboBox()
        for name in GAMES:
            self.combo_game.addItem(name)
        ctrl_layout.addWidget(self.combo_game)

        sep = QLabel("  |  ")
        sep.setStyleSheet("color:#2a0000;font-size:16px")
        ctrl_layout.addWidget(sep)

        self.btn_quick  = QPushButton("[ БЫСТРАЯ ]")
        self.btn_full   = QPushButton("[ ПОЛНАЯ ]")
        self.btn_folder = QPushButton("[ ПАПКА ]")
        self.btn_stop   = QPushButton("[ СТОП ]")
        self.btn_stop.setObjectName("btn_danger")
        self.btn_stop.setVisible(False)

        for btn in [self.btn_quick, self.btn_full, self.btn_folder]:
            ctrl_layout.addWidget(btn)
        ctrl_layout.addWidget(self.btn_stop)
        ctrl_layout.addStretch()

        self.lbl_sys_status = QLabel("● СИСТЕМА ГОТОВА")
        self.lbl_sys_status.setStyleSheet(
            "color:#00cc44;font-family:'Consolas',monospace;font-size:11px;font-weight:bold"
        )
        ctrl_layout.addWidget(self.lbl_sys_status)

        root.addWidget(ctrl_frame)

        # === Вкладки ===
        self.tabs = QTabWidget()
        root.addWidget(self.tabs)

        self._build_scan_tab()
        self._build_history_tab()

        # Сигналы
        self.btn_quick.clicked.connect(lambda: self._start_scan("quick"))
        self.btn_full.clicked.connect(lambda: self._start_scan("full"))
        self.btn_folder.clicked.connect(self._start_folder_scan)
        self.btn_stop.clicked.connect(self._stop_scan)

        # Мигание статуса
        self._blink_timer = QTimer()
        self._blink_timer.timeout.connect(self._blink_status)
        self._blink_timer.start(800)

    def _blink_status(self):
        """Мигающий индикатор активной проверки."""
        if self.scan_thread and self.scan_thread.isRunning():
            self._blink_state = not self._blink_state
            if self._blink_state:
                self.lbl_sys_status.setStyleSheet(
                    "color:#ff0000;font-family:'Consolas',monospace;"
                    "font-size:11px;font-weight:bold"
                )
                self.lbl_sys_status.setText("● СКАНИРОВАНИЕ...")
            else:
                self.lbl_sys_status.setStyleSheet(
                    "color:#660000;font-family:'Consolas',monospace;"
                    "font-size:11px;font-weight:bold"
                )
                self.lbl_sys_status.setText("○ СКАНИРОВАНИЕ...")

    def _build_scan_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(6)

        # Карточки статистики
        stats_row = QHBoxLayout()
        stats_row.setSpacing(6)
        self.card_status = StatCard("ВЕРДИКТ",   "—",   "#440000")
        self.card_files  = StatCard("ФАЙЛОВ",    "0",   "#884400")
        self.card_found  = StatCard("НАЙДЕНО",   "0",   "#cc0000")
        self.card_risk   = StatCard("УГРОЗА",    "0",   "#ff3300")
        self.card_time   = StatCard("ВРЕМЯ",     "0с",  "#882200")
        self.card_speed  = StatCard("ФАЙЛ/СЕК",  "0",   "#662200")
        for c in [self.card_status, self.card_files, self.card_found,
                  self.card_risk, self.card_time, self.card_speed]:
            stats_row.addWidget(c)
        layout.addLayout(stats_row)

        # Прогресс-бар
        prog_frame = QFrame()
        prog_frame.setObjectName("card")
        prog_layout = QHBoxLayout(prog_frame)
        prog_layout.setContentsMargins(10, 6, 10, 6)

        self.lbl_scan_prefix = QLabel(">>")
        self.lbl_scan_prefix.setStyleSheet(
            "color:#660000;font-family:'Consolas',monospace;font-weight:bold"
        )
        prog_layout.addWidget(self.lbl_scan_prefix)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("%p% — %v файлов")
        prog_layout.addWidget(self.progress_bar, 2)

        self.label_current_file = QLabel("ожидание команды...")
        self.label_current_file.setStyleSheet(
            "color:#440000;font-size:11px;font-family:'Consolas',monospace"
        )
        prog_layout.addWidget(self.label_current_file, 3)
        layout.addWidget(prog_frame)

        # Таблица угроз
        threat_lbl = QLabel("// ОБНАРУЖЕННЫЕ УГРОЗЫ")
        threat_lbl.setStyleSheet(
            "color:#660000;font-family:'Consolas',monospace;"
            "font-size:11px;font-weight:bold;letter-spacing:2px;padding:4px 0"
        )
        layout.addWidget(threat_lbl)

        self.table_found = QTableWidget(0, 5)
        self.table_found.setHorizontalHeaderLabels(
            ["ТИП", "ИМЯ / ПРОЦЕСС", "ПУТЬ", "ПРИЧИНА ОБНАРУЖЕНИЯ", "УРОВЕНЬ"]
        )
        hh = self.table_found.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table_found.setAlternatingRowColors(True)
        self.table_found.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table_found.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table_found.itemDoubleClicked.connect(self._show_item_details)
        self.table_found.verticalHeader().setDefaultSectionSize(28)
        layout.addWidget(self.table_found)

        # Нижняя панель
        bottom = QHBoxLayout()
        self.lbl_result_banner = QLabel("")
        self.lbl_result_banner.setStyleSheet(
            "font-family:'Consolas',monospace;font-size:13px;font-weight:bold;letter-spacing:3px"
        )
        bottom.addWidget(self.lbl_result_banner)
        bottom.addStretch()

        self.btn_report_txt  = QPushButton("[ СОХРАНИТЬ TXT ]")
        self.btn_report_html = QPushButton("[ СОХРАНИТЬ HTML ]")
        self.btn_report_txt.setObjectName("btn_success")
        self.btn_report_html.setObjectName("btn_success")
        self.btn_report_txt.setEnabled(False)
        self.btn_report_html.setEnabled(False)
        self.btn_report_txt.clicked.connect(lambda: self._save_report("txt"))
        self.btn_report_html.clicked.connect(lambda: self._save_report("html"))
        bottom.addWidget(self.btn_report_txt)
        bottom.addWidget(self.btn_report_html)
        layout.addLayout(bottom)

        self.tabs.addTab(tab, "☠  СКАНИРОВАНИЕ")

    def _build_history_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(6)

        stats = get_stats()
        top = QHBoxLayout()
        top.setSpacing(6)
        top.addWidget(StatCard("ПРОВЕРОК",      str(stats["total_scans"]),      "#884400"))
        top.addWidget(StatCard("ЧИСТЫХ",        str(stats["clean_scans"]),      "#006622"))
        top.addWidget(StatCard("ПОЙМАННЫХ",     str(stats["suspicious_scans"]), "#cc0000"))
        top.addStretch()

        self.btn_refresh = QPushButton("[ ОБНОВИТЬ ]")
        self.btn_refresh.clicked.connect(self._load_history)
        top.addWidget(self.btn_refresh)
        layout.addLayout(top)

        self.table_history = QTableWidget(0, 6)
        self.table_history.setHorizontalHeaderLabels(
            ["ДАТА / ВРЕМЯ", "ИГРА", "ТИП", "ВЕРДИКТ", "НАЙДЕНО", "ВРЕМЯ (СЕК)"]
        )
        self.table_history.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table_history.setAlternatingRowColors(True)
        self.table_history.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table_history.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table_history.doubleClicked.connect(self._open_history_report)
        self.table_history.verticalHeader().setDefaultSectionSize(26)
        layout.addWidget(self.table_history)

        hint = QLabel("// двойной клик — открыть отчёт")
        hint.setStyleSheet(
            "color:#330000;font-size:11px;font-family:'Consolas',monospace"
        )
        layout.addWidget(hint)

        self.tabs.addTab(tab, "▓  ИСТОРИЯ")
        self._load_history()

    def _load_history(self):
        rows = get_history(200)
        self.table_history.setRowCount(len(rows))
        self._history_rows = rows
        for i, row in enumerate(rows):
            dt     = datetime.fromtimestamp(row["timestamp"]).strftime("%d.%m.%Y %H:%M")
            status = row["status"]
            color  = STATUS_COLORS.get(status, "#c8c8c8")
            items  = [
                QTableWidgetItem(dt),
                QTableWidgetItem(row["game"].upper()),
                QTableWidgetItem(row["scan_type"]),
                QTableWidgetItem(status),
                QTableWidgetItem(str(row["suspicious_count"])),
                QTableWidgetItem(f"{row['duration']:.1f}"),
            ]
            items[3].setForeground(QColor(color))
            items[3].setFont(QFont("Consolas", 9, QFont.Weight.Bold))
            if row["suspicious_count"] > 0:
                items[4].setForeground(QColor("#ff0000"))
                items[4].setFont(QFont("Consolas", 9, QFont.Weight.Bold))
            for j, item in enumerate(items):
                self.table_history.setItem(i, j, item)

    def _start_scan(self, scan_type: str, custom_folder: str = None):
        game_key = GAMES[self.combo_game.currentText()]
        self._begin_scan(game_key, scan_type, custom_folder)

    def _start_folder_scan(self):
        folder = QFileDialog.getExistingDirectory(self, "Выбрать папку для проверки")
        if folder:
            self._start_scan("folder", custom_folder=folder)

    def _begin_scan(self, game: str, scan_type: str, custom_folder: str = None):
        self.table_found.setRowCount(0)
        self.progress_bar.setValue(0)
        self.lbl_result_banner.setText("")
        self.card_status.set_value("...",  "#660000")
        self.card_files.set_value("0",     "#884400")
        self.card_found.set_value("0",     "#cc0000")
        self.card_risk.set_value("0",      "#ff3300")
        self.card_time.set_value("0с",     "#882200")
        self.card_speed.set_value("0",     "#662200")
        self.btn_report_txt.setEnabled(False)
        self.btn_report_html.setEnabled(False)
        self._set_scan_buttons(False)
        self.btn_stop.setVisible(True)
        self._scan_start = time.time()

        self.scan_thread = ScanThread(game, scan_type, custom_folder)
        self.scan_thread.progress.connect(self._on_progress)
        self.scan_thread.finished.connect(self._on_scan_done)
        self.scan_thread.start()

        self._timer = QTimer()
        self._timer.timeout.connect(self._update_time)
        self._timer.start(500)

    def _on_progress(self, current: int, total: int, filepath: str, speed: float):
        if total > 0:
            self.progress_bar.setValue(int(current / total * 100))
        self.progress_bar.setFormat(f"%p% — {current} файлов")
        self.card_files.set_value(str(current))
        self.card_speed.set_value(f"{speed:.0f}")
        name = Path(filepath).name if filepath else ""
        if len(name) > 70:
            name = "..." + name[-67:]
        self.label_current_file.setText(name)

    def _update_time(self):
        self.card_time.set_value(f"{time.time() - self._scan_start:.0f}с")

    def _on_scan_done(self, result: ScanResult):
        self._timer.stop()
        self.current_result = result
        self.progress_bar.setValue(100)
        self.progress_bar.setFormat(f"100% — {result.files_scanned} файлов")

        # Заполняем таблицу угроз
        self.table_found.setRowCount(len(result.suspicious_items))
        for i, item in enumerate(result.suspicious_items):
            rc = RISK_COLORS.get(item.risk_level, "#888")
            cells = [
                QTableWidgetItem(item.item_type.upper()),
                QTableWidgetItem(item.name),
                QTableWidgetItem(item.path),
                QTableWidgetItem(item.reason),
                QTableWidgetItem(f"▲ {item.risk_level.upper()}"),
            ]
            cells[4].setForeground(QColor(rc))
            cells[4].setFont(QFont("Consolas", 9, QFont.Weight.Bold))
            # Критические — красный фон строки
            if item.risk_level == "critical":
                for c in cells:
                    c.setBackground(QColor("#1a0000"))
            for j, c in enumerate(cells):
                self.table_found.setItem(i, j, c)

        # Карточки
        sc = STATUS_COLORS.get(result.status, "#888")
        self.card_status.set_value(result.status, sc)
        self.card_files.set_value(str(result.files_scanned))
        self.card_found.set_value(str(len(result.suspicious_items)),
                                  "#ff0000" if result.suspicious_items else "#00cc44")
        self.card_risk.set_value(str(result.risk_score))
        self.card_time.set_value(f"{result.duration:.1f}с")

        # Баннер результата
        if result.status == "ПОДОЗРИТЕЛЬНО":
            self.lbl_result_banner.setText(
                f"☠  ОБНАРУЖЕНО {len(result.suspicious_items)} УГРОЗ — {result.status}"
            )
            self.lbl_result_banner.setStyleSheet(
                "color:#ff0000;font-family:'Consolas',monospace;"
                "font-size:13px;font-weight:bold;letter-spacing:2px"
            )
        elif result.status == "ТРЕБУЕТСЯ ПРОВЕРКА":
            self.lbl_result_banner.setText(
                f"⚠  ПОДОЗРИТЕЛЬНЫХ: {len(result.suspicious_items)} — ТРЕБУЕТСЯ ПРОВЕРКА"
            )
            self.lbl_result_banner.setStyleSheet(
                "color:#ff6600;font-family:'Consolas',monospace;"
                "font-size:13px;font-weight:bold;letter-spacing:2px"
            )
        else:
            self.lbl_result_banner.setText("✓  ЧИСТО — УГРОЗ НЕ ОБНАРУЖЕНО")
            self.lbl_result_banner.setStyleSheet(
                "color:#00cc44;font-family:'Consolas',monospace;"
                "font-size:13px;font-weight:bold;letter-spacing:2px"
            )

        self.label_current_file.setText("// сканирование завершено")
        self.lbl_sys_status.setText("● СИСТЕМА ГОТОВА")
        self.lbl_sys_status.setStyleSheet(
            "color:#00cc44;font-family:'Consolas',monospace;"
            "font-size:11px;font-weight:bold"
        )

        save_scan(result)
        self._load_history()
        self._set_scan_buttons(True)
        self.btn_stop.setVisible(False)
        self.btn_report_txt.setEnabled(True)
        self.btn_report_html.setEnabled(True)

    def _stop_scan(self):
        if self.scan_thread and self.scan_thread.isRunning():
            self.scan_thread.cancel()
            self._timer.stop()
            self.label_current_file.setText("// остановлено пользователем")
            self.lbl_sys_status.setText("● СИСТЕМА ГОТОВА")
            self.lbl_sys_status.setStyleSheet(
                "color:#00cc44;font-family:'Consolas',monospace;"
                "font-size:11px;font-weight:bold"
            )
            self._set_scan_buttons(True)
            self.btn_stop.setVisible(False)

    def _set_scan_buttons(self, enabled: bool):
        for btn in [self.btn_quick, self.btn_full, self.btn_folder]:
            btn.setEnabled(enabled)

    def _show_item_details(self, item):
        row = item.row()
        if not self.current_result or row >= len(self.current_result.suspicious_items):
            return
        si = self.current_result.suspicious_items[row]
        details = "\n".join(f"  {k}: {v}" for k, v in si.details.items())
        msg = QMessageBox(self)
        msg.setWindowTitle(f"☠ УГРОЗА: {si.name}")
        msg.setText(
            f"ТИП:    {si.item_type.upper()}\n"
            f"ИМЯ:    {si.name}\n"
            f"ПУТЬ:   {si.path}\n\n"
            f"ПРИЧИНА:\n  {si.reason}\n\n"
            f"УРОВЕНЬ: {si.risk_level.upper()}\n\n"
            f"ДЕТАЛИ:\n{details}"
        )
        msg.setStyleSheet(DARK_THEME)
        msg.exec()

    def _save_report(self, fmt: str):
        if not self.current_result:
            return
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"report_{self.current_result.game}_{ts}.{fmt}"
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить отчёт", default_name,
            "HTML файл (*.html)" if fmt == "html" else "Текстовый файл (*.txt)"
        )
        if not path:
            return
        scan_data = {
            "game":             self.current_result.game,
            "scan_type":        self.current_result.scan_type,
            "timestamp":        self.current_result.start_time,
            "duration":         self.current_result.duration,
            "files_scanned":    self.current_result.files_scanned,
            "procs_scanned":    self.current_result.processes_scanned,
            "suspicious_count": len(self.current_result.suspicious_items),
            "status":           self.current_result.status,
            "risk_score":       self.current_result.risk_score,
            "items": [
                {"type": i.item_type, "name": i.name, "path": i.path,
                 "reason": i.reason, "risk_level": i.risk_level, "details": i.details}
                for i in self.current_result.suspicious_items
            ]
        }
        save_scan(self.current_result)
        if fmt == "html":
            generate_html(scan_data, path)
        else:
            generate_txt(scan_data, path)
        QMessageBox.information(self, "Готово", f"Отчёт сохранён:\n{path}")

    def _open_history_report(self):
        row = self.table_history.currentRow()
        if row < 0 or not hasattr(self, "_history_rows"):
            return
        data = get_scan_by_id(self._history_rows[row]["id"])
        if not data:
            return
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить отчёт",
            f"report_{data['game']}_{ts}.html", "HTML файл (*.html)"
        )
        if path:
            generate_html(data, path)
            QMessageBox.information(self, "Готово", f"Отчёт сохранён:\n{path}")
