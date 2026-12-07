"""Shared QEMU fixtures for the sensor suites."""

import os
import shutil
from contextlib import closing, contextmanager
from pathlib import Path

import pytest

from tools.weather_tool import WeatherClient, free_udp_port, start_qemu


ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def qemu_image():
    qemu = shutil.which(os.environ.get("QEMU", "qemu-system-aarch64"))
    firmware = Path(os.environ.get("FIRMWARE", ROOT / "build/firmware.elf")).resolve()
    if qemu is None:
        pytest.fail("QEMU executable unavailable. Install qemu-system-aarch64 or set QEMU.", pytrace=False)
    if not firmware.is_file():
        pytest.fail(f"Firmware image missing at {firmware}. Build it or set FIRMWARE.", pytrace=False)
    return qemu, str(firmware)


@pytest.fixture(scope="module")
def boot_station(qemu_image):
    @contextmanager
    def start(scenario="default"):
        port = free_udp_port()
        with start_qemu(*qemu_image, port, speed=1, scenario=scenario) as process:
            try:
                client = WeatherClient(port=port, retries=1)
                with closing(client.socket):
                    client.wait_until_ready(timeout=10)
                    yield client
            finally:
                if process.poll() is None:
                    process.kill()

    return start
