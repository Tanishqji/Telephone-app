from PyQt5.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt

from config.setting import *
class CustomPopup(QDialog):
    def __init__(self, title, message, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setFixedSize(300, 150)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setStyleSheet("""
            QDialog {
                background-color: #002b5c;
            }
            QLabel {
                color: white;
                font-family: Helvetica;
            }
            QPushButton {
                background-color: gray;
                color: white;
                font-family: Helvetica;
                font-size: 22px;
                border: none;
                padding: 10px;
            }
            QPushButton:pressed {
                background-color: #555555;
            }
        """)
        
        layout = QVBoxLayout()
        
        title_label = QLabel(title)
        title_label.setFont(QFont("Helvetica", 16, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        
        message_label = QLabel(message)
        message_label.setFont(QFont("Helvetica", 12))
        message_label.setAlignment(Qt.AlignCenter)
        message_label.setWordWrap(True)
        
        ok_button = QPushButton("OK")
        ok_button.clicked.connect(self.accept)
        
        layout.addWidget(title_label)
        layout.addWidget(message_label)
        layout.addWidget(ok_button)
        
        self.setLayout(layout)