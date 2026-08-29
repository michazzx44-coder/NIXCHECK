"""
Точка входа — desktop-приложение Античит-Чекер.
"""
import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from checker.gui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Античит-Чекер")
    app.setOrganizationName("AntiCheatChecker")

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
