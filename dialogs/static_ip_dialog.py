from config.setting import *
class StaticIPDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Set Static IP")
        self.setModal(True)
        self.setFixedSize(600, 500)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)

        self.setStyleSheet("""
            QDialog {
                background-color: rgba(0, 51, 102, 0.95);
                border: 2px solid white;
                border-radius: 10px;
            }
            QLabel {
                color: white;
                font-size: 18px;
            }
            QLineEdit {
                font-size: 20px;
                padding: 10px;
                background-color: white;
                color: black;
                border-radius: 8px;
            }
            QPushButton {
                background-color: #004488;
                color: white;
                font-size: 16px;
                padding: 12px;
                border-radius: 8px;
                min-width: 140px;
            }
            QPushButton:pressed {
                background-color: #0055aa;
            }
            #applyBtn {
                background-color: #008800;
            }
        """)

        self.initUI()

    def initUI(self):
        layout = QVBoxLayout()
        layout.setSpacing(15)

        title = QLabel("Ethernet Static IP Configuration")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Helvetica", 22, QFont.Bold))

        self.ip_edit = QLineEdit()
        self.ip_edit.setPlaceholderText("Static IP (e.g. 192.168.1.50)")
        self.ip_edit.mousePressEvent = lambda e: self.show_keyboard(self.ip_edit)

        self.gateway_edit = QLineEdit()
        self.gateway_edit.setPlaceholderText("Gateway (e.g. 192.168.1.1)")
        self.gateway_edit.mousePressEvent = lambda e: self.show_keyboard(self.gateway_edit)


        self.dns_edit = QLineEdit()
        self.dns_edit.setPlaceholderText("DNS (e.g. 8.8.8.8)")
        self.dns_edit.mousePressEvent = lambda e: self.show_keyboard(self.dns_edit)


        btn_layout = QHBoxLayout()
        apply_btn = QPushButton("Apply")
        apply_btn.setObjectName("applyBtn")
        apply_btn.clicked.connect(self.apply_static_ip)

        back_btn = QPushButton("Back")
        back_btn.clicked.connect(self.reject)

        btn_layout.addWidget(apply_btn)
        btn_layout.addWidget(back_btn)

        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(self.ip_edit)
        layout.addWidget(self.gateway_edit)
        layout.addWidget(self.dns_edit)

        layout.addStretch()
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def show_keyboard(self, target):
        kb = KeyboardDialog(self, target)
        kb.exec_()

    def apply_static_ip(self):
        ip = self.ip_edit.text().strip()
        gateway = self.gateway_edit.text().strip()
        dns = self.dns_edit.text().strip() or "8.8.8.8"

        if not ip or not gateway:
            CustomMessageBox(
                "Missing Fields",
                "IP address and Gateway are required.",
                "warning",
                self
            ).exec_()
            return

        try:
            conn_name = "Wired connection 1"

            cmds = [
                # IMPORTANT: set addresses BEFORE manual
                ["sudo", "nmcli", "con", "mod", conn_name,
                "ipv4.addresses", f"{ip}/24"],
                ["sudo", "nmcli", "con", "mod", conn_name,
                "ipv4.gateway", gateway],
                ["sudo", "nmcli", "con", "mod", conn_name,
                "ipv4.dns", dns],
                ["sudo", "nmcli", "con", "mod", conn_name,
                "ipv4.method", "manual"],

                # Restart connection
                ["sudo", "nmcli", "con", "down", conn_name],
                ["sudo", "nmcli", "con", "up", conn_name],
            ]

            for cmd in cmds:
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True
                )
                if result.returncode != 0:
                    raise Exception(result.stderr.strip())

            CustomMessageBox(
                "Success",
                f"Static IP Applied Successfully\n\n"
                f"IP: {ip}\nGateway: {gateway}\nDNS: {dns}",
                "info",
                self
            ).exec_()

            self.accept()

        except Exception as e:
            CustomMessageBox(
                "Error",
                f"Failed to apply static IP.\n\n{str(e)}",
                "error",
                self
            ).exec_()
            print(f"IP setting error {e}")
