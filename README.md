# Raspberry Pi 5 Sensor Playground

A collection of Python scripts that demonstrate every piece of hardware in this workspace.
Each example renders live data on the **Raspberry Pi Touch Display 2 (7-inch)** using pygame
and also prints readings to the terminal.

## Hardware overview

| Category | Device | Interface | Python module |
|---|---|---|---|
| Environment | Adafruit BME688 | I2C (0x77) | `test_hw.sensors.bme688` |
| Motion | SparkFun Qwiic PIR | I2C (0x12) | `test_hw.sensors.pir` |
| Distance | SparkFun Qwiic dToF TMF8820 | I2C (0x41) | `test_hw.sensors.dtof` |
| NFC/RFID | SparkFun Qwiic ST25DV16K | I2C (0x53) | `test_hw.sensors.nfc` |
| Microphone | INMP441 MEMS | I2S | `test_hw.audio.microphone` |
| Speaker | MAX98357A + 3 W speaker | I2S | `test_hw.audio.speaker` |
| Camera | Raspberry Pi AI Camera | CSI/MIPI | `examples/05_camera.py` |
| Display | Touch Display 2 7-inch | DSI + USB-C | `test_hw.display_utils` |

---

## Project structure

```
test_hw/
├── src/test_hw/
│   ├── display_utils.py        # Shared pygame display helpers
│   ├── sensors/
│   │   ├── bme688.py           # Temperature / humidity / pressure / VOC
│   │   ├── pir.py              # PIR motion detection
│   │   ├── dtof.py             # 3x3 dToF distance imager
│   │   └── nfc.py              # NFC/RFID tag read & write
│   └── audio/
│       ├── microphone.py       # I2S MEMS microphone capture
│       └── speaker.py          # I2S Class-D amplifier output
├── examples/
│   ├── 01_environment.py       # BME688 live dashboard
│   ├── 02_motion.py            # PIR pulse animation
│   ├── 03_distance.py          # 3x3 dToF heat-map
│   ├── 04_nfc.py               # NFC read / write / NDEF URI
│   ├── 05_camera.py            # AI Camera preview + capture
│   ├── 06_microphone.py        # VU meter
│   ├── 07_speaker.py           # Touch-piano tone generator
│   └── 08_dashboard.py         # All sensors at once
├── tests/                      # pytest unit tests (hardware mocked)
├── Makefile
└── pyproject.toml
```

---

## Prerequisites

### 1. Raspberry Pi OS

Tested on **Raspberry Pi OS Bookworm (64-bit)** with the Pi 5.

### 2. System packages

```bash
sudo apt update
sudo apt install -y python3-picamera2 python3-libcamera \
                   python3-smbus i2c-tools \
                   libportaudio2 python3-pygame
```

### 3. Enable I2C

```bash
sudo raspi-config nonint do_i2c 0   # enable I2C
sudo reboot
```

Verify devices are visible:
```bash
i2cdetect -y 1
```

### 4. Enable I2S audio (microphone + speaker)

Add to `/boot/firmware/config.txt`:
```
# I2S microphone (INMP441)
dtoverlay=i2s-mmap

# I2S DAC / amplifier (MAX98357A)
dtoverlay=hifiberry-dac
```

Then reboot.  List audio devices:
```bash
arecord -l    # capture (microphone)
aplay -l      # playback (amplifier)
```

### 5. Python environment via uv

```bash
# Install uv if not present
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install all project dependencies into .venv
make install
```

---

## Wiring guide

### I2C sensors (via Qwiic SHIM)

The **Qwiic SHIM** friction-fits over GPIO pins 1-6 (3.3 V, SDA, SCL, GND).
All Qwiic sensors plug in with the supplied 4-pin cables — no soldering needed.

| Signal | Pi GPIO | Qwiic cable colour |
|---|---|---|
| VCC 3.3 V | Pin 1 | Red |
| GND | Pin 6 | Black |
| SDA | GPIO 2 (pin 3) | Blue |
| SCL | GPIO 3 (pin 5) | Yellow |

BME688 default I2C address: **0x77** (SD0 pulled high).
If your breakout has SD0 low, pass `address=0x76` to `BME688Sensor()`.

### INMP441 I2S microphone

| INMP441 pin | Pi GPIO | Note |
|---|---|---|
| VDD | 3.3 V (pin 1) | |
| GND | GND (pin 6) | |
| SD (data) | GPIO 20 (pin 38) | I2S DATA IN |
| WS (word select) | GPIO 19 (pin 35) | I2S LRCK |
| SCK (bit clock) | GPIO 18 (pin 12) | I2S BCLK |
| L/R | GND | selects left channel |

### MAX98357A I2S amplifier

| MAX98357A pin | Pi GPIO | Note |
|---|---|---|
| Vin | 5 V (pin 2) | |
| GND | GND (pin 6) | |
| DIN | GPIO 21 (pin 40) | I2S DATA OUT |
| LRC | GPIO 19 (pin 35) | I2S LRCK (shared with mic) |
| BCLK | GPIO 18 (pin 12) | I2S BCLK (shared with mic) |
| Speaker +/- | Amplifier output terminals | |

