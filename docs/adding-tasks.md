# Adding your own tasks

A task is an `async` function that does one job, usually in an endless loop. The template's `dummy_task()` is an example to replace.

This works the same in both templates, except for the sections on time and the network. To add Wi-Fi later, move your tasks to the Wi-Fi template. They work there without changes.

## Example: blink the LED

1. Add the imports near the top of `code.py`:

   ```python
   import board
   import digitalio
   ```

2. Add the task, next to `dummy_task()`:

   ```python
   async def blink_task():
       with digitalio.DigitalInOut(board.LED) as led:
           led.switch_to_output()
           while True:
               led.value = not led.value
               await asyncio.sleep(0.5)
   ```

3. Start it in `main()`, next to the line for `dummy_task`:

   ```python
   tasks.append(asyncio.create_task(keep_running(blink_task)))
   ```

   Pass the function itself, without parentheses. `keep_running()` starts it again if it fails.

Then delete `dummy_task()` and the line that starts it.

## Let other tasks run

Only one task runs at a time. The others get their turn when it reaches an `await`.

- Use `await asyncio.sleep(1)`, never `time.sleep(1)`, which stops every task.
- Every loop needs an `await`. In a long calculation, add `await asyncio.sleep(0)` now and then.
- Connecting to Wi-Fi and fetching the time pause every task until they finish. A failed Wi-Fi attempt can take several seconds, so do not rely on exact timing.
- If you use the [watchdog](settings.md#watchdog), put calls that can take several seconds inside `with WatchdogPaused():`.

## Log messages

```python
structured_log("Pump started", tag="pump")
structured_log("Tank almost empty", level=LOG_WARNING, tag="pump")
structured_log("Pump failed: " + str(error), level=LOG_ERROR, tag="pump")
```

Messages go to the console and, if it is on, to the syslog server. The levels are `LOG_DEBUG`, `LOG_INFO` (the default), `LOG_WARNING` and `LOG_ERROR`. The tag shows which part of the program sent the message.

`monitor_memory("After reading sensor")` logs the free memory if `MEMORY_MONITORING` is on.

## Use the time

Once the clock has been set, `time.localtime()` gives the local time. Before that, it is wrong, so check `time_synced`:

```python
async def alarm_task():
    while True:
        now = time.localtime()
        if time_synced and now.tm_hour == 7 and now.tm_min == 0:
            structured_log("Good morning!", tag="alarm")
        await asyncio.sleep(60)
```

The clock jumps when it is synced and when daylight saving time changes. To measure how long something takes, use `time.monotonic()` instead.

## Use the network

`pool` is the socket pool that network libraries ask for. It exists only when `WIFI_ENABLED` is on. Wait for the connection before using it:

```python
async def report_task():
    while True:
        if wifi.radio.connected:
            pass  # use pool here
        await asyncio.sleep(60)
```

## Add a setting

1. Add it to `settings.toml`:

   ```toml
   PUMP_SECONDS = "30"
   ```

2. Read it in the `Config` class. Use `get_text`, `get_flag` or `get_number`, which handle missing and invalid values:

   ```python
   PUMP_SECONDS = get_number("PUMP_SECONDS", 30, minimum=1)
   ```

3. Use it as `Config.PUMP_SECONDS`.
