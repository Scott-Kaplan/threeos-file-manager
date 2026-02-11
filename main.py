import sys
import os
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from filemanager.views import FileManagerWindow


def get_resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def main():
    # CRITICAL: Set Windows AppUserModelID BEFORE creating QApplication
    # This prevents Windows from grouping with python.exe and preserves the name
    if sys.platform == "win32":
        try:
            import ctypes

            # This makes Windows treat this as a unique app with our name
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "PySide6.DualPaneFileManager.1.0"
            )
        except Exception:
            pass  # Ignore if it fails on older Windows versions

    app = QApplication(sys.argv)

    # Set application metadata (used by Windows for taskbar)
    app.setApplicationName("Dual Pane File Manager")
    app.setOrganizationName("PySide6")
    app.setApplicationDisplayName("Dual Pane File Manager")

    # Set high-resolution icon for proper taskbar display
    icon_path = get_resource_path(os.path.join("resources", "icon.ico"))
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    window = FileManagerWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
