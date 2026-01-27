import sys
import os
from PySide6.QtWidgets import QApplication
from filemanager.views import FileManagerWindow


def main():
    app = QApplication(sys.argv)
    
    # Set application metadata
    app.setApplicationName("Dual Pane File Manager")
    app.setOrganizationName("PySide6")
    app.setApplicationDisplayName("Dual Pane File Manager")
    
    # On Windows, set AppUserModelID to separate from Python
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "PySide6.DualPaneFileManager"
            )
        except:
            pass
    
    window = FileManagerWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
