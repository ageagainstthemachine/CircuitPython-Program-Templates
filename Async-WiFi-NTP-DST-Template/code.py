# CircuitPython Template Program
# https://github.com/ageagainstthemachine/CircuitPython-Program-Templates
#
# This template demonstrates how to:
#   1) Conditionally connect to Wi-Fi
#   2) Synchronize time with an NTP server using a hybrid DST approach
#   3) Log messages both to the console and (optionally) to a remote Syslog server
#
# The template uses a central "Config" class to load configuration values from
# settings.toml. Each section is thoroughly commented to aid in understanding.

################################################################################
#  Libraries & Modules
################################################################################
import os            # Used to read environment variables (from settings.toml)
import gc            # Garbage collection module (for memory monitoring)
import asyncio       # Asynchronous programming library for tasks
import rtc           # For the internal RTC
import time          # Ensure time functions are available
import traceback     # Shows where an error happened

__version__ = "1.0.0"  # Version of the template this program is based on

################################################################################
#  Reading Settings
################################################################################
# These helpers accept a value with or without quotes. An invalid value is replaced by
# its default, with a warning on the console, so that a typo cannot stop the program.

def setting_warning(name, problem, default):
    """Prints a warning. Always shown, because logging is not set up yet."""
    print("settings.toml: " + name + " " + problem + ", using " + repr(default))

def get_text(name, default=""):
    """Returns a setting as text, or the default if it is missing or blank."""
    try:
        value = os.getenv(name)
    except ValueError: # CircuitPython 9 raises this for a value it cannot read
        setting_warning(name, "cannot be read", default)
        return default
    if value is None or value == "":
        return default
    return str(value) # CircuitPython 9 and 10 return unquoted numbers as int

def get_flag(name, default=False):
    """Returns a setting as True or False."""
    value = get_text(name).strip().lower()
    if value in ("true", "1", "yes", "on"):
        return True
    if value in ("false", "0", "no", "off"):
        return False
    if value:
        setting_warning(name, "should be TRUE or FALSE", default)
    return default

def get_number(name, default, minimum=None, maximum=None, whole=True):
    """Returns a setting as a number. Fractions such as 5.5 are accepted if whole is False."""
    text = get_text(name).strip()
    if not text:
        return default
    try:
        value = int(text)
    except ValueError:
        try:
            value = None if whole else float(text)
        except ValueError:
            value = None
    # "not (a <= b)" rather than "a > b", so that the float "nan" is rejected too
    if (value is None or (minimum is not None and not minimum <= value)
            or (maximum is not None and not value <= maximum)):
        setting_warning(name, "is not a valid number", default)
        return default
    return value

NTH = ("first", "second", "third", "fourth", "last")
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
MONTHS = ("january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december")

def parse_date(text):
    """
    Understands "last Sunday of March 02:00" and "03-29 02:00". Returns a tuple:
    (month, day, hour, minute), where day is either a number or a tuple for a weekday,
    such as ("last", 6). Raises ValueError for anything else.
    """
    words = text.lower().split()
    hour, minute = [int(part) for part in words[-1].split(":")]
    if len(words) == 5 and words[2] == "of":
        if words[0] not in NTH:
            raise ValueError
        month = MONTHS.index(words[3]) + 1
        day = (words[0], WEEKDAYS.index(words[1]))
    elif len(words) == 2:
        month, day = [int(part) for part in words[0].split("-")]
        if not (1 <= month <= 12 and 1 <= day <= 31):
            raise ValueError
    else:
        raise ValueError
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError
    return (month, day, hour, minute)

def get_date(name, default):
    """Returns a setting as a date that repeats every year. See parse_date()."""
    try:
        return parse_date(get_text(name, default))
    except (ValueError, IndexError):
        setting_warning(name, "is not a valid date", default)
        return parse_date(default)

