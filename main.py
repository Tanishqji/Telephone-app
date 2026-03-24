from config.setting import *
import sys
import os
from ui.main_window import PhoneApp
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QFont
os.environ['QT_QPA_PLATFORM'] = 'xcb'

os.environ['XDG_RUNTIME_DIR'] = '/tmp/runtime-pi'

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Set application-wide font
    font = QFont("Helvetica", 12)
    app.setFont(font)
    
    app.setStyleSheet("""
        QPushButton:focus, QLineEdit:focus, QDialog:focus {
            outline: none;
            border: none;
        }
    """)

    main_window = PhoneApp()
    main_window.showFullScreen()
    
    sys.exit(app.exec_())