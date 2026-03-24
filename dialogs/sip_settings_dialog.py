
from config.setting import *

class SIPSettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("SIP Settings")
        self.setModal(True)
        self.setFixedSize(600, 600)  
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setStyleSheet("""
            QDialog {
                background-color: rgba(0, 51, 102, 0.9);
                border: 2px solid white;
                border-radius: 10px;
            }
            QLabel {
                color: white;
                font-family: Arial;
                font-size: 20px;
            }
            QLineEdit {
                font-family: Arial;
                font-size: 20px;
                padding: 5px;
                min-width: 300px;
                background-color: white;
                color: black;
            }
            QPushButton {
                background-color: #004488;
                color: white;
                font-family: Arial;
                font-size: 18px;
                border: none;
                padding: 10px 20px;
                min-width: 120px;
            }
            QPushButton:pressed {
                background-color: #0055aa;
            }
        """)
        
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout()
        
        # Load current config
        config = self.read_linphonerc()
        
        # SIP Username
        layout.addWidget(QLabel("SIP Username"))
        self.username_edit = QLineEdit()
        self.username_edit.setText(config.get("proxy_0", {}).get("reg_identity", "").split(":")[-1].split("@")[0] if ":" in config.get("proxy_0", {}).get("reg_identity", "") else "")
        self.username_edit.mousePressEvent = lambda event: self.show_keyboard(self.username_edit)
        layout.addWidget(self.username_edit)
        
        # SIP Password
        layout.addWidget(QLabel("SIP Password"))
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.Password)
        self.password_edit.setText(config.get("auth_info_0", {}).get("passwd", ""))
        self.password_edit.mousePressEvent = lambda event: self.show_keyboard(self.password_edit)
        layout.addWidget(self.password_edit)
        
        # SIP Domain
        layout.addWidget(QLabel("SIP Domain"))
        self.domain_edit = QLineEdit()
        domain = config.get("proxy_0", {}).get("reg_identity", "").split("@")[1] if "@" in config.get("proxy_0", {}).get("reg_identity", "") else ""
        self.domain_edit.setText(domain)
        self.domain_edit.mousePressEvent = lambda event: self.show_keyboard(self.domain_edit)
        layout.addWidget(self.domain_edit)
        
        # SIP Proxy
        layout.addWidget(QLabel("SIP Proxy"))
        self.proxy_edit = QLineEdit()
        proxy = config.get("proxy_0", {}).get("reg_proxy", "").split(":")[-1] if ":" in config.get("proxy_0", {}).get("reg_proxy", "") else ""
        self.proxy_edit.setText(proxy)
        self.proxy_edit.mousePressEvent = lambda event: self.show_keyboard(self.proxy_edit)
        layout.addWidget(self.proxy_edit)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        register_btn = QPushButton("Register Now")
        register_btn.clicked.connect(self.save_and_register)
        
        back_btn = QPushButton("Back")
        back_btn.clicked.connect(self.reject)
        
        button_layout.addWidget(register_btn)
        button_layout.addWidget(back_btn)
        
        layout.addLayout(button_layout)
        self.setLayout(layout)

    # Add this method to the SIPSettingsDialog class
    def show_keyboard(self, target_entry):
        keyboard = KeyboardDialog(self, target_entry)
        keyboard.exec_()

    def read_linphonerc(self):
        config = {}
        try:
            with open(LINPHONE_CONFIG_PATH, 'r') as file:
                section = None
                for line in file:
                    line = line.strip()
                    if line.startswith("["):
                        section = line[1:-1]
                        config[section] = {}
                    elif "=" in line:
                        key, value = line.split("=", 1)
                        config[section][key.strip()] = value.strip()
        except FileNotFoundError:
            pass
        return config
        
    def save_linphonerc(self, config):
        try:
            with open(LINPHONE_CONFIG_PATH, 'w') as file:
                for section, settings in config.items():
                    file.write(f"[{section}]\n")
                    for key, value in settings.items():
                        file.write(f"{key}={value}\n")
        except Exception as e:
            #QMessageBox.critical(self, "Error", f"Failed to save configuration: {str(e)}")
            msg = CustomMessageBox("Error", f"Failed to save configuration: {str(e)}", "error", self)
            msg.exec_()
            
    def configure_usb_microphone(self):
        try:
            print("Configuring audio devices for audio jack...")
            
            # Update linphone configuration
            config = self.read_linphonerc()
            config.setdefault("sound", {})
            
            # Force audio jack for all output
            config["sound"]["capture_dev_id"] = "4"
            config["sound"]["playback_dev_id"] = "3"
            config["sound"]["ringer_dev_id"] = "3"
            
            # Critical audio settings
            config["sound"]["echocancellation"] = "1"
            config["sound"]["media_ringing_enabled"] = "1"
            config["sound"]["ring_enabled"] = "1"
            config["sound"]["playback_gain_db"] = "3.0"  # Increase volume
            
            # Additional settings for better audio
            config.setdefault("rtp", {})
            config["rtp"]["audio_jitt_comp"] = "60"
            
            self.save_linphonerc(config)
            
            print("Audio jack configuration saved successfully")
            return True
    
        except Exception as e:
            print(f"Error configuring audio devices: {e}")
            return False
            
    def test_audio_devices(self):
        """Test if audio devices are working"""
        try:
            # Test playback (speaker)
            print("Testing audio playback...")
            test_file = "/usr/share/sounds/alsa/Front_Left.wav"
            if os.path.exists(test_file):
                subprocess.run(["aplay", test_file], timeout=5)
            else:
                # Generate a test tone
                subprocess.run(["speaker-test", "-t", "sine", "-f", "1000", "-l", "1"], timeout=5)
            print("Playback test completed")
            
            # Test capture (microphone) - optional
            print("Audio devices test completed")
            return True
        except Exception as e:
            print(f"Audio test failed: {e}")
            return False

    def test_audio_jack(self):
        """Test audio jack output"""
        try:
            print("Testing audio jack output...")
            
            # Test with speaker-test (should come through audio jack)
            result = subprocess.run([
                "speaker-test", 
                "-t", "sine", 
                "-f", "1000",
                "-D", "default",
                "-l", "2"
            ], timeout=10, capture_output=True, text=True)
            
            print("Audio jack test completed")
            return "error" not in result.stderr.lower()
            
        except Exception as e:
            print(f"Audio jack test failed: {e}")
            return False

    def save_and_register(self):
        username = self.username_edit.text()
        password = self.password_edit.text()
        domain = self.domain_edit.text()
        proxy = self.proxy_edit.text()
    
        if not all([username, password, domain, proxy]):
            #QMessageBox.warning(self, "Missing Information", "Please fill all fields.")
            msg = CustomMessageBox("Missing Information", "Please fill all fields.", "warning", self)
            msg.exec_()
            return
    
        config = self.read_linphonerc()
        
        # Clear existing config sections to avoid duplicates
        for key in list(config.keys()):
            if key.startswith("auth_info_") or key.startswith("proxy_"):
                del config[key]
        
        # Create new auth info section
        config["auth_info_0"] = {
            "username": username,
            "userid": username,
            "passwd": password,
            "realm": "*",
            "reg_sendregister": "1"
        }
    
        # Create new proxy section
        config["proxy_0"] = {
            "reg_identity": f"sip:{username}@{domain}",
            "reg_proxy": f"sip:{proxy}",
            "reg_route": f"sip:{proxy}",
            "reg_expires": "3600",
            "reg_sendregister": "1",
            "publish": "0"
        }
    
        # SIP settings with random port
        config.setdefault("sip", {})
        config["sip"]["sip_port"] = str(random.randint(5062, 5090))
        config["sip"]["sip_random_port"] = "0"  # Use fixed port
        
        # Network settings
        config.setdefault("net", {})
        config["net"]["firewall_policy"] = "PolicyNoFirewall"
        config["net"]["enable_sip_keep_alive"] = "1"
        
        # Sound settings
        config.setdefault("sound", {})
        config["sound"]["capture_dev_id"] = "4"
        config["sound"]["playback_dev_id"] = "3"
        config["sound"]["ringer_dev_id"] = "3"
        config["sound"]["echocancellation"] = "1"
        config["sound"]["media_ringing_enabled"] = "1"
        config["sound"]["ring_enabled"] = "1"
        config["sound"]["playback_gain_db"] = "3.0"
    
        self.save_linphonerc(config)
    
        # Configure audio
        if self.configure_usb_microphone():
            #QMessageBox.information(self, "Success", "Configuration saved successfully!")
            msg = CustomMessageBox("Success", "Configuration saved successfully!", "info", self)
            msg.exec_()
        else:
            #QMessageBox.warning(self, "Warning", "Configuration saved, but audio setup had issues.")
            msg = CustomMessageBox("Warning", "Configuration saved, but audio setup had issues.", "warning", self)
            msg.exec_()
    
        try:
            # Kill existing processes
            subprocess.run(["pkill", "-9", "-f", "linphonec"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(3)
            
            # Clear port conflicts
            subprocess.run(["fuser", "-k", "5060/udp"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["fuser", "-k", "5060/tcp"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)
            
            # Start linphonec with new settings
            print("Starting linphonec with new configuration...")
            subprocess.Popen(
                ["linphonec", "-C", "-c", LINPHONE_CONFIG_PATH, "--pipe"],  # ADD --pipe
                stdout=open("/home/pi/linphonec_output.log", "a"),
                stderr=subprocess.STDOUT
            )
    
            time.sleep(5)  # Give time for registration
    
            # Check registration status
            try:
                status = subprocess.run(["linphonecsh", "status", "register"], capture_output=True, text=True, timeout=10)
                print(f"Registration status: {status.stdout}")
                
                if "registered" in status.stdout.lower():
                    #QMessageBox.information(self, "Success", "SIP registration successful!")
                    msg = CustomMessageBox("Success", "SIP registration successful!", "info", self)
                    msg.exec_()
                else:
                    #QMessageBox.warning(self, "Registration", "SIP registration may have failed. Check the logs.")
                    msg = CustomMessageBox("Registration", "SIP registration may have failed. Check the logs.", "warning", self)
                    msg.exec_()
                    
            except Exception as status_e:
                print(f"Error checking registration status: {status_e}")
                #QMessageBox.warning(self, "Status Check", "Could not verify registration status. Check manually.")
                msg = CustomMessageBox("Status Check", "Could not verify registration status. Check manually.", "warning", self)
                msg.exec_()
    
        except Exception as e:
            #QMessageBox.critical(self, "Error", f"Failed to restart SIP client: {str(e)}")
            msg = CustomMessageBox("Error", f"Failed to restart SIP client: {str(e)}", "error", self)
            msg.exec_()
