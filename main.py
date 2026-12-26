"""IoT-Triggered Network Port Control: button -> Wi-Fi -> MQTT."""
import time
import network
from machine import I2C, Pin
from umqtt.simple import MQTTClient

WIFI_SSID = "your-wifi-name"
WIFI_PASS = "your-wifi-password"
BROKER = "192.168.1.100"  # your PC's IP address
MQTT_USER = "pico"
MQTT_PASS = "pico"

button = Pin(13, Pin.IN, Pin.PULL_UP)  # button between GP13 and GND
led = Pin(14, Pin.OUT, value=0)  # red LED through 220 ohm


class LCD:
    def __init__(self):
        self.i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=100000)
        found = self.i2c.scan()
        if not found:
            raise RuntimeError("LCD not found: check wiring")
        self.addr = found[0]
        time.sleep_ms(50)
        for nibble in (0x30, 0x30, 0x30, 0x20):
            self._nibble(nibble)
            time.sleep_ms(5)
        for cmd in (0x28, 0x0C, 0x06, 0x01):
            self._byte(cmd)
            time.sleep_ms(2)

    def _nibble(self, value, rs=0):
        data = value | rs | 0x08  # backlight on
        self.i2c.writeto(self.addr, bytes([data | 0x04]))
        self.i2c.writeto(self.addr, bytes([data]))

    def _byte(self, value, rs=0):
        self._nibble(value & 0xF0, rs)
        self._nibble((value << 4) & 0xF0, rs)

    def show(self, line1, line2=""):
        for start, text in ((0x80, line1), (0xC0, line2)):
            self._byte(start)
            for char in "{:<16}".format(text)[:16]:
                self._byte(ord(char), 1)


lcd = LCD()
wlan = network.WLAN(network.STA_IF)
wlan.active(True)


def connect():
    """Return a connected MQTT client, or None if it fails."""
    lcd.show("Connecting...")
    if not wlan.isconnected():
        wlan.connect(WIFI_SSID, WIFI_PASS)
        for _ in range(20):
            if wlan.isconnected():
                break
            time.sleep(0.5)
    if not wlan.isconnected():
        print("Wi-Fi failed")
        return None
    try:
        client = MQTTClient("pico-button", BROKER, user=MQTT_USER,
                            password=MQTT_PASS, keepalive=60)
        client.connect()
        print("MQTT connected!")
        return client
    except Exception as error:
        print("MQTT error:", error)
        return None


client = connect()
was_pressed = False
last_ping = time.ticks_ms()

while True:
    if client is None:
        lcd.show("No connection", "Retrying...")
        time.sleep(3)
        client = connect()
        continue

    pressed = not button.value()
    try:
        if pressed and not was_pressed:
            client.publish("serverroom/button", "toggle")
            print("Button sent")
            led.value(1)
            lcd.show("Emergency button", "pressed")
            time.sleep(3)
            led.value(0)
        else:
            lcd.show("System ready", "Press button")

        if time.ticks_diff(time.ticks_ms(), last_ping) > 30000:
            client.ping()
            last_ping = time.ticks_ms()
        client.check_msg()
    except OSError as error:
        print("Connection lost:", error)
        client = None

    was_pressed = pressed
    time.sleep_ms(100)
