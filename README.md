# IoT-Triggered Network Port Control

## Video Demo
 
[![Watch the video demo](https://img.youtube.com/vi/ZD8V-NSmHO0/hqdefault.jpg)](https://www.youtube.com/watch?v=ZD8V-NSmHO0)

[Watch on YouTube](https://www.youtube.com/watch?v=ZD8V-NSmHO0)

## Project Overview

A physical button on a Raspberry Pi Pico 2 W controls a port on a Cisco switch. Pressing the button sends an MQTT message over Wi-Fi, through a Cisco access point. A Python script receives it, logs into the switch over SSH and shuts down the server port (Fa0/4). Pressing again turns the port back on.

## Features

- Emergency button that toggles a switch port
- LCD status messages and a red LED that lights for 3 seconds
- MQTT messaging with username and password
- Network automation with Python and Netmiko
- SSH access limited to the automation PC
- Wi-Fi on a dedicated IoT VLAN (WPA2-AES)
- UPS battery backup for the Pico

## Hardware

| Device | Model |
|---|---|
| Microcontroller | Raspberry Pi Pico 2 W |
| Switch | Cisco Catalyst 2960-C (WS-C2960C-8PC-L) |
| Access point | Cisco AIR-LAP1142N-E-K9 (autonomous firmware) |
| UPS | UPS Pico Lite V0.4 with 18650 cell |
| Display | 1602 I2C LCD |
| Other | Push button, red LED, 220 ohm resistor, breadboard, jumper wires |

## Architecture

```
Button -> Pico 2 W ~~Wi-Fi~~> AP -> 2960-C -> PC (Mosquitto + Python)
                                      ^                 |
                                      +------ SSH ------+   (shuts/enables Fa0/4)
```

| Switch port | Connected to | Mode |
|---|---|---|
| Fa0/1 | Management PC | Access, VLAN 10 |
| Fa0/2 | Access point | Trunk, VLANs 10 and 30, native 10 |
| Fa0/3 | PC (192.168.30.10) | Access, VLAN 30 |
| Fa0/4 | Server port (controlled) | Toggled by the button |

The Pico gets its address by DHCP on VLAN 30. The switch is 192.168.30.1.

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
ip dhcp excluded-address 192.168.30.1 192.168.30.29
ip dhcp pool IOT
 network 192.168.30.0 255.255.255.0
vlan 10
 name MGMT
vlan 30
 name IOT
interface Vlan10
 ip address 192.168.10.1 255.255.255.0
interface Vlan30
 ip address 192.168.30.1 255.255.255.0
interface FastEthernet0/1
 switchport mode access
 switchport access vlan 10
interface FastEthernet0/2
 description AP
 switchport trunk native vlan 10
 switchport trunk allowed vlan 10,30
 switchport mode trunk
interface FastEthernet0/3
 description PC
 switchport mode access
 switchport access vlan 30
!
ip domain-name lab.local
crypto key generate rsa modulus 2048
ip ssh version 2
username auto privilege 15 secret Pass123
access-list 10 permit 192.168.30.10
line vty 0 15
 login local
 transport input ssh
 access-class 10 in
```

## Access Point Configuration

```
dot11 ssid IoT
 vlan 30
 authentication open
 authentication key-management wpa version 2
 guest-mode
 wpa-psk ascii <WIFI_PASSWORD>
interface Dot11Radio0
 encryption vlan 30 mode ciphers aes-ccm
 ssid IoT
interface Dot11Radio0.30
 encapsulation dot1Q 30
 bridge-group 30
interface GigabitEthernet0.30
 encapsulation dot1Q 30
 bridge-group 30
```

## Software Setup

1. **Broker:** install Eclipse Mosquitto, create a user, set `listener 1883`, `allow_anonymous false` and `password_file`, and allow TCP 1883 from the local network.
2. **Pico:** install MicroPython and `umqtt.simple`. Set the Wi-Fi details, broker address and MQTT login in `main.py`, then save it to the Pico.
3. **PC:**

```
python -m pip install paho-mqtt "netmiko<4.8" "paramiko<5"
python port_button.py
```

The script asks for the switch and MQTT passwords, so they are not stored in it. Paramiko 5 removed the SHA-1 key exchange that this switch requires, so older versions are pinned. Use this only on an isolated lab network.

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
- The switch software only supports SHA-1 based SSH key exchange.
- Anyone with access to the button can toggle the port.

## Future Improvements

- Add TLS to MQTT
- Upgrade the switch software or hardware to remove SHA-1 SSH
- Report the real port state back to the LCD and LED
- Log each event with a timestamp
- Back up the switch configuration automatically

## Screen Captures and Photos

### MQTT traffic in Wireshark

This capture shows the Raspberry Pi Pico 2 W (192.168.1.107) communicating with the Mosquitto broker on my PC (192.168.1.100) over TCP port 1883. It was taken during early testing on a home Wi-Fi network, before moving to the Cisco IoT VLAN.

Each button press sends an MQTT Publish message to the topic `serverroom/button`. The broker's computer replies with a TCP ACK, and the broker delivers the message to subscribed scripts. The capture also shows an ARP exchange, where the PC asks which MAC address belongs to the Pico's IP address. The traffic is unencrypted.

<img width="1788" height="260" alt="MQTT publish messages in Wireshark" src="https://github.com/user-attachments/assets/2f3a468a-7fed-4484-acab-2f1385dbec6c" />

<img width="997" height="303" alt="Wireshark capture between the Pico and the broker" src="https://github.com/user-attachments/assets/463a20a4-a75d-40c7-a2ed-2f889b952d97" />

## Other pictures

<img width="1200" height="1600" alt="21" src="https://github.com/user-attachments/assets/990c9b6a-409a-48b4-b021-eb2674878604" />
<img width="1200" height="1600" alt="111" src="https://github.com/user-attachments/assets/8d907075-0d8e-4c2b-91de-6764d0b98fd4" />
<img width="1600" height="1200" alt="123" src="https://github.com/user-attachments/assets/5554ab06-3149-42bd-8751-09608f3c44e9" />

