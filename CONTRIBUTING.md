# Contributing

Bug reports, fixes, ideas and new templates are welcome. For a larger change, please open an issue first.

## Run the checks

Install [uv](https://docs.astral.sh/uv/), then:

```sh
uv run ruff check .
uv run pytest
```

You do not need a board. The tests load a template's `code.py` with a simulated clock, Wi-Fi, time server and syslog server, all in [`tests/fakes.py`](tests/fakes.py).

For each pull request, [CI](.github/workflows/ci.yml) also compiles the templates for CircuitPython 9, 10 and 11, and runs [`tests/portable_checks.py`](tests/portable_checks.py) in CircuitPython itself. Code in that file and `fakes.py` can only use features that CircuitPython has.

The simulation cannot show problems with real hardware. If you can, try your change on a board and mention which one in the pull request.

## Make a change

1. Create a branch from `main`.
2. Make the change. For a bug, add a check that fails without the fix.
3. If you add or change a setting, update `settings.toml` and [docs/settings.md](docs/settings.md). A test checks that they match the code.
4. If users will notice the change, add a line to [CHANGELOG.md](CHANGELOG.md) under "Unreleased". Add that heading at the top if it is missing.
5. Open a pull request. It can be merged when "CI passed" is green.

Maintainers: see [Releasing](docs/releasing.md).

## Style

Templates are meant to be read and changed by beginners:

- Keep everything in one `code.py`. Functions that templates share must stay the same in all of them, which a test checks.
- Comment on why something is done, not only what.
- Load a library only if its feature is turned on.
- A problem with the network or a setting must not stop the program.

## Add a template

Create a folder whose name ends in `-Template`, with:

- `code.py`, containing the current `__version__`
- `settings.toml`
- `libraries.txt`, naming the libraries to include in its download

CI finds it by that name. Add checks for its behavior to `tests/portable_checks.py`. Then add it to the table in the [README](README.md).
