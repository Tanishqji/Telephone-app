from PyQt5.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QWidget, QLineEdit,QtGui, QGuiApplication, QFont
from config.setting import *
from ui.popups.custom_message_box import CustomMessageBox

from ui.popups.custom_popup import CustomPopup
class ContactNameDialog(QDialog):
    def __init__(self, number, parent=None):
        super().__init__(parent)
        self.number = number
        self.name = ""
        self.capslock_on = False  # Track capslock state
        self.setWindowTitle("Enter Name")
        self.setModal(True)
        self.setFixedSize(650, 600)  # Reduced height for bottom placement
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setStyleSheet("""
            QDialog {
                background-color: rgba(0, 51, 102, 0.95);
                border: 2px solid white;
                border-radius: 10px;
            }
            QLabel {
                color: white;
                font-family: Helvetica;
            }
            QLineEdit {
                font-family: Helvetica;
                font-size: 24px;
                padding: 10px;
                text-align: center;
                background-color: white;
                color: black;
                border: 2px solid #0055aa;
                border-radius: 8px;
                margin: 10px;
            }
            QPushButton {
                background-color: #004080;
                color: white;
                font-family: Helvetica;
                font-size: 12px;
                border: none;
                padding: 10px;
                min-width: 30px;
                min-height: 40px;
            }
            QPushButton:pressed {
                background-color: #0055aa;
            }
            #okButton {
                background-color: green;
                font-size: 14px;
                min-width: 100px;
                min-height: 50px;
            }
            #backButton {
                background-color: #885500;
                font-size: 14px;
                min-width: 100px;
                min-height: 50px;
            }
            #capslockButton {
                background-color: #555555;
                font-size: 12px;
            }
            #capslockButton:checked {
                background-color: #0077aa;
            }
        """)
        
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        
        title_label = QLabel("Enter Name")
        title_label.setFont(QFont("Helvetica", 16, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        
        self.name_entry = QLineEdit()
        self.name_entry.setPlaceholderText("Enter contact name")
        # Make entry field clickable to show keyboard
        self.name_entry.mousePressEvent = lambda event: self.show_keyboard()
        
        # Use the same keyboard layout as other dialogs
        keyboard_widget = self.create_keyboard_widget()
        
        # Bottom buttons: Back and OK only
        bottom_button_layout = QHBoxLayout()
        bottom_button_layout.setAlignment(Qt.AlignCenter)
        
        back_button = QPushButton("BACK")
        back_button.setObjectName("backButton")
        back_button.clicked.connect(self.reject)
        
        ok_button = QPushButton("OK")
        ok_button.setObjectName("okButton")
        ok_button.clicked.connect(self.save_and_close)
        
        bottom_button_layout.addWidget(back_button)
        bottom_button_layout.addWidget(ok_button)
        
        layout.addWidget(title_label)
        layout.addWidget(self.name_entry)
        layout.addWidget(keyboard_widget)
        layout.addLayout(bottom_button_layout)
        
        self.setLayout(layout)
    
    def create_keyboard_widget(self):
        widget = QWidget()
        layout = QVBoxLayout()
        
        keys = [
            "1 2 3 4 5 6 7 8 9 0".split(),
            "q w e r t y u i o p".split(),
            "a s d f g h j k l".split(),
            "z x c v b n m".split(),
            ["CAPS", "@", ".", "-", "_", "⌫"],  # Added CAPS to symbols row, removed OK
            ["SPACE"]  # Only SPACE in last row
        ]
        
        for row_keys in keys:
            row_layout = QHBoxLayout()
            row_layout.setAlignment(Qt.AlignCenter)
            
            for key in row_keys:
                button = QPushButton(self.get_key_display_text(key))
                button.setFixedSize(30, 45)  # Slightly larger for better touch
                
                if key == "⌫":
                    button.setObjectName("backspaceButton")
                    button.clicked.connect(self.backspace)
                elif key == "CAPS":  # CapsLock button
                    button.setObjectName("capslockButton")
                    button.setCheckable(True)
                    button.clicked.connect(self.toggle_capslock)
                elif key == "SPACE":
                    button.setObjectName("spaceButton")
                    button.setFixedSize(200, 45)  # Wider space button
                    button.clicked.connect(lambda: self.insert_text(" "))
                else:
                    button.clicked.connect(lambda checked, k=key: self.insert_text(k))
                
                row_layout.addWidget(button)
            
            layout.addLayout(row_layout)
        
        widget.setLayout(layout)
        return widget
    
    def get_key_display_text(self, key):
        """Get the display text for a key based on capslock state"""
        if self.capslock_on and key.isalpha() and len(key) == 1:
            return key.upper()
        return key
    
    def toggle_capslock(self):
        """Toggle capslock state and update keyboard"""
        self.capslock_on = not self.capslock_on
        self.update_keyboard_display()
    
    def update_keyboard_display(self):
        """Update all key displays based on capslock state"""
        for row_layout in self.findChildren(QHBoxLayout):
            for i in range(row_layout.count()):
                item = row_layout.itemAt(i)
                if item and item.widget():
                    button = item.widget()
                    text = button.text().lower()  # Get original text
                    
                    # Skip special buttons
                    if text in ["⌫", "caps", "space"]:
                        continue
                    
                    # Update alphabetic keys
                    if text and len(text) == 1 and text.isalpha():
                        if self.capslock_on:
                            button.setText(text.upper())
                        else:
                            button.setText(text.lower())
        
        # Update capslock button appearance
        capslock_btn = self.findChild(QPushButton, "capslockButton")
        if capslock_btn:
            capslock_btn.setChecked(self.capslock_on)
    
    def showEvent(self, event):
        super().showEvent(event)

        screen = QGuiApplication.primaryScreen()
        geo = screen.geometry()

        x = (geo.width() - self.width()) // 2
        y = geo.y() + geo.height() - self.height()

        self.move(x, y)
    
    def show_keyboard(self):
        # Keyboard is already integrated, so just ensure focus
        self.name_entry.setFocus()
    
    def insert_text(self, text):
        current_text = self.name_entry.text()
        # Apply capslock state to the text
        if self.capslock_on and text.isalpha() and len(text) == 1:
            text = text.upper()
        
        self.name_entry.setText(current_text + text)
    
    def backspace(self):
        current_text = self.name_entry.text()
        self.name_entry.setText(current_text[:-1])
            
    def save_and_close(self):
        self.name = self.name_entry.text().strip()
        if self.name:
            self.accept()
        else:
            msg = CustomMessageBox("Missing Name", "Please enter a name.", "warning", self)
            msg.exec_()