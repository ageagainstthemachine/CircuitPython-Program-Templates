"""Behavior checks that run under both pytest and CircuitPython's Unix build.

Use only features CircuitPython has: no pytest, no CPython-only modules.
CI runs this file directly in CircuitPython; see .github/workflows/ci.yml.
"""

import sys

from fakes import Template

WIFI = {
    "WIFI_ENABLED": "TRUE",
    "SSID": "network",
    "PSK": "password",
    "CONSOLE_LOG_ENABLED": "TRUE",
}
PACIFIC = dict(WIFI, NTP_ENABLED="TRUE", NTP_OFFSET="-8", DST_ENABLED="TRUE", DST_MODE="dynamic")


def synced(settings, *utc):
    """Syncs once at the given UTC time. Returns the template and the clock it set."""
    template = Template(**settings)
    template.board.radio.connected = True
    template.board.set_utc(*utc)
    template.run(template.ntp_time_sync_task)
    clock = template.board.time.localtime(template.board.time.rtc - template.board.sleeps[0])
    return template, tuple(clock[:5])


def check_wifi_connects():
    template = Template(**WIFI)
    template.wifi_connect_sync()
    assert template.board.radio.connected
    assert template.board.printed == ["Wi-Fi connected: 192.0.2.50"], template.board.printed


def check_clock_is_set_to_local_time():
    assert synced(PACIFIC, 2026, 1, 15, 12, 0)[1] == (2026, 1, 15, 4, 0)
    assert synced(PACIFIC, 2026, 7, 1, 3, 0)[1] == (2026, 6, 30, 20, 0)


CHECKS = [(name, item) for name, item in sorted(globals().items()) if name.startswith("check_")]

if __name__ == "__main__":
    for check_name, check in CHECKS:
        check()
        print("ok", check_name)
    print(len(CHECKS), "checks passed on", sys.implementation.name, sys.version)
