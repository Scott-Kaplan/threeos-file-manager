import os, sys, subprocess
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QListView,
    QSplitter,
    QFileSystemModel,
    QPushButton,
    QStyle,
)
from PySide6.QtCore import Qt


class FileManagerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dual Pane File Manager")
        self.resize(1200, 600)

        style = self.style()  # access to standard system icons

        # --- Default start folder: user's home directory ---
        self.start_dir = os.path.expanduser("~")

        # --- Left pane ---
        self.left_model = QFileSystemModel()
        self.left_model.setRootPath("")
        self.left_view = QListView()
        self.left_view.setModel(self.left_model)
        self.left_view.doubleClicked.connect(self.on_left_double_click)

        self.left_pathbar = QLineEdit(self.start_dir)
        self.left_pathbar.returnPressed.connect(self.on_left_path_entered)

        self.left_up_btn = QPushButton()
        self.left_up_btn.setIcon(style.standardIcon(QStyle.SP_ArrowUp))
        self.left_up_btn.setToolTip("Go up one directory")

        self.left_back_btn = QPushButton()
        self.left_back_btn.setIcon(style.standardIcon(QStyle.SP_ArrowBack))
        self.left_back_btn.setToolTip("Go back to previous folder")

        self.left_forward_btn = QPushButton()
        self.left_forward_btn.setIcon(style.standardIcon(QStyle.SP_ArrowForward))
        self.left_forward_btn.setToolTip("Go forward to next folder")

        self.left_up_btn.clicked.connect(self.on_left_up)
        self.left_back_btn.clicked.connect(self.on_left_back)
        self.left_forward_btn.clicked.connect(self.on_left_forward)

        self.left_history = [self.start_dir]
        self.left_history_index = 0

        left_nav_layout = QHBoxLayout()
        left_nav_layout.addWidget(self.left_up_btn)
        left_nav_layout.addWidget(self.left_back_btn)
        left_nav_layout.addWidget(self.left_forward_btn)
        left_nav_layout.addWidget(self.left_pathbar)

        left_layout = QVBoxLayout()
        left_layout.addLayout(left_nav_layout)
        left_layout.addWidget(self.left_view)

        left_widget = QWidget()
        left_widget.setLayout(left_layout)

        # --- Right pane ---
        self.right_model = QFileSystemModel()
        self.right_model.setRootPath("")
        self.right_view = QListView()
        self.right_view.setModel(self.right_model)
        self.right_view.doubleClicked.connect(self.on_right_double_click)

        self.right_pathbar = QLineEdit(self.start_dir)
        self.right_pathbar.returnPressed.connect(self.on_right_path_entered)

        self.right_up_btn = QPushButton()
        self.right_up_btn.setIcon(style.standardIcon(QStyle.SP_ArrowUp))
        self.right_up_btn.setToolTip("Go up one directory")

        self.right_back_btn = QPushButton()
        self.right_back_btn.setIcon(style.standardIcon(QStyle.SP_ArrowBack))
        self.right_back_btn.setToolTip("Go back to previous folder")

        self.right_forward_btn = QPushButton()
        self.right_forward_btn.setIcon(style.standardIcon(QStyle.SP_ArrowForward))
        self.right_forward_btn.setToolTip("Go forward to next folder")

        self.right_up_btn.clicked.connect(self.on_right_up)
        self.right_back_btn.clicked.connect(self.on_right_back)
        self.right_forward_btn.clicked.connect(self.on_right_forward)

        self.right_history = [self.start_dir]
        self.right_history_index = 0

        right_nav_layout = QHBoxLayout()
        right_nav_layout.addWidget(self.right_up_btn)
        right_nav_layout.addWidget(self.right_back_btn)
        right_nav_layout.addWidget(self.right_forward_btn)
        right_nav_layout.addWidget(self.right_pathbar)

        right_layout = QVBoxLayout()
        right_layout.addLayout(right_nav_layout)
        right_layout.addWidget(self.right_view)

        right_widget = QWidget()
        right_widget.setLayout(right_layout)

        # --- Splitter ---
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        self.setCentralWidget(splitter)

        # Initialize both panes
        self.set_left_root(self.start_dir, add_history=False)
        self.set_right_root(self.start_dir, add_history=False)

    # --- Cross-platform file opener ---
    def open_file(self, path):
        if sys.platform.startswith("win"):
            os.startfile(path)
        elif sys.platform.startswith("darwin"):  # macOS
            subprocess.run(["open", path])
        else:  # Linux and others
            subprocess.run(["xdg-open", path])

    # --- Navigation helpers ---
    def set_left_root(self, path, add_history=True):
        if os.path.exists(path):
            self.left_pathbar.setText(path)
            self.left_view.setRootIndex(self.left_model.index(path))
            if add_history:
                self.left_history = self.left_history[: self.left_history_index + 1]
                self.left_history.append(path)
                self.left_history_index += 1

    def set_right_root(self, path, add_history=True):
        if os.path.exists(path):
            self.right_pathbar.setText(path)
            self.right_view.setRootIndex(self.right_model.index(path))
            if add_history:
                self.right_history = self.right_history[: self.right_history_index + 1]
                self.right_history.append(path)
                self.right_history_index += 1

    # --- Path bar events ---
    def on_left_path_entered(self):
        self.set_left_root(self.left_pathbar.text())

    def on_right_path_entered(self):
        self.set_right_root(self.right_pathbar.text())

    # --- Double-click events ---
    def on_left_double_click(self, index):
        path = self.left_model.filePath(index)
        if os.path.isdir(path):
            self.set_left_root(path)
        else:
            self.open_file(path)

    def on_right_double_click(self, index):
        path = self.right_model.filePath(index)
        if os.path.isdir(path):
            self.set_right_root(path)
        else:
            self.open_file(path)

    # --- Up/Back/Forward buttons ---
    def on_left_up(self):
        current = self.left_pathbar.text()
        parent = os.path.dirname(current.rstrip("\\/"))
        if parent and os.path.exists(parent):
            self.set_left_root(parent)

    def on_right_up(self):
        current = self.right_pathbar.text()
        parent = os.path.dirname(current.rstrip("\\/"))
        if parent and os.path.exists(parent):
            self.set_right_root(parent)

    def on_left_back(self):
        if self.left_history_index > 0:
            self.left_history_index -= 1
            self.set_left_root(
                self.left_history[self.left_history_index], add_history=False
            )

    def on_left_forward(self):
        if self.left_history_index < len(self.left_history) - 1:
            self.left_history_index += 1
            self.set_left_root(
                self.left_history[self.left_history_index], add_history=False
            )

    def on_right_back(self):
        if self.right_history_index > 0:
            self.right_history_index -= 1
            self.set_right_root(
                self.right_history[self.right_history_index], add_history=False
            )

    def on_right_forward(self):
        if self.right_history_index < len(self.right_history) - 1:
            self.right_history_index += 1
            self.set_right_root(
                self.right_history[self.right_history_index], add_history=False
            )
