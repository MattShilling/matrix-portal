# SPDX-FileCopyrightText: 2020 Melissa LeBlanc-Williams, written for Adafruit Industries
#
# SPDX-License-Identifier: Unlicense
"""
This example checks the current Bitcoin price and displays it in the middle of the screen
"""

import gc
import rtc
import time
import board
import busio
import displayio
import terminalio
import train_schedule
from digitalio import DigitalInOut

import adafruit_connection_manager
from adafruit_esp32spi import adafruit_esp32spi
from adafruit_esp32spi import adafruit_esp32spi_wifimanager

from adafruit_matrixportal.graphics import Graphics
from adafruit_display_text.bitmap_label import Label

from adafruit_display_shapes.rect import Rect
from adafruit_display_shapes.circle import Circle
from adafruit_display_shapes.triangle import Triangle


TIME_API = "http://worldtimeapi.org/api/timezone/US/Pacific"


def get_time(wifi: adafruit_esp32spi_wifimanager.ESPSPI_WiFiManager):
    now = time.struct_time((0, 0, 0, 0, 0, 0, 0, 0, 0))

    # Ping google for luck.
    # This ESP driver (or the device itself) has been failing.
    # This is purely superstitious.
    print(f"ping google.com: {wifi.ping('google.com')} ms.")

    response = None
    json = None
    try:
        print("Fetching json from", TIME_API)
        response = wifi.get(TIME_API, timeout=5)

    except Exception as e:
        adafruit_connection_manager.connection_manager_close_all(
            wifi._requests._connection_manager._socket_pool
        )
        print("Failed to get data: ", e)
        return now, False

    try:
        json = response.json()
        current_time = json["datetime"]
        the_date, the_time = current_time.split("T")
        year, month, mday = [int(x) for x in the_date.split("-")]
        the_time = the_time.split(".")[0]
        hours, minutes, seconds = [int(x) for x in the_time.split(":")]

        # We can also fill in these extra nice things
        year_day = json["day_of_year"]
        week_day = json["day_of_week"]
        is_dst = json["dst"]

        now = time.struct_time(
            (year, month, mday, hours, minutes, seconds, week_day, year_day, is_dst)
        )
        print(now)

    except Exception as e:
        print("Failed to parse JSON data: ", e)

    return now, True


def update_time(
    splash: displayio.Group, idx, station, schedule, time_recent_valid, time_ever_valid
):    
    current_time = time.localtime()

    # Don't show anything with an ETA in 10 minutes. Assume we will miss it.
    missed_threshold = 10
    minimum_eta = 100000
    for arrival in schedule:
        eta_minutes = arrival.tm_min - current_time.tm_min
        eta_minutes += (arrival.tm_hour * 60) - (current_time.tm_hour * 60)
        if eta_minutes < minimum_eta and eta_minutes > missed_threshold:
            minimum_eta = eta_minutes

    label = f" {station}: ??"

    if not time_ever_valid:
        label = f" {station}: ??"
    elif time_ever_valid and not time_recent_valid:
        label = f" {station}: {minimum_eta}?"
    else:
        label = f" {station}: {minimum_eta}"

    splash[idx] = Label(
        terminalio.FONT,
        text=label,
        scale=1,
        anchored_position=splash[idx].anchored_position,
        line_spacing=1.25,
        anchor_point=(0, 0.5),
        color=0xFFFFFF,
    )

    return minimum_eta


esp = adafruit_esp32spi.ESP_SPIcontrol(
    busio.SPI(board.SCK, board.MOSI, board.MISO),
    DigitalInOut(board.ESP_CS),
    DigitalInOut(board.ESP_BUSY),
    DigitalInOut(board.ESP_RESET),
)

wifi = adafruit_esp32spi_wifimanager.ESPSPI_WiFiManager(
    esp,
    {"ssid": "trickortreat", "password": "livelycheese411"},
    status_pixel=None,
    debug=True,
)

graphics = Graphics(
    bit_depth=2,
    width=64,
    height=32,
    alt_addr_pins=None,
    color_order="RGB",
    serpentine=True,
    tile_rows=1,
    rotation=0,
    debug=False,
)

rect = Rect(0, 0, 64, 32, outline=0xFFFFFF)
graphics.splash.append(rect)

ant = Label(
    terminalio.FONT,
    text="BOOTING...",
    scale=1,
    anchored_position=(5, 8),
    line_spacing=1.25,
    anchor_point=(0, 0.5),
    color=0xFFFFFF,
)
graphics.splash.append(ant)

sf = Label(
    terminalio.FONT,
    text="BOOTING...",
    scale=1,
    anchored_position=(5, 23),
    line_spacing=1.25,
    anchor_point=(0, 0.5),
    color=0xFFFFFF,
)
graphics.splash.append(sf)

def tri_up_left(start_y):
    # Ex: Triangle(3,3, 4,5, 5,3, fill=0xFF0000)
    left_x = 1
    right_x = 3
    height = 1
    middle_x = round((right_x - left_x + 1) / 2)
    return Triangle(left_x,start_y+height, middle_x,start_y, right_x,start_y+height, fill=0xFF0000)

def tri_down_left(start_y):
    # Ex: Triangle(3,3, 4,5, 5,3, fill=0xFF0000)
    left_x = 1
    right_x = 3
    height = 2
    middle_x = round((right_x - left_x + 1) / 2)
    return Triangle(left_x,start_y, middle_x,start_y+height, right_x,start_y, fill=0xFF0000)

for i in range(0, 10):
    graphics.splash.append(tri_up_left(i * 3 + 1))

recent_valid = False
ever_valid = False
cycle_count = 0
cycle_rate_hz = 10
sleep_period = 1 / cycle_rate_hz

while True:
    # Check time every 5 minutes or until we get a valid response to intialize our clock.
    if (cycle_count % (5 * 60 * cycle_rate_hz) == 0) or not ever_valid:
        graphics.splash[1] = Rect(0, 0, 64, 32, outline=0xFF00FF)
        now, recent_valid = get_time(wifi)
        graphics.splash[1] = Rect(0, 0, 64, 32, outline=0xFFFFFF)
        if recent_valid:
            rtc.RTC().datetime = now
            ever_valid = True

    # Northbound.
    nb = update_time(graphics.splash, 2, "ANT", train_schedule.nb, recent_valid, ever_valid)

    ct = time.localtime()
    trains_left = 0
    for st in train_schedule.nb:
        if st.tm_hour > ct.tm_hour:
            trains_left += 1
        elif st.tm_hour == ct.tm_hour:
            if st.tm_min > ct.tm_min:
                trains_left += 1

    # Pop any trains off that are already gone.
    ts_rendered = len(graphics.splash) - 4
    if trains_left < ts_rendered:
        for i in range(0, ts_rendered - trains_left):
            graphics.splash.pop()

    # Southbound.
    sb = update_time(graphics.splash, 3, "SF ", train_schedule.sb, recent_valid, ever_valid)

    gc.collect()
    time.sleep(sleep_period)
    cycle_count += 1
