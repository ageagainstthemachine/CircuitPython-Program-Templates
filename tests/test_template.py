import calendar
import re
import time
import tomllib
from pathlib import Path

import portable_checks
import pytest
from fakes import FakeTime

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


@pytest.mark.parametrize("template", TEMPLATES, ids=lambda path: path.name)
def test_settings_file_matches_the_code(template):
    """Every setting the code reads is in settings.toml, and the other way round."""
    settings = tomllib.loads((template / "settings.toml").read_text("utf-8"))
    code = (template / "code.py").read_text("utf-8")
    used = set(re.findall(r'(?:getenv|get_\w+)\("([A-Z_]+)"', code))
    assert used == set(settings)
