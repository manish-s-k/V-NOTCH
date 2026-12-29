from PySide6.QtWidgets import QWidget, QApplication
from PySide6.QtCore import (
    Qt,
    QRect,
    QTimer,
    QPropertyAnimation,
    QEasingCurve
)
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
    QLinearGradient,
    QPen
)


class NotchWindow(QWidget):

    def __init__(self, config):
        super().__init__()

        self.config = config
        self.values = self.config.get_all()

        # Keep Expanded starts in the expanded state.
        self.expanded = bool(self.values.get("keep_expanded", False))

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )

        self.setMouseTracking(True)

        self.animation = QPropertyAnimation(self, b"geometry")
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)

        self.trigger_timer = QTimer(self)
        self.trigger_timer.setSingleShot(True)
        self.trigger_timer.timeout.connect(self.expand)

        self.collapse_timer = QTimer(self)
        self.collapse_timer.setSingleShot(True)
        self.collapse_timer.timeout.connect(self.collapse)

        self.update_geometry()
        self.show()

    # ---------------------------------
    # SCREEN POSITION
    # ---------------------------------

    def screen_geometry(self):
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return QRect(0, 0, 1920, 1080)
        return screen.geometry()

    def collapsed_geometry(self):
        screen = self.screen_geometry()
        width = self.values["collapsed_width"]
        height = self.values["collapsed_height"]
        x = screen.x() + (screen.width() - width) // 2
        y = screen.y()
        return QRect(x, y, width, height)

    def expanded_geometry(self):
        screen = self.screen_geometry()
        width = self.values["expanded_width"]
        height = self.values["expanded_height"]
        x = screen.x() + (screen.width() - width) // 2
        y = screen.y()
        return QRect(x, y, width, height)

    def update_geometry(self):
        if self.expanded:
            self.setGeometry(self.expanded_geometry())
        else:
            self.setGeometry(self.collapsed_geometry())
        self.update()

    # ---------------------------------
    # SETTINGS
    # ---------------------------------

    def apply_settings(self, values):
        was_keep_expanded = bool(self.values.get("keep_expanded", False))
        self.values.update(values)

        if self.values.get("keep_expanded", False):
            self.trigger_timer.stop()
            self.collapse_timer.stop()
            if not self.expanded:
                self.expand()
            else:
                self.animate_to(
                    self.expanded_geometry(),
                    self.values["expand_speed"]
                )
            return

        self.animation.stop()
        self.update_geometry()

        # If Keep Expanded was just disabled, resume normal hover behavior.
        if was_keep_expanded and self.values.get("automatic_collapse", True):
            if not self.underMouse() and self.expanded:
                self.collapse_timer.start(self.values["collapse_delay"])

    # ---------------------------------
    # MOUSE INTERACTION
    # ---------------------------------

    def enterEvent(self, event):
        self.collapse_timer.stop()

        if self.values.get("hover_to_expand", True):
            # Preserve upper-border-only activation.
            if not self.expanded and event.position().y() <= 3:
                delay = self.values["trigger_delay"]
                self.trigger_timer.start(delay)

        super().enterEvent(event)

    def leaveEvent(self, event):
        self.trigger_timer.stop()

        if (
            self.expanded
            and self.values.get("automatic_collapse", True)
            and not self.values.get("keep_expanded", False)
        ):
            delay = self.values["collapse_delay"]
            self.collapse_timer.start(delay)

        super().leaveEvent(event)

    # ---------------------------------
    # EXPANSION
    # ---------------------------------

    def expand(self):
        if self.expanded:
            return

        self.expanded = True
        self.animate_to(
            self.expanded_geometry(),
            self.values["expand_speed"]
        )

    # ---------------------------------
    # COLLAPSE
    # ---------------------------------

    def collapse(self):
        if not self.expanded:
            return

        if self.values.get("keep_expanded", False):
            return

        if not self.values.get("automatic_collapse", True):
            return

        self.expanded = False
        self.animate_to(
            self.collapsed_geometry(),
            self.values["collapse_speed"]
        )

    # ---------------------------------
    # ANIMATION
    # ---------------------------------

    def animate_to(self, target, duration):
        self.animation.stop()
        self.animation.setDuration(duration)
        self.animation.setStartValue(self.geometry())
        self.animation.setEndValue(target)
        self.animation.start()

    # ---------------------------------
    # LIQUID GLASS DESIGN
    # ---------------------------------

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        r = min(self.values["corner_radius"], h // 2, w // 2)

        path = QPainterPath()
        path.moveTo(0, 0)
        path.lineTo(w, 0)
        path.lineTo(w, h - r)
        path.quadTo(w, h, w - r, h)
        path.lineTo(r, h)
        path.quadTo(0, h, 0, h - r)
        path.closeSubpath()

        painter.save()
        painter.setClipPath(path)

        # GLASS BASE
        base = QLinearGradient(0, 0, 0, h)
        base.setColorAt(0.0, QColor(40, 45, 60, 185))
        base.setColorAt(0.5, QColor(25, 35, 50, 165))
        base.setColorAt(1.0, QColor(15, 20, 30, 195))
        painter.fillRect(self.rect(), base)

        # BOTTOM REFLECTION
        bottom = QLinearGradient(0, h * 0.6, 0, h)
        bottom.setColorAt(0.0, QColor(255, 255, 255, 0))
        bottom.setColorAt(1.0, QColor(255, 255, 255, 20))
        painter.fillRect(self.rect(), bottom)

        painter.restore()

        # GLASS BORDER
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(255, 255, 255, 85), 1))
        painter.drawPath(path)
        painter.end()
