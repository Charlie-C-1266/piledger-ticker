# PiLedger balance ticker for the Raspberry Pi Pico 2 W (MicroPython).
#
# Fetches net worth and account balances from a PiLedger server and rotates
# them on an OLED (or the USB serial console).
#
# BOOTSEL button: short press = next screen, hold ~1s = hide/show amounts.
# Onboard LED: on while fetching; stays on if the last fetch failed.
import gc
import sys
import time

import machine

sys.path.append("/lib")

import display  # noqa: E402
import ticker  # noqa: E402

LONG_PRESS_MS = 800
MAX_FAILURES_BEFORE_RESET = 12


def _cfg(cfg, name, default):
    return getattr(cfg, name, default)


def _button():
    try:
        import rp2

        return rp2.bootsel_button
    except (ImportError, AttributeError):
        return lambda: 0


def wait_for_button(seconds, pressed):
    """Sleep up to `seconds`; return None, "short" or "long" on a BOOTSEL press."""
    deadline = time.ticks_add(time.ticks_ms(), int(seconds * 1000))
    while time.ticks_diff(deadline, time.ticks_ms()) > 0:
        if pressed():
            start = time.ticks_ms()
            while pressed():
                if time.ticks_diff(time.ticks_ms(), start) >= LONG_PRESS_MS:
                    while pressed():
                        time.sleep_ms(20)
                    return "long"
                time.sleep_ms(20)
            return "short"
        time.sleep_ms(50)
    return None


def run():
    led = machine.Pin("LED", machine.Pin.OUT)
    try:
        import config
    except ImportError:
        disp = display.ConsoleDisplay()
        s = ticker.message_screen("Setup", "No cfg", "Copy config.py to the Pico")
        while True:
            disp.show(s, 0, 1, False)
            led.toggle()
            time.sleep(1)

    disp = display.create(config)
    pressed = _button()

    import net
    import piledger

    client = piledger.Client(config.PILEDGER_URL, config.PILEDGER_TOKEN)
    refresh_ms = _cfg(config, "REFRESH_SECONDS", 300) * 1000
    screen_s = _cfg(config, "SCREEN_SECONDS", 6)
    stale_ms = max(3 * refresh_ms, 15 * 60 * 1000)
    hidden = _cfg(config, "HIDE_AMOUNTS", False)

    summary = None
    accounts = None
    error = None  # message screen for the last failure, or None
    last_ok = None
    failures = 0
    next_fetch = time.ticks_ms()
    idx = 0

    def build():
        screens = ticker.build_screens(
            summary,
            accounts,
            hidden=hidden,
            show_accounts=_cfg(config, "SHOW_ACCOUNTS", True),
            account_ids=_cfg(config, "ACCOUNT_IDS", None),
        )
        if error is not None:
            screens.append(error)
        return screens or [ticker.message_screen("PiLedger", "Wait...", "Fetching balances")]

    disp.show(ticker.message_screen("PiLedger", "Hello", "Joining " + config.WIFI_SSID), 0, 1, False)
    screens = build()

    while True:
        now = time.ticks_ms()
        if time.ticks_diff(now, next_fetch) >= 0:
            led.on()
            try:
                net.connect(config.WIFI_SSID, config.WIFI_PASSWORD, _cfg(config, "WIFI_COUNTRY", "GB"))
                summary = client.summary()
                accounts = client.accounts() if _cfg(config, "SHOW_ACCOUNTS", True) else None
                error = None
                failures = 0
                last_ok = time.ticks_ms()
                next_fetch = time.ticks_add(now, refresh_ms)
                led.off()
                print("Fetched: net worth", summary.get("total"), "| accounts", len(accounts or []))
            except piledger.AuthError as e:
                error = ticker.message_screen("PiLedger", "Bad key", "Token rejected: mint a new one")
                next_fetch = time.ticks_add(now, refresh_ms)
                print("Auth error:", e)
            except Exception as e:
                failures += 1
                if isinstance(e, net.WifiError):
                    error = ticker.message_screen("Wi-Fi", "Offline", str(e))
                else:
                    error = ticker.message_screen("PiLedger", "No data", repr(e))
                    net.reset()
                print("Fetch failed (%d):" % failures, repr(e))
                if failures >= MAX_FAILURES_BEFORE_RESET:
                    print("Too many failures; resetting")
                    time.sleep(2)
                    machine.reset()
                # Back off: 15s, 30s, 60s ... capped at the refresh interval.
                backoff = min(refresh_ms, 15000 * (1 << min(failures - 1, 6)))
                next_fetch = time.ticks_add(now, backoff)
            gc.collect()
            screens = build()

        stale = last_ok is None or time.ticks_diff(time.ticks_ms(), last_ok) > stale_ms
        if summary is None:
            stale = False  # nothing shown yet that could be stale
        idx %= len(screens)
        disp.show(screens[idx], idx, len(screens), stale)

        action = wait_for_button(screen_s, pressed)
        if action == "long":
            hidden = not hidden
            screens = build()
            print("Amounts", "hidden" if hidden else "shown")
        else:
            idx += 1


try:
    run()
except KeyboardInterrupt:
    print("Stopped (Ctrl-C)")
except Exception as e:
    # Last resort: log, pause (so Thonny/mpremote can still interrupt), reboot.
    sys.print_exception(e)
    time.sleep(10)
    machine.reset()
