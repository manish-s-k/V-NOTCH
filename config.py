from PySide6.QtCore import QSettings


DEFAULTS = {
    "collapsed_width": 100,
    "collapsed_height": 8,

    "expanded_width": 340,
    "expanded_height": 190,

    "corner_radius": 18,

    "expand_speed": 350,
    "collapse_speed": 350,

    "collapse_delay": 500,
    "trigger_delay": 0,

    # Interaction settings
    "hover_to_expand": True,
    "automatic_collapse": True,
    "keep_expanded": False,
}


class Config:

    def __init__(self):
        self.settings = QSettings("VRON", "VNotch")

    def get(self, key):
        value = self.settings.value(key)
        default = DEFAULTS[key]

        if value is None:
            # Compatibility with older versions
            if key == "collapsed_width":
                value = self.settings.value("notch_width")
            elif key == "collapsed_height":
                value = self.settings.value("notch_height")

        if value is None:
            return default

        if isinstance(default, bool):
            if isinstance(value, bool):
                return value
            return str(value).strip().lower() in ("1", "true", "yes", "on")

        try:
            return int(value)
        except (ValueError, TypeError):
            return default

    def get_all(self):
        return {
            key: self.get(key)
            for key in DEFAULTS
        }

    def save(self, values):
        for key, value in values.items():
            if key not in DEFAULTS:
                continue

            if isinstance(DEFAULTS[key], bool):
                self.settings.setValue(key, bool(value))
            else:
                self.settings.setValue(key, int(value))

        self.settings.sync()

    def reset(self):
        self.settings.clear()
        self.settings.sync()

    def defaults(self):
        return DEFAULTS.copy()
