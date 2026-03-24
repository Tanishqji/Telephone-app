from PyQt5.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout, QHBoxLayout
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt

from config.setting import *
class YesNoPopup(QDialog):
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
                color: white;
                font-family: Helvetica;
                font-size: 12px;
                border: none;
                padding: 10px;
                min-width: 80px;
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
        
        button_layout = QHBoxLayout()
        
        yes_button = QPushButton("Yes")
        yes_button.setStyleSheet("background-color: green;")
        yes_button.clicked.connect(self.accept)
        
        no_button = QPushButton("No")
        no_button.setStyleSheet("background-color: red;")
        no_button.clicked.connect(self.reject)
        
        button_layout.addWidget(yes_button)
        button_layout.addWidget(no_button)
        
        layout.addWidget(title_label)
        layout.addWidget(message_label)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)