# CircuitPython Program Templates

[![CI](https://github.com/ageagainstthemachine/CircuitPython-Program-Templates/actions/workflows/ci.yml/badge.svg)](https://github.com/ageagainstthemachine/CircuitPython-Program-Templates/actions/workflows/ci.yml)

Starting points for CircuitPython projects. Copy a template to your board, change a settings file, and add your own code to a program that already handles Wi-Fi, time and logging.

## Templates

| Template | What it does |
| --- | --- |
| [Async-Basic-Template](Async-Basic-Template) | Runs several tasks at once with `asyncio`, with settings, console logging and automatic restart of tasks that fail. Works on boards without Wi-Fi. |
| [Async-WiFi-NTP-DST-Template](Async-WiFi-NTP-DST-Template) | Runs several tasks at once with `asyncio`. Stays connected to Wi-Fi, keeps the clock right (including daylight saving time), and logs to the console and a syslog server. Includes everything in the basic template. |

In the Wi-Fi template, each feature can be turned off in `settings.toml`. The libraries for features that are off are not loaded, which saves memory.

## Quick start

You need a board running CircuitPython 9 or later. These steps are for the Wi-Fi template. For the basic one, skip step 3.

1. Download the template's zip file from the [latest release](https://github.com/ageagainstthemachine/CircuitPython-Program-Templates/releases/latest). It includes the libraries.
2. Unpack it and copy everything inside to your `CIRCUITPY` drive. This replaces the `code.py` and `settings.toml` that are there.
3. In `settings.toml`, set `SSID` and `PSK` to your Wi-Fi name and password, and `NTP_OFFSET` to your time zone.
4. Open the serial console. You should see something like this:

   ```text
   Wi-Fi connected: 192.168.1.50
   NTP: Initializing client...
   NTP: Client initialized.
   NTP: Fetching time...
   NTP: Time synced successfully: 2026-07-01 09:30:00 (UTC offset: -7)
   Hello from dummy_task!
   ```

[Getting started](docs/getting-started.md) explains each step, and how to install from the source code instead.

## Documentation

- [Getting started](docs/getting-started.md): install the template and see it run
- [Settings](docs/settings.md): every setting, time zones and daylight saving time
- [Adding your own tasks](docs/adding-tasks.md): turn the template into your project
- [How it works](docs/how-it-works.md): what happens at startup and when something fails
- [Troubleshooting](docs/troubleshooting.md): common problems and questions
- [Contributing](CONTRIBUTING.md): run the tests, propose changes, add a template
- [Changelog](CHANGELOG.md)

## Supported boards

The original Wi-Fi template was tested on the Raspberry Pi Pico W and Pico 2 W. Other boards with CircuitPython's built-in `wifi` module should work too. The basic template also works without Wi-Fi, for example on the Raspberry Pi Pico. If you try one, please [open an issue](https://github.com/ageagainstthemachine/CircuitPython-Program-Templates/issues) to say how it went.

Every change is compiled for CircuitPython 9, 10 and 11, and tested in CircuitPython 11 on a PC with simulated Wi-Fi. These tests do not use a physical board.

## License

[GPL-3.0](LICENSE). Provided as is, without any warranty.
