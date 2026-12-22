# Getting started

This guide installs the [Async-WiFi-NTP-DST-Template](../Async-WiFi-NTP-DST-Template) and gets it running.

> [!TIP]
> For a board without Wi-Fi, use [Async-Basic-Template](../Async-Basic-Template) instead. Copy everything from its release download to `CIRCUITPY` and go to [step 3](#3-watch-it-run). To install it from the source code, you only need the `asyncio` library.

## What you need

- A board with Wi-Fi that CircuitPython's built-in `wifi` module supports, such as the Raspberry Pi Pico W or Pico 2 W.
- CircuitPython 9 or later. Download it for your board from [circuitpython.org](https://circuitpython.org/downloads).
- A 2.4 GHz Wi-Fi network. The Pico W and Pico 2 W cannot use 5 GHz.

When CircuitPython is installed, the board appears on your computer as a drive named `CIRCUITPY`.

> [!WARNING]
> The steps below replace `code.py` and `settings.toml` on the drive. Back them up first if you want to keep them.

## 1. Copy the template and libraries

Download `Async-WiFi-NTP-DST-Template` from the [latest release](https://github.com/ageagainstthemachine/CircuitPython-Program-Templates/releases/latest). The same zip file works for CircuitPython 9, 10 and 11. Unpack it and copy everything inside to the top level of `CIRCUITPY`.

The drive should now look like this:

```text
CIRCUITPY
├── code.py
├── settings.toml
└── lib
    ├── asyncio
    ├── adafruit_ntp.mpy
    ├── adafruit_ticks.mpy
    └── usyslog.py
```

The two license files are only needed if you pass the program on.

Now go to [step 2](#2-change-the-settings). The rest of this step is only for installing without the release download.

### Installing from the source code

Copy `code.py` and `settings.toml` from this repository's `Async-WiFi-NTP-DST-Template` folder to `CIRCUITPY`, then install the libraries:

| Library | Needed for |
| --- | --- |
| `asyncio` and `adafruit_ticks` | Always |
| `adafruit_ntp` | Setting the clock (`NTP_ENABLED`) |
| [`usyslog`](https://github.com/ageagainstthemachine/circuitpython-usyslog) | Logging to a syslog server (`SYSLOG_SERVER_ENABLED`) |

Everything else the template uses is built into CircuitPython.

**With circup.** [circup](https://github.com/adafruit/circup) is Adafruit's library installer. It also installs `adafruit_ticks`, which `asyncio` needs:

```sh
pip install circup
circup install asyncio adafruit_ntp
```

**By hand.** Download the [library bundle](https://circuitpython.org/libraries) for your version of CircuitPython. From its `lib` folder, copy the `asyncio` folder, `adafruit_ticks.mpy` and `adafruit_ntp.mpy` to `CIRCUITPY/lib`.

**For syslog.** Download `usyslog.py` from its [latest release](https://github.com/ageagainstthemachine/circuitpython-usyslog/releases/latest) and copy it to `CIRCUITPY/lib`.

## 2. Change the settings

Open `settings.toml` on the drive in a text editor and set at least these:

```toml
SSID = "Your_SSID"
PSK = "Your_PSK"
NTP_OFFSET = "-8"
```

`NTP_OFFSET` is your time zone's *standard* time, in hours from UTC. If your area does not use daylight saving time, set `DST_ENABLED = "FALSE"`. If it does but is not in the US or Canada, see [Daylight saving time](settings.md#daylight-saving-time).

> [!CAUTION]
> `settings.toml` holds your Wi-Fi password as plain text. Do not commit your own copy to a public repository.

## 3. Watch it run

Open the serial console, for example with the [online editor](https://code.circuitpython.org/). [Adafruit's guide](https://learn.adafruit.com/welcome-to-circuitpython/kattni-connecting-to-the-serial-console) explains other ways. Press Ctrl+D to restart the program.

You should see the Wi-Fi connection, the time sync, and then `Hello from dummy_task!` every 10 seconds. If not, see [Troubleshooting](troubleshooting.md).

## Next

Replace the example task with your own: [Adding your own tasks](adding-tasks.md).
