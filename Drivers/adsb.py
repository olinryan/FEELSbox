#!/usr/bin/env python3

import json
import time
import os

import serial
import sys
from rgbmatrix import RGBMatrix, RGBMatrixOptions, graphics

# ===== SERIAL PORT CONFIG =====
SERIAL_PORT = "/dev/ttyAMA0"
BAUDRATE = 9600

# ===== MATRIX SETUP =====
options = RGBMatrixOptions()
options.rows = 32
options.cols = 64
options.chain_length = 2
options.parallel = 1
options.hardware_mapping = 'adafruit-hat'
options.led_rgb_sequence = 'RBG'
options.pixel_mapper_config = 'Rotate:180'

matrix = RGBMatrix(options = options)
canvas = matrix.CreateFrameCanvas()

# to start, run in shell:
# systemctl status readsb --no-pager
# to  kill run:
# sudo systemctl stop readsb
AIRCRAFT_FILE = "/run/readsb/aircraft.json"


def get_aircraft():
	try:
		with open(AIRCRAFT_FILE, "r") as f:
			data = json.load(f)

		return data.get("aircraft", [])

	except (FileNotFoundError, json.JSONDecodeError):
		return []


def print_aircraft(aircraft):

	os.system("clear")

	print("=" * 100)
	print("ADS-B AIRCRAFT")
	print("=" * 100)
	print()

	if not aircraft:
		print("No aircraft currently detected.")
		return

	print(
		f"{'ICAO':<8}"
		f"{'CALLSIGN':<10}"
		f"{'REG':<10}"
		f"{'TYPE':<10}"
		f"{'ALT':>8}"
		f"{'SPD':>8}"
		f"{'HDG':>8}"
		f"{'LAT':>12}"
		f"{'LON':>12}"
	)

	print("-" * 100)

	for a in aircraft:

		icao = a.get("hex", "")
		callsign = a.get("flight", "").strip()

		registration = a.get("r", "")
		aircraft_type = a.get("t", "")

		altitude = a.get("alt_baro", "")
		speed = a.get("gs", "")
		heading = a.get("track", "")

		lat = a.get("lat", "")
		lon = a.get("lon", "")

		if isinstance(altitude, (int, float)):
			altitude = f"{altitude:.0f}"

		if isinstance(speed, (int, float)):
			speed = f"{speed:.0f}"

		if isinstance(heading, (int, float)):
			heading = f"{heading:.0f}"

		if isinstance(lat, (int, float)):
			lat = f"{lat:.4f}"

		if isinstance(lon, (int, float)):
			lon = f"{lon:.4f}"

		print(
			f"{icao:<8}"
			f"{callsign:<10}"
			f"{registration:<10}"
			f"{aircraft_type:<10}"
			f"{str(altitude):>8}"
			f"{str(speed):>8}"
			f"{str(heading):>8}"
			f"{str(lat):>12}"
			f"{str(lon):>12}"
		)

def display_aircraft(aircraft):
	pass

def main():

	print("Starting ADS-B display...")
	print(f"Reading: {AIRCRAFT_FILE}")
	print()

	while True:

		aircraft = get_aircraft()

		print_aircraft(aircraft)
		# display_aircraft(aircraft)

		time.sleep(1)


if __name__ == "__main__":
	main()