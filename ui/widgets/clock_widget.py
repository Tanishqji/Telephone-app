import math
from datetime import datetime
from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QPainter, QPen, QColor

class ClockWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(200, 200)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(1000)
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw clock face
        painter.setBrush(QColor(0, 34, 68, 200))
        painter.setPen(QPen(Qt.white, 3))
        painter.drawEllipse(10, 10, 180, 180)
        
        # Get current time
        current_time = datetime.now()
        hours = current_time.hour % 12
        minutes = current_time.minute
        seconds = current_time.second
        
        # Calculate angles
        hour_angle = (360 / 12) * hours + (360 / 12) * (minutes / 60)
        minute_angle = (360 / 60) * minutes
        second_angle = (360 / 60) * seconds
        
        # Draw hands
        center_x, center_y = 100, 100
        
        # Convert to integer coordinates
        # Hour hand
        hour_x = int(center_x + 40 * math.cos(math.radians(hour_angle - 90)))
        hour_y = int(center_y + 40 * math.sin(math.radians(hour_angle - 90)))
        painter.setPen(QPen(Qt.white, 4))
        painter.drawLine(center_x, center_y, hour_x, hour_y)
        
        # Minute hand
        minute_x = int(center_x + 60 * math.cos(math.radians(minute_angle - 90)))
        minute_y = int(center_y + 60 * math.sin(math.radians(minute_angle - 90)))
        painter.setPen(QPen(Qt.white, 3))
        painter.drawLine(center_x, center_y, minute_x, minute_y)
        
        # Second hand
        second_x = int(center_x + 70 * math.cos(math.radians(second_angle - 90)))
        second_y = int(center_y + 70 * math.sin(math.radians(second_angle - 90)))
        painter.setPen(QPen(Qt.red, 1))
        painter.drawLine(center_x, center_y, second_x, second_y)