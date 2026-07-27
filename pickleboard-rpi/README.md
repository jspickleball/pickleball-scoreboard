# Pickleboard — Raspberry Pi Pickleball Departure Board 🏓

A live pickleball scoreboard built with a **Raspberry Pi Zero 2 W** and two chained **64×32 HUB75 LED matrix panels**.

The project takes live match data from **Pickleball API**, normalizes it into a tiny display-friendly schema, and renders it as an amber railway-departure-board-style display.

```text
Pickleball API
      ↓ Wi-Fi
Raspberry Pi Zero 2 W
      ↓ GPIO
RGB Matrix Bonnet
      ↓ HUB75
2 × 64×32 LED panels
      ↓
128×32 live scoreboard
```

This repo accompanies the DEV.to article **“I Built a Live Pickleball Departure Board with a $20 Raspberry Pi.”**

## What it does

- runs headlessly on Raspberry Pi OS Lite;
- fetches match data over HTTP;
- keeps API-specific mapping separate from display rendering;
- renders a 128×32 amber/black scoreboard;
- shows basic `CONNECTING`, `LIVE`, `FINAL`, `NO LIVE MATCH`, `OFFLINE`, and error states;
- starts automatically at boot with systemd.

## Hardware

The reference build uses:

- Raspberry Pi Zero 2 W with pre-soldered 40-pin header;
- Adafruit RGB Matrix Bonnet;
- 2 × 64×32 P2.5 HUB75 RGB matrix panels;
- 32GB microSD card;
- regulated 5V supply sized for the LED panels;
- separate Raspberry Pi power supply;
- HUB75 ribbon cables and panel power leads;
- enclosure or mounting hardware of your choice.

> **Power warning:** do not power two LED matrix panels from the Raspberry Pi's 5V pin. Use a proper external 5V supply sized for your panels, verify polarity, and wire everything with power disconnected.

## Repo structure

```text
pickleboard-rpi/
├── src/
│   ├── scoreboard.py
│   └── test_display.py
├── systemd/
│   └── pickleboard.service
├── .env.example
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```

## 1. Prepare Raspberry Pi OS

Use Raspberry Pi Imager to install **Raspberry Pi OS Lite (64-bit)** and preconfigure:

- hostname, e.g. `pickleboard`;
- username;
- Wi-Fi;
- SSH.

Then connect:

```bash
ssh john@pickleboard.local
```

Update the Pi:

```bash
sudo apt update
sudo apt full-upgrade -y
```

## 2. Install the HUB75 driver

Install build dependencies:

```bash
sudo apt install -y \
  git \
  build-essential \
  python3-dev \
  python3-pillow \
  python3-venv \
  cython3 \
  python3-setuptools
```