################################################################################
#  Configuration Class
################################################################################
class Config:
    """
    The Config class reads settings from settings.toml and stores them as class
    attributes for easy access throughout the program.
    """

    # Network & Logging Flags (on or off)
    WIFI_ENABLED = get_flag("WIFI_ENABLED") # Enable or disable Wi-Fi (disabled by default if unset)
    NTP_ENABLED = get_flag("NTP_ENABLED") # Enable or disable NTP support (disabled by default if unset)
    SYSLOG_SERVER_ENABLED = get_flag("SYSLOG_SERVER_ENABLED") # Enable or disable syslog (disabled by default if unset)
    MEMORY_MONITORING = get_flag("MEMORY_MONITORING") # Enable or disable memory monitoring (disabled by default if unset)
    CONSOLE_LOG_ENABLED = get_flag("CONSOLE_LOG_ENABLED") # Enable or disable console logging (disabled by default if unset)
    DEVICE_HOSTNAME = get_text("DEVICE_HOSTNAME") # Device hostname (shown in syslog messages and by your router)

    # WiFi Configuration: SSID and PSK for connecting to a Wi-Fi network
    SSID = get_text("SSID") # SSID (network name)
    PSK = get_text("PSK") # PSK (pre-shared key AKA password)
    if not SSID: # Use the settings of CircuitPython's own web workflow, if there are any
        SSID = get_text("CIRCUITPY_WIFI_SSID")
        PSK = get_text("CIRCUITPY_WIFI_PASSWORD")

    # Syslog Configuration: Remote server details for syslog logging (if used) - Note: Only usyslog-circuitpython is currently supported by this framework
    SYSLOG_SERVER = get_text("SYSLOG_SERVER") # Syslog server target (hostname or IP)
    SYSLOG_PORT = get_number("SYSLOG_PORT", 514, 1, 65535) # Syslog server port
    SYSLOG_TIMESTAMP_ENABLED = get_flag("SYSLOG_TIMESTAMP_ENABLED", True) # Syslog timestamp enabled

    # NTP Configuration: Parameters to synchronize time from an NTP server
    NTP_OFFSET = get_number("NTP_OFFSET", -8, -24, 24, whole=False) # Timezone offset from UTC (in hours, such as -8 or 5.5)
    NTP_SYNC_INTERVAL = get_number("NTP_SYNC_INTERVAL", 3600, 1) # How often to sync the time (in seconds)
    NTP_RETRY_INTERVAL = get_number("NTP_RETRY_INTERVAL", 60, 1) # How long to wait after a failed sync (in seconds)
    NTP_SERVER = get_text("NTP_SERVER")  # NTP server address - if empty, the NTP library default is used

    # DST (Daylight Saving Time) Configuration: Controls how DST adjustments are applied
    DST_ENABLED = get_flag("DST_ENABLED")
    DST_MODE = get_text("DST_MODE", "dynamic").strip().lower() # "dynamic" uses the US rules; "static" uses DST_START and DST_END (non-US)
    if DST_MODE not in ("dynamic", "static"):
        setting_warning("DST_MODE", "should be dynamic or static", "dynamic")
        DST_MODE = "dynamic"
    DST_OFFSET = get_number("DST_OFFSET", 1, -24, 24, whole=False) # Additional offset during DST (typically +1 hour)
    DST_START = get_date("DST_START", "03-14 02:00") # When DST starts (used if DST_MODE is "static")
    DST_END = get_date("DST_END", "11-07 02:00") # When DST ends (used if DST_MODE is "static")

    # Watchdog Configuration: Resets the board if the program gets stuck
    WATCHDOG_ENABLED = get_flag("WATCHDOG_ENABLED")
    WATCHDOG_TIMEOUT = get_number("WATCHDOG_TIMEOUT", 8, 1) # Seconds without a sign of life before the reset

################################################################################
#  Logging & Memory Monitoring Setup
################################################################################

# Message severities, as defined by syslog
LOG_ERROR = 3
LOG_WARNING = 4
LOG_INFO = 6
LOG_DEBUG = 7

# Global variable for a syslog client (set once Wi-Fi is up, if syslog is enabled)
syslog_client = None

# Global flag to track if time synchronization was successful
time_synced = False

def structured_log(message, level=LOG_INFO, tag=None):
    """
    Logs a message to the console (if enabled via configuration) and optionally
    sends the message to a remote Syslog server if a syslog client is set up.
    """
    # Log to console if enabled.
    if Config.CONSOLE_LOG_ENABLED:
        print(message)

    # If a syslog client is available, try to send the message.
    if syslog_client:
        # Until NTP has set the clock, leave out the timestamp. The server adds its own.
        clock_is_set = time_synced or not Config.NTP_ENABLED
        try:
            syslog_client.log(level, message, tag, include_timestamp=Config.SYSLOG_TIMESTAMP_ENABLED and clock_is_set)
        except (OSError, RuntimeError):
            pass  # Ignore errors due to transient network issues


