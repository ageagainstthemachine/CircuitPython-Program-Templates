import calendar
import functools
import re
import time
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import portable_checks
import pytest
from fakes import FakeTime, Template

ROOT = Path(__file__).parent.parent
TEMPLATES = sorted(ROOT.glob("*-Template"))


@pytest.fixture(autouse=True)
def in_repo_root(monkeypatch):
    monkeypatch.chdir(ROOT)


@pytest.mark.parametrize("name, check", portable_checks.CHECKS)
def test_portable(name, check):
    check()


def test_fake_clock_is_correct():
    fake = FakeTime()
    for seconds in range(calendar.timegm((2000, 1, 1, 0, 0, 0)), 2**32, 86400 * 5 + 12345):
        assert tuple(fake.localtime(seconds)[:8]) == tuple(time.gmtime(seconds)[:8])
        assert fake.mktime(fake.localtime(seconds)) == seconds


@pytest.mark.parametrize(
    "zone, years, settings",
    [
        ("America/Los_Angeles", range(2024, 2037), {"NTP_OFFSET": "-8"}),
        ("America/St_Johns", range(2024, 2037), {"NTP_OFFSET": "-3.5"}),
        (
            "Europe/Berlin",
            [2026],
            {
                "NTP_OFFSET": "1",
                "DST_MODE": "static",
                "DST_START": "03-29 02:00",
                "DST_END": "10-25 03:00",
            },
        ),
        (
            "Australia/Lord_Howe",  # DST adds only half an hour
            [2026],
            {
                "NTP_OFFSET": "10.5",
                "DST_OFFSET": "0.5",
                "DST_MODE": "static",
                "DST_START": "10-04 02:00",
                "DST_END": "04-05 02:00",
            },
        ),
    ],
)
def test_offsets_match_the_time_zone_database(zone, years, settings):
    """Compares every half hour of the given years with the official rules."""
    template = Template(DST_ENABLED="TRUE", **settings)
    config = template.Config
    # The dates are the same for a whole year, so do not recalculate them every half hour.
    template.names["get_dst_bounds"] = functools.cache(template.get_dst_bounds)
    tz = ZoneInfo(zone)
    for year in years:
        # Whole local years, because static dates are only right for their own year.
        first = int(datetime(year, 1, 1, tzinfo=tz).timestamp())
        last = int(datetime(year + 1, 1, 1, tzinfo=tz).timestamp())
        for utc in range(first, last, 1800):
            dst = template.is_dst(utc + int(config.NTP_OFFSET * 3600))
            offset = config.NTP_OFFSET + (config.DST_OFFSET if dst else 0)
            moment = datetime.fromtimestamp(utc, UTC)
            assert offset * 3600 == moment.astimezone(tz).utcoffset().total_seconds(), moment


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda path: path.name)
def test_settings_file_matches_the_code(template):
    """Every setting the code reads is in settings.toml, and the other way round."""
    settings = tomllib.loads((template / "settings.toml").read_text("utf-8"))
    code = (template / "code.py").read_text("utf-8")
    used = set(re.findall(r'(?:getenv|get_\w+)\("([A-Z_]+)"', code))
    assert used == set(settings)
