# PiLedger balance ticker

This is a small desk display for a Raspberry Pi Pico 2 W. Every few minutes it fetches your net worth and account balances from a [PiLedger](https://github.com/Charlie-C-1266/PiLedger) server, then shows them one screen at a time on a small OLED screen.

```
┌────────────────────────┐
│ Net worth          1/4 │  ← title bar (shows "!" when the data is stale)
│                        │
│       £14,513          │  ← headline, double size
│                        │
│ Assets £15,355         │
│ Debts £842.10          │
└────────────────────────┘
```

There are two kinds of screen:

- **Net worth:** the PiLedger headline figure (accessible net worth), with assets and debts underneath. If an account's currency has no exchange rate, you see `No FX USD`.
- **One screen per open account:** the balance in the account's own currency, the account type, and the date of the last balance update. It shows `LOW by 12-24` (highlighted) if PiLedger projects the account will drop below its "Warn me below" amount in the next 30 days. Accounts set aside from net worth say `Set aside`.

Large amounts are shortened to fit: `£1,234.56` becomes `£1,235`, then `£123.4k` or `£1.23M`.

## Hardware

| Part | Notes |
|---|---|
| Raspberry Pi Pico 2 W | The RP2350 board with Wi-Fi |
| 128×64 I²C OLED | SSD1306 (most 0.96" screens) or SH1106 (most 1.3" screens). A 128×32 screen also works, showing the headline only. **Optional:** with no screen the ticker prints to USB serial. |

Wire the OLED to I²C0:

| OLED | Pico 2 W pin |
|---|---|
| GND | pin 38 (GND) |
| VCC | pin 36 (3V3 OUT) |
| SDA | pin 6 (GP4) |
| SCL | pin 7 (GP5) |

You can change the pins in `config.py`.

## Setup

**[Flash and test guide](docs/flash-and-test.md)** has the full steps, from a new Pico to a tested ticker, with troubleshooting. In short:

1. Flash the **Pico 2 W** MicroPython firmware from <https://micropython.org/download/RPI_PICO2_W/>.
2. In PiLedger, create an API token (**Settings → API tokens**).
3. Copy `config.example.py` to `config.py` and fill in your Wi-Fi, PiLedger's network address and the token. `config.py` is git-ignored because it holds secrets.
4. Run `./deploy.sh` to copy the ticker onto the Pico (needs `mpremote`).
5. Watch it run with `mpremote connect auto repl`.

## Controls and status

| | |
|---|---|
| **BOOTSEL** short press | Next screen |
| **BOOTSEL** hold about 1 s | Hide or show amounts (`£****`) |
| Onboard LED on briefly | Fetching data |
| Onboard LED stays on | The last fetch failed. An error screen is added to the rotation. |
| `!` in the title bar | No successful fetch in 15 min or 3 refreshes, whichever is longer |

When a fetch fails, the ticker keeps showing the last good figures and retries after 15 s, 30 s, 60 s and so on, up to the refresh interval. After 12 failures in a row it reboots. A rejected token shows **Bad key** and doesn't trigger a reboot loop.

## Troubleshooting

See [Troubleshooting](docs/flash-and-test.md#troubleshooting) in the flash and test guide.

HTTPS URLs work, but MicroPython doesn't verify the server's certificate. Use the ticker on your own network.

## Project layout

```
main.py             fetch / rotate / button loop (runs on boot)
config.example.py   settings template, copied to config.py
lib/piledger.py     PiLedger API client (bearer token)
lib/ticker.py       formatting and screen building (no hardware, testable on a PC)
lib/display.py      OLED renderer (custom £/€ glyphs) and serial-console fallback
lib/ssd1306.py      SSD1306 / SH1106 I²C driver
lib/net.py          Wi-Fi connection
docs/               flash and test guide
tests/              host tests: python3 -m unittest discover tests
deploy.sh           mpremote copy-and-reset helper
```
