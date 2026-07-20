"""
Configuration loaded from environment variables.

The API key is NEVER hardcoded and NEVER committed to source control.
It is loaded from a local .env file (see .env.example) which is
git-ignored, or from real environment variables in production/hosting.
"""

import os
from dotenv import load_dotenv

# Load variables from a .env file into the process environment, if present.
load_dotenv()


class Config:
    # Secret third-party API key — kept server-side only.
    WEATHER_API_KEY = os.environ.get("WEATHER_API_KEY", "")

    # Base URL of the upstream provider (OpenWeatherMap Current Weather API).
    WEATHER_API_BASE_URL = os.environ.get(
        "WEATHER_API_BASE_URL", "https://api.openweathermap.org/data/2.5/weather"
    )

    # Fail fast instead of hanging forever on a slow/unresponsive upstream.
    REQUEST_TIMEOUT_SECONDS = float(os.environ.get("REQUEST_TIMEOUT_SECONDS", "5"))
