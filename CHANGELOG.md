# Changelog

## 1.1.0 - 2026-12-22

### Added
- `Async-Basic-Template`, a smaller template for boards without Wi-Fi.
- Daylight saving time rules that work every year, such as `DST_START = "last Sunday of March 02:00"`.
- An optional watchdog that resets the board if the program gets stuck. Off by default, and not yet tested on a physical board.
- `DEVICE_HOSTNAME` is also the device's name on the network.
- `CIRCUITPY_WIFI_SSID` and `CIRCUITPY_WIFI_PASSWORD` are used when `SSID` is blank.

### Changed
- While Wi-Fi stays unavailable, the time between attempts grows from 10 seconds to 5 minutes, so other tasks are interrupted less often.

## 1.0.0 - 2026-12-22

### Added
- A download with the template and all its libraries, for CircuitPython 9, 10 and 11.
- Time zones with fractions of an hour, such as `NTP_OFFSET = "5.5"`.
- `NTP_RETRY_INTERVAL`: how long to wait after a failed time sync. Default 60 seconds.
- `keep_running()` restarts a task that fails, and always prints its error.
- Syslog severity levels: `LOG_DEBUG`, `LOG_INFO`, `LOG_WARNING` and `LOG_ERROR`.
- Guides for installing, settings, adding tasks and troubleshooting.
- Tests and CI against CircuitPython 9.x, 10.x and 11.x.

### Changed
- Console logging is on by default in `settings.toml`.
- `DST_END` is the time clocks show just before they go back. Before, it was read as standard time.
- Invalid settings print a warning and use the default instead of stopping the program.

### Fixed
- The clock was never set when daylight saving time was off.
- Daylight saving time ended an hour late, and never applied in the southern hemisphere.
- The clock could be wrong for up to an hour after daylight saving time started or ended.
- A failed time sync was not retried for an hour.
- Losing Wi-Fi while syslog was on stopped the program.
- A hostname as `SYSLOG_SERVER` could stop the program at startup.
- Syslog messages sent before the first time sync had wrong timestamps.
- An invalid Wi-Fi password stopped the program.
- An error in one task stopped all of them, often without any message.
- Blank or unquoted settings stopped the program.

## 20250417a

- First version: Wi-Fi, NTP with daylight saving time, console and syslog logging, memory monitoring. Not published as a release.
