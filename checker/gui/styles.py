"""Кровавая мрачная тема для Античит-Чекера."""

DARK_THEME = """
QMainWindow, QDialog, QWidget {
    background-color: #0a0a0a;
    color: #c8c8c8;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 13px;
}
QTabWidget::pane {
    border: 1px solid #3a0000;
    background: #0d0d0d;
    border-radius: 4px;
}
QTabBar::tab {
    background: #1a0000;
    color: #666;
    padding: 8px 22px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    min-width: 130px;
    border: 1px solid #2a0000;
    border-bottom: none;
    font-family: 'Consolas', monospace;
    letter-spacing: 1px;
    text-transform: uppercase;
    font-size: 11px;
}
QTabBar::tab:selected {
    background: #2a0000;
    color: #cc0000;
    border-color: #cc0000;
    font-weight: bold;
}
QTabBar::tab:hover:!selected {
    background: #1f0000;
    color: #993333;
}
QPushButton {
    background-color: #1a0000;
    color: #cc2200;
    border: 1px solid #cc2200;
    padding: 8px 18px;
    border-radius: 3px;
    font-weight: bold;
    font-size: 12px;
    font-family: 'Consolas', monospace;
    letter-spacing: 1px;
}
QPushButton:hover {
    background-color: #2d0000;
    color: #ff3300;
    border-color: #ff3300;
}
QPushButton:pressed {
    background-color: #cc0000;
    color: #000;
}
QPushButton:disabled {
    background-color: #111;
    color: #333;
    border-color: #222;
}
QPushButton#btn_danger {
    background-color: #3a0000;
    color: #ff0000;
    border-color: #ff0000;
}
QPushButton#btn_danger:hover {
    background-color: #600000;
    color: #ff4444;
}
QPushButton#btn_success {
    background-color: #001a00;
    color: #00cc44;
    border-color: #00cc44;
}
QPushButton#btn_success:hover {
    background-color: #002d00;
    color: #00ff55;
    border-color: #00ff55;
}
QPushButton#btn_warning {
    background-color: #1a0d00;
    color: #ff6600;
    border-color: #ff6600;
}
QComboBox {
    background-color: #0d0d0d;
    color: #cc2200;
    border: 1px solid #3a0000;
    padding: 6px 12px;
    border-radius: 3px;
    min-width: 160px;
    font-family: 'Consolas', monospace;
}
QComboBox:hover { border-color: #cc0000; }
QComboBox::drop-down { border: none; width: 20px; }
QComboBox::down-arrow { color: #cc0000; }
QComboBox QAbstractItemView {
    background: #0d0d0d;
    color: #cc2200;
    border: 1px solid #3a0000;
    selection-background-color: #2a0000;
    selection-color: #ff3300;
}
QTableWidget {
    background-color: #0a0a0a;
    alternate-background-color: #0f0606;
    gridline-color: #1a0000;
    border: 1px solid #2a0000;
    border-radius: 3px;
    color: #c8c8c8;
    font-family: 'Consolas', monospace;
    font-size: 12px;
}
QTableWidget::item:selected {
    background-color: #2a0000;
    color: #ff3300;
}
QHeaderView::section {
    background-color: #1a0000;
    color: #cc0000;
    padding: 8px 10px;
    border: none;
    border-right: 1px solid #2a0000;
    font-weight: bold;
    font-family: 'Consolas', monospace;
    letter-spacing: 1px;
    font-size: 11px;
    text-transform: uppercase;
}
QProgressBar {
    border: 1px solid #3a0000;
    border-radius: 2px;
    background: #0a0a0a;
    text-align: center;
    color: #cc0000;
    height: 18px;
    font-family: 'Consolas', monospace;
    font-size: 11px;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #660000, stop:0.5 #cc0000, stop:1 #ff2200);
    border-radius: 1px;
}
QLabel {
    color: #c8c8c8;
}
QLabel#label_title {
    font-size: 20px;
    font-weight: bold;
    color: #cc0000;
    letter-spacing: 3px;
    font-family: 'Consolas', monospace;
}
QFrame#card {
    background: #0d0505;
    border-radius: 3px;
    border: 1px solid #2a0000;
}
QScrollBar:vertical {
    background: #0a0a0a;
    width: 6px;
    border-radius: 3px;
}
QScrollBar::handle:vertical {
    background: #660000;
    border-radius: 3px;
    min-height: 20px;
}
QScrollBar::handle:vertical:hover {
    background: #cc0000;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QTextEdit {
    background: #0a0a0a;
    color: #cc2200;
    border: 1px solid #2a0000;
    border-radius: 3px;
    font-family: 'Consolas', monospace;
}
QLineEdit {
    background: #0d0d0d;
    color: #cc2200;
    border: 1px solid #2a0000;
    border-radius: 3px;
    padding: 6px 10px;
    font-family: 'Consolas', monospace;
}
QLineEdit:focus { border-color: #cc0000; }
QGroupBox {
    border: 1px solid #2a0000;
    border-radius: 3px;
    margin-top: 12px;
    font-weight: bold;
    color: #cc0000;
    font-family: 'Consolas', monospace;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
}
QToolTip {
    background: #1a0000;
    color: #ff3300;
    border: 1px solid #cc0000;
    border-radius: 3px;
    padding: 4px 8px;
    font-family: 'Consolas', monospace;
}
QMessageBox {
    background-color: #0a0a0a;
}
QMessageBox QLabel {
    color: #c8c8c8;
    font-family: 'Consolas', monospace;
}
"""

STATUS_COLORS = {
    "ЧИСТО":              "#00cc44",
    "ТРЕБУЕТСЯ ПРОВЕРКА": "#ff6600",
    "ПОДОЗРИТЕЛЬНО":      "#ff0000",
}

RISK_COLORS = {
    "critical": "#ff0000",
    "high":     "#cc2200",
    "medium":   "#ff6600",
    "low":      "#ffaa00",
}

GAMES = {
    "Minecraft":     "minecraft",
    "CS2":           "cs2",
    "Rust":          "rust",
    "GTA V / FiveM": "gta5",
    "Valorant":      "valorant",
    "EFT / Tarkov":  "eft",
}
