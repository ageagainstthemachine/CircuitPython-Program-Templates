# CircuitPython Basic Template Program
# https://github.com/ageagainstthemachine/CircuitPython-Program-Templates
#
# This template demonstrates how to:
#   1) Run several tasks at once with asyncio
#   2) Read and check settings from settings.toml
#   3) Log messages to the console
#
# It works on any board that can run asyncio, with or without Wi-Fi. For Wi-Fi, time and
# syslog, see Async-WiFi-NTP-DST-Template. Tasks written for this template also work there.

################################################################################
#  Libraries & Modules
################################################################################
import os            # Used to read settings (from settings.toml)
import gc            # Garbage collection module (for memory monitoring)
import asyncio       # Asynchronous programming library for tasks
import traceback     # Shows where an error happened

__version__ = "1.1.0"  # Version of the template this program is based on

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

################################################################################
#  Configuration Class
################################################################################
class Config:
    """
    The Config class reads settings from settings.toml and stores them as class
    attributes for easy access throughout the program. Add your own settings here.
    """
    CONSOLE_LOG_ENABLED = get_flag("CONSOLE_LOG_ENABLED") # Enable or disable console logging (disabled by default if unset)
    MEMORY_MONITORING = get_flag("MEMORY_MONITORING") # Enable or disable memory monitoring (disabled by default if unset)
    DUMMY_INTERVAL = get_number("DUMMY_INTERVAL", 10, minimum=1) # Example of a number: seconds between messages of dummy_task

################################################################################
#  Logging & Memory Monitoring Setup
################################################################################

# Message severities, as defined by syslog
LOG_ERROR = 3
LOG_WARNING = 4
LOG_INFO = 6
LOG_DEBUG = 7

def structured_log(message, level=LOG_INFO, tag=None):
    """
    Logs a message to the console (if enabled via configuration). The level and tag are
    not shown. They are here so that tasks also work with the Wi-Fi template, which sends
    them to a syslog server.
    """
    if Config.CONSOLE_LOG_ENABLED:
        print(message)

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
#  Example Dummy Task
################################################################################

async def dummy_task():
    """
    A simple asynchronous task that logs a message and memory stats every DUMMY_INTERVAL seconds.
    This is useful for testing and ensuring the event loop remains active.
    """
    while True:
        structured_log("Hello from dummy_task!", tag="dummy_task")
        monitor_memory("dummy_task")
        await asyncio.sleep(Config.DUMMY_INTERVAL)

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
    The main coroutine that starts all tasks and runs them with asyncio.
    """
    tasks = []

    # Add your own tasks here in the same way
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
