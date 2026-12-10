# GPS METPV-20 acquisition v0.1 (development candidate)
Merge tools/ into the application root. Back up generate_pv_profiles.py first: the supplied v0.2 replacement changes only parse_pair's orientation arguments. If your main chat has modified it, merge those two changes instead of overwriting.

Python 3.10+, no external dependencies. From root:

    python tools/download_nedo_data.py --lat 33.034250 --lon 130.649779 --tilt 30 --azimuth 0 --out yamaga.csv

Import `from tools.download_nedo_data import generate_location_profile`. Returns (list of dictionaries, report). Multiply pv_weight by user annual kWh. Year controls leap-day interpolation, not NEDO source year. Only average representative year supported. NEDO azimuth: south=0, west=90, north=180, east=270; verify nonzero angles against manual downloads before release. Integer angles only. Nearest station by great-circle distance; optional station_id override, default 100 km maximum distance (provisional). No persistent raw files; temporary files cleaned up. Optional injected station list and fetcher for caching/testing. Network errors propagate; UI should catch and offer regional fallback. Do not silently substitute data. Cache catalog and approved profiles per station/orientation/method; confirm terms before enabling live requests. Do not log customer coordinates unnecessarily.

Tests: replayed actual HAR responses for Asahikawa 30/0; 835 stations parsed; Yamaga nearest Kahoku 9.766 km; 17520 and 17568 rows, sums 1.0. No live request or other orientation tested. Existing PV methodology and release caveats unchanged. Do not distribute HAR (may contain sensitive headers).
