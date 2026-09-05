import serial
import time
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

fontSmall = graphics.Font()
fontSmall.LoadFont("/home/oryan/rpi-rgb-led-matrix/fonts/5x7.bdf")

def display_GPS_on_panel(lat, lon, alt, headingM, headingT, gSpeed, fixMode, nsats):
	'''Display the GPS data on the LED Panel'''
	canvas.Clear()
	if fixMode == 0:
		graphics.DrawText(canvas, fontSmall, 0, 32, graphics.Color(255, 0, 0), "NO GPS FIX")
		graphics.DrawText(canvas, fontSmall, 0, 24, graphics.Color(255, 0, 0), "NO GPS FIX")
		graphics.DrawText(canvas, fontSmall, 0, 17, graphics.Color(255, 0, 0), "NO GPS FIX")
		graphics.DrawText(canvas, fontSmall, 0, 10, graphics.Color(255, 0, 0), "NO GPS FIX")
		matrix.SwapOnVSync(canvas)
		return False

	graphics.DrawText(canvas, fontSmall, 0, 32, graphics.Color(0, 255, 255), f"{alt} M")
	graphics.DrawText(canvas, fontSmall, 0, 25, graphics.Color(0, 255, 255), f"{lon} °E")
	graphics.DrawText(canvas, fontSmall, 0, 18, graphics.Color(0, 255, 255), f"{lat} °N")
	graphics.DrawText(canvas, fontSmall, 0, 11, graphics.Color(0, 255, 255), f"{nsats} SATs")

	if headingT == '':
		graphics.DrawText(canvas, fontSmall, 70, 7, graphics.Color(255, 0, 0), "NO MOVEMENT")
	else:
		graphics.DrawText(canvas, fontSmall, 70, 7, graphics.Color(255, 0, 255), f"{gSpeed} MPH")
		graphics.DrawText(canvas, fontSmall, 70, 15, graphics.Color(255, 0, 255), f"{headingM} °NM")
		graphics.DrawText(canvas, fontSmall, 70, 23, graphics.Color(255, 0, 255), f"{headingT} °NT")

	matrix.SwapOnVSync(canvas)

def nmea_to_decimal(coord, direction):
	"""
	Convert NMEA ddmm.mmmm (or dddmm.mmmm) to decimal degrees.

	coord: string or float (e.g. "4807.038")
	direction: 'N', 'S', 'E', 'W'
	"""

	if coord is None or coord == "":
		return None

	coord = float(coord)

	# Split into degrees and minutes
	degrees = int(coord // 100)
	minutes = coord - (degrees * 100)

	decimal = degrees + (minutes / 60)

	# Apply sign based on direction
	if direction in ['S', 'W']:
		decimal *= -1

	return round(decimal,6)

def main():
	try:
		ser = serial.Serial(SERIAL_PORT, BAUDRATE, timeout=1)
		print("Opened serial port:", SERIAL_PORT)
	except Exception as e:
		print("Failed to open serial:", e)
		sys.exit(1)

	# Defaults
	VTG = False 
	GGA = False
	groundSpeedMPH		= 0
	headingTrue			= 0
	headingMagnetic		= 0
	lattitude			= 0
	Longitude			= 0
	fixMode				= 0
	numSVs				= 0
	altitude			= 0

	while True:
		try:
			line = ser.readline().decode("ascii", errors="replace").strip()

			if not line.startswith("$"):
				continue


			# Using default ASCII gps output for now
			lineArray = line.split(',')
			if lineArray[0] == "$GNVTG":
				groundSpeedMPH = float(lineArray[7]) * 1.609	# speed in mph
				headingTrue = lineArray[1]		# True Heading deg
				headingMagnetic = lineArray[3]	# Magnetic heading deg
				VTG = True

			elif lineArray[0] == "$GNGGA":
				lattitude = nmea_to_decimal(lineArray[2],lineArray[3])		# degrees latitude in decimal form
				Longitude = nmea_to_decimal(lineArray[4],lineArray[5])		# degrees latitude in decimal form
				fixMode = lineArray[6]
				numSVs = lineArray[7]
				altitude = float(lineArray[9])		# altitude MSL in m
				GGA = True

			else:	# thats all we want
				continue

			if VTG and GGA:
				# Pass data to display driver
				display_GPS_on_panel(lattitude, Longitude, altitude, headingMagnetic, headingTrue, groundSpeedMPH, fixMode, numSVs)

				VTG = False 
				GGA = False

		except KeyboardInterrupt:
			print("Exiting...")
			break
		except Exception as e:
			print("Runtime error:", e)
			time.sleep(1)


if __name__ == "__main__":
	main()