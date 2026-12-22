import ast
import calendar
import functools
import re
import textwrap
import time
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import portable_checks
import pytest
from fakes import BASIC_TEMPLATE, WIFI_TEMPLATE, FakeTime, Template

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


YEARS = range(2024, 2037)


def rules(start, end, start_nth="last", end_nth="last"):
    return {
        "DST_MODE": "static",
        "DST_START": f"{start_nth} Sunday of {start}",
        "DST_END": f"{end_nth} Sunday of {end}",
    }


@pytest.mark.parametrize(
    "zone, years, settings",
    [
        ("America/Los_Angeles", YEARS, {"NTP_OFFSET": "-8"}),
        ("America/St_Johns", YEARS, {"NTP_OFFSET": "-3.5"}),
        ("Europe/London", YEARS, {"NTP_OFFSET": "0", **rules("March 01:00", "October 02:00")}),
        ("Europe/Berlin", YEARS, {"NTP_OFFSET": "1", **rules("March 02:00", "October 03:00")}),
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
            "Australia/Sydney",
            YEARS,
            {"NTP_OFFSET": "10", **rules("October 02:00", "April 03:00", "first", "first")},
        ),
        (
            "Pacific/Auckland",
            YEARS,
            {"NTP_OFFSET": "12", **rules("September 02:00", "April 03:00", "last", "first")},
        ),
        (
            "Australia/Lord_Howe",  # DST adds only half an hour
            YEARS,
            {
                "NTP_OFFSET": "10.5",
                "DST_OFFSET": "0.5",
                **rules("October 02:00", "April 02:00", "first", "first"),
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
        # Whole local years, because fixed dates are only right for their own year.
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
    used = {name for name in used if not name.startswith("CIRCUITPY_")}  # CircuitPython's own
    assert used == set(settings)


def test_versions_match():
    version = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]["version"]
    assert re.search(
        rf"^## {re.escape(version)} ", (ROOT / "CHANGELOG.md").read_text("utf-8"), re.M
    )
    for template in TEMPLATES:
        assert f'\n__version__ = "{version}"' in (template / "code.py").read_text("utf-8")


def test_shared_code_is_the_same():
    """Both templates contain these. A fix in one must also be made in the other."""

    def functions(folder):
        code = (ROOT / folder / "code.py").read_text("utf-8")
        return {
            node.name: ast.unparse(node) for node in ast.parse(code).body if hasattr(node, "name")
        }

    basic, wifi = functions(BASIC_TEMPLATE), functions(WIFI_TEMPLATE)
    shared = set(basic) & set(wifi) - {"Config", "structured_log", "dummy_task", "main"}
    assert shared >= {"get_text", "get_flag", "get_number", "monitor_memory", "keep_running"}
    for name in shared:
        assert basic[name] == wifi[name], name


def test_every_setting_is_documented():
    documented = re.findall(
        r"^\| `([A-Z_]+)` \|", (ROOT / "docs/settings.md").read_text("utf-8"), re.M
    )
    for template in TEMPLATES:
        settings = tomllib.loads((template / "settings.toml").read_text("utf-8"))
        assert set(settings) <= set(documented)


DOCS = [ROOT / "README.md", ROOT / "CONTRIBUTING.md", *sorted((ROOT / "docs").glob("*.md"))]


def anchors(path):
    headings = re.findall(r"^#+ (.+)$", path.read_text("utf-8"), re.M)
    return {re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-") for heading in headings}


@pytest.mark.parametrize("doc", DOCS, ids=lambda path: path.name)
def test_docs(doc):
    text = doc.read_text("utf-8")
    for link in re.findall(r"\]\((?!https?:)([^)]+)\)", text):
        path, _, anchor = link.partition("#")
        target = (doc.parent / path) if path else doc
        assert target.exists(), link
        assert not anchor or anchor in anchors(target), link
    for code in re.findall(r"^ *```python\n(.*?)^ *```", text, re.M | re.S):
        compile(textwrap.dedent(code), str(doc), "exec")
