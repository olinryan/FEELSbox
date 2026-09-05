#!/usr/bin/env python3

import subprocess
import re
from datetime import datetime


FREQUENCY = "144.390M"
GAIN = "30"
SAMPLE_RATE = "22050"

DIREWOLF_CONFIG = "Utils/direwolf.conf"


def parse_position(data):
	"""
	Parse APRS position information.

	Examples:

		!3211.94N/11101.31W...
		=3211.94N/11101.31W...
		!3211.94N/11101.31W>...

	Returns decimal latitude/longitude.
	"""

	# APRS position:
	# DDMM.hhN/DDDMM.hhW
	match = re.search(
		r'[!=@/](\d{2})(\d{2}\.\d{2})([NS])'
		r'.'
		r'(\d{3})(\d{2}\.\d{2})([EW])',
		data
	)

	if not match:
		return None

	lat_deg = int(match.group(1))
	lat_min = float(match.group(2))
	lat_dir = match.group(3)

	lon_deg = int(match.group(4))
	lon_min = float(match.group(5))
	lon_dir = match.group(6)

	latitude = lat_deg + lat_min / 60.0
	longitude = lon_deg + lon_min / 60.0

	if lat_dir == "S":
		latitude *= -1

	if lon_dir == "W":
		longitude *= -1

	return latitude, longitude


def parse_packet(line):
	"""
	Look for normal Dire Wolf decoded APRS packets such as:

	N7ABC-9>APRS,WIDE1-1,WIDE2-1:!3345.12N/11203.45W...
	"""

	match = re.search(r'([A-Z0-9]+(?:-\d+)?)>([^:]+):(.*)', line)

	if not match:
		return None

	source = match.group(1)
	path = match.group(2)
	data = match.group(3)

	parts = path.split(",")

	destination = parts[0] if parts else ""
	digipeaters = parts[1:] if len(parts) > 1 else []

	position = parse_position(data)

	return {
		"source": source,
		"destination": destination,
		"digipeaters": digipeaters,
		"data": data,
		"position": position,
	}


def main():

	print("Starting APRS monitor...")
	print(f"Frequency: {FREQUENCY}")
	print(f"Gain:      {GAIN} dB")
	print()

	rtl_cmd = [
		"rtl_fm",
		"-f", FREQUENCY,
		"-M", "fm",
		"-s", SAMPLE_RATE,
		"-g", GAIN,
		"-"
	]

	direwolf_cmd = [
		"direwolf",
		"-c", DIREWOLF_CONFIG,
		"-r", SAMPLE_RATE,
		"-"
	]

	rtl = subprocess.Popen(
		rtl_cmd,
		stdout=subprocess.PIPE,
		stderr=subprocess.DEVNULL
	)

	direwolf = subprocess.Popen(
		direwolf_cmd,
		stdin=rtl.stdout,
		stdout=subprocess.PIPE,
		stderr=subprocess.STDOUT,
		text=True,
		bufsize=1
	)

	try:

		for line in direwolf.stdout:

			line = line.rstrip()

			packet = parse_packet(line)

			if packet is None:
				continue

			now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

			print()
			print("=" * 70)
			print(f"TIME:        {now}")
			print(f"STATION:     {packet['source']}")
			print(f"DESTINATION: {packet['destination']}")

			if packet["digipeaters"]:
				print(f"PATH:        {','.join(packet['digipeaters'])}")

			if packet["position"]:

				latitude, longitude = packet["position"]

				print(f"LATITUDE:    {latitude:.6f}")
				print(f"LONGITUDE:   {longitude:.6f}")

			else:

				print("POSITION:    None")

			print(f"DATA:        {packet['data']}")

			print("=" * 70)

	except KeyboardInterrupt:

		print("\nStopping...")

	finally:

		direwolf.terminate()
		rtl.terminate()

		try:
			direwolf.wait(timeout=2)
		except subprocess.TimeoutExpired:
			direwolf.kill()

		try:
			rtl.wait(timeout=2)
		except subprocess.TimeoutExpired:
			rtl.kill()


if __name__ == "__main__":
	main()
