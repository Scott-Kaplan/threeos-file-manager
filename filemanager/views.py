import os
import sys
import json
import webbrowser
from pathlib import Path
from PySide6.QtCore import (
    Qt,
    QRect,
    QEvent,
    QPoint,
    QSize,
    QFileSystemWatcher,
    QTimer,
    QSortFilterProxyModel,
    QFileInfo,
    QDir,
)
from PySide6.QtGui import (
    QAction,
    QColor,
    QPainter,
    QPaintEvent,
    QMouseEvent,
    QCursor,
    QKeySequence,
    QShortcut,
    QIcon,
)
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QStyle,
    QLineEdit,
    QListView,
    QSplitter,
    QFileSystemModel,
    QPushButton,
    QStyle,
    QSizePolicy,
    QStyledItemDelegate,
    QApplication,
    QMenu,
    QMessageBox,
    QProgressDialog,
    QFileIconProvider,
)

from .app_info import APP_DISPLAY_NAME, APP_VERSION
from .utils import open_file
from .actions import FileActions
from .updater import UpdateManager, is_frozen_build, is_newer_version

# Visual parameters
THUMB_WIDTH = 12
THUMB_MIN_HEIGHT = 16
THUMB_INSET = 2
THUMB_COLOR = QColor(120, 120, 120, int(0.42 * 255))
THUMB_HOVER_COLOR = QColor(110, 110, 110, int(0.56 * 255))
THUMB_PRESS_COLOR = QColor(95, 95, 95, int(0.72 * 255))


