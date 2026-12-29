import os

import sys

import winreg

from PySide6.QtWidgets import (

    QWidget,

    QLabel,

    QPushButton,

    QVBoxLayout,

    QHBoxLayout,

    QStackedWidget,

    QSpinBox,

    QCheckBox,

    QFrame,

    QFormLayout,

    QMessageBox

)

from PySide6.QtCore import Qt, Signal

from PySide6.QtGui import (

    QColor,

    QPainter,

    QPainterPath,

    QPen,

    QLinearGradient

)

from config import Config

# =========================================

# EXPANDED NOTCH LIVE PREVIEW

# =========================================

class NotchPreview(QWidget):

    def __init__(self):

        super().__init__()

        self.setMinimumHeight(175)

        self.values = Config().get_all()

    def update_values(self, values):

        self.values.update(values)

        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(

            QPainter.RenderHint.Antialiasing

        )

        # PREVIEW BACKGROUND

        painter.fillRect(

            self.rect(),

            QColor(19, 22, 30)

        )

        # EXPANDED DIMENSIONS

        original_width = self.values["expanded_width"]

        original_height = self.values["expanded_height"]

        # SCALE TO FIT PREVIEW

        available_width = self.width() - 50

        available_height = self.height() - 35

        scale = min(

            available_width / original_width,

            available_height / original_height,

            1.0

        )

        width = int(original_width * scale)

        height = int(original_height * scale)

        x = (self.width() - width) // 2

        y = 12

        radius = int(

            self.values["corner_radius"] * scale

        )

        radius = min(

            radius,

            height // 2,

            width // 2

        )

        # NOTCH SHAPE

        path = QPainterPath()

        path.moveTo(x, y)

        path.lineTo(x + width, y)

        path.lineTo(

            x + width,

            y + height - radius

        )

        path.quadTo(

            x + width,

            y + height,

            x + width - radius,

            y + height

        )

        path.lineTo(

            x + radius,

            y + height

        )

        path.quadTo(

            x,

            y + height,

            x,

            y + height - radius

        )

        path.closeSubpath()

        painter.save()

        painter.setClipPath(path)

        # GLASS BASE

        base = QLinearGradient(

            x,

            y,

            x,

            y + height

        )

        base.setColorAt(

            0.0,

            QColor(40, 45, 60, 185)

        )

        base.setColorAt(

            0.5,

            QColor(25, 35, 50, 165)

        )

        base.setColorAt(

            1.0,

            QColor(15, 20, 30, 195)

        )

        painter.fillRect(

            x,

            y,

            width,

            height,

            base

        )

        # BOTTOM REFLECTION

        bottom = QLinearGradient(

            x,

            y + height * 0.6,

            x,

            y + height

        )

        bottom.setColorAt(

            0.0,

            QColor(255, 255, 255, 0)

        )

        bottom.setColorAt(

            1.0,

            QColor(255, 255, 255, 20)

        )

        painter.fillRect(

            x,

            y,

            width,

            height,

            bottom

        )

        painter.restore()

        # GLASS BORDER

        painter.setBrush(

            Qt.BrushStyle.NoBrush

        )

        painter.setPen(

            QPen(

                QColor(255, 255, 255, 85),

                1

            )

        )

        painter.drawPath(path)

        painter.end()

# =========================================

# SETTINGS WINDOW

# =========================================

