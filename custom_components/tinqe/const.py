"""Constants for the Tinqe integration."""

from typing import Final

DOMAIN: Final = "tinqe"

# Retrofit base URL confirmed from the Android application.
API_BASE_URL: Final = "https://api.tinqe.nl/"

# Public mobile-app OAuth credentials extracted from the official Android app.
# These are shared application credentials, not the user's account password.
CLIENT_ID: Final = "e480bd950af07a62258495c6d2a266c4"
CLIENT_SECRET: Final = (
    "32e128382c33981131b7038509857e924f6e707b27e8b9744fca4d04560aeb75"
    "ee77e03bae6e58e4239467a28fb4a901d9f1f663d288e2a5748148d504660ea6"
)
USER_AGENT: Final = "nl.enviem.tinqe/1.0.13.34 (Home Assistant; ha-tinqe)"

PLATFORMS: Final = ["sensor"]