def monitor_memory(mem_tag=""):
    """
    Logs current memory usage information. This can be useful to diagnose
    memory-related issues on resource-constrained devices.
    """
    if Config.MEMORY_MONITORING:
        gc.collect()  # Trigger garbage collection to free up memory
        free_mem = gc.mem_free()      # Get amount of free memory
        used_mem = gc.mem_alloc()     # Get amount of allocated memory
        total_mem = free_mem + used_mem
        free_pct = (100 * free_mem / total_mem) if total_mem > 0 else 0
        used_pct = (100 * used_mem / total_mem) if total_mem > 0 else 0

        # Build a detailed memory usage log message
        structured_log("[Memory] " + mem_tag + " - Free=" + str(free_mem) + " (" + "{:.2f}".format(free_pct) + "%), Used=" + str(used_mem) + " (" + "{:.2f}".format(used_pct) + "%), Total=" + str(total_mem), level=LOG_DEBUG, tag="memory_status")

################################################################################
#  Conditional Watchdog Setup
################################################################################

if Config.WATCHDOG_ENABLED:
    import microcontroller # Gives access to the board's watchdog
    from watchdog import WatchDogMode

# Global flag to track if the watchdog is running
watchdog_running = False

class WatchdogPaused:
    """
    Pauses the watchdog during "with WatchdogPaused():". Use this for calls that may take
    longer than the timeout. Without it, a slow network would reset the board again and again.
    """
    def __enter__(self):
        if watchdog_running:
            microcontroller.watchdog.mode = None

    def __exit__(self, *exception):
        if watchdog_running:
            microcontroller.watchdog.mode = WatchDogMode.RESET

async def watchdog_task():
    """
    Starts the watchdog and keeps feeding it. If another task never lets this one run,
    the watchdog is not fed, and it resets the board.
    """
    global watchdog_running
    try:
        microcontroller.watchdog.timeout = Config.WATCHDOG_TIMEOUT
        microcontroller.watchdog.mode = WatchDogMode.RESET
    except Exception as e:
        # The board has no watchdog, or does not support a timeout this long
        structured_log("Watchdog: Cannot start: " + str(e), level=LOG_ERROR, tag="watchdog")
        return
    watchdog_running = True
    while True:
        microcontroller.watchdog.feed()
        await asyncio.sleep(Config.WATCHDOG_TIMEOUT / 4)

################################################################################
#  Conditional Wi-Fi Setup
################################################################################

if Config.WIFI_ENABLED:
    import wifi            # CircuitPython Wi-Fi library
    import socketpool      # Provides a socket pool for network operations

    # Create a socket pool using the current Wi-Fi radio
    pool = socketpool.SocketPool(wifi.radio)

    # Give the network this device's name, which routers show in their list of devices
    if Config.DEVICE_HOSTNAME:
        try:
            wifi.radio.hostname = Config.DEVICE_HOSTNAME
        except (AttributeError, ValueError) as e:
            # Only letters, digits, dots and dashes are allowed
            structured_log("Wi-Fi: Cannot use DEVICE_HOSTNAME: " + str(e), level=LOG_WARNING, tag="wifi_connect")

    # Conditionally import the syslog library
    if Config.SYSLOG_SERVER_ENABLED:
        import usyslog

    def syslog_connect():
        """
        Creates the syslog client, if enabled and not done yet. This needs a Wi-Fi
        connection, because SYSLOG_SERVER may be a name that has to be looked up.
        """
        global syslog_client
        if syslog_client or not Config.SYSLOG_SERVER_ENABLED or not Config.SYSLOG_SERVER:
            return
        try:
            with WatchdogPaused():
                syslog_client = usyslog.UDPClient(
                    pool=pool, # Use the previously-created pool
                    ip=Config.SYSLOG_SERVER, # Desired server (set in settings.toml file)
                    port=Config.SYSLOG_PORT, # Desired port (set in settings.toml file)
                    tag=None,  # Tag for better RFC compliance where the default tag is None, but can be overridden in each log call
                    hostname=Config.DEVICE_HOSTNAME if Config.DEVICE_HOSTNAME else None, # Hostname for better RFC compliance (set in settings.toml if desired)
                    include_timestamp=Config.SYSLOG_TIMESTAMP_ENABLED # Timestamp enable/disable for better RFC compliance (set in settings.toml if desired)
                )
        except (OSError, RuntimeError) as e:
            structured_log("Syslog: Cannot reach " + Config.SYSLOG_SERVER + ": " + str(e), level=LOG_WARNING, tag="syslog")

    def wifi_connect_sync():
        """
        Attempts once to connect to the Wi-Fi network using credentials provided in Config.
        Other tasks have to wait during the attempt, which can take several seconds.
        """
        if wifi.radio.connected:
            syslog_connect() # Try again if it failed before
            return
        try:
            with WatchdogPaused():
                wifi.radio.connect(Config.SSID, Config.PSK)
            syslog_connect()
            structured_log("Wi-Fi connected: " + str(wifi.radio.ipv4_address), tag="wifi_connect")
        except Exception as e:
            # ConnectionError if the network is unavailable, ValueError if the SSID or PSK is not valid
            structured_log("Wi-Fi connection failed: " + str(e), level=LOG_WARNING, tag="wifi_connect")

    async def wifi_connect_task():
        """
        Asynchronous task that continuously checks Wi-Fi connectivity.
        If the device becomes disconnected, it attempts to reconnect after 10 seconds, then
        waits twice as long after each failure, up to 5 minutes. Each attempt can pause all
        other tasks for several seconds.
        """
        retry_wait = 10
        while True:
            wifi_connect_sync()
            if wifi.radio.connected:
                retry_wait = 10
                await asyncio.sleep(60)  # Check connectivity every 60 seconds
            else:
                monitor_memory("During Wi-Fi reconnect")
                await asyncio.sleep(retry_wait)
                retry_wait = min(retry_wait * 2, 300)
