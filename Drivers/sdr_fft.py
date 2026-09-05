#!/usr/bin/env python3

import subprocess
import numpy as np
import time

from rgbmatrix import RGBMatrix, RGBMatrixOptions
from PIL import Image


# ============================================================
# SETTINGS
# ============================================================

# RTL-SDR frequency range
START_FREQ = 24e6
END_FREQ   = 1766e6

# Number of horizontal pixels
WIDTH = 128

# Matrix
HEIGHT = 32

# RTL-SDR sample rate
SAMPLE_RATE = 2.4e6

# Gain
GAIN = 30

# FFT size
FFT_SIZE = 1024


# ============================================================
# RGB MATRIX SETUP
# ============================================================

options = RGBMatrixOptions()

options.rows = 32
options.cols = 64
options.chain_length = 2
options.parallel = 1

options.hardware_mapping = "adafruit-hat"
options.led_rgb_sequence = "RBG"
options.pixel_mapper_config = "Rotate:180"

matrix = RGBMatrix(options=options)

image = Image.new("RGB", (WIDTH, HEIGHT))


# ============================================================
# WATERFALL
# ============================================================

waterfall = np.zeros((HEIGHT, WIDTH), dtype=np.float32)


def power_to_rgb(value):
	"""
	Convert normalized signal strength to a color.

	Weak   = dark
	Medium = blue/green
	Strong = yellow/red/white
	"""

	value = max(0.0, min(1.0, value))

	if value < 0.25:
		# black -> blue
		x = value / 0.25
		return (0, 0, int(255 * x))

	elif value < 0.50:
		# blue -> cyan
		x = (value - 0.25) / 0.25
		return (0, int(255 * x), 255)

	elif value < 0.75:
		# cyan -> yellow
		x = (value - 0.50) / 0.25
		return (int(255 * x), 255, int(255 * (1.0 - x)))

	else:
		# yellow -> white
		x = (value - 0.75) / 0.25
		return (255, 255, int(255 * x))


def draw_waterfall():

	for y in range(HEIGHT):

		for x in range(WIDTH):

			r, g, b = power_to_rgb(waterfall[y, x])

			image.putpixel((x, y), (r, g, b))

	matrix.SetImage(image)


# ============================================================
# SDR
# ============================================================

def get_fft():

	cmd = [
		"rtl_sdr",
		"-f", str(int(START_FREQ)),
		"-s", str(int(SAMPLE_RATE)),
		"-g", str(GAIN),
		"-n", str(FFT_SIZE * 2),
		"-"
	]

	process = subprocess.Popen(
		cmd,
		stdout=subprocess.PIPE,
		stderr=subprocess.DEVNULL
	)

	raw = process.stdout.read(FFT_SIZE * 2)

	process.kill()

	if len(raw) < FFT_SIZE * 2:
		return None

	# RTL-SDR gives unsigned 8-bit I/Q
	samples = np.frombuffer(raw, dtype=np.uint8)

	i = samples[0::2].astype(np.float32) - 127.5
	q = samples[1::2].astype(np.float32) - 127.5

	samples = i + 1j * q

	# FFT
	fft = np.fft.fftshift(np.fft.fft(samples))

	power = np.abs(fft) ** 2

	# Convert to dB
	power_db = 10 * np.log10(power + 1e-12)

	return power_db


# ============================================================
# MAIN
# ============================================================

try:

	while True:

		spectrum = get_fft()

		if spectrum is None:
			continue

		# Reduce FFT to 128 bins
		bins = np.array_split(spectrum, WIDTH)

		spectrum_128 = np.array([
			np.mean(b)
			for b in bins
		])

		# Normalize this scan
		minimum = np.min(spectrum_128)
		maximum = np.max(spectrum_128)

		if maximum > minimum:
			spectrum_128 = (
				(spectrum_128 - minimum) /
				(maximum - minimum)
			)

		# Shift waterfall down
		waterfall[1:] = waterfall[:-1]

		# New scan at top
		waterfall[0] = spectrum_128

		draw_waterfall()

		time.sleep(0.02)


except KeyboardInterrupt:

	matrix.Clear()

finally:

	process.kill()