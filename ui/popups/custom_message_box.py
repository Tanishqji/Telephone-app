from PyQt5.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout, QHBoxLayout
from PyQt5.QtCore import Qt

from config.setting import *
class CustomMessageBox(QDialog):
    def __init__(self, title, message, message_type="info", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setFixedSize(350, 200)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        
        # Set different colors based on message type
        if message_type == "warning":
            bg_color = "#885500"  # Orange
            button_color = "#cc8800"
        elif message_type == "error":
            bg_color = "#880000"  # Red
            button_color = "#cc4444"
        elif message_type == "question":
            bg_color = "#005588"  # Blue
            button_color = "#0077aa"
        else:  # info
            bg_color = "#008855"  # Green
            button_color = "#00aa66"
        
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {bg_color};
                border: 2px solid white;
                border-radius: 10px;
            }}
            QLabel {{
                color: white;
                font-family: Helvetica;
                font-size: 16px;
                background-color: transparent;
            }}
            QPushButton {{
                background-color: {button_color};
                color: white;
                font-family: Helvetica;
                font-size: 14px;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                min-width: 80px;
            }}
            QPushButton:pressed {{
                background-color: #666666;
            }}
        """)
        
        self.initUI(title, message, message_type)
        
    def initUI(self, title, message, message_type):
        layout = QVBoxLayout()
        
        # Title
        title_label = QLabel(title)
        title_label.setFont(QFont("Helvetica", 18, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("padding: 10px;")
        
        # Message
        message_label = QLabel(message)
        message_label.setFont(QFont("Helvetica", 14))
        message_label.setAlignment(Qt.AlignCenter)
        message_label.setWordWrap(True)
        message_label.setStyleSheet("padding: 10px;")
        
        # Button(s)
        button_layout = QHBoxLayout()
        button_layout.setAlignment(Qt.AlignCenter)
        
        if message_type == "question":
            yes_button = QPushButton("Yes")
            yes_button.clicked.connect(self.accept)
            
            no_button = QPushButton("No")
            no_button.clicked.connect(self.reject)
            
            button_layout.addWidget(yes_button)
            button_layout.addWidget(no_button)
        else:
            ok_button = QPushButton("OK")
            ok_button.clicked.connect(self.accept)
            button_layout.addWidget(ok_button)
        
        layout.addWidget(title_label)
        layout.addWidget(message_label)
        layout.addStretch()
        layout.addLayout(button_layout)
        
        self.setLayout(layout)