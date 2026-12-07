"""Sensor samples printed on the firmware UART."""

import re
from datetime import datetime, timedelta

from tests.libraries.qemu_firmware import QemuFirmware


def test_uart_emits_successive_sensor_samples(qemu_image):
    firmware = QemuFirmware(*qemu_image)
    sample = (
        r"\[\s*\d+ ms\] (\d\d:\d\d:\d\d) temp -?\d+\.\d{2} C"
        r" \| hum \d+\.\d{2} %RH \| wind \d+\.\d{2} m/s from \d+ deg [NESW]+"
        r" \| rain \d+\.\d{2} mm \| cloud \d+ % \| \d+\.\d hPa\n"
    )
    try:
        firmware.start_firmware("-fw_cfg", "name=opt/weather/speed,string=1")
        lines = [firmware.wait_for_output(sample, timeout="10s") for _ in range(3)]
    finally:
        firmware.stop_firmware()

    times = [datetime.strptime(re.search(sample, line)[1], "%H:%M:%S") for line in lines]
    for previous, current in zip(times, times[1:]):
        assert timedelta(seconds=1) <= current - previous <= timedelta(seconds=2)
