"""Ten-minute records, rain totals, and gust peaks from the UDP log."""

import json
from datetime import datetime, timedelta
from decimal import Decimal
from itertools import islice

import pytest


@pytest.fixture(scope="module")
def weather_history(boot_station):
    with boot_station() as station:
        assert station.command("advance 2400").startswith("ok advanced to day 2 ")
        latest = json.loads(station.command("weather"), parse_float=Decimal)
        # Expect 240 records and read one extra to detect an unexpected record.
        return list(islice(station.fetch_log(), 241)), latest


def test_log_records_cover_every_ten_minute_interval(weather_history):
    records, _ = weather_history
    assert len(records) == 240
    start = datetime(2000, 1, 1, 6)
    for seq, record in enumerate(records):
        end = start + timedelta(minutes=10 * (seq + 1))
        assert (int(record["seq"]), int(record["day"]), record["time"]) == (
            seq, end.day, end.strftime("%H:%M"),
        )


def test_rain_is_quantized_and_daily_total_resets_at_midnight(weather_history):
    records, latest = weather_history
    tips = [Decimal(record["rain"]) for record in records]
    assert any(amount > 0 for amount in tips)
    assert any(amount == 0 for amount in tips)
    assert all(amount >= 0 and amount % Decimal("0.20") == 0 for amount in tips)

    through_midnight = sum(
        amount for record, amount in zip(records, tips)
        if int(record["day"]) == 1 or (record["day"], record["time"]) == ("2", "00:00")
    )
    assert through_midnight > 0
    today = sum(
        amount for record, amount in zip(records, tips)
        if int(record["day"]) == latest["day"] and record["time"] != "00:00"
    )
    assert latest["rain_today"] == today


def test_logged_gust_peaks_exceed_mean_winds(weather_history):
    records, _ = weather_history
    wind = [Decimal(record["wind_speed"]) for record in records]
    gust = [Decimal(record["wind_gust"]) for record in records]
    assert all(0 <= mean <= peak <= 90 for mean, peak in zip(wind, gust))
    assert max(gust) > max(wind)