class SettingsWindow(QWidget):

    settings_changed = Signal(dict)

    def __init__(self):

        super().__init__()

        self.config = Config()

        self.values = self.config.get_all()

        self.controls = {}
        self.interaction_controls = {}

        self.setWindowTitle("V-Notch Settings")

        self.resize(850, 570)

        self.setMinimumSize(750, 500)

        self.setStyleSheet("""

            QWidget {

                background-color: #171a23;

                color: #eeeeee;

                font-family: Segoe UI;

                font-size: 13px;

            }

            QLabel#title {

                font-size: 23px;

                font-weight: bold;

                color: white;

            }

            QLabel#subtitle {

                color: #969baa;

                font-size: 12px;

            }

            QFrame#sidebar {

                background-color: #11141c;

                border-radius: 12px;

            }

            QPushButton#nav {

                background-color: transparent;

                color: #aeb4c2;

                text-align: left;

                padding: 13px;

                border-radius: 8px;

                border: none;

            }

            QPushButton#nav:hover {

                background-color: #252a38;

                color: white;

            }

            QPushButton#nav[selected="true"] {

                background-color: #30394d;

                color: white;

            }

            QPushButton#action {

                background-color: #303d59;

                color: white;

                padding: 10px 18px;

                border-radius: 8px;

                border: none;

            }

            QPushButton#action:hover {

                background-color: #415477;

            }

            QPushButton#secondary {

                background-color: #252a35;

                color: #d5d8df;

                padding: 10px 18px;

                border-radius: 8px;

                border: none;

            }

            QPushButton#secondary:hover {

                background-color: #343b4c;

            }

            QSpinBox {

                background-color: #242936;

                border: 1px solid #3a4050;

                border-radius: 6px;

                padding: 7px;

                min-width: 90px;

            }

            QSpinBox:focus {

                border: 1px solid #7895d4;

            }

            QFrame#card {

                background-color: #202530;

                border-radius: 12px;

            }

        """)

        self.create_interface()

        self.load_values()

    # =====================================

    # MAIN INTERFACE

    # =====================================

    def create_interface(self):

        main_layout = QHBoxLayout(self)

        main_layout.setContentsMargins(18, 18, 18, 18)

        main_layout.setSpacing(18)

        # SIDEBAR

        sidebar = QFrame()

        sidebar.setObjectName("sidebar")

        sidebar.setFixedWidth(190)

        sidebar_layout = QVBoxLayout(sidebar)

        sidebar_layout.setContentsMargins(

            12, 20, 12, 15

        )

        heading = QLabel("V-NOTCH")

        heading.setStyleSheet("""

            font-size: 21px;

            font-weight: bold;

            color: white;

            padding: 8px;

        """)

        sidebar_layout.addWidget(heading)

        sidebar_layout.addSpacing(15)

        self.stack = QStackedWidget()

        self.navigation = []

        pages = [

            ("General", self.create_general_page()),

            ("Appearance", self.create_appearance_page()),

            ("Dimensions", self.create_dimensions_page()),

            ("Animation", self.create_animation_page())

        ]

        for index, (name, page) in enumerate(pages):

            button = QPushButton(name)

            button.setObjectName("nav")

            button.setProperty(

                "selected",

                index == 0

            )

            button.clicked.connect(

                lambda checked=False, i=index: self.change_page(i)

            )

            sidebar_layout.addWidget(button)

            self.navigation.append(button)

            self.stack.addWidget(page)

        sidebar_layout.addStretch()

        version = QLabel("V-Notch 1.0")

        version.setStyleSheet(

            "color: #777f90; padding: 8px;"

        )

        sidebar_layout.addWidget(version)

        # CONTENT

        content_layout = QVBoxLayout()

        content_layout.setSpacing(15)

        main_layout.addWidget(sidebar)

        main_layout.addLayout(content_layout, 1)

        # HEADER

        header = QVBoxLayout()

        title = QLabel("Settings")

        title.setObjectName("title")

        subtitle = QLabel(

            "Customize your notch experience."

        )

        subtitle.setObjectName("subtitle")

        header.addWidget(title)

        header.addWidget(subtitle)

        content_layout.addLayout(header)

        content_layout.addWidget(

            self.stack,

            1

        )

        # BOTTOM BUTTONS

        bottom = QHBoxLayout()

        bottom.addStretch()

        reset_button = QPushButton("Reset to Defaults")

        reset_button.setObjectName("secondary")

        reset_button.clicked.connect(

            self.reset_settings

        )

        apply_button = QPushButton("Apply")

        apply_button.setObjectName("action")

        apply_button.clicked.connect(

            self.apply_settings

        )

        bottom.addWidget(reset_button)

        bottom.addWidget(apply_button)

        content_layout.addLayout(bottom)

    # =====================================

    # NAVIGATION

    # =====================================

    def change_page(self, index):

        self.stack.setCurrentIndex(index)

        for i, button in enumerate(self.navigation):

            button.setProperty(

                "selected",

                i == index

            )

            button.style().unpolish(button)

            button.style().polish(button)

    # =====================================

    # PAGE CREATION

    # =====================================

    def create_page(self, title, description):

        page = QWidget()

        layout = QVBoxLayout(page)

        layout.setContentsMargins(5, 5, 5, 5)

        layout.setSpacing(12)

        heading = QLabel(title)

        heading.setStyleSheet("""

            font-size: 19px;

            font-weight: bold;

        """)

        info = QLabel(description)

        info.setStyleSheet(

            "color: #929aaa;"

        )

        layout.addWidget(heading)

        layout.addWidget(info)

        return page, layout

    # =====================================

    # GENERAL PAGE

    # =====================================

    def create_general_page(self):

        page, layout = self.create_page(

            "General",

            "Basic application information and preferences."

        )

        card = self.create_card()

        card_layout = QVBoxLayout(card)

        card_layout.addWidget(

            QLabel("V-Notch")

        )

        card_layout.addWidget(

            QLabel(

                "A customizable desktop notch for Windows."

            )

        )

        layout.addWidget(card)

        startup_card = self.create_card()

        startup_layout = QVBoxLayout(startup_card)

        self.startup_checkbox = QCheckBox("Start V-Notch with Windows")

        self.startup_checkbox.setChecked(self.is_startup_enabled())

        self.startup_checkbox.toggled.connect(self.set_startup_enabled)

        startup_description = QLabel(

            "Automatically launch V-Notch when you sign in to Windows."

        )

        startup_description.setStyleSheet("color: #929aaa;")

        startup_description.setWordWrap(True)

        startup_layout.addWidget(self.startup_checkbox)

        startup_layout.addWidget(startup_description)

        layout.addWidget(startup_card)

        layout.addStretch()

        return page

    # =====================================

    # WINDOWS STARTUP

    # =====================================

    def startup_shortcut_path(self):

        startup_folder = os.path.join(

            os.environ.get("APPDATA", ""),

            "Microsoft",

            "Windows",

            "Start Menu",

            "Programs",

            "Startup"

        )

        return os.path.join(startup_folder, "V-Notch.lnk")

    def is_startup_enabled(self):

        shortcut_exists = os.path.exists(self.startup_shortcut_path())

        try:

            with winreg.OpenKey(

                winreg.HKEY_CURRENT_USER,

                r"Software\Microsoft\Windows\CurrentVersion\Run",

                0,

                winreg.KEY_READ

            ) as key:

                winreg.QueryValueEx(key, "V-Notch")

                return True

        except FileNotFoundError:

            return shortcut_exists

        except OSError:

            return shortcut_exists

    def set_startup_enabled(self, enabled):

        shortcut_path = self.startup_shortcut_path()

        try:

            if enabled:

                if getattr(sys, "frozen", False):

                    command = f'"{sys.executable}"'

                else:

                    python_exe = sys.executable

                    pythonw_exe = os.path.join(

                        os.path.dirname(python_exe),

                        "pythonw.exe"

                    )

                    if not os.path.exists(pythonw_exe):

                        raise FileNotFoundError(

                            "pythonw.exe was not found beside the current Python executable."

                        )

                    main_file = os.path.abspath(

                        os.path.join(os.path.dirname(__file__), "main.py")

                    )

                    command = f'"{pythonw_exe}" "{main_file}"'

                run_key = winreg.CreateKey(

                    winreg.HKEY_CURRENT_USER,

                    r"Software\Microsoft\Windows\CurrentVersion\Run"

                )

                with run_key:

                    winreg.SetValueEx(

                        run_key,

                        "V-Notch",

                        0,

                        winreg.REG_SZ,

                        command

                    )

                # Remove the older Startup-folder shortcut to avoid double launches.

                if os.path.exists(shortcut_path):

                    os.remove(shortcut_path)

            else:

                try:

                    with winreg.OpenKey(

                        winreg.HKEY_CURRENT_USER,

                        r"Software\Microsoft\Windows\CurrentVersion\Run",

                        0,

                        winreg.KEY_SET_VALUE

                    ) as key:

                        winreg.DeleteValue(key, "V-Notch")

                except FileNotFoundError:

                    pass

                except OSError:

                    pass

                if os.path.exists(shortcut_path):

                    os.remove(shortcut_path)

        except Exception as error:

            self.startup_checkbox.blockSignals(True)

            self.startup_checkbox.setChecked(not enabled)

            self.startup_checkbox.blockSignals(False)

            QMessageBox.warning(

                self,

                "Startup setting",

                f"Could not update the Windows startup setting:\n{error}"

            )

    # =====================================

    # INTERACTION PAGE

    # =====================================

    def create_interaction_page(self):

        page, layout = self.create_page(
            "Interaction",
            "Control how the notch responds to your cursor."
        )

        card = self.create_card()
        card_layout = QVBoxLayout(card)

        options = [
            (
                "hover_to_expand",
                "Hover to Expand",
                "Move the pointer to the notch's upper edge to expand it."
            ),
            (
                "automatic_collapse",
                "Automatic Collapse",
                "Collapse the notch after the pointer leaves it."
            ),
            (
                "keep_expanded",
                "Keep Expanded",
                "Start expanded and prevent automatic collapse. Turn this off to return to normal hover behavior."
            ),
        ]

        for key, title, description in options:
            checkbox = QCheckBox(title)
            checkbox.setChecked(bool(self.config.get(key)))

            detail = QLabel(description)
            detail.setStyleSheet("color: #929aaa;")
            detail.setWordWrap(True)

            card_layout.addWidget(checkbox)
            card_layout.addWidget(detail)
            card_layout.addSpacing(8)

            self.interaction_controls[key] = checkbox

        layout.addWidget(card)
        layout.addStretch()

        return page

    # =====================================

    # APPEARANCE PAGE

    # =====================================

    def create_appearance_page(self):

        page, layout = self.create_page(

            "Appearance",

            "Customize the notch's visual appearance."

        )

        card = self.create_card()

        form = QFormLayout(card)

        self.add_control(

            form,

            "corner_radius",

            "Corner radius",

            1,

            100

        )

        layout.addWidget(card)

        preview_title = QLabel("Expanded Notch Preview")

        preview_title.setStyleSheet("""

            font-weight: bold;

            font-size: 15px;

        """)

        layout.addWidget(preview_title)

        self.preview = NotchPreview()

        layout.addWidget(self.preview)

        layout.addStretch()

        return page

    # =====================================

    # DIMENSIONS PAGE

    # =====================================

    def create_dimensions_page(self):

        page, layout = self.create_page(

            "Dimensions",

            "Control the notch's collapsed and expanded sizes."

        )

        card = self.create_card()

        form = QFormLayout(card)

        self.add_control(

            form,

            "collapsed_width",

            "Collapsed width",

            40,

            250

        )

        self.add_control(

            form,

            "collapsed_height",

            "Collapsed height",

            2,

            60

        )

        self.add_control(

            form,

            "expanded_width",

            "Expanded width",

            200,

            700

        )

        self.add_control(

            form,

            "expanded_height",

            "Expanded height",

            100,

            500

        )

        layout.addWidget(card)

        layout.addStretch()

        return page

    # =====================================

    # ANIMATION PAGE

    # =====================================

    def create_animation_page(self):

        page, layout = self.create_page(

            "Animation",

            "Control how the notch expands and collapses."

        )

        card = self.create_card()

        form = QFormLayout(card)

        self.add_control(

            form,

            "expand_speed",

            "Expansion speed (ms)",

            50,

            2000

        )

        self.add_control(

            form,

            "collapse_speed",

            "Collapse speed (ms)",

            50,

            2000

        )

        self.add_control(

            form,

            "trigger_delay",

            "Trigger delay (ms)",

            0,

            3000

        )

        self.add_control(

            form,

            "collapse_delay",

            "Collapse delay (ms)",

            0,

            5000

        )

        layout.addWidget(card)

        layout.addStretch()

        return page

    # =====================================

    # CARD

    # =====================================

    def create_card(self):

        card = QFrame()

        card.setObjectName("card")

        card.setContentsMargins(

            12, 12, 12, 12

        )

        return card

    # =====================================

    # CONTROLS

    # =====================================

    def add_control(

        self,

        form,

        key,

        label,

        minimum,

        maximum

    ):

        spin = QSpinBox()

        spin.setRange(minimum, maximum)

        if (

            "width" in key

            or "height" in key

            or "radius" in key

        ):

            spin.setSuffix(" px")

        else:

            spin.setSuffix(" ms")

        spin.valueChanged.connect(

            self.preview_changed

        )

        self.controls[key] = spin

        form.addRow(label, spin)

    # =====================================

    # LOAD SETTINGS

    # =====================================

    def load_values(self):

        self.values = self.config.get_all()

        for key, control in self.controls.items():

            control.setValue(

                self.values[key]

            )

        for key, checkbox in self.interaction_controls.items():
            checkbox.setChecked(bool(self.values[key]))

        if hasattr(self, "preview"):

            self.preview.update_values(

                self.current_values()

            )

    # =====================================

    # CURRENT VALUES

    # =====================================

    def current_values(self):

        values = {
            key: control.value()
            for key, control in self.controls.items()
        }

        values.update({
            key: checkbox.isChecked()
            for key, checkbox in self.interaction_controls.items()
        })

        return values

    # =====================================

    # LIVE PREVIEW

    # =====================================

    def preview_changed(self):

        if hasattr(self, "preview"):

            self.preview.update_values(

                self.current_values()

            )

    # =====================================

    # APPLY SETTINGS

    # =====================================

    def apply_settings(self):

        values = self.current_values()

        self.config.save(values)

        self.values.update(values)

        self.settings_changed.emit(values)

        # No success notification

    # =====================================

    # RESET SETTINGS

    # =====================================

    def reset_settings(self):

        answer = QMessageBox.question(

            self,

            "Reset Settings",

            "Restore all settings to their defaults?"

        )

        if answer != QMessageBox.StandardButton.Yes:

            return

        self.config.reset()

        self.load_values()

        self.settings_changed.emit(

            self.config.get_all()

        )