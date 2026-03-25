import subprocess
import numpy as np
import re

from rgbmatrix import RGBMatrix, RGBMatrixOptions, graphics

def find_usb_audio_device():
	'''Detect USB audio device'''
	result = subprocess.run(["arecord", "-l"], capture_output=True, text=True)
	output = result.stdout

	for line in output.splitlines():
		if "USB Audio" in line:
			match = re.search(r'card (\d+):.*device (\d+):', line)
			if match:
				card = match.group(1)
				device = match.group(2)
				return f"hw:{card},{device}"

	raise RuntimeError("USB audio device not found")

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

# ===== AUDIO SETUP =====
device = find_usb_audio_device()
RATE = 48000
CHUNK = 4096

# Command to get the audio data and pipe to python
cmd = [
	"arecord",
	"-D", device,	# Device
	"-f", "S16_LE",	# data format
	"-r", str(RATE),	# sample buffer
	"-c", "1",		# channels
	"-t", "raw"
]

proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)

# High pass filter
def highpass(signal, alpha=0.95):
	filtered = np.zeros_like(signal)
	for i in range(1, len(signal)):
		filtered[i] = alpha * (filtered[i-1] + signal[i] - signal[i-1])
	return filtered

# ===== COLORS =====
color = graphics.Color(0, 255, 0)

print("Running spectrum display...")

while True:
	data = proc.stdout.read(CHUNK * 2)
	if not data:
		break

	audio = np.frombuffer(data, dtype=np.int16)
	# audio = audio.astype(np.float32) / 32768.0

	# Window
	audio = audio * np.hanning(len(audio))

	# Remove DC offset
	audio = audio - np.mean(audio)

	# apply high pass filter
	audio = highpass(audio)

	# Noise Gate
	threshold = 500
	audio[np.abs(audio) < threshold] = 0

	# FFT
	fft = np.fft.rfft(audio)
	magnitude = np.abs(fft)

	# Log scaling (important for audio)
	# magnitude = np.log1p(magnitude)

	# smooth across frequency bins
	kernel = np.ones(5) / 5
	magnitude = np.convolve(magnitude, kernel, mode='same')

	# Reduce to 128 bins (match display width)
	freqs = np.fft.rfftfreq(len(audio), 1/RATE)

	valid = (freqs >= 20) & (freqs <= 20000)
	freqs = freqs[valid]
	magnitude = magnitude[valid]

	# create LOG-spaced frequency bins
	log_min = np.log10(20)
	log_max = np.log10(20000)

	log_edges = np.logspace(log_min, log_max, 129)

	# interpolate
	values = np.interp(log_edges, freqs, magnitude)
	values = np.convolve(values, np.ones(3)/3, mode='same')

	for i in range(128):
		mask = (freqs >= log_edges[i]) & (freqs < log_edges[i+1])
		if np.any(mask):
			values[i] = np.mean(magnitude[mask])
		
		# normalize position (0 = low, 1 = high)
		x = i / 127.0

		# boost lows and highs slightly
		correction = 1.0 + 1.5 * ((x - 0.5) ** 2)

		values[i] *= correction

	# Normalize to display height
	max_val = 800000	# max amplitude
	values = (values / max_val) * 31  # 32 pixels tall
	# if 'global_max' not in globals():
	# 	global_max = 1

	# global_max = max(global_max * 0.99, np.max(values))
	# values = (values / global_max) * 31

	# Clear
	canvas.Clear()

	# Draw bars
	for x in range(128):
		height = int(values[x])

		for y in range(height):
			if y < 15:
				canvas.SetPixel(x, 31 - y, 0, 255, 0)
			elif y < 22:
				canvas.SetPixel(x, 31 - y, 255, 255, 0)
			else: 
				canvas.SetPixel(x, 31 - y, 255, 0, 0)


	canvas = matrix.SwapOnVSync(canvas)