import sys
import os

from PySide6.QtWidgets import (
    QApplication,
    QSystemTrayIcon,
    QMenu
)

from PySide6.QtGui import (
    QIcon,
    QPixmap,
    QPainter,
    QColor
)

from PySide6.QtCore import (
    Qt,
    QLockFile,
    QDir
)

from config import Config
from notch import NotchWindow
from settings import SettingsWindow


class VNotchApp:

    def __init__(self):

        self.app = QApplication(sys.argv)
        self.app.setApplicationName("V-Notch")
        self.app.setQuitOnLastWindowClosed(False)

        # SINGLE INSTANCE PROTECTION
        lock_path = os.path.join(
            QDir.tempPath(),
            "VNotch.lock"
        )

        self.lock = QLockFile(lock_path)

        if not self.lock.tryLock(0):
            self.already_running = True
            return

        self.already_running = False

        self.config = Config()

        # CREATE NOTCH
        self.notch = NotchWindow(self.config)

        # CREATE SETTINGS
        self.settings = SettingsWindow()

        self.settings.settings_changed.connect(
            self.apply_settings
        )

        # CREATE SYSTEM TRAY
        self.create_tray()

        # START MINIMIZED
        # Notch visible, Settings window closed.
        self.notch.show()

    # ---------------------------------
    # TRAY ICON
    # ---------------------------------

    def create_tray(self):

        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)

        painter = QPainter(pixmap)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.setBrush(QColor(40, 45, 60))
        painter.setPen(QColor(255, 255, 255))

        painter.drawRoundedRect(
            8, 18, 48, 25, 10, 10
        )

        painter.end()

        icon = QIcon(pixmap)

        self.tray = QSystemTrayIcon(icon)
        self.tray.setToolTip("V-Notch")

        menu = QMenu()

        settings_action = menu.addAction("Settings")
        settings_action.triggered.connect(
            self.open_settings
        )

        menu.addSeparator()

        exit_action = menu.addAction("Exit")
        exit_action.triggered.connect(
            self.exit_application
        )

        self.tray.setContextMenu(menu)

        self.tray.activated.connect(
            self.tray_activated
        )

        self.tray.show()

    # ---------------------------------
    # TRAY CLICK
    # ---------------------------------

    def tray_activated(self, reason):

        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.open_settings()

    # ---------------------------------
    # OPEN SETTINGS
    # ---------------------------------

    def open_settings(self):

        self.settings.load_values()

        self.settings.show()
        self.settings.raise_()
        self.settings.activateWindow()

    # ---------------------------------
    # APPLY SETTINGS
    # ---------------------------------

    def apply_settings(self, values):

        self.notch.apply_settings(values)

    # ---------------------------------
    # EXIT
    # ---------------------------------

    def exit_application(self):

        self.tray.hide()

        self.notch.close()
        self.settings.close()

        self.app.quit()

    # ---------------------------------
    # START
    # ---------------------------------

    def run(self):

        return self.app.exec()


if __name__ == "__main__":

    application = VNotchApp()

    if application.already_running:
        sys.exit(0)

    sys.exit(application.run())