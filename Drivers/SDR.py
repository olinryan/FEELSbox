import numpy as np
import matplotlib.pyplot as plt
from rtlsdr import RtlSdr

# ===== CONFIGURATION =====
START_FREQ = 88e6   # 88 MHz
END_FREQ   = 108e6  # 108 MHz
STEP       = 200e3  # 200 kHz steps
SAMPLES    = 256*1024  # number of samples per freq
GAIN       = 40      # manual gain (dB)

# Initialize RTL-SDR
sdr = RtlSdr()
sdr.sample_rate = 2.048e6
sdr.gain = GAIN

frequencies = np.arange(START_FREQ, END_FREQ, STEP)
powers = []

print("Scanning FM band...")
for f in frequencies:
    sdr.center_freq = f
    samples = sdr.read_samples(SAMPLES)
    # Compute power in dB
    power = 10 * np.log10(np.mean(np.abs(samples)**2))
    powers.append(power)
    print(f"Freq {f/1e6:.1f} MHz → Power {power:.2f} dB")

sdr.close()

# Plot
plt.figure(figsize=(12, 4))
plt.plot(frequencies/1e6, powers, marker='o')
plt.title("FM Band Scan")
plt.xlabel("Frequency (MHz)")
plt.ylabel("Power (dB)")
plt.grid(True)
plt.show()