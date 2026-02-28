This hardware documentation categorizes the equipment to serve as a comprehensive reference for your workspace.

## Core System and Power

| Name | Manufacturer | Description | Capabilities |
| --- | --- | --- | --- |
| Raspberry Pi 5 16GB RAM | Raspberry Pi | The main single-board computer serving as the central processing unit | Provides high-performance computing, GPIO access, and manages all connected hardware peripherals |
| Active Cooler | Raspberry Pi | Combined heatsink and blower fan specifically designed for the Pi 5 | Keeps the processor temperature stable under heavy workloads to prevent thermal throttling |
| 27W USB-C Power Supply | Raspberry Pi | Official white power adapter delivering 5.1V and 5A | Ensures stable power delivery required for the Pi 5 alongside multiple USB or GPIO accessories |
| UPS HAS Uninterruptible Power Supply | Generic/HAT | Battery backup module | Keeps the system running seamlessly during power outages or when physically moving the device |
| SanDisk High Endurance microSDXC 256GB | SanDisk | Heavy-duty storage card packaged with an adapter | Stores the operating system and reliably handles continuous data logging operations |

## Qwiic Ecosystem and Connectors

| Name | Manufacturer | Description | Capabilities |
| --- | --- | --- | --- |
| Qwiic SHIM for Raspberry Pi | SparkFun | Small breakout board that friction-fits onto the GPIO pins | Adds a standard Qwiic I2C connector to the Pi without requiring any soldering |
| Qwiic Kabel Kit | SparkFun | Assortment of standard 4-pin cables | Connects various Qwiic-enabled sensors to the SHIM or to each other in a daisy-chain configuration |

## Sensors and Input Modules

| Name | Manufacturer | Description | Capabilities |
| --- | --- | --- | --- |
| BME688 | Adafruit | Multi-functional environmental breakout board | Measures ambient temperature, relative humidity, barometric pressure, and detects volatile organic compounds |
| Qwiic PIR Sensor 1uA | SparkFun | Passive Infrared motion sensor featuring ultra-low power consumption | Detects movement of people or animals by sensing changes in background infrared radiation |
| Qwiic dToF Imager TMF8820 | SparkFun | Direct Time-of-Flight optical sensor | Measures precise distances to objects and detects presence using rapid laser light pulses |
| Qwiic Dynamic NFC/RFID Tag | SparkFun | Reprogrammable contactless communication tag | Allows data exchange between the Pi via I2C and a smartphone or external reader via NFC |
| INMP441 MEMS Omnidirectional Microphone | Generic | Digital microphone module utilizing the I2S audio interface | Captures clear audio input directly to the Pi without needing a separate analog-to-digital sound card |

## Vision and Display

| Name | Manufacturer | Description | Capabilities |
| --- | --- | --- | --- |
| Touch Display 2 7-inch Portrait | Raspberry Pi | Official touchscreen monitor | Provides a visual interface and registers touch inputs for standalone interactive applications |
| Gehäuse für Pi 5 und 7" Touchdisplay | Waveshare | Modular black enclosure | Safely houses the Pi 5 and the screen together while maintaining physical compatibility with hardware HATs |
| AI Camera | Raspberry Pi | Advanced camera module with onboard neural network processing | Captures images and video while offloading complex machine learning vision tasks directly to the camera sensor |
| Camera Cable Standard to Mini 300mm | Raspberry Pi | Ribbon cable adapting standard camera pinouts | Carries high-speed MIPI data between the camera unit and the smaller connector on the main board |

## Audio Output

| Name | Manufacturer | Description | Capabilities |
| --- | --- | --- | --- |
| I2S 3W Class D Amplifier MAX98357A | Adafruit | Digital audio amplifier breakout board | Converts digital I2S audio signals from the Pi into analog signals to drive a speaker directly |
| Mono-Gehäuselautsprecher 3W 4 Ohm | Adafruit | Enclosed speaker unit | Produces physical sound and voice feedback when wired to the Class D amplifier |

---
