import sys
from PySide6.QtWidgets import QApplication
from filemanager.views import FileManagerWindow


def main():
    app = QApplication(sys.argv)
    window = FileManagerWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
