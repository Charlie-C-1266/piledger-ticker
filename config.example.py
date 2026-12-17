# Copy this file to config.py, fill it in, and copy config.py to the Pico.
# config.py holds secrets: it is git-ignored, so don't commit it.

# --- Wi-Fi (2.4 GHz only: the Pico 2 W has no 5 GHz radio) ---
WIFI_SSID = "your-network"
WIFI_PASSWORD = "your-password"
WIFI_COUNTRY = "GB"

# --- PiLedger ---
# Base URL of your PiLedger instance as the Pico can reach it on your network.
# Use the server's LAN IP or hostname, not localhost.
PILEDGER_URL = "http://192.168.1.50:8080"
# A personal access token, minted while logged in to PiLedger (Settings ->
# API tokens, or POST /api/tokens). Starts with "pil_".
PILEDGER_TOKEN = "pil_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"

# --- Behaviour ---
REFRESH_SECONDS = 300  # how often to fetch fresh balances
SCREEN_SECONDS = 6  # how long each screen stays up
SHOW_ACCOUNTS = True  # False: net-worth screen only
ACCOUNT_IDS = None  # e.g. [1, 4, 7] to show only those accounts; None = all open accounts
HIDE_AMOUNTS = False  # start with figures masked (long-press BOOTSEL to toggle)

# --- Display ---
# "ssd1306" (most 0.96" OLEDs), "sh1106" (most 1.3" OLEDs) or "console"
# (no screen: print to USB serial). If no OLED answers on I2C, the ticker
# falls back to the console automatically.
DISPLAY = "ssd1306"
I2C_ID = 0
I2C_SDA = 4  # GP4 = physical pin 6
I2C_SCL = 5  # GP5 = physical pin 7
OLED_ADDR = 0x3C
OLED_WIDTH = 128
OLED_HEIGHT = 64
OLED_FLIP = False  # True to rotate 180 degrees