Clone and build [`rpi-rgb-led-matrix`](https://github.com/hzeller/rpi-rgb-led-matrix):

```bash
cd ~
git clone https://github.com/hzeller/rpi-rgb-led-matrix.git
cd rpi-rgb-led-matrix
make -j2
```

Create a virtual environment and install the Python bindings:

```bash
cd ~
python3 -m venv pickleboard-env --system-site-packages
source pickleboard-env/bin/activate

cd ~/rpi-rgb-led-matrix
make build-python
make install-python
```

## 3. Test the panels

Test one panel first:

```bash
cd ~/rpi-rgb-led-matrix/examples-api-use
sudo ./demo \
  --led-rows=32 \
  --led-cols=64 \
  --led-gpio-mapping=adafruit-hat \
  -D 0
```

Then chain the second panel:

```bash
sudo ./demo \
  --led-rows=32 \
  --led-cols=64 \
  --led-chain=2 \
  --led-gpio-mapping=adafruit-hat \
  -D 0
```

## 4. Clone this repo

On the Pi:

```bash
cd ~
git clone https://github.com/YOUR_USERNAME/pickleboard-rpi.git
cd pickleboard-rpi
```

Install the Python dependency:

```bash
source ~/pickleboard-env/bin/activate
pip install -r requirements.txt
```

## 5. Test the scoreboard renderer

The defaults assume the user is `john`. If yours is different, override `FONT_PATH`:

```bash
export FONT_PATH="$HOME/rpi-rgb-led-matrix/fonts/6x10.bdf"
```

Then run:

```bash
sudo -E env \
  PATH=$PATH \
  FONT_PATH="$FONT_PATH" \
  ~/pickleboard-env/bin/python3 src/test_display.py
```

You should see a static `JOHNS 11 / COLLIN 8` scoreboard.

## 6. Configure Pickleball API

Copy `.env.example` somewhere safe and fill in the current endpoint and API key from your Pickleball API account/documentation.

The application expects:

```bash
PICKLEBALL_API_URL=https://YOUR_ENDPOINT_HERE
PICKLEBALL_API_KEY=YOUR_API_KEY_HERE
```

### Important: adapt `normalize_match()`

The repo deliberately keeps API mapping in one function:

```python
def normalize_match(payload):
    ...
```

Update that function to match the exact response shape of the endpoint you are using.

The renderer only expects this internal schema:

```python
{
    "status": "LIVE",
    "player1": "JOHNS",
    "player2": "COLLIN",
    "score1": "11",
    "score2": "8",
    "event": "PICKLEBALL OPEN",
    "round": "QF",
}
```

That separation is intentional: upstream API changes should only require changes to the adapter, not the LED layout.

## 7. Run it manually

```bash
source ~/pickleboard-env/bin/activate

export PICKLEBALL_API_URL="YOUR_API_ENDPOINT"
export PICKLEBALL_API_KEY="YOUR_API_KEY"
export FONT_PATH="$HOME/rpi-rgb-led-matrix/fonts/6x10.bdf"

sudo -E env \
  PATH=$PATH \
  PICKLEBALL_API_URL="$PICKLEBALL_API_URL" \
  PICKLEBALL_API_KEY="$PICKLEBALL_API_KEY" \
  FONT_PATH="$FONT_PATH" \
  ~/pickleboard-env/bin/python3 src/scoreboard.py
```

## 8. Run it automatically with systemd

Create the environment file:

```bash
sudo cp .env.example /etc/pickleboard.env
sudo nano /etc/pickleboard.env
sudo chmod 600 /etc/pickleboard.env
```

Edit `systemd/pickleboard.service` and replace `/home/john/` if your Pi username is different.

Install it:

```bash
sudo cp systemd/pickleboard.service /etc/systemd/system/pickleboard.service
sudo systemctl daemon-reload
sudo systemctl enable pickleboard
sudo systemctl start pickleboard
```

Check status:

```bash
sudo systemctl status pickleboard
```

Follow logs:

```bash
sudo journalctl -u pickleboard -f
```

Then reboot:

```bash
sudo reboot
```

The scoreboard should return automatically without SSH, HDMI, or a browser.

## Configuration

Optional environment variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `POLL_SECONDS` | `15` | Seconds between API requests |
| `BRIGHTNESS` | `45` | LED matrix brightness (1–100) |
| `GPIO_SLOWDOWN` | `2` | GPIO timing slowdown used by the matrix driver |
| `FONT_PATH` | `/home/john/rpi-rgb-led-matrix/fonts/6x10.bdf` | BDF font used by the display |

## Troubleshooting

### The panel is blank

Check, in order:

1. the LED panel has its own 5V power;
2. the ribbon cable is connected to the panel's **INPUT**, not output;
3. the Matrix Bonnet is fully seated;
4. ribbon-cable orientation is correct;
5. one panel works before you add the second;
6. the `rpi-rgb-led-matrix` demo works before you debug this application.

### The display flickers or tears

Try a higher `GPIO_SLOWDOWN` value, e.g.:

```bash
GPIO_SLOWDOWN=3
```

Also check the panel power supply and wiring.

### `FONT_PATH` does not exist

If your Pi username is not `john`:

```bash
export FONT_PATH="$HOME/rpi-rgb-led-matrix/fonts/6x10.bdf"
```

and update `/etc/pickleboard.env` and the systemd service paths accordingly.

### The API returns data but the board shows `ERROR`

Run:

```bash
sudo journalctl -u pickleboard -f
```

Then adapt `normalize_match()` to the response shape returned by your chosen Pickleball API endpoint.

## Next

Part 1 intentionally keeps the appliance logic simple. The next iteration is where it gets more robust:

- last-known-good caching;
- exponential backoff;
- multiple-match rotation;
- better offline behavior;
- long-name layout handling;
- automatic brightness;
- improved logging and safer service permissions.

## About Pickleball API

[Pickleball API](https://pickleball-api.com/) provides structured professional pickleball data for developers building apps, dashboards, automations, hardware projects, and other things that may or may not have needed to exist.

## License

MIT.
