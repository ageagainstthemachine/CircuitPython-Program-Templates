# Settings

These are the settings of [Async-WiFi-NTP-DST-Template](../Async-WiFi-NTP-DST-Template). The [basic template](#basic-template) has only a few.

The template reads its settings from `settings.toml` on the `CIRCUITPY` drive when it starts. After a change, press Ctrl+D in the serial console to restart the program.

- On/off settings accept `TRUE` or `FALSE` (also `1`/`0`, `yes`/`no` and `on`/`off`), in upper or lower case.
- Keep the quotes around every value. CircuitPython 9 cannot read some values without them.
- A missing or blank setting uses the default below. So does an invalid one, with a warning on the console.

The "Default" column is the value used when a setting is missing. The `settings.toml` that comes with the template sets some of them differently.

## Wi-Fi

| Setting | Default | Meaning |
| --- | --- | --- |
| `WIFI_ENABLED` | `FALSE` | Connect to Wi-Fi. NTP and syslog need this. |
| `SSID` | blank | Network name. |
| `PSK` | blank | Network password, at least 8 characters. Leave blank for an open network. |
| `DEVICE_HOSTNAME` | blank | This device's name on the network and in syslog messages. Use only letters, digits and dashes. |

If you use CircuitPython's web workflow, `CIRCUITPY_WIFI_SSID` and `CIRCUITPY_WIFI_PASSWORD` are already set. Leave `SSID` blank to use those.

## Time

| Setting | Default | Meaning |
| --- | --- | --- |
| `NTP_ENABLED` | `FALSE` | Set the clock from the internet. |
| `NTP_OFFSET` | `-8` | Time zone, in hours from UTC, without daylight saving time. Fractions work, such as `5.5`. |
| `NTP_SYNC_INTERVAL` | `3600` | Seconds between syncs. |
| `NTP_RETRY_INTERVAL` | `60` | Seconds to wait after a failed sync. |
| `NTP_SERVER` | blank | Time server. Blank uses the `adafruit_ntp` library's own servers. |

Some values for `NTP_OFFSET`:

| Place | `NTP_OFFSET` |
| --- | --- |
| Los Angeles | `-8` |
| New York | `-5` |
| London | `0` |
| Berlin | `1` |
| India | `5.5` |
| Sydney | `10` |

## Daylight saving time

| Setting | Default | Meaning |
| --- | --- | --- |
| `DST_ENABLED` | `FALSE` | Adjust the clock for daylight saving time. |
| `DST_MODE` | `dynamic` | `dynamic` for US rules, `static` for your own dates. |
| `DST_OFFSET` | `1` | Hours added during daylight saving time. |
| `DST_START` | `03-14 02:00` | When it starts. Used only in static mode. |
| `DST_END` | `11-07 02:00` | When it ends. Used only in static mode. |

**US and most of Canada:** use `dynamic`. The second Sunday in March to the first Sunday in November, at 2:00.

**Everywhere else:** use `static`, and describe when clocks change in one of these ways:

- **A rule that works every year**, such as `last Sunday of March 02:00`. The first word can be `first`, `second`, `third`, `fourth` or `last`. Write the day and month in full, in English.
- **A date**, as `MM-DD HH:MM`, such as `03-29 02:00`. Update it each year if the date changes.

Use the time that clocks show just *before* they change. Rules for some places:

| Place | `NTP_OFFSET` | `DST_START` | `DST_END` |
| --- | --- | --- | --- |
| UK, Ireland, Portugal | `0` | `last Sunday of March 01:00` | `last Sunday of October 02:00` |
| Central Europe | `1` | `last Sunday of March 02:00` | `last Sunday of October 03:00` |
| Eastern Europe | `2` | `last Sunday of March 03:00` | `last Sunday of October 04:00` |
| Sydney, Melbourne | `10` | `first Sunday of October 02:00` | `first Sunday of April 03:00` |
| New Zealand | `12` | `last Sunday of September 02:00` | `first Sunday of April 03:00` |

For example, Central Europe:

```toml
NTP_OFFSET = "1"
DST_ENABLED = "TRUE"
DST_MODE = "static"
DST_START = "last Sunday of March 02:00"
DST_END = "last Sunday of October 03:00"
```

In the southern hemisphere, the start is later in the year than the end. Governments sometimes change these rules, so check them if the time is off by an hour.

## Logging

| Setting | Default | Meaning |
| --- | --- | --- |
| `CONSOLE_LOG_ENABLED` | `FALSE` | Show log messages on the serial console. |
| `MEMORY_MONITORING` | `FALSE` | Log how much memory is free. |
| `SYSLOG_SERVER_ENABLED` | `FALSE` | Send log messages to a syslog server. Needs the `usyslog` library. |
| `SYSLOG_SERVER` | blank | The server's IP address or hostname. |
| `SYSLOG_PORT` | `514` | The server's UDP port. |
| `SYSLOG_TIMESTAMP_ENABLED` | `TRUE` | Add the time to syslog messages. When NTP is on, it is left out until the clock has been set. |

Syslog messages are sent unencrypted, so anyone on the network can read them.

## Watchdog

| Setting | Default | Meaning |
| --- | --- | --- |
| `WATCHDOG_ENABLED` | `FALSE` | Reset the board if the program gets stuck. |
| `WATCHDOG_TIMEOUT` | `8` | Seconds before the reset. At most 8 on Raspberry Pi Pico boards. |

This is for devices that run unattended. If a task never lets the others run, for example in a loop without `await`, the board resets and starts again.

> [!IMPORTANT]
> The watchdog has only been tested in simulation, not on a physical board. Try it on yours before relying on it.

- Turn it on when your program is finished. While you are still changing it, a mistake could reset the board again and again. Pressing Ctrl+C in the serial console stops the program and the watchdog.
- Every step between two `await`s must take less time than the timeout. If one takes longer, put it inside `with WatchdogPaused():`.
- It is paused while connecting to Wi-Fi, fetching the time and looking up the syslog server, because these can take longer than 8 seconds. It cannot help if the board gets stuck there.
- **ESP32 boards** start in safe mode after a watchdog reset and do not run `code.py`. To start the program again, add a file named `safemode.py` to `CIRCUITPY`:

  ```python
  import microcontroller
  import supervisor

  if supervisor.runtime.safe_mode_reason == supervisor.SafeModeReason.WATCHDOG:
      microcontroller.reset()
  ```

## Basic template

[Async-Basic-Template](../Async-Basic-Template) has `CONSOLE_LOG_ENABLED` and `MEMORY_MONITORING`, which work as described above, and one more as an example:

| Setting | Default | Meaning |
| --- | --- | --- |
| `DUMMY_INTERVAL` | `10` | Seconds between messages of the example task. |
