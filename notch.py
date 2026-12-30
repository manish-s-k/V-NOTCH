
from PySide6.QtWidgets import (
    QWidget,
    QApplication,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QLayout,
    QSlider,
    QSizePolicy
)

from PySide6.QtCore import (
    Qt,
    QRect,
    QTimer,
    QPropertyAnimation,
    QEasingCurve,
    QSignalBlocker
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

        self.stage = 2 if self.values.get("keep_expanded", False) else 0
        self.expanded = self.stage == 2

        self.volume_callback = None
        self.volume_dragging = False
        self.compact_mode = "notification"
        self.selected_feature = "Music"

        self.setMinimumSize(0, 0)
        self.setMouseTracking(True)

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )

        self.animation = QPropertyAnimation(self, b"geometry")
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)

        self.trigger_timer = QTimer(self)
        self.trigger_timer.setSingleShot(True)
        self.trigger_timer.timeout.connect(self.expand)

        self.collapse_timer = QTimer(self)
        self.collapse_timer.setSingleShot(True)
        self.collapse_timer.timeout.connect(self.collapse)

        self.notification_timer = QTimer(self)
        self.notification_timer.setSingleShot(True)
        self.notification_timer.timeout.connect(self.close_notification)

        self.create_interface()
        self.update_stage_visibility()
        self.update_geometry()
        self.show()

    # =================================
    # INTERFACE
    # =================================

    def create_interface(self):

        self.main_layout = QVBoxLayout(self)

        self.main_layout.setSizeConstraint(
            QLayout.SizeConstraint.SetNoConstraint
        )

        # NOTIFICATION

        self.notification_widget = QWidget(self)

        notification_layout = QHBoxLayout(
            self.notification_widget
        )

        notification_layout.setContentsMargins(8, 4, 8, 4)
        notification_layout.setSpacing(12)

        self.notification_icon = QLabel("●")

        self.notification_icon.setStyleSheet("""
            color: #4ADE80;
            font-size: 20px;
            background: transparent;
        """)

        notification_text_layout = QVBoxLayout()
        notification_text_layout.setSpacing(3)

        self.notification_title = QLabel("Notification")

        self.notification_title.setStyleSheet("""
            color: white;
            font-size: 14px;
            font-weight: bold;
            background: transparent;
        """)

        self.notification_message = QLabel("")

        self.notification_message.setStyleSheet("""
            color: #C4C8D2;
            font-size: 14px;
            background: transparent;
        """)

        notification_text_layout.addWidget(self.notification_title)
        notification_text_layout.addWidget(self.notification_message)

        notification_layout.addWidget(self.notification_icon)
        notification_layout.addLayout(notification_text_layout)
        notification_layout.addStretch()

                # VOLUME SLIDER

        self.volume_widget = QWidget(self)

        volume_layout = QHBoxLayout(self.volume_widget)
        volume_layout.setContentsMargins(24, 3, 24, 3)
        volume_layout.setSpacing(12)

        self.volume_icon = QLabel("🔊")
        self.volume_icon.setFixedWidth(28)
        self.volume_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.volume_icon.setStyleSheet("""
            color: white;
            font-size: 22px;
            background: transparent;
        """)

        self.volume_slider = QSlider(
            Qt.Orientation.Horizontal
        )

        self.volume_slider.setRange(0, 100)
        self.volume_slider.setSingleStep(1)
        self.volume_slider.setPageStep(5)

        self.volume_slider.setMinimumWidth(0)
        self.volume_slider.setFixedHeight(34)

        self.volume_slider.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed
        )

        self.volume_slider.setStyleSheet("""
    QSlider {
        background: transparent;
        border: none;
    }

    QSlider::groove:horizontal {
        height: 16px;
        border-radius: 8px;
        background: rgba(170, 170, 175, 210);
        border: 1px solid rgba(255, 255, 255, 70);
    }

    QSlider::sub-page:horizontal {
        background: #FFFFFF;
        border-radius: 8px;
    }

    QSlider::add-page:horizontal {
        background: rgba(165, 165, 170, 210);
        border-radius: 8px;
    }

    QSlider::handle:horizontal {
        background: #FFFFFF;
        border: none;
        width: 28px;
        height: 28px;
        margin: -6px 0px;
        border-radius: 14px;
    }
""")

        self.volume_slider.valueChanged.connect(
            self.on_volume_slider_changed
        )

        self.volume_slider.sliderPressed.connect(
            self.on_volume_slider_pressed
        )

        self.volume_slider.sliderReleased.connect(
            self.on_volume_slider_released
        )

        volume_layout.addWidget(self.volume_icon)
        volume_layout.addWidget(self.volume_slider, 1)
        # NAVIGATION

        self.navigation_widget = QWidget(self)

        self.navigation_layout = QHBoxLayout(
            self.navigation_widget
        )

        self.navigation_layout.setContentsMargins(0, 0, 0, 0)
        self.navigation_layout.setSpacing(0)

        self.features = {
            "Music": "♫",
            "Web": "◎",
            "Notifications": "♧",
            "Messages": "✉",
            "Terminal": ">_",
            "Files": "▣",
            "Clipboard": "▤",
            "Applications": "⠿",
            "Quick Settings": "☷",
            "Audio": "◖",
            "Settings": "⚙",
            "Appearance": "◐"
        }

        self.navigation_buttons = {}

        for name, symbol in self.features.items():

            button = QPushButton(symbol)

            button.setMinimumWidth(0)
            button.setMinimumHeight(32)

            button.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Fixed
            )

            button.setToolTip(name)

            button.setCursor(
                Qt.CursorShape.PointingHandCursor
            )

            button.setFocusPolicy(
                Qt.FocusPolicy.NoFocus
            )

            button.clicked.connect(
                lambda checked=False, feature=name:
                self.select_feature(feature)
            )

            self.navigation_layout.addWidget(button, 1)
            self.navigation_buttons[name] = button

        self.update_navigation_style()

        # FEATURE PANEL

        self.feature_panel = QWidget(self)

        feature_layout = QVBoxLayout(self.feature_panel)
        feature_layout.setContentsMargins(12, 5, 12, 5)
        feature_layout.setSpacing(7)

        self.feature_title = QLabel("Music")

        self.feature_title.setStyleSheet("""
            color: #FFFFFF;
            font-size: 16px;
            font-weight: 600;
            background: transparent;
        """)

        self.feature_description = QLabel(
            "Music controls will appear here."
        )

        self.feature_description.setWordWrap(True)

        self.feature_description.setStyleSheet("""
            color: #B9C0CE;
            font-size: 12px;
            background: transparent;
        """)

        feature_layout.addWidget(self.feature_title)
        feature_layout.addWidget(self.feature_description)
        feature_layout.addStretch()

        # MAIN LAYOUT

        self.main_layout.addWidget(self.notification_widget)
        self.main_layout.addWidget(self.volume_widget)
        self.main_layout.addWidget(self.navigation_widget)
        self.main_layout.addWidget(self.feature_panel)

    # =================================
    # RESPONSIVE NAVIGATION
    # =================================

    def update_navigation_style(self):

        if not hasattr(self, "navigation_buttons"):
            return

        available_width = max(1, self.width() - 28)

        icon_size = max(
            10,
            min(18, available_width // max(1, len(self.features) * 2))
        )

        for feature, button in self.navigation_buttons.items():

            color = (
                "#60A5FA"
                if feature == self.selected_feature
                else "#D7DBE5"
            )

            button.setStyleSheet(f"""
                QPushButton {{
                    color: {color};
                    background: transparent;
                    border: none;
                    padding: 0px;
                    font-size: {icon_size}px;
                }}

                QPushButton:hover {{
                    color: #60A5FA;
                }}
            """)

    def resizeEvent(self, event):

        super().resizeEvent(event)
        self.update_navigation_style()

    # =================================
    # VOLUME CONTROL
    # =================================

    def set_muted(self, muted):
        self.volume_icon.setText("🔇" if muted else "🔊")

    def show_volume_control(self, volume, callback):

        if self.stage == 2:
            return

        self.volume_callback = callback
        self.compact_mode = "volume"

        self.trigger_timer.stop()
        self.collapse_timer.stop()

        self.notification_widget.hide()
        self.volume_widget.show()

        self.stage = 1
        self.update_stage_visibility()

        blocker = QSignalBlocker(self.volume_slider)

        self.volume_slider.setValue(
            max(0, min(100, round(volume * 100)))
        )

        del blocker

        if not self.volume_dragging:
            self.notification_timer.start(1800)

        self.animate_to(
            self.compact_geometry(),
            self.values["expand_speed"]
        )

    def update_volume_control(self, volume):

        if self.compact_mode != "volume":
            return

        blocker = QSignalBlocker(self.volume_slider)

        self.volume_slider.setValue(
            max(0, min(100, round(volume * 100)))
        )

        del blocker

    def on_volume_slider_changed(self, value):

        if self.volume_callback is not None:
            self.volume_callback(value / 100.0)

        if self.stage == 1:
            self.notification_timer.start(1800)

    def on_volume_slider_pressed(self):

        self.volume_dragging = True
        self.notification_timer.stop()

    def on_volume_slider_released(self):

        self.volume_dragging = False

        if self.stage == 1:
            self.notification_timer.start(1800)

    # =================================
    # NOTIFICATIONS
    # =================================

    def show_notification(
        self,
        title,
        message,
        duration=None,
        icon="●"
    ):

        if self.stage == 2:
            self.feature_title.setText(title)
            self.feature_description.setText(message)
            return

        self.trigger_timer.stop()
        self.collapse_timer.stop()
        self.notification_timer.stop()

        self.compact_mode = "notification"

        self.notification_title.setText(title)
        self.notification_message.setText(message)
        self.notification_icon.setText(icon)

        self.volume_widget.hide()
        self.notification_widget.show()

        self.stage = 1
        self.update_stage_visibility()

        self.animate_to(
            self.compact_geometry(),
            self.values["expand_speed"]
        )

        if duration is None:
            duration = self.values.get(
                "notification_duration", 3000
            )

        self.notification_timer.start(duration)

    def close_notification(self):

        if self.stage != 1:
            return

        if self.volume_dragging:
            return

        self.stage = 0
        self.compact_mode = "notification"

        self.update_stage_visibility()

        self.animate_to(
            self.collapsed_geometry(),
            self.values["collapse_speed"]
        )

    # =================================
    # FEATURE NAVIGATION
    # =================================

    def select_feature(self, name):

        self.selected_feature = name

        self.feature_title.setText(name)

        self.feature_description.setText(
            name + " panel is ready for development."
        )

        self.update_navigation_style()

    # =================================
    # STAGE VISIBILITY
    # =================================

    def update_stage_visibility(self):

        self.navigation_widget.setVisible(self.stage == 2)
        self.feature_panel.setVisible(self.stage == 2)

        if self.stage == 1:

            self.notification_widget.setVisible(
                self.compact_mode == "notification"
            )

            self.volume_widget.setVisible(
                self.compact_mode == "volume"
            )

        else:

            self.notification_widget.hide()
            self.volume_widget.hide()

        self.expanded = self.stage == 2

        # Remove layout margins when collapsed.
        # This allows the real window height to reach 2 px.
        if self.stage == 0:

            self.main_layout.setContentsMargins(0, 0, 0, 0)
            self.main_layout.setSpacing(0)

        elif self.stage == 1:

            self.main_layout.setContentsMargins(12, 8, 12, 8)
            self.main_layout.setSpacing(0)

        else:

            self.main_layout.setContentsMargins(14, 12, 14, 12)
            self.main_layout.setSpacing(12)

        self.update_navigation_style()

    # =================================
    # SCREEN POSITION
    # =================================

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

        return QRect(x, screen.y(), width, height)

    def compact_geometry(self):

        screen = self.screen_geometry()

        width = self.values.get("compact_width", 340)
        height = self.values.get("compact_height", 68)

        x = screen.x() + (screen.width() - width) // 2

        return QRect(x, screen.y(), width, height)

    def expanded_geometry(self):

        screen = self.screen_geometry()

        # No artificial 520 px minimum.
        width = self.values["expanded_width"]
        height = self.values["expanded_height"]

        x = screen.x() + (screen.width() - width) // 2

        return QRect(x, screen.y(), width, height)

    def update_geometry(self):

        if self.stage == 2:
            self.setGeometry(self.expanded_geometry())

        elif self.stage == 1:
            self.setGeometry(self.compact_geometry())

        else:
            self.setGeometry(self.collapsed_geometry())

        self.update()

    # =================================
    # SETTINGS
    # =================================

    def apply_settings(self, values):

        was_keep_expanded = bool(
            self.values.get("keep_expanded", False)
        )

        self.values.update(values)

        if self.values.get("keep_expanded", False):

            self.trigger_timer.stop()
            self.collapse_timer.stop()
            self.notification_timer.stop()

            self.stage = 2
            self.update_stage_visibility()

            self.animate_to(
                self.expanded_geometry(),
                self.values["expand_speed"]
            )

            return

        if was_keep_expanded:

            self.stage = 0
            self.update_stage_visibility()

        self.animation.stop()
        self.update_geometry()

        if (
            was_keep_expanded
            and self.values.get("automatic_collapse", True)
            and not self.underMouse()
        ):

            self.collapse_timer.start(
                self.values["collapse_delay"]
            )

    # =================================
    # MOUSE INTERACTION
    # =================================

    def enterEvent(self, event):

        self.collapse_timer.stop()

        if (
            self.stage == 0
            and self.values.get("hover_to_expand", True)
            and event.position().y() <= 3
        ):

            self.trigger_timer.start(
                self.values["trigger_delay"]
            )

        super().enterEvent(event)

    def leaveEvent(self, event):

        self.trigger_timer.stop()

        if self.stage == 1:
            return

        if (
            self.stage == 2
            and self.values.get("automatic_collapse", True)
            and not self.values.get("keep_expanded", False)
        ):

            self.collapse_timer.start(
                self.values["collapse_delay"]
            )

        super().leaveEvent(event)

    # =================================
    # EXPANSION
    # =================================

    def expand(self):

        if self.stage == 2:
            return

        self.notification_timer.stop()
        self.collapse_timer.stop()

        self.stage = 2
        self.update_stage_visibility()

        self.animate_to(
            self.expanded_geometry(),
            self.values["expand_speed"]
        )

    # =================================
    # COLLAPSE
    # =================================

    def collapse(self):

        if self.stage != 2:
            return

        if self.values.get("keep_expanded", False):
            return

        if not self.values.get("automatic_collapse", True):
            return

        self.stage = 0
        self.update_stage_visibility()

        self.animate_to(
            self.collapsed_geometry(),
            self.values["collapse_speed"]
        )

    # =================================
    # ANIMATION
    # =================================

    def animate_to(self, target, duration):

        self.animation.stop()

        self.animation.setDuration(duration)
        self.animation.setStartValue(self.geometry())
        self.animation.setEndValue(target)

        self.animation.start()

    # =================================
    # LIQUID GLASS DESIGN
    # =================================

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        w = self.width()
        h = self.height()

        if w <= 0 or h <= 0:
            painter.end()
            return

        r = min(
            self.values["corner_radius"],
            h // 2,
            w // 2
        )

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

        base = QLinearGradient(0, 0, 0, h)

        base.setColorAt(0.0, QColor(16, 19, 29, 248))
        base.setColorAt(0.5, QColor(12, 16, 26, 246))
        base.setColorAt(1.0, QColor(8, 12, 21, 250))

        painter.fillRect(self.rect(), base)

        bottom = QLinearGradient(0, h * 0.55, 0, h)

        bottom.setColorAt(0.0, QColor(255, 255, 255, 0))
        bottom.setColorAt(1.0, QColor(255, 255, 255, 13))

        painter.fillRect(self.rect(), bottom)

        painter.restore()

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(255, 255, 255, 65), 1))
        painter.drawPath(path)

        painter.end()
