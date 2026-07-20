# Project 4: Third-Party API Integration — The Backend Middleman

A Flask backend that securely proxies a third-party weather API
(OpenWeatherMap) so your own frontend/users never see or touch the
external API key.

## What this satisfies

| Requirement (from the brief)              | How it's met                                                            |
|---------------------------------------------|---------------------------------------------------------------------------|
| Securely store an external API key           | `WEATHER_API_KEY` loaded from `.env` via `python-dotenv`; never hardcoded, never sent to the client, `.env` is git-ignored |
| Fetch external data asynchronously            | `async def get_weather()` route + `httpx.AsyncClient` (non-blocking I/O)  |
| Reformat and serve data to your own users     | `WeatherService._reformat()` strips the verbose OpenWeatherMap payload down to a clean, stable JSON shape |
| Error handling                                | Distinct handling for missing/invalid API key, unknown city, upstream timeouts, upstream 5xx, and unexpected errors — each mapped to the right HTTP status code |

## Project structure

```
project4/
├── app.py                     # Flask app & routes (the "middleman")
├── config.py                  # Loads secrets/config from environment
├── services/
│   └── weather_service.py     # All third-party API logic + reformatting
├── tests/
│   └── test_weather.py        # Unit tests (mocked upstream, no real key needed)
├── requirements.txt
├── .env.example                # Template — copy to .env and fill in your key
└── .gitignore
```

## Setup

1. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Get a free API key from [OpenWeatherMap](https://openweathermap.org/api)
   and create your `.env` file:
   ```bash
   cp .env.example .env
   # then edit .env and paste your real key into WEATHER_API_KEY
   ```

## Run

```bash
flask --app app run --debug
```

The server starts at `http://127.0.0.1:5000`.

## Try it

```bash
curl "http://127.0.0.1:5000/api/weather?city=London"
curl "http://127.0.0.1:5000/api/weather?city=Tokyo&units=imperial"
curl "http://127.0.0.1:5000/health"
```

Example response:
```json
{
  "city": "London",
  "country": "GB",
  "condition": "Clouds",
  "description": "overcast clouds",
  "temperature": { "current": 18.2, "feels_like": 17.9, "min": 16.0, "max": 19.0, "unit": "C" },
  "humidity_percent": 72,
  "wind": { "speed": 3.6, "unit": "m/s" }
}
```

## Run the tests

No real API key or network access needed — upstream calls are mocked.

```bash
pytest -v
```

## Notes on the architecture

The client (browser/app) never calls OpenWeatherMap directly. It only
ever calls **your** `/api/weather` endpoint. Your Flask server holds the
secret key and is the only thing that talks to the third party. This
avoids the three failure modes called out in the brief:
- the key can't be extracted from client-side JS, because it's never sent there
- the client only receives the small, reformatted payload — not the full upstream response
- upstream failures are caught and translated into clean error responses instead of crashing the client