class MixedSortProxyModel(QSortFilterProxyModel):
    """Proxy model that sorts files and folders together instead of folders first."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.show_hidden = False  # Hide hidden files by default
        self.sort_by_time = False  # False = name, True = time
        self.time_ascending = True  # True = oldest first, False = newest first
        self.name_ascending = True  # True = A-Z, False = Z-A

    def lessThan(self, left, right):
        # Get the file system model
        source_model = self.sourceModel()

        if self.sort_by_time:
            # Sort by modification time
            left_info = source_model.fileInfo(left)
            right_info = source_model.fileInfo(right)

            if self.time_ascending:
                return left_info.lastModified() < right_info.lastModified()
            else:
                return left_info.lastModified() > right_info.lastModified()
        else:
            # Sort by name
            left_data = source_model.fileName(left)
            right_data = source_model.fileName(right)
            # Compare names case-insensitively
            if self.name_ascending:
                return left_data.lower() < right_data.lower()
            else:
                return left_data.lower() > right_data.lower()

    def filterAcceptsRow(self, source_row, source_parent):
        # Get the file system model
        source_model = self.sourceModel()
        index = source_model.index(source_row, 0, source_parent)
        file_name = source_model.fileName(index)

        # Filter hidden files if show_hidden is False
        if not self.show_hidden and file_name.startswith("."):
            return False

        return True


class ResizableListView(QListView):
    """Custom QListView that properly handles resizing to update item wrapping and supports drag-and-drop."""

    def __init__(self, parent=None):
        super().__init__(parent)
        # Enable dragging files to external applications
        self.setDragEnabled(True)
        self.setDragDropMode(QListView.DragOnly)

    def resizeEvent(self, event):
        """Override resizeEvent to trigger item layout updates when view is resized."""
        super().resizeEvent(event)
        # Schedule visual updates for all visible items
        # This ensures text wrapping recalculates based on new width
        if self.model():
            self.scheduleDelayedItemsLayout()

    def startDrag(self, supportedActions):
        """Override startDrag to provide file URLs to external applications."""
        from PySide6.QtCore import QMimeData, QUrl, Qt
        from PySide6.QtGui import QDrag

        # Get the selected index
        index = self.currentIndex()
        if not index.isValid():
            return

        # Get the source index from proxy model
        source_index = index
        if hasattr(index.model(), "mapToSource"):
            source_index = index.model().mapToSource(index)

        # Get the file path
        if hasattr(source_index.model(), "filePath"):
            file_path = source_index.model().filePath(source_index)
        else:
            return

        # Create mime data with file URL
        # QUrl.fromLocalFile properly handles spaces and special characters
        mime_data = QMimeData()
        file_url = QUrl.fromLocalFile(file_path)
        mime_data.setUrls([file_url])

        # Create and execute the drag
        drag = QDrag(self)
        drag.setMimeData(mime_data)
        drag.exec_(Qt.CopyAction)


class FileItemDelegate(QStyledItemDelegate):
    """Custom delegate to draw selection background with proper margins for scrollbar."""

    def __init__(self, parent=None, model=None):
        super().__init__(parent)
        self.scrollbar_reserve = (
            THUMB_WIDTH + THUMB_INSET + 30
        )  # Extra padding to wrap before scrollbar
        self.show_timestamps = False
        self.model = model

    def paint(self, painter, option, index):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QColor, QPalette
        from PySide6.QtWidgets import QStyle

        # Adjust the rect to leave space for the custom scrollbar
        adjusted_option = option.__class__(option)
        adjusted_option.rect = QRect(
            option.rect.x(),
            option.rect.y(),
            option.rect.width() - self.scrollbar_reserve,
            option.rect.height(),
        )

        # Draw the background and selection
        painter.save()
        if option.state & QStyle.State_Selected:
            painter.fillRect(adjusted_option.rect, QColor(224, 224, 224))
        painter.restore()

        # Draw the icon
        icon = index.data(Qt.DecorationRole)

        # If no icon is provided, use a fallback based on whether it's a directory
        if not icon or icon.isNull():
            from PySide6.QtWidgets import QApplication

            style = QApplication.style()

            # Get the source index to check if it's a directory
            source_index = index
            if hasattr(index.model(), "mapToSource"):
                source_index = index.model().mapToSource(index)

            # Check if it's a directory using the file system model
            if hasattr(source_index.model(), "isDir") and source_index.model().isDir(
                source_index
            ):
                icon = style.standardIcon(QStyle.SP_DirIcon)
            else:
                icon = style.standardIcon(QStyle.SP_FileIcon)

        if icon:
            icon_rect = QRect(
                adjusted_option.rect.x() + 4,
                adjusted_option.rect.y()
                + (adjusted_option.rect.height() - option.decorationSize.height()) // 2,
                option.decorationSize.width(),
                option.decorationSize.height(),
            )
            icon.paint(painter, icon_rect)

        # Calculate timestamp width if timestamps are enabled
        timestamp_width = 0
        timestamp = ""
        if self.show_timestamps and self.model:
            # Get the source index from proxy model
            source_index = index
            if hasattr(index.model(), "mapToSource"):
                source_index = index.model().mapToSource(index)

            # Get file info from the source model
            file_info = self.model.fileInfo(source_index)
            if file_info:
                modified = file_info.lastModified()
                timestamp = modified.toString("M/d/yyyy h:mmap")

                # Calculate timestamp width
                from PySide6.QtGui import QFontMetrics

                fm = QFontMetrics(option.font)
                timestamp_width = (
                    fm.horizontalAdvance(timestamp) + 15
                )  # Add some spacing

        # Draw the text with wrapping
        text = index.data(Qt.DisplayRole)
        if text:
            painter.save()
            if option.state & QStyle.State_Selected:
                painter.setPen(QColor(0, 0, 0))
            else:
                painter.setPen(option.palette.color(QPalette.Text))

            icon_width = option.decorationSize.width() + 8
            text_rect = QRect(
                adjusted_option.rect.x() + icon_width,
                adjusted_option.rect.y() + 2,
                adjusted_option.rect.width() - icon_width - 10 - timestamp_width,
                adjusted_option.rect.height() - 4,
            )

            painter.drawText(
                text_rect, Qt.AlignLeft | Qt.AlignVCenter | Qt.TextWordWrap, text
            )
            painter.restore()

        # If timestamps are enabled, paint the modification time on the right
        if self.show_timestamps and timestamp:
            painter.save()
            if option.state & QStyle.State_Selected:
                painter.setPen(QColor(0, 0, 0))  # Black text for selected items
            else:
                painter.setPen(QColor(128, 128, 128))  # Gray text for normal items

            timestamp_rect = QRect(
                adjusted_option.rect.x(),
                adjusted_option.rect.y(),
                adjusted_option.rect.width() - 5,
                adjusted_option.rect.height(),
            )
            painter.drawText(timestamp_rect, Qt.AlignRight | Qt.AlignVCenter, timestamp)
            painter.restore()

    def sizeHint(self, option, index):
        # Calculate size hint based on text wrapping
        from PySide6.QtGui import QFontMetrics, QTextDocument
        from PySide6.QtCore import QSize

        text = index.data()
        if not text:
            size = super().sizeHint(option, index)
            if size.height() < 36:
                size.setHeight(36)
            return size

        # Calculate timestamp width if timestamps are enabled
        timestamp_width = 0
        if self.show_timestamps and self.model:
            # Get the source index from proxy model
            source_index = index
            if hasattr(index.model(), "mapToSource"):
                source_index = index.model().mapToSource(index)

            # Get file info from the source model
            file_info = self.model.fileInfo(source_index)
            if file_info:
                modified = file_info.lastModified()
                timestamp = modified.toString("M/d/yyyy h:mmap")

                # Calculate timestamp width
                fm = QFontMetrics(option.font)
                timestamp_width = (
                    fm.horizontalAdvance(timestamp) + 15
                )  # Add some spacing

        # Calculate available width for text (accounting for icon, scrollbar reserve, and timestamp)
        icon_width = option.decorationSize.width() + 8  # Icon + spacing
        available_width = (
            option.rect.width()
            - self.scrollbar_reserve
            - icon_width
            - 10
            - timestamp_width
        )

        # Use QFontMetrics to calculate wrapped text height
        fm = QFontMetrics(option.font)
        rect = fm.boundingRect(
            0, 0, available_width, 10000, Qt.AlignLeft | Qt.TextWordWrap, text
        )

        min_row_height = 44 if sys.platform == "darwin" else 36
        height = max(rect.height() + 10, min_row_height)
        return QSize(option.rect.width(), height)

    def createEditor(self, parent, option, index):
        editor = super().createEditor(parent, option, index)
        # Remove frame and add padding for descenders
        if editor:
            editor.setFrame(False)
            editor.setStyleSheet("QLineEdit { padding: 2px; }")
        return editor

    def setEditorData(self, editor, index):
        super().setEditorData(editor, index)
        # Select all text so typing replaces it
        if hasattr(editor, "selectAll"):
            editor.selectAll()

    def updateEditorGeometry(self, editor, option, index):
        # Make the editor fill the entire item rect
        rect = QRect(option.rect)
        rect.setWidth(rect.width() - self.scrollbar_reserve)
        editor.setGeometry(rect)


class ViewportThumb(QWidget):
    def __init__(self, viewport: QWidget, view: QListView):
        super().__init__(viewport)
        self.view = view
        self.setAttribute(Qt.WA_TransparentForMouseEvents, False)
        self.setMouseTracking(True)
        self.setAutoFillBackground(False)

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
        x = vp_rect.width() - sb_w - THUMB_INSET
        y = THUMB_INSET  # Always fixed from top
        w = sb_w
        h = vp_rect.height() - 2 * THUMB_INSET

        if w <= 0 or h <= 0:
            self.hide()
            return

        geom = self.geometry()
        nx, ny, nw, nh = int(x), int(y), int(w), int(h)
        if (geom.x(), geom.y(), geom.width(), geom.height()) != (nx, ny, nw, nh):
            self.setGeometry(nx, ny, nw, nh)

        self.raise_()  # Keep on top
        self.show()
        self.update()

    def eventFilter(self, obj, event):
        # Ignore all events while dragging to prevent feedback loops
        if self._dragging:
            return False

        if event.type() in (QEvent.Resize, QEvent.Show):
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
        # Ensure widget and parent are in valid state
        if not self.isVisible() or not self.parent():
            return

        # Ignore paint events during widget destruction or initialization
        if not hasattr(self, "view") or not self.view:
            return

        vsb = self.view.verticalScrollBar()
        if not vsb:
            return

        vmin, vmax = vsb.minimum(), vsb.maximum()
        if vmax <= vmin:
            return

        area = self.rect()
        if not area.isValid() or area.isEmpty() or area.width() <= 2:
            return

        page = vsb.pageStep()
        total = max(1, vmax - vmin + page)
        thumb_h = max(THUMB_MIN_HEIGHT, int(area.height() * (page / total)))
        value = vsb.value()
        travel = max(1, area.height() - thumb_h - 6)
        thumb_y = int((value - vmin) / max(1, vmax - vmin) * travel) + 3

        color = (
            THUMB_PRESS_COLOR
            if self._pressed
            else (THUMB_HOVER_COLOR if self._hover else THUMB_COLOR)
        )

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setPen(Qt.NoPen)
        painter.setBrush(color)
        painter.drawRoundedRect(QRect(1, thumb_y, area.width() - 2, thumb_h), 6, 6)

    def enterEvent(self, e):
        if not self._hover:
            self._hover = True
            self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        if self._hover:
            self._hover = False
            self.update()
        super().leaveEvent(e)

    def _thumb_geometry(self):
        vsb = self.view.verticalScrollBar()
        vmin, vmax = vsb.minimum(), vsb.maximum()
        area_h = max(1, self.height())
        page = vsb.pageStep()
        thumb_h = max(
            THUMB_MIN_HEIGHT, int(area_h * (page / max(1, vmax - vmin + page)))
        )
        travel = max(1, area_h - thumb_h - 6)
        value = vsb.value()
        thumb_top = int((value - vmin) / max(1, vmax - vmin) * travel) + 3
        return thumb_top, thumb_h, travel

    def mousePressEvent(self, e: QMouseEvent):
        if e.button() != Qt.LeftButton:
            return super().mousePressEvent(e)

        # Accept event to prevent propagation
        e.accept()

        vsb = self.view.verticalScrollBar()
        vmin, vmax = vsb.minimum(), vsb.maximum()
        if vmax <= vmin:
            return

        thumb_top, thumb_h, travel = self._thumb_geometry()
        thumb_rect = QRect(1, thumb_top, self.width() - 2, thumb_h)

        if not thumb_rect.contains(e.pos()):
            if e.pos().y() < thumb_top:
                vsb.setValue(vsb.value() - vsb.pageStep())
            else:
                vsb.setValue(vsb.value() + vsb.pageStep())
            return

        self._pressed = True
        self._dragging = True
        self._pointer_to_thumb_center = e.pos().y() - (thumb_top + thumb_h / 2.0)

        # Lock widget position while dragging
        self._locked_geometry = self.geometry()

        # Block all scrollbar signals during drag
        vsb = self.view.verticalScrollBar()
        vsb.blockSignals(True)

        self.setCursor(QCursor(Qt.ClosedHandCursor))
        self.grabMouse()
        self.update()
        e.accept()  # Prevent event from reaching the list view

    def mouseMoveEvent(self, e: QMouseEvent):
        if not self._dragging:
            return super().mouseMoveEvent(e)

        # Accept event to prevent it from propagating
        e.accept()

        vsb = self.view.verticalScrollBar()
        vmin, vmax = vsb.minimum(), vsb.maximum()
        if vmax <= vmin:
            return

        area_h = max(1, self.height())
        page = vsb.pageStep()
        thumb_h = max(
            THUMB_MIN_HEIGHT, int(area_h * (page / max(1, vmax - vmin + page)))
        )
        travel = max(1, area_h - thumb_h - 6)

        py = e.pos().y()
        target_thumb_center_y = py - self._pointer_to_thumb_center
        min_center = 3 + (thumb_h / 2.0)
        max_center = 3 + travel + (thumb_h / 2.0)
        if target_thumb_center_y < min_center:
            target_thumb_center_y = min_center
        if target_thumb_center_y > max_center:
            target_thumb_center_y = max_center

        center_rel = target_thumb_center_y - (3 + thumb_h / 2.0)
        frac = center_rel / float(travel) if travel > 0 else 0.0
        new_val = int(round(vmin + frac * (vmax - vmin)))
        new_val = max(vmin, min(vmax, new_val))

        # Only update if value actually changed
        if vsb.value() != new_val:
            vsb.setValue(new_val)
            # Force immediate viewport update to prevent rendering artifacts
            self.view.viewport().update()

    def mouseReleaseEvent(self, e: QMouseEvent):
        if e.button() == Qt.LeftButton and self._dragging:
            e.accept()  # Prevent propagation

            # Unblock scrollbar signals
            vsb = self.view.verticalScrollBar()
            vsb.blockSignals(False)

            self._pressed = False
            self._dragging = False
            self.releaseMouse()
            self.setCursor(QCursor(Qt.ArrowCursor))

            # Update geometry one final time
            self._update_geometry_and_visibility()
            self.update()
        else:
            super().mouseReleaseEvent(e)


class FileManagerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_DISPLAY_NAME)

        # Set custom window icon from resources
        icon_path = self._get_resource_path(os.path.join("resources", "icon.ico"))
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
        else:
            # Fallback to standard icon if custom icon not found
            self.setWindowIcon(self.style().standardIcon(QStyle.SP_DirIcon))

        # Restore window geometry from last session
        self._restore_window_state()

        # Try to load VS Code icon
        self._vscode_icon = self._get_vscode_icon()

        # Setup timer to save window state periodically
        self._save_timer = QTimer()
        self._save_timer.timeout.connect(self._save_window_state)
        self._save_timer.start(1000)  # Save every second

        style = self.style()
        self.start_dir = os.path.expanduser("~")

        # Track which view was last active
        self.last_active_view = None

        # --- Left pane setup ---
        self.left_model = QFileSystemModel()
        self.left_model.setRootPath("")
        self.left_model.setReadOnly(False)  # Allow renaming
        # Allow the model to see hidden files; proxy will filter them
        self.left_model.setFilter(
            QDir.AllDirs | QDir.Files | QDir.NoDotAndDotDot | QDir.Hidden
        )

        # Use proxy model to sort files and folders together
        self.left_proxy = MixedSortProxyModel()
        self.left_proxy.setSourceModel(self.left_model)
        self.left_proxy.sort(0, Qt.AscendingOrder)
        self.left_model.fileRenamed.connect(
            lambda *_: QTimer.singleShot(0, self.left_proxy.invalidate)
        )

        self.left_view = ResizableListView()
        self.left_view.setModel(self.left_proxy)
        self.left_view.setSelectionMode(QListView.SingleSelection)
        self.left_view.setContextMenuPolicy(Qt.CustomContextMenu)
        self.left_view.customContextMenuRequested.connect(self.on_left_context_menu)
        self.left_view.setEditTriggers(
            QListView.EditKeyPressed
        )  # Allow F2 key and programmatic editing
        self.left_view.doubleClicked.connect(self.on_left_double_click)
        self.left_view.installEventFilter(self)
        self.left_view.selectionModel().selectionChanged.connect(
            self.on_left_selection_changed
        )

        self.left_pathbar = QLineEdit(self.start_dir)
        self.left_pathbar.returnPressed.connect(self.on_left_path_entered)

        self.left_copy_btn = QPushButton()
        self.left_copy_btn.setIcon(style.standardIcon(QStyle.SP_DialogApplyButton))
        self.left_copy_btn.setToolTip("Copy path to clipboard")
        self.left_copy_btn.setFocusPolicy(Qt.NoFocus)
        self.left_copy_btn.clicked.connect(self.on_left_copy_path)
        self.left_copy_btn.hide()

        self.left_pathbar.focusInEvent = lambda e: (
            QLineEdit.focusInEvent(self.left_pathbar, e),
            self.left_copy_btn.show(),
        )
        self.left_pathbar.focusOutEvent = lambda e: (
            QLineEdit.focusOutEvent(self.left_pathbar, e),
            self.left_copy_btn.setStyleSheet(""),
            self.left_copy_btn.hide(),
        )

        self.left_up_btn = QPushButton()
        self.left_up_btn.setIcon(style.standardIcon(QStyle.SP_ArrowUp))
        self.left_up_btn.setToolTip("Go up a directory")
        self.left_back_btn = QPushButton()
        self.left_back_btn.setIcon(style.standardIcon(QStyle.SP_ArrowBack))
        self.left_back_btn.setToolTip("Go back a directory")
        self.left_forward_btn = QPushButton()
        self.left_forward_btn.setIcon(style.standardIcon(QStyle.SP_ArrowForward))
        self.left_forward_btn.setToolTip("Go forward a directory")
        self.left_home_btn = QPushButton("~")
        self.left_home_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 16px; }"
        )
        self.left_home_btn.setToolTip("Go to your home directory")
        self.left_root_btn = QPushButton("\\")
        self.left_root_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 16px; }"
        )
        self.left_root_btn.setToolTip("Go to the root directory")
        self.left_home_btn.setMinimumSize(self.left_up_btn.minimumSizeHint())
        self.left_home_btn.setMaximumHeight(self.left_up_btn.maximumHeight())
        self.left_root_btn.setMinimumSize(self.left_up_btn.minimumSizeHint())
        self.left_root_btn.setMaximumHeight(self.left_home_btn.maximumHeight())

        # Toggle timestamp button for left pane
        # Toggle name button for left pane
        self.left_toggle_name_btn = QPushButton("N")
        self.left_toggle_name_btn.setCheckable(True)
        self.left_toggle_name_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 16px; }"
            "QPushButton:checked { background-color: #e8e8e8; }"
        )
        self.left_toggle_name_btn.setToolTip("Toggle names of files/directories")
        self.left_toggle_name_btn.setMinimumSize(self.left_up_btn.minimumSizeHint())
        self.left_toggle_name_btn.setMaximumHeight(self.left_up_btn.maximumHeight())

        self.left_compare_btn = QPushButton("C")
        self.left_compare_btn.setCheckable(True)
        self.left_compare_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 16px; }"
            "QPushButton:checked { background-color: #e8e8e8; }"
        )
        self.left_compare_btn.setToolTip(
            "Compare mode: Select 2 files/folders to compare in Beyond Compare"
        )
        self.left_compare_btn.setMinimumSize(self.left_up_btn.minimumSizeHint())
        self.left_compare_btn.setMaximumHeight(self.left_up_btn.maximumHeight())

        self.left_toggle_timestamp_btn = QPushButton("T")
        self.left_toggle_timestamp_btn.setCheckable(True)
        self.left_toggle_timestamp_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 16px; }"
            "QPushButton:checked { background-color: #e8e8e8; }"
        )
        self.left_toggle_timestamp_btn.setToolTip(
            "Toggle date & time of files/directories"
        )
        self.left_toggle_timestamp_btn.setMinimumSize(
            self.left_up_btn.minimumSizeHint()
        )
        self.left_toggle_timestamp_btn.setMaximumHeight(
            self.left_up_btn.maximumHeight()
        )

        # Sort buttons for left pane (hidden by default)
        self.left_sort_name_btn = QPushButton("↕")
        self.left_sort_name_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 18px; }"
        )
        self.left_sort_name_btn.setToolTip("Sort files/directories")
        self.left_sort_name_btn.setMinimumSize(self.left_up_btn.minimumSizeHint())
        self.left_sort_name_btn.setMaximumHeight(self.left_up_btn.maximumHeight())
        self.left_sort_name_btn.hide()

        self.left_sort_time_btn = QPushButton("↕")
        self.left_sort_time_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 18px; }"
        )
        self.left_sort_time_btn.setToolTip("Sort date/time")
        self.left_sort_time_btn.setMinimumSize(self.left_up_btn.minimumSizeHint())
        self.left_sort_time_btn.setMaximumHeight(self.left_up_btn.maximumHeight())
        self.left_sort_time_btn.hide()

        # Toggle dot files button for left pane
        self.left_toggle_hidden_btn = QPushButton("•")
        self.left_toggle_hidden_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 18px; }"
            "QPushButton:checked { background-color: #e8e8e8; }"
        )
        self.left_toggle_hidden_btn.setToolTip("Toggle hidden files")
        self.left_toggle_hidden_btn.setMinimumSize(self.left_up_btn.minimumSizeHint())
        self.left_toggle_hidden_btn.setMaximumHeight(self.left_up_btn.maximumHeight())
        self.left_toggle_hidden_btn.setCheckable(True)
        self.left_toggle_hidden_btn.setChecked(False)  # Hide hidden files by default

        # Zoom buttons for left pane
        self.left_zoom_in_btn = QPushButton("+")
        self.left_zoom_in_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 18px; }"
        )
        self.left_zoom_in_btn.setToolTip("Zoom in")
        self.left_zoom_out_btn = QPushButton("-")
        self.left_zoom_out_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 18px; }"
        )
        self.left_zoom_out_btn.setToolTip("Zoom out")
        self.left_zoom_in_btn.setMinimumSize(self.left_up_btn.minimumSizeHint())
        self.left_zoom_in_btn.setMaximumHeight(self.left_up_btn.maximumHeight())
        self.left_zoom_out_btn.setMinimumSize(self.left_up_btn.minimumSizeHint())
        self.left_zoom_out_btn.setMaximumHeight(self.left_up_btn.maximumHeight())

        self.left_font_size = 10  # Default font size

        self.left_up_btn.clicked.connect(self.on_left_up)
        self.left_back_btn.clicked.connect(self.on_left_back)
        self.left_forward_btn.clicked.connect(self.on_left_forward)
        self.left_home_btn.clicked.connect(self.on_left_home)
        self.left_root_btn.clicked.connect(self.on_left_root)
        self.left_zoom_in_btn.clicked.connect(self.on_left_zoom_in)
        self.left_zoom_out_btn.clicked.connect(self.on_left_zoom_out)
        self.left_toggle_hidden_btn.clicked.connect(self.on_left_toggle_hidden)
        self.left_toggle_name_btn.clicked.connect(self.on_left_toggle_name)
        self.left_compare_btn.clicked.connect(self.on_left_compare)
        self.left_toggle_timestamp_btn.clicked.connect(self.on_left_toggle_timestamp)
        self.left_sort_name_btn.clicked.connect(self.on_left_sort_name)
        self.left_sort_time_btn.clicked.connect(self.on_left_sort_time)

        left_path_layout = QHBoxLayout()
        left_path_layout.setContentsMargins(0, 0, 0, 0)
        left_path_layout.addWidget(self.left_pathbar)
        left_path_layout.addWidget(self.left_copy_btn)

        left_buttons_layout = QHBoxLayout()
        left_buttons_layout.setContentsMargins(0, 0, 0, 0)
        left_buttons_layout.setSpacing(6)
        for w in (
            self.left_up_btn,
            self.left_back_btn,
            self.left_forward_btn,
            self.left_root_btn,
            self.left_home_btn,
        ):
            left_buttons_layout.addWidget(w)
        left_buttons_layout.addStretch()
        left_buttons_layout.addWidget(self.left_compare_btn)
        left_buttons_layout.addWidget(self.left_toggle_name_btn)
        left_buttons_layout.addWidget(self.left_toggle_timestamp_btn)
        left_buttons_layout.addWidget(self.left_toggle_hidden_btn)
        left_buttons_layout.addWidget(self.left_zoom_out_btn)
        left_buttons_layout.addWidget(self.left_zoom_in_btn)

        # Sort buttons row for left pane (below main buttons, above file list)
        left_sort_layout = QHBoxLayout()
        left_sort_layout.setContentsMargins(0, 4, 0, 0)
        left_sort_layout.setSpacing(6)
        # Add left margin for name sort button
        left_margin = QWidget()
        left_margin.setFixedWidth(5)
        left_margin.setStyleSheet("background: transparent; border: none;")
        left_sort_layout.addWidget(left_margin)
        left_sort_layout.addWidget(self.left_sort_name_btn)
        # Add spacing to align with timestamp column (not all the way right)
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        spacer.setStyleSheet("background: transparent; border: none;")
        left_sort_layout.addWidget(spacer)
        left_sort_layout.addWidget(self.left_sort_time_btn)
        # Add right margin to match scrollbar reserve
        right_spacer = QWidget()
        right_spacer.setFixedWidth(65)
        right_spacer.setStyleSheet("background: transparent; border: none;")
        left_sort_layout.addWidget(right_spacer)

        left_layout = QVBoxLayout()
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(2)
        left_layout.addLayout(left_path_layout)
        left_layout.addLayout(left_buttons_layout)
        left_layout.addLayout(left_sort_layout)

        self.left_top_pad = QWidget()
        self.left_top_pad.setFixedHeight(0)
        self.left_top_pad.setStyleSheet("background: transparent; border: none;")
        left_layout.addWidget(self.left_top_pad)

        self.left_delegate = FileItemDelegate(self.left_view, self.left_model)
        self.left_view.setItemDelegate(self.left_delegate)
        self.left_view.setFrameShape(QListView.NoFrame)
        self.left_view.setStyleSheet(
            "QListView { background: transparent; border: none; outline: none; }"
            "QListView::item:hover { background: transparent; }"
            "QListView::item:selected { background: #e0e0e0; color: black; }"
            "QListView::item:selected:!active { background: #f0f0f0; color: black; }"
        )
        left_layout.addWidget(self.left_view)

        left_widget = QWidget()
        left_widget.setLayout(left_layout)
        left_widget.setStyleSheet(
            "background: white; border: 1px solid #ececec; border-radius: 4px; padding: 8px;"
        )

        # --- Right pane setup ---
        self.right_model = QFileSystemModel()
        self.right_model.setRootPath("")
        self.right_model.setReadOnly(False)  # Allow renaming
        # Allow the model to see hidden files; proxy will filter them
        self.right_model.setFilter(
            QDir.AllDirs | QDir.Files | QDir.NoDotAndDotDot | QDir.Hidden
        )

        # Use proxy model to sort files and folders together
        self.right_proxy = MixedSortProxyModel()
        self.right_proxy.setSourceModel(self.right_model)
        self.right_proxy.sort(0, Qt.AscendingOrder)
        self.right_model.fileRenamed.connect(
            lambda *_: QTimer.singleShot(0, self.right_proxy.invalidate)
        )

        self.right_view = ResizableListView()
        self.right_view.setModel(self.right_proxy)
        self.right_view.setSelectionMode(QListView.SingleSelection)
        self.right_view.setContextMenuPolicy(Qt.CustomContextMenu)
        self.right_view.customContextMenuRequested.connect(self.on_right_context_menu)
        self.right_view.setEditTriggers(
            QListView.EditKeyPressed
        )  # Allow F2 key and programmatic editing
        self.right_view.doubleClicked.connect(self.on_right_double_click)
        self.right_view.installEventFilter(self)
        self.right_view.selectionModel().selectionChanged.connect(
            self.on_right_selection_changed
        )

        self.right_pathbar = QLineEdit(self.start_dir)
        self.right_pathbar.returnPressed.connect(self.on_right_path_entered)

        self.right_copy_btn = QPushButton()
        self.right_copy_btn.setIcon(style.standardIcon(QStyle.SP_DialogApplyButton))
        self.right_copy_btn.setToolTip("Copy path to clipboard")
        self.right_copy_btn.setFocusPolicy(Qt.NoFocus)
        self.right_copy_btn.clicked.connect(self.on_right_copy_path)
        self.right_copy_btn.hide()

        self.right_pathbar.focusInEvent = lambda e: (
            QLineEdit.focusInEvent(self.right_pathbar, e),
            self.right_copy_btn.show(),
        )
        self.right_pathbar.focusOutEvent = lambda e: (
            QLineEdit.focusOutEvent(self.right_pathbar, e),
            self.right_copy_btn.setStyleSheet(""),
            self.right_copy_btn.hide(),
        )

        self.right_up_btn = QPushButton()
        self.right_up_btn.setIcon(style.standardIcon(QStyle.SP_ArrowUp))
        self.right_up_btn.setToolTip("Go up a directory")
        self.right_back_btn = QPushButton()
        self.right_back_btn.setIcon(style.standardIcon(QStyle.SP_ArrowBack))
        self.right_back_btn.setToolTip("Go back a directory")
        self.right_forward_btn = QPushButton()
        self.right_forward_btn.setIcon(style.standardIcon(QStyle.SP_ArrowForward))
        self.right_forward_btn.setToolTip("Go forward a directory")
        self.right_home_btn = QPushButton("~")
        self.right_home_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 16px; }"
        )
        self.right_home_btn.setToolTip("Go to your home directory")
        self.right_root_btn = QPushButton("\\")
        self.right_root_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 16px; }"
        )
        self.right_root_btn.setToolTip("Go to the root directory")
        self.right_home_btn.setMinimumSize(self.right_up_btn.minimumSizeHint())
        self.right_home_btn.setMaximumHeight(self.right_up_btn.maximumHeight())
        self.right_root_btn.setMinimumSize(self.right_up_btn.minimumSizeHint())
        self.right_root_btn.setMaximumHeight(self.right_home_btn.maximumHeight())

        # Toggle timestamp button for right pane
        # Toggle name button for right pane
        self.right_toggle_name_btn = QPushButton("N")
        self.right_toggle_name_btn.setCheckable(True)
        self.right_toggle_name_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 16px; }"
            "QPushButton:checked { background-color: #e8e8e8; }"
        )
        self.right_toggle_name_btn.setToolTip("Toggle names of files/directories")
        self.right_toggle_name_btn.setMinimumSize(self.right_up_btn.minimumSizeHint())
        self.right_toggle_name_btn.setMaximumHeight(self.right_up_btn.maximumHeight())

        self.right_compare_btn = QPushButton("C")
        self.right_compare_btn.setCheckable(True)
        self.right_compare_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 16px; }"
            "QPushButton:checked { background-color: #e8e8e8; }"
        )
        self.right_compare_btn.setToolTip(
            "Compare mode: Select 2 files/folders to compare in Beyond Compare"
        )
        self.right_compare_btn.setMinimumSize(self.right_up_btn.minimumSizeHint())
        self.right_compare_btn.setMaximumHeight(self.right_up_btn.maximumHeight())

        self.right_toggle_timestamp_btn = QPushButton("T")
        self.right_toggle_timestamp_btn.setCheckable(True)
        self.right_toggle_timestamp_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 16px; }"
            "QPushButton:checked { background-color: #e8e8e8; }"
        )
        self.right_toggle_timestamp_btn.setToolTip(
            "Toggle date & time of files/directories"
        )
        self.right_toggle_timestamp_btn.setMinimumSize(
            self.right_up_btn.minimumSizeHint()
        )
        self.right_toggle_timestamp_btn.setMaximumHeight(
            self.right_up_btn.maximumHeight()
        )

        # Sort buttons for right pane (hidden by default)
        self.right_sort_name_btn = QPushButton("↕")
        self.right_sort_name_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 18px; }"
        )
        self.right_sort_name_btn.setToolTip("Sort files/directories")
        self.right_sort_name_btn.setMinimumSize(self.right_up_btn.minimumSizeHint())
        self.right_sort_name_btn.setMaximumHeight(self.right_up_btn.maximumHeight())
        self.right_sort_name_btn.hide()

        self.right_sort_time_btn = QPushButton("↕")
        self.right_sort_time_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 18px; }"
        )
        self.right_sort_time_btn.setToolTip("Sort date/time")
        self.right_sort_time_btn.setMinimumSize(self.right_up_btn.minimumSizeHint())
        self.right_sort_time_btn.setMaximumHeight(self.right_up_btn.maximumHeight())
        self.right_sort_time_btn.hide()

        # Toggle dot files button for right pane
        self.right_toggle_hidden_btn = QPushButton("•")
        self.right_toggle_hidden_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 18px; }"
            "QPushButton:checked { background-color: #e8e8e8; }"
        )
        self.right_toggle_hidden_btn.setToolTip("Toggle hidden files")
        self.right_toggle_hidden_btn.setMinimumSize(self.right_up_btn.minimumSizeHint())
        self.right_toggle_hidden_btn.setMaximumHeight(self.right_up_btn.maximumHeight())
        self.right_toggle_hidden_btn.setCheckable(True)
        self.right_toggle_hidden_btn.setChecked(False)  # Hide hidden files by default

        # Zoom buttons for right pane
        self.right_zoom_in_btn = QPushButton("+")
        self.right_zoom_in_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 18px; }"
        )
        self.right_zoom_in_btn.setToolTip("Zoom in")
        self.right_zoom_out_btn = QPushButton("-")
        self.right_zoom_out_btn.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 18px; }"
        )
        self.right_zoom_out_btn.setToolTip("Zoom out")
        self.right_zoom_in_btn.setMinimumSize(self.right_up_btn.minimumSizeHint())
        self.right_zoom_in_btn.setMaximumHeight(self.right_up_btn.maximumHeight())
        self.right_zoom_out_btn.setMinimumSize(self.right_up_btn.minimumSizeHint())
        self.right_zoom_out_btn.setMaximumHeight(self.right_up_btn.maximumHeight())

        self.right_font_size = 10  # Default font size

        self.right_up_btn.clicked.connect(self.on_right_up)
        self.right_back_btn.clicked.connect(self.on_right_back)
        self.right_forward_btn.clicked.connect(self.on_right_forward)
        self.right_home_btn.clicked.connect(self.on_right_home)
        self.right_root_btn.clicked.connect(self.on_right_root)
        self.right_zoom_in_btn.clicked.connect(self.on_right_zoom_in)
        self.right_zoom_out_btn.clicked.connect(self.on_right_zoom_out)
        self.right_toggle_hidden_btn.clicked.connect(self.on_right_toggle_hidden)
        self.right_toggle_name_btn.clicked.connect(self.on_right_toggle_name)
        self.right_compare_btn.clicked.connect(self.on_right_compare)
        self.right_toggle_timestamp_btn.clicked.connect(self.on_right_toggle_timestamp)
        self.right_sort_name_btn.clicked.connect(self.on_right_sort_name)
        self.right_sort_time_btn.clicked.connect(self.on_right_sort_time)

        self._apply_macos_toolbar_button_tweaks()
        self._apply_macos_default_pane_scale()

        right_path_layout = QHBoxLayout()
        right_path_layout.setContentsMargins(0, 0, 0, 0)
        right_path_layout.addWidget(self.right_pathbar)
        right_path_layout.addWidget(self.right_copy_btn)

        right_buttons_layout = QHBoxLayout()
        right_buttons_layout.setContentsMargins(0, 0, 0, 0)
        right_buttons_layout.setSpacing(6)
        for w in (
            self.right_up_btn,
            self.right_back_btn,
            self.right_forward_btn,
            self.right_root_btn,
            self.right_home_btn,
        ):
            right_buttons_layout.addWidget(w)
        right_buttons_layout.addStretch()
        right_buttons_layout.addWidget(self.right_compare_btn)
        right_buttons_layout.addWidget(self.right_toggle_name_btn)
        right_buttons_layout.addWidget(self.right_toggle_timestamp_btn)
        right_buttons_layout.addWidget(self.right_toggle_hidden_btn)
        right_buttons_layout.addWidget(self.right_zoom_out_btn)
        right_buttons_layout.addWidget(self.right_zoom_in_btn)

        # Sort buttons row for right pane (below main buttons, above file list)
        right_sort_layout = QHBoxLayout()
        right_sort_layout.setContentsMargins(0, 4, 0, 0)
        right_sort_layout.setSpacing(6)
        # Add left margin for name sort button
        left_margin = QWidget()
        left_margin.setFixedWidth(5)
        left_margin.setStyleSheet("background: transparent; border: none;")
        right_sort_layout.addWidget(left_margin)
        right_sort_layout.addWidget(self.right_sort_name_btn)
        # Add spacing to align with timestamp column (not all the way right)
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        spacer.setStyleSheet("background: transparent; border: none;")
        right_sort_layout.addWidget(spacer)
        right_sort_layout.addWidget(self.right_sort_time_btn)
        # Add right margin to match scrollbar reserve
        right_spacer = QWidget()
        right_spacer.setFixedWidth(65)
        right_spacer.setStyleSheet("background: transparent; border: none;")
        right_sort_layout.addWidget(right_spacer)

        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(2)
        right_layout.addLayout(right_path_layout)
        right_layout.addLayout(right_buttons_layout)
        right_layout.addLayout(right_sort_layout)

        self.right_top_pad = QWidget()
        self.right_top_pad.setFixedHeight(0)
        self.right_top_pad.setStyleSheet("background: transparent; border: none;")
        right_layout.addWidget(self.right_top_pad)

        self.right_delegate = FileItemDelegate(self.right_view, self.right_model)
        self.right_view.setItemDelegate(self.right_delegate)
        self.right_view.setFrameShape(QListView.NoFrame)
        self.right_view.setStyleSheet(
            "QListView { background: transparent; border: none; outline: none; }"
            "QListView::item:hover { background: transparent; }"
            "QListView::item:selected { background: #e0e0e0; color: black; }"
            "QListView::item:selected:!active { background: #f0f0f0; color: black; }"
        )
        right_layout.addWidget(self.right_view)

        right_widget = QWidget()
        right_widget.setLayout(right_layout)
        right_widget.setStyleSheet(
            "background: white; border: 1px solid #ececec; border-radius: 4px; padding: 8px;"
        )

        # --- Splitter + bottom bar ---
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.addWidget(left_widget)
        self.splitter.addWidget(right_widget)
        self.splitter.setHandleWidth(20)
        self.splitter.setStyleSheet("QSplitter::handle { background: transparent; }")

        self.actions = FileActions(self)
        self.clipboard_path = None  # Store copied file/folder path for Ctrl+C/Ctrl+V
        self.compare_mode = False  # Compare mode active across both panes
        self.compare_selections = []  # Track selected files for comparison
        self.buttons_layout = QHBoxLayout()
        self.buttons_layout.setContentsMargins(0, 0, 0, 0)
        self.buttons_layout.setSpacing(12)

        self.rename_btn = QPushButton("Rename (F3)")
        self.copy_btn = QPushButton("Copy (F2)")
        self.move_btn = QPushButton("Move (F1)")
        self.mkdir_btn = QPushButton("New Dir (F4)")
        self.newfile_btn = QPushButton("New File (F5)")

        # Platform-specific terminal buttons
        button_list = [
            self.move_btn,
            self.copy_btn,
            self.rename_btn,
            self.mkdir_btn,
            self.newfile_btn,
        ]

        if sys.platform.startswith("win"):
            # Windows: Show both CMD and Bash buttons
            self.term_btn = QPushButton("CMD (F6)")
            self.bash_btn = QPushButton("Bash (F7)")
            button_list.extend([self.term_btn, self.bash_btn])
        else:
            # Linux/Mac: Show only Terminal button
            self.term_btn = QPushButton("Terminal (F6)")
            button_list.append(self.term_btn)

        button_style = """
        QPushButton {
            background-color: #2d89ef;
            color: white;
            font-size: 14px;
            font-weight: bold;
            padding: 8px 16px;
            border-radius: 4px;
        }
        QPushButton:hover { background-color: #1c6ed1; }
        """
        for btn in button_list:
            btn.setStyleSheet(button_style)
            btn.setMinimumHeight(40)
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            self.buttons_layout.addWidget(btn)

        self.buttons_widget = QWidget()
        self.buttons_widget.setLayout(self.buttons_layout)
        self.buttons_widget.setFixedHeight(40)

        content = QWidget()
        outer_layout = QVBoxLayout(content)
        outer_layout.setContentsMargins(8, 12, 8, 0)
        outer_layout.setSpacing(0)

        splitter_group = QWidget()
        splitter_layout = QVBoxLayout(splitter_group)
        splitter_layout.setContentsMargins(0, 0, 0, 0)
        splitter_layout.setSpacing(0)
        splitter_layout.addWidget(self.splitter, stretch=1)

        bottom_pad = QWidget()
        bottom_pad.setFixedHeight(24)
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
        self._apply_platform_window_constraints()
        self._setup_update_ui()

        # create viewport-mounted thumbs for both panes
        self.left_thumb = ViewportThumb(self.left_view.viewport(), self.left_view)
        self.right_thumb = ViewportThumb(self.right_view.viewport(), self.right_view)

        # reposition when splitter moves
        self.splitter.splitterMoved.connect(
            lambda *_: (
                self.left_thumb._update_geometry_and_visibility(),
                self.right_thumb._update_geometry_and_visibility(),
            )
        )

        # initialize both panes - use saved paths if available
        left_path = (
            self._saved_left_path
            if self._saved_left_path and os.path.exists(self._saved_left_path)
            else self.start_dir
        )
        right_path = (
            self._saved_right_path
            if self._saved_right_path and os.path.exists(self._saved_right_path)
            else self.start_dir
        )
        self.set_left_root(left_path, add_history=False)
        self.set_right_root(right_path, add_history=False)

        # wire actions
        self.rename_btn.clicked.connect(self.actions.rename_item)
        self.copy_btn.clicked.connect(self.actions.copy_item)
        self.move_btn.clicked.connect(self.actions.move_item)
        self.mkdir_btn.clicked.connect(self.actions.create_directory)
        self.newfile_btn.clicked.connect(self.actions.create_file)

        # Platform-specific terminal button connections
        if sys.platform.startswith("win"):
            self.term_btn.clicked.connect(self.actions.launch_terminal)
            self.bash_btn.clicked.connect(self.actions.launch_bash)
        else:
            # On Linux/Mac, term_btn launches the native terminal
            self.term_btn.clicked.connect(self.actions.launch_terminal)

        # Add keyboard shortcuts
        self.move_shortcut = QShortcut(QKeySequence(Qt.Key_F1), self)
        self.move_shortcut.activated.connect(self.actions.move_item)

        self.copy_shortcut = QShortcut(QKeySequence(Qt.Key_F2), self)
        self.copy_shortcut.activated.connect(self.actions.copy_item)

        self.rename_shortcut = QShortcut(QKeySequence(Qt.Key_F3), self)
        self.rename_shortcut.activated.connect(self.actions.rename_item)

        self.mkdir_shortcut = QShortcut(QKeySequence(Qt.Key_F4), self)
        self.mkdir_shortcut.activated.connect(self.actions.create_directory)

        self.newfile_shortcut = QShortcut(QKeySequence(Qt.Key_F5), self)
        self.newfile_shortcut.activated.connect(self.actions.create_file)

        # Platform-specific terminal shortcuts
        self.term_shortcut = QShortcut(QKeySequence(Qt.Key_F6), self)
        self.term_shortcut.activated.connect(self.actions.launch_terminal)

        if sys.platform.startswith("win"):
            self.bash_shortcut = QShortcut(QKeySequence(Qt.Key_F7), self)
            self.bash_shortcut.activated.connect(self.actions.launch_bash)

        self.delete_shortcut = QShortcut(QKeySequence(Qt.Key_Delete), self)
        self.delete_shortcut.activated.connect(self.actions.delete_item)

        # Add clipboard shortcuts for copy/paste in same directory
        self.clipboard_copy_shortcut = QShortcut(QKeySequence("Ctrl+C"), self)
        self.clipboard_copy_shortcut.activated.connect(self.actions.copy_to_clipboard)

        self.clipboard_paste_shortcut = QShortcut(QKeySequence("Ctrl+V"), self)
        self.clipboard_paste_shortcut.activated.connect(
            self.actions.paste_from_clipboard
        )

        # setup hot reload for QSS
        self.setup_hot_reload()
        QTimer.singleShot(2500, self._auto_check_for_updates)

    def _setup_update_ui(self):
        self.update_manager = UpdateManager(self)
        self.update_progress_dialog = None
        status_bar = self.statusBar()
        status_bar.setSizeGripEnabled(False)
        status_bar.setFixedHeight(24)

        help_menu = self.menuBar().addMenu("&Help")

        self.check_updates_action = QAction("Check for Updates...", self)
        self.check_updates_action.triggered.connect(
            lambda: self.update_manager.check_for_updates(manual=True)
        )
        help_menu.addAction(self.check_updates_action)

        self.install_update_action = QAction("Install Available Update", self)
        self.install_update_action.setEnabled(False)
        self.install_update_action.triggered.connect(self.on_install_update_requested)
        help_menu.addAction(self.install_update_action)

        self.update_status_button = QPushButton()
        self.update_status_button.hide()
        self.update_status_button.setCursor(Qt.PointingHandCursor)
        self.update_status_button.setStyleSheet(
            "QPushButton {"
            " background-color: #1f7a47; color: white; border: none;"
            " border-radius: 4px; padding: 4px 10px; font-weight: bold; }"
            "QPushButton:hover { background-color: #166238; }"
        )
        self.update_status_button.clicked.connect(self.on_install_update_requested)
        self.statusBar().addPermanentWidget(self.update_status_button)

        self.update_manager.check_started.connect(self._on_update_check_started)
        self.update_manager.check_completed.connect(self._on_update_check_completed)
        self.update_manager.check_failed.connect(self._on_update_check_failed)
        self.update_manager.download_started.connect(self._on_update_download_started)
        self.update_manager.download_progress.connect(self._on_update_download_progress)
        self.update_manager.install_ready.connect(self._on_update_install_ready)
        self.update_manager.install_failed.connect(self._on_update_install_failed)

    def _auto_check_for_updates(self):
        self.update_manager.check_for_updates(manual=False)

    def _on_update_check_started(self, manual):
        if manual:
            self.statusBar().showMessage("Checking for updates...", 3000)

    def _on_update_check_completed(self, release, manual):
        if is_newer_version(release.version, APP_VERSION):
            self._set_update_available_ui(release.version)
            if manual:
                self._prompt_for_update(release)
            return

        self._clear_update_available_ui()
        if manual:
            QMessageBox.information(
                self,
                APP_DISPLAY_NAME,
                f"{APP_DISPLAY_NAME} is already up to date at version {APP_VERSION}.",
            )

    def _on_update_check_failed(self, message, manual):
        if manual:
            QMessageBox.warning(
                self,
                "Update Check Failed",
                f"Could not check for updates.\n\n{message}",
            )
        else:
            self.statusBar().showMessage("Automatic update check failed.", 3000)

    def _set_update_available_ui(self, version):
        self.install_update_action.setEnabled(True)
        self.update_status_button.setText(f"Update available: {version}")
        self.update_status_button.show()
        self.statusBar().showMessage(f"{APP_DISPLAY_NAME} {version} is available.", 5000)

    def _clear_update_available_ui(self):
        self.install_update_action.setEnabled(False)
        self.update_status_button.hide()

    def _prompt_for_update(self, release):
        if is_frozen_build() and release.asset is not None:
            choice = QMessageBox.question(
                self,
                "Update Available",
                self._build_update_prompt_text(release, auto_install=True),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes,
            )
            if choice == QMessageBox.Yes:
                self.on_install_update_requested()
            return

        choice = QMessageBox.question(
            self,
            "Update Available",
            self._build_update_prompt_text(release, auto_install=False),
            QMessageBox.Open | QMessageBox.Cancel,
            QMessageBox.Open,
        )
        if choice == QMessageBox.Open:
            webbrowser.open(release.html_url)

    def _build_update_prompt_text(self, release, auto_install):
        release_notes = (release.body or "").strip()
        if release_notes:
            release_notes = release_notes[:1200]
            message = (
                f"Version {release.version} is available.\n\n"
                f"Release notes:\n{release_notes}"
            )
        else:
            message = f"Version {release.version} is available."

        if auto_install:
            return message + "\n\nInstall the update now?"
        return message + "\n\nOpen the releases page?"

    def on_install_update_requested(self):
        release = self.update_manager.latest_release
        if release is None:
            self.statusBar().showMessage("No update is currently available.", 3000)
            return

        if not is_frozen_build() or release.asset is None:
            webbrowser.open(release.html_url)
            QMessageBox.information(
                self,
                APP_DISPLAY_NAME,
                "Automatic install is only available from packaged builds with a matching release asset."
                "\n\nThe releases page has been opened instead.",
            )
            return

        self.update_manager.download_and_install_update()

    def _on_update_download_started(self, release):
        self.update_progress_dialog = QProgressDialog(
            f"Downloading {APP_DISPLAY_NAME} {release.version}...",
            "",
            0,
            0,
            self,
        )
        self.update_progress_dialog.setWindowTitle("Installing Update")
        self.update_progress_dialog.setCancelButton(None)
        self.update_progress_dialog.setMinimumDuration(0)
        self.update_progress_dialog.setWindowModality(Qt.WindowModal)
        self.update_progress_dialog.show()

    def _on_update_download_progress(self, bytes_read, total_size):
        if self.update_progress_dialog is None:
            return
        if total_size > 0:
            self.update_progress_dialog.setMaximum(total_size)
            self.update_progress_dialog.setValue(bytes_read)
        else:
            self.update_progress_dialog.setMaximum(0)

    def _close_update_progress_dialog(self):
        if self.update_progress_dialog is not None:
            self.update_progress_dialog.close()
            self.update_progress_dialog = None

    def _on_update_install_ready(self, release):
        self._close_update_progress_dialog()
        QMessageBox.information(
            self,
            "Installing Update",
            f"{APP_DISPLAY_NAME} {release.version} has been downloaded. The app will now restart to apply the update.",
        )
        QApplication.instance().quit()

    def _on_update_install_failed(self, message):
        self._close_update_progress_dialog()
        QMessageBox.warning(
            self,
            "Update Failed",
            f"The update could not be installed.\n\n{message}",
        )

    def _apply_platform_window_constraints(self):
        if sys.platform != "darwin":
            return

        self.setMinimumSize(640, 420)
        self.splitter.setChildrenCollapsible(True)

        central = self.centralWidget()
        if central is not None:
            central.setMinimumSize(0, 0)

        for index in range(self.splitter.count()):
            pane = self.splitter.widget(index)
            if pane is not None:
                pane.setMinimumSize(0, 0)

    def _apply_macos_toolbar_button_tweaks(self):
        if sys.platform != "darwin":
            return

        left_height = self.left_up_btn.sizeHint().height()
        right_height = self.right_up_btn.sizeHint().height()

        left_buttons = [
            self.left_root_btn,
            self.left_home_btn,
            self.left_compare_btn,
            self.left_toggle_name_btn,
            self.left_toggle_timestamp_btn,
            self.left_toggle_hidden_btn,
            self.left_zoom_out_btn,
            self.left_zoom_in_btn,
            self.left_sort_name_btn,
            self.left_sort_time_btn,
        ]
        right_buttons = [
            self.right_root_btn,
            self.right_home_btn,
            self.right_compare_btn,
            self.right_toggle_name_btn,
            self.right_toggle_timestamp_btn,
            self.right_toggle_hidden_btn,
            self.right_zoom_out_btn,
            self.right_zoom_in_btn,
            self.right_sort_name_btn,
            self.right_sort_time_btn,
        ]

        target_width = 34

        for button in left_buttons:
            button.setFixedHeight(left_height)
            button.setMinimumWidth(target_width)

        for button in right_buttons:
            button.setFixedHeight(right_height)
            button.setMinimumWidth(target_width)

    def _apply_macos_default_pane_scale(self):
        if sys.platform != "darwin":
            return

        self.left_font_size = 14
        self.right_font_size = 14
        self._update_left_font()
        self._update_right_font()

    def minimumSizeHint(self):
        if sys.platform == "darwin":
            return QSize(640, 420)
        return super().minimumSizeHint()

    # navigation helpers omitted for brevity (unchanged)
    def set_left_root(self, path, add_history=True):
        if os.path.exists(path):
            # Normalize path separators to OS standard
            path = os.path.normpath(path)
            self.left_pathbar.setText(path)
            self.left_view.setRootIndex(
                self.left_proxy.mapFromSource(self.left_model.index(path))
            )
            if add_history:
                self.left_history = getattr(self, "left_history", [self.start_dir])
                self.left_history_index = getattr(self, "left_history_index", 0)
                self.left_history = self.left_history[: self.left_history_index + 1]
                self.left_history.append(path)
                self.left_history_index += 1

    def set_right_root(self, path, add_history=True):
        if os.path.exists(path):
            # Normalize path separators to OS standard
            path = os.path.normpath(path)
            self.right_pathbar.setText(path)
            self.right_view.setRootIndex(
                self.right_proxy.mapFromSource(self.right_model.index(path))
            )
            if add_history:
                self.right_history = getattr(self, "right_history", [self.start_dir])
                self.right_history_index = getattr(self, "right_history_index", 0)
                self.right_history = self.right_history[: self.right_history_index + 1]
                self.right_history.append(path)
                self.right_history_index += 1

    def setup_hot_reload(self):
        """Enable hot reload for QSS styles"""
        self.style_watcher = QFileSystemWatcher()
        style_path = os.path.join(os.path.dirname(__file__), "resources", "styles.qss")
        if os.path.exists(style_path):
            self.style_watcher.addPath(style_path)
            self.style_watcher.fileChanged.connect(self.reload_stylesheet)
        self.reload_stylesheet()

    def reload_stylesheet(self):
        """Reload the QSS stylesheet"""
        style_path = os.path.join(os.path.dirname(__file__), "resources", "styles.qss")
        try:
            if os.path.exists(style_path):
                with open(style_path, "r") as f:
                    self.setStyleSheet(f.read())
                print(f"✓ Reloaded stylesheet: {style_path}")
        except Exception as e:
            print(f"✗ Error loading stylesheet: {e}")

    def _get_state_file(self):
        """Get path to window state file"""
        return Path.home() / ".pyside6filemanager_state.json"

    def _save_window_state(self):
        """Save window position, size, and current directories"""
        try:
            state = {
                "x": self.x(),
                "y": self.y(),
                "width": self.width(),
                "height": self.height(),
                "maximized": self.isMaximized(),
                "left_path": self.left_pathbar.text(),
                "right_path": self.right_pathbar.text(),
            }
            with open(self._get_state_file(), "w") as f:
                json.dump(state, f)
        except Exception:
            pass  # Silently fail if can't save

    def _restore_window_state(self):
        """Restore window position, size, and current directories from last session"""
        try:
            state_file = self._get_state_file()
            if state_file.exists():
                with open(state_file, "r") as f:
                    state = json.load(f)
                # Use move() and resize() separately for better reliability
                self.move(state["x"], state["y"])
                self.resize(state["width"], state["height"])
                if state.get("maximized", False):
                    self.showMaximized()
                # Store paths for restoration after widgets are initialized
                self._saved_left_path = state.get("left_path")
                self._saved_right_path = state.get("right_path")
            else:
                # Default size if no saved state
                self.resize(1200, 700)
                self._saved_left_path = None
                self._saved_right_path = None
        except Exception:
            # Default size if restore fails
            self.resize(1200, 700)
            self._saved_left_path = None
            self._saved_right_path = None

    def closeEvent(self, event):
        """Save state on close"""
        self._save_window_state()
        super().closeEvent(event)

    def eventFilter(self, obj, event):
        """Track which view was last active"""
        if event.type() == QEvent.FocusIn:
            if obj == self.left_view:
                self.last_active_view = self.left_view
            elif obj == self.right_view:
                self.last_active_view = self.right_view
        return super().eventFilter(obj, event)

    def on_left_path_entered(self):
        self.set_left_root(self.left_pathbar.text())

    def on_right_path_entered(self):
        self.set_right_root(self.right_pathbar.text())

    def on_left_copy_path(self):
        clipboard = QApplication.clipboard()
        clipboard.setText(self.left_pathbar.text())
        # Visual feedback - temporarily change to checkmark icon
        original_icon = self.left_copy_btn.icon()
        self.left_copy_btn.setIcon(self.style().standardIcon(QStyle.SP_DialogOkButton))
        QTimer.singleShot(800, lambda: self.left_copy_btn.setIcon(original_icon))

    def on_right_copy_path(self):
        clipboard = QApplication.clipboard()
        clipboard.setText(self.right_pathbar.text())
        # Visual feedback - temporarily change to checkmark icon
        original_icon = self.right_copy_btn.icon()
        self.right_copy_btn.setIcon(self.style().standardIcon(QStyle.SP_DialogOkButton))
        QTimer.singleShot(800, lambda: self.right_copy_btn.setIcon(original_icon))

    def on_left_double_click(self, index):
        # Map proxy index to source model index
        source_index = self.left_proxy.mapToSource(index)
        path = self.left_model.filePath(source_index)
        if os.path.isdir(path):
            self.set_left_root(path)
        else:
            open_file(path)

    def on_left_selection_changed(self, selected, deselected):
        """Handle left selection changes - clear right selection or track compares."""
        if selected.indexes():
            if self.compare_mode:
                # In compare mode, track selections from either pane
                source_index = self.left_proxy.mapToSource(selected.indexes()[0])
                path = self.left_model.filePath(source_index)

                if path not in self.compare_selections:
                    self.compare_selections.append(path)

                    # If we have 2 selections, launch Beyond Compare
                    if len(self.compare_selections) == 2:
                        self._launch_beyond_compare(
                            self.compare_selections[0], self.compare_selections[1]
                        )
                        # Reset compare mode for both panes
                        self.compare_selections = []
                        self.compare_mode = False
                        self.left_compare_btn.setChecked(False)
                        self.right_compare_btn.setChecked(False)
            else:
                self.right_view.clearSelection()

    def on_right_double_click(self, index):
        # Map proxy index to source model index
        source_index = self.right_proxy.mapToSource(index)
        path = self.right_model.filePath(source_index)
        if os.path.isdir(path):
            self.set_right_root(path)
        else:
            open_file(path)

    def on_right_selection_changed(self, selected, deselected):
        """Handle right selection changes - clear left selection or track compares."""
        if selected.indexes():
            if self.compare_mode:
                # In compare mode, track selections from either pane
                source_index = self.right_proxy.mapToSource(selected.indexes()[0])
                path = self.right_model.filePath(source_index)

                if path not in self.compare_selections:
                    self.compare_selections.append(path)

                    # If we have 2 selections, launch Beyond Compare
                    if len(self.compare_selections) == 2:
                        self._launch_beyond_compare(
                            self.compare_selections[0], self.compare_selections[1]
                        )
                        # Reset compare mode for both panes
                        self.compare_selections = []
                        self.compare_mode = False
                        self.left_compare_btn.setChecked(False)
                        self.right_compare_btn.setChecked(False)
            else:
                self.left_view.clearSelection()
                self.left_view.clearSelection()

    def on_left_home(self):
        home = os.path.expanduser("~")
        self.set_left_root(home)

    def on_left_root(self):
        # On Windows, go to C:\ or the drive of current path; on Unix, go to /
        if os.name == "nt":
            current = self.left_pathbar.text()
            drive = os.path.splitdrive(current)[0]
            root = drive + "\\" if drive else "C:\\"
        else:
            root = "/"
        self.set_left_root(root)

    def on_left_up(self):
        current = self.left_pathbar.text()
        parent = os.path.dirname(current.rstrip("\\/"))
        if parent and os.path.exists(parent):
            self.set_left_root(parent)

    def on_right_home(self):
        home = os.path.expanduser("~")
        self.set_right_root(home)

    def on_right_root(self):
        # On Windows, go to C:\ or the drive of current path; on Unix, go to /
        if os.name == "nt":
            current = self.right_pathbar.text()
            drive = os.path.splitdrive(current)[0]
            root = drive + "\\" if drive else "C:\\"
        else:
            root = "/"
        self.set_right_root(root)

    def on_right_up(self):
        current = self.right_pathbar.text()
        parent = os.path.dirname(current.rstrip("\\/"))
        if parent and os.path.exists(parent):
            self.set_right_root(parent)

    def on_left_back(self):
        if getattr(self, "left_history_index", 0) > 0:
            self.left_history_index -= 1
            self.set_left_root(
                self.left_history[self.left_history_index], add_history=False
            )

    def on_left_forward(self):
        if (
            getattr(self, "left_history_index", 0)
            < len(getattr(self, "left_history", [])) - 1
        ):
            self.left_history_index += 1
            self.set_left_root(
                self.left_history[self.left_history_index], add_history=False
            )

    def on_right_back(self):
        if getattr(self, "right_history_index", 0) > 0:
            self.right_history_index -= 1
            self.set_right_root(
                self.right_history[self.right_history_index], add_history=False
            )

    def on_right_forward(self):
        if (
            getattr(self, "right_history_index", 0)
            < len(getattr(self, "right_history", [])) - 1
        ):
            self.right_history_index += 1
            self.set_right_root(
                self.right_history[self.right_history_index], add_history=False
            )

    def on_left_zoom_in(self):
        """Increase font size for left pane."""
        self.left_font_size = min(self.left_font_size + 2, 24)
        self._update_left_font()

    def on_left_zoom_out(self):
        """Decrease font size for left pane."""
        self.left_font_size = max(self.left_font_size - 2, 6)
        self._update_left_font()

    def on_left_toggle_hidden(self):
        """Toggle visibility of hidden files in left pane."""
        self.left_proxy.show_hidden = self.left_toggle_hidden_btn.isChecked()
        self.left_proxy.invalidateFilter()

    def on_left_toggle_name(self):
        """Toggle name display and sort button in left pane."""
        show = self.left_toggle_name_btn.isChecked()

        if show:
            # Show name sort button
            self.left_sort_name_btn.show()
        else:
            # Hide name sort button
            self.left_sort_name_btn.hide()

    def on_left_compare(self):
        """Toggle compare mode - works across both panes."""
        self.compare_mode = self.left_compare_btn.isChecked()
        # Sync the other pane's button
        self.right_compare_btn.setChecked(self.compare_mode)

        if self.compare_mode:
            # Reset selections when entering compare mode
            self.compare_selections = []
            # Clear both views so user starts fresh
            self.left_view.clearSelection()
            self.right_view.clearSelection()
        else:
            # Clear selections when exiting compare mode
            self.compare_selections = []

    def on_left_toggle_timestamp(self):
        """Toggle timestamp display in left pane."""
        show = not self.left_delegate.show_timestamps
        self.left_delegate.show_timestamps = show
        self.left_toggle_timestamp_btn.setChecked(show)

        if show:
            # Show timestamps and sort buttons (but don't change sorting yet)
            self.left_sort_time_btn.show()
            self.left_top_pad.hide()  # Hide top padding to make room for sort buttons
        else:
            # Hide timestamps and sort buttons, return to name sorting
            self.left_sort_time_btn.hide()
            self.left_top_pad.show()  # Show top padding when sort buttons hidden
            self.left_proxy.sort_by_time = False
            self.left_proxy.invalidate()

        self.left_view.viewport().update()

    def on_left_sort_name(self):
        """Toggle name sorting direction for left pane."""
        self.left_proxy.sort_by_time = False
        # Toggle between ascending and descending
        self.left_proxy.name_ascending = not self.left_proxy.name_ascending
        self.left_proxy.invalidate()

    def on_left_sort_time(self):
        """Toggle time sorting direction for left pane."""
        self.left_proxy.sort_by_time = True
        # Toggle between ascending and descending
        self.left_proxy.time_ascending = not self.left_proxy.time_ascending
        self.left_proxy.invalidate()

    def _update_left_font(self):
        """Apply font size to left list view."""
        from PySide6.QtGui import QFont
        from PySide6.QtCore import QSize

        font = QFont()
        font.setPointSize(self.left_font_size)
        self.left_view.setFont(font)
        if sys.platform == "darwin":
            self.left_pathbar.setFont(font)
        # Scale icon size proportionally with font size
        icon_scale = 2.2 if sys.platform == "darwin" else 1.8
        icon_size = int(self.left_font_size * icon_scale)
        self.left_view.setIconSize(QSize(icon_size, icon_size))

    def on_right_zoom_in(self):
        """Increase font size for right pane."""
        self.right_font_size = min(self.right_font_size + 2, 24)
        self._update_right_font()

    def on_right_zoom_out(self):
        """Decrease font size for right pane."""
        self.right_font_size = max(self.right_font_size - 2, 6)
        self._update_right_font()

    def on_right_toggle_hidden(self):
        """Toggle visibility of hidden files in right pane."""
        self.right_proxy.show_hidden = self.right_toggle_hidden_btn.isChecked()
        self.right_proxy.invalidateFilter()

    def on_right_toggle_name(self):
        """Toggle name display and sort button in right pane."""
        show = self.right_toggle_name_btn.isChecked()

        if show:
            # Show name sort button
            self.right_sort_name_btn.show()
        else:
            # Hide name sort button
            self.right_sort_name_btn.hide()

    def on_right_compare(self):
        """Toggle compare mode - works across both panes."""
        self.compare_mode = self.right_compare_btn.isChecked()
        # Sync the other pane's button
        self.left_compare_btn.setChecked(self.compare_mode)

        if self.compare_mode:
            # Reset selections when entering compare mode
            self.compare_selections = []
            # Clear both views so user starts fresh
            self.left_view.clearSelection()
            self.right_view.clearSelection()
        else:
            # Clear selections when exiting compare mode
            self.compare_selections = []

    def on_right_toggle_timestamp(self):
        """Toggle timestamp display in right pane."""
        show = not self.right_delegate.show_timestamps
        self.right_delegate.show_timestamps = show
        self.right_toggle_timestamp_btn.setChecked(show)

        if show:
            # Show timestamps and sort buttons (but don't change sorting yet)
            self.right_sort_time_btn.show()
            self.right_top_pad.hide()  # Hide top padding to make room for sort buttons
        else:
            # Hide timestamps and sort buttons, return to name sorting
            self.right_sort_time_btn.hide()
            self.right_top_pad.show()  # Show top padding when sort buttons hidden
            self.right_proxy.sort_by_time = False
            self.right_proxy.invalidate()

        self.right_view.viewport().update()

    def on_right_sort_name(self):
        """Toggle name sorting direction for right pane."""
        self.right_proxy.sort_by_time = False
        # Toggle between ascending and descending
        self.right_proxy.name_ascending = not self.right_proxy.name_ascending
        self.right_proxy.invalidate()

    def on_right_sort_time(self):
        """Toggle time sorting direction for right pane."""
        self.right_proxy.sort_by_time = True
        # Toggle between ascending and descending
        self.right_proxy.time_ascending = not self.right_proxy.time_ascending
        self.right_proxy.invalidate()

    def _update_right_font(self):
        """Apply font size to right list view."""
        from PySide6.QtGui import QFont
        from PySide6.QtCore import QSize

        font = QFont()
        font.setPointSize(self.right_font_size)
        self.right_view.setFont(font)
        if sys.platform == "darwin":
            self.right_pathbar.setFont(font)
        # Scale icon size proportionally with font size
        icon_scale = 2.2 if sys.platform == "darwin" else 1.8
        icon_size = int(self.right_font_size * icon_scale)
        self.right_view.setIconSize(QSize(icon_size, icon_size))

    def _get_resource_path(self, relative_path):
        """Get absolute path to resource, works for dev and for PyInstaller"""
        try:
            # PyInstaller creates a temp folder and stores path in _MEIPASS
            base_path = sys._MEIPASS
        except Exception:
            base_path = os.path.abspath(".")
        return os.path.join(base_path, relative_path)

    def _get_vscode_icon(self):
        """Try to load the VS Code icon from the installation directory."""
        import sys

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
                    # Use QFileIconProvider to properly extract the icon from the executable
                    icon_provider = QFileIconProvider()
                    file_info = QFileInfo(vscode_path)
                    icon = icon_provider.icon(file_info)
                    if not icon.isNull():
                        return icon
        elif sys.platform.startswith("darwin"):
            vscode_path = "/Applications/Visual Studio Code.app"
            if os.path.exists(vscode_path):
                icon_provider = QFileIconProvider()
                file_info = QFileInfo(vscode_path)
                icon = icon_provider.icon(file_info)
                if not icon.isNull():
                    return icon

        # Fallback to a standard icon
        return self.style().standardIcon(QStyle.SP_FileDialogDetailedView)

    def on_left_context_menu(self, position):
        """Show context menu for left pane."""
        index = self.left_view.indexAt(position)

        menu = QMenu()

        if index.isValid():
            # Context menu for a selected item
            source_index = self.left_proxy.mapToSource(index)
            path = self.left_model.filePath(source_index)
            is_dir = os.path.isdir(path)

            # Make sure item is selected when right-clicking
            self.left_view.setCurrentIndex(index)

            rename_action = menu.addAction("Rename")
            rename_action.triggered.connect(self.actions.rename_item)

            menu.addSeparator()

            vscode_action = menu.addAction(self._vscode_icon, "Open with Code")
            vscode_action.triggered.connect(self.actions.open_with_vscode)

            if sys.platform.startswith("win"):
                explorer_action = menu.addAction("Show in File Explorer")
                explorer_action.triggered.connect(self.actions.show_in_explorer)

            menu.addSeparator()

            copy_action = menu.addAction("Copy to Other Pane")
            copy_action.triggered.connect(self.actions.copy_item)

            move_action = menu.addAction("Move to Other Pane")
            move_action.triggered.connect(self.actions.move_item)

            menu.addSeparator()

            delete_action = menu.addAction("Delete")
            delete_action.triggered.connect(self.actions.delete_item)

            menu.addSeparator()

            properties_action = menu.addAction("Properties")
            properties_action.triggered.connect(self.actions.show_properties)
        else:
            # Context menu for empty space
            new_dir_action = menu.addAction("New Directory")
            new_dir_action.triggered.connect(self.actions.create_directory)

            new_file_action = menu.addAction("New File")
            new_file_action.triggered.connect(self.actions.create_file)

            menu.addSeparator()

            # Platform-specific terminal menu items
            if sys.platform.startswith("win"):
                cmd_action = menu.addAction("Open CMD Here")
                cmd_action.triggered.connect(self.actions.launch_terminal)

                bash_action = menu.addAction("Open Bash Here")
                bash_action.triggered.connect(self.actions.launch_bash)
            else:
                term_action = menu.addAction("Open Terminal Here")
                term_action.triggered.connect(self.actions.launch_terminal)

        menu.exec(self.left_view.viewport().mapToGlobal(position))

    def on_right_context_menu(self, position):
        """Show context menu for right pane."""
        index = self.right_view.indexAt(position)

        menu = QMenu()

        if index.isValid():
            # Context menu for a selected item
            source_index = self.right_proxy.mapToSource(index)
            path = self.right_model.filePath(source_index)
            is_dir = os.path.isdir(path)

            # Make sure item is selected when right-clicking
            self.right_view.setCurrentIndex(index)

            rename_action = menu.addAction("Rename")
            rename_action.triggered.connect(self.actions.rename_item)

            menu.addSeparator()

            vscode_action = menu.addAction(self._vscode_icon, "Open with Code")
            vscode_action.triggered.connect(self.actions.open_with_vscode)

            if sys.platform.startswith("win"):
                explorer_action = menu.addAction("Show in File Explorer")
                explorer_action.triggered.connect(self.actions.show_in_explorer)

            menu.addSeparator()

            copy_action = menu.addAction("Copy to Other Pane")
            copy_action.triggered.connect(self.actions.copy_item)

            move_action = menu.addAction("Move to Other Pane")
            move_action.triggered.connect(self.actions.move_item)

            menu.addSeparator()

            delete_action = menu.addAction("Delete")
            delete_action.triggered.connect(self.actions.delete_item)

            menu.addSeparator()

            properties_action = menu.addAction("Properties")
            properties_action.triggered.connect(self.actions.show_properties)
        else:
            # Context menu for empty space
            new_dir_action = menu.addAction("New Directory")
            new_dir_action.triggered.connect(self.actions.create_directory)

            new_file_action = menu.addAction("New File")
            new_file_action.triggered.connect(self.actions.create_file)

            menu.addSeparator()

            # Platform-specific terminal menu items
            if sys.platform.startswith("win"):
                cmd_action = menu.addAction("Open CMD Here")
                cmd_action.triggered.connect(self.actions.launch_terminal)

                bash_action = menu.addAction("Open Bash Here")
                bash_action.triggered.connect(self.actions.launch_bash)
            else:
                term_action = menu.addAction("Open Terminal Here")
                term_action.triggered.connect(self.actions.launch_terminal)

        menu.exec(self.right_view.viewport().mapToGlobal(position))

    def _launch_beyond_compare(self, path1, path2):
        """Launch Beyond Compare to compare two files or folders."""
        import subprocess
        import shutil
        from PySide6.QtWidgets import QMessageBox

        # Normalize paths
        path1 = os.path.normpath(path1)
        path2 = os.path.normpath(path2)

        try:
            # Try to find Beyond Compare executable
            bc_exe = None

            # First, try shutil.which for bcompare and BCompare
            for cmd in ["bcompare", "BCompare", "BComp"]:
                bc_exe = shutil.which(cmd)
                if bc_exe:
                    break

            if not bc_exe and sys.platform.startswith("win"):
                # Check Windows registry for installation path
                import winreg

                try:
                    # Check HKEY_CURRENT_USER first
                    key = winreg.OpenKey(
                        winreg.HKEY_CURRENT_USER,
                        r"Software\Scooter Software\Beyond Compare",
                    )
                    install_dir = winreg.QueryValueEx(key, "ExePath")[0]
                    winreg.CloseKey(key)
                    if os.path.exists(install_dir):
                        bc_exe = install_dir
                except:
                    pass

                if not bc_exe:
                    # Check HKEY_LOCAL_MACHINE
                    try:
                        key = winreg.OpenKey(
                            winreg.HKEY_LOCAL_MACHINE,
                            r"Software\Scooter Software\Beyond Compare",
                        )
                        install_dir = winreg.QueryValueEx(key, "ExePath")[0]
                        winreg.CloseKey(key)
                        if os.path.exists(install_dir):
                            bc_exe = install_dir
                    except:
                        pass

                if not bc_exe:
                    # Check 32-bit registry on 64-bit Windows
                    try:
                        key = winreg.OpenKey(
                            winreg.HKEY_LOCAL_MACHINE,
                            r"Software\WOW6432Node\Scooter Software\Beyond Compare",
                        )
                        install_dir = winreg.QueryValueEx(key, "ExePath")[0]
                        winreg.CloseKey(key)
                        if os.path.exists(install_dir):
                            bc_exe = install_dir
                    except:
                        pass

                # Fallback: check common installation paths
                if not bc_exe:
                    bc_paths = [
                        r"C:\Program Files\Beyond Compare 4\BCompare.exe",
                        r"C:\Program Files (x86)\Beyond Compare 4\BCompare.exe",
                        r"C:\Program Files\Beyond Compare 5\BCompare.exe",
                        r"C:\Program Files (x86)\Beyond Compare 5\BCompare.exe",
                        r"C:\Program Files\Beyond Compare 3\BCompare.exe",
                        r"C:\Program Files (x86)\Beyond Compare 3\BCompare.exe",
                    ]
                    for bc_path in bc_paths:
                        if os.path.exists(bc_path):
                            bc_exe = bc_path
                            break
            elif not bc_exe and sys.platform.startswith("darwin"):
                bc_exe = "/Applications/Beyond Compare.app/Contents/MacOS/bcomp"
                if not os.path.exists(bc_exe):
                    bc_exe = None

            if bc_exe:
                # On Windows, use CREATE_NO_WINDOW to prevent console window from appearing
                if sys.platform.startswith("win"):
                    subprocess.Popen([bc_exe, path1, path2], creationflags=subprocess.CREATE_NO_WINDOW)
                else:
                    subprocess.Popen([bc_exe, path1, path2])
            else:
                QMessageBox.warning(
                    self,
                    "Error",
                    "Beyond Compare not found. Please install Beyond Compare or ensure 'bcompare' is in PATH.",
                )
        except Exception as e:
            QMessageBox.warning(
                self, "Error", f"Failed to launch Beyond Compare: {str(e)}"
            )
