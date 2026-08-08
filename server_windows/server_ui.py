import sys
import io
import ctypes
import qrcode
from PIL import Image
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QObject
from PyQt6.QtGui import QColor, QFont, QIcon, QPixmap, QImage
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QStackedWidget, QListWidget, QListWidgetItem,
    QLineEdit, QTextEdit, QFrame, QScrollArea, QSystemTrayIcon, QMenu,
    QProgressBar, QGraphicsDropShadowEffect
)

GLASS_STYLESHEET = """
QMainWindow {
    background-color: rgba(18, 20, 28, 0.85);
    color: #ffffff;
}
QWidget#CentralWidget {
    background-color: transparent;
}
QWidget#Sidebar {
    background-color: rgba(20, 23, 34, 0.65);
    border-right: 1px solid rgba(255, 255, 255, 0.08);
}
QPushButton.NavButton {
    background-color: transparent;
    color: #a0a5b5;
    border: 1px solid transparent;
    border-radius: 10px;
    padding: 12px 16px;
    font-size: 14px;
    font-weight: 500;
    text-align: left;
}
QPushButton.NavButton:hover {
    background-color: rgba(255, 255, 255, 0.06);
    color: #ffffff;
    border: 1px solid rgba(76, 194, 255, 0.2);
}
QPushButton.NavButton:checked {
    background: linear-gradient(135deg, #0078d4 0%, #005a9e 100%);
    color: #ffffff;
    font-weight: bold;
    border: 1px solid #4cc2ff;
}
QFrame.GlassCard {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(35, 40, 58, 0.65), stop:1 rgba(22, 26, 38, 0.45));
    border: 1px solid rgba(76, 194, 255, 0.25);
    border-radius: 16px;
}
QLabel.CardTitle {
    font-size: 16px;
    font-weight: bold;
    color: #4cc2ff;
}
QLabel.ValueText {
    font-size: 24px;
    font-weight: bold;
    color: #ffffff;
}
QLabel.SubText {
    font-size: 12px;
    color: #8a90a2;
}
QPushButton.PrimaryButton {
    background: linear-gradient(135deg, #0078d4 0%, #005a9e 100%);
    color: #ffffff;
    border: 1px solid #4cc2ff;
    border-radius: 8px;
    padding: 10px 20px;
    font-size: 14px;
    font-weight: bold;
}
QPushButton.PrimaryButton:hover {
    background: linear-gradient(135deg, #1084d7 0%, #0078d4 100%);
}
QPushButton.DangerButton {
    background: linear-gradient(135deg, #d13438 0%, #a4262c 100%);
    color: #ffffff;
    border: 1px solid #ff8c8c;
    border-radius: 8px;
    padding: 10px 20px;
    font-size: 14px;
    font-weight: bold;
}
QPushButton.DangerButton:hover {
    background: linear-gradient(135deg, #e81123 0%, #d13438 100%);
}
QListWidget {
    background-color: transparent;
    border: none;
}
QListWidget::item {
    background-color: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 12px;
    margin-bottom: 8px;
    color: #ffffff;
}
QLineEdit, QTextEdit {
    background-color: rgba(20, 23, 34, 0.8);
    border: 1px solid rgba(76, 194, 255, 0.3);
    border-radius: 8px;
    color: #ffffff;
    padding: 10px;
}
"""

def enable_acrylic_blur(hwnd):
    """Enables true Windows 11 DWM Acrylic / BlurBehind translucency."""
    try:
        class ACCENT_POLICY(ctypes.Structure):
            _fields_ = [
                ("AccentState", ctypes.c_uint),
                ("AccentFlags", ctypes.c_uint),
                ("GradientColor", ctypes.c_uint),
                ("AnimationId", ctypes.c_uint)
            ]
        class WINDOWCOMPOSITIONATTRIBDATA(ctypes.Structure):
            _fields_ = [
                ("Attribute", ctypes.c_int),
                ("Data", ctypes.c_void_p),
                ("SizeOfData", ctypes.c_size_t)
            ]
        accent = ACCENT_POLICY()
        accent.AccentState = 3  # ACCENT_ENABLE_BLURBEHIND / ACRYLIC
        accent.GradientColor = 0xcc12141c  # ARGB translucency
        
        data = WINDOWCOMPOSITIONATTRIBDATA()
        data.Attribute = 19  # WCA_ACCENT_POLICY
        data.Data = ctypes.addressof(accent)
        data.SizeOfData = ctypes.sizeof(accent)
        
        ctypes.windll.user32.SetWindowCompositionAttribute(hwnd, ctypes.byref(data))
    except Exception as e:
        print(f"[GlassUI] Acrylic blur notice: {e}")

