# Smart Vision IoT

A Python program uses a webcam and YOLOv8 to detect a person, a cell phone or a
bottle in real time. It then turns the matching LED on or off on an ESP32
through MQTT.

> The ESP32 and the LEDs are **simulated in [Wokwi](https://wokwi.com)**. The
> webcam, the YOLOv8 detection and the MQTT messages are real.

![Wokwi circuit with the red and blue LEDs lit](figures/03_led_telephone_bouteille.png)

*The red and blue LEDs are on: a phone and a bottle are detected.*

The webcam video is not shown for privacy reasons, but anyone can run the
program to see it.

## Features

- Real-time detection of three object classes with YOLOv8, on CPU.
- Anti-flicker filter: an LED changes only after several matching frames.
- Commands confirmed by the ESP32, and sent again if no confirmation arrives.
- Network traffic handled outside the video loop.
- Automatic reconnection to Wi-Fi and to the MQTT broker.
- LEDs turned off when the program closes.
- Video window with bounding boxes, FPS and confirmed LED states.
- Demo mode that replaces the broker and the ESP32 with a local simulation.

## Architecture

```mermaid
flowchart LR
    A[Webcam] --> B[YOLOv8<br/>Python on the PC]
    B -->|ON / OFF| C[MQTT broker]
    C -->|ON / OFF| D[ESP32<br/>simulated in Wokwi]
    D --> E[3 LEDs]
    D -.->|LED states| C
    C -.->|confirmation| B
```

Only LED commands, LED states and the presence of the ESP32 go through the
broker. No image leaves the PC.

## Objects, LEDs and topics

| YOLO class | LED | GPIO | Command topic |
|---|---|---|---|
| `person` | green | 25 | `smart-vision-iot/<id>/cmd/person` |
| `cell phone` | red | 26 | `smart-vision-iot/<id>/cmd/phone` |
| `bottle` | blue | 27 | `smart-vision-iot/<id>/cmd/bottle` |

Commands are `ON` or `OFF`. The ESP32 publishes on two other topics:

| Topic | Content |
|---|---|
| `smart-vision-iot/<id>/status` | state of the three LEDs, in JSON |
| `smart-vision-iot/<id>/online` | `online`, or `offline` (MQTT Last Will) |

Each LED has its own 220 Ω resistor, and all cathodes are connected to GND.

![Wokwi circuit with all LEDs off](figures/01_circuit_wokwi.png)

*The circuit at rest: all LEDs are off.*

## Technologies

- **PC:** Python, Ultralytics YOLOv8, PyTorch (CPU), OpenCV, paho-mqtt, pytest
- **ESP32:** C++, Arduino framework, PlatformIO, PubSubClient
- **Simulation and network:** Wokwi for VS Code, HiveMQ public MQTT broker

```text
smart-vision-iot/
├── src/main.cpp           ESP32 firmware
├── diagram.json           Wokwi circuit
├── wokwi.toml             Wokwi configuration
├── platformio.ini         Firmware build configuration
├── mqtt.example.ini       Template for the MQTT settings
├── python/
│   ├── main.py            Main program
│   ├── config.py          Settings and command-line options
│   ├── detector.py        YOLOv8 detection
│   ├── state.py           Anti-flicker filter
│   ├── esp_client.py      MQTT commands and confirmation
│   ├── display.py         Boxes, FPS and LED states
│   ├── fake_esp32.py      Simulated broker and ESP32 (demo mode, tests)
│   ├── init_config.py     Creates mqtt.ini
│   └── requirements.txt
├── tests/                 pytest tests
├── figures/               Screenshots
└── docs/                  Project log and report (in French)
```

## Installation

Developed on Ubuntu 22.04 with Python 3.10. You need a webcam, and VS Code with
the [PlatformIO](https://platformio.org/install/ide?install=vscode) and
[Wokwi](https://docs.wokwi.com/vscode/getting-started) extensions.

1. Get the project and create the Python environment:

   ```bash
   git clone https://github.com/ismailoubraim/smart-vision-iot.git
   cd smart-vision-iot
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. Install the CPU version of PyTorch **first**, then the other packages.
   Otherwise, pip may download the much larger CUDA version.

   ```bash
   pip install torch==2.14.1 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cpu
   pip install -r python/requirements.txt
   ```

3. Create `mqtt.ini`, which contains your own random device ID:

   ```bash
   python python/init_config.py
   ```

4. Compile the firmware:

   ```bash
   ~/.platformio/penv/bin/pio run
   ```

`mqtt.ini` is read by both the Python program and PlatformIO. After any change
to this file, compile the firmware again.

## Usage

1. Open the project folder in VS Code, press **F1** and choose
   **Wokwi: Start Simulator**. The extension may ask you to activate a license.
2. Wait for `MQTT connecte, en attente de commandes` in the simulator terminal.
3. Keep the simulator visible, and run this in a separate terminal:

   ```bash
   source .venv/bin/activate
   python python/main.py
   ```

   The YOLOv8n model is downloaded on the first run.
4. Show a person, a phone or a bottle to the webcam.
5. Press **Esc** or **q** in the video window to turn the LEDs off and quit.

To try the program without Wokwi or a broker (a webcam or a video is still
needed):

```bash
python python/main.py --demo
```

| Option | Default | Purpose |
|---|---|---|
| `--model` | `yolov8n.pt` | YOLO model |
| `--confidence` | `0.4` | Minimum confidence |
| `--source` | `0` | Webcam number, video file or URL |
| `--frames-on` | `3` | Matching frames before turning an LED on |
| `--frames-off` | `8` | Matching frames before turning an LED off |
| `--demo` | off | Simulate the broker and the ESP32 |
| `--no-window` | off | Run without the video window |

If the default broker is unavailable, set `broker = test.mosquitto.org` in
`mqtt.ini`, compile the firmware again and restart the simulator.

## How the project was built

1. **Environment:** checked Python, PlatformIO, the webcam and disk space.
2. **Structure:** created the Git repository, the folders and the license.
3. **Firmware and circuit:** adapted the original ESP8266 code to the ESP32 and
   drew the Wokwi circuit.
4. **Python setup:** installed PyTorch for CPU and tested the webcam.
5. **Detection:** tested YOLOv8 alone, then connected it to the state filter,
   the network client and the display.
6. **Tests:** wrote pytest tests that need no webcam, model or network.
7. **HTTP to MQTT:** replaced HTTP after port forwarding to the simulator failed.
8. **Final trials:** tested the three objects in front of the webcam with the
   Wokwi simulator.

## Results

The three objects were tested in front of the webcam with the simulator visible:

| Test | Expected | Result |
|---|---|---|
| Person | green LED on | passed |
| Phone | red LED on | passed |
| Bottle | blue LED on | passed |
| Closing with Esc | all LEDs off | passed |

![Wokwi circuit with the green LED lit](figures/02_led_personne.png)

*The green LED is on: a person is detected. The image at the top of this page
shows the result for a phone and a bottle.*

![Terminal log with LED states and two ESP32 disconnections](figures/04_terminal_mqtt.png)

*MQTT log of the Python program, with messages in French: `hors ligne` means
offline and `en ligne` means online.*

The ESP32 goes offline twice in this log, at 19:15:27 and 19:16:20. This is a
limit of the simulation: Wokwi pauses when its window is hidden. When the ESP32
comes back, at 19:15:39 and 19:16:22, it automatically publishes the state of
the three LEDs again. The Python program compares it with the state it wants and
sends a command only for the LEDs that differ.

Measurements on a laptop with an Intel Core i5-6200U and no NVIDIA GPU:

| Measurement | Value |
|---|---|
| YOLOv8n inference, 640 × 480 image | 102 ms on average over 40 runs (about 9.8 images/s) |
| Command to confirmation, through the public broker | 270 to 1828 ms over 6 commands |
| Firmware size | 13.7% of RAM, 57.2% of flash |

These delays come from a few trials and depend on the network and the
simulation. They are not a benchmark.

## Tests

The 28 tests run locally. They cover the anti-flicker filter, the MQTT client
logic and the settings, without a webcam, a model or a network connection.

```bash
source .venv/bin/activate
pip install -r requirements-test.txt
pytest
```

## Technical choices

- **YOLO runs on the PC.** The ESP32 has about 520 KB of internal RAM, while the
  YOLOv8n file alone is about 6 MB. The PC does the computing and the ESP32
  controls the outputs.
- **Anti-flicker filter.** YOLO can miss an object in a single frame. An LED
  turns on after 3 matching frames in a row and off after 8.
- **Network outside the video loop.** The paho-mqtt thread handles the
  connection, so a slow network does not freeze the video.
- **Desired and confirmed states.** The program compares the state it wants with
  the state published by the ESP32. While they differ, it sends the command
  again after 2 seconds.
- **MQTT instead of HTTP.** The first version used an HTTP server on the ESP32.
  The PC had to reach the simulated network through Wokwi port forwarding, but
  the connections were reset and the exact cause was not found. With MQTT, the
  PC and the ESP32 both open outgoing connections to a broker, so port
  forwarding is no longer needed.

## Limitations

- The ESP32 and the LEDs are simulated in Wokwi. The project has not been tested
  on real hardware.
- When the simulator window is hidden, the simulation pauses and the ESP32
  disconnects from the broker. It reconnects when the window is visible again.
- The MQTT broker is public, without authentication or encryption. Anyone who
  knows the device ID can control the LEDs, so `mqtt.ini` is not published.
- If the Python program is killed abruptly, or if the ESP32 is offline at that
  moment, the LEDs may stay on.

## Possible improvements

- Test the firmware on a real ESP32.
- Use a private broker with a password and TLS.
- Measure detection accuracy on a set of labelled images.
- Speed up inference with an optimized model format such as OpenVINO or ONNX.

## Background and license

This personal project is based on a university lab exercise, originally written
for a NodeMCU ESP8266 and HTTP.

It is distributed under the [AGPL-3.0 license](LICENSE), the license used by
Ultralytics YOLOv8.
