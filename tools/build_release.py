"""Builds the release downloads: one zip per template.

Each zip holds everything to copy to the CIRCUITPY drive, including the libraries named
in the template's libraries.txt. Usage:  uv run python tools/build_release.py
"""

import hashlib
import re
import sys
import tomllib
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
CACHE = DIST / "cache"

# To update: change the date or version, then the checksums. GitHub shows a file's
# SHA-256 checksum on its release page.
BUNDLE = "20261222"
BUNDLE_URL = (
    "https://github.com/adafruit/Adafruit_CircuitPython_Bundle/releases/download/"
    "{date}/adafruit-circuitpython-bundle-{major}.x-mpy-{date}.zip"
)
BUNDLE_SHA256 = {
    "9": "fed60657bbee27b2082ed57e33a79330b6a83673dfc7a2daa04e7ba69d2a31f1",
    "10": "ea34ba5dbb720d0c440109f37f03670e997f5884a52c53a793716258c47b2ee9",
    "11": "82b52c4409d8b63f3fdb90478af3a1806c40a651f6c882765aa74c367974dd97",
}
USYSLOG_URL = (
    "https://github.com/ageagainstthemachine/circuitpython-usyslog/releases/download/"
    "1.0.0/usyslog.py"
)
USYSLOG_SHA256 = "9cbb8255f76bfdd7f388307393c5b6b463069e715a22ced361427da2e10162c6"


def download(url, sha256):
    """Returns the path of a downloaded file, after checking its contents."""
    path = CACHE / f"{sha256[:12]}-{url.rsplit('/', 1)[1]}"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=60) as response:
            path.write_bytes(response.read())
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != sha256:
        path.unlink()
        sys.exit(f"{url}\n  has checksum {actual}\n  expected     {sha256}")
    return path


def libraries(template, major):
    """Returns {path in the zip: contents} for the libraries a template needs."""
    wanted = [
        line.strip()
        for line in (template / "libraries.txt").read_text("utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]
    bundle_path = download(BUNDLE_URL.format(date=BUNDLE, major=major), BUNDLE_SHA256[major])
    files = {}
    with zipfile.ZipFile(bundle_path) as bundle:
        for name in wanted:
            if name == "usyslog":  # not in Adafruit's bundle
                files["lib/usyslog.py"] = download(USYSLOG_URL, USYSLOG_SHA256).read_bytes()
                continue
            pattern = re.compile(rf"[^/]+/(lib/{re.escape(name)}(?:\.mpy|/[^/]+\.mpy))")
            found = {
                match[1]: bundle.read(match[0])
                for match in map(pattern.fullmatch, bundle.namelist())
                if match
            }
            if not found:
                sys.exit(f"{name} is not in the library bundle for CircuitPython {major}")
            files.update(found)
    return files


def build(template, version):
    # CircuitPython 9, 10 and 11 use the same library format, so one zip fits all.
    oldest, *newer = BUNDLE_SHA256
    library_files = libraries(template, oldest)
    for major in newer:
        if libraries(template, major) != library_files:
            sys.exit(f"The libraries for CircuitPython {oldest} and {major} are not the same")

    files = {
        name: (template / name).read_bytes().replace(b"\r\n", b"\n")
        for name in ("code.py", "settings.toml")
    }
    for name in ("LICENSE", "THIRD-PARTY-LICENSES.txt"):
        files[name] = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
    files.update(library_files)

    path = DIST / f"{template.name}-{version}.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(files):
            # A fixed date, so that the same sources always give the same zip.
            info = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, files[name])
    return path


def main():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]
    DIST.mkdir(exist_ok=True)
    for old in DIST.glob("*.zip"):
        old.unlink()
    for template in sorted(ROOT.glob("*-Template")):
        path = build(template, project["version"])
        print(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}")


if __name__ == "__main__":
    main()
