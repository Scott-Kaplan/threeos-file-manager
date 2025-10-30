import os, shutil
from PySide6.QtWidgets import QFileDialog, QMessageBox
from .utils import open_file


class FileActions:
    def __init__(self, parent):
        self.parent = parent  # reference to FileManagerWindow

    def get_active_view_and_path(self):
        view = (
            self.parent.left_view
            if self.parent.left_view.hasFocus()
            else self.parent.right_view
        )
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
        old_path = view.model().filePath(index)
        new_name, ok = QFileDialog.getSaveFileName(self.parent, "Rename", old_path)
        if ok and new_name:
            try:
                os.rename(old_path, new_name)
            except Exception as e:
                QMessageBox.warning(self.parent, "Error", str(e))

    def copy_item(self):
        src_view, src_dir = self.get_active_view_and_path()
        dst_dir = (
            self.parent.right_pathbar.text()
            if src_view == self.parent.left_view
            else self.parent.left_pathbar.text()
        )
        index = src_view.currentIndex()
        if not index.isValid():
            return
        src = src_view.model().filePath(index)
        try:
            if os.path.isdir(src):
                shutil.copytree(src, os.path.join(dst_dir, os.path.basename(src)))
            else:
                shutil.copy2(src, dst_dir)
        except Exception as e:
            QMessageBox.warning(self.parent, "Error", str(e))

    def move_item(self):
        src_view, src_dir = self.get_active_view_and_path()
        dst_dir = (
            self.parent.right_pathbar.text()
            if src_view == self.parent.left_view
            else self.parent.left_pathbar.text()
        )
        index = src_view.currentIndex()
        if not index.isValid():
            return
        src = src_view.model().filePath(index)
        try:
            shutil.move(src, dst_dir)
        except Exception as e:
            QMessageBox.warning(self.parent, "Error", str(e))

    def create_directory(self):
        _, active_dir = self.get_active_view_and_path()
        new_dir = os.path.join(active_dir, "NewFolder")
        try:
            os.makedirs(new_dir, exist_ok=True)
        except Exception as e:
            QMessageBox.warning(self.parent, "Error", str(e))

    def launch_terminal(self):
        _, cwd = self.get_active_view_and_path()
        import sys, subprocess

        try:
            if sys.platform.startswith("win"):
                subprocess.Popen(["cmd.exe"], cwd=cwd)
            elif sys.platform.startswith("darwin"):
                subprocess.Popen(["open", "-a", "Terminal", cwd])
            else:
                subprocess.Popen(["x-terminal-emulator"], cwd=cwd)
        except Exception as e:
            QMessageBox.warning(self.parent, "Error", str(e))
