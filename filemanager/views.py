import os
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
    QSizePolicy,
)
from PySide6.QtCore import Qt
from .utils import open_file
from .actions import FileActions


class FileManagerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dual Pane File Manager")
        self.resize(1200, 700)

        style = self.style()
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
        self.left_back_btn = QPushButton()
        self.left_back_btn.setIcon(style.standardIcon(QStyle.SP_ArrowBack))
        self.left_forward_btn = QPushButton()
        self.left_forward_btn.setIcon(style.standardIcon(QStyle.SP_ArrowForward))

        self.left_up_btn.clicked.connect(self.on_left_up)
        self.left_back_btn.clicked.connect(self.on_left_back)
        self.left_forward_btn.clicked.connect(self.on_left_forward)

        self.left_history = [self.start_dir]
        self.left_history_index = 0

        left_nav = QHBoxLayout()
        for w in (
            self.left_up_btn,
            self.left_back_btn,
            self.left_forward_btn,
            self.left_pathbar,
        ):
            left_nav.addWidget(w)

        left_layout = QVBoxLayout()
        left_layout.addLayout(left_nav)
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
        self.right_back_btn = QPushButton()
        self.right_back_btn.setIcon(style.standardIcon(QStyle.SP_ArrowBack))
        self.right_forward_btn = QPushButton()
        self.right_forward_btn.setIcon(style.standardIcon(QStyle.SP_ArrowForward))

        self.right_up_btn.clicked.connect(self.on_right_up)
        self.right_back_btn.clicked.connect(self.on_right_back)
        self.right_forward_btn.clicked.connect(self.on_right_forward)

        self.right_history = [self.start_dir]
        self.right_history_index = 0

        right_nav = QHBoxLayout()
        for w in (
            self.right_up_btn,
            self.right_back_btn,
            self.right_forward_btn,
            self.right_pathbar,
        ):
            right_nav.addWidget(w)

        right_layout = QVBoxLayout()
        right_layout.addLayout(right_nav)
        right_layout.addWidget(self.right_view)

        right_widget = QWidget()
        right_widget.setLayout(right_layout)

        # --- Splitter (no border) ---
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.addWidget(left_widget)
        self.splitter.addWidget(right_widget)
        # intentionally no splitter.setStyleSheet call so there is no border

        # --- Bottom command bar ---
        self.actions = FileActions(self)

        self.buttons_layout = QHBoxLayout()
        self.buttons_layout.setContentsMargins(0, 8, 0, 0)
        self.buttons_layout.setSpacing(12)

        self.rename_btn = QPushButton("Rename")
        self.copy_btn = QPushButton("Copy")
        self.move_btn = QPushButton("Move")
        self.mkdir_btn = QPushButton("New Dir")
        self.term_btn = QPushButton("Terminal")

        button_style = """
        QPushButton {
            background-color: #2d89ef;
            color: white;
            font-size: 14px;
            font-weight: bold;
            padding: 8px 16px;
            border-radius: 4px;
        }
        QPushButton:hover {
            background-color: #1e5cb3;
        }
        """
        for btn in (
            self.rename_btn,
            self.copy_btn,
            self.move_btn,
            self.mkdir_btn,
            self.term_btn,
        ):
            btn.setStyleSheet(button_style)
            btn.setMinimumHeight(40)
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            self.buttons_layout.addWidget(btn)

        self.buttons_widget = QWidget()
        self.buttons_widget.setLayout(self.buttons_layout)
        # ensure no border on buttons widget
        self.buttons_widget.setStyleSheet("")
        self.buttons_widget.setFixedHeight(60)

        # --- Content container with margins (layout-based approach) ---
        content = QWidget()
        content_layout = QVBoxLayout(content)
        # content_layout.setContentsMargins(50, 20, 50, 20)  # left, top, right, bottom
        content_layout.setContentsMargins(8, 12, 8, 12)  # left, top, right, bottom
        content_layout.setSpacing(8)
        content_layout.addWidget(self.splitter, stretch=1)
        # Put the button bar into the same layout so Qt keeps them aligned
        content_layout.addWidget(self.buttons_widget, stretch=0)
        # background only, no borders
        content.setStyleSheet("background-color: #f8f8f8;")

        # --- Main layout ---
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_layout.addWidget(content)

        container = QWidget()
        container.setLayout(main_layout)
        # ensure no outer border
        container.setStyleSheet("")
        self.setCentralWidget(container)

        # Apply thin, arrowless scrollbar style to both list views (modern look)
        thin_scrollbar_qss = """
        /* Base: narrow, transparent track so scrollbar feels unobtrusive */
        QScrollBar:vertical {
            width: 10px;
            background: transparent;
            margin: 0px;
        }

        /* Remove arrows / line areas */
        QScrollBar::sub-line:vertical, QScrollBar::add-line:vertical {
            height: 0px;
            background: none;
            border: none;
        }

        /* Remove any arrow images */
        QScrollBar::up-arrow, QScrollBar::down-arrow {
            width: 0; height: 0;
        }

        /* Track: keep it transparent so the thumb floats */
        QScrollBar::add-page, QScrollBar::sub-page {
            background: transparent;
        }

        /* Thumb: subtle, rounded, slightly elevated on hover */
        QScrollBar::handle:vertical {
            background: rgba(120,120,120,0.35);
            min-height: 18px;
            border-radius: 6px;
            margin: 3px 1px;
        }

        /* Hover/pressed states */
        QScrollBar::handle:vertical:hover {
            background: rgba(100,100,100,0.55);
        }
        QScrollBar::handle:vertical:pressed {
            background: rgba(80,80,80,0.75);
        }

        /* Make sure corner where scrollbars meet stays invisible */
        QScrollBar:horizontal, QScrollBar:vertical {
            border: none;
        }

        /* Small padding so items don't sit flush against the thumb area */
        QListView {
            padding-right: 6px;
        }
        """
        # Apply to both views
        self.left_view.setStyleSheet(self.left_view.styleSheet() + thin_scrollbar_qss)
        self.right_view.setStyleSheet(self.right_view.styleSheet() + thin_scrollbar_qss)

        # Optional: smoother per-pixel scrolling and as-needed policy
        self.left_view.setVerticalScrollMode(QListView.ScrollPerPixel)
        self.right_view.setVerticalScrollMode(QListView.ScrollPerPixel)
        self.left_view.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.right_view.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        # Initialize both panes
        self.set_left_root(self.start_dir, add_history=False)
        self.set_right_root(self.start_dir, add_history=False)

        # Connect bottom bar actions
        self.rename_btn.clicked.connect(self.actions.rename_item)
        self.copy_btn.clicked.connect(self.actions.copy_item)
        self.move_btn.clicked.connect(self.actions.move_item)
        self.mkdir_btn.clicked.connect(self.actions.create_directory)
        self.term_btn.clicked.connect(self.actions.launch_terminal)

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
            open_file(path)

    def on_right_double_click(self, index):
        path = self.right_model.filePath(index)
        if os.path.isdir(path):
            self.set_right_root(path)
        else:
            open_file(path)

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
