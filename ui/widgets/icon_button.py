import os
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QPushButton, QLabel
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QPixmap, QIcon

class IconButton(QWidget):
    def __init__(self, icon_path, text, parent=None):
        super().__init__(parent)
        self.icon_path = icon_path
        self.text = text
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(5)
        
        self.button = QPushButton()
        self.button.setFixedSize(80, 80)
        self.button.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                outline: none;
            }
            QPushButton:focus {
                outline: none;
                border: none;
            }
        """)
        
        if os.path.exists(self.icon_path):
            pixmap = QPixmap(self.icon_path).scaled(70, 70, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.button.setIcon(QIcon(pixmap))
            self.button.setIconSize(QSize(70, 70))
        
        self.label = QLabel(self.text)
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet("color: white; font-family: Helvetica; font-size: 12px;")
        
        layout.addWidget(self.button)
        layout.addWidget(self.label)
        self.setLayout(layout)
        
    def clicked(self):
        return self.button.clicked
