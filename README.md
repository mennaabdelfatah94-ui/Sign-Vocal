# Offline AI-Based Sign Language Translator (Raspberry Pi 3 Model B)

A complete, standalone, **100% offline** AI Sign Language Translation System engineered for the **Raspberry Pi 3 Model B** (1 GB RAM), featuring:
- **5× Flex Sensors (2.2")** read via an **Arduino Nano** connected over **USB Serial** (`115200` baud, replacing MCP3008)
- **MPU-6050** 6-axis IMU (3-axis accelerometer + 3-axis gyroscope over **I2C1**)
- **MAX98357A** I2S digital audio amplifier driving an external speaker directly
- **1-Step Flat & Normal-Position Calibration** (no closed-fist calibration required — automatically derives finger bend ranges and aligns MPU-6050 orientation, then immediately starts sign detection!)
- **Pre-Built Dataset & Pre-Trained 25-Class One-Handed ASL AI Model** (`REST` + 24 common ASL words/phrases) ready out of the box with zero user training required!

**Pipeline:**
`5× Flex Sensors (Arduino Nano USB) + MPU-6050 6-Axis IMU (I2C)` → `1-Step Flat/Normal Calibration & 11-DOF Filtering` → `Hand Position / Direction & Segmentation` → `Pre-Trained Offline AI Classifier (168 Features, 25 Classes)` → `Sign-to-Text Grammar Translator` → `Offline Piper TTS / espeak-ng` → `MAX98357A I2S Amplifier` → `External Speaker`

---

## 1. Hardware Wiring & Verified Pinout (Zero Pin Conflicts)

> **Safety First:**
> - Raspberry Pi 3B GPIOs are **3.3 V logic only** (not 5 V tolerant). Power the **MPU-6050 (GY-521)** strictly from Raspberry Pi **3.3 V** (`Pin 1`).
> - Power the **5 flex sensor dividers** from the **Arduino Nano's own 5 V / GND pins** (the Nano connects to the Raspberry Pi via USB cable only — never connect Nano 5 V directly to Pi GPIO pins).
> - Power **MAX98357A `VIN`** from Raspberry Pi **5 V** (`Pin 2`); its I2S digital inputs are 3.3 V compliant. Never ground either speaker wire (`+` / `-`).
> - Use a regulated **5 V / 2.5 A–3.0 A** Raspberry Pi power supply.

### 1.1 Flex Sensor Voltage Dividers on Arduino Nano (`A0`–`A4`)
Wire all five 2.2" flex sensors as **5 V pull-down voltage dividers** on the Arduino Nano (ADC counts **decrease** when a finger bends, and a broken wire pulls safely to `0 V` for automatic open-circuit fault detection):

```text
Arduino Nano 5V ──► [ 2.2" Flex Sensor ] ──┬──► Arduino Nano Ax (A0..A4)
                                           ├──► 0.1 µF ceramic cap ──► Nano GND (optional)
                                           └──► R_fixed (22–47 kΩ, 1%) ──► Nano GND
```

| Finger | Arduino Nano Pin | Notes |
| :--- | :---: | :--- |
| Thumb | `A0` | 5 V pull-down divider (`22–47 kΩ`) |
| Index | `A1` | 5 V pull-down divider (`22–47 kΩ`) |
| Middle | `A2` | 5 V pull-down divider (`22–47 kΩ`) |
| Ring | `A3` | 5 V pull-down divider (`22–47 kΩ`) |
| Little | `A4` | 5 V pull-down divider (`22–47 kΩ`) |
| **USB Link** | Mini/USB-C port | Plug directly into any Raspberry Pi 3B USB port (`/dev/ttyUSB0` or `/dev/ttyACM0`, auto-detected) |

### 1.2 Raspberry Pi 3B Wiring (MPU-6050 I2C + MAX98357A I2S Speaker)

| Component | Component Pin | RPi 3B Physical Pin | BCM GPIO | Interface / Rail | Notes |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **Arduino Nano** | USB Port | Any Pi USB Port | — | USB Serial (`115200`) | Streams `A0..A4` flex readings at 50 Hz |
| **MPU-6050 (GY-521)** | `VCC` | Pin 1 | — | `3.3V` | Keeps I2C SDA/SCL safely at 3.3 V logic |
| **MPU-6050 (GY-521)** | `GND`, `AD0` | Pin 9 | — | `GND` | `AD0=GND` → I2C address `0x68` (`AD0=3.3V` → `0x69`) |
| **MPU-6050 (GY-521)** | `SDA` | Pin 3 | `GPIO 2` | `I2C1_SDA` | Hardware I2C Data |
| **MPU-6050 (GY-521)** | `SCL` | Pin 5 | `GPIO 3` | `I2C1_SCL` | Hardware I2C Clock |
| **MPU-6050 (GY-521)** | `XDA`, `XCL`, `INT` | Unconnected | — | Unused | Mount flat on back of hand, **header pins toward wrist** |
| **MAX98357A** | `VIN` | Pin 2 | — | `5V` | Add `100–470 µF` cap across 5V–GND |
| **MAX98357A** | `GND` | Pin 6 | — | `GND` | Common ground |
| **MAX98357A** | `BCLK` | Pin 12 | `GPIO 18` | `PCM_CLK` | I2S Bit Clock |
| **MAX98357A** | `LRC` | Pin 35 | `GPIO 19` | `PCM_FS` | I2S Word Clock |
| **MAX98357A** | `DIN` | Pin 40 | `GPIO 21` | `PCM_DOUT` | I2S Serial Data |
| **MAX98357A** | `SD`, `GAIN` | Unconnected | — | Floating | Mono `(L+R)/2`, 9 dB default (`no-sdmode`) |
| **External Speaker** | `+` / `-` | — | — | MAX98357A Out | 4 Ω (≥3 W) or 8 Ω (≥2 W) wired directly to MAX98357A `+`/`-`. **Never ground!** |

---

## 2. Flash the Arduino Nano & Deploy on Raspberry Pi 3B

### 2.1 Flash the Arduino Nano Sketch
1. Open [flex_glove_nano.ino](arduino/flex_glove_nano/flex_glove_nano.ino) in the **Arduino IDE**.
2. Select **Board:** `Arduino Nano`, **Processor:** `ATmega328P` (or `ATmega328P (Old Bootloader)` for CH340 clones), and your COM port.
3. Click **Upload**, then plug the Arduino Nano into any USB port on your Raspberry Pi 3B.
   - Outputs checksummed 50 Hz frames at `115200` baud: `FLEX,<a0>,<a1>,<a2>,<a3>,<a4>*<XOR_HEX>` with built-in dummy MUX-settling + 3-sample median filtering to prevent cross-finger ADC bleed.

### 2.2 Copy Project & Run Automated Raspberry Pi Setup
```bash
# Copy project to Raspberry Pi:
scp -r ./sign_glove_translator pi@<RASPBERRY_PI_IP>:~/

# On Raspberry Pi:
cd ~/sign_glove_translator
chmod +x scripts/setup_pi.sh scripts/install_service.sh
bash scripts/setup_pi.sh
sudo reboot
```

### 2.3 Verify Hardware Buses (After Reboot)
```bash
ls -la /dev/ttyUSB* /dev/ttyACM*  # Must show Arduino Nano USB port
i2cdetect -y 1                    # Must show 68 (or 69 if AD0=3.3V) for MPU-6050
aplay -l                          # Must list MAX98357A I2S playback card
```

---

## 3. Hardware Verification, 1-Step Calibration & Instant Launch

Always activate the virtual environment first from `~/sign_glove_translator`:
```bash
cd ~/sign_glove_translator
source .venv/bin/activate
```

### Step A — Test Each Hardware Module Independently
```bash
python scripts/test_arduino_nano.py  # Verify live 10-bit A0..A4 flex readings over USB
python scripts/test_flex.py          # Bend each finger & confirm smooth bar fill
python scripts/test_mpu6050.py       # Verify WHO_AM_I, |A|~1.00g, Hand Position & Motion Direction
python scripts/test_audio.py         # Verify 440 Hz & 660 Hz test tones on MAX98357A speaker
```

### Step B — Run 1-Step Flat & Normal-Position Calibration
No closed-fist step is needed. Place your gloved hand **flat, palm-down, completely still** on a table (MPU-6050 header pins toward your wrist):
```bash
python calibration/calibrate.py
```
This automatically:
1. Measures each finger's `flat_adc` and computes its exact full-bend range using the resistor-invariant voltage-divider ratio (`bend_resistance_ratio: 2.8`).
2. Measures MPU-6050 gyroscope zero-rate bias, die temperature, and normal-position gravity vector, aligning any small glove-mounting tilt cleanly to `(0, 0, +1.0 g)`.

*(You can also run 1-step calibration directly from the Web Dashboard — clicking **Calibrate Flat & Start Detection** automatically calibrates and starts live sign translation immediately!)*

### Step C — Launch Immediately & Open from Your Laptop / Hotspot Browser (No Training Needed!)
The project ships with a pre-built 1,200-sample multi-session dataset (`data/raw/`) and a pre-trained 25-class ASL classifier (`ai/models/sign_classifier.joblib`, 100% session-grouped held-out F1, ~0.6 ms latency):
```bash
python main.py
```
Because `setup_pi.sh` configures an **nginx Port 80 proxy + Avahi mDNS** and `main.py` binds to `0.0.0.0:8000`, **any device on the same local network or laptop Mobile Hotspot** can open the dashboard simply by typing the Raspberry Pi's IP address into any browser (no `:8000` port required!):
- **`http://<RASPBERRY_PI_IP>`** *(standard HTTP Port 80 — just type the Pi IP!)*
- **`http://<RASPBERRY_PI_IP>:8000`** *(direct Flask server)*
- **`http://raspberrypi.local`** *(or `http://<your-pi-hostname>.local` via mDNS)*

**How to find the Raspberry Pi's IP on a laptop Mobile Hotspot:**
1. Check your laptop's **Mobile Hotspot → Connected Devices** list (e.g., Windows shows `192.168.137.x`), **OR**
2. Listen to the MAX98357A speaker on boot (announces *"Sign language translator is ready. Dashboard address ..."* automatically), **OR**
3. Run `python scripts/network_info.py` (or `hostname -I`) on the Raspberry Pi.

For headless operation without the web UI:
```bash
python main.py --headless --auto-recognize
```

---

## 4. Urgent Local-Network Warning System (`HELP` Auto-Alert — Zero Receiver Files)

Whenever the **HELP** sign is recognized — or when you click the **Send Warning** test button in the dashboard — the Raspberry Pi immediately pushes:
> **`Urgent ! HELP the Sign Glove User Right Now`**

with **no receiver files or apps to install** on any phone or laptop:
1. **Full-Screen Blocking Windows-Critical-Error Modal (Every Phone & Laptop Viewing `http://<PI_IP>` or `https://<PI_IP>`):** Instant Server-Sent Events push (`/api/alerts/stream`) locks the screen with a high-contrast flashing crimson Windows-style Critical Error dialog that cannot be bypassed by clicking outside or pressing `Esc` until the user clicks **OK — ACKNOWLEDGE & DISMISS**.
2. **Continuous Looping Emergency Alarm & Background OS Pop-ups:** An embedded offline looping alarm rings continuously (even if the browser tab is minimized or in the background), flashes the browser tab/favicon, vibrates Android phones, and — when opened via **`https://<RASPBERRY_PI_IP>`** with **Enable Sound & OS Pop-ups** allowed — fires a persistent native OS notification (`requireInteraction: true`) right on top of other desktop/mobile apps.
3. **Glove Speaker (MAX98357A):** Plays an urgent dual-tone chime and speaks *"Urgent! Help the Sign Glove User Right Now"* out loud.

> **OS Security Note:** Modern Windows 10/11, macOS, Android, and iOS strictly block unsolicited remote pop-ups from unknown LAN devices unless a page or app is open. Keep `http://<RASPBERRY_PI_IP>` (or `https://<RASPBERRY_PI_IP>` for OS-level pop-ups over other apps) open in a browser tab on each phone/laptop — zero downloads or receiver files required.

---

## 5. Included Pre-Trained One-Handed ASL Vocabulary (25 Classes)

| Category | Pre-Trained Signs |
| :--- | :--- |
| **Static Handshape & Gravity-Orientation Signs** | `STOP` (flat upright), `WHAT` (flat palm-up), `HELP` (thumbs-up), `I` (pinky), `YOU` (index forward), `NAME` (horizontal H), `WATER` (upright W), `I_LOVE_YOU` (ILY), `OK`, `EAT` (pinched upright) |
| **Dynamic Rotational & Flexion Signs** | `HELLO` (wave), `GOODBYE` (4-finger flap), `YES` (fist nod), `NO` (3-finger tap), `THANK_YOU` (forward tilt), `GOOD` (downward palm-up flip), `BAD` (sharp downward flip), `PLEASE` (flat chest circle), `SORRY` (fist chest circle), `WANT` (palm-up curl), `DRINK` (C-hand pour tilt), `NEED` (hooked X dip), `BATHROOM` (fist roll shake), `UNDO` (backward wrist flick) |
| **Negative / Rejection Class** | `REST` (flat palm-down relaxed hand) |

*(Optional: you can still record custom samples or regenerate/retrain anytime via `python dataset/collect_data.py`, `python dataset/generate_pretrained_dataset.py`, or `python ai/train.py`.)*

---

## 6. Auto-Start on Boot, Tests & Benchmarking

```bash
# Enable systemd boot auto-start:
bash scripts/install_service.sh
sudo systemctl status sign-translator.service

# Run automated verification tests & Pi benchmark:
python -m unittest discover -s tests -v
python scripts/benchmark_pi.py --duration 10
```

---

## 7. Troubleshooting

| Symptom | Likely Cause | Fix |
| :--- | :--- | :--- |
| `No Arduino Nano USB serial port found` | Cable power-only, Nano unpluggable, or missing `dialout` group | Use a data USB cable, check `ls /dev/ttyUSB* /dev/ttyACM*`, reboot after `setup_pi.sh` |
| `timed out waiting for FLEX frame` | Sketch not flashed or wrong baud rate | Flash `arduino/flex_glove_nano/flex_glove_nano.ino` @ `115200` baud |
| `i2cdetect -y 1` is blank or shows `69` | I2C off / swapped SDA-SCL / `AD0` pulled HIGH | Verify `dtparam=i2c_arm=on`, Pin 1 (3.3 V), Pin 3 (SDA), Pin 5 (SCL); if `69`, set `"i2c_address": "0x69"` in `config/settings.json` |
| No audio from MAX98357A speaker | I2S overlay not loaded or HDMI selected as card 0 | Check `aplay -l`, re-run `setup_pi.sh` + `sudo reboot`; `"alsa_device": "auto"` auto-selects `plughw:<card>,0` |
| Flex bars move backwards or barely reach 100% | Inverted divider or different flex sensor bend ratio | Adjust `divider_polarity` (`"decreasing"` / `"increasing"`) or `bend_resistance_ratio` (default `2.8`) in `config/settings.json` and re-run flat calibration |
| Wrong Hand Position reported on dashboard | MPU-6050 mounted rotated on glove | Re-run 1-step flat calibration, or remap `hardware.mpu6050.axis_map` in `config/settings.json` |
| Cannot open `http://<PI_IP>` from laptop browser | Service not running, wrong hotspot IP, or Port 80 proxy missing | Confirm laptop & Pi are on the same hotspot/Wi-Fi, run `python scripts/network_info.py`, verify `sudo systemctl status nginx sign-translator.service`, or try `http://<PI_IP>:8000` |
