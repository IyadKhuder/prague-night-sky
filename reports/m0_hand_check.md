# M0: Andromeda window hand-check

- Observing site: Ondřejov Observatory
- Site coordinates: 49.90914° N, 14.78134° E
- Forecast snapshot: `data/raw/ondrejov_20261205T232751Z.json`
- Retrieved: 2026-12-05 23:27:51 UTC
- Requested model: CHMI Aladin Seamless
- Candidate: 2026-12-06, 20:00–22:00 Europe/Prague
- M31 altitude: 81.0° at 20:00, declining to 64.8° at 22:00; all samples passed the 30° minimum.
- Sun altitude: −37.5° at 20:00, declining to −54.9° at 22:00; all samples passed the −18° maximum.
- Hourly total cloud cover: 97% at 20:00 and 97% at 21:00.
- Thresholds: cloud cover ≤30%; M31 altitude ≥30°; Sun altitude ≤−18°.
- Result: No qualifying two-hour window. The altitude and darkness checks passed, but both cloud-cover hours failed.

Sky altitudes were calculated with Astropy at ten-minute intervals, including both window endpoints. The two forecast cloud values represent the 20:00–21:00 and 21:00–22:00 hours.

Sources:
- Site coordinates: https://www.asu.cas.cz/alma/directions-to-ondrejov
- M31 coordinates: https://simbad.harvard.edu/simbad/sim-id?Ident=M31
- CHMI Aladin API: https://open-meteo.com/en/docs/chmi-api