class UIBridge(QObject):
    event_signal = pyqtSignal(str, object)

class MainWindow(QMainWindow):
    """
    Enhanced Windows 11 Glassmorphism (Frosted Glass Acrylic & Bento Cards) Desktop Dashboard GUI.
    """
    def __init__(self, crypto_manager, mdns_advertiser, grpc_manager):
        super().__init__()
        self.crypto_manager = crypto_manager
        self.mdns_advertiser = mdns_advertiser
        self.grpc_manager = grpc_manager
        
        self.bridge = UIBridge()
        self.bridge.event_signal.connect(self.handle_event)
        
        self.setWindowTitle("ProConnect - Windows Desktop Server (Fluent 2 Glass)")
        self.resize(1120, 740)
        self.setStyleSheet(GLASS_STYLESHEET)
        
        self.init_ui()
        self.setup_system_tray()

    def showEvent(self, event):
        super().showEvent(event)
        # Apply native Windows 11 acrylic blur effect to hwnd
        enable_acrylic_blur(int(self.winId()))

    def apply_shadow(self, widget):
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 120, 212, 60))
        shadow.setOffset(0, 4)
        widget.setGraphicsEffect(shadow)

    def init_ui(self):
        main_widget = QWidget()
        main_widget.setObjectName("CentralWidget")
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Left Sidebar Navigation
        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(240)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(16, 24, 16, 24)
        sidebar_layout.setSpacing(8)

        logo_label = QLabel("⚡ ProConnect")
        logo_label.setStyleSheet("font-size: 22px; font-weight: 800; color: #4cc2ff; margin-bottom: 20px;")
        sidebar_layout.addWidget(logo_label)

        self.nav_buttons = []
        nav_items = [
            ("📱 Device Dashboard", 0),
            ("🔔 Notifications", 1),
            ("📋 Clipboard Sync", 2),
            ("💬 SMS Messaging", 3),
            ("🚨 Remote Actions", 4),
            ("📁 File Transfer", 5),
            ("⚙️ Settings", 6),
        ]

        for text, index in nav_items:
            btn = QPushButton(text)
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setProperty("index", index)
            btn.setProperty("class", "NavButton")
            btn.clicked.connect(self.on_nav_clicked)
            sidebar_layout.addWidget(btn)
            self.nav_buttons.append(btn)

        self.nav_buttons[0].setChecked(True)
        sidebar_layout.addStretch()

        status_badge = QLabel("🟢 Server Active (Port 50051)")
        status_badge.setStyleSheet("color: #6ccb5f; font-size: 12px; font-weight: bold; background: rgba(108, 203, 95, 0.15); padding: 6px 12px; border-radius: 12px; border: 1px solid #6ccb5f;")
        sidebar_layout.addWidget(status_badge)

        main_layout.addWidget(sidebar)

        # 2. Main Content Stack
        self.stack = QStackedWidget()
        main_layout.addWidget(self.stack)

        # Build Pages
        self.stack.addWidget(self.create_dashboard_page())
        self.stack.addWidget(self.create_notifications_page())
        self.stack.addWidget(self.create_clipboard_page())
        self.stack.addWidget(self.create_sms_page())
        self.stack.addWidget(self.create_remote_actions_page())
        self.stack.addWidget(self.create_file_transfer_page())
        self.stack.addWidget(self.create_settings_page())

    def create_dashboard_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(20)

        header = QLabel("Device Dashboard")
        header.setStyleSheet("font-size: 28px; font-weight: 800; color: #ffffff;")
        layout.addWidget(header)

        grid_layout = QHBoxLayout()
        grid_layout.setSpacing(18)

        # Bento Card 1: Connection & Status
        card1 = QFrame()
        card1.setProperty("class", "GlassCard")
        card1.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(35, 40, 60, 0.7), stop:1 rgba(20, 24, 36, 0.5));
                border: 1px solid rgba(76, 194, 255, 0.3);
                border-radius: 16px;
            }
        """)
        self.apply_shadow(card1)
        c1_layout = QVBoxLayout(card1)
        c1_layout.setContentsMargins(20, 20, 20, 20)
        
        t1 = QLabel("Connection Metrics")
        t1.setStyleSheet("font-size: 17px; font-weight: bold; color: #4cc2ff;")
        c1_layout.addWidget(t1)

        self.status_label = QLabel("Waiting for phone pairing...")
        self.status_label.setStyleSheet("font-size: 14px; color: #e3a857; font-weight: bold;")
        c1_layout.addWidget(self.status_label)

        self.ip_label = QLabel(f"Local IP: {self.mdns_advertiser.local_ip}")
        self.ip_label.setStyleSheet("font-size: 13px; color: #a0a5b5;")
        c1_layout.addWidget(self.ip_label)

        self.latency_label = QLabel("Latency: -- ms")
        self.latency_label.setStyleSheet("font-size: 13px; color: #a0a5b5;")
        c1_layout.addWidget(self.latency_label)

        self.battery_label = QLabel("Battery: -- %")
        self.battery_label.setStyleSheet("font-size: 13px; color: #a0a5b5;")
        c1_layout.addWidget(self.battery_label)

        c1_layout.addStretch()
        grid_layout.addWidget(card1, 1)

        # Bento Card 2: QR Code & PIN Pairing
        card2 = QFrame()
        card2.setProperty("class", "GlassCard")
        card2.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(35, 40, 60, 0.7), stop:1 rgba(20, 24, 36, 0.5));
                border: 1px solid rgba(76, 194, 255, 0.3);
                border-radius: 16px;
            }
        """)
        self.apply_shadow(card2)
        c2_layout = QVBoxLayout(card2)
        c2_layout.setContentsMargins(20, 20, 20, 20)
        
        t2 = QLabel("Pair New Device")
        t2.setStyleSheet("font-size: 17px; font-weight: bold; color: #4cc2ff;")
        c2_layout.addWidget(t2)

        self.qr_label = QLabel()
        self.qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.render_qr_code()
        c2_layout.addWidget(self.qr_label)

        pin_box = QLabel("5-Digit PIN: 84920")
        pin_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pin_box.setStyleSheet("font-size: 18px; font-weight: bold; color: #4cc2ff; background: rgba(0, 120, 212, 0.2); border: 1px solid #0078d4; border-radius: 8px; padding: 8px;")
        c2_layout.addWidget(pin_box)

        grid_layout.addWidget(card2, 1)

        layout.addLayout(grid_layout)

        # Quick Control Panel
        controls_frame = QFrame()
        controls_frame.setStyleSheet("""
            QFrame {
                background: rgba(25, 29, 42, 0.65);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 16px;
                padding: 16px;
            }
        """)
        self.apply_shadow(controls_frame)
        ctrl_layout = QHBoxLayout(controls_frame)
        
        btn_alarm = QPushButton("🔊 Find My Phone")
        btn_alarm.setStyleSheet("background: linear-gradient(135deg, #d13438 0%, #a4262c 100%); color: white; border: 1px solid #ff8c8c; border-radius: 8px; padding: 12px; font-weight: bold;")
        btn_alarm.clicked.connect(self.trigger_find_phone)
        ctrl_layout.addWidget(btn_alarm)

        btn_cam = QPushButton("📷 Remote Camera Shutter")
        btn_cam.setStyleSheet("background: linear-gradient(135deg, #0078d4 0%, #005a9e 100%); color: white; border: 1px solid #4cc2ff; border-radius: 8px; padding: 12px; font-weight: bold;")
        btn_cam.clicked.connect(self.trigger_camera)
        ctrl_layout.addWidget(btn_cam)

        btn_hotspot = QPushButton("📶 Toggle Hotspot")
        btn_hotspot.setStyleSheet("background: linear-gradient(135deg, #2b88d8 0%, #005a9e 100%); color: white; border: 1px solid #4cc2ff; border-radius: 8px; padding: 12px; font-weight: bold;")
        btn_hotspot.clicked.connect(self.trigger_hotspot)
        ctrl_layout.addWidget(btn_hotspot)

        layout.addWidget(controls_frame)
        layout.addStretch()
        return page

    def render_qr_code(self):
        payload_str = f"proconnect://{self.mdns_advertiser.local_ip}:50051?pubkey={self.crypto_manager.get_public_key_b64()}&hash={self.crypto_manager.get_public_key_sha256()}"
        qr = qrcode.QRCode(version=1, box_size=4, border=2)
        qr.add_data(payload_str)
        qr.make(fit=True)
        img = qr.make_image(fill_color="white", back_color="#121522")
        
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        qimg = QImage.fromData(buffer.getvalue())
        pixmap = QPixmap.fromImage(qimg)
        self.qr_label.setPixmap(pixmap)

    def create_notifications_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 28, 28, 28)
        
        header = QLabel("Notification Hub (Mirrored Phone Alerts)")
        header.setStyleSheet("font-size: 26px; font-weight: 800; color: #ffffff;")
        layout.addWidget(header)

        self.notif_list = QListWidget()
        layout.addWidget(self.notif_list)
        return page

    def create_clipboard_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 28, 28, 28)
        
        header = QLabel("Clipboard Sync Panel")
        header.setStyleSheet("font-size: 26px; font-weight: 800; color: #ffffff;")
        layout.addWidget(header)

        self.clip_input = QLineEdit()
        self.clip_input.setPlaceholderText("Type text here to push to phone clipboard...")
        layout.addWidget(self.clip_input)

        send_btn = QPushButton("Push to Phone Clipboard")
        send_btn.setStyleSheet("background: linear-gradient(135deg, #0078d4 0%, #005a9e 100%); color: white; padding: 12px; border-radius: 8px; font-weight: bold; border: 1px solid #4cc2ff;")
        send_btn.clicked.connect(self.send_clipboard)
        layout.addWidget(send_btn)

        self.clip_list = QListWidget()
        layout.addWidget(self.clip_list)
        return page

    def create_sms_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 28, 28, 28)
        
        header = QLabel("SMS Text Messaging Hub")
        header.setStyleSheet("font-size: 26px; font-weight: 800; color: #ffffff;")
        layout.addWidget(header)

        sms_layout = QHBoxLayout()
        
        self.sms_thread_list = QListWidget()
        self.sms_thread_list.setFixedWidth(260)
        sms_layout.addWidget(self.sms_thread_list)

        chat_area = QVBoxLayout()
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        chat_area.addWidget(self.chat_display)

        input_box = QHBoxLayout()
        self.sms_input = QLineEdit()
        self.sms_input.setPlaceholderText("Type SMS text message...")
        input_box.addWidget(self.sms_input)

        send_sms_btn = QPushButton("Send SMS")
        send_sms_btn.setStyleSheet("background: linear-gradient(135deg, #0078d4 0%, #005a9e 100%); color: white; padding: 10px 20px; border-radius: 8px; font-weight: bold; border: 1px solid #4cc2ff;")
        send_sms_btn.clicked.connect(self.send_sms)
        input_box.addWidget(send_sms_btn)

        chat_area.addLayout(input_box)
        sms_layout.addLayout(chat_area)
        layout.addLayout(sms_layout)
        return page

    def create_remote_actions_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 28, 28, 28)

        header = QLabel("Remote Action Triggers")
        header.setStyleSheet("font-size: 26px; font-weight: 800; color: #ffffff;")
        layout.addWidget(header)

        lbl = QLabel("Execute remote commands directly on your Android phone:")
        lbl.setStyleSheet("color: #a0a5b5;")
        layout.addWidget(lbl)

        b1 = QPushButton("🔊 Trigger 'Find My Phone' Max Ringer Alarm")
        b1.setStyleSheet("background: linear-gradient(135deg, #d13438 0%, #a4262c 100%); color: white; padding: 14px; border-radius: 10px; font-size: 15px; font-weight: bold; border: 1px solid #ff8c8c;")
        b1.clicked.connect(self.trigger_find_phone)
        layout.addWidget(b1)

        b2 = QPushButton("📷 Remote Camera Snap Shutter")
        b2.setStyleSheet("background: linear-gradient(135deg, #0078d4 0%, #005a9e 100%); color: white; padding: 14px; border-radius: 10px; font-size: 15px; font-weight: bold; border: 1px solid #4cc2ff;")
        b2.clicked.connect(self.trigger_camera)
        layout.addWidget(b2)

        b3 = QPushButton("📶 Toggle Mobile Hotspot")
        b3.setStyleSheet("background: linear-gradient(135deg, #2b88d8 0%, #005a9e 100%); color: white; padding: 14px; border-radius: 10px; font-size: 15px; font-weight: bold; border: 1px solid #4cc2ff;")
        b3.clicked.connect(self.trigger_hotspot)
        layout.addWidget(b3)

        layout.addStretch()
        return page

    def create_file_transfer_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 28, 28, 28)

        header = QLabel("File Transfer Drop Zone")
        header.setStyleSheet("font-size: 26px; font-weight: 800; color: #ffffff;")
        layout.addWidget(header)

        drop_card = QFrame()
        drop_card.setStyleSheet("""
            QFrame {
                background: rgba(0, 120, 212, 0.12);
                border: 2px dashed #0078d4;
                border-radius: 20px;
            }
        """)
        self.apply_shadow(drop_card)
        dc_layout = QVBoxLayout(drop_card)
        dc_layout.setContentsMargins(40, 60, 40, 60)

        icon_lbl = QLabel("📁")
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet("font-size: 48px;")
        dc_layout.addWidget(icon_lbl)

        txt_lbl = QLabel("Drag & Drop Files Here to Send to Android Phone")
        txt_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        txt_lbl.setStyleSheet("font-size: 16px; font-weight: bold; color: #4cc2ff;")
        dc_layout.addWidget(txt_lbl)

        layout.addWidget(drop_card)

        self.file_progress = QProgressBar()
        self.file_progress.setValue(0)
        layout.addWidget(self.file_progress)

        layout.addStretch()
        return page

    def create_settings_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(28, 28, 28, 28)

        header = QLabel("Settings & Security")
        header.setStyleSheet("font-size: 26px; font-weight: 800; color: #ffffff;")
        layout.addWidget(header)

        k_lbl = QLabel(f"Public Key SHA-256:\n{self.crypto_manager.get_public_key_sha256()}")
        k_lbl.setStyleSheet("background: rgba(20, 23, 34, 0.8); border: 1px solid rgba(108, 203, 95, 0.4); border-radius: 8px; padding: 14px; font-family: monospace; color: #6ccb5f;")
        layout.addWidget(k_lbl)

        layout.addStretch()
        return page

    def on_nav_clicked(self):
        sender = self.sender()
        index = sender.property("index")
        for btn in self.nav_buttons:
            btn.setChecked(btn == sender)
        self.stack.setCurrentIndex(index)

    def handle_event(self, event_type, data):
        if event_type == "CLIPBOARD_RECEIVED":
            item = QListWidgetItem(f"📋 {data}")
            self.clip_list.insertItem(0, item)
        elif event_type == "NOTIFICATION_RECEIVED":
            item = QListWidgetItem(f"[{data['app_name']}] {data['title']}: {data['body']}")
            self.notif_list.insertItem(0, item)
        elif event_type == "DEVICE_STATUS":
            self.status_label.setText("🟢 Phone Connected")
            self.status_label.setStyleSheet("color: #6ccb5f; font-weight: bold;")
            self.latency_label.setText(f"Latency: {data['latency']} ms")
            self.battery_label.setText(f"Battery: {data['battery']}% {'⚡' if data['charging'] else ''}")
        elif event_type == "BATTERY_ALERT":
            item = QListWidgetItem(f"⚡ {data}")
            self.notif_list.insertItem(0, item)
        elif event_type == "SMS_RECEIVED":
            self.chat_display.append(f"<b>{data['contact'] or data['number']}:</b> {data['body']}")

    def send_clipboard(self):
        text = self.clip_input.text()
        if text and self.grpc_manager.servicer:
            self.grpc_manager.servicer.outgoing_queue.put(text)
            self.clip_input.clear()

    def send_sms(self):
        text = self.sms_input.text()
        if text:
            self.chat_display.append(f"<b>Me:</b> {text}")
            self.sms_input.clear()

    def trigger_find_phone(self):
        print("[UI] Triggering Find My Phone...")

    def trigger_camera(self):
        print("[UI] Triggering Remote Camera Shutter...")

    def trigger_hotspot(self):
        print("[UI] Triggering Remote Hotspot...")

    def setup_system_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(self.windowIcon())
        tray_menu = QMenu()
        show_action = tray_menu.addAction("Show Dashboard")
        show_action.triggered.connect(self.show)
        exit_action = tray_menu.addAction("Exit ProConnect")
        exit_action.triggered.connect(QApplication.instance().quit)
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()
