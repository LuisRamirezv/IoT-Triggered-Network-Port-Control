# IoT-Triggered Network Port Control

## Project Overview

A physical button on a Raspberry Pi Pico 2 W controls a port on a Cisco switch. Pressing the button sends an MQTT message over Wi-Fi. A Python script receives it, logs into the switch over SSH and shuts down the server port (Fa0/4). Pressing again turns the port back on.

## Features

- Emergency button that toggles a switch port
- LCD status messages
- Red LED that lights for 3 seconds on each press
- MQTT messaging with username and password
- Network automation with Python and Netmiko
- SSH access limited to the automation PC
- UPS battery backup for the Pico

## Hardware

| Device | Model |
|---|---|
| Microcontroller | Raspberry Pi Pico 2 W |
| Switch | Cisco Catalyst 2960-C (WS-C2960C-8PC-L) |
| UPS | UPS Pico Lite V0.4 with 18650 cell |
| Display | 1602 I2C LCD |
| Other | Push button, red LED, 220 ohm resistor, breadboard, jumper wires |

## Architecture

```
Button -> Pico 2 W ~~Wi-Fi~~> Mosquitto (PC) -> Python script --SSH--> 2960-C -> Fa0/4
```

The Pico connects to a Wi-Fi network that can reach the PC. The PC is also wired to the switch (Fa0/3, 192.168.30.10) for SSH to 192.168.30.1.

## Wiring

| Component | Pico connection | Physical pin |
|---|---|---|
| UPS VSYS / GND | VSYS / GND | 39 / 38 |
| LCD VCC / GND | 3V3 / GND | 36 / 3 |
| LCD SDA / SCL | GP4 / GP5 | 6 / 7 |
| Button | GP13 and GND | 17 / 18 |
| LED (through 220 ohm) | GP14 and GND | 19 / 23 |

Do not connect the Pico's USB while the UPS is feeding VSYS.

## Switch Configuration

```
vlan 30
 name IOT
interface Vlan30
 ip address 192.168.30.1 255.255.255.0
 no shutdown
interface FastEthernet0/3
 description PC
 switchport mode access
 switchport access vlan 30
interface FastEthernet0/4
 description SERVER
!
ip domain-name lab.local
crypto key generate rsa modulus 2048
ip ssh version 2
username auto privilege 15 secret <STRONG_PASSWORD>
access-list 10 permit 192.168.30.10
line vty 0 15
 login local
 transport input ssh
 access-class 10 in
```

## Software Setup

1. **Broker:** install Eclipse Mosquitto, create a user, set `listener 1883`, `allow_anonymous false` and `password_file`, and allow TCP 1883 from the local network.
2. **Pico:** install MicroPython and `umqtt.simple`. Set the Wi-Fi details, broker address and MQTT login in `main.py`, then save it to the Pico.
3. **PC:**

```
pip install paho-mqtt netmiko
python port_button.py
```

The script asks for the switch and MQTT passwords, so they are not stored in it.

## Testing

| Step | Expected result |
|---|---|
| Power on the Pico | LCD shows "System ready" |
| Press the button | LED lights, LCD shows "Emergency button pressed" |
| Script receives the message | Fa0/4 is shut down |
| Press again | Fa0/4 is re-enabled |
| `show interfaces status` | Fa0/4 shows "disabled" while shut down |

## Security Notes

- MQTT traffic is not encrypted, so use this on a trusted lab network only.
- Anyone with access to the button can toggle the port.

## Future Improvements

- Add TLS to MQTT
- Report the real port state back to the LCD and LED
- Log each event with a timestamp
- Back up the switch configuration automatically

## Screen captures and photos

- MQTT publish captured in Wireshark: the button press is sent unencrypted to the Mosquitto broker on TCP 1883.
<img width="1788" height="260" alt="image" src="https://github.com/user-attachments/assets/2f3a468a-7fed-4484-acab-2f1385dbec6c" />

- This capture shows the communication between the Raspberry Pi Pico 2 W (192.168.1.107) and the Mosquito broker on my PC (192.168.1.100) over TCP port 1883. Each time the button is pressed, the Pico sends a MQTT Publish message to the topic serverroom/button. The broker's computer replies with a TCP ACK, confirming the data arrived. Then, the broker delivers the message to any script subscribed to that topic. Also the capture shows an ARP exchange, where the PC asks which MAC address belongs to the Pico's IP address.

<img width="997" height="303" alt="Screenshot 2026-12-26 214914" src="https://github.com/user-attachments/assets/463a20a4-a75d-40c7-a2ed-2f889b952d97" />
