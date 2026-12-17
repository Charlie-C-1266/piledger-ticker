# Wi-Fi station connection for the Pico 2 W.
import time

import network

_STATUS = {
    -3: "wrong Wi-Fi password",
    -2: "Wi-Fi network not found",
    -1: "Wi-Fi connect failed",
}


class WifiError(Exception):
    pass


_wlan = None


def connect(ssid, password, country="GB", hostname="piledger-ticker", timeout_s=20):
    """Connect (or confirm the connection) and return the WLAN object."""
    global _wlan
    if _wlan is not None and _wlan.isconnected():
        return _wlan
    try:
        import rp2

        rp2.country(country)
    except Exception:
        pass
    try:
        network.hostname(hostname)
    except Exception:
        pass
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    try:
        wlan.config(pm=0xA11140)  # power-save off: steadier for a mains-powered ticker
    except Exception:
        pass
    if not wlan.isconnected():
        wlan.connect(ssid, password)
        deadline = time.ticks_add(time.ticks_ms(), timeout_s * 1000)
        while time.ticks_diff(deadline, time.ticks_ms()) > 0:
            st = wlan.status()
            if st < 0 or st == network.STAT_GOT_IP:
                break
            time.sleep_ms(250)
    if not wlan.isconnected():
        st = wlan.status()
        wlan.disconnect()
        raise WifiError(_STATUS.get(st, "Wi-Fi timeout (status %d)" % st))
    _wlan = wlan
    print("Wi-Fi up:", wlan.ifconfig()[0])
    return wlan


def reset():
    """Drop the connection so the next connect() starts fresh."""
    global _wlan
    if _wlan is not None:
        try:
            _wlan.disconnect()
        except Exception:
            pass
    _wlan = None
