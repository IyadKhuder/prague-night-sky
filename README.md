# Prague Night Sky

A local prototype for checking whether a two-hour observing window is suitable for viewing Andromeda (M31). It combines hourly cloud-cover forecasts with calculated target and Sun altitudes.

## Current status: M0

M0 uses one documented site, Ondřejov Observatory, and one saved CHMI Aladin forecast. The Astronomical Institute of the Czech Academy of Sciences publishes the site coordinates as 49.90914° N, 14.78134° E. [Site and coordinates](https://www.asu.cas.cz/alma/directions-to-ondrejov)

The saved forecast was retrieved on 6 December 2026 for a candidate window that evening, 20:00–22:00 Europe/Prague. Cloud cover was 87% at 20:00 and 94% at 21:00. M31’s lowest sampled altitude was 64.8°, and the Sun’s highest sampled altitude was −37.5°. The candidate was rejected because both forecast cloud values exceeded the 30% limit.

The starting thresholds are cloud cover ≤30%, M31 altitude ≥30°, and Sun altitude ≤−18°. The forecast uses the [Open-Meteo CHMI Aladin API](https://open-meteo.com/en/docs/chmi-api).

## Repository contents

- `data/raw/ondrejov_20261206T122903Z.json` — the saved forecast response, with request and retrieval metadata.
- `reports/m0_hand_check.md` — the M0 result and thresholds.
- `scripts/fetch_chmi_forecast.py` — requests and saves a fresh forecast.
- `scripts/read_chmi_forecast.py` — reproduces the hand-check for the saved M0 snapshot.

The reader script currently refers to this dated M0 snapshot and observing night. To check a different snapshot or date, update those values in the script.

## Run locally

From Ubuntu under WSL:

```bash
git clone https://github.com/IyadKhuder/prague-night-sky.git
cd prague-night-sky

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

To request a fresh forecast:

```bash
python scripts/fetch_chmi_forecast.py
```

To reproduce the saved M0 hand-check:

```bash
python scripts/read_chmi_forecast.py
```

## Scope

This repository currently demonstrates one local forecast and one hand-checked candidate window. Comparing multiple sites and collecting forecasts with AWS are planned for M1; they are not implemented yet.