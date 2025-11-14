import os
from PySide6.QtCore import Qt, QRect, QEvent, QPoint
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QMouseEvent, QCursor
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

from .utils import open_file
from .actions import FileActions

# Visual parameters
THUMB_WIDTH = 12
THUMB_MIN_HEIGHT = 16
THUMB_INSET = 2
THUMB_COLOR = QColor(120, 120, 120, int(0.42 * 255))
THUMB_HOVER_COLOR = QColor(110, 110, 110, int(0.56 * 255))
THUMB_PRESS_COLOR = QColor(95, 95, 95, int(0.72 * 255))

# Debug toggle: set True to show outlines and print geometry
DEBUG_VIS = True


class ViewportThumb(QWidget):
    def __init__(self, viewport: QWidget, view: QListView):
        super().__init__(viewport)
        self.view = view
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setMouseTracking(True)

        self._hover = False
        self._pressed = False
        self._dragging = False
        self._pointer_to_thumb_center = 0.0

        vsb = self.view.verticalScrollBar()
        vsb.rangeChanged.connect(self._on_vsb_changed)
        vsb.valueChanged.connect(self._on_vsb_changed)
        viewport.installEventFilter(self)

        # hide native scrollbar and reserve exact viewport margin
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        reserve = THUMB_WIDTH + THUMB_INSET
        self.view.setViewportMargins(0, 0, reserve, 0)

        if DEBUG_VIS:
            print("DEBUG: ViewportThumb created; reserve:", reserve)

        self.hide()

    def _on_vsb_changed(self, *a):
        if self._dragging:
            self.update()
            return
        self._update_geometry_and_visibility()

    def _update_geometry_and_visibility(self):
        vsb = self.view.verticalScrollBar()
        if vsb.maximum() <= 0:
            self.hide()
            return

        vp = self.parent()
        vp_rect = vp.rect()  # viewport-local

        sb_w = THUMB_WIDTH
        x = vp_rect.right() - sb_w - THUMB_INSET
        y = vp_rect.top() + THUMB_INSET
        w = sb_w
        h = max(40, vp_rect.height() - 2 * THUMB_INSET)

        if w <= 0 or h <= 0:
            self.hide()
            return

        geom = self.geometry()
        nx, ny, nw, nh = int(x), int(y), int(w), int(h)
        if (geom.x(), geom.y(), geom.width(), geom.height()) != (nx, ny, nw, nh):
            self.setGeometry(nx, ny, nw, nh)
            if DEBUG_VIS:
                print("DEBUG: setGeometry overlay ->", (nx, ny, nw, nh))

        # debug print viewport vs overlay global rects
        if DEBUG_VIS:
            vp_global = vp.mapToGlobal(vp.rect().topLeft())
            ov_global = self.mapToGlobal(self.rect().topLeft())
            print("DEBUG: VP rect (local):", vp_rect, "VP top-left global:", vp_global)
            print("DEBUG: OV rect (local):", self.rect(), "OV top-left global:", ov_global)

        self.show()
        self.update()

    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Resize, QEvent.Show):
            if DEBUG_VIS:
                print("DEBUG: viewport event", event.type())
            self._update_geometry_and_visibility()
            return False

        if event.type() == QEvent.Wheel:
            vsb = self.view.verticalScrollBar()
            delta = event.angleDelta().y()
            step = vsb.singleStep() or max(10, int(self.parent().height() * 0.05))
            vsb.setValue(vsb.value() - int(delta / 120.0 * step))
            return True

        return super().eventFilter(obj, event)

    def paintEvent(self, ev: QPaintEvent):
        # draw debug outlines behind the thumb if enabled
        if DEBUG_VIS:
            p0 = QPainter(self.parent())
            p0.setPen(QColor(0, 120, 215, 160))  # semi blue for viewport border
            vp_rect = self.parent().rect()
            p0.drawRect(vp_rect.adjusted(0, 0, -1, -1))
            p0.end()

            # draw overlay magenta outline on this widget (parented to viewport)
            p1 = QPainter(self)
            p1.setPen(QColor(255, 0, 255, 200))
            p1.drawRect(self.rect().adjusted(0, 0, -1, -1))
            p1.end()

        vsb = self.view.verticalScrollBar()
        vmin, vmax = vsb.minimum(), vsb.maximum()
        if vmax <= vmin:
            return

        area = self.rect()
        page = vsb.pageStep()
        total = max(1, vmax - vmin + page)
        thumb_h = max(THUMB_MIN_HEIGHT, int(area.height() * (page / total)))
        value = vsb.value()
        travel = max(1, area.height() - thumb_h - 6)
        thumb_y = int((value - vmin) / max(1, vmax - vmin) * travel) + 3

        color = THUMB_PRESS_COLOR if self._pressed else (THUMB_HOVER_COLOR if self._hover else THUMB_COLOR)

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(color)
        p.drawRoundedRect(QRect(1, thumb_y, area.width() - 2, thumb_h), 6, 6)
        p.end()

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def _thumb_geometry(self):
        vsb = self.view.verticalScrollBar()
        vmin, vmax = vsb.minimum(), vsb.maximum()
        area_h = max(1, self.height())
        page = vsb.pageStep()
        thumb_h = max(THUMB_MIN_HEIGHT, int(area_h * (page / max(1, vmax - vmin + page))))
        travel = max(1, area_h - thumb_h - 6)
        value = vsb.value()
        thumb_top = int((value - vmin) / max(1, vmax - vmin) * travel) + 3
        return thumb_top, thumb_h, travel

    def mousePressEvent(self, e: QMouseEvent):
        if e.button() != Qt.LeftButton:
            return super().mousePressEvent(e)

        vsb = self.view.verticalScrollBar()
        vmin, vmax = vsb.minimum(), vsb.maximum()
        if vmax <= vmin:
            return

        thumb_top, thumb_h, travel = self._thumb_geometry()
        thumb_rect = QRect(1, thumb_top, self.width() - 2, thumb_h)

        if DEBUG_VIS:
            print("DEBUG: mousePress pos", e.pos(), "thumb_top,height,travel", (thumb_top, thumb_h, travel))
            # global positions
            vp = self.parent()
            print("DEBUG: viewport global top-left", vp.mapToGlobal(vp.rect().topLeft()))
            print("DEBUG: overlay global top-left", self.mapToGlobal(self.rect().topLeft()))
            print("DEBUG: scrollbar range/min/max/value", (vmin, vmax, vsb.value()))

        if not thumb_rect.contains(e.pos()):
            if e.pos().y() < thumb_top:
                vsb.setValue(max(vmin, vsb.value() - vsb.pageStep()))
            else:
                vsb.setValue(min(vmax, vsb.value() + vsb.pageStep()))
            return

        self._pressed = True
        self._dragging = True
        self._pointer_to_thumb_center = e.pos().y() - (thumb_top + thumb_h / 2.0)
        if DEBUG_VIS:
            print("DEBUG: start drag pointer_to_center", self._pointer_to_thumb_center)
        self.setCursor(QCursor(Qt.ClosedHandCursor))
        self.grabMouse()
        self.update()
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e: QMouseEvent):
        if not self._dragging:
            return super().mouseMoveEvent(e)

        vsb = self.view.verticalScrollBar()
        vmin, vmax = vsb.minimum(), vsb.maximum()
        if vmax <= vmin:
            return

        area_h = max(1, self.height())
        page = vsb.pageStep()
        thumb_h = max(THUMB_MIN_HEIGHT, int(area_h * (page / max(1, vmax - vmin + page))))
        travel = max(1, area_h - thumb_h - 6)

        py = e.pos().y()
        target_thumb_center_y = py - self._pointer_to_thumb_center
        min_center = 3 + (thumb_h / 2.0)
        max_center = 3 + travel + (thumb_h / 2.0)
        if target_thumb_center_y < min_center: target_thumb_center_y = min_center
        if target_thumb_center_y > max_center: target_thumb_center_y = max_center

        center_rel = target_thumb_center_y - (3 + thumb_h / 2.0)
        frac = center_rel / float(travel) if travel > 0 else 0.0
        new_val = int(round(vmin + frac * (vmax - vmin)))
        new_val = max(vmin, min(vmax, new_val))
        if DEBUG_VIS:
            print("DEBUG: mouseMove py", py, "target_center", target_thumb_center_y, "frac", frac, "new_val", new_val)
        if vsb.value() != new_val:
            vsb.setValue(new_val)
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e: QMouseEvent):
        if e.button() == Qt.LeftButton and self._dragging:
            if DEBUG_VIS:
                print("DEBUG: mouseRelease; final scrollbar value", self.view.verticalScrollBar().value())
            self._pressed = False
            self._dragging = False
            self.releaseMouse()
            self.setCursor(QCursor(Qt.ArrowCursor))
            self.update()
        super().mouseReleaseEvent(e)


class FileManagerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dual Pane File Manager")
        self.resize(1200, 700)

        style = self.style()
        self.start_dir = os.path.expanduser("~")

        # --- Left pane setup ---
        self.left_model = QFileSystemModel()
        self.left_model.setRootPath("")
        self.left_view = QListView()
        self.left_view.setModel(self.left_model)
        self.left_view.doubleClicked.connect(self.on_left_double_click)

        self.left_pathbar = QLineEdit(self.start_dir)
        self.left_pathbar.returnPressed.connect(self.on_left_path_entered)

        self.left_up_btn = QPushButton(); self.left_up_btn.setIcon(style.standardIcon(QStyle.SP_ArrowUp))
        self.left_back_btn = QPushButton(); self.left_back_btn.setIcon(style.standardIcon(QStyle.SP_ArrowBack))
        self.left_forward_btn = QPushButton(); self.left_forward_btn.setIcon(style.standardIcon(QStyle.SP_ArrowForward))
        self.left_up_btn.clicked.connect(self.on_left_up)
        self.left_back_btn.clicked.connect(self.on_left_back)
        self.left_forward_btn.clicked.connect(self.on_left_forward)

        left_nav = QHBoxLayout()
        left_nav.setContentsMargins(0, 0, 0, 0)
        left_nav.setSpacing(6)
        for w in (self.left_up_btn, self.left_back_btn, self.left_forward_btn, self.left_pathbar):
            left_nav.addWidget(w)

        left_layout = QVBoxLayout()
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)
        left_layout.addLayout(left_nav)

        left_top_pad = QWidget()
        left_top_pad.setFixedHeight(14)
        left_top_pad.setStyleSheet("background: transparent; border: none;")
        left_layout.addWidget(left_top_pad)

        self.left_view.setFrameShape(QListView.NoFrame)
        self.left_view.setStyleSheet("QListView { background: transparent; border: none; outline: none; }")
        left_layout.addWidget(self.left_view)

        left_widget = QWidget()
        left_widget.setLayout(left_layout)
        left_widget.setStyleSheet("background: white; border: 1px solid #ececec; border-radius: 4px; padding: 8px;")

        # --- Right pane setup ---
        self.right_model = QFileSystemModel()
        self.right_model.setRootPath("")
        self.right_view = QListView()
        self.right_view.setModel(self.right_model)
        self.right_view.doubleClicked.connect(self.on_right_double_click)

        self.right_pathbar = QLineEdit(self.start_dir)
        self.right_pathbar.returnPressed.connect(self.on_right_path_entered)

        self.right_up_btn = QPushButton(); self.right_up_btn.setIcon(style.standardIcon(QStyle.SP_ArrowUp))
        self.right_back_btn = QPushButton(); self.right_back_btn.setIcon(style.standardIcon(QStyle.SP_ArrowBack))
        self.right_forward_btn = QPushButton(); self.right_forward_btn.setIcon(style.standardIcon(QStyle.SP_ArrowForward))
        self.right_up_btn.clicked.connect(self.on_right_up)
        self.right_back_btn.clicked.connect(self.on_right_back)
        self.right_forward_btn.clicked.connect(self.on_right_forward)

        right_nav = QHBoxLayout()
        right_nav.setContentsMargins(0, 0, 0, 0)
        right_nav.setSpacing(6)
        for w in (self.right_up_btn, self.right_back_btn, self.right_forward_btn, self.right_pathbar):
            right_nav.addWidget(w)

        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)
        right_layout.addLayout(right_nav)

        right_top_pad = QWidget()
        right_top_pad.setFixedHeight(14)
        right_top_pad.setStyleSheet("background: transparent; border: none;")
        right_layout.addWidget(right_top_pad)

        self.right_view.setFrameShape(QListView.NoFrame)
        self.right_view.setStyleSheet("QListView { background: transparent; border: none; outline: none; }")
        right_layout.addWidget(self.right_view)

        right_widget = QWidget()
        right_widget.setLayout(right_layout)
        right_widget.setStyleSheet("background: white; border: 1px solid #ececec; border-radius: 4px; padding: 8px;")

        # --- Splitter + bottom bar ---
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.addWidget(left_widget)
        self.splitter.addWidget(right_widget)
        self.splitter.setHandleWidth(20)
        self.splitter.setStyleSheet("QSplitter::handle { background: transparent; }")

        self.actions = FileActions(self)
        self.buttons_layout = QHBoxLayout()
        self.buttons_layout.setContentsMargins(0, 0, 0, 0)
        self.buttons_layout.setSpacing(12)

        self.rename_btn = QPushButton("Rename"); self.copy_btn = QPushButton("Copy")
        self.move_btn = QPushButton("Move"); self.mkdir_btn = QPushButton("New Dir"); self.term_btn = QPushButton("Terminal")
        button_style = """
        QPushButton {
            background-color: #2d89ef;
            color: white;
            font-size: 14px;
            font-weight: bold;
            padding: 8px 16px;
            border-radius: 4px;
        }
        QPushButton:hover { background-color: #1e5cb3; }
        """
        for btn in (self.rename_btn, self.copy_btn, self.move_btn, self.mkdir_btn, self.term_btn):
            btn.setStyleSheet(button_style)
            btn.setMinimumHeight(40)
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            self.buttons_layout.addWidget(btn)

        self.buttons_widget = QWidget()
        self.buttons_widget.setLayout(self.buttons_layout)
        self.buttons_widget.setFixedHeight(60)

        content = QWidget()
        outer_layout = QVBoxLayout(content)
        outer_layout.setContentsMargins(8, 12, 8, 12)
        outer_layout.setSpacing(0)

        splitter_group = QWidget()
        splitter_layout = QVBoxLayout(splitter_group)
        splitter_layout.setContentsMargins(0, 0, 0, 0)
        splitter_layout.setSpacing(0)
        splitter_layout.addWidget(self.splitter, stretch=1)

        bottom_pad = QWidget()
        bottom_pad.setFixedHeight(14)
        bottom_pad.setStyleSheet("background: transparent; border: none;")
        splitter_layout.addWidget(bottom_pad)
        splitter_layout.addWidget(self.buttons_widget, stretch=0)

        outer_layout.addWidget(splitter_group, stretch=1)
        content.setStyleSheet("background-color: #f8f8f8;")

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_layout.addWidget(content)

        container = QWidget()
        container.setLayout(main_layout)
        self.setCentralWidget(container)

        # create viewport-mounted thumbs for both panes
        self.left_thumb = ViewportThumb(self.left_view.viewport(), self.left_view)
        self.right_thumb = ViewportThumb(self.right_view.viewport(), self.right_view)

        # reposition when splitter moves
        self.splitter.splitterMoved.connect(lambda *_: (self.left_thumb._update_geometry_and_visibility(), self.right_thumb._update_geometry_and_visibility()))

        # initialize both panes
        self.set_left_root(self.start_dir, add_history=False)
        self.set_right_root(self.start_dir, add_history=False)

        # wire actions
        self.rename_btn.clicked.connect(self.actions.rename_item)
        self.copy_btn.clicked.connect(self.actions.copy_item)
        self.move_btn.clicked.connect(self.actions.move_item)
        self.mkdir_btn.clicked.connect(self.actions.create_directory)
        self.term_btn.clicked.connect(self.actions.launch_terminal)

    # navigation helpers omitted for brevity (unchanged)
    def set_left_root(self, path, add_history=True):
        if os.path.exists(path):
            self.left_pathbar.setText(path)
            self.left_view.setRootIndex(self.left_model.index(path))
            if add_history:
                self.left_history = getattr(self, "left_history", [self.start_dir])
                self.left_history_index = getattr(self, "left_history_index", 0)
                self.left_history = self.left_history[: self.left_history_index + 1]
                self.left_history.append(path)
                self.left_history_index += 1

    def set_right_root(self, path, add_history=True):
        if os.path.exists(path):
            self.right_pathbar.setText(path)
            self.right_view.setRootIndex(self.right_model.index(path))
            if add_history:
                self.right_history = getattr(self, "right_history", [self.start_dir])
                self.right_history_index = getattr(self, "right_history_index", 0)
                self.right_history = self.right_history[: self.right_history_index + 1]
                self.right_history.append(path)
                self.right_history_index += 1

    def on_left_path_entered(self): self.set_left_root(self.left_pathbar.text())
    def on_right_path_entered(self): self.set_right_root(self.right_pathbar.text())

    def on_left_double_click(self, index):
        path = self.left_model.filePath(index)
        if os.path.isdir(path): self.set_left_root(path)
        else: open_file(path)

    def on_right_double_click(self, index):
        path = self.right_model.filePath(index)
        if os.path.isdir(path): self.set_right_root(path)
        else: open_file(path)

    def on_left_up(self):
        current = self.left_pathbar.text(); parent = os.path.dirname(current.rstrip("\\/"))
        if parent and os.path.exists(parent): self.set_left_root(parent)

    def on_right_up(self):
        current = self.right_pathbar.text(); parent = os.path.dirname(current.rstrip("\\/"))
        if parent and os.path.exists(parent): self.set_right_root(parent)

    def on_left_back(self):
        if getattr(self, "left_history_index", 0) > 0:
            self.left_history_index -= 1
            self.set_left_root(self.left_history[self.left_history_index], add_history=False)

    def on_left_forward(self):
        if getattr(self, "left_history_index", 0) < len(getattr(self, "left_history", [])) - 1:
            self.left_history_index += 1
            self.set_left_root(self.left_history[self.left_history_index], add_history=False)

    def on_right_back(self):
        if getattr(self, "right_history_index", 0) > 0:
            self.right_history_index -= 1
            self.set_right_root(self.right_history[self.right_history_index], add_history=False)

    def on_right_forward(self):
        if getattr(self, "right_history_index", 0) < len(getattr(self, "right_history", [])) - 1:
            self.right_history_index += 1
            self.set_right_root(self.right_history[self.right_history_index], add_history=False)
