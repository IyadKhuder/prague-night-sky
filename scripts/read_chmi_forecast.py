import json
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import astropy.units as u
from astropy.coordinates import AltAz, EarthLocation, SkyCoord, get_sun
from astropy.time import Time
from astropy.utils import iers

iers.conf.auto_download = False

forecast_file = Path("data/raw/ondrejov_20261205T232751Z.json")
record = json.loads(forecast_file.read_text(encoding="utf-8"))
hourly = record["response"]["hourly"]

prague = ZoneInfo("Europe/Prague")
night = date(2026, 12, 6)

print(f"Forecast retrieved UTC: {record['retrieved_at_utc']}")
print(f"Model requested: {record['model_requested']}")
print("Hourly forecast cloud cover:")
cloud_by_local_time = {}
for valid_time, cloud in zip(hourly["time"], hourly["cloud_cover"]):
    utc_time = datetime.fromisoformat(valid_time).replace(tzinfo=timezone.utc)
    local_time = utc_time.astimezone(prague)
    if local_time.date() == night and local_time.hour in (20, 21):
        cloud_by_local_time[local_time.strftime("%H:%M")] = cloud
        print(f"  {local_time:%Y-%m-%d %H:%M} | {cloud}%")

location = EarthLocation(
    lat=49.90914 * u.deg,
    lon=14.78134 * u.deg,
    height=528 * u.m,
)
m31 = SkyCoord("00h42m44.3s", "+41d16m09s", frame="icrs")

local_samples = [
    datetime.combine(night, time(20, 0), tzinfo=prague) + timedelta(minutes=m)
    for m in range(0, 121, 10)
]
times = Time(
    [sample.astimezone(timezone.utc) for sample in local_samples],
    format="datetime",
    scale="utc",
)
frame = AltAz(obstime=times, location=location, pressure=0 * u.hPa)

m31_alt = m31.transform_to(frame).alt.to_value(u.deg)
sun_alt = get_sun(times).transform_to(frame).alt.to_value(u.deg)

print("\nSky geometry samples:")
print("Local time | M31 altitude (deg) | Sun altitude (deg)")
for sample, target_alt, solar_alt in zip(local_samples, m31_alt, sun_alt):
    print(f"{sample:%Y-%m-%d %H:%M} | {target_alt:6.1f} | {solar_alt:6.1f}")

cloud_pass = (
    len(cloud_by_local_time) == 2
    and all(value is not None and value <= 30 for value in cloud_by_local_time.values())
)
target_pass = min(m31_alt) >= 30
darkness_pass = max(sun_alt) <= -18

print("\nThreshold check:")
print(f"Cloud cover <= 30%: {'PASS' if cloud_pass else 'FAIL'}")
print(f"M31 altitude >= 30°: {'PASS' if target_pass else 'FAIL'}")
print(f"Sun altitude <= -18°: {'PASS' if darkness_pass else 'FAIL'}")
print(f"Qualifying two-hour window: {'YES' if cloud_pass and target_pass and darkness_pass else 'NO'}")
