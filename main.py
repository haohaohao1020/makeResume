import sys
import os
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt
from app.main_window import MainWindow


def main():
    try:
        app = QApplication(sys.argv)
        app.setApplicationName("简历编辑器")
        app.setApplicationVersion("1.0.0")
        app.setStyle("Fusion")

        font = app.font()
        font.setFamily("Microsoft YaHei")
        font.setPointSize(10)
        app.setFont(font)

        window = MainWindow()
        window.show()
        sys.exit(app.exec())
    except Exception as e:
        traceback.print_exc()
        try:
            QMessageBox.critical(None, "错误", f"程序运行出错：\n{str(e)}")
        except Exception:
            pass
        sys.exit(1)


if __name__ == "__main__":
    main()
