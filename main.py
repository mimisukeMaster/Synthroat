import sys

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from synthroat import __version__
from synthroat import theme
from synthroat.ui import MainWindow


def main():
    if sys.platform == "win32":
        # タスクバーで python.exe ではなく Synthroat のアイコンとして扱わせる
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("mimisukeMaster.Synthroat")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # Windows 標準スタイルの枠の陰影を出さない
    app.setApplicationName("Synthroat")
    app.setApplicationVersion(__version__)
    app.setWindowIcon(QIcon(theme.ASSETS + "/icon.ico"))
    # 開発者モードは scripts\run-dev.bat から --dev 付きで起動したときだけ（配布版の exe では無効）
    dev = "--dev" in sys.argv and not getattr(sys, "frozen", False)
    w = MainWindow(dev=dev)
    w.show()
    if "--selftest" in sys.argv:  # ビルド確認用：画面を作れたら 2 秒後に終了する
        QTimer.singleShot(2000, app.quit)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