### AI Camera

Connect via the **Camera Cable Standard to Mini 300 mm** adapter to the
**CAM0** port on the Pi 5.  Insert the cable with the blue reinforced edge
facing the latch lever, then close the latch.

---

## Running examples

All examples target the 7-inch Touch Display 2 (800x480).
Use the **X** button in the top-right corner (or press **Q** / **ESC**) to quit.

```bash
# Install dependencies first
make install

# Individual examples
make example-env         # BME688 temperature / humidity / pressure / VOC
make example-motion      # PIR motion detection with animated indicator
make example-distance    # TMF8820 3x3 distance heat-map
make example-nfc         # ST25DV NFC tag read / write
make example-camera      # AI Camera live preview with capture
make example-microphone  # INMP441 VU meter
make example-speaker     # MAX98357A touch-piano

# Full dashboard (all sensors simultaneously)
make dashboard
```

---

## Development workflow

### Lint (ruff)

```bash
make lint          # report issues
make lint-fix      # auto-fix where possible
make format        # reformat code
make format-check  # check formatting without changing files
```

### Type checking (ty)

```bash
make typecheck     # run ty over src/test_hw/
```

`ty` is the type checker from [Astral](https://github.com/astral-sh/ty).
It is configured via `[tool.ty]` in `pyproject.toml`.

### Tests (pytest)

```bash
make test          # run all unit tests (hardware mocked — no Pi required)
make test-cov      # run tests with coverage report
```

Tests live in `tests/` and mock all hardware I/O so they run on any machine.

### All checks at once

```bash
make check         # lint + format-check + typecheck + test
```

---

## Sensor API quick reference

### BME688 (environmental)

```python
from test_hw.sensors.bme688 import BME688Sensor

sensor = BME688Sensor()          # address=0x77, sea_level_pressure=1013.25
r = sensor.read()
print(r.temperature_c)           # float  — degrees Celsius
print(r.humidity_rh)             # float  — % relative humidity
print(r.pressure_hpa)            # float  — hecto-Pascals
print(r.gas_resistance_ohm)      # float  — gas sensor resistance
print(r.air_quality_label)       # "Excellent" | "Good" | "Fair" | "Poor"
print(r.altitude_m)              # float  — estimated metres above sea level
print(r.temperature_f)           # float  — degrees Fahrenheit (computed)
```

### PIR motion sensor

```python
from test_hw.sensors.pir import PIRSensor

sensor = PIRSensor()             # address=0x12
r = sensor.read()
print(r.motion_detected)         # bool
print(r.raw_object_moved)        # bool — still-moving flag
sensor.clear_events()            # flush queued events
```

### dToF distance (TMF8820)

```python
from test_hw.sensors.dtof import DTOFSensor

with DTOFSensor() as sensor:     # bus=1, address=0x41
    r = sensor.read()
    print(r.distances_mm)        # list[int] — 9 zones, -1 = no target
    print(r.confidences)         # list[int] — 0-255 per zone
    print(r.center_distance_mm)  # int — zone 4 (centre)
    print(r.min_distance_mm)     # int — closest valid zone
```

### NFC/RFID tag (ST25DV16K)

```python
from test_hw.sensors.nfc import NFCTag

with NFCTag() as tag:
    r = tag.read(64)             # read 64 bytes from user memory
    print(r.text)                # decoded UTF-8
    print(r.rf_field_present)    # bool — NFC reader nearby?

    tag.write_text("Hello!")
    tag.write_ndef_uri("https://example.com")   # writable NDEF URI record
```

### Microphone (INMP441)

```python
from test_hw.audio.microphone import Microphone

mic = Microphone(device="hw:1,0", sample_rate=44100)
cap = mic.capture(duration_s=2.0)
print(cap.rms_db)                # dBFS
print(cap.peak_db)               # dBFS
print(cap.samples)               # numpy float32 array
```

### Speaker (MAX98357A)

```python
from test_hw.audio.speaker import Speaker

spk = Speaker(device="hw:1,0", amplitude=0.4)
spk.tone(440.0, 0.5)            # 440 Hz for 0.5 s (concert A)
spk.beep_ok()                   # ascending chime
spk.beep_error()                # descending beep
spk.beep_motion()               # short blip
```

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `OSError: [Errno 121] Remote I/O error` | Sensor not connected / wrong address | Check wiring, run `i2cdetect -y 1` |
| `No module named 'board'` | adafruit-blinka not installed | `make install` |
| `No module named 'picamera2'` | picamera2 not installed | `sudo apt install python3-picamera2` or `uv add picamera2` |
| `sounddevice.PortAudioError` | I2S overlay not loaded | Add overlay to config.txt and reboot |
| Blank display / pygame error | Display not connected or DISPLAY not set | Check display connection; set `DISPLAY=:0` if using SSH |
| `pygame.error: No video mode large enough` | Resolution mismatch | Change `DISPLAY_WIDTH`/`DISPLAY_HEIGHT` in `display_utils.py` |

---

## License

MIT