else:
    # Define empty functions if Wi-Fi is disabled in the configuration
    def wifi_connect_sync(): pass
    async def wifi_connect_task(): pass

################################################################################
#  Conditional NTP Setup with Hybrid DST (US & Non-US) and Configurable Server
################################################################################

def date_in_year(year, date):
    """
    Returns when a date from parse_date() falls in the given year, in seconds.
    For example, "last Sunday of March 02:00" in 2026 is 29 March at 2:00.
    """
    month, day, hour, minute = date
    if isinstance(day, tuple):
        nth, weekday = day
        first = time.localtime(time.mktime((year, month, 1, 0, 0, 0, 0, 0, -1))).tm_wday
        day = 1 + (weekday - first) % 7 + 7 * NTH.index(nth) # "last" gives the fifth one
        if time.localtime(time.mktime((year, month, day, 0, 0, 0, 0, 0, -1))).tm_mon != month:
            day -= 7 # This month has only four, so the fourth is the last
    return time.mktime((year, month, day, hour, minute, 0, 0, 0, -1))

# DST rules of the United States and most of Canada, used in "dynamic" mode
US_DST_START = parse_date("second Sunday of March 02:00")
US_DST_END = parse_date("first Sunday of November 02:00")

def get_dst_bounds(year):
    """
    Returns when DST starts and ends in the given year, in seconds of local standard time.

    In "dynamic" mode these follow the U.S. rules. In "static" mode they come from
    DST_START and DST_END.
    """
    if Config.DST_MODE == "dynamic":
        start, end = US_DST_START, US_DST_END
    else:
        start, end = Config.DST_START, Config.DST_END
    # Clocks show daylight time when DST ends, so convert that moment to standard time
    return date_in_year(year, start), date_in_year(year, end) - int(Config.DST_OFFSET * 3600)

def is_dst(standard):
    """
    Determines whether Daylight Saving Time (DST) is in effect.
    Takes the local standard time (without DST) in seconds.
    """
    if not Config.DST_ENABLED:
        return False
    start, end = get_dst_bounds(time.localtime(standard).tm_year)
    if start < end:
        return start <= standard < end
    # Southern hemisphere: DST runs from late in one year to early in the next
    return standard >= start or standard < end

def seconds_until_next_sync(standard):
    """
    Returns how long to wait for the next sync: NTP_SYNC_INTERVAL, or less if DST
    starts or ends before then, so that the clock changes on time.
    """
    wait = Config.NTP_SYNC_INTERVAL
    if Config.DST_ENABLED:
        for change in get_dst_bounds(time.localtime(standard).tm_year):
            if standard < change:
                wait = min(wait, change - standard)
    return wait

