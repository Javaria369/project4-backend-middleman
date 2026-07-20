"""
Tests use httpx.MockTransport (injected directly into WeatherService) so
no real network call or real API key is ever required to run the suite.
"""

import httpx
import pytest

from services.weather_service import (
    WeatherService,
    InvalidCityError,
    UpstreamAPIError,
    MissingAPIKeyError,
)


def make_service(handler, api_key="fake-key"):
    transport = httpx.MockTransport(handler)
    return WeatherService(
        api_key=api_key,
        base_url="https://api.openweathermap.org/data/2.5/weather",
        timeout_seconds=5,
        transport=transport,
    )


@pytest.mark.asyncio
async def test_successful_fetch_is_reformatted():
    def handler(request):
        return httpx.Response(
            200,
            json={
                "name": "London",
                "sys": {"country": "GB"},
                "weather": [{"main": "Clouds", "description": "overcast clouds"}],
                "main": {"temp": 18.2, "feels_like": 17.9, "temp_min": 16.0, "temp_max": 19.0, "humidity": 72},
                "wind": {"speed": 3.6},
            },
        )

    service = make_service(handler)
    result = await service.get_current_weather("London")

    assert result["city"] == "London"
    assert result["country"] == "GB"
    assert result["temperature"]["current"] == 18.2
    assert result["temperature"]["unit"] == "C"
    assert result["condition"] == "Clouds"


@pytest.mark.asyncio
async def test_unknown_city_raises_invalid_city_error():
    def handler(request):
        return httpx.Response(404, json={"message": "city not found"})

    service = make_service(handler)
    with pytest.raises(InvalidCityError):
        await service.get_current_weather("NotARealCity")


@pytest.mark.asyncio
async def test_upstream_server_error_raises_upstream_api_error():
    def handler(request):
        return httpx.Response(503, text="Service Unavailable")

    service = make_service(handler)
    with pytest.raises(UpstreamAPIError):
        await service.get_current_weather("London")


@pytest.mark.asyncio
async def test_bad_api_key_raises_missing_api_key_error():
    def handler(request):
        return httpx.Response(401, json={"message": "Invalid API key"})

    service = make_service(handler)
    with pytest.raises(MissingAPIKeyError):
        await service.get_current_weather("London")


@pytest.mark.asyncio
async def test_no_api_key_configured_raises_before_any_request():
    service = WeatherService(api_key="", base_url="https://example.com", timeout_seconds=5)
    with pytest.raises(MissingAPIKeyError):
        await service.get_current_weather("London")
