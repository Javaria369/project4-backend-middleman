"""
WeatherService: encapsulates all communication with the third-party
(OpenWeatherMap) API.

Responsibilities:
- Hold the API key server-side and attach it to outgoing requests only.
- Fetch data asynchronously (non-blocking) using httpx.AsyncClient.
- Translate upstream errors into small, well-defined exceptions the
  route handler can respond to with the right HTTP status code.
- Reformat the verbose upstream payload into a compact shape our own
  users actually need.
"""

import httpx


class WeatherServiceError(Exception):
    """Base class for all weather-service errors."""


class MissingAPIKeyError(WeatherServiceError):
    """Raised when no API key is configured on the server."""


class InvalidCityError(WeatherServiceError):
    """Raised when the requested city cannot be found upstream."""


class UpstreamAPIError(WeatherServiceError):
    """Raised for any other upstream failure (timeout, 5xx, network error)."""


class WeatherService:
    def __init__(self, api_key: str, base_url: str, timeout_seconds: float = 5.0, transport=None):
        self._api_key = api_key
        self._base_url = base_url
        self._timeout_seconds = timeout_seconds
        # Optional custom transport — used by the test suite to mock the
        # upstream API without any real network access or API key.
        self._transport = transport

    async def get_current_weather(self, city: str, units: str = "metric") -> dict:
        if not self._api_key:
            raise MissingAPIKeyError(
                "WEATHER_API_KEY is not configured on the server."
            )

        params = {
            "q": city,
            "appid": self._api_key,  # attached server-side only, never sent to our clients
            "units": units,
        }

        try:
            async with httpx.AsyncClient(
                timeout=self._timeout_seconds, transport=self._transport
            ) as client:
                response = await client.get(self._base_url, params=params)
        except httpx.TimeoutException as exc:
            raise UpstreamAPIError(f"Upstream request timed out: {exc}") from exc
        except httpx.RequestError as exc:
            raise UpstreamAPIError(f"Network error contacting upstream API: {exc}") from exc

        if response.status_code == 404:
            raise InvalidCityError(f"City '{city}' was not found.")

        if response.status_code == 401:
            # Upstream rejected our key — a server misconfiguration, not the caller's fault.
            raise MissingAPIKeyError("Upstream API rejected the configured API key.")

        if response.status_code >= 400:
            raise UpstreamAPIError(
                f"Upstream API returned status {response.status_code}: {response.text[:200]}"
            )

        raw = response.json()
        return self._reformat(raw, units)

    @staticmethod
    def _reformat(raw: dict, units: str) -> dict:
        """
        Reduce OpenWeatherMap's verbose payload to the fields our users
        actually care about, in a stable, predictable shape.
        """
        temp_unit = "C" if units == "metric" else "F"
        speed_unit = "m/s" if units == "metric" else "mph"

        weather_list = raw.get("weather") or [{}]
        main = raw.get("main", {})
        wind = raw.get("wind", {})
        sys_ = raw.get("sys", {})

        return {
            "city": raw.get("name"),
            "country": sys_.get("country"),
            "condition": weather_list[0].get("main"),
            "description": weather_list[0].get("description"),
            "temperature": {
                "current": main.get("temp"),
                "feels_like": main.get("feels_like"),
                "min": main.get("temp_min"),
                "max": main.get("temp_max"),
                "unit": temp_unit,
            },
            "humidity_percent": main.get("humidity"),
            "wind": {
                "speed": wind.get("speed"),
                "unit": speed_unit,
            },
        }
