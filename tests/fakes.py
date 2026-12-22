"""Stand-ins for the board: its clock, settings, Wi-Fi, NTP server and syslog server.

These copy how CircuitPython behaves where it differs from desktop Python. Use only
features CircuitPython has, because the checks also run in CircuitPython itself.
"""

import asyncio  # noqa: F401  Load it before the fakes replace modules it uses, such as time
import sys
from collections import namedtuple

TEMPLATE = "Async-WiFi-NTP-DST-Template/code.py"

struct_time = namedtuple(
    "struct_time",
    "tm_year tm_mon tm_mday tm_hour tm_min tm_sec tm_wday tm_yday tm_isdst".split(),
)


def _days(year, month, day):
    """Days from 1970-01-01 to a date."""
    year -= month <= 2
    day_of_year = (153 * (month + (-3 if month > 2 else 9)) + 2) // 5 + day - 1
    era = year // 400
    year_of_era = year - era * 400
    leap_days = year_of_era // 4 - year_of_era // 100
    return era * 146097 + year_of_era * 365 + leap_days + day_of_year - 719468


class FakeTime:
    """The time module as it is on a board: no time zones, and the clock starts in 2000."""

    struct_time = struct_time

    def __init__(self):
        self.rtc = self.mktime((2000, 1, 1, 0, 0, 0, 0, 0, -1))

    def mktime(self, t):
        if len(t) != 9:
            raise TypeError("function takes 9 positional arguments")
        for value in t[:6]:
            if not isinstance(value, int):
                raise TypeError("can't convert float to int")
        if t[0] < 2000:
            raise OverflowError("tm_year out of range")
        return _days(t[0], t[1], 1) * 86400 + (t[2] - 1) * 86400 + t[3] * 3600 + t[4] * 60 + t[5]

    def localtime(self, seconds=None):
        seconds = self.rtc if seconds is None else seconds
        days, rest = divmod(seconds, 86400)
        year = 1970 + days // 366
        while _days(year + 1, 1, 1) <= days:
            year += 1
        month = 1
        while month < 12 and _days(year, month + 1, 1) <= days:
            month += 1
        return struct_time(
            year, month, days - _days(year, month, 1) + 1,
            rest // 3600, rest // 60 % 60, rest % 60,
            (days + 3) % 7, days - _days(year, 1, 1) + 1, -1,
        )  # fmt: skip


class Module:
    """A fake module: an object whose attributes are the module's contents."""

    def __init__(self, **contents):
        for name in contents:
            setattr(self, name, contents[name])


class Radio:
    def __init__(self):
        self.connected = False
        self.ipv4_address = "192.0.2.50"
        self.error = None  # raised by connect() when set
        self.attempts = 0

    def connect(self, ssid, password=b""):
        self.attempts += 1
        if 0 < len(password) < 8:
            raise ValueError("password length must be 8-64")
        if self.error is not None:
            raise self.error
        self.connected = True


class Stop(Exception):
    """Ends a task that would otherwise loop forever."""


class Board:
    """Everything outside the template. Change its attributes to simulate a situation."""

    def __init__(self, settings):
        self.settings = settings
        self.radio = Radio()
        self.time = FakeTime()
        self.utc = self.time.mktime((2026, 1, 15, 12, 0, 0, 0, 0, -1))
        self.ntp_error = None  # raised when fetching the time, when set
        self.syslog_error = None  # raised when sending to syslog, when set
        self.syslog = []  # (severity, message, tag, include_timestamp, clock) per message
        self.printed = []
        self.sleeps = []

    def set_utc(self, *date):
        self.utc = self.time.mktime(tuple(date) + (0,) * (6 - len(date)) + (0, 0, -1))

    def clock(self):
        """The board's own clock, as (year, month, day, hour, minute, second)."""
        return tuple(self.time.localtime()[:6])

    def modules(self):
        board = self

        class NTP:
            def __init__(self, pool, **options):
                self.options = options
                board.ntp_client = self

            @property
            def datetime(self):
                if not board.radio.connected:
                    raise OSError("NTP: could not resolve any server")
                if board.ntp_error is not None:
                    raise board.ntp_error
                return board.time.localtime(board.utc)

        class RTC:
            def __setattr__(self, name, value):
                assert name == "datetime"
                board.time.rtc = board.time.mktime(value)

        class UDPClient:
            def __init__(self, pool, ip, port, tag, hostname, include_timestamp):
                if not ip.replace(".", "").isdigit() and not board.radio.connected:
                    raise OSError(-2, "Name or service not known")
                self.include_timestamp = include_timestamp

            def log(self, severity, message, tag=None, hostname=None, include_timestamp=None):
                if board.syslog_error is not None:
                    raise board.syslog_error
                if not board.radio.connected:
                    raise OSError(118, "EHOSTUNREACH")
                if include_timestamp is None:
                    include_timestamp = self.include_timestamp
                board.syslog.append((severity, message, tag, include_timestamp, board.clock()))

        return {
            "os": Module(getenv=lambda name, default=None: board.settings.get(name, default)),
            "time": self.time,
            "rtc": Module(RTC=RTC),
            "wifi": Module(radio=self.radio),
            "socketpool": Module(SocketPool=lambda radio: "pool"),
            "adafruit_ntp": Module(NTP=NTP),
            "usyslog": Module(UDPClient=UDPClient),
        }


class Template:
    """The template's code.py, loaded without starting its event loop."""

    def __init__(self, name="template", **settings):
        self.board = Board(settings)
        self.names = {"__name__": name, "print": self._print}
        with open(TEMPLATE) as file:
            source = file.read()
        fakes = self.board.modules()
        real = {module: sys.modules.get(module) for module in fakes}
        sys.modules.update(fakes)
        try:
            exec(source, self.names)
        finally:
            for module in real:
                if real[module] is None:
                    del sys.modules[module]
                else:
                    sys.modules[module] = real[module]

    def _print(self, *values):
        self.board.printed.append(" ".join([str(value) for value in values]))

    def __getattr__(self, name):
        try:
            return self.names[name]
        except KeyError:
            raise AttributeError(name) from None

    def run(self, task, sleeps=1):
        """Runs one task until it has slept this many times. Sleeping takes no real time."""
        board = self.board
        limit = len(board.sleeps) + sleeps

        async def sleep(seconds):
            board.sleeps.append(seconds)
            board.utc += seconds
            board.time.rtc += seconds
            if len(board.sleeps) >= limit:
                raise Stop

        real = self.names["asyncio"]
        self.names["asyncio"] = Module(sleep=sleep)
        try:
            task().send(None)
        except (Stop, StopIteration):
            pass
        finally:
            self.names["asyncio"] = real
        return board.sleeps[limit - sleeps :]
