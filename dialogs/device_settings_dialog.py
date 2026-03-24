from config.setting import *
from PyQt5.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QLineEdit
from ui.popups.custom_message_box import CustomMessageBox
import keyboard_dialog
import json
import os
from ui.popups.custom_popup import CustomPopup 
class DeviceSettingsDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Device Settings")
        self.setModal(True)
        self.setFixedSize(600, 500)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setStyleSheet("""
            QDialog {
                background-color: rgba(0, 51, 102, 0.9);  /* Semi-transparent */
                border: 2px solid white;
                border-radius: 10px;
            }
            QLabel {
                color: white;
                font-family: Helvetica;
                font-size: 18px;
                font-weight: bold;
            }
            QLineEdit {
                font-family: Helvetica;
                font-size: 20px;
                padding: 12px;
                background-color: white;
                color: black;
                border: 2px solid #cccccc;
                border-radius: 8px;
                min-width: 300px;
            }
            QPushButton {
                background-color: #004488;
                color: white;
                font-family: Helvetica;
                font-size: 16px;
                border: none;
                padding: 12px 20px;
                border-radius: 8px;
                min-width: 120px;
            }
            QPushButton:pressed {
                background-color: #0055aa;
            }
            #saveButton {
                background-color: #008800;
            }
            #saveButton:pressed {
                background-color: #00aa00;
            }
        """)
        
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Title
        title_label = QLabel("Device Settings")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font-size: 24px;")
        
        # Phone Number
        number_label = QLabel("Phone Number:")
        self.number_edit = QLineEdit()
        self.number_edit.setPlaceholderText("Enter your phone number")
        # Connect to keyboard
        self.number_edit.mousePressEvent = lambda event: self.show_keyboard(self.number_edit)
        
        # Location
        location_label = QLabel("Location:")
        self.location_edit = QLineEdit()
        self.location_edit.setPlaceholderText("Enter your location")
        # Connect to keyboard
        self.location_edit.mousePressEvent = lambda event: self.show_keyboard(self.location_edit)
        
        # Buttons
        button_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        save_btn.setObjectName("saveButton")
        save_btn.clicked.connect(self.save_settings)
        
        back_btn = QPushButton("Back")
        back_btn.clicked.connect(self.reject)
        
        button_layout.addWidget(save_btn)
        button_layout.addWidget(back_btn)
        
        layout.addWidget(title_label)
        layout.addStretch()
        layout.addWidget(number_label)
        layout.addWidget(self.number_edit)
        layout.addWidget(location_label)
        layout.addWidget(self.location_edit)
        layout.addStretch()
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        self.load_settings()
    
    def show_keyboard(self, target_entry):
        """Show keyboard for the target entry field"""
        keyboard = KeyboardDialog(self, target_entry)
        keyboard.exec_()
    
    def load_settings(self):
        """Load saved device settings"""
        try:
            settings_file = "/home/pi/device_settings.json"
            if os.path.exists(settings_file):
                with open(settings_file, 'r') as f:
                    
                    settings = json.load(f)
                    self.number_edit.setText(settings.get('number', ''))
                    self.location_edit.setText(settings.get('location', ''))
        except Exception as e:
            print(f"Error loading device settings: {e}")
    
    def save_settings(self):
        """Save device settings to file"""
        try:
            number = self.number_edit.text().strip()
            location = self.location_edit.text().strip()
            
            if not number and not location:
                msg = CustomMessageBox("Warning", "Please enter at least one field.", "warning", self)
                msg.exec_()
                return
            
            settings = {
                'number': number,
                'location': location
            }
            
            settings_file = "/home/pi/device_settings.json"
            with open(settings_file, 'w') as f:
                json.dump(settings, f, indent=4)
            
            # Update the main window display
            if self.parent():
                self.parent().update_device_settings_display()
            
            msg = CustomMessageBox("Success", "Device settings saved successfully!", "info", self)
            msg.exec_()
            self.accept()
            
        except Exception as e:
            print(f"Error saving device settings: {e}")
            msg = CustomMessageBox("Error", f"Failed to save settings: {str(e)}", "error", self)
            msg.exec_()
