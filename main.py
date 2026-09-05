import sys
import subprocess
import psutil
import time

from PyQt6.QtWidgets import (
	QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
	QPushButton, QLabel, QStackedWidget
)
from PyQt6.QtCore import QTimer, Qt
import pyqtgraph as pg


# ================= DASHBOARD =================
class Dashboard(QWidget):
	def __init__(self, go_to_menu):
		super().__init__()
		layout = QVBoxLayout()

		# ---------- GRAPHS ----------
		graph_layout = QHBoxLayout()
		self.cpu_temp_graph = pg.PlotWidget(title="CPU Temp")
		self.cpu_usage_graph = pg.PlotWidget(title="CPU Usage")

		graph_layout.addWidget(self.cpu_temp_graph)
		graph_layout.addWidget(self.cpu_usage_graph)
		layout.addLayout(graph_layout)

		# data buffers
		self.temp_data = []
		self.cpu_data = []

		# curves
		self.temp_curve = self.cpu_temp_graph.plot(pen=pg.mkPen(color='r', width=3))
		self.cpu_curve = self.cpu_usage_graph.plot(pen=pg.mkPen(color='g', width=3))

		# styling
		self.cpu_temp_graph.showGrid(x=True, y=True)
		self.cpu_usage_graph.showGrid(x=True, y=True)
		self.cpu_usage_graph.setYRange(0, 100)

		# Disable user input
		self.cpu_temp_graph.setMouseEnabled(x=False, y=False)
		self.cpu_usage_graph.setMouseEnabled(x=False, y=False)

		# ---------- SYSTEM INFO ----------
		self.info_label = QLabel()
		self.info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
		self.info_label.setStyleSheet("font-size:20px;")
		layout.addWidget(self.info_label)

		# ---------- BUTTONS ----------
		button_layout = QHBoxLayout()

		run_button = QPushButton("Run Script")
		run_button.clicked.connect(go_to_menu)
		run_button.setStyleSheet("background-color: #006400;")

		restart_button = QPushButton("Restart Service")
		restart_button.clicked.connect(lambda: subprocess.Popen(["systemctl", "restart", "myservice"]))

		shutdown_button = QPushButton("Shutdown Pi")
		shutdown_button.clicked.connect(lambda: subprocess.Popen(["sudo", "shutdown", "now"]))
		shutdown_button.setStyleSheet("background-color: #8b0000;")

		exit_button = QPushButton("Exit Dashboard")
		# handle exit in MainWindow
		button_layout.addWidget(run_button)
		button_layout.addWidget(restart_button)
		button_layout.addWidget(shutdown_button)
		button_layout.addWidget(exit_button)

		exit_button.clicked.connect(QApplication.instance().quit)

		layout.addLayout(button_layout)
		self.setLayout(layout)

		# Timer for updating stats
		self.timer = QTimer()
		self.timer.timeout.connect(self.update_stats)
		self.timer.start(1000)

	def get_cpu_temp(self):
		try:
			with open("/sys/class/thermal/thermal_zone0/temp") as f:
				return int(f.read()) / 1000
		except:
			return 0

	def update_stats(self):
		temp = self.get_cpu_temp()
		cpu = psutil.cpu_percent()
		ram = psutil.virtual_memory()
		disk = psutil.disk_usage('/')
		uptime = time.time() - psutil.boot_time()

		# append to buffers
		self.temp_data.append(temp)
		self.cpu_data.append(cpu)
		self.temp_data = self.temp_data[-100:]
		self.cpu_data = self.cpu_data[-100:]

		if len(self.temp_data) > 1:
			self.temp_curve.setData(self.temp_data)
		if len(self.cpu_data) > 1:
			self.cpu_curve.setData(self.cpu_data)

		uptime_str = time.strftime("%Hh %Mm %Ss", time.gmtime(uptime))
		info = (
			f"CPU TEMP: {temp:.1f} °C | CPU LOAD: {cpu}% | "
			f"RAM: {ram.used//(1024**2)}MB / {ram.total//(1024**2)}MB | "
			f"DISK: {disk.percent}% | UPTIME: {uptime_str}"
		)
		self.info_label.setText(info)
		window.showFullScreen()


# ================= SCRIPT MENU =================
class ScriptMenu(QWidget):
	def __init__(self, go_back, start_script):
		super().__init__()
		layout = QVBoxLayout()
		title = QLabel("Script Menu")
		title.setAlignment(Qt.AlignmentFlag.AlignCenter)
		title.setStyleSheet("font-size:24px;")
		layout.addWidget(title)

		# Example script buttons
		script1 = QPushButton("Equalizer")
		script1.clicked.connect(lambda: start_script("Drivers.equalizer"))

		script2 = QPushButton("Forest Fire Sim")
		script2.clicked.connect(lambda: start_script("Drivers.forestFire"))

		script3 = QPushButton("Headlines")
		script3.clicked.connect(lambda: start_script("Drivers.headlineDisplay"))

		script4 = QPushButton("GPS Viewer")
		script4.clicked.connect(lambda: start_script("Drivers.gpsDisplay"))

		back_button = QPushButton("Back")
		back_button.clicked.connect(go_back)

		layout.addWidget(script1)
		layout.addWidget(script2)
		layout.addWidget(script3)
		layout.addWidget(script4)
		layout.addWidget(back_button)
		self.setLayout(layout)


# ================= MAIN WINDOW =================
class MainWindow(QMainWindow):
	def __init__(self):
		super().__init__()

		# global style
		self.setStyleSheet("""
			QWidget { background-color: #0b0f14; color: #d0d7de; }
			QPushButton {
				background-color: #1f2933; border: 1px solid #3a4a5a;
				border-radius: 8px; padding: 12px; font-size: 18px;
			}
			QPushButton:hover { background-color: #2f3b47; }
			QPushButton:pressed { background-color: #3f4f5f; }
		""")

		self.current_process = None

		# stacked widget
		self.stack = QStackedWidget()
		self.dashboard = Dashboard(self.show_menu)
		self.menu = ScriptMenu(self.show_dashboard, self.start_script)

		self.stack.addWidget(self.dashboard)
		self.stack.addWidget(self.menu)
		self.stack.setCurrentIndex(0)

		self.setCentralWidget(self.stack)

		# call fullscreen once, after the window is mapped
		# QTimer.singleShot(50, self.showFullScreen)

	def show_menu(self):
		self.stack.setCurrentIndex(1)

	def show_dashboard(self):
		self.stack.setCurrentIndex(0) 

	def start_script(self, script_name):
		# kill existing
		if self.current_process and self.current_process.poll() is None:
			self.current_process.terminate()
			try:
				self.current_process.wait(timeout=2)
			except subprocess.TimeoutExpired:
				self.current_process.kill()
		# start new
		self.current_process = subprocess.Popen([sys.executable, "-m", script_name])

	def closeEvent(self, event):
		# Stop dashboard update timer
		if self.dashboard.timer.isActive():
			self.dashboard.timer.stop()

		# Terminate running script
		if self.current_process and self.current_process.poll() is None:
			self.current_process.terminate()
			try:
				self.current_process.wait(timeout=2)
			except subprocess.TimeoutExpired:
				self.current_process.kill()

		event.accept()


# ================= RUN =================
app = QApplication(sys.argv)
window = MainWindow()
sys.exit(app.exec())