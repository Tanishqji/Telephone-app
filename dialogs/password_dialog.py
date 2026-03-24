from config.setting import *
class PasswordDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Enter Password")
        self.setModal(True)
        self.setFixedSize(400, 300)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setStyleSheet("""
            QDialog {
                background-color: rgba(0, 51, 102, 0.9);  /* Semi-transparent */
                border: 2px solid white;
                border-radius: 10px;
            }
            QLabel {
                color: white;
                font-family: Arial;
                font-size: 28px;
            }
            QLineEdit {
                font-family: Arial;
                font-size: 24px;
                padding: 10px;
                text-align: center;
                background-color: white;
                color: black;
            }
            QPushButton {
                background-color: #004488;
                color: white;
                font-family: Arial;
                font-size: 20px;
                border: none;
                padding: 10px 20px;
                min-width: 100px;
            }
            QPushButton:pressed {
                background-color: #0055aa;
            }
        """)
        
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout()
        
        title_label = QLabel("Enter Password")
        title_label.setAlignment(Qt.AlignCenter)
        
        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.Password)
        # Add keyboard functionality
        self.password_edit.mousePressEvent = lambda event: self.show_keyboard(self.password_edit)
        
        ok_button = QPushButton("OK")
        ok_button.clicked.connect(self.check_password)
        
        back_button = QPushButton("Back")
        back_button.clicked.connect(self.reject)
        
        layout.addWidget(title_label)
        layout.addWidget(self.password_edit)
        layout.addWidget(ok_button)
        layout.addWidget(back_button)
        
        self.setLayout(layout)
    
    # Add this method to the PasswordDialog class
    def show_keyboard(self, target_entry):
        keyboard = KeyboardDialog(self, target_entry)
        keyboard.exec_()
        
    def check_password(self):
        if self.password_edit.text() == "1234":
            self.accept()
        else:
            #QMessageBox.warning(self, "Incorrect Password", "Please provide correct password")
            msg = CustomMessageBox("Incorrect Password", "Please provide correct password", "warning", self)
            msg.exec_()
