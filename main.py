import sys
import os

from filemanager.app_info import (
    APP_DISPLAY_NAME,
    APP_NAME,
    APP_USER_MODEL_ID,
)


def get_resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def configure_qt_runtime_environment():
    """Ensure Qt plugin paths resolve correctly on Windows dev runs."""
    if sys.platform != "win32":
        return

    if getattr(sys, "frozen", False):
        return

    try:
        import PySide6

        pyside_dir = os.path.dirname(PySide6.__file__)
        plugins_dir = os.path.join(pyside_dir, "plugins")
        platforms_dir = os.path.join(plugins_dir, "platforms")

        if os.path.isdir(plugins_dir):
            os.environ["QT_PLUGIN_PATH"] = plugins_dir
        if os.path.isdir(platforms_dir):
            os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = platforms_dir

        current_path = os.environ.get("PATH", "")
        path_parts = current_path.split(os.pathsep) if current_path else []
        if pyside_dir not in path_parts:
            os.environ["PATH"] = (
                pyside_dir + os.pathsep + current_path if current_path else pyside_dir
            )
    except Exception:
        pass


def main():
    # CRITICAL: Set Windows AppUserModelID BEFORE creating QApplication
    # This prevents Windows from grouping with python.exe and preserves the name
    if sys.platform == "win32":
        try:
            import ctypes

            # This makes Windows treat this as a unique app with our name
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                APP_USER_MODEL_ID
            )
        except Exception:
            pass  # Ignore if it fails on older Windows versions

    configure_qt_runtime_environment()

    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication
    from filemanager.views import FileManagerWindow

    app = QApplication(sys.argv)

    # Set application metadata (used by Windows for taskbar)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_NAME)
    app.setApplicationDisplayName(APP_DISPLAY_NAME)

    # Set high-resolution icon for proper taskbar display
    icon_path = get_resource_path(os.path.join("resources", "icon.ico"))
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    window = FileManagerWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
