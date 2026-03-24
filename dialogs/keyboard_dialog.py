from config.setting import *
from PyQt5.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QWidget, QLineEdit
from PyQt5.QtGui import QGuiApplication, QFont
from PyQt5.QtCore import Qt
from ui.popups.custom_message_box import CustomMessageBox


class KeyboardDialog(QDialog):
    def __init__(self, parent=None, target_entry=None):
        super().__init__(parent)
        self.target_entry = target_entry
        self.capslock_on = False

        self.setWindowTitle("Keyboard")
        self.setModal(True)
        self.setMinimumSize(480, 600)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)

        self.setStyleSheet(""" 
            QDialog {
                background-color: rgba(0, 51, 102, 0.95);
                border: 2px solid white;
                border-radius: 10px;
            }
            QLineEdit {
                font-size: 24px;
                padding: 15px;
                background-color: white;
                border-radius: 10px;
                margin: 10px;
            }
            QPushButton {
                background-color: #004488;
                color: white;
                font-size: 12px;
                min-width: 30px;
                min-height: 40px;
            }
            QPushButton:pressed {
                background-color: #0055aa;
            }
            #spaceButton { background-color: #006600; }
            #okButton { background-color: #008800; }
            #backspaceButton { background-color: #aa4444; }
            #backButton { background-color: #885500; font-size: 16px; }
            #capslockButton { background-color: #555555; }
            #capslockButton:checked { background-color: #0077aa; }
        """)

        self.initUI()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # ===== INPUT =====
        input_container = QWidget()
        input_container.setFixedHeight(70)
        input_layout = QHBoxLayout()

        back_btn = QPushButton("Back")
        back_btn.setObjectName("backButton")
        back_btn.setFixedSize(80, 50)
        back_btn.clicked.connect(self.reject)

        self.input_display = QLineEdit()
        self.input_display.setReadOnly(True)

        if self.target_entry:
            self.input_display.setText(self.target_entry.text())

        input_layout.addWidget(back_btn)
        input_layout.addWidget(self.input_display, 1)
        input_container.setLayout(input_layout)

        layout.addWidget(input_container)

        # ===== KEYBOARD =====
        keyboard_widget = QWidget()
        keyboard_layout = QVBoxLayout()
        keyboard_layout.setSpacing(5)

        keys = [
            "1 2 3 4 5 6 7 8 9 0".split(),
            "q w e r t y u i o p".split(),
            "a s d f g h j k l".split(),
            "z x c v b n m".split(),
            ["CAPS", "@", ".", "-", "_", "⌫"],
            ["SPACE", "OK"]
        ]

        for row_keys in keys:
            row_layout = QHBoxLayout()
            row_layout.setAlignment(Qt.AlignCenter)

            for key in row_keys:
                button = QPushButton(self.get_key_display_text(key))

                if key == "⌫":
                    button.setObjectName("backspaceButton")
                    button.setFixedSize(30, 30)
                    button.clicked.connect(self.backspace)

                elif key == "CAPS":
                    button.setObjectName("capslockButton")
                    button.setFixedSize(30, 30)
                    button.setCheckable(True)
                    button.clicked.connect(self.toggle_capslock)

                elif key == "SPACE":
                    button.setObjectName("spaceButton")
                    button.setFixedSize(180, 40)  # ✅ FIXED
                    button.clicked.connect(lambda: self.insert_text(" "))

                elif key == "OK":
                    button.setObjectName("okButton")
                    button.setFixedSize(60, 40)
                    button.clicked.connect(self.accept)

                else:
                    button.setFixedSize(30, 30)
                    button.clicked.connect(lambda checked, k=key: self.insert_text(k))

                row_layout.addWidget(button)

            keyboard_layout.addLayout(row_layout)

        keyboard_layout.addStretch()  # ✅ IMPORTANT FIX (prevents overlap)

        keyboard_widget.setLayout(keyboard_layout)
        layout.addWidget(keyboard_widget)

        self.setLayout(layout)

    # ===== LOGIC =====
    def get_key_display_text(self, key):
        if self.capslock_on and key.isalpha():
            return key.upper()
        return key

    def toggle_capslock(self):
        self.capslock_on = not self.capslock_on
        self.update_keyboard_display()

    def update_keyboard_display(self):
        for row_layout in self.findChildren(QHBoxLayout):
            for i in range(row_layout.count()):
                item = row_layout.itemAt(i)
                if item and item.widget():
                    btn = item.widget()
                    text = btn.text().lower()

                    if text in ["⌫", "caps", "space", "ok"]:
                        continue

                    if text.isalpha():
                        btn.setText(text.upper() if self.capslock_on else text.lower())

    def insert_text(self, text):
        if self.capslock_on and text.isalpha():
            text = text.upper()

        new_text = self.input_display.text() + text
        self.input_display.setText(new_text)

        if self.target_entry:
            self.target_entry.setText(new_text)

    def backspace(self):
        text = self.input_display.text()[:-1]
        self.input_display.setText(text)

        if self.target_entry:
            self.target_entry.setText(text)

    def accept(self):
        if self.target_entry:
            self.target_entry.setText(self.input_display.text())
        super().accept()

    def reject(self):
        super().reject()

    def showEvent(self, event):
        super().showEvent(event)

        screen = QGuiApplication.primaryScreen()
        geo = screen.geometry()

        x = (geo.width() - self.width()) // 2
        y = geo.y() + geo.height() - self.height()

        self.move(x, y)