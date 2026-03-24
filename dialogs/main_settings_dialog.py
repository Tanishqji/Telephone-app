from config.setting import *
from PyQt5.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout
import device_settings_dialog
import sip_settings_dialog
import static_ip_dialog
from PyQt5.QtCore import Qt
class MainSettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setModal(True)
        self.setFixedSize(400, 400)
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
            QPushButton {
                background-color: #004488;
                color: white;
                font-family: Helvetica;
                font-size: 18px;
                border: none;
                padding: 15px 20px;
                border-radius: 8px;
                min-width: 200px;
                min-height: 20px;
                margin: 10px;
            }
            QPushButton:pressed {
                background-color: #0055aa;
            }
        """)
        
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Title
        title_label = QLabel("Settings")
        title_label.setAlignment(Qt.AlignCenter)
        
        # SIP Settings Button
        sip_btn = QPushButton("SIP Settings")
        sip_btn.clicked.connect(self.open_sip_settings)
        
        # Device Settings Button
        device_btn = QPushButton("Device Settings")
        device_btn.clicked.connect(self.open_device_settings)

        # Static IP Button
        static_ip_btn = QPushButton("Set Static IP")
        static_ip_btn.clicked.connect(self.open_static_ip_settings)

        
        # Back Button
        back_btn = QPushButton("Back")
        back_btn.clicked.connect(self.reject)
        
        layout.addWidget(title_label)
        layout.addStretch()
        layout.addWidget(sip_btn)
        layout.addWidget(device_btn)
        layout.addWidget(static_ip_btn)
        layout.addStretch()
        layout.addWidget(back_btn)
        
        self.setLayout(layout)
    
    def open_sip_settings(self):
        """Open SIP settings dialog"""
        self.accept()  # Close this dialog first
        sip_dialog = sip_settings_dialog(self.parent())
        sip_dialog.exec_()
    
    def open_device_settings(self):
        """Open device settings dialog"""
        self.accept()  # Close this dialog first
        device_dialog = device_settings_dialog(self.parent())
        device_dialog.exec_()

    def open_static_ip_settings(self):
        self.accept()
        dlg = static_ip_dialog(self.parent())
        dlg.exec_()