"""
Project 4: Third-Party API Integration — "The Backend Middleman"
------------------------------------------------------------------
A secure backend service that stands between your users and a third-party
API (OpenWeatherMap). It NEVER exposes the external API key to the client,
fetches data asynchronously, handles upstream failures gracefully, and
reformats the raw response into a clean, minimal payload for your own
frontend/users.

Run:
    flask --app app run --debug

Endpoint:
    GET /api/weather?city=London
"""

import logging
from flask import Flask, jsonify, request

from config import Config
from services.weather_service import (
    WeatherService,
    UpstreamAPIError,
    InvalidCityError,
    MissingAPIKeyError,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("backend_middleman")


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    weather_service = WeatherService(
        api_key=app.config.get("WEATHER_API_KEY"),
        base_url=app.config.get("WEATHER_API_BASE_URL"),
        timeout_seconds=app.config.get("REQUEST_TIMEOUT_SECONDS"),
    )

    @app.get("/health")
    def health():
        """Simple liveness check — does not touch the third-party API."""
        return jsonify({"status": "ok"}), 200

    @app.get("/api/weather")
    async def get_weather():
        """
        Public-facing endpoint. The client only ever talks to *this* route.
        Query params:
            city (required): e.g. ?city=London
            units (optional): metric | imperial (default: metric)
        """
        city = request.args.get("city", "").strip()
        units = request.args.get("units", "metric").strip().lower()

        if not city:
            return jsonify({
                "error": "bad_request",
                "message": "Query parameter 'city' is required, e.g. /api/weather?city=London",
            }), 400

        if units not in ("metric", "imperial"):
            return jsonify({
                "error": "bad_request",
                "message": "Query parameter 'units' must be 'metric' or 'imperial'.",
            }), 400

        try:
            data = await weather_service.get_current_weather(city=city, units=units)
            return jsonify(data), 200

        except InvalidCityError as exc:
            logger.warning("Invalid city requested: %s", city)
            return jsonify({"error": "not_found", "message": str(exc)}), 404

        except MissingAPIKeyError as exc:
            # Server misconfiguration — never leak details to the client.
            logger.error("Server misconfigured: %s", exc)
            return jsonify({
                "error": "server_error",
                "message": "The service is temporarily unavailable. Please try again later.",
            }), 500

        except UpstreamAPIError as exc:
            logger.error("Upstream API failure for city=%s: %s", city, exc)
            return jsonify({
                "error": "upstream_error",
                "message": "Could not retrieve weather data right now. Please try again shortly.",
            }), 502

        except Exception:  # noqa: BLE001 — last line of defense
            logger.exception("Unexpected error handling /api/weather for city=%s", city)
            return jsonify({
                "error": "server_error",
                "message": "Something went wrong. Please try again later.",
            }), 500

    @app.errorhandler(404)
    def not_found(_):
        return jsonify({"error": "not_found", "message": "Route does not exist."}), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