# Set up the NTP section only if NTP is enabled in the configuration. It needs Wi-Fi.
if Config.NTP_ENABLED and Config.WIFI_ENABLED:
    import adafruit_ntp   # Library to handle NTP synchronization

    async def ntp_time_sync_task():
        """
        Periodically fetches the current time from an NTP server and adjusts it based on
        the configured time zone and DST settings. The adjusted local time is then logged.
        """
        global time_synced

        structured_log("NTP: Initializing client...", tag="ntp_sync")
        try:
            # Initialize the NTP client using a raw UTC mode (tz_offset=0)
            # If a custom NTP_SERVER is specified in the configuration, use it instead of the default
            if Config.NTP_SERVER:
                ntp = adafruit_ntp.NTP(pool, server=Config.NTP_SERVER, tz_offset=0)
            else:
                ntp = adafruit_ntp.NTP(pool, tz_offset=0)
            structured_log("NTP: Client initialized.", tag="ntp_sync")
        except Exception as e:
            # Log any errors that occur during NTP client creation
            structured_log("NTP: Error creating client: " + str(e), level=LOG_ERROR, tag="ntp_sync")
            return

        r = rtc.RTC()  # Prepare an RTC object for setting system time

        # Enter a loop to periodically sync time.
        while True:
            # Without a connection, a sync can only fail. Check again shortly.
            if not wifi.radio.connected:
                await asyncio.sleep(5)
                continue

            wait = Config.NTP_RETRY_INTERVAL # Used if this sync fails
            try:
                structured_log("NTP: Fetching time...", tag="ntp_sync")
                # Retrieve raw UTC time from the NTP server, in seconds
                with WatchdogPaused():
                    utc = time.mktime(ntp.datetime)

                # Apply the base timezone offset, then the DST offset if DST is active
                standard = utc + int(Config.NTP_OFFSET * 3600)
                effective_offset = Config.NTP_OFFSET
                if is_dst(standard):
                    effective_offset += Config.DST_OFFSET
                local_time = time.localtime(utc + int(effective_offset * 3600))

                # Set the RTC so time.localtime() is actually correct
                r.datetime = local_time
                time_synced = True
                wait = seconds_until_next_sync(standard)

                # Log the synchronized local time and the effective offset used
                formatted_time = "{}-{:02d}-{:02d} {:02d}:{:02d}:{:02d}".format(*local_time[:6])
                structured_log("NTP: Time synced successfully: " + formatted_time + " (UTC offset: " + str(effective_offset) + ")", tag="ntp_sync")

            except Exception as e:
                # Log any errors encountered during time synchronization
                structured_log("NTP: Error syncing time: " + str(e), level=LOG_WARNING, tag="ntp_sync")

            # Monitor and log memory usage after each sync attempt
            monitor_memory("After NTP sync")
            # Wait before syncing again
            await asyncio.sleep(wait)
else:
    if Config.NTP_ENABLED:
        structured_log("NTP: Skipped, because it needs Wi-Fi and WIFI_ENABLED is off.", level=LOG_WARNING, tag="ntp_sync")

    # Define a placeholder function if NTP is disabled
    async def ntp_time_sync_task():
        """Placeholder function when NTP is disabled to avoid syntax errors."""
        return

################################################################################
#  Example Dummy Task
################################################################################

async def dummy_task():
    """
    A simple asynchronous task that logs a message and memory stats every 10 seconds.
    This is useful for testing and ensuring the event loop remains active.
    """
    while True:
        structured_log("Hello from dummy_task!", tag="dummy_task")
        monitor_memory("dummy_task")
        await asyncio.sleep(10)

################################################################################
#  main() - Gather & Run Tasks
################################################################################

async def keep_running(task):
    """
    Runs a task, and starts it again after 10 seconds if it fails. Without this, an
    error in one task would stop all of them.
    """
    while True:
        try:
            return await task()
        except Exception as e:
            traceback.print_exception(e) # Always shown, even if console logging is off
            structured_log("Task failed, restarting in 10 seconds: " + repr(e), level=LOG_ERROR, tag="task_error")
        await asyncio.sleep(10)

async def main():
    """
    The main coroutine that sets up and runs all enabled tasks.
    It starts Wi-Fi, NTP, and the dummy task, then gathers them with asyncio.
    """
    if Config.SYSLOG_SERVER_ENABLED and not (Config.WIFI_ENABLED and Config.SYSLOG_SERVER):
        structured_log("Syslog: Skipped, because it needs Wi-Fi and SYSLOG_SERVER.", level=LOG_WARNING, tag="syslog")

    tasks = []

    # If Wi-Fi is enabled, add the task that connects and stays connected. It comes first,
    # so that the first connection attempt is made before other tasks start.
    if Config.WIFI_ENABLED:
        tasks.append(asyncio.create_task(keep_running(wifi_connect_task)))
    # If NTP is enabled, add the NTP synchronization task
    if Config.NTP_ENABLED:
        tasks.append(asyncio.create_task(keep_running(ntp_time_sync_task)))

    # If the watchdog is enabled, add the task that feeds it
    if Config.WATCHDOG_ENABLED:
        tasks.append(asyncio.create_task(keep_running(watchdog_task)))

    # Always add the dummy task. Add your own tasks here in the same way.
    tasks.append(asyncio.create_task(keep_running(dummy_task)))

    # Run all tasks concurrently
    await asyncio.gather(*tasks)

# Start the asyncio event loop & catch any exceptions. CircuitPython runs code.py as
# "__main__"; the check lets the tests load this file without starting it.
if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        structured_log("Fatal error in asyncio loop: " + repr(e), level=LOG_ERROR, tag="main_error")
        raise # Shows where the error happened, even if console logging is off
