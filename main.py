import sys

from PySide6.QtWidgets import QApplication

from synthroat.ui import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # Windows 標準スタイルの枠の陰影を出さない
    app.setApplicationName("Synthroat")
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
