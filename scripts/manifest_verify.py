"""Check a collection manifest and the forecast snapshots it references."""

import argparse
import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def resolve_manifest_path(value):
    """Allow a filename or a path relative to the project root."""
    supplied_path = Path(value)

    if supplied_path.is_absolute():
        return supplied_path

    # A bare filename is assumed to be inside data/manifests/.
    if len(supplied_path.parts) == 1:
        return PROJECT_ROOT / "data" / "manifests" / supplied_path

    return PROJECT_ROOT / supplied_path


def main():
    parser = argparse.ArgumentParser(
        description="Verify a collection manifest and its site snapshots."
    )
    parser.add_argument(
        "--manifest",
        required=True,
        help=(
            "Manifest filename, project-relative path, or absolute path. "
            "For example: 20261211T223354Z.json"
        ),
    )
    args = parser.parse_args()

    manifest_path = resolve_manifest_path(args.manifest)
    errors = []

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Cannot read manifest {manifest_path}: {exc}", file=sys.stderr)
        return 1

    collection_id = manifest.get("collection_id", "<missing>")
    sites = manifest.get("sites", [])
    expected_count = manifest.get("site_count_expected")
    collected_count = manifest.get("site_count_collected")

    print(
        f"Collection {collection_id}: status={manifest.get('status')} "
        f"collected={collected_count}/{expected_count}"
    )

    # Confirm the manifest describes a complete collection.
    if manifest.get("status") != "complete":
        errors.append("Manifest status is not 'complete'.")
    if len(sites) != expected_count:
        errors.append(
            f"Manifest lists {len(sites)} sites; expected {expected_count}."
        )
    if collected_count != len(sites):
        errors.append(
            f"Manifest reports {collected_count} collected sites, "
            f"but lists {len(sites)}."
        )

    site_ids = [site.get("site_id") for site in sites]
    if len(site_ids) != len(set(site_ids)):
        errors.append("Manifest contains duplicate site IDs.")

    hourly_sets = []

    for site in sites:
        site_id = site.get("site_id", "<missing site ID>")

        try:
            # Snapshot keys in the manifest are relative to the project root.
            snapshot_path = PROJECT_ROOT / site["snapshot_key"]
            snapshot = json.loads(
                snapshot_path.read_text(encoding="utf-8")
            )

            if snapshot.get("collection_id") != collection_id:
                errors.append(
                    f"{site_id}: snapshot collection ID does not match."
                )

            snapshot_site_id = snapshot.get("site", {}).get("site_id")
            if snapshot_site_id != site_id:
                errors.append(
                    f"{site_id}: snapshot site ID does not match."
                )

            hourly = snapshot["response"]["hourly"]
            times = hourly["time"]
            clouds = hourly["cloud_cover"]

            # Check that every forecast hour has a corresponding cloud value.
            if not times or len(times) != len(clouds):
                errors.append(
                    f"{site_id}: hourly times and cloud values do not match."
                )
                continue

            if len(times) != len(set(times)):
                errors.append(f"{site_id}: hourly timestamps contain duplicates.")

            if site.get("hourly_value_count") != len(times):
                errors.append(
                    f"{site_id}: manifest hourly count does not match snapshot."
                )

            if site.get("forecast_start_utc") != times[0]:
                errors.append(
                    f"{site_id}: manifest forecast start does not match."
                )
            if site.get("forecast_end_utc") != times[-1]:
                errors.append(
                    f"{site_id}: manifest forecast end does not match."
                )

            hourly_sets.append(set(times))
            print(
                f"{site_id}: hours={len(times)} arrays_match=True "
                f"forecast={times[0]} to {times[-1]}"
            )

        except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
            errors.append(f"{site_id}: could not verify snapshot: {exc}")

    # Compare coverage only when every listed snapshot was readable.
    if len(hourly_sets) == len(sites) and hourly_sets:
        common_hours = set.intersection(*hourly_sets)
        if common_hours:
            print(
                f"Shared valid hours: {len(common_hours)} "
                f"from {min(common_hours)} to {max(common_hours)}"
            )
        else:
            errors.append("The sites have no shared forecast hours.")

    if errors:
        print("Verification failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    print("Verification passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())