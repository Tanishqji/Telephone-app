from PyQt5.QtWidgets import QPushButton
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPainter, QPen, QFont
from config.setting import *
## the button explained of hte ui that is circular and has a text and subtext and it is used for the main menu of the phone
class CircularButton(QPushButton):

    def __init__(self, text, subtext="", parent=None):
        super().__init__(parent)
        self.text = text
        self.subtext = subtext
        self.setFixedSize(90, 90)
        self.setStyleSheet("""
            QPushButton {
                background-color: #444444;
                border-radius: 45px;
                border: none;
                color: white;
                font-weight: bold;
            }
            QPushButton:focus {
                outline: none;
                border: none;
            }
        """)
## this is the  paint  event for smooth edges and call of the parent class and then it draws the text and subtext in the center of the button with a specific font and color 
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(Qt.white))
        
        font = QFont("Arial", 12, QFont.Bold)
        painter.setFont(font)
        
        if self.subtext:
            painter.drawText(self.rect(), Qt.AlignCenter, f"{self.text}\n{self.subtext}")
        else:
            painter.drawText(self.rect(), Qt.AlignCenter, self.text)