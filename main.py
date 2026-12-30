
import sys
import os
import ctypes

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
    QDir,
    QTimer
)

from config import Config
from notch import NotchWindow
from settings import SettingsWindow


class SYSTEM_POWER_STATUS(ctypes.Structure):

    _fields_ = [
        ("ACLineStatus", ctypes.c_ubyte),
        ("BatteryFlag", ctypes.c_ubyte),
        ("BatteryLifePercent", ctypes.c_ubyte),
        ("SystemStatusFlag", ctypes.c_ubyte),
        ("BatteryLifeTime", ctypes.c_ulong),
        ("BatteryFullLifeTime", ctypes.c_ulong)
    ]


class VNotchApp:

    def __init__(self):

        self.app = QApplication(sys.argv)
        self.app.setApplicationName("V-Notch")
        self.app.setQuitOnLastWindowClosed(False)

        # SINGLE INSTANCE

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

        # NOTCH

        self.notch = NotchWindow(self.config)

        # SETTINGS

        self.settings = SettingsWindow()

        self.settings.settings_changed.connect(
            self.apply_settings
        )

        # TRAY

        self.create_tray()

        # POWER MONITOR

        self.last_ac_status = self.get_ac_status()

        self.power_timer = QTimer(self.app)
        self.power_timer.timeout.connect(
            self.check_power_status
        )
        self.power_timer.start(500)

        # AUDIO MONITOR

        self.audio_endpoint = None
        self.com_initialized = False

        self.last_volume = None
        self.last_muted = None

        self.volume_timer = QTimer(self.app)
        self.volume_timer.timeout.connect(
            self.check_volume_status
        )

        self.initialize_audio()

        self.notch.show()

    # ---------------------------------
    # POWER STATUS
    # ---------------------------------

    def get_power_status(self):

        try:

            status = SYSTEM_POWER_STATUS()

            result = ctypes.windll.kernel32.GetSystemPowerStatus(
                ctypes.byref(status)
            )

            if not result:
                return None

            return status

        except (AttributeError, OSError):
            return None

    def get_ac_status(self):

        status = self.get_power_status()

        if status is None:
            return None

        if status.ACLineStatus in (0, 1):
            return status.ACLineStatus

        return None

    def check_power_status(self):

        status = self.get_power_status()

        if status is None:
            return

        current_ac_status = status.ACLineStatus

        if current_ac_status not in (0, 1):
            return

        if self.last_ac_status is None:
            self.last_ac_status = current_ac_status
            return

        if current_ac_status == self.last_ac_status:
            return

        self.last_ac_status = current_ac_status

        if current_ac_status == 1:

            if status.BatteryFlag & 8:

                self.notch.show_notification(
                    "Power connected",
                    "Your device is charging.",
                    icon="⚡︎"
                )

            else:

                self.notch.show_notification(
                    "Power connected",
                    "Your device is plugged in.",
                    icon="⚡︎"
                )

        else:

            self.notch.show_notification(
                "Power disconnected",
                "Your device is running on battery.",
                icon="🔋"
            )

    # ---------------------------------
    # AUDIO INITIALIZATION
    # ---------------------------------

    def initialize_audio(self):

        try:

            import comtypes
            from pycaw.pycaw import AudioUtilities

            comtypes.CoInitialize()
            self.com_initialized = True

            speakers = AudioUtilities.GetSpeakers()
            self.audio_endpoint = speakers.EndpointVolume

            self.last_volume = (
                self.audio_endpoint.GetMasterVolumeLevelScalar()
            )

            self.last_muted = bool(
                self.audio_endpoint.GetMute()
            )

            self.notch.set_muted(self.last_muted)

            self.volume_timer.start(150)

            print("V-Notch volume slider monitoring started.")

        except Exception as error:

            self.audio_endpoint = None

            print("Audio monitoring unavailable:", error)

    # ---------------------------------
    # VOLUME MONITOR
    # ---------------------------------

    def check_volume_status(self):

        if self.audio_endpoint is None:
            return

        try:

            current_volume = (
                self.audio_endpoint.GetMasterVolumeLevelScalar()
            )

            current_muted = bool(
                self.audio_endpoint.GetMute()
            )

            volume_changed = (
                self.last_volume is not None
                and abs(current_volume - self.last_volume) > 0.005
            )

            mute_changed = (
                self.last_muted is not None
                and current_muted != self.last_muted
            )

            if volume_changed or mute_changed:

                display_volume = (
                    0.0 if current_muted else current_volume
                )

                self.notch.show_volume_control(
                    display_volume,
                    self.set_master_volume
                )

                self.notch.set_muted(current_muted)

            self.last_volume = current_volume
            self.last_muted = current_muted

        except Exception as error:

            print("Volume monitoring error:", error)

    # ---------------------------------
    # SET WINDOWS MASTER VOLUME
    # ---------------------------------

    def set_master_volume(self, value):

        if self.audio_endpoint is None:
            return

        try:

            value = max(0.0, min(1.0, float(value)))

            self.audio_endpoint.SetMute(0, None)

            self.audio_endpoint.SetMasterVolumeLevelScalar(
                value,
                None
            )

            self.last_volume = value
            self.last_muted = False
            self.notch.set_muted(False)

        except Exception as error:

            print("Unable to change volume:", error)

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
    # SETTINGS
    # ---------------------------------

    def open_settings(self):

        self.settings.load_values()

        self.settings.show()
        self.settings.raise_()
        self.settings.activateWindow()

    def apply_settings(self, values):

        self.notch.apply_settings(values)

    # ---------------------------------
    # EXIT
    # ---------------------------------

    def exit_application(self):

        self.power_timer.stop()
        self.volume_timer.stop()

        self.tray.hide()

        self.notch.close()
        self.settings.close()

        if self.com_initialized:

            import comtypes
            comtypes.CoUninitialize()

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
