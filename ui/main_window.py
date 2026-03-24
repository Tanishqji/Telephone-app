import os
import subprocess
import threading
import time
from datetime import datetime
from config.setting import *
from hardware.led_controller import LEDController
from ui.widgets.clock_widget import ClockWidget
from ui.widgets.icon_button import IconButton
from ui.popups.custom_message_box import CustomMessageBox
from ui.popups.yes_no_popup import YesNoPopup
from ui.popups.custom_popup import CustomPopup
from workers.Background_Worker import BackgroundWorker
from utils.contact_manager import ContactManager
from utils.call_log_manager import get_recent_calls as get_recent_calls_func
from core.linphone_manager import make_linphone_call as make_linphone_call_func, read_linphonerc as read_linphonerc_func
import RPi.GPIO as GPIO
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QLabel, QPushButton, QFrame, QLineEdit, QScrollArea, 
                            QGridLayout, QDialog, QMessageBox, QStackedWidget, QTextEdit, QSizePolicy)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QPropertyAnimation, QEasingCurve, QRect, QSize, QPoint, QLine, QThread
from PyQt5.QtGui import QPixmap, QFont, QPainter, QPen, QColor, QIcon, QGuiApplication
from ui.main_window import PhoneApp

class PhoneApp(QMainWindow):
    show_call_error = pyqtSignal(str)
    process_log_line_signal = pyqtSignal(str)
    network_status_signal = pyqtSignal(bool, str)

    def __init__(self):
        super().__init__()
        self.startup_cleanup()
        self.test_hold_commands()
        self.call_active = False
        self.call_start_time = None
        self.number_var = ""
        self.selected_contact = None
        self.ringtone_process = None
        self.ringtone_timer = None
    
        self.is_making_outgoing_call = False
        self.outgoing_call_number = ""
        self.outgoing_call_start_time = None
        self.ignore_incoming_calls_until = None
        self.process_log_line_signal.connect(self._handle_log_line)
        self.network_status_signal.connect(self._update_network_ui)
    
        self.led = LEDController(gpio_pin=17)
        self.led.continuous_glow()
    
        # Thread management
        self.worker_threads = []
        self.network_check_count = 0
        
        if not os.path.exists(RINGTONE_PATH):
            print(f"WARNING: Ringtone file not found at {RINGTONE_PATH}")
    
        self.initUI()
        self.setup_system_audio()
        self.start_linphonec()
        self.start_log_monitoring()
        self.update_device_settings_display()
        self.start_call_state_monitoring()
        self.show_call_error.connect(self.show_error_message)
        self.start_network_monitoring()
        QTimer.singleShot(3000, self.debug_network_status)
        self.network_status_signal.connect(self._update_network_ui)

    def initUI(self):
        self.setWindowTitle("Phone App")
        self.setFixedSize(600, 1024)

        # Set background image
        self.setStyleSheet("""
            QMainWindow {
                background-image: url(/home/pi/background.jpg);
                background-repeat: no-repeat;
                background-position: center;
                background-size: cover;
            }
        """)
        
        # Central widget and stacked layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        # Make central widget semi-transparent to show background
        self.central_widget.setStyleSheet("background-color: transparent;")

        self.stacked_layout = QStackedWidget()
        self.stacked_layout.setStyleSheet("background-color: transparent;")
        
        # Create different screens
        self.home_screen = self.create_home_screen()
        self.dialer_screen = self.create_dialer_screen()
        self.dialing_screen = self.create_dialing_screen()
        self.calling_screen = self.create_calling_screen()
        self.incoming_screen = self.create_incoming_screen()
        self.contacts_screen = self.create_contacts_screen()
        self.recent_calls_screen = self.create_recent_calls_screen()


        self.stacked_layout.addWidget(self.home_screen)
        self.stacked_layout.addWidget(self.dialer_screen)
        self.stacked_layout.addWidget(self.dialing_screen)
        self.stacked_layout.addWidget(self.calling_screen)
        self.stacked_layout.addWidget(self.incoming_screen)
        self.stacked_layout.addWidget(self.contacts_screen)
        self.stacked_layout.addWidget(self.recent_calls_screen)
        
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.stacked_layout)
        self.central_widget.setLayout(main_layout)
        
        # Start on home screen
        self.show_home_screen()
        
    def create_home_screen(self):
        widget = QWidget()
        widget.setStyleSheet("background-color: transparent;")  # Transparent background
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)  # Add some margins for better spacing
        
        # Top bar with settings display and network status
        top_bar_widget = QWidget()
        top_bar_widget.setStyleSheet("background-color: transparent;")
        top_bar_layout = QHBoxLayout()
        top_bar_layout.setContentsMargins(0, 0, 0, 0)
        
        # Settings display at top 
        settings_display_widget = QWidget()
        settings_display_widget.setStyleSheet("background-color: transparent;")
        settings_display_layout = QVBoxLayout()
        settings_display_layout.setContentsMargins(10, 10, 10, 10)
    
        self.settings_display_label = QLabel("Number | Location")
        self.settings_display_label.setStyleSheet("""
            color: white; 
            font-family: Arial; 
            font-size: 24px; 
            font-weight: bold;
            padding: 5px;
            text-align: center;
        """)
        self.settings_display_label.setAlignment(Qt.AlignCenter)
        self.settings_display_label.setFixedHeight(35)
    
        settings_display_layout.addWidget(self.settings_display_label)
        settings_display_widget.setLayout(settings_display_layout)

        # Network status (right)
        network_status_widget = self.create_network_status_indicator()
        
        top_bar_layout.addWidget(settings_display_widget, 1)  # Takes most space
        top_bar_layout.addWidget(network_status_widget)       # Fixed size on right
        
        top_bar_widget.setLayout(top_bar_layout)
        layout.addWidget(top_bar_widget)
        
        # Add spacer to push clock to center
        layout.addStretch()
        
        # Clock - Centered with semi-transparent background
        clock_container = QWidget()
        clock_container.setStyleSheet("background-color: transparent;")
        clock_container_layout = QVBoxLayout()
        clock_container_layout.setAlignment(Qt.AlignCenter)
        
        self.clock_widget = ClockWidget()
        self.date_label = QLabel()
        self.date_label.setStyleSheet("""
            color: white; 
            font-family: Helvetica; 
            font-size: 16px; 
            font-weight: bold;
            padding: 5px 10px;
        """)
        self.date_label.setAlignment(Qt.AlignCenter)
        
        clock_container_layout.addWidget(self.clock_widget)
        clock_container_layout.addWidget(self.date_label)
        clock_container.setLayout(clock_container_layout)
        
        layout.addWidget(clock_container)
        
        # Add another spacer to push buttons to bottom
        layout.addStretch()
        
        # Update date
        self.update_date()
        self.date_timer = QTimer(self)
        self.date_timer.timeout.connect(self.update_date)
        self.date_timer.start(1000)
        
        bottom_container = QWidget()  
        bottom_container.setStyleSheet("background-color: transparent;")
        bottom_layout = QHBoxLayout()
        bottom_layout.setAlignment(Qt.AlignCenter)
        bottom_layout.setSpacing(30)
        bottom_layout.setContentsMargins(20, 20, 20, 20)  # Add padding
        
        # Phone button
        phone_btn = IconButton(os.path.join(ICON_PATH, "phone.png"), "Phone")
        phone_btn.clicked().connect(self.show_dialer_screen)
        
        # Contacts button
        contacts_btn = IconButton(os.path.join(ICON_PATH, "contact.png"), "Contacts")
        contacts_btn.clicked().connect(self.show_contacts_screen)
        
        # Settings button
        settings_btn = IconButton(os.path.join(ICON_PATH, "settings.png"), "Settings")
        settings_btn.clicked().connect(self.show_main_settings)
        
        bottom_layout.addWidget(phone_btn)
        bottom_layout.addWidget(contacts_btn)
        bottom_layout.addWidget(settings_btn)
        bottom_container.setLayout(bottom_layout)
        
        layout.addWidget(bottom_container)
        
        widget.setLayout(layout)
        return widget

    def check_asterisk_loopback(self):
        """Check if Asterisk is configured to avoid loopback"""
        print("=== ASTERISK LOOPBACK CHECK ===")
        our_username = self.get_our_sip_username()
        print(f"Our SIP username: {our_username}")
        print(f"Asterisk server: {ASTERISK_SERVER_IP}")
        print(f"Outgoing call number: {self.outgoing_call_number}")
        print("If you see calls from 'pi' or your username, Asterisk has loopback")
        print("=================================")

    def debug_call_flow(self):
        """Debug method to check call flow"""
        print("=== CALL FLOW DEBUG ===")
        print(f"is_making_outgoing_call: {self.is_making_outgoing_call}")
        print(f"outgoing_call_number: {self.outgoing_call_number}")
        print(f"ignore_incoming_calls_until: {self.ignore_incoming_calls_until}")
        print(f"current_time: {datetime.now().timestamp()}")
        print(f"current_screen: {type(self.stacked_layout.currentWidget()).__name__}")
        
        # Check linphone status
        try:
            result = subprocess.run(["linphonecsh", "generic", "calls"], 
                                  capture_output=True, text=True, timeout=5)
            print(f"Linphone calls: {result.stdout}")
        except Exception as e:
            print(f"Error checking linphone: {e}")
        print("=======================")

    def test_call_functionality(self):
        """Test method to verify call functionality"""
        print("=== TESTING CALL FUNCTIONALITY ===")
        
        # Test linphonecsh availability
        try:
            result = subprocess.run(["which", "linphonecsh"], capture_output=True, text=True)
            print(f"linphonecsh path: {result.stdout.strip()}")
        except Exception as e:
            print(f"Error finding linphonecsh: {e}")
        
        # Test basic command
        try:
            result = subprocess.run(["linphonecsh", "generic", "status"], 
                                  capture_output=True, text=True, timeout=5)
            print(f"Status command works: {result.returncode == 0}")
            print(f"Status output: {result.stdout}")
        except Exception as e:
            print(f"Status command failed: {e}")
        
        print("===================================")

    def check_port_conflicts(self):
        """Check for port conflicts in the log file"""
        try:
            if not os.path.exists(LOG_FILE):
                return False
                
            with open(LOG_FILE, 'r') as f:
                lines = f.readlines()
                for line in lines[-20:]:  # Check last 20 lines
                    if "bind() failed" in line and "5060" in line:
                        print("PORT CONFLICT DETECTED! Attempting to resolve...")
                        # Auto-resolve by killing conflicting processes
                        subprocess.run(["pkill", "-9", "-f", "linphonec"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        subprocess.run(["fuser", "-k", "5060/udp"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        subprocess.run(["fuser", "-k", "5060/tcp"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        time.sleep(3)
                        # Restart linphonec
                        self.start_linphonec()
                        return True
            return False
        except Exception as e:
            print(f"Error checking port conflicts: {e}")
            return False

    def check_server_connectivity(self):
        """Actually test if we can reach the SIP server"""
        try:
            # Get the SIP server IP from configuration
            config = self.read_linphonerc()
            server_ip = None
            
            if "proxy_0" in config and "reg_proxy" in config["proxy_0"]:
                proxy_setting = config["proxy_0"]["reg_proxy"]
                if "sip:" in proxy_setting:
                    server_ip = proxy_setting.split("sip:")[1].split(":")[0]
                else:
                    server_ip = proxy_setting.split(":")[0]
            
            # If no server IP found in config, use the default
            if not server_ip:
                server_ip = ASTERISK_SERVER_IP
                
            print(f"Testing connectivity to SIP server: {server_ip}")
            
            # Method 1: Ping the server
            try:
                ping_result = subprocess.run(
                    ["ping", "-c", "1", "-W", "2", server_ip],
                    capture_output=True, text=True, timeout=5
                )
                if ping_result.returncode == 0:
                    print(f"✓ Server {server_ip} is reachable via ping")
                    return True
                else:
                    print(f"✗ Server {server_ip} is NOT reachable via ping")
                    return False
            except subprocess.TimeoutExpired:
                print(f"✗ Ping to {server_ip} timed out")
                return False
                
        except Exception as e:
            print(f"Server connectivity check error: {e}")
            return False

    # Add this method to the PhoneApp class
    def create_network_status_indicator(self):
        """Create network status indicator widget"""
        network_widget = QWidget()
        network_widget.setFixedSize(50, 50)
        network_layout = QVBoxLayout(network_widget)
        network_layout.setContentsMargins(0, 0, 0, 0)
        network_layout.setAlignment(Qt.AlignCenter)
        
        self.network_icon = QLabel()
        self.network_icon.setFixedSize(40, 40)
        self.update_network_icon(False)  # Start with disconnected state
        
        network_layout.addWidget(self.network_icon)
        return network_widget

    def debug_network_status(self):
        """Temporary debug method to check network status"""
        print("=== DEBUG NETWORK STATUS ===")
        
        # Check if linphonec is running
        process_running = subprocess.run(
            ["pgrep", "-f", "linphonec"], 
            capture_output=True, text=True
        ).returncode == 0
        print(f"Linphonec running: {process_running}")
        
        # Check if we can communicate with linphonec
        try:
            generic_result = subprocess.run(
                ["linphonecsh", "generic", "status"], 
                capture_output=True, text=True, timeout=3
            )
            print(f"Linphonec responsive: {generic_result.returncode == 0}")
            if generic_result.returncode != 0:
                print(f"Error output: {generic_result.stderr}")
        except Exception as e:
            print(f"Linphonec communication error: {e}")
        
        # Check registration status
        try:
            reg_result = subprocess.run(
                ["linphonecsh", "status", "register"], 
                capture_output=True, text=True, timeout=5
            )
            print(f"Registration output: {reg_result.stdout}")
            print(f"Registration return code: {reg_result.returncode}")
        except Exception as e:
            print(f"Registration check error: {e}")
        
        print("=== END DEBUG ===")

    def update_network_icon(self, connected):
        """Update network icon based on connection status with better fallback"""
        # Try multiple possible icon locations
        if connected:
            icon_name = "network_connected.png"
            fallback_color = "green"
            fallback_text = "✓"
        else:
            icon_name = "network_disconnected.png" 
            fallback_color = "red"
            fallback_text = "✗"
        
        icon_paths = [
            os.path.join(ICON_PATH, icon_name),
            os.path.join("/home/pi/", icon_name),
            os.path.join(os.path.dirname(__file__), "icons", icon_name)
        ]
        
        icon_loaded = False
        for icon_path in icon_paths:
            if os.path.exists(icon_path):
                try:
                    pixmap = QPixmap(icon_path).scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                    self.network_icon.setPixmap(pixmap)
                    print(f"✓ Network icon loaded from: {icon_path}")
                    icon_loaded = True
                    break
                except Exception as e:
                    print(f"Error loading icon {icon_path}: {e}")
                    continue
        
        if not icon_loaded:
            # Fallback: use colored circles with text
            self.network_icon.setText(fallback_text)
            self.network_icon.setStyleSheet(f"""
                background-color: {fallback_color};
                color: white;
                font-size: 20px;
                font-weight: bold;
                border-radius: 20px;
                border: 2px solid white;
                qproperty-alignment: AlignCenter;
            """)
            print("✗ Using fallback network icon")

    def check_network_status(self):
        """Check if connected to SIP server - REAL CHECK"""
        try:
            print(f"=== NETWORK STATUS CHECK at {datetime.now().strftime('%H:%M:%S')} ===")
            
            # Check 1: Is linphonec process running?
            process_running = subprocess.run(
                ["pgrep", "-f", "linphonec"], 
                capture_output=True, text=True
            ).returncode == 0
            
            if not process_running:
                print("✗ Linphonec process not running")
                self.update_network_icon(False)
                return False
            
            # Check 2: Can we communicate with linphonec?
            try:
                generic_result = subprocess.run(
                    ["linphonecsh", "generic", "status"], 
                    capture_output=True, text=True, timeout=5
                )
                if generic_result.returncode != 0:
                    print("✗ Cannot communicate with linphonec")
                    self.update_network_icon(False)
                    return False
            except subprocess.TimeoutExpired:
                print("✗ Linphonec communication timeout")
                self.update_network_icon(False)
                return False
            
            # Check 3: Is SIP server actually reachable?
            server_reachable = self.check_server_connectivity()
            
            if not server_reachable:
                print("✗ SIP server not reachable")
                self.update_network_icon(False)
                return False
            
            # Check 4: Registration status (optional - server might be reachable but not registered)
            try:
                reg_result = subprocess.run(
                    ["linphonecsh", "status", "register"], 
                    capture_output=True, text=True, timeout=5
                )
                reg_output = reg_result.stdout.strip()
                print(f"Registration status: {reg_output}")
                
                if "registered=1" in reg_output:
                    print("✓ Fully registered with server")
                    self.update_network_icon(True)
                    return True
                else:
                    print("? Server reachable but not registered")
                    # Server is reachable but we're not registered - still show as connected
                    # because the network path exists
                    self.update_network_icon(True)
                    return True
                    
            except Exception as e:
                print(f"Registration check error, but server is reachable: {e}")
                self.update_network_icon(True)
                return True
                
        except Exception as e:
            print(f"Network status check error: {e}")
            self.update_network_icon(False)
            return False
    
    def check_network_status_alternative(self):
        """Alternative method to check if we can communicate with SIP server"""
        try:
            print("=== ALTERNATIVE STATUS CHECK ===")
            
            # Method 2: Check if we can make a generic call to linphone
            result = subprocess.run(["linphonecsh", "generic", "status"], 
                                  capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                print("✓ Linphonec is responsive")
                # Since you can make calls, let's assume connected
                print("✓ Assuming connected since calls work")
                return True
            else:
                print("✗ Linphonec not responsive")
                return False
                
        except Exception as e:
            print(f"Alternative status check error: {e}")
            return False
    
    def start_network_monitoring(self):
        """Start simplified network status monitoring"""
        self.network_timer = QTimer(self)
        self.network_timer.timeout.connect(self.check_network_status)
        self.network_timer.start(10000)  # 10 seconds
        
        # Initial check after 2 seconds
        QTimer.singleShot(2000, self.check_network_status_simple)
    
    def check_network_status_simple(self):
        """Simplified network status check"""
        self.run_in_background(self._check_network_simple)
    
    def _check_network_simple(self):
        """Simple network check focusing on registration status"""
        try:
            # Method 1: Check registration status directly
            try:
                result = subprocess.run(
                    ["linphonecsh", "status", "register"], 
                    capture_output=True, text=True, timeout=5
                )
                
                if result.returncode == 0:
                    output = result.stdout.lower()
                    print(f"Registration check: {output}")
                    
                    # Check for successful registration
                    if any(indicator in output for indicator in ["registered=1", "registration done"]):
                        self.network_status_signal.emit(True, "Connected")
                        return True
                    else:
                        self.network_status_signal.emit(False, "Not Registered")
                        return False
                else:
                    self.network_status_signal.emit(False, "No Response")
                    return False
                    
            except subprocess.TimeoutExpired:
                self.network_status_signal.emit(False, "Timeout")
                return False
                
        except Exception as e:
            print(f"Network check error: {e}")
            self.network_status_signal.emit(False, f"Error")
            return False

    def _test_sip_server_connectivity(self):
        """Test if we can actually reach the SIP server"""
        try:
            config = self.read_linphonerc()
            server_ip = None
            
            if "proxy_0" in config and "reg_proxy" in config["proxy_0"]:
                proxy_setting = config["proxy_0"]["reg_proxy"]
                if "sip:" in proxy_setting:
                    server_ip = proxy_setting.split("sip:")[1].split(":")[0]
                else:
                    server_ip = proxy_setting.split(":")[0]
            
            # If no server IP found in config, use the default
            if not server_ip:
                server_ip = ASTERISK_SERVER_IP
                
            print(f"Testing connectivity to SIP server: {server_ip}")
            
            # Ping the server with short timeout
            try:
                ping_result = subprocess.run(
                    ["ping", "-c", "1", "-W", "2", server_ip],
                    capture_output=True, text=True, timeout=4
                )
                if ping_result.returncode == 0:
                    print(f"✓ Server {server_ip} is reachable via ping")
                    return True
                else:
                    print(f"✗ Server {server_ip} is NOT reachable via ping")
                    return False
            except subprocess.TimeoutExpired:
                print(f"✗ Ping to {server_ip} timed out")
                return False
                
        except Exception as e:
            print(f"Server connectivity test error: {e}")
            return False


    def _check_registration_status(self):
        """Check if we're actually registered with the SIP server"""
        try:
            reg_result = subprocess.run(
                ["linphonecsh", "status", "register"], 
                capture_output=True, text=True, timeout=5
            )
            reg_output = reg_result.stdout.strip().lower()
            print(f"Registration output: {reg_output}")
            
            # Check for various registration success indicators
            if any(indicator in reg_output for indicator in ["registered=1", "registration done", "successfully registered"]):
                return True
            elif any(indicator in reg_output for indicator in ["registered=0", "failed", "error", "authentication failed"]):
                return False
            else:
                # If we can't determine, assume not registered
                return False
                
        except Exception as e:
            print(f"Registration check error: {e}")
            return False

    def _update_network_ui(self, connected, status_message):
        """Update network UI in main thread"""
        print(f"=== NETWORK UI UPDATE: {connected} - {status_message} ===")
        
        # Force the UI update
        self.update_network_icon(connected)
        
        # Optional: Update tooltip with detailed status
        if hasattr(self, 'network_icon'):
            self.network_icon.setToolTip(f"Status: {status_message}")
            print(f"Tooltip set to: {status_message}")
        
        # Repaint to ensure update
        self.network_icon.repaint()   

    def show_main_settings(self):
        """Show main settings dialog after password check"""
        dialog = PasswordDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            # Password correct, show main settings
            settings_dialog = MainSettingsDialog(self)
            settings_dialog.exec_()
    
    def update_device_settings_display(self):
        """Update the device settings display on home screen"""
        try:
            settings_file = "/home/pi/device_settings.json"
            if os.path.exists(settings_file):
                with open(settings_file, 'r') as f:
                    settings = json.load(f)
                    number = settings.get('number', 'Not set')
                    location = settings.get('location', 'Not set')
                    
                    # Update the display label
                    if hasattr(self, 'settings_display_label'):
                        if number and location:
                            self.settings_display_label.setText(f"{number} | {location}")
                        elif number:
                            self.settings_display_label.setText(f"{number}")
                        elif location:
                            self.settings_display_label.setText(f"{location}")
                        else:
                            self.settings_display_label.setText("Settings not configured")
        except Exception as e:
            print(f"Error updating device settings display: {e}")

    def toggle_hold(self):
        """Toggle call hold state with hold tune"""
        try:
            print("Toggling hold state...")
            
            # Check actual call state instead of relying on call_active flag
            try:
                result = subprocess.run(["linphonecsh", "generic", "calls"], 
                                      capture_output=True, text=True, timeout=5)
                call_state = result.stdout.lower()
                print(f"Current call state: {call_state}")
            except Exception as e:
                print(f"Error checking call state: {e}")
                call_state = ""
            
            # If no call is active, return
            if "no active call" in call_state or "idle" in call_state:
                print("No active call found")
                return
            
            if "paused" in call_state:
                # Call is on hold, resume it
                print("Resuming call...")
                success = self._send_linphone_command("resume")
                if success:
                    print("Call resumed successfully")
                    # Stop hold tune
                    self.led.stop_hold_tune()
            else:
                # Call is active, put on hold
                print("Putting call on hold...")
                success = self._send_linphone_command("pause")
                if success:
                    print("Call put on hold successfully")
                    # Play hold tune
                    self.led.play_hold_tune()
                    
        except Exception as e:
            print(f"Error toggling hold: {e}")

    def test_hold_commands(self):
        """Test if hold commands work"""
        print("=== TESTING HOLD COMMANDS ===")
        
        commands_to_test = ["pause", "resume", "calls", "status"]
        
        for cmd in commands_to_test:
            try:
                print(f"Testing command: {cmd}")
                result = subprocess.run(["linphonecsh", "generic", cmd], 
                                      capture_output=True, text=True, timeout=5)
                print(f"  Return code: {result.returncode}")
                print(f"  Output: {result.stdout[:100]}...")
                if result.stderr:
                    print(f"  Error: {result.stderr}")
            except Exception as e:
                print(f"  Exception: {e}")
        
        print("=== END TEST ===")
    
    def get_call_state_from_log(self):
        """Get call state from linphone log"""
        try:
            if not os.path.exists(LOG_FILE):
                return ""
                
            with open(LOG_FILE, 'r') as f:
                lines = f.readlines()
                # Check last 20 lines for call state
                for line in reversed(lines[-20:]):
                    line_lower = line.lower()
                    if "paused" in line_lower or "resumed" in line_lower or "streamsrunning" in line_lower:
                        return line.strip()
            return ""
        except Exception as e:
            print(f"Error reading call state from log: {e}")
            return ""

    def create_dialer_screen(self):
        widget = QWidget()
        widget.setStyleSheet("background-color: transparent;")
        layout = QVBoxLayout()
        
        # Number display
        self.number_display = QLabel("")
        self.number_display.setStyleSheet("color: black; font-family: Helvetica; font-size: 36px;")
        self.number_display.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.number_display)
        
        # Keypad
        keypad_layout = QGridLayout()
        keypad_layout.setSpacing(10)
        keypad_layout.setAlignment(Qt.AlignCenter)
        
        buttons = [
            ("1", ""), ("2", "ABC"), ("3", "DEF"),
            ("4", "GHI"), ("5", "JKL"), ("6", "MNO"),
            ("7", "PQRS"), ("8", "TUV"), ("9", "WXYZ"),
            ("*", ""), ("0", "+"), ("#", "")
        ]
        
        positions = [(i, j) for i in range(4) for j in range(3)]
        
        for position, (text, subtext) in zip(positions, buttons):
            button = CircularButton(text, subtext)
            button.clicked.connect(lambda checked, t=text: self.add_digit(t))
            keypad_layout.addWidget(button, position[0], position[1])
        
        layout.addLayout(keypad_layout)
        
        # Action buttons
        action_layout = QHBoxLayout()
        action_layout.setAlignment(Qt.AlignCenter)
        
        add_btn = CircularButton("+", "")
        add_btn.clicked.connect(self.add_number_to_contacts)
        
        call_btn = QPushButton()
        call_btn.setFixedSize(90, 90)
        call_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
            }
        """)
        if os.path.exists(os.path.join(ICON_PATH, "phone-call.png")):
            pixmap = QPixmap(os.path.join(ICON_PATH, "phone-call.png")).scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            call_btn.setIcon(QIcon(pixmap))
            call_btn.setIconSize(QSize(64, 64))
        call_btn.clicked.connect(self.make_call)
        
        backspace_btn = CircularButton("⌫", "")
        backspace_btn.clicked.connect(self.backspace)
        
        action_layout.addWidget(add_btn)
        action_layout.addWidget(call_btn)
        action_layout.addWidget(backspace_btn)
        
        layout.addLayout(action_layout)
        
        # Navigation
        nav_layout = QHBoxLayout()
        nav_layout.setAlignment(Qt.AlignCenter)
        
        recent_btn = IconButton(os.path.join(ICON_PATH, "recent.png"), "Recent")
        recent_btn.clicked().connect(self.show_recent_calls_screen)
        #keypad_btn = IconButton(os.path.join(ICON_PATH, "keypad.png"), "Keypad")
        contact_btn = IconButton(os.path.join(ICON_PATH, "user.png"), "Contact")
        contact_btn.clicked().connect(self.add_number_to_contacts) 

        back_btn = IconButton(os.path.join(ICON_PATH, "left.png"), "Back")
        back_btn.clicked().connect(self.show_home_screen)
        
        nav_layout.addWidget(recent_btn)
        #nav_layout.addWidget(keypad_btn)
        nav_layout.addWidget(contact_btn)
        nav_layout.addWidget(back_btn)
        
        layout.addLayout(nav_layout)
        
        widget.setLayout(layout)
        return widget
        
    def show_recent_calls_screen(self):
        """Show recent calls screen"""
        self.load_recent_calls()
        self.stacked_layout.setCurrentWidget(self.recent_calls_screen)

    def create_calling_screen(self):
        widget = QWidget()
        widget.setStyleSheet("background-color: transparent; color: white;")
        layout = QVBoxLayout()
        
        self.calling_number_label = QLabel("Calling...")
        self.calling_number_label.setFont(QFont("Courier", 24))
        self.calling_number_label.setAlignment(Qt.AlignCenter)
        
        self.calling_timer_label = QLabel("00:00")
        self.calling_timer_label.setFont(QFont("Courier", 18))
        self.calling_timer_label.setAlignment(Qt.AlignCenter)
        
        # Contact image
        contact_label = QLabel()
        if os.path.exists(os.path.join(ICON_PATH, "contact.png")):
            pixmap = QPixmap(os.path.join(ICON_PATH, "contact.png")).scaled(150, 150, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            contact_label.setPixmap(pixmap)
        contact_label.setAlignment(Qt.AlignCenter)
        
        self.calling_name_label = QLabel("Number")
        self.calling_name_label.setFont(QFont("Courier", 20))
        self.calling_name_label.setAlignment(Qt.AlignCenter)
        
        # Middle buttons
        middle_layout = QHBoxLayout()
        middle_layout.setAlignment(Qt.AlignCenter)
        
        hold_btn = IconButton(os.path.join(ICON_PATH, "hold.png"), "Hold")
        hold_btn.clicked().connect(self.toggle_hold)
        
        #keypad_btn = IconButton(os.path.join(ICON_PATH, "keypad.png"), "Keypad")
        
        #contact_btn = IconButton(os.path.join(ICON_PATH, "contact.png"), "Contact")
        
        middle_layout.addWidget(hold_btn)
        #middle_layout.addWidget(keypad_btn)
        #middle_layout.addWidget(contact_btn)
        
        # End call button
        end_call_btn = QPushButton()
        end_call_btn.setFixedSize(90, 90)
        end_call_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
            }
        """)
        if os.path.exists(os.path.join(ICON_PATH, "endcall.png")):
            pixmap = QPixmap(os.path.join(ICON_PATH, "endcall.png")).scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            end_call_btn.setIcon(QIcon(pixmap))
            end_call_btn.setIconSize(QSize(64, 64))
        end_call_btn.clicked.connect(self.end_call)
        
        layout.addWidget(self.calling_number_label)
        layout.addWidget(self.calling_timer_label)
        layout.addWidget(contact_label)
        layout.addWidget(self.calling_name_label)
        layout.addStretch()
        layout.addLayout(middle_layout)
        layout.addWidget(end_call_btn, alignment=Qt.AlignCenter)
        
        widget.setLayout(layout)
        return widget
        
    def create_incoming_screen(self):
        widget = QWidget()
        widget.setStyleSheet("background-color: transparent; color: white;")
        layout = QVBoxLayout()
        
        incoming_label = QLabel("Incoming Call")
        incoming_label.setFont(QFont("Arial", 24))
        incoming_label.setAlignment(Qt.AlignCenter)
        
        self.incoming_timer_label = QLabel("00:00")
        self.incoming_timer_label.setFont(QFont("Arial", 18))
        self.incoming_timer_label.setAlignment(Qt.AlignCenter)
        
        # Contact image
        contact_label = QLabel()
        if os.path.exists(os.path.join(ICON_PATH, "contact.png")):
            pixmap = QPixmap(os.path.join(ICON_PATH, "contact.png")).scaled(150, 150, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            contact_label.setPixmap(pixmap)
        contact_label.setAlignment(Qt.AlignCenter)
        
        self.incoming_name_label = QLabel("Caller Name/Number")
        self.incoming_name_label.setFont(QFont("Courier", 20))
        self.incoming_name_label.setAlignment(Qt.AlignCenter)
        
        # Action buttons
        action_layout = QHBoxLayout()
        action_layout.setAlignment(Qt.AlignCenter)
        
        accept_btn = QPushButton()
        accept_btn.setFixedSize(90, 90)
        accept_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
            }
        """)
        if os.path.exists(os.path.join(ICON_PATH, "phone-call.png")):
            pixmap = QPixmap(os.path.join(ICON_PATH, "phone-call.png")).scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            accept_btn.setIcon(QIcon(pixmap))
            accept_btn.setIconSize(QSize(64, 64))
        accept_btn.clicked.connect(self.accept_call)
        
        reject_btn = QPushButton()
        reject_btn.setFixedSize(90, 90)
        reject_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
            }
        """)
        if os.path.exists(os.path.join(ICON_PATH, "endcall.png")):
            pixmap = QPixmap(os.path.join(ICON_PATH, "endcall.png")).scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            reject_btn.setIcon(QIcon(pixmap))
            reject_btn.setIconSize(QSize(64, 64))
        reject_btn.clicked.connect(self.reject_call)
        
        action_layout.addWidget(accept_btn)
        action_layout.addWidget(reject_btn)
        
        layout.addWidget(incoming_label)
        layout.addWidget(self.incoming_timer_label)
        layout.addWidget(contact_label)
        layout.addWidget(self.incoming_name_label)
        layout.addStretch()
        layout.addLayout(action_layout)
        
        widget.setLayout(layout)
        return widget
        
    def create_recent_calls_screen(self):
        widget = QWidget()
        widget.setStyleSheet("background-color: transparent;")
        layout = QVBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5) 

        # Heading
        heading_label = QLabel("Recent Calls")
        heading_label.setStyleSheet("""
            color: white; 
            font-family: Helvetica; 
            font-size: 24px;  /* Reduced from 28px */
            font-weight: bold;
            padding: 15px;
            background-color: rgba(0, 34, 68, 0.7);
            border-radius: 10px;
            margin: 5px;
        """)
        heading_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(heading_label)
        
        # Scroll area for recent calls
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: transparent;
            }
            QScrollBar:vertical {
                background-color: #002244;
                width: 25px;
                margin: 0px;
                border-radius: 10px;
            }
            QScrollBar::handle:vertical {
                background-color: #004488;
                min-height: 30px;
                border-radius: 10px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #0055aa;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                border: none;
                background: none;
            }
            QScrollBar:horizontal {
                height: 0px;
            }
        """)
        
        self.scroll_widget = QWidget()
        self.scroll_widget.setStyleSheet("background-color: transparent;")
        self.recent_calls_layout = QVBoxLayout(self.scroll_widget)
        self.recent_calls_layout.setAlignment(Qt.AlignTop)
        self.recent_calls_layout.setSpacing(8)  
        self.recent_calls_layout.setContentsMargins(5, 5, 15, 5)
        
        scroll_area.setWidget(self.scroll_widget)
        layout.addWidget(scroll_area)
        
        # Bottom navigation
        nav_layout = QHBoxLayout()
        nav_layout.setAlignment(Qt.AlignCenter)
        
        back_btn = IconButton(os.path.join(ICON_PATH, "left.png"), "Back")
        back_btn.clicked().connect(self.show_dialer_screen)
        
        nav_layout.addWidget(back_btn)
        
        layout.addLayout(nav_layout)
        
        widget.setLayout(layout)
        return widget
    
    def load_recent_calls(self):
        """Load and display recent calls from log file"""
        # Clear existing calls
        for i in reversed(range(self.recent_calls_layout.count())): 
            widget = self.recent_calls_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        recent_calls = self.get_recent_calls()
        print(f"DEBUG: Loaded {len(recent_calls)} recent calls for display")
        
        if not recent_calls:
            # Show message if no recent calls
            no_calls_label = QLabel("No recent calls found.")
            no_calls_label.setStyleSheet("""
                color: white; 
                font-family: Helvetica; 
                font-size: 16px;
                padding: 20px;
                text-align: center;
            """)
            no_calls_label.setAlignment(Qt.AlignCenter)
            self.recent_calls_layout.addWidget(no_calls_label)
            return
        
        for call in recent_calls:
            print(f"DEBUG: Creating widget for: {call['description']}")
            call_widget = self.create_call_log_widget(call)
            self.recent_calls_layout.addWidget(call_widget)
        
        # Add stretch at the end to push everything up
        self.recent_calls_layout.addStretch()
        
        print(f"DEBUG: Successfully added {len(recent_calls)} call widgets")

    def get_recent_calls(self):
        return get_recent_calls_func()
    
    def create_call_log_widget(self, call):
        """Create a widget for a call log entry - FIXED VERSION"""
        widget = QWidget()
        widget.setFixedHeight(80)  # Reduced height
        
        # Determine call type and set appropriate color
        description = call["description"].lower()
        
        if "outgoing" in description:
            bg_color = "#005588"
            call_type_text = "Outgoing"
        elif "incoming" in description:
            bg_color = "#008855"
            call_type_text = "Incoming"
        elif "answered" in description:
            bg_color = "#008855"
            call_type_text = "Answered"
        elif "missed" in description:
            bg_color = "#885500"
            call_type_text = "Missed"
        else:
            bg_color = "#005588"
            call_type_text = "Call"
        
        # Extract phone number
        phone_number = self.extract_phone_number(call["description"])
        
        # Create main layout
        layout = QHBoxLayout(widget)  # Set layout directly on widget
        layout.setContentsMargins(10, 5, 10, 5)
        layout.setSpacing(10)
        
        # Text container
        text_widget = QWidget()
        text_layout = QVBoxLayout(text_widget)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(2)
        
        # Main call description
        main_text = call["description"]
        main_label = QLabel(main_text)
        main_label.setStyleSheet("""
            font-size: 14px; 
            font-weight: bold; 
            color: white;
            background-color: transparent;
        """)
        main_label.setWordWrap(True)
        main_label.setAlignment(Qt.AlignLeft)
        
        # Timestamp
        timestamp_label = QLabel(call["timestamp"])
        timestamp_label.setStyleSheet("""
            font-size: 12px; 
            color: #cccccc;
            background-color: transparent;
        """)
        timestamp_label.setAlignment(Qt.AlignLeft)
        
        text_layout.addWidget(main_label)
        text_layout.addWidget(timestamp_label)
        text_layout.addStretch()
        
        # Add text widget to main layout
        layout.addWidget(text_widget, 1)  # Stretch factor 1 to take available space
        
        # Dial button
        phone_number = self.extract_phone_number(call["description"])
        dial_btn = QPushButton("Call")
        dial_btn.setFixedSize(60, 35)
        dial_btn.setStyleSheet("""
            QPushButton {
                background-color: green;
                color: white;
                border: none;
                border-radius: 5px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:disabled {
                background-color: #666666;
            }
        """)
        
        if phone_number:
            dial_btn.clicked.connect(lambda checked, num=phone_number: self.call_from_recent(num))
            # Optional: Show the extracted number in tooltip
            dial_btn.setToolTip(f"Call {phone_number}")
        else:
            dial_btn.setEnabled(False)
            dial_btn.setText("No #")
            # Show why it's disabled in tooltip
            dial_btn.setToolTip("Could not extract phone number")
        
        layout.addWidget(dial_btn)
        
        # Set background color for the widget
        widget.setStyleSheet(f"""
            QWidget {{
                background-color: {bg_color};
                border-radius: 8px;
            }}
        """)
        
        return widget
    
    def extract_phone_number(self, description):
        """Extract phone number from call description - IMPROVED VERSION"""
        import re
        print(f"Extracting phone number from: {description}")  # Debug
        
        # Remove timestamp first
        clean_description = description.split(" - ")[-1] if " - " in description else description
        
        # Pattern 1: Look for SIP format like "sip:1234567890@server" or "sip:cf@server"
        sip_pattern = r'sip:([^@]+)@'
        sip_match = re.search(sip_pattern, clean_description)
        if sip_match:
            phone_number = sip_match.group(1)
            print(f"Extracted SIP phone number: {phone_number}")
            return phone_number
        
        # Pattern 2: Look for numbers in parentheses like "John (1234567890)" or "cf (102)"
        paren_pattern = r'\(([^)]+)\)'
        paren_match = re.search(paren_pattern, clean_description)
        if paren_match:
            phone_number = paren_match.group(1)
            print(f"Extracted number from parentheses: {phone_number}")
            return phone_number
        
        # Pattern 3: Look for standalone numbers (2+ digits) - reduced from 5+ to 2+
        numbers_pattern = r'\b\d{2,}\b'
        numbers = re.findall(numbers_pattern, clean_description)
        if numbers:
            # Return the longest number found (likely the phone number)
            phone_number = max(numbers, key=len)
            print(f"Extracted standalone phone number: {phone_number}")
            return phone_number
        
        # Pattern 4: Try to extract from call types with names like "cf 102"
        if "to" in clean_description.lower() or "from" in clean_description.lower():
            # Split by "to" or "from" and look for patterns like "cf 102"
            parts = re.split(r'\s+to\s+|\s+from\s+', clean_description.lower())
            if len(parts) > 1:
                last_part = parts[-1].strip()
                # Look for alphanumeric patterns that might be extensions
                # This will match "cf 102", "extension 101", etc.
                extension_pattern = r'(\w+\s+\d+|\d+\s+\w+|\d+)'
                extensions = re.findall(extension_pattern, last_part)
                if extensions:
                    phone_number = extensions[0].strip()
                    print(f"Extracted extension pattern: {phone_number}")
                    return phone_number
        
        # Pattern 5: Look for any alphanumeric combination that might be an extension
        # This catches patterns like "cf102", "ext101", etc.
        alphanumeric_pattern = r'(\w+\d+|\d+\w+)'
        alphanumeric_match = re.search(alphanumeric_pattern, clean_description)
        if alphanumeric_match:
            phone_number = alphanumeric_match.group(1)
            print(f"Extracted alphanumeric pattern: {phone_number}")
            return phone_number
        
        print(f"No phone number found in: {description}")
        return None

    def call_from_recent(self, number):
        """Make a call from recent calls list"""
        print(f"Calling from recent: {number}")  # Debug
        
        if not number:
            #QMessageBox.warning(self, "Error", "Could not extract phone number from call log")
            msg = CustomMessageBox("Error", "Could not extract phone number from call log", "warning", self)
            msg.exec_()
            return
        
        self.number_var = number
        print(f"Number set to: {self.number_var}")  # Debug
        
        # Go to dialer screen first to show the number
        self.show_dialer_screen()
        
        # Make the call immediately after showing dialer screen
        QTimer.singleShot(100, self.make_call)

    def create_contacts_screen(self):
        widget = QWidget()
        widget.setStyleSheet("""
            background-color: transparent;
            border: none;
            outline: none;
        """)
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Heading without borders
        heading_label = QLabel("Contacts")
        heading_label.setStyleSheet("""
            color: white; 
            font-family: Helvetica; 
            font-size: 28px; 
            font-weight: bold;
            padding: 15px;
            background-color: #002244;
            border-radius: 10px;
            margin: 5px;
            border: none;  /* Remove border */
            outline: none;  /* Remove outline */
        """)
        heading_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(heading_label)
        
        # Scroll area without borders
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;  /* Remove border */
                outline: none;  /* Remove outline */
                background-color: transparent;
            }
            QScrollBar:vertical {
                background-color: #002244;
                width: 30px;
                margin: 0px;
                border-radius: 10px;
                border: none;  /* Remove border */
            }
            QScrollBar::handle:vertical {
                background-color: #004488;
                min-height: 30px;
                border-radius: 10px;
                border: none;  /* Remove border */
            }
            QScrollBar::handle:vertical:hover {
                background-color: #0055aa;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                border: none;
                background: none;
            }
        """)
        
        self.scroll_widget = QWidget()
        self.scroll_widget.setStyleSheet("""
            background-color: rgba(0, 51, 102, 0.8);
            border: none;  /* Remove border */
            outline: none;  /* Remove outline */
        """)
        self.contacts_layout = QVBoxLayout(self.scroll_widget)
        self.contacts_layout.setAlignment(Qt.AlignTop)
        self.contacts_layout.setSpacing(8)
        self.contacts_layout.setContentsMargins(5, 5, 5, 5)
        
        scroll_area.setWidget(self.scroll_widget)
        layout.addWidget(scroll_area)
        
        # Bottom navigation
        nav_layout = QHBoxLayout()
        nav_layout.setAlignment(Qt.AlignCenter)
        nav_layout.setSpacing(20)
        
        delete_btn = IconButton(os.path.join(ICON_PATH, "trash.png"), "Delete")
        delete_btn.clicked().connect(self.delete_selected_contact)
    
        back_btn = IconButton(os.path.join(ICON_PATH, "left.png"), "Back")
        back_btn.clicked().connect(self.show_home_screen)
        
        nav_layout.addWidget(delete_btn)
        nav_layout.addWidget(back_btn)
        
        layout.addLayout(nav_layout)
        
        widget.setLayout(layout)
    
        self.selected_contact_widget = None
        self.selected_contact_data = None
    
        return widget
        
    def create_dialing_screen(self):
        widget = QWidget()
        widget.setStyleSheet("background-color: transparent; color: white;")
        layout = QVBoxLayout()
        
        # Dialing label
        dialing_label = QLabel("Dialing...")
        dialing_label.setFont(QFont("Courier", 24))
        dialing_label.setAlignment(Qt.AlignCenter)
        
        # Number being called
        self.dialing_number_label = QLabel("")
        self.dialing_number_label.setFont(QFont("Courier", 20))
        self.dialing_number_label.setAlignment(Qt.AlignCenter)
        
        # Contact name
        self.dialing_name_label = QLabel("")
        self.dialing_name_label.setFont(QFont("Courier", 18))
        self.dialing_name_label.setAlignment(Qt.AlignCenter)
        
        # Spinner animation (simple dots animation)
        self.dialing_animation_label = QLabel("●○○")
        self.dialing_animation_label.setFont(QFont("Courier", 30))
        self.dialing_animation_label.setAlignment(Qt.AlignCenter)
        
        # Contact image
        contact_label = QLabel()
        if os.path.exists(os.path.join(ICON_PATH, "contact.png")):
            pixmap = QPixmap(os.path.join(ICON_PATH, "contact.png")).scaled(150, 150, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            contact_label.setPixmap(pixmap)
        contact_label.setAlignment(Qt.AlignCenter)
        
        # End call button
        end_call_btn = QPushButton()
        end_call_btn.setFixedSize(90, 90)
        end_call_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
            }
        """)
        if os.path.exists(os.path.join(ICON_PATH, "endcall.png")):
            pixmap = QPixmap(os.path.join(ICON_PATH, "endcall.png")).scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            end_call_btn.setIcon(QIcon(pixmap))
            end_call_btn.setIconSize(QSize(64, 64))
        end_call_btn.clicked.connect(self.end_call)
        
        layout.addWidget(dialing_label)
        layout.addWidget(self.dialing_number_label)
        layout.addWidget(self.dialing_name_label)
        layout.addWidget(self.dialing_animation_label)
        layout.addWidget(contact_label)
        layout.addStretch()
        layout.addWidget(end_call_btn, alignment=Qt.AlignCenter)
        
        widget.setLayout(layout)
        return widget

    def delete_selected_contact(self):
        """Delete the currently selected contact"""
        if not self.selected_contact_data:
            msg = CustomMessageBox("No Selection", "Please select a contact to delete.", "warning", self)
            msg.exec_()
            return
        
        name = self.selected_contact_data["name"]
        number = self.selected_contact_data["number"]
        
        # Confirm deletion using CustomMessageBox
        msg = CustomMessageBox("Confirm Delete", 
                              f"Are you sure you want to delete {name} - {number}?", 
                              "question", self)
        if msg.exec_() == QDialog.Accepted:  # Yes was clicked
            success = self.delete_contact(name, number)
            if success:
                self.load_contacts()  # Reload the contacts list
                self.selected_contact_widget = None
                self.selected_contact_data = None
                print(f"Contact {name} deleted successfully")  # Debug
        else:
            print("Delete cancelled by user")  # Debug

    def delete_contact(self, name, number):
        """Remove contact from JSON file and return success status"""
        contacts = self.load_contacts_from_file()
        original_count = len(contacts)
        
        # Filter out the contact to delete
        contacts = [contact for contact in contacts if not (contact["name"] == name and contact["number"] == number)]
        
        # Check if contact was actually removed
        if len(contacts) == original_count:
            print(f"Contact {name} not found in contacts list")  # Debug
            msg = CustomMessageBox("Error", f"Contact {name} not found in contacts list.", "error", self)
            msg.exec_()
            return False
        
        try:
            with open(CONTACTS_FILE, 'w') as f:
                json.dump(contacts, f, indent=4)
            print(f"Successfully deleted contact: {name}")  # Debug
            msg = CustomMessageBox("Success", f"Deleted contact: {name}", "info", self)
            msg.exec_()
            return True
        except Exception as e:
            print(f"Failed to delete contact: {str(e)}")  # Debug
            msg = CustomMessageBox("Error", f"Failed to delete contact: {str(e)}", "error", self)
            msg.exec_()
            return False


    def show_home_screen(self):
        self.stacked_layout.setCurrentWidget(self.home_screen)
        
    def show_dialer_screen(self):
        # Get the current screen before switching
        current_screen = self.stacked_layout.currentWidget()
    
        # Clear number_var in every case EXCEPT when coming from recent calls
        if current_screen != self.recent_calls_screen:
            self.number_var = ""  # Clear the stored number
    
        # Always update the display with current number_var
        self.number_display.setText(self.number_var)
        
        self.stacked_layout.setCurrentWidget(self.dialer_screen)
        
    def show_calling_screen(self):
        self.stacked_layout.setCurrentWidget(self.calling_screen)
        
    def show_incoming_screen(self):
        self.stacked_layout.setCurrentWidget(self.incoming_screen)
        
    def show_contacts_screen(self):
        self.load_contacts()
        self.stacked_layout.setCurrentWidget(self.contacts_screen)
        
    def update_date(self):
        current_date = datetime.now().strftime("%A, %d %B %Y")
        self.date_label.setText(current_date)
        
    def add_digit(self, digit):
        self.number_var += digit
        self.number_display.setText(self.number_var)
        
    def backspace(self):
        self.number_var = self.number_var[:-1]
        self.number_display.setText(self.number_var)
        
    def log_call(self, number, call_type="Outgoing"):
        """Log a call to the call log file with proper wording"""
        try:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Get contact name for better log entry
            contact_name = self.get_contact_name(number)
            
            # Use proper wording based on call type
            if call_type.lower() == "outgoing":
                if contact_name:
                    log_entry = f"{timestamp} - Outgoing call to {contact_name} ({number})"
                else:
                    log_entry = f"{timestamp} - Outgoing call to {number}"
            elif call_type.lower() == "incoming":
                if contact_name:
                    log_entry = f"{timestamp} - Incoming call from {contact_name} ({number})"
                else:
                    log_entry = f"{timestamp} - Incoming call from {number}"
            elif call_type.lower() == "answered":
                if contact_name:
                    log_entry = f"{timestamp} - Answered call from {contact_name} ({number})"
                else:
                    log_entry = f"{timestamp} - Answered call from {number}"
            elif call_type.lower() == "missed":
                if contact_name:
                    log_entry = f"{timestamp} - Missed call from {contact_name} ({number})"
                else:
                    log_entry = f"{timestamp} - Missed call from {number}"
            else:
                if contact_name:
                    log_entry = f"{timestamp} - {call_type} call with {contact_name} ({number})"
                else:
                    log_entry = f"{timestamp} - {call_type} call with {number}"
            
            with open(CALL_LOG_FILE, 'a') as f:
                f.write(log_entry + "\n")
                
            print(f"Logged: {log_entry}")  # Debug output
        except Exception as e:
            print(f"Error logging call: {e}")

    def make_call(self):
        # Use number_var if available, otherwise check display
        if not self.number_var and hasattr(self, 'number_display'):
            self.number_var = self.number_display.text()
        
        if not self.number_var:
            #QMessageBox.warning(self, "Missing Number", "Please dial a number to make call")
            msg = CustomMessageBox("Missing Number", "Please dial a number to make call", "warning", self)
            msg.exec_()
            return
            
        print(f"Making call to: {self.number_var}")
        
        self.led.start_blinking()

        # Set outgoing call tracking
        self.is_making_outgoing_call = True
        self.outgoing_call_number = self.number_var
        self.outgoing_call_start_time = datetime.now()
        
        self.log_call(self.number_var, "Outgoing")
        
        # Show dialing screen first
        self.show_dialing_screen()
        
        # Get contact name if exists
        contact_name = self.get_contact_name(self.number_var)
        
        # Update dialing screen labels
        self.dialing_number_label.setText(self.number_var)
        self.dialing_name_label.setText(contact_name if contact_name else "Number")
        
        # Start dialing animation
        self.start_dialing_animation()
        
        # Start caller tune for outgoing call
        self.play_caller_tune()
        
        # Make actual call in background
        threading.Thread(target=self.make_linphone_call, args=(self.number_var,), daemon=True).start()
        
        # Start monitoring for call answer
        self.start_call_answer_monitoring()
        
        # Ensure call state monitoring is running
        if hasattr(self, 'call_state_timer') and not self.call_state_timer.isActive():
            self.call_state_timer.start(2000)

    def update_call_timer(self):
        if self.call_start_time:
            elapsed = datetime.now() - self.call_start_time
            minutes = elapsed.seconds // 60
            seconds = elapsed.seconds % 60
            self.calling_timer_label.setText(f"{minutes:02d}:{seconds:02d}")
            self.calling_number_label.setText("In Call")
            
    def check_call_state_improved(self):
        """Improved call state checking"""
        try:
            result = subprocess.run(["linphonecsh", "generic", "calls"], 
                                  capture_output=True, text=True, timeout=5)
            output = result.stdout
            
            print(f"Call state: {output}")
            
            # Check for various call states
            if "StreamsRunning" in output or "Connected" in output:
                return "connected"
            elif "InProgress" in output:
                return "in_progress" 
            elif "OutgoingRinging" in output or "IncomingReceived" in output:
                return "ringing"
            elif "Idle" in output or "No active call" in output:
                return "idle"
            elif "Error" in output or "Failed" in output:
                return "error"
            else:
                return "unknown"
                
        except Exception as e:
            print(f"Error checking call state: {e}")
            return "error"

    def end_call(self):
        print("Ending call...")
        self.call_active = False
        
        # Stop caller tune when call ends
        self.stop_caller_tune()
        
        self.led.continuous_glow()

        # Stop all timers
        if hasattr(self, 'call_timer'):
            self.call_timer.stop()
        if hasattr(self, 'call_answer_timer'):
            self.call_answer_timer.stop()
        if hasattr(self, 'dialing_animation_timer'):
            self.dialing_animation_timer.stop()
        if hasattr(self, 'call_timeout_timer'):
            self.call_timeout_timer.stop()
                
        # Reset all call tracking
        self.is_making_outgoing_call = False
        self.outgoing_call_number = ""
        self.outgoing_call_start_time = None
        self.ignore_incoming_calls_until = None
        
        try:
            result = self._send_linphone_command("terminate")
            print(f"End call result: {result}")
        except Exception as e:
            print(f"Error ending call: {e}")
        
        # Clear any incoming call state
        if hasattr(self, 'incoming_number'):
            delattr(self, 'incoming_number')
        
        # Stop ringtone if playing
        self.stop_ringtone()
        
        self.show_home_screen()
        print("Call ended")
        
    def _send_linphone_command(self, command):
        """Send command to linphonec via pipe with retry logic"""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                print(f"Sending command '{command}' (attempt {attempt + 1}/{max_retries})")
                
                # Method 1: Try linphonecsh first
                result = subprocess.run(["linphonecsh", "generic", command], 
                                      capture_output=True, text=True, timeout=10)
                
                if result.returncode == 0:
                    print(f"Command '{command}' successful via linphonecsh")
                    return True
                else:
                    print(f"linphonecsh failed: {result.stderr}")
                    
            except subprocess.TimeoutExpired:
                print(f"linphonecsh timeout for command '{command}'")
            except Exception as e:
                print(f"linphonecsh error: {e}")
            
            # Method 2: Fallback to direct pipe writing
            try:
                pipe_path = "/tmp/linphonec"
                if os.path.exists(pipe_path):
                    with open(pipe_path, 'w') as pipe:
                        pipe.write(command + "\n")
                        pipe.flush()
                    print(f"Command '{command}' sent via direct pipe")
                    time.sleep(1)  # Give time for command to process
                    return True
                else:
                    print(f"Pipe not found at {pipe_path}")
            except Exception as e:
                print(f"Direct pipe error: {e}")
            
            # Wait before retry
            if attempt < max_retries - 1:
                print(f"Retrying command '{command}'...")
                time.sleep(2)
        
        print(f"All methods failed for command '{command}'")
        return False

    def _send_linphone_command_async(self, command, callback=None):
        """Send command to linphone asynchronously"""
        def send_command():
            try:
                result = subprocess.run(["linphonecsh", "generic", command], 
                                      capture_output=True, text=True, timeout=8)  # Reduced timeout
                return result
            except Exception as e:
                print(f"Async command error: {e}")
                return None
        
        def handle_result(result):
            if callback and result:
                callback(result)
        
        self.run_in_background(send_command, handle_result)

    def start_dialing_animation(self):
        """Start the dialing animation"""
        self.dialing_animation_timer = QTimer(self)
        self.dialing_animation_timer.timeout.connect(self.update_dialing_animation)
        self.dialing_animation_timer.start(500)  # Update every 500ms
        self.dialing_animation_step = 0
    
    def update_dialing_animation(self):
        """Update the dialing animation dots"""
        steps = ["●○○", "○●○", "○○●", "○●○"]
        self.dialing_animation_step = (self.dialing_animation_step + 1) % len(steps)
        self.dialing_animation_label.setText(steps[self.dialing_animation_step])
    
    def start_call_state_monitoring(self):
        """Start monitoring call state to detect when calls end"""
        self.call_state_timer = QTimer(self)
        self.call_state_timer.timeout.connect(self.check_call_ended)
        self.call_state_timer.start(3000)  # Increased to 3 seconds for better reliability
    
    def _handle_call_ended(self, ended):
        """Handle call ended in main thread"""
        if ended:
            self.call_ended_cleanup()

    def check_call_ended(self):
        """Check if the active call has ended"""
        # Only check if we're supposed to be in a call
        if not self.call_active:
            return
            
        current_screen = self.stacked_layout.currentWidget()
        if current_screen not in [self.calling_screen, self.dialing_screen]:
            return
        
        try:
            # Check call state using linphonecsh
            result = subprocess.run(["linphonecsh", "generic", "calls"], 
                                  capture_output=True, text=True, timeout=5)
            call_output = result.stdout.lower()
            
            print(f"Call state check: {call_output}")  # Debug
            
            # More comprehensive call end detection
            call_ended_indicators = [
                "no active call", 
                "idle", 
                "ended", 
                "released", 
                "failed",
                "error",
                "call finished",
                "terminated"
            ]
            
            if any(indicator in call_output for indicator in call_ended_indicators):
                print("Call ended detected - cleaning up")
                self.call_ended_cleanup()
                
        except Exception as e:
            print(f"Error checking call state: {e}")
    
    def call_ended_cleanup(self):
        """Clean up when call ends from remote side"""
        print("Cleaning up after call ended...")
        
        # Stop all audio first
        self.stop_caller_tune()
        self.stop_ringtone()
        
        self.led.continuous_glow()
    
        # Stop ALL timers
        timers_to_stop = [
            'call_timer', 'call_answer_timer', 'dialing_animation_timer',
            'call_timeout_timer', 'call_state_timer'
        ]
        
        for timer_name in timers_to_stop:
            if hasattr(self, timer_name) and getattr(self, timer_name):
                timer = getattr(self, timer_name)
                if timer.isActive():
                    timer.stop()
                    print(f"Stopped {timer_name}")
        
        # Reset ALL call tracking variables
        self.call_active = False
        self.is_making_outgoing_call = False
        self.outgoing_call_number = ""
        self.outgoing_call_start_time = None
        self.ignore_incoming_calls_until = None
        self.number_var = ""  # Clear the dialed number
        
        # Clear any incoming call state
        if hasattr(self, 'incoming_number'):
            delattr(self, 'incoming_number')
        
        # Force return to home screen
        self.show_home_screen()
        print("Returned to home screen after call ended")

    def start_call_answer_monitoring(self):
        """Monitor when the outgoing call is answered"""
        self.call_answer_timer = QTimer(self)
        self.call_answer_timer.timeout.connect(self.check_call_answered)
        self.call_answer_timer.start(1000)  # Check every second
        
        # Add timeout - if call isn't answered in 20 seconds, end it
        self.call_timeout_timer = QTimer(self)
        self.call_timeout_timer.timeout.connect(self.call_timeout)
        self.call_timeout_timer.start(20000)  # 20 seconds timeout
        
        # Clear the ignore timer after 10 seconds to allow real incoming calls
        QTimer.singleShot(10000, self.clear_ignore_timer)
    

    def clear_ignore_timer(self):
        """Clear the ignore timer to allow real incoming calls"""
        self.ignore_incoming_calls_until = None
        print("Cleared ignore timer - now accepting incoming calls")

    def read_linphonerc(self):
        return read_linphonerc_func()

    def get_call_state(self):
        """Get detailed call state information"""
        try:
            result = subprocess.run(["linphonecsh", "generic", "calls"], 
                                  capture_output=True, text=True, timeout=5)
            return result.stdout
        except Exception as e:
            print(f"Error getting call state: {e}")
            return ""

    def call_timeout(self):
        """Handle call timeout - call wasn't answered"""
        # Only timeout if we're still in dialing state AND not making outgoing call anymore
        if (self.stacked_layout.currentWidget() == self.dialing_screen and 
            not self.is_making_outgoing_call):
            print("Call timeout - no answer")
            
            # Stop caller tune when call times out
            self.stop_caller_tune()
            
            # Double-check if call is really not answered
            try:
                result = subprocess.run(["linphonecsh", "generic", "calls"], 
                                      capture_output=True, text=True, timeout=5)
                call_output = result.stdout.lower()
                
                # Only timeout if we're sure the call is not active
                if ("no active call" in call_output or "idle" in call_output or
                    "failed" in call_output or "error" in call_output):
                    # Call really isn't answered, end it
                    self.end_call()
                    #QMessageBox.information(self, "Call Ended", "Call was not answered")
                    msg = CustomMessageBox("Call Ended", "Call was not answered", "info", self)
                    msg.exec_()
                else:
                    print("Call appears to be active, ignoring timeout")
                    # If call appears active but we're stuck in dialing screen, force switch
                    if any(state in call_output for state in ["in progress", "connected", "streams running"]):
                        print("Forcing switch to calling screen")
                        self.call_answered()
                    return
            except Exception as e:
                print(f"Error checking call status for timeout: {e}")
                # If we can't check, assume timeout
                self.end_call()
                #QMessageBox.information(self, "Call Ended", "Call was not answered")
                msg = CustomMessageBox("Call Ended", "Call was not answered", "info", self)
                msg.exec_()
        
        # Stop timeout timer
        if hasattr(self, 'call_timeout_timer'):
            self.call_timeout_timer.stop()

    def get_call_state(self):
        """Get the current call state from linphone"""
        try:
            result = subprocess.run(["linphonecsh", "generic", "calls"], 
                                  capture_output=True, text=True, timeout=5)
            return result.stdout.lower()
        except Exception as e:
            print(f"Error getting call state: {e}")
            return ""
    
    def is_call_active(self):
        """Check if there's an active call"""
        call_state = self.get_call_state()
        return any(state in call_state for state in ["in progress", "connected", "streams running", "current", "active"])
    
    def force_call_state_check(self):
        """Force a check of call state and update UI accordingly"""
        if self.is_call_active():
            if self.stacked_layout.currentWidget() != self.calling_screen:
                print("Force switching to calling screen - call is active")
                self.call_answered()
        else:
            if (self.stacked_layout.currentWidget() in [self.dialing_screen, self.calling_screen] and 
                not self.is_making_outgoing_call):
                print("Force switching to home screen - no active call")
                self.end_call()

    def check_call_answered(self):
        """Check if the outgoing call has been answered"""
        try:
            call_state = self.check_call_state_improved()
            print(f"Call state in check: {call_state}")
            
            if call_state == "connected":
                print("Call answered! Switching to calling screen")
                self.call_answered()
                return True
            elif call_state == "in_progress":
                print("Call is in progress...")
                return False
            elif call_state == "ringing":
                print("Call is ringing...")
                return False
            elif call_state == "idle":
                print("No active call found")
                # If we're still in dialing but no call exists, end it
                if self.stacked_layout.currentWidget() == self.dialing_screen:
                    QTimer.singleShot(2000, self.end_call)
                return False
            elif call_state == "error":
                print("Call error detected")
                QTimer.singleShot(2000, self.end_call)
                return False
                
            return False
            
        except Exception as e:
            print(f"Error checking call status: {e}")
            return False
    
    def call_answered(self):
        """Switch to calling screen when call is answered"""
        print("Executing call_answered method")
        
        # Stop caller tune when call is answered
        self.stop_caller_tune()
    
        self.led.continuous_glow()
        
        # Stop all monitoring timers FIRST
        if hasattr(self, 'call_answer_timer'):
            self.call_answer_timer.stop()
            print("Stopped call answer timer")
        
        if hasattr(self, 'dialing_animation_timer'):
            self.dialing_animation_timer.stop()
            print("Stopped dialing animation timer")
            
        if hasattr(self, 'call_timeout_timer'):
            self.call_timeout_timer.stop()
            print("Stopped call timeout timer")
        
        # Reset outgoing call tracking - BUT DON'T reset call_active
        self.is_making_outgoing_call = False
        self.ignore_incoming_calls_until = None
        self.call_active = True  # Ensure this is set to True
    
        # Clear outgoing call number
        self.outgoing_call_number = ""
        
        # Switch to calling screen
        self.show_calling_screen()
        
        # Update the labels
        self.calling_number_label.setText(self.number_var)
        contact_name = self.get_contact_name(self.number_var)
        self.calling_name_label.setText(contact_name if contact_name else self.number_var)
        
        # Start call timer for the active call
        self.call_start_time = datetime.now()
        if hasattr(self, 'call_timer'):
            self.call_timer.stop()
        
        self.call_timer = QTimer(self)
        self.call_timer.timeout.connect(self.update_call_timer)
        self.call_timer.start(1000)
        
        # Force a call state check to ensure we're in the right state
        QTimer.singleShot(1000, self.force_call_state_verification)
        
        print("Successfully switched to calling screen with timer")
    
    def force_call_state_verification(self):
        """Force verification that we're actually in a call"""
        try:
            result = subprocess.run(["linphonecsh", "generic", "calls"], 
                                  capture_output=True, text=True, timeout=5)
            call_state = result.stdout.lower()
            print(f"Force verification - Call state: {call_state}")
            
            if "no active call" in call_state or "idle" in call_state:
                print("WARNING: No active call detected after answer - ending call")
                self.call_ended_cleanup()
            elif any(state in call_state for state in ["in progress", "connected", "streams running"]):
                print("Call verified as active")
                self.call_active = True
        except Exception as e:
            print(f"Error in force verification: {e}")

    def accept_call(self):
        print("Accepting call - stopping ringtone")
        self.stop_ringtone()
        
        try:
            result = self._send_linphone_command("answer")
            print(f"Accept call result: {result}")
                
            if result:
                self.show_calling_screen()
                
                # Log the answered call
                if hasattr(self, 'incoming_number'):
                    self.log_call(self.incoming_number, "Answered")
                    # Store the number for the call screen
                    self.current_call_number = self.incoming_number
                    # Clear the incoming number after logging
                    delattr(self, 'incoming_number')
                
                # Start call timer for incoming call
                self.call_start_time = datetime.now()
                self.call_active = True
                
                if hasattr(self, 'call_timer'):
                    self.call_timer.stop()
                
                self.call_timer = QTimer(self)
                self.call_timer.timeout.connect(self.update_call_timer)
                self.call_timer.start(1000)
                
                print("Call accepted successfully")
            else:
                print("Call accept failed")
            
        except Exception as e:
            print(f"Error accepting call: {e}")
    
    def reject_call(self):
        print("Rejecting call - stopping ringtone")
        self.stop_ringtone()
        
        try:
            result = self._send_linphone_command("terminate")
            print(f"Reject call result: {result}")
            
            if result:
                # Log the rejected call as missed
                if hasattr(self, 'incoming_number'):
                    self.log_call(self.incoming_number, "Missed")
                    # Clear the incoming number immediately
                    delattr(self, 'incoming_number')
                    
                # Force stop any ongoing ringtone
                self.stop_ringtone()
                
                # Add a small delay to ensure everything is cleaned up
                QTimer.singleShot(500, self.ensure_clean_reject)
                
                print("Call rejected successfully")
            else:
                print("Call reject failed")
            
        except Exception as e:
            print(f"Error rejecting call: {e}")
            # Even if there's an error, try to cleanup
            self.ensure_clean_reject()
    
    def ensure_clean_reject(self):
        """Ensure clean state after rejecting call"""
        self.stop_ringtone()
        self.led.continuous_glow()
        
        # Clear any remaining incoming call state
        if hasattr(self, 'incoming_number'):
            delattr(self, 'incoming_number')
            
        # Force return to home screen
        if self.stacked_layout.currentWidget() == self.incoming_screen:
            self.show_home_screen()
        
        print("Reject cleanup completed")
        
    def add_number_to_contacts(self):
        if not self.number_var:
            #QMessageBox.warning(self, "No Number", "Please enter a number first.")
            msg = CustomMessageBox("No Number", "Please enter a number first.", "warning", self)
            msg.exec_()
            return
            
        dialog = YesNoPopup("Save Number", f"Do you want to save {self.number_var} to contacts?", self)
        if dialog.exec_() == QDialog.Accepted:
            name_dialog = ContactNameDialog(self.number_var, self)
            if name_dialog.exec_() == QDialog.Accepted:
                self.save_contact(name_dialog.name, self.number_var)
                self.load_contacts()
            
    def save_contact(self, name, number):
        """Save contact to JSON file"""
        contacts = self.load_contacts_from_file()
        
        # Check if contact already exists
        for contact in contacts:
            if contact["name"] == name or contact["number"] == number:
                #QMessageBox.information(self, "Duplicate", "Contact already exists!")
                msg = CustomMessageBox("Duplicate", "Contact already exists!", "info", self)
                msg.exec_()
                return
        
        # Add new contact
        contacts.append({"name": name, "number": number})
        
        try:
            with open(CONTACTS_FILE, 'w') as f:
                json.dump(contacts, f, indent=4)
            #QMessageBox.information(self, "Saved", f"Saved contact '{name}'")
            msg = CustomMessageBox("Saved", f"Saved contact '{name}'", "info", self)
            msg.exec_()
            print(f"Saved contact: {name} - {number}")  # Debug
        except Exception as e:
            #QMessageBox.critical(self, "Error", f"Failed to save contact: {str(e)}")
            msg = CustomMessageBox("Error", f"Failed to save contact: {str(e)}", "error", self)
            msg.exec_()

    def load_contacts_from_file(self):
        """Load contacts from JSON file with better error handling"""
        try:
            if not os.path.exists(CONTACTS_FILE):
                print("Contacts file does not exist, creating empty list")
                # Create empty contacts file
                with open(CONTACTS_FILE, 'w') as f:
                    json.dump([], f)
                return []
            
            with open(CONTACTS_FILE, 'r') as f:
                content = f.read().strip()
                if not content:
                    print("Contacts file is empty")
                    return []
                
                contacts = json.loads(content)
                print(f"Successfully loaded {len(contacts)} contacts")  # Debug
                return contacts
                
        except FileNotFoundError:
            print("Contacts file not found")
            return []
        except json.JSONDecodeError as e:
            print(f"Error decoding JSON: {e}")
            # Try to recover by creating a new file
            try:
                with open(CONTACTS_FILE, 'w') as f:
                    json.dump([], f)
            except:
                pass
            return []
        except Exception as e:
            print(f"Error loading contacts: {e}")
            return []
            
    def load_contacts(self):
        """Load and display contacts from JSON file"""
        # Clear existing contacts
        for i in reversed(range(self.contacts_layout.count())): 
            widget = self.contacts_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)
        
        contacts = self.load_contacts_from_file()
        print(f"Loaded {len(contacts)} contacts")  # Debug output
        
        if not contacts:
            # Show message if no contacts
            no_contacts_label = QLabel("No contacts found. Add contacts from dialer.")
            no_contacts_label.setStyleSheet("color: white; font-family: Helvetica; font-size: 16px;")
            no_contacts_label.setAlignment(Qt.AlignCenter)
            self.contacts_layout.addWidget(no_contacts_label)
            print("No contacts found in file")  # Debug
        else:
            for contact in contacts:
                contact_widget = self.create_contact_widget(contact["name"], contact["number"])
                self.contacts_layout.addWidget(contact_widget)
            print(f"Displayed {len(contacts)} contacts")  # Debug
            
    def create_contact_widget(self, name, number):
        widget = QWidget()
        widget.setFixedHeight(120)
        
        # Store contact data in the widget
        widget.contact_data = {"name": name, "number": number}
        
        # Remove outlines and borders
        widget.setStyleSheet("""
            QWidget {
                background-color: #005588;
                margin: 5px 10px;
                padding: 15px;
                border-radius: 10px;
                border: none;  /* Remove border */
                outline: none;  /* Remove outline */
            }
            QLabel {
                color: white;
                font-family: Helvetica;
                background-color: transparent;
                border: none;  /* Remove border */
                outline: none;  /* Remove outline */
            }
            QPushButton {
                background-color: transparent;
                border: none;  /* Remove border */
                outline: none;  /* Remove outline */
            }
        """)
        
        layout = QHBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)
        
        # Contact icon - remove any borders
        icon_label = QLabel()
        icon_path = os.path.join(ICON_PATH, "user.png")
        if os.path.exists(icon_path):
            pixmap = QPixmap(icon_path).scaled(50, 50, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            icon_label.setPixmap(pixmap)
        icon_label.setFixedSize(60, 60)
        icon_label.setStyleSheet("border: none; outline: none;")  # Remove borders from icon
        
        # Contact details - remove borders
        details_widget = QWidget()
        details_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        details_widget.setStyleSheet("border: none; outline: none; background-color: transparent;")
        details_layout = QVBoxLayout(details_widget)
        details_layout.setContentsMargins(15, 10, 15, 10)
        details_layout.setSpacing(8)
        
        # Name label - remove borders
        name_label = QLabel(name)
        name_label.setStyleSheet("""
            font-size: 20px; 
            font-weight: bold; 
            color: white;
            background-color: transparent;
            border: none;  /* Remove border */
            outline: none;  /* Remove outline */
            padding: 5px;
        """)
        name_label.setWordWrap(True)
        name_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        
        # Number label - remove borders
        number_label = QLabel(number)
        number_label.setStyleSheet("""
            font-size: 18px; 
            color: #aaffaa;
            background-color: transparent;
            font-family: Courier;
            border: none;  /* Remove border */
            outline: none;  /* Remove outline */
            padding: 5px;
        """)
        number_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        
        details_layout.addWidget(name_label)
        details_layout.addWidget(number_label)
        details_layout.addStretch()
        
        # Call button with increased border radius and no outline
        call_btn = QPushButton()
        call_btn.setFixedSize(70, 70)
        call_btn.setStyleSheet("""
            QPushButton {
                background-color: #00aa00;
                border-radius: 35px;  /* Increased border radius for circular button */
                border: none;  /* Remove border */
                outline: none;  /* Remove outline */
            }
            QPushButton:hover {
                background-color: #00cc00;
            }
            QPushButton:focus {
                outline: none;
                border: none;
            }
            QPushButton:pressed {
                background-color: #008800;
            }
        """)
        
        if os.path.exists(os.path.join(ICON_PATH, "phone-call.png")):
            pixmap = QPixmap(os.path.join(ICON_PATH, "phone-call.png")).scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            call_btn.setIcon(QIcon(pixmap))
            call_btn.setIconSize(QSize(40, 40))
        else:
            # Fallback text if icon not found
            call_btn.setText("Call")
            call_btn.setStyleSheet(call_btn.styleSheet() + """
                QPushButton {
                    color: white;
                    font-weight: bold;
                    font-size: 14px;
                }
            """)
        
        # Connect call button
        call_btn.clicked.connect(lambda checked, num=number: self.call_contact(num))
        
        # Add widgets to layout
        layout.addWidget(icon_label)
        layout.addWidget(details_widget, 1)
        layout.addWidget(call_btn)
        
        widget.setLayout(layout)
        
        # SELECT_CONTACT FUNCTION
        def select_contact():
            # Reset previous selection
            if hasattr(self, 'selected_contact_widget') and self.selected_contact_widget:
                self.selected_contact_widget.setStyleSheet("""
                    QWidget {
                        background-color: #005588;
                        margin: 5px 10px;
                        padding: 15px;
                        border-radius: 10px;
                        border: none;
                        outline: none;
                    }
                """)
            
            # Set new selection without borders
            widget.setStyleSheet("""
                QWidget {
                    background-color: #0077aa;
                    margin: 5px 10px;
                    padding: 15px;
                    border-radius: 10px;
                    border: none;  /* Remove border */
                    outline: none;  /* Remove outline */
                }
                QLabel {
                    color: white;
                    font-family: Helvetica;
                    background-color: transparent;
                    border: none;
                    outline: none;
                }
            """)
            
            self.selected_contact_widget = widget
            self.selected_contact_data = widget.contact_data
        
        # Connect click event for selection
        widget.mousePressEvent = lambda event: select_contact()
        
        return widget
        
    def call_contact(self, number):
        self.number_var = number
        self.make_call()
        
    def get_contact_name(self, number):
        contacts = self.load_contacts_from_file()
        for contact in contacts:
            if contact["number"] == number:
                return contact["name"]
        return None
        
    def show_dialing_screen(self):
        """Show the dialing screen"""
        self.stacked_layout.setCurrentWidget(self.dialing_screen)

    def show_password_dialog(self):
        dialog = PasswordDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            self.show_sip_settings()
            
    def show_sip_settings(self):
        dialog = SIPSettingsDialog(self)
        dialog.exec_()
        
    def start_linphonec(self):
        try:
            print("Starting linphonec service...")
            
            # Kill any existing processes
            subprocess.run(["pkill", "-f", "linphonec"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)
            subprocess.run(["pkill", "-9", "-f", "linphonec"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(1)
            
            # Clear port conflicts
            subprocess.run(["fuser", "-k", "5060/udp"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["fuser", "-k", "5060/tcp"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)
            
            # Remove any existing pipe file
            if os.path.exists("/tmp/linphonec"):
                os.remove("/tmp/linphonec")
            
            # Check if config file exists, create basic one if not
            if not os.path.exists(LINPHONE_CONFIG_PATH):
                print("Creating basic linphone configuration...")
                basic_config = {
                    "sip": {
                        "sip_port": str(random.randint(5062, 5090)),
                        "sip_random_port": "0"
                    },
                    "sound": {
                        "capture_dev_id": "4",
                        "playback_dev_id": "3", 
                        "ringer_dev_id": "3",
                        "echocancellation": "1"
                    },
                    "net": {
                        "firewall_policy": "PolicyNoFirewall"
                    }
                }
                self._save_config_dict(basic_config)
            
            # Start linphonec WITH PIPE for communication
            print("Launching linphonec with pipe...")
            process = subprocess.Popen(
                ["linphonec", "-C", "-c", LINPHONE_CONFIG_PATH, "--pipe"],  # ADDED --pipe HERE
                stdout=open(LOG_FILE, "a"),
                stderr=subprocess.STDOUT
            )
            
            time.sleep(3)
            
            # Verify process is running and pipe exists
            if process.poll() is None:
                print("Linphonec started successfully")
                # Wait a bit more for pipe creation
                time.sleep(2)
                
                # Test if pipe communication works
                try:
                    test_result = subprocess.run(["linphonecsh", "generic", "status"], 
                                              capture_output=True, text=True, timeout=5)
                    if test_result.returncode == 0:
                        print("✓ Pipe communication working")
                    else:
                        print("✗ Pipe communication failed")
                except Exception as e:
                    print(f"Pipe test error: {e}")
            else:
                print("Linphonec failed to start")
                
        except Exception as e:
            print(f"Error starting linphonec: {e}")
    
    def manual_registration_check(self):
        """Manual method to check registration status"""
        try:
            print("=== MANUAL REGISTRATION CHECK ===")
            
            # Check if linphonec is running
            result = subprocess.run(["pgrep", "-f", "linphonec"], capture_output=True, text=True)
            if result.returncode == 0:
                print("✓ Linphonec is running")
            else:
                print("✗ Linphonec is NOT running")
                return False
                
            # Check registration status
            status = subprocess.run(["linphonecsh", "status", "register"], capture_output=True, text=True, timeout=10)
            print(f"Registration output: {status.stdout}")
            
            # Check config file
            if os.path.exists(LINPHONE_CONFIG_PATH):
                print("✓ Config file exists")
                with open(LINPHONE_CONFIG_PATH, 'r') as f:
                    content = f.read()
                    if "reg_identity" in content:
                        print("✓ SIP configuration found")
                    else:
                        print("✗ No SIP configuration in file")
            else:
                print("✗ Config file missing")
                
            print("=================================")
            
        except Exception as e:
            print(f"Manual check error: {e}")

    def _save_config_dict(self, config_dict):
        """Helper method to save configuration dictionary to file"""
        try:
            with open(LINPHONE_CONFIG_PATH, 'w') as file:
                for section, settings in config_dict.items():
                    file.write(f"[{section}]\n")
                    for key, value in settings.items():
                        file.write(f"{key}={value}\n")
                    file.write("\n")
            print(f"Configuration saved to {LINPHONE_CONFIG_PATH}")
        except Exception as e:
            print(f"Error saving config: {e}")

    def startup_cleanup(self):
        """Clean up any leftover processes on startup"""
        print("Performing startup cleanup...")
        try:
            # Kill any linphone processes
            subprocess.run(["pkill", "-f", "linphonec"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)
            subprocess.run(["pkill", "-9", "-f", "linphonec"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            
            # Clear port 5060
            subprocess.run(["fuser", "-k", "5060/udp"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["fuser", "-k", "5060/tcp"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            
            # Clear log file to remove old errors
            if os.path.exists(LOG_FILE):
                open(LOG_FILE, 'w').close()
                
            print("Startup cleanup completed")
        except Exception as e:
            print(f"Startup cleanup error: {e}")


    def start_log_monitoring(self):
        """Start optimized log monitoring"""
        self.log_timer = QTimer(self)
        self.log_timer.timeout.connect(self.check_log_optimized)
        self.log_timer.start(3000)  # Reduced from 1s to 3s
        
        # Clear old logs to prevent large file processing
        self.clear_old_log_entries()
    
    def check_log_optimized(self):
        """Optimized log checking - runs in background"""
        # Only process logs if not in heavy operations
        if (self.is_making_outgoing_call or 
            self.stacked_layout.currentWidget() == self.calling_screen):
            return  # Skip log processing during calls
        
        # Run in background thread
        self.run_in_background(self._process_log_file)
    
    def _process_log_file(self):
        """Process log file in background thread"""
        try:
            if not os.path.exists(LOG_FILE):
                return
                
            # Only read last 5 lines instead of 10
            with open(LOG_FILE, 'r') as f:
                lines = f.readlines()[-5:]
                
            # Process lines and emit signals for UI updates
            for line in lines:
                line = line.strip()
                if self._is_interesting_line(line):
                    # Emit signal to process in main thread
                    self.process_log_line_signal.emit(line)
                    
        except Exception as e:
            print(f"Log processing error: {e}")
        
    def _is_interesting_line(self, line):
        """Quick filter for interesting log lines to reduce processing"""
        if not line:
            return False
            
        # Skip uninteresting lines first (this is crucial for performance)
        uninteresting_terms = [
            "registered=", "linphonec>", "video is disabled", 
            "Call states", "Id |", "Destination", "State", "Flags",
            "----------", "operation not permitted", "Receiving command"
        ]
        
        line_lower = line.lower()
        
        # Skip uninteresting lines
        if any(term in line_lower for term in uninteresting_terms):
            return False
            
        # Only process interesting lines
        interesting_terms = [
            "incoming call", "call from", "call to", "ringing", 
            "call terminated", "call released", "call ended",
            "streams running", "connected", "call running",
            "call established", "audio stream started"
        ]
        
        return any(term in line_lower for term in interesting_terms)


    def check_sip_configuration(self):
        """Check if SIP configuration might cause loopback calls"""
        try:
            config = self.read_linphonerc()
            
            if "proxy_0" in config and "reg_identity" in config["proxy_0"]:
                sip_identity = config["proxy_0"]["reg_identity"]
                print(f"SIP Identity: {sip_identity}")
                
            if "auth_info_0" in config and "username" in config["auth_info_0"]:
                username = config["auth_info_0"]["username"]
                print(f"SIP Username: {username}")
                
            # Check if we're calling our own extension
            if hasattr(self, 'outgoing_call_number') and self.outgoing_call_number:
                print(f"Outgoing call number: {self.outgoing_call_number}")
                
        except Exception as e:
            print(f"Error checking SIP config: {e}")
    
    def run_in_background(self, task_func, *args, **kwargs):
        """Run a function in background thread"""
        worker = BackgroundWorker(task_func, *args, **kwargs)
        worker.task_completed.connect(self._on_task_completed)
        worker.start()
        self.worker_threads.append(worker)
        return worker
    
    def _on_task_completed(self, result):
        """Handle completed background tasks"""
        # Clean up finished threads
        self.worker_threads = [t for t in self.worker_threads if t.isRunning()]
    
    def cleanup_threads(self):
        """Clean up all background threads"""
        for thread in self.worker_threads:
            thread.stop()
        self.worker_threads.clear()

    def _handle_log_line(self, line):
        """Handle log line in main thread - moved from check_log()"""
        line = line.strip()
        
        # Skip all uninteresting lines FIRST (additional filtering)
        if (not line or 
            "Receiving command" in line or 
            "registered=" in line or 
            "linphonec>" in line or
            "Warning: video is disabled" in line or
            "Call states" in line or
            "Id |" in line or
            "Destination" in line or
            "State" in line or
            "Flags" in line or
            "----------" in line or
            "Fail to accept incoming call" in line or
            "operation not permitted" in line):
            return
            
        print(f"Log line: {line}")  # Debug logging
        
        if any(term in line.lower() for term in ["call terminated", "call released", "call ended"]):
            print("Call termination detected in log")
            # If we're on incoming screen and call is terminated, cleanup
            if self.stacked_layout.currentWidget() == self.incoming_screen:
                print("Cleaning up terminated incoming call")
                self.ensure_clean_reject()
            return
    
        # Check for outgoing call answered in log
        line_lower = line.lower()
        if (self.is_making_outgoing_call and 
            any(state in line_lower for state in ["call running", "streams running", "connected", "call established", "audio stream started"])):
            print("Outgoing call answered detected in log!")
            self.call_answered()
            return
        
        # Check for call ended in log
        if any(ended in line_lower for ended in ["call ended", "call released", "terminated", "hung up", "not answered"]):
            print("Call ended detected in log!")
            # Only cleanup if we're on calling or dialing screen
            current_screen = self.stacked_layout.currentWidget()
            if current_screen in [self.calling_screen, self.dialing_screen]:
                QTimer.singleShot(1000, self.call_ended_cleanup)
            return
        
        # ONLY process REAL incoming calls
        if "Receiving new incoming call from" in line or "Incoming call from" in line:
            print("POTENTIAL INCOMING CALL DETECTED!")  # Debug
            
            # Extract caller number
            if "sip:" in line:
                start = line.find("sip:")
                end = line.find(",", start)
                if start != -1 and end != -1:
                    caller_info = line[start:end]
                    caller_number = caller_info.replace("sip:", "").split("@")[0]
                    
                    print(f"Extracted caller number: '{caller_number}'")
                    
                    # Check if this is a self-call
                    if self.is_self_call(caller_number):
                        print(f"Blocking self-call: {caller_number}")
                        return
                    
                    # Only process if we're not already on incoming screen AND not in a call
                    if (self.stacked_layout.currentWidget() != self.incoming_screen and 
                        self.stacked_layout.currentWidget() != self.calling_screen):
                        print(f"REAL INCOMING CALL ACCEPTED: {caller_number}")
    
                        self.led.start_blinking()
    
                        self.incoming_name_label.setText(caller_number)
                        # Store incoming number for logging
                        self.incoming_number = caller_number
                        # Get contact name
                        contact_name = self.get_contact_name(caller_number)
                        if contact_name:
                            self.incoming_name_label.setText(f"{contact_name}")
                        else:
                            self.incoming_name_label.setText(caller_number)
                            
                        self.show_incoming_screen()
                        self.play_ringtone()
    
                        # LOG INCOMING CALL
                        self.log_call(caller_number, "Incoming")
                
    def is_self_call(self, caller_number):
        """Check if the incoming call is from our own outgoing call or a loopback"""
        print(f"Checking if self-call: '{caller_number}' vs outgoing: '{self.outgoing_call_number}'")
        
        # If no caller number or empty, it's probably call progress
        if not caller_number or caller_number.strip() == "":
            print("Empty caller number - ignoring as call progress")
            return True
            
        # Get our SIP username for comparison
        our_username = self.get_our_sip_username()
        
        # ONLY block during outgoing calls
        if self.is_making_outgoing_call:
            # During outgoing calls, block calls that match our outgoing number
            if caller_number == self.outgoing_call_number:
                print(f"BLOCKING: Self-call during outgoing call: {caller_number}")
                return True
                
            # During outgoing calls, block calls that contain our username
            if our_username and our_username.lower() in caller_number.lower():
                print(f"BLOCKING: Call contains our username during outgoing call: {caller_number}")
                return True
        
        # Block calls from common loopback patterns (only when not making outgoing calls)
        loopback_patterns = ["pi", "raspberrypi", "linphone", "localhost", "127.0.0.1"]
        for pattern in loopback_patterns:
            if pattern and pattern.lower() in caller_number.lower():
                print(f"BLOCKING: Loopback pattern '{pattern}' detected: {caller_number}")
                return True
        
        # Block calls that are exactly our SIP username (only when not making outgoing calls)
        if our_username and caller_number == our_username:
            print(f"BLOCKING: Exact match to our username: {caller_number}")
            return True
            
        print(f"ALLOWING: Legitimate call from: {caller_number}")
        return False
    
    def get_our_sip_username(self):
        """Get our SIP username from configuration"""
        try:
            config = self.read_linphonerc()
            if "proxy_0" in config and "reg_identity" in config["proxy_0"]:
                sip_identity = config["proxy_0"]["reg_identity"]
                if "sip:" in sip_identity:
                    username = sip_identity.split("sip:")[1].split("@")[0]
                    print(f"Our SIP username: {username}")
                    return username
            if "auth_info_0" in config and "username" in config["auth_info_0"]:
                username = config["auth_info_0"]["username"]
                print(f"Our SIP username: {username}")
                return username
        except Exception as e:
            print(f"Error getting SIP username: {e}")
        return None
    
    def start_connection_monitoring(self):
        #self.connection_timer = QTimer(self)
        #self.connection_timer.timeout.connect(self.check_connection)
        #self.connection_timer.start(10000)
        #self.check_connection()
        pass

    def rotate_log_file(self):
        """Rotate log file if it gets too large"""
        try:
            if os.path.exists(LOG_FILE):
                file_size = os.path.getsize(LOG_FILE)
                # If log file is larger than 1MB, rotate it
                if file_size > 1024 * 1024:
                    print("Rotating log file...")
                    backup_file = f"{LOG_FILE}.backup"
                    if os.path.exists(backup_file):
                        os.remove(backup_file)
                    os.rename(LOG_FILE, backup_file)
                    # Create new empty log file
                    open(LOG_FILE, 'a').close()
                    print("Log file rotated successfully")
        except Exception as e:
            print(f"Error rotating log file: {e}")

    def clear_old_log_entries(self):
        """Clear old log entries to prevent infinite loop"""
        try:
            if os.path.exists(LOG_FILE):
                with open(LOG_FILE, 'r') as f:
                    lines = f.readlines()
                
                # Keep only the last 50 lines
                if len(lines) > 50:
                    with open(LOG_FILE, 'w') as f:
                        f.writelines(lines[-50:])
                    print("Cleared old log entries")
        except Exception as e:
            print(f"Error clearing log entries: {e}")

    def check_connection(self):
        try:
            # First check if linphonec process is running
            result = subprocess.run(["pgrep", "-f", "linphonec"], capture_output=True, text=True)
            if result.returncode != 0:
                self.connection_label.setText("Not Running")
                self.connection_label.setStyleSheet("color: red; font-family: Arial; font-size: 20px;")
                self.update_network_icon(False)
                # Try to restart if not running
                self.start_linphonec()
                return
    
            # Check registration status
            status = subprocess.run(["linphonecsh", "status", "register"], capture_output=True, text=True, timeout=10)
            output = status.stdout.strip().lower()
            
            print(f"Registration output: {output}")  # Debug
            
            if "registered=1" in output or "registered, identity" in output or "registration done" in output:
                self.connection_label.setText("Connected ✓")
                self.connection_label.setStyleSheet("color: green; font-family: Arial; font-size: 20px;")
                self.update_network_icon(True)
            elif "registered=0" in output or "progress" in output or "refreshing" in output:
                self.connection_label.setText("Connecting...")
                self.connection_label.setStyleSheet("color: orange; font-family: Arial; font-size: 20px;")
                self.update_network_icon(False) 
            elif "no such" in output or "error" in output:
                self.connection_label.setText("Not Configured")
                self.connection_label.setStyleSheet("color: red; font-family: Arial; font-size: 20px;")
                self.update_network_icon(False) 
            else:
                # Try alternative check
                try:
                    # Check if we can communicate with linphonec
                    test_result = subprocess.run(["linphonecsh", "generic", "status"], 
                                              capture_output=True, text=True, timeout=5)
                    if test_result.returncode == 0:
                        self.connection_label.setText("Ready")
                        self.connection_label.setStyleSheet("color: blue; font-family: Arial; font-size: 20px;")
                        self.update_network_icon(True)
                    else:
                        self.connection_label.setText("Error")
                        self.connection_label.setStyleSheet("color: red; font-family: Arial; font-size: 20px;")
                        self.update_network_icon(False)
                except:
                    self.connection_label.setText("Not Connected")
                    self.connection_label.setStyleSheet("color: red; font-family: Arial; font-size: 20px;")
                    self.update_network_icon(False)
                    
        except Exception as e:
            print(f"Connection check error: {e}")
            self.connection_label.setText("Error")
            self.connection_label.setStyleSheet("color: red; font-family: Arial; font-size: 20px;")
            self.update_network_icon(False)

    def closeEvent(self, event):
        """Clean up when application closes"""
        print("Cleaning up threads and resources...")
        
        # Stop all timers first
        timers = [
            'log_timer', 'call_state_timer', 'network_timer', 
            'call_timer', 'call_answer_timer', 'dialing_animation_timer',
            'call_timeout_timer', 'date_timer'
        ]
        
        for timer_name in timers:
            if hasattr(self, timer_name) and getattr(self, timer_name):
                timer = getattr(self, timer_name)
                if timer.isActive():
                    timer.stop()
        
        # Clean up threads
        self.cleanup_threads()
        
        # Clean up LED
        self.led.cleanup()
        
        # Stop any audio processes
        self.stop_ringtone()
        self.stop_caller_tune()
        
        event.accept()

    def play_caller_tune(self):
        """Play caller tune for outgoing calls"""
        print("Attempting to play caller tune...")
        
        # Stop any existing caller tune first
        self.stop_caller_tune()
        
        if os.path.exists(CALLER_TUNE_PATH):
            try:
                print(f"Caller tune file found at: {CALLER_TUNE_PATH}")
                
                # Set volume to maximum
                subprocess.run(["amixer", "set", "PCM", "100%"], capture_output=True)
                subprocess.run(["amixer", "set", "Master", "100%"], capture_output=True)
                subprocess.run(["amixer", "set", "Headphone", "100%"], capture_output=True)
                
                # Play caller tune in background with loop
                print("Starting caller tune playback...")
                self.caller_tune_process = subprocess.Popen(["aplay", "-D", "sysdefault:CARD=vc4hdmi0", CALLER_TUNE_PATH])

                # Start a timer to replay the caller tune when it ends
                self.caller_tune_timer = QTimer(self)
                self.caller_tune_timer.timeout.connect(self._check_and_replay_caller_tune)
                self.caller_tune_timer.start(2000)  # Check every 2 seconds
                
                print("Caller tune playback started successfully")
                
            except Exception as e:
                print(f"Error playing caller tune: {e}")
                # Fallback: Use speaker-test for beep
                self._play_fallback_caller_tune()
        else:
            print(f"Caller tune file not found at: {CALLER_TUNE_PATH}")
            # Use fallback beep
            self._play_fallback_caller_tune()
    
    def _check_and_replay_caller_tune(self):
        """Check if caller tune finished and replay if still dialing"""
        if (hasattr(self, 'caller_tune_process') and self.caller_tune_process and 
            self.caller_tune_process.poll() is not None and 
            self.stacked_layout.currentWidget() == self.dialing_screen):
            print("Replaying caller tune...")
            self.play_caller_tune()
    
    def _play_fallback_caller_tune(self):
        """Play fallback beep if caller tune file is missing"""
        try:
            print("Playing fallback caller beep...")
            self.caller_tune_process = subprocess.Popen([
                "speaker-test", 
                "-t", "sine", 
                "-f", "800",  # Different frequency for caller tune
                "-D", "default",
                "-l", "1"
            ])
            
            # Schedule next beep
            self.caller_tune_timer = QTimer(self)
            self.caller_tune_timer.timeout.connect(self._play_fallback_caller_tune)
            self.caller_tune_timer.start(2000)  # Beep every 2 seconds
            
        except Exception as e:
            print(f"Fallback caller tune also failed: {e}")
    
    def stop_caller_tune(self):
        """Stop caller tune playback completely"""
        print("Stopping caller tune...")
        
        # Stop the caller tune process
        if hasattr(self, 'caller_tune_process') and self.caller_tune_process:
            try:
                self.caller_tune_process.terminate()
                self.caller_tune_process.wait(timeout=1)
            except:
                try:
                    self.caller_tune_process.kill()
                except:
                    pass
                finally:
                    self.caller_tune_process = None
        
        # Stop the caller tune timer
        if hasattr(self, 'caller_tune_timer') and self.caller_tune_timer:
            self.caller_tune_timer.stop()
            self.caller_tune_timer = None
        
        print("Caller tune stopped")


    def play_ringtone(self):
        """Play ringtone through audio jack for incoming calls"""
        print("Attempting to play ringtone...")
        
        # Stop any existing ringtone first
        self.stop_ringtone()
        
        if os.path.exists(RINGTONE_PATH):
            try:
                print(f"Ringtone file found at: {RINGTONE_PATH}")
                
                # Set volume to maximum
                subprocess.run(["amixer", "set", "PCM", "100%"], capture_output=True)
                subprocess.run(["amixer", "set", "Master", "100%"], capture_output=True)
                subprocess.run(["amixer", "set", "Headphone", "100%"], capture_output=True)
                
                # Play ringtone in background with loop
                print("Starting ringtone playback...")
                self.ringtone_process = subprocess.Popen(["aplay", "-D", "sysdefault:CARD=vc4hdmi0", RINGTONE_PATH])
                
                # Start a timer to replay the ringtone when it ends
                self.ringtone_timer = QTimer(self)
                self.ringtone_timer.timeout.connect(self._check_and_replay_ringtone)
                self.ringtone_timer.start(2000)  # Check every 2 seconds
                
                print("Ringtone playback started successfully")
                
            except Exception as e:
                print(f"Error playing ringtone: {e}")
                # Fallback: Use speaker-test for beep
                self._play_fallback_ringtone()
        else:
            print(f"Ringtone file not found at: {RINGTONE_PATH}")
            # Use fallback beep
            self._play_fallback_ringtone()
    
    def _check_and_replay_ringtone(self):
        """Check if ringtone finished and replay if still on incoming screen"""
        if (hasattr(self, 'ringtone_process') and self.ringtone_process and 
            self.ringtone_process.poll() is not None and 
            self.stacked_layout.currentWidget() == self.incoming_screen):
            print("Replaying ringtone...")
            self.play_ringtone()
    
    def _play_fallback_ringtone(self):
        """Play fallback beep if ringtone file is missing"""
        try:
            print("Playing fallback beep...")
            self.ringtone_process = subprocess.Popen([
                "speaker-test", 
                "-t", "sine", 
                "-f", "1000",
                "-D", "default",
                "-l", "1"
            ])
            
            # Schedule next beep
            self.ringtone_timer = QTimer(self)
            self.ringtone_timer.timeout.connect(self._play_fallback_ringtone)
            self.ringtone_timer.start(3000)  # Beep every 3 seconds
            
        except Exception as e:
            print(f"Fallback ringtone also failed: {e}")
                
    def setup_system_audio(self):
        """Setup system audio for audio jack"""
        try:
            print("Setting up system audio for audio jack...")
            
            # Set volume to maximum
            subprocess.run(["amixer", "set", "PCM", "100%"], capture_output=True)
            subprocess.run(["amixer", "set", "Master", "100%"], capture_output=True)
            subprocess.run(["amixer", "set", "Headphone", "100%"], capture_output=True)
            subprocess.run(["amixer", "set", "Speaker", "100%"], capture_output=True)
            
            # Unmute all channels
            subprocess.run(["amixer", "set", "PCM", "unmute"], capture_output=True)
            subprocess.run(["amixer", "set", "Master", "unmute"], capture_output=True)
            subprocess.run(["amixer", "set", "Headphone", "unmute"], capture_output=True)
            
            print("System audio setup completed")
            return True
            
        except Exception as e:
            print(f"System audio setup failed: {e}")
            return False

    def stop_ringtone(self):
        """Stop ringtone playback completely"""
        print("Stopping ringtone...")
        
        # Stop the ringtone process
        if hasattr(self, 'ringtone_process') and self.ringtone_process:
            try:
                self.ringtone_process.terminate()
                self.ringtone_process.wait(timeout=1)
            except:
                try:
                    self.ringtone_process.kill()
                except:
                    pass
            finally:
                self.ringtone_process = None
        
        # Stop the ringtone timer
        if hasattr(self, 'ringtone_timer') and self.ringtone_timer:
            self.ringtone_timer.stop()
            self.ringtone_timer = None
        
        print("Ringtone stopped")
            
    def make_linphone_call(self, number):
        make_linphone_call_func(number)

    def show_error_message(self, message):
        """Show error message from any thread"""
        QMessageBox.critical(self, "Call Error", message)
