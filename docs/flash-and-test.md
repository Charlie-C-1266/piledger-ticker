# Flash and test guide

This guide takes a new Raspberry Pi Pico 2 W to a working PiLedger ticker, then checks each part works. The steps are written for Linux; macOS and Windows differ only in how the USB drive and serial port appear.

Every step in [Test the ticker](#test-the-ticker) has an expected result. If a step doesn't give that result, see [Troubleshooting](#troubleshooting) before you go on.

## What you need

- A Raspberry Pi Pico 2 W, and a USB cable that carries data (some cables only charge).
- A computer with Python 3.
- A PiLedger server on your home network that you can log in to.
- A 2.4 GHz Wi-Fi network. The Pico 2 W has no 5 GHz radio.
- **Optional:** a 128×64 I²C OLED screen (SSD1306 or SH1106) and four jumper wires. You can do the first round of testing without a screen.

## 1. Install the tools

Install `mpremote`, the MicroPython tool that copies files to the Pico and opens its console:

```bash
pipx install mpremote
```

If you don't have `pipx`, use `pip install --user mpremote`.

On Linux, your user needs access to the serial port. If `mpremote` later says `permission denied` on `/dev/ttyACM0`, add yourself to the `dialout` group, then log out and back in:

```bash
sudo usermod -aG dialout $USER
```

## 2. Flash MicroPython

1. Download the latest **Pico 2 W** firmware from <https://micropython.org/download/RPI_PICO2_W/>. The file is called `RPI_PICO2_W-<date>-v<version>.uf2`. Don't use the plain Pico 2 (`RPI_PICO2`) build: it has no Wi-Fi.
2. Unplug the Pico. Hold down its **BOOTSEL** button, plug in the USB cable, then let go.
3. A drive called `RP2350` appears. Copy the `.uf2` file onto it.
4. The drive disappears by itself and the Pico reboots into MicroPython. This is normal.

Check that MicroPython is running:

```bash
mpremote connect auto exec "import sys; print(sys.implementation._machine)"
```

**Expected:** a line naming the board, such as `Raspberry Pi Pico 2 W with RP2350`. If it doesn't say `Pico 2 W`, you flashed the wrong firmware: go back to step 2.

## 3. Create a PiLedger API token

1. Log in to PiLedger in your browser.
2. Go to **Settings → API tokens** and create a token. Name it something like `pico-ticker`.
3. Copy the token now. It starts with `pil_`, and PiLedger shows it only once.

The ticker only reads data, but the token has full access to your account. Keep it out of git and chat logs. You can revoke it in the same Settings card at any time.

## 4. Find your server's network address

The Pico is a separate machine, so `localhost` won't reach your server. Find the server's address on your home network. On the server, run:

```bash
hostname -I
```

Then, from a **different** device on the same network (a laptop, or your phone's browser), check that PiLedger answers. Replace the address with yours:

```bash
curl http://192.168.1.50:8080/healthz
```

**Expected:** `{"ok":true,"version":"…","uptime_s":…}`. If this fails from another device, the Pico can't reach it either. Fix that first: often the server is bound to `127.0.0.1`, or a firewall blocks port 8080.

## 5. Configure the ticker

In the project folder, copy the template:

```bash
cp config.example.py config.py
```

Open `config.py` and fill in:

| Setting | Value |
|---|---|
| `WIFI_SSID` | Your 2.4 GHz network name, exactly as it appears (capitals matter) |
| `WIFI_PASSWORD` | Its password |
| `WIFI_COUNTRY` | Two-letter country code, such as `GB` |
| `PILEDGER_URL` | The address you checked in step 4, such as `http://192.168.1.50:8080` |
| `PILEDGER_TOKEN` | The `pil_…` token from step 3 |

For the first test, also set `REFRESH_SECONDS = 30`, so you don't wait 5 minutes to see changes. Put it back to `300` when you finish.

`config.py` is git-ignored, so your password and token won't be committed.

## 6. Wire the OLED (optional)

Skip this step for a first test with a bare Pico. Unplug the Pico before you wire anything.

| OLED pin | Pico 2 W pin |
|---|---|
| GND | Pin 38 (GND) |
| VCC | Pin 36 (3V3 OUT) |
| SDA | Pin 6 (GP4) |
| SCL | Pin 7 (GP5) |

Pin 1 is the top-left pin when the USB socket points up and you're looking at the top of the board. Connect VCC to **3V3 OUT**, not VBUS: VBUS carries 5 V.

If your screen is the 1.3" type, set `DISPLAY = "sh1106"` in `config.py`.

## 7. Copy the ticker to the Pico

Plug the Pico in (without holding BOOTSEL) and run:

```bash
./deploy.sh
```

This copies `main.py`, `config.py` and the `lib/` folder onto the Pico, then resets it. If you have more than one board plugged in, give the port, for example `./deploy.sh /dev/ttyACM0`.

**Expected:** the script ends with `Deployed.`

You can also check what's on the Pico:

```bash
mpremote connect auto ls : + ls :lib
```

**Expected:** `config.py` and `main.py` at the top level, and `display.py`, `net.py`, `piledger.py`, `ssd1306.py` and `ticker.py` in `lib`.

## Test the ticker

Open the Pico's console. Leave it open for all the tests below:

```bash
mpremote connect auto repl
```

Press **Ctrl-D** to restart the Pico while you watch. To leave the console, press **Ctrl-]**.

### Test 1: Start-up and Wi-Fi

**Expected output**, within about 10 seconds:

```
No OLED at 0x3c (I2C found []); using serial console
[1/1] PiLedger: Hello | Joining | your-network
Wi-Fi up: 192.168.1.73
```

With a screen wired, the first line is `OLED (ssd1306) at 0x3c` instead, and the screen shows **Hello**.

### Test 2: Fetching data

**Expected output**, straight after Wi-Fi connects:

```
Fetched: net worth 14513.49 | accounts 3
[1/4] Net worth: £14,513 | Assets £15,355 | Debts £842.10
```

Check:

- [ ] The net-worth figure matches the headline on PiLedger's Overview screen. The ticker rounds anything over £999.99 to whole pounds.
- [ ] A new screen appears every 6 seconds: net worth first, then one per open account.
- [ ] Each account's balance matches PiLedger.
- [ ] Closed accounts don't appear.
- [ ] Any account with a low-balance warning in PiLedger shows `LOW by MM-DD`.

### Test 3: The screen (if wired)

- [ ] The title bar is white with black text, and shows the page number (such as `1/4`) on the right.
- [ ] The amount is large and centred, with a correct `£` sign.
- [ ] A low-balance line is highlighted (black text on a white band).
- [ ] The picture isn't upside down. If it is, set `OLED_FLIP = True` and run `./deploy.sh` again.

### Test 4: The BOOTSEL button

- [ ] A short press skips straight to the next screen.
- [ ] Holding the button for about a second hides every amount as `£****`, and the console prints `Amounts hidden`.
- [ ] Holding it again shows the amounts, and the console prints `Amounts shown`.

### Test 5: Live updates

1. In PiLedger, record a new balance on one of your accounts.
2. Wait up to `REFRESH_SECONDS` (30 s if you set it in step 5).

- [ ] The console prints a new `Fetched:` line, and that account's screen shows the new balance.

### Test 6: A rejected token

1. In PiLedger, revoke the ticker's token, or put a wrong token in `config.py` and run `./deploy.sh`.

- [ ] A **Bad key** screen appears (`Token rejected: mint a new one`).
- [ ] The Pico doesn't keep rebooting.
- [ ] Afterwards, put a valid token back and run `./deploy.sh`.

### Test 7: Server or Wi-Fi outage

1. Stop PiLedger, or switch off your Wi-Fi.

- [ ] The onboard LED stays on.
- [ ] The console prints `Fetch failed (1): …`, then retries after 15 s, 30 s, 60 s and so on.
- [ ] The last good figures keep showing, with a **No data** or **Offline** screen added to the rotation.

2. Start PiLedger again, or switch Wi-Fi back on.

- [ ] The next retry succeeds, the LED goes off, and the error screen disappears.

If an outage lasts more than 15 minutes, the page number in the title bar turns into `!` to show the figures are out of date.

### Test 8: Running without a computer

1. Set `REFRESH_SECONDS` back to `300` and run `./deploy.sh`.
2. Unplug the Pico and power it from a USB phone charger.

- [ ] The ticker starts by itself and shows your balances within about 15 seconds.

## Troubleshooting

| What you see | Cause and fix |
|---|---|
| No `RP2350` drive in step 2 | The button wasn't held while plugging in, or the cable is charge-only. Try again, or try another cable. |
| `mpremote: no device found` | The Pico isn't running MicroPython (flash it again), or the cable is charge-only. |
| `permission denied` on `/dev/ttyACM0` | Add yourself to the `dialout` group (step 1), then log out and back in. |
| `Setup / No cfg` | `config.py` isn't on the Pico. Create it (step 5) and run `./deploy.sh`. |
| `Wi-Fi network not found` | The network is 5 GHz only, or the name is misspelt. Names are case-sensitive. |
| `wrong Wi-Fi password` | Check `WIFI_PASSWORD`. |
| `No data` with `ECONNREFUSED`, `EHOSTUNREACH` or `ETIMEDOUT` | Wrong `PILEDGER_URL`, or a firewall blocks the Pico. Repeat the check in step 4 from another device. |
| `No data` with `HTTP 404`, or a `ValueError` about JSON | `PILEDGER_URL` has an extra path on the end, or points at something other than PiLedger. Use only the scheme, host and port. |
| `No OLED at 0x3c (I2C found [])` | Check the wiring: SDA to GP4 (pin 6), SCL to GP5 (pin 7), VCC to 3V3 OUT. |
| `No OLED at 0x3c (I2C found ['0x3d'])` | Set `OLED_ADDR = 0x3D`. |
| Noise, or the picture is shifted sideways | Your screen is probably an SH1106. Set `DISPLAY = "sh1106"`. |
| Upside-down picture | Set `OLED_FLIP = True`. |
| `£--` instead of a balance | That account has no balance recorded in PiLedger yet. |
| `No FX USD` on the net-worth screen | An account's currency has no exchange rate in PiLedger, so its balance is left out of the total. Add the rate in PiLedger. |

## Starting over

To stop the ticker running at power-up, delete `main.py` from the Pico. The other files stay, and running `./deploy.sh` puts it back:

```bash
mpremote connect auto rm :main.py
```

To go back to a clean board, repeat [step 2](#2-flash-micropython). Flashing new firmware keeps files already on the Pico, so also remove the ticker's files:

```bash
mpremote connect auto rm :main.py + rm :config.py + rm -r :lib
```

If your `mpremote` is too old for `rm -r`, upgrade it with `pipx upgrade mpremote`.
