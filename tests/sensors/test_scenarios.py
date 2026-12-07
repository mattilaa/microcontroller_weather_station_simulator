"""Sensor readings under weather scenarios selected at boot."""

import json

import pytest


@pytest.mark.parametrize(
    "scenario, temperature_range, pressure_range",
    [
        pytest.param("summer_heat", (32, 42), (1012, 1030), id="summer-heat"),
        pytest.param("winter_high", (-12, -3), (1028, 1055), id="winter-high"),
    ],
)
def test_boot_scenario_changes_sensor_readings(boot_station, scenario, temperature_range, pressure_range):
    with boot_station(scenario) as station:
        assert station.command("time 15:00").strip() == "ok time 15:00"
        reading = json.loads(station.command("weather"))

    assert reading["scenario"] == scenario
    assert temperature_range[0] <= reading["temperature"] <= temperature_range[1]
    assert pressure_range[0] <= reading["pressure"] <= pressure_range[1]
