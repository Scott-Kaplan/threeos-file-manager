import os, shutil
from PySide6.QtWidgets import QFileDialog, QMessageBox
from PySide6.QtCore import QTimer
from send2trash import send2trash
from .utils import open_file


class FileActions:
    def __init__(self, parent):
        self.parent = parent  # reference to FileManagerWindow

    def _get_file_path(self, view, index):
        """Helper to get file path from index, handling proxy models."""
        model = view.model()
        # Check if this is a proxy model
        if hasattr(model, "mapToSource"):
            source_index = model.mapToSource(index)
            source_model = model.sourceModel()
            return source_model.filePath(source_index)
        else:
            return model.filePath(index)

    def _get_model_index(self, view, path):
        """Helper to get model index from path, handling proxy models."""
        model = view.model()
        if hasattr(model, "mapFromSource"):
            source_model = model.sourceModel()
            source_index = source_model.index(path)
            return model.mapFromSource(source_index)
        else:
            return model.index(path)

    def get_active_view_and_path(self):
        # Use the last active view that was focused
        if self.parent.last_active_view is not None:
            view = self.parent.last_active_view
        # Fallback to checking which view has a selection
        elif self.parent.left_view.currentIndex().isValid():
            view = self.parent.left_view
        elif self.parent.right_view.currentIndex().isValid():
            view = self.parent.right_view
        else:
            # Default to left view
            view = self.parent.left_view

        pathbar = (
            self.parent.left_pathbar
            if view == self.parent.left_view
            else self.parent.right_pathbar
        )
        return view, pathbar.text()

    def rename_item(self):
        view, _ = self.get_active_view_and_path()
        index = view.currentIndex()
        if not index.isValid():
            return
        # Start inline editing on the selected item
        view.edit(index)

    def copy_item(self):
        src_view, src_dir = self.get_active_view_and_path()
        dst_view = (
            self.parent.right_view
            if src_view == self.parent.left_view
            else self.parent.left_view
        )
        dst_dir = (
            self.parent.right_pathbar.text()
            if src_view == self.parent.left_view
            else self.parent.left_pathbar.text()
        )
        index = src_view.currentIndex()
        if not index.isValid():
            return
        src = self._get_file_path(src_view, index)
        try:
            if os.path.isdir(src):
                dest_path = os.path.join(dst_dir, os.path.basename(src))
                shutil.copytree(src, dest_path)
            else:
                dest_path = os.path.join(dst_dir, os.path.basename(src))
                shutil.copy2(src, dst_dir)
            # Select the newly copied item in the destination view
            QTimer.singleShot(
                100, lambda: self._select_item_in_view(dst_view, dest_path)
            )
        except Exception as e:
            QMessageBox.warning(self.parent, "Error", str(e))

    def move_item(self):
        src_view, src_dir = self.get_active_view_and_path()
        dst_view = (
            self.parent.right_view
            if src_view == self.parent.left_view
            else self.parent.left_view
        )
        dst_dir = (
            self.parent.right_pathbar.text()
            if src_view == self.parent.left_view
            else self.parent.left_pathbar.text()
        )
        index = src_view.currentIndex()
        if not index.isValid():
            QMessageBox.warning(self.parent, "Error", "No item selected.")
            return
        src = self._get_file_path(src_view, index)
        # Normalize paths to handle Windows long path prefixes
        src = os.path.normpath(src)
        dst_dir = os.path.normpath(dst_dir)
        src_name = os.path.basename(src)
        dst_path = os.path.join(dst_dir, src_name)

        # Don't move if source and destination are the same directory
        if os.path.dirname(src) == dst_dir:
            QMessageBox.warning(
                self.parent, "Error", "Source and destination are the same folder."
            )
            return

        # Check if destination already exists
        if os.path.exists(dst_path):
            QMessageBox.warning(
                self.parent,
                "Error",
                f"'{src_name}' already exists in the destination folder.",
            )
            return

        try:
            shutil.move(src, dst_dir)
            # Clear selection in source view
            src_view.clearSelection()
            src_view.setCurrentIndex(src_view.model().index(-1, -1))
            # Select the moved item in the destination view
            QTimer.singleShot(
                100, lambda: self._select_item_in_view(dst_view, dst_path)
            )
        except Exception as e:
            QMessageBox.warning(self.parent, "Error", str(e))

    def _select_item_in_view(self, view, item_path):
        """Helper to select an item in a view by its path."""
        index = self._get_model_index(view, item_path)
        if index.isValid():
            view.setCurrentIndex(index)
            view.scrollTo(index)

    def _select_and_rename_item(self, view, item_path):
        """Helper to select an item and put it in rename mode."""
        index = self._get_model_index(view, item_path)
        if index.isValid():
            view.setCurrentIndex(index)
            view.scrollTo(index)
            view.edit(index)

    def create_directory(self):
        view, active_dir = self.get_active_view_and_path()
        new_dir = os.path.join(active_dir, "NewFolder")
        try:
            os.makedirs(new_dir, exist_ok=True)
            # Find and select the newly created directory, then start editing
            model = view.model()
            # Give the file system a moment to update
            QTimer.singleShot(
                100, lambda: self._start_rename_new_folder(view, model, new_dir)
            )
        except Exception as e:
            QMessageBox.warning(self.parent, "Error", str(e))

    def _start_rename_new_folder(self, view, model, new_dir):
        """Helper to find and edit the newly created folder."""
        index = self._get_model_index(view, new_dir)
        if index.isValid():
            view.setCurrentIndex(index)
            view.scrollTo(index)
            view.edit(index)

    def create_file(self):
        view, active_dir = self.get_active_view_and_path()
        new_file = os.path.join(active_dir, "NewFile.txt")
        try:
            # Create an empty file
            open(new_file, "a").close()
            # Find and select the newly created file, then start editing
            model = view.model()
            # Give the file system a moment to update
            QTimer.singleShot(
                100, lambda: self._start_rename_new_folder(view, model, new_file)
            )
        except Exception as e:
            QMessageBox.warning(self.parent, "Error", str(e))

    def launch_terminal(self):
        _, cwd = self.get_active_view_and_path()
        import sys, subprocess, shutil

        try:
            if sys.platform.startswith("win"):
                # Use CREATE_NEW_CONSOLE to open in a new window
                subprocess.Popen(
                    ["cmd.exe"], cwd=cwd, creationflags=subprocess.CREATE_NEW_CONSOLE
                )
            elif sys.platform.startswith("darwin"):
                subprocess.Popen(["open", "-a", "Terminal", cwd])
            else:
                # Linux: Try mate-terminal first, then fallback to x-terminal-emulator
                if shutil.which("mate-terminal"):
                    subprocess.Popen(["mate-terminal", "--working-directory=" + cwd])
                else:
                    subprocess.Popen(["x-terminal-emulator"], cwd=cwd)
        except Exception as e:
            QMessageBox.warning(self.parent, "Error", str(e))

    def launch_bash(self):
        _, cwd = self.get_active_view_and_path()
        import sys, subprocess, shutil

        try:
            if sys.platform.startswith("win"):
                # Look specifically for git-bash.exe to get the traditional Git Bash window
                git_bash_paths = [
                    os.path.expanduser(r"~\AppData\Local\Programs\Git\git-bash.exe"),
                    r"C:\Program Files\Git\git-bash.exe",
                    r"C:\Program Files (x86)\Git\git-bash.exe",
                ]

                # First check if git-bash.exe is in PATH
                bash_exe = shutil.which("git-bash")

                # If not in PATH, check common installation locations
                if not bash_exe:
                    for path in git_bash_paths:
                        if os.path.exists(path):
                            bash_exe = path
                            break

                if bash_exe:
                    # Use --cd to set the working directory for git-bash.exe
                    subprocess.Popen([bash_exe, "--cd=" + cwd])
                else:
                    QMessageBox.warning(
                        self.parent,
                        "Error",
                        "Git Bash not found. Please install Git for Windows.",
                    )
            elif sys.platform.startswith("darwin"):
                subprocess.Popen(["open", "-a", "Terminal", cwd])
            else:
                # Linux: Launch bash in terminal (fallback)
                subprocess.Popen(["bash"], cwd=cwd)
        except Exception as e:
            QMessageBox.warning(self.parent, "Error", str(e))

    def delete_item(self):
        view, _ = self.get_active_view_and_path()
        index = view.currentIndex()
        if not index.isValid():
            return
        path = self._get_file_path(view, index)
        # Normalize the path to remove long path prefix and ensure correct format
        path = os.path.normpath(path)
        file_name = os.path.basename(path)

        # Confirm deletion
        reply = QMessageBox.question(
            self.parent,
            "Move to Trash",
            f"Move '{file_name}' to trash?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )

        if reply == QMessageBox.Yes:
            try:
                send2trash(path)
            except Exception as e:
                QMessageBox.warning(self.parent, "Error", str(e))

    def open_with_vscode(self):
        view, _ = self.get_active_view_and_path()
        index = view.currentIndex()
        if not index.isValid():
            return
        path = self._get_file_path(view, index)
        path = os.path.normpath(path)

        import sys, subprocess, shutil

        try:
            # Try to find VS Code executable
            vscode_exe = shutil.which("code")

            if not vscode_exe:
                # Check common installation paths
                if sys.platform.startswith("win"):
                    vscode_paths = [
                        os.path.expanduser(
                            r"~\AppData\Local\Programs\Microsoft VS Code\Code.exe"
                        ),
                        r"C:\Program Files\Microsoft VS Code\Code.exe",
                        r"C:\Program Files (x86)\Microsoft VS Code\Code.exe",
                    ]
                    for vscode_path in vscode_paths:
                        if os.path.exists(vscode_path):
                            vscode_exe = vscode_path
                            break
                elif sys.platform.startswith("darwin"):
                    vscode_exe = "/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code"
                    if not os.path.exists(vscode_exe):
                        vscode_exe = None

            if vscode_exe:
                # On Windows, use CREATE_NO_WINDOW to prevent console window from appearing
                if sys.platform.startswith("win"):
                    subprocess.Popen([vscode_exe, path], creationflags=subprocess.CREATE_NO_WINDOW)
                else:
                    subprocess.Popen([vscode_exe, path])
            else:
                QMessageBox.warning(
                    self.parent,
                    "Error",
                    "Visual Studio Code not found. Please install VS Code or ensure 'code' is in PATH.",
                )
        except Exception as e:
            QMessageBox.warning(self.parent, "Error", str(e))

    def show_in_explorer(self):
        """Show the selected file/folder in the native file explorer with Windows context menu access."""
        import sys, subprocess

        view, _ = self.get_active_view_and_path()
        index = view.currentIndex()
        if not index.isValid():
            return
        path = self._get_file_path(view, index)
        path = os.path.normpath(path)

        try:
            if sys.platform.startswith("win"):
                # Use Windows Explorer's /select flag to open Explorer and select the file
                # This allows the user to then right-click and get the native context menu
                subprocess.Popen(["explorer", "/select,", path], creationflags=subprocess.CREATE_NO_WINDOW)
            elif sys.platform.startswith("darwin"):
                # macOS: reveal in Finder
                subprocess.Popen(["open", "-R", path])
            else:
                # Linux: open parent directory (context menu varies by desktop environment)
                parent_dir = os.path.dirname(path)
                subprocess.Popen(["xdg-open", parent_dir])
        except Exception as e:
            QMessageBox.warning(self.parent, "Error", str(e))

    def show_properties(self):
        """Show the properties dialog for the selected file/folder."""
        import sys, subprocess

        view, _ = self.get_active_view_and_path()
        index = view.currentIndex()
        if not index.isValid():
            return
        path = self._get_file_path(view, index)
        path = os.path.normpath(path)

        try:
            if sys.platform.startswith("win"):
                # Use Windows API via ctypes to show properties dialog
                import ctypes
                from ctypes import wintypes

                # Define SHELLEXECUTEINFO structure
                class SHELLEXECUTEINFO(ctypes.Structure):
                    _fields_ = [
                        ("cbSize", wintypes.DWORD),
                        ("fMask", wintypes.ULONG),
                        ("hwnd", wintypes.HWND),
                        ("lpVerb", wintypes.LPCWSTR),
                        ("lpFile", wintypes.LPCWSTR),
                        ("lpParameters", wintypes.LPCWSTR),
                        ("lpDirectory", wintypes.LPCWSTR),
                        ("nShow", ctypes.c_int),
                        ("hInstApp", wintypes.HINSTANCE),
                        ("lpIDList", ctypes.c_void_p),
                        ("lpClass", wintypes.LPCWSTR),
                        ("hkeyClass", wintypes.HKEY),
                        ("dwHotKey", wintypes.DWORD),
                        ("hIconOrMonitor", wintypes.HANDLE),
                        ("hProcess", wintypes.HANDLE),
                    ]

                SEE_MASK_INVOKEIDLIST = 0x0000000C
                SEE_MASK_NOCLOSEPROCESS = 0x00000040
                SEE_MASK_FLAG_NO_UI = 0x00000400

                sei = SHELLEXECUTEINFO()
                sei.cbSize = ctypes.sizeof(sei)
                sei.fMask = SEE_MASK_INVOKEIDLIST | SEE_MASK_NOCLOSEPROCESS
                sei.hwnd = None
                sei.lpVerb = "properties"
                sei.lpFile = path
                sei.lpParameters = None
                sei.lpDirectory = None
                sei.nShow = 1
                sei.hInstApp = None

                ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(sei))

            elif sys.platform.startswith("darwin"):
                # macOS: show info window
                subprocess.Popen(["open", "-a", "Finder", path])
                # Use AppleScript to show Get Info
                applescript = f"""
                tell application "Finder"
                    activate
                    open information window of (POSIX file "{path}" as alias)
                end tell
                """
                subprocess.Popen(["osascript", "-e", applescript])
            else:
                # Linux: try different file managers
                # Try Nautilus (GNOME) first
                try:
                    subprocess.Popen(["nautilus", "--properties", path])
                except FileNotFoundError:
                    # Try Dolphin (KDE)
                    try:
                        subprocess.Popen(["dolphin", "--select", "--properties", path])
                    except FileNotFoundError:
                        # Fallback: just open the file manager
                        QMessageBox.warning(
                            self.parent,
                            "Info",
                            "Properties dialog may not be supported on this desktop environment.",
                        )
        except Exception as e:
            QMessageBox.warning(self.parent, "Error", str(e))

    def copy_to_clipboard(self):
        """Copy selected file/folder path to internal clipboard (Ctrl+C)."""
        view, _ = self.get_active_view_and_path()
        index = view.currentIndex()
        if not index.isValid():
            return
        path = self._get_file_path(view, index)
        self.parent.clipboard_path = os.path.normpath(path)

    def paste_from_clipboard(self):
        """Paste file/folder from clipboard to same directory (Ctrl+V)."""
        if self.parent.clipboard_path is None:
            return

        src = self.parent.clipboard_path
        if not os.path.exists(src):
            QMessageBox.warning(
                self.parent, "Error", "The copied item no longer exists."
            )
            self.parent.clipboard_path = None
            return

        # Get the current directory from the active view
        view, current_dir = self.get_active_view_and_path()

        # Create destination path with unique name
        src_name = os.path.basename(src)
        dest_path = self._get_unique_path(current_dir, src_name)

        try:
            if os.path.isdir(src):
                shutil.copytree(src, dest_path)
            else:
                shutil.copy2(src, dest_path)

            # Select the newly pasted item and start rename mode
            QTimer.singleShot(
                100, lambda: self._select_and_rename_item(view, dest_path)
            )
        except Exception as e:
            QMessageBox.warning(self.parent, "Error", str(e))

    def _get_unique_path(self, directory, filename):
        """Generate a unique filename by appending _copy or _copy (n)."""
        name, ext = os.path.splitext(filename)

        # Try adding _copy first
        new_name = f"{name}_copy{ext}"
        new_path = os.path.join(directory, new_name)

        if not os.path.exists(new_path):
            return new_path

        # If _copy exists, try _copy (1), _copy (2), etc.
        counter = 1
        while True:
            new_name = f"{name}_copy ({counter}){ext}"
            new_path = os.path.join(directory, new_name)
            if not os.path.exists(new_path):
                return new_path
            counter += 1
