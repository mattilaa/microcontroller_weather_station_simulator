"""Sensor range, resolution, and noise in live UDP readings."""

import json
from decimal import Decimal


COMPASS_POINTS = "N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW".split()
CLOUD_AMOUNTS = (
    "cloud_cover", "cirrus", "altostratus", "altocumulus", "stratus",
    "stratocumulus", "nimbostratus", "cumulus", "cumulonimbus",
)


def test_live_sensors_respect_resolution_and_add_noise(boot_station):
    with boot_station() as station:
        readings = []
        # Reset the same clock minute before each reading to isolate sensor noise.
        for _ in range(16):
            assert station.command("time 06:00").strip() == "ok time 06:00"
            readings.append(json.loads(station.command("weather"), parse_float=Decimal))

    for reading in readings:
        assert reading["day"] == 1
        assert reading["time"].startswith("06:00:")
        assert reading["speed"] == 1
        assert reading["scenario"] == "default"
        for key, lower, upper, resolution in (
            ("temperature", -40, 60, "0.01"),
            ("humidity", 0, 100, "0.1"),
            ("wind_speed", 0, 90, "0.1"),
            ("wind_gust", 0, 90, "0.1"),
            ("pressure", 870, 1085, "0.1"),
        ):
            value = reading[key]
            assert lower <= value <= upper, (key, value)
            assert value % Decimal(resolution) == 0, (key, value)

        direction = reading["wind_direction"]
        assert type(direction) is int and 0 <= direction < 360
        assert reading["wind_compass"] == COMPASS_POINTS[(direction * 10 + 112) // 225 % 16]
        for key in CLOUD_AMOUNTS:
            value = reading[key]
            assert type(value) is int and 0 <= value <= 100, (key, value)
        assert 150 <= reading["cumulus_top"] <= reading["lcl"] <= 1100
        for layer in ("cirrus", "altostratus", "altocumulus"):
            assert 150 <= reading[f"{layer}_top"] < reading[f"{layer}_base"] <= 1100, layer

    for key, max_spread in (("temperature", "0.40"), ("humidity", "2.5"), ("pressure", "0.8")):
        values = [reading[key] for reading in readings]
        assert 0 < max(values) - min(values) <= Decimal(max_spread), (key, values)
