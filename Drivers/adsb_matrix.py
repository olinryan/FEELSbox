import json
import time
import math
import serial
import numpy as np

from rgbmatrix import RGBMatrix, RGBMatrixOptions, graphics
from PIL import Image, ImageDraw

# === I/O config ===
AIRCRAFT_FILE = "/run/readsb/aircraft.json"

SERIAL_PORT = "/dev/ttyAMA0"
BAUDRATE = 9600

ser = serial.Serial(
	SERIAL_PORT,
	BAUDRATE,
	timeout=0.1
)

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

def nmea_to_decimal(value, direction):

	if not value:
		return None

	value = float(value)

	degrees = int(value / 100)
	minutes = value - degrees * 100

	decimal = degrees + minutes / 60.0

	if direction in ("S", "W"):
		decimal *= -1

	return decimal


def read_gps():

	# global heading

	gps_dict = {
				"latitude": None,
				"longitude": None,
				"altitude": None
				}

	while ser.in_waiting:

		line = ser.readline().decode(
			"ascii",
			errors="replace"
		).strip()

		if not line.startswith("$"):
			continue

		lineArray = line.split(",")

		# ----------------------------------------------------
		# Heading
		# ----------------------------------------------------

		# if lineArray[0] == "$GNVTG":

		# 	try:
		# 		heading = float(lineArray[1])

		# 	except (ValueError, IndexError):
		# 		pass

		# ----------------------------------------------------
		# Position
		# ----------------------------------------------------

		if lineArray[0] == "$GNGGA":

			try:

				gps_dict["latitude"] = nmea_to_decimal(
					lineArray[2],
					lineArray[3]
				)

				gps_dict["longitude"] = nmea_to_decimal(
					lineArray[4],
					lineArray[5]
				)

				gps_dict["altitude"] = float(lineArray[9])

			except (ValueError, IndexError):
				pass

	return gps_dict


# ============================================================
# ADS-B
# ============================================================

def get_aircraft():

	try:

		with open(AIRCRAFT_FILE, "r") as f:
			data = json.load(f)

		return data.get("aircraft", [])

	except (
		FileNotFoundError,
		json.JSONDecodeError
	):

		return []


# ============================================================
# DISTANCE / BEARING
# ============================================================

def get_distance_bearing(
	lat1,
	lon1,
	lat2,
	lon2
):

	"""
	Returns:

		distance_nm
		bearing_deg

	Bearing:
		0   = North
		90  = East
		180 = South
		270 = West
	"""

	lat1 = math.radians(lat1)
	lat2 = math.radians(lat2)

	dlat = lat2 - lat1
	dlon = math.radians(lon2 - lon1)

	# Distance
	a = (
		math.sin(dlat / 2) ** 2
		+
		math.cos(lat1)
		* math.cos(lat2)
		* math.sin(dlon / 2) ** 2
	)

	c = 2 * math.atan2(
		math.sqrt(a),
		math.sqrt(1 - a)
	)

	distance_nm = 3440.065 * c

	# Bearing
	y = math.sin(dlon) * math.cos(lat2)

	x = (
		math.cos(lat1) * math.sin(lat2)
		-
		math.sin(lat1)
		* math.cos(lat2)
		* math.cos(dlon)
	)

	bearing = math.degrees(
		math.atan2(y, x)
	)

	bearing = (bearing + 360) % 360

	return distance_nm, bearing

def colorizePlus(image_data,pixel,color):
	# creates a + at a desired location
	image_data[pixel[0],pixel[1]] = color
	for x in range(0,3):
		for y in range(0,3):
			if (x + y) == 2:
				continue
			elif x == y:
				continue
			try:
				image_data[pixel[0] + (x - 1), pixel[1] + (y - 1)] = color
			except IndexError:	# Edge case (literally)
				continue

	return image_data

# ============================================================
# DISPLAY DATA
# ============================================================

def display_aircraft(gps_data,aircraft_past):

	# Initialize image matrix
	image_data = np.zeros((matrix.height, matrix.width, 3), dtype=np.uint8)
	gps_lat = gps_data["latitude"]
	gps_lon = gps_data["longitude"]
	gps_alt = gps_data["altitude"]

	if gps_lat is None or gps_lon is None:

		print("Waiting for GPS...")
		return

	# Scaling stuff:
	Max_altitude = 40000
	Max_delta_surf = 0.5

	# lat/lon origin point:
	origin_surface = [15,31]
	origin_altitude = [matrix.height - round(gps_alt/Max_altitude*matrix.height) - 1, 95]

	image_data = colorizePlus(image_data,origin_surface,(0,150,0))
	# image_data = colorizePlus(image_data,origin_altitude,(0,150,0))
	print()
	print("----------------------------------------")

	print(
		f"GPS: "
		f"{gps_lat:.6f}, "
		f"{gps_lon:.6f}"
	)

	if gps_alt is not None:
		print(f"Altitude: {gps_alt:.1f} m")

	print()

	hist_index = len(aircraft_past)
	for aircraft in aircraft_past:
		for aircraft_data in aircraft:

			try:

				ac_lat = aircraft_data.get("lat")
				ac_lon = aircraft_data.get("lon")

				if ac_lat is None or ac_lon is None:
					continue

				# DELTA for display:
				delta_lat = ac_lat - gps_lat
				delta_lon = ac_lon - gps_lon

				# convert to Matrix coords
				ac_mat_lat = round(delta_lat/Max_delta_surf*origin_surface[0]) + origin_surface[0] - 1
				ac_mat_lon = round(delta_lon/Max_delta_surf*origin_surface[1]) + origin_surface[1] - 1

				# add deltas to display:
				# if hist_index == len(aircraft_past):
				# 	image_data = colorizePlus(image_data,[ac_mat_lat,ac_mat_lon],(150,0,150))
				# else:
				image_data[ac_mat_lat,ac_mat_lon] = (150,0,150)

				callsign = aircraft_data.get(
					"flight",
					"UNKNOWN"
				).strip()

				altitude_ac = aircraft_data.get(
					"alt_baro",
					"?"
				)
				# image_data[matrix.height - round(altitude_ac/Max_altitude*matrix.height) - 1, origin_altitude[1] + ac_mat_lon -1] = (150,0,150)

				print(
					f"{callsign:8s} "
					f"{ac_lat:4.8f} deg N  "
					f"{ac_lon:6.8f} deg E  "
					f"{ac_mat_lat:4.8f} deg N  "
					f"{ac_mat_lon:6.8f} deg E  "
					f"ALT {altitude_ac}"
				)



			except (
				ValueError,
				TypeError,
				AttributeError
			):
				continue

		hist_index -= 1

	image = Image.fromarray(image_data, 'RGB')
	matrix.SetImage(Image.fromarray(image_data, 'RGB').convert('RGB'))


# ============================================================
# MAIN
# ============================================================

def main():

	print("Starting ADS-B + GPS display...")
	print(f"Reading: {AIRCRAFT_FILE}")
	print()
	aircraft_past = []	# list of aircraft position history data to dispaly traces
	maxSampleHistory = 60 # maximum amount of history to keep (sec)

	while True:

		try:

			# Update GPS
			gps_pos = read_gps()

			# Read ADS-B
			aircraft = get_aircraft()
			aircraft_past.append(aircraft)
			if len(aircraft_past) > maxSampleHistory:
				aircraft_past.pop(0)

			# Display coordinates
			display_aircraft(gps_pos, aircraft_past)

			time.sleep(1)

		except KeyboardInterrupt:

			print("Exiting...")
			break


if __name__ == "__main__":
	main()
