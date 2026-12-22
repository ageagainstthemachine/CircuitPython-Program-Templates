"""Behavior checks that run under both pytest and CircuitPython's Unix build.

Use only features CircuitPython has: no pytest, no CPython-only modules.
CI runs this file directly in CircuitPython; see .github/workflows/ci.yml.
"""

import asyncio
import sys

from fakes import BASIC_TEMPLATE, Module, Template

WIFI = {
    "WIFI_ENABLED": "TRUE",
    "SSID": "network",
    "PSK": "password",
    "CONSOLE_LOG_ENABLED": "TRUE",
}
PACIFIC = dict(WIFI, NTP_ENABLED="TRUE", NTP_OFFSET="-8", DST_ENABLED="TRUE", DST_MODE="dynamic")
SYSLOG = dict(
    WIFI,
    NTP_ENABLED="TRUE",
    NTP_OFFSET="-8",
    SYSLOG_SERVER_ENABLED="TRUE",
    SYSLOG_SERVER="192.0.2.1",
)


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


def check_time_syncs_without_dst():
    settings = dict(PACIFIC, DST_ENABLED="FALSE")
    assert synced(settings, 2026, 7, 1, 12, 0)[1] == (2026, 7, 1, 4, 0)


def check_ntp_without_wifi_is_skipped_with_a_message():
    template = Template(**dict(PACIFIC, WIFI_ENABLED="FALSE"))
    assert template.run(template.ntp_time_sync_task) == []
    assert "needs Wi-Fi" in template.board.printed[0], template.board.printed


def check_failed_sync_is_retried_soon():
    template = Template(**PACIFIC)
    template.board.radio.connected = True
    template.board.ntp_error = OSError(116, "ETIMEDOUT")
    assert template.run(template.ntp_time_sync_task, sleeps=2) == [60, 60]
    assert not template.time_synced


def check_sync_waits_for_wifi():
    template = Template(**PACIFIC)
    assert template.run(template.ntp_time_sync_task, sleeps=2) == [5, 5]
    assert template.board.printed[-1] == "NTP: Client initialized.", template.board.printed


def check_dst_starts_and_ends_on_time():
    # 2:00 standard time on 8 March 2026, and 2:00 daylight time on 1 November 2026.
    assert synced(PACIFIC, 2026, 3, 8, 9, 59)[1] == (2026, 3, 8, 1, 59)
    assert synced(PACIFIC, 2026, 3, 8, 10, 0)[1] == (2026, 3, 8, 3, 0)
    assert synced(PACIFIC, 2026, 11, 1, 8, 59)[1] == (2026, 11, 1, 1, 59)
    assert synced(PACIFIC, 2026, 11, 1, 9, 0)[1] == (2026, 11, 1, 1, 0)


def check_static_dst_in_the_southern_hemisphere():
    sydney = dict(PACIFIC, NTP_OFFSET="10", DST_MODE="static")
    sydney.update(DST_START="10-04 02:00", DST_END="04-05 03:00")
    assert synced(sydney, 2026, 1, 15, 12, 0)[1] == (2026, 1, 15, 23, 0)
    assert synced(sydney, 2026, 4, 4, 15, 59)[1] == (2026, 4, 5, 2, 59)
    assert synced(sydney, 2026, 4, 4, 16, 0)[1] == (2026, 4, 5, 2, 0)
    assert synced(sydney, 2026, 7, 1, 12, 0)[1] == (2026, 7, 1, 22, 0)
    assert synced(sydney, 2026, 10, 3, 16, 0)[1] == (2026, 10, 4, 3, 0)


def check_clock_changes_on_time_between_syncs():
    template, _ = synced(PACIFIC, 2026, 3, 8, 9, 30)
    assert template.board.sleeps == [1800]  # until the change, not the full hour
    template.run(template.ntp_time_sync_task)
    assert template.board.time.rtc - 3600 == template.time.mktime((2026, 3, 8, 3, 0, 0, 0, 0, -1))
    assert template.board.sleeps == [1800, 3600]


def check_weekday_rules():
    template = Template()

    def date(rule, year=2026):
        moment = template.date_in_year(year, template.parse_date(rule))
        return tuple(template.time.localtime(moment)[:5])

    assert date("first Sunday of October 02:00") == (2026, 10, 4, 2, 0)
    assert date("second Sunday of March 02:00") == (2026, 3, 8, 2, 0)
    assert date("fourth Thursday of November 00:30") == (2026, 11, 26, 0, 30)
    assert date("last Sunday of March 01:00") == (2026, 3, 29, 1, 0)  # the fifth Sunday
    assert date("LAST sunday OF february 23:59") == (2026, 2, 22, 23, 59)  # the fourth
    assert date("last Thursday of February 00:00", 2024) == (2024, 2, 29, 0, 0)
    assert date("last Thursday of December 00:00") == (2026, 12, 31, 0, 0)
    assert date("03-29 02:00") == (2026, 3, 29, 2, 0)


