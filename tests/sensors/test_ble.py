"""Exercise the simulated BLE peripheral and link failures in QEMU."""

import json
import re
import time

import pytest


@pytest.fixture
def ble_station(boot_station):
    with boot_station() as station:
        yield station


def connect(station):
    reply = station.command("ble connect weather-station").strip()
    match = re.fullmatch(r"ok ble connected ([1-9][0-9]*)", reply)
    assert match, reply
    return int(match[1])


def test_discovers_reads_and_disconnects(ble_station):
    assert ble_station.command("ble scan").strip() == "ok ble scan weather-station"
    session = connect(ble_station)
    assert ble_station.command("ble connect weather-station").strip() == "error: BLE already connected"
    assert ble_station.command("ble read invalid").strip() == "error: expected BLE session ID"
    assert ble_station.command("time 12:34").strip() == "ok time 12:34"
    reading = json.loads(ble_station.command(f"ble read {session}"))
    assert reading["time"].startswith("12:34:")
    assert -40 <= reading["temperature"] <= 60
    assert 0 <= reading["humidity"] <= 100
    assert 870 <= reading["pressure"] <= 1085
    assert ble_station.command(f"ble disconnect {session}").strip() == "ok ble disconnected"
    assert ble_station.command(f"ble read {session}").strip() == "error: BLE not connected"


def test_unavailable_peripheral_refuses_connection_then_recovers(ble_station):
    assert ble_station.command("ble connect unknown").strip() == "error: BLE device unavailable"
    assert ble_station.command("ble fault unavailable").strip() == "ok ble fault unavailable"
    assert ble_station.command("ble scan").strip() == "ok ble scan none"
    assert ble_station.command("ble connect weather-station").strip() == "error: BLE device unavailable"
    assert ble_station.command("ble fault clear").strip() == "ok ble fault clear"
    assert ble_station.command("ble scan").strip() == "ok ble scan weather-station"
    assert "temperature" in json.loads(ble_station.command(f"ble read {connect(ble_station)}"))


def test_connect_timeout_allows_retry(ble_station):
    assert ble_station.command("ble fault timeout").strip() == "ok ble fault timeout"
    with pytest.raises(TimeoutError, match="No reply to 'ble connect weather-station'"):
        ble_station.command("ble connect weather-station")
    assert "temperature" in json.loads(ble_station.command(f"ble read {connect(ble_station)}"))


def test_read_timeout_allows_retry_on_same_connection(ble_station):
    session = connect(ble_station)
    assert ble_station.command("ble fault timeout").strip() == "ok ble fault timeout"
    with pytest.raises(TimeoutError, match=f"No reply to 'ble read {session}'"):
        ble_station.command(f"ble read {session}")
    assert "temperature" in json.loads(ble_station.command(f"ble read {session}"))


def test_link_drop_interrupts_reads_and_reconnect_resumes_them(ble_station):
    session = connect(ble_station)
    assert "temperature" in json.loads(ble_station.command(f"ble read {session}"))
    assert ble_station.command("ble fault drop").strip() == "ok ble fault drop"
    assert ble_station.command(f"ble read {session}").strip() == "error: BLE link lost"
    assert ble_station.command("ping").strip() == "pong"
    assert ble_station.command("time 15:00").strip() == "ok time 15:00"
    new_session = connect(ble_station)
    assert new_session != session
    assert ble_station.command(f"ble read {session}").strip() == "error: BLE not connected"
    assert json.loads(ble_station.command(f"ble read {new_session}"))["time"].startswith("15:00:")


def test_idle_link_expires_and_can_reconnect(ble_station):
    session = connect(ble_station)
    time.sleep(2.2)
    assert ble_station.command(f"ble read {session}").strip() == "error: BLE link lost"
    assert connect(ble_station) != session
