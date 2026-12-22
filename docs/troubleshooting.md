# Troubleshooting

First, open the [serial console](getting-started.md#3-watch-it-run) and press Ctrl+D to restart the program. Most problems show a message there.

## Nothing appears on the console

Check that `CONSOLE_LOG_ENABLED` is `"TRUE"` in the `settings.toml` on the board. Errors that stop a task are shown even when it is off.

## Messages and what they mean

| Message | What to do |
| --- | --- |
| `ImportError: no module named 'asyncio'` (or another name) | [Install the library](getting-started.md#1-copy-the-template-and-libraries). |
| `ValueError: incompatible .mpy file` | The library is for another version of CircuitPython. Install the one for yours. |
| `Wi-Fi connection failed: No network with that ssid` | Check `SSID`, including upper and lower case. Make sure the network has 2.4 GHz turned on. |
| `Wi-Fi connection failed: Authentication failure` | Check `PSK`. |
| `Wi-Fi connection failed: Unknown failure` | Often a weak signal. It tries again by itself. |
| `Wi-Fi connection failed:` followed by something about `password` | `PSK` must be 8 to 63 characters, or blank for an open network. |
| `NTP: Error syncing time` | The time server did not answer. It tries again after a minute. If it keeps failing, your network may block NTP (UDP port 123). Try your router's address as `NTP_SERVER`. |
| `NTP: Skipped` or `Syslog: Skipped` | Turn on `WIFI_ENABLED`. For syslog, also set `SYSLOG_SERVER`. |
| `settings.toml: ... using ...` | The named setting is not valid, so the default is used. See [Settings](settings.md). |
| `Watchdog: Cannot start` | The board has no watchdog, or `WATCHDOG_TIMEOUT` is too long for it. |
| `Wi-Fi: Cannot use DEVICE_HOSTNAME` | Use only letters, digits and dashes. |
| `Task failed, restarting in 10 seconds` | The error above it shows the line in `code.py` that failed. |
| `MemoryError` | See [Running out of memory](#running-out-of-memory). |

## The time is wrong

- **By a whole number of hours:** check `NTP_OFFSET`. It must be your *standard* time, without daylight saving time.
- **By one hour, for part of the year:** check the [daylight saving time settings](settings.md#daylight-saving-time). Fixed dates usually need updating every year. Rules such as `last Sunday of March 02:00` do not.
- **The year is 2000:** the clock has not been set yet. Look for an NTP message on the console.

## The board keeps restarting

If `WATCHDOG_ENABLED` is on, some part of the program takes longer than `WATCHDOG_TIMEOUT`. Press Ctrl+C in the serial console to stop the program, turn the watchdog off, and see [Watchdog](settings.md#watchdog).

## The board does not reconnect right away

After a long time without Wi-Fi it only tries every 5 minutes. Press Ctrl+D in the serial console, or reset the board, to try immediately.

## Syslog messages do not arrive

- `usyslog.py` must be in `CIRCUITPY/lib`, and `SYSLOG_SERVER_ENABLED` must be `"TRUE"`.
- The server must accept UDP messages on `SYSLOG_PORT` from other devices. Many only accept local ones until configured. Check its firewall too.
- Messages from before Wi-Fi connects are not sent.

## Running out of memory

- Turn off features you do not use.
- Use `.mpy` libraries instead of `.py`. They need less memory to load.
- Set `MEMORY_MONITORING = "TRUE"` to see which part uses the most.

## Questions

**Can I use it without Wi-Fi?** Yes. Use [Async-Basic-Template](../Async-Basic-Template), or set `WIFI_ENABLED` and `NTP_ENABLED` to `"FALSE"` in the other one.

**Does it work with an ESP32 as a Wi-Fi add-on (AirLift)?** Not as it is. The template uses the built-in `wifi` module, and those boards need `adafruit_esp32spi`.

**How do I update to a newer version?** The template becomes part of your own program, so there is no automatic update. Read the [changelog](../CHANGELOG.md) and copy over the changes you want. Keep your own `settings.toml`, and add any new settings to it.

**Can I use it in a commercial or closed-source project?** The template is licensed under [GPL-3.0](../LICENSE). If you distribute a program based on it, you must offer the source code under the same license.

## Still stuck?

[Open an issue](https://github.com/ageagainstthemachine/CircuitPython-Program-Templates/issues/new/choose). Remove your Wi-Fi password from anything you paste.