def check_invalid_dates():
    names = "", "Sunday", "02:00", "last Sunday of March", "last Sunday of Marsh 02:00"
    names += "fifth Sunday of March 02:00", "last Sun of March 02:00", "last Sunday in March 02:00"
    names += "13-01 02:00", "03-32 02:00", "03-29 24:00", "03-29 02:60", "03-29 02", "03-29"
    template = Template()
    for text in names:
        try:
            result = template.parse_date(text)
        except (ValueError, IndexError):
            continue
        raise AssertionError((text, result))


def check_fractional_time_zones():
    settings = dict(PACIFIC, DST_ENABLED="FALSE")
    assert synced(dict(settings, NTP_OFFSET="5.5"), 2026, 1, 1, 20, 0)[1] == (2026, 1, 2, 1, 30)
    assert synced(dict(settings, NTP_OFFSET="5.75"), 2026, 1, 1, 0, 0)[1] == (2026, 1, 1, 5, 45)
    assert synced(dict(settings, NTP_OFFSET="-3.5"), 2026, 1, 1, 0, 0)[1] == (2025, 12, 31, 20, 30)


def check_blank_settings_use_the_defaults():
    names = ("WIFI_ENABLED", "SYSLOG_PORT", "NTP_OFFSET", "NTP_SYNC_INTERVAL", "DST_MODE")
    names += ("DST_OFFSET", "DST_START", "DST_END", "SYSLOG_TIMESTAMP_ENABLED")
    blank = Template(**{name: "" for name in names})
    missing = Template()
    for name in names:
        assert getattr(blank.Config, name) == getattr(missing.Config, name), name
    assert blank.board.printed == missing.board.printed == []


def check_unquoted_settings():
    # CircuitPython 9 and 10 return int for these; 11 returns text.
    for one in (1, "1", "true", "TRUE", " True "):
        assert Template(MEMORY_MONITORING=one).Config.MEMORY_MONITORING is True, one
    assert Template(NTP_OFFSET=-5).Config.NTP_OFFSET == -5


def check_invalid_settings_warn_and_use_the_default():
    bad = {
        "NTP_OFFSET": ("five", -8),
        "DST_OFFSET": ("nan", 1),
        "SYSLOG_PORT": ("70000", 514),
        "NTP_SYNC_INTERVAL": ("0", 3600),
        "MEMORY_MONITORING": ("maybe", False),
        "DST_MODE": ("europe", "dynamic"),
        "DST_START": ("March 14", (3, 14, 2, 0)),
        "DST_END": ("13-01 02:00", (11, 7, 2, 0)),
    }
    for name in bad:
        value, default = bad[name]
        template = Template(**{name: value})
        assert getattr(template.Config, name) == default, name
        printed = template.board.printed
        assert len(printed) == 1 and name in printed[0], printed


def check_settings_that_cannot_be_read():
    # CircuitPython 9 raises ValueError for a value such as: NTP_OFFSET = 5.5
    import fakes

    class Unreadable(dict):
        def get(self, name, default=None):
            if name == "NTP_OFFSET":
                raise ValueError("invalid syntax for integer")
            return default

    real = fakes.Board.__init__

    def init(board, settings):
        real(board, Unreadable())

    fakes.Board.__init__ = init
    try:
        template = Template()
    finally:
        fakes.Board.__init__ = real
    assert template.Config.NTP_OFFSET == -8
    assert "NTP_OFFSET cannot be read" in template.board.printed[0]


def check_syslog_survives_network_errors():
    template = Template(**SYSLOG)
    template.wifi_connect_sync()
    for error in (OSError(118, "EHOSTUNREACH"), RuntimeError("Out of sockets")):
        template.board.syslog_error = error
        template.structured_log("lost")
    template.board.syslog_error = None
    template.board.radio.connected = False
    template.board.radio.error = ConnectionError("No network with that ssid")
    assert template.run(template.wifi_connect_task, sleeps=2) == [10, 20]
    template.board.radio.error = None
    template.run(template.wifi_connect_task)
    assert "Wi-Fi connected" in template.board.syslog[-1][1]


