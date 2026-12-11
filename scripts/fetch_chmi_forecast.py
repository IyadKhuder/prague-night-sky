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

'''
Update M1:
Collect one CHMI Aladin forecast for each configured site.
It reads the catalogue, saves one full forecast snapshot per site under a shared collection ID, and writes the complete manifest last. It does not retry failed requests yet; we’ll handle retry behavior in a later checkpoint.
'''

"""Collect one CHMI Aladin forecast for each configured site."""

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests


MODEL = "chmi_aladin_seamless"
ENDPOINT = "https://api.open-meteo.com/v1/forecast"


def utc_now():
    """Return the current time as a timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def write_json(path, record):
    """Write JSON through a temporary file to avoid leaving a partial file."""
    path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = path.with_suffix(path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(path)


def load_sites(sites_path):
    """Load and check the site records before making API requests."""
    document = json.loads(sites_path.read_text(encoding="utf-8"))
    sites = document["sites"]

    if not sites:
        raise ValueError("The site catalogue contains no sites.")

    # Site IDs become filenames, so each one must identify a single site.
    site_ids = [site["site_id"] for site in sites]
    if len(site_ids) != len(set(site_ids)):
        raise ValueError("The site catalogue contains duplicate site IDs.")

    # Catch invalid coordinates before sending any requests.
    for site in sites:
        latitude = site["latitude"]
        longitude = site["longitude"]

        if not -90 <= latitude <= 90:
            raise ValueError(f"Invalid latitude for {site['site_id']}.")
        if not -180 <= longitude <= 180:
            raise ValueError(f"Invalid longitude for {site['site_id']}.")

    return sites


def fetch_site(site):
    """Request and validate one site's forecast; return its snapshot details."""
    params = {
        "latitude": site["latitude"],
        "longitude": site["longitude"],
        "hourly": "cloud_cover",
        "models": MODEL,
        "timezone": "UTC",
        "forecast_days": 3,
    }

    # This checkpoint sends one request per site. Retry logic will be added
    # separately so its behavior can be exercised and reviewed.
    response = requests.get(ENDPOINT, params=params, timeout=30)
    response.raise_for_status()
    forecast = response.json()

    # A successful HTTP status alone does not guarantee usable forecast data.
    hourly = forecast.get("hourly", {})
    times = hourly.get("time")
    cloud_cover = hourly.get("cloud_cover")

    if not isinstance(times, list) or not isinstance(cloud_cover, list):
        raise ValueError(
            "The response is missing hourly time or cloud-cover data."
        )
    if not times or len(times) != len(cloud_cover):
        raise ValueError(
            "The hourly time and cloud-cover arrays do not match."
        )

    retrieved_at = utc_now()

    # Preserve the complete API response so later analysis can be reproduced.
    snapshot = {
        "collection_id": None,  # Filled in by main() for this collection.
        "retrieved_at_utc": retrieved_at.isoformat(),
        "site": site,
        "model_requested": MODEL,
        "request_url": response.url,
        "response": forecast,
    }

    # Keep a compact summary in the manifest, alongside the snapshot path.
    manifest_entry = {
        "site_id": site["site_id"],
        "name": site["name"],
        "requested_latitude": site["latitude"],
        "requested_longitude": site["longitude"],
        "returned_latitude": forecast.get("latitude"),
        "returned_longitude": forecast.get("longitude"),
        "retrieved_at_utc": retrieved_at.isoformat(),
        "forecast_start_utc": times[0],
        "forecast_end_utc": times[-1],
        "hourly_value_count": len(times),
    }

    return snapshot, manifest_entry


def main():
    parser = argparse.ArgumentParser(
        description="Fetch one CHMI Aladin forecast for each configured site."
    )
    parser.add_argument(
        "--collection-id",
        help="Reuse an ID when manually retrying an incomplete collection.",
    )
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    sites_path = project_root / "data" / "reference" / "sites.json"

    # A caller can supply a stable ID for a rerun. Otherwise, use the UTC
    # collection start time as the ID.
    collection_id = args.collection_id or utc_now().strftime(
        "%Y%m%dT%H%M%SZ"
    )

    # Restrict the ID to safe filename characters because it becomes a folder
    # and manifest filename.
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", collection_id):
        parser.error(
            "collection ID may contain only letters, digits, dot, _ and -"
        )

    raw_dir = project_root / "data" / "raw" / collection_id
    manifest_path = (
        project_root / "data" / "manifests" / f"{collection_id}.json"
    )

    # A complete collection is already usable, so an accidental rerun with
    # the same ID does not fetch again or replace its snapshots.
    if manifest_path.exists():
        existing_manifest = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )
        if existing_manifest.get("status") == "complete":
            print(f"Collection is already complete: {manifest_path}")
            return

    sites = load_sites(sites_path)
    started_at = utc_now()

    # Print the ID before any requests so it is available if a request fails.
    print(f"Collection ID: {collection_id}")
    print(f"Sites to collect: {len(sites)}")

    manifest_sites = []

    for site in sites:
        site_id = site["site_id"]
        print(f"Fetching {site_id}...")

        try:
            snapshot, manifest_entry = fetch_site(site)
        except (requests.RequestException, ValueError, KeyError) as exc:
            # Successful snapshots from earlier sites may remain, but without
            # a complete manifest they are not a complete collection.
            raise SystemExit(
                f"Collection incomplete at {site_id}: {exc}\n"
                "No complete manifest was written. "
                f"Retry with --collection-id {collection_id}."
            ) from exc

        snapshot["collection_id"] = collection_id
        snapshot_path = raw_dir / f"{site_id}.json"
        write_json(snapshot_path, snapshot)

        # The manifest points to the exact snapshot belonging to this site.
        manifest_entry["snapshot_key"] = snapshot_path.relative_to(
            project_root
        ).as_posix()
        manifest_sites.append(manifest_entry)

        print(f"Saved snapshot: {manifest_entry['snapshot_key']}")

    # This manifest is the completion marker. It is written only after every
    # site's snapshot has been fetched and saved successfully.
    manifest = {
        "collection_id": collection_id,
        "status": "complete",
        "started_at_utc": started_at.isoformat(),
        "completed_at_utc": utc_now().isoformat(),
        "model_requested": MODEL,
        "site_count_expected": len(sites),
        "site_count_collected": len(manifest_sites),
        "sites": manifest_sites,
    }
    write_json(manifest_path, manifest)

    print(f"Collection complete: {len(manifest_sites)}/{len(sites)} sites")
    print(f"Complete manifest: {manifest_path}")


if __name__ == "__main__":
    main()