"""Fetch an hourly CHMI Aladin forecast for Ondřejov.

The site coordinates come from the Astronomical Institute of the Czech
Academy of Sciences:
https://www.asu.cas.cz/alma/directions-to-ondrejov

The script requests hourly cloud cover for three forecast days, saves the
request details and API response under data/raw/, and prints the two hourly
cloud values for a 20:00–22:00 Europe/Prague candidate window.

The snippet requests an hourly cloud-cover forecast for Ondřejov, then saves a JSON file that records when the request was made, which site and model were requested, the request URL, and the API response. It then finds the forecast hours corresponding to 20:00 and 21:00 in Prague—the two hourly values representing the 20:00–22:00 candidate window—and prints their cloud-cover percentages.

The site coordinates, 49.90914° N, 14.78134° E, come from the Astronomical Institute of the Czech Academy of Sciences’ directions page. It lists those coordinates for its Ondřejov headquarters.
Request parameters
Parameter	What it asks for
latitude, longitude	The site’s WGS84 coordinates in decimal degrees.
hourly: "cloud_cover"	Hourly total cloud cover, expressed as a percentage.
models: "chmi_aladin_seamless"	The CHMI Aladin Seamless model. Open-Meteo documents that it uses the Czech 1 km domain where available, with a Central Europe fallback.
timezone: "UTC"	Forecast timestamps in UTC. The script converts them to Europe/Prague when selecting and printing the evening hours.
forecast_days: 3	A three-day forecast horizon, matching the documented CHMI forecast length.


The request goes to Open-Meteo’s /v1/forecast endpoint. The API returns JSON with forecast metadata and hourly data. In the hourly section, time and cloud_cover are parallel arrays: the cloud value at an index belongs to the timestamp at the same index. The response also includes hourly_units so the value’s unit is explicit.

"""

import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests


def main():
    site = {
        "name": "Ondřejov Observatory",
        "latitude": 49.90914,
        "longitude": 14.78134,
        "coordinate_source": (
            "https://www.asu.cas.cz/alma/directions-to-ondrejov"
        ),
    }

    params = {
        "latitude": site["latitude"],
        "longitude": site["longitude"],
        "hourly": "cloud_cover",
        "models": "chmi_aladin_seamless",
        "timezone": "UTC",
        "forecast_days": 3,
    }

    response = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params=params,
        timeout=30,
    )
    response.raise_for_status()
    forecast = response.json()

    retrieved = datetime.now(timezone.utc)
    record = {
        "retrieved_at_utc": retrieved.isoformat(),
        "site": site,
        "model_requested": params["models"],
        "request_url": response.url,
        "response": forecast,
    }

    project_root = Path(__file__).resolve().parents[1]
    output_dir = project_root / "data" / "raw"
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / f"ondrejov_{retrieved:%Y%m%dT%H%M%SZ}.json"
    output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")

    prague = ZoneInfo("Europe/Prague")
    now_local = datetime.now(prague)
    observing_date = now_local.date()
    if now_local.hour >= 20:
        observing_date += timedelta(days=1)

    print(f"Saved forecast: {output}")
    print(f"Retrieved UTC: {retrieved.isoformat()}")
    print(
        f"Site: {site['name']} "
        f"({site['latitude']}, {site['longitude']})"
    )
    print(f"Requested model: {params['models']}")
    print(
        f"Candidate window: {observing_date} "
        "20:00–22:00 Europe/Prague"
    )
    print("Local time | Cloud cover (%)")

    times = forecast["hourly"]["time"]
    clouds = forecast["hourly"]["cloud_cover"]
    for time_text, cloud in zip(times, clouds):
        valid_utc = datetime.fromisoformat(time_text).replace(
            tzinfo=timezone.utc
        )
        valid_local = valid_utc.astimezone(prague)
        if (
            valid_local.date() == observing_date
            and valid_local.hour in (20, 21)
        ):
            print(f"{valid_local:%Y-%m-%d %H:%M} | {cloud}")


if __name__ == "__main__":
    main()