def check_syslog_hostname_is_looked_up_after_connecting():
    template = Template(**dict(SYSLOG, SYSLOG_SERVER="logs.example"))
    assert template.syslog_client is None
    template.wifi_connect_sync()
    assert template.syslog_client is not None


def check_syslog_lookup_is_tried_again():
    template = Template(**SYSLOG)
    real = template.names["usyslog"]

    class NotFound:
        def UDPClient(self, **options):
            raise OSError(-2, "Name or service not known")

    template.names["usyslog"] = NotFound()
    assert template.run(template.wifi_connect_task) == [60]
    problems = [line for line in template.board.printed if "Cannot reach" in line]
    assert len(problems) == 1, template.board.printed
    template.names["usyslog"] = real
    template.run(template.wifi_connect_task)
    assert template.syslog_client is not None


def check_syslog_timestamps_only_once_the_clock_is_set():
    template = Template(**SYSLOG)
    template.wifi_connect_sync()
    template.run(template.ntp_time_sync_task)
    before, synced_message = template.board.syslog[:-1], template.board.syslog[-1]
    assert before and not any([message[3] for message in before]), before
    assert "synced successfully" in synced_message[1] and synced_message[3] is True
    assert synced_message[4][:4] == (2026, 1, 15, 4)
    # Without NTP the clock may be set some other way, so follow the setting.
    for value, expected in (("TRUE", True), ("FALSE", False)):
        settings = dict(SYSLOG, NTP_ENABLED="FALSE", SYSLOG_TIMESTAMP_ENABLED=value)
        template = Template(**settings)
        template.wifi_connect_sync()
        assert template.board.syslog[0][3] is expected


def check_severities():
    template = Template(**dict(SYSLOG, MEMORY_MONITORING="TRUE"))
    template.names["gc"] = Module(collect=int, mem_free=lambda: 75, mem_alloc=lambda: 25)
    template.wifi_connect_sync()
    template.board.ntp_error = OSError(116)
    template.run(template.ntp_time_sync_task)
    severities = {message[1].split(" ")[0]: message[0] for message in template.board.syslog}
    assert severities["Wi-Fi"] == 6 and severities["[Memory]"] == 7, severities
    assert [m[0] for m in template.board.syslog if "Error syncing" in m[1]] == [4]


def check_invalid_password_does_not_stop_the_program():
    template = Template(**dict(WIFI, PSK="short"))
    assert template.run(template.wifi_connect_task) == [10]
    assert "password length" in template.board.printed[0], template.board.printed


def run_main(template):
    """Runs the whole program for a while. Sleeping takes no real time."""

    async def sleep(seconds):
        await asyncio.sleep(0)

    async def limited():
        main = asyncio.create_task(template.main())
        for _ in range(100):
            await asyncio.sleep(0)
        assert not main.done()
        main.cancel()
        try:
            await main
        except asyncio.CancelledError:
            pass

    template.names["asyncio"] = Module(
        sleep=sleep, create_task=asyncio.create_task, gather=asyncio.gather
    )
    asyncio.run(limited())


def check_failed_task_restarts_and_others_keep_running():
    template = Template(CONSOLE_LOG_ENABLED="TRUE")
    calls = []
    shown = []

    async def fails():
        calls.append("fails")
        raise KeyError("oops")

    async def works():
        while True:
            calls.append("works")
            await template.asyncio.sleep(10)

    template.names["traceback"] = Module(print_exception=shown.append)
    template.names["dummy_task"] = fails
    template.names["ntp_time_sync_task"] = works
    template.Config.NTP_ENABLED = True
    run_main(template)
    assert calls.count("fails") > 5 and calls.count("works") > 5, calls
    assert isinstance(shown[0], KeyError)
    assert "restarting" in template.board.printed[0]


def check_everything_runs_together():
    template = Template(**dict(SYSLOG, DST_ENABLED="TRUE"))
    run_main(template)
    printed = template.board.printed
    assert printed[0].startswith("Wi-Fi connected") and template.time_synced, printed
    assert "Hello from dummy_task!" in printed
    assert not [line for line in printed if "rror" in line or "fail" in line], printed


def check_wifi_retries_slow_down():
    template = Template(**WIFI)
    template.board.radio.error = ConnectionError("No network with that ssid")
    waits = template.run(template.wifi_connect_task, sleeps=8)
    assert waits == [10, 20, 40, 80, 160, 300, 300, 300], waits


def check_wifi_retries_start_over_after_connecting():
    template = Template(**WIFI)
    radio = template.board.radio
    radio.error = ConnectionError("No network with that ssid")
    connect = radio.connect

    def third_time_works(ssid, password):
        if radio.attempts == 2:
            radio.error = None
        connect(ssid, password)

    radio.connect = third_time_works
    task = template.wifi_connect_task

    class Sleeps(list):
        def append(self, seconds):
            super().append(seconds)
            if seconds == 60:  # connected, so lose the connection
                radio.connected = False
                radio.error = ConnectionError("No network with that ssid")

    template.board.sleeps = Sleeps()
    assert template.run(task, sleeps=5) == [10, 20, 60, 10, 20]


def check_hostname():
    template = Template(**dict(WIFI, DEVICE_HOSTNAME="greenhouse"))
    assert template.board.radio.hostname == "greenhouse"
    assert Template(**WIFI).board.radio.hostname == "cpy-test"  # the board's own name
    template = Template(**dict(WIFI, DEVICE_HOSTNAME="green_house"))
    assert "Cannot use DEVICE_HOSTNAME" in template.board.printed[0]


def check_wifi_settings_of_the_web_workflow():
    web = {"CIRCUITPY_WIFI_SSID": "web", "CIRCUITPY_WIFI_PASSWORD": "webpassword"}
    template = Template(**dict(WIFI, SSID="", PSK="", **web))
    template.wifi_connect_sync()
    assert template.board.radio.connected_to == ("web", "webpassword")
    template = Template(**dict(WIFI, **web))
    template.wifi_connect_sync()
    assert template.board.radio.connected_to == ("network", "password")


def check_watchdog_is_off_by_default():
    template = Template(**SYSLOG)
    run_main(template)
    assert template.board.watchdog.mode is None and template.board.watchdog.feeds == 0


def check_watchdog_is_fed_and_pauses_for_slow_calls():
    settings = dict(SYSLOG, WATCHDOG_ENABLED="TRUE")
    for error in (None, ConnectionError("No network with that ssid")):
        template = Template(**settings)
        template.board.radio.error = error
        run_main(template)  # ends with SystemExit if the watchdog resets the board
        assert template.board.watchdog.mode == "reset"
        assert template.board.watchdog.feeds > 5
        assert template.board.radio.attempts > 0
        assert template.time_synced is (error is None)
        # Connecting and looking up the syslog server while the watchdog is running
        template.board.radio.error = None
        template.wifi_connect_sync()
        assert template.syslog_client is not None
    # The simulation does notice a call that forgets to pause it.
    try:
        template.board.watchdog.blocked_for(8)
    except SystemExit:
        return
    raise AssertionError("the watchdog did not reset the board")


def check_watchdog_that_cannot_start():
    template = Template(WATCHDOG_ENABLED="TRUE", WATCHDOG_TIMEOUT="30", CONSOLE_LOG_ENABLED="TRUE")
    assert template.run(template.watchdog_task) == []
    assert "Watchdog: Cannot start" in template.board.printed[0]
    template = Template(WATCHDOG_ENABLED="TRUE", CONSOLE_LOG_ENABLED="TRUE")
    template.names["microcontroller"] = Module(watchdog=None)
    assert template.run(template.watchdog_task) == []
    assert "Watchdog: Cannot start" in template.board.printed[0]


def check_basic_template_runs():
    template = Template(BASIC_TEMPLATE, CONSOLE_LOG_ENABLED="TRUE", DUMMY_INTERVAL="3")
    assert template.run(template.dummy_task, sleeps=2) == [3, 3]
    assert template.board.printed == ["Hello from dummy_task!"] * 2
    run_main(template)
    assert len(template.board.printed) > 5


def check_basic_template_restarts_a_failed_task():
    template = Template(BASIC_TEMPLATE, CONSOLE_LOG_ENABLED="TRUE")
    shown = []

    async def fails():
        raise KeyError("oops")

    template.names["traceback"] = Module(print_exception=shown.append)
    template.names["dummy_task"] = fails
    run_main(template)
    assert len(shown) > 5 and "restarting" in template.board.printed[0]


def check_basic_template_needs_no_other_libraries():
    template = Template(BASIC_TEMPLATE)
    for name in ("wifi", "socketpool", "adafruit_ntp", "usyslog", "rtc", "microcontroller"):
        assert name not in template.names, name


CHECKS = [(name, item) for name, item in sorted(globals().items()) if name.startswith("check_")]

if __name__ == "__main__":
    for check_name, check in CHECKS:
        check()
        print("ok", check_name)
    print(len(CHECKS), "checks passed on", sys.implementation.name, sys.version)
