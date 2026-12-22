# How it works

This describes the Wi-Fi template. The [basic template](../Async-Basic-Template/code.py) works the same way, without Wi-Fi, time, syslog and the watchdog.

Everything is in one file, [`code.py`](../Async-WiFi-NTP-DST-Template/code.py), so that it is easy to copy and change. From top to bottom:

| Part | What it does |
| --- | --- |
| Reading settings | `get_text`, `get_flag`, `get_number` and `get_date` read `settings.toml` and check the values. |
| `Config` | Holds every setting. |
| Logging | `structured_log()` writes to the console and syslog. `monitor_memory()` logs free memory. |
| Watchdog | `watchdog_task()` keeps the watchdog from resetting the board. `WatchdogPaused` pauses it for slow calls. |
| Wi-Fi | `wifi_connect_task()` connects, and reconnects when the connection is lost. |
| Time | `ntp_time_sync_task()` sets the clock. `is_dst()` decides whether daylight saving time applies. |
| Example task | `dummy_task()` logs a message every 10 seconds. |
| `main()` | Starts the tasks. |

## At startup

1. The settings are read. Only the libraries for features that are turned on are loaded.
2. `main()` starts the tasks. Wi-Fi comes first, so the first connection attempt is made before anything else runs.
3. When Wi-Fi is up, the syslog client is created and the clock is set.

## While running

| What | How often |
| --- | --- |
| Check the Wi-Fi connection | Every 60 seconds. If it is down, try again after 10 seconds, then wait twice as long after each failure, up to 5 minutes. |
| Set the clock | Every `NTP_SYNC_INTERVAL` seconds, and at the moment daylight saving time starts or ends. |

## When something fails

| Problem | What happens |
| --- | --- |
| Wi-Fi is unavailable, or the password is wrong | The error is logged and it tries again. Other tasks keep running. |
| The time server does not answer | It tries again after `NTP_RETRY_INTERVAL` seconds. The clock keeps its current time. |
| The syslog server's name cannot be looked up | It tries again at the next Wi-Fi check. |
| A syslog message cannot be sent | The message is lost. Syslog uses UDP, so a message can also be lost without any error. |
| A task raises an error | The error is printed and the task starts again after 10 seconds. |
| A task never lets the others run | The board resets, if `WATCHDOG_ENABLED` is on. Otherwise it stays stuck. |
| A setting is invalid | A warning is printed and the default is used. |
| A library is missing | The program stops with an `ImportError` that names it. |

## The clock

The template sets the board's clock to *local* time, because CircuitPython has no time zones. For each sync it gets the time in UTC, adds `NTP_OFFSET`, and adds `DST_OFFSET` if daylight saving time applies.

When clocks go back, one hour happens twice. `time.localtime()` cannot tell the two apart.
