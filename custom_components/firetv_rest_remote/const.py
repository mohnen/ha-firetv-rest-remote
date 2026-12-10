"""Constants for the Fire TV REST Remote integration."""

DOMAIN = "firetv_rest_remote"

CONF_PIN = "pin"
CONF_FRIENDLY_NAME = "friendly_name"

DEFAULT_FRIENDLY_NAME = "Home Assistant"
FIRETV_PORT = 8080
DIAL_PORT = 8009
API_KEY = "0987654321"

KEY_ACTIONS = frozenset(
    {
        "dpad_up",
        "dpad_down",
        "dpad_left",
        "dpad_right",
        "select",
        "back",
        "home",
        "menu",
        "sleep",
        "power",
    }
)

MEDIA_ACTIONS = frozenset({"play", "scan"})
