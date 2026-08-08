# ⚡ ProConnect - Cross-Device Integration System

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Platform: Windows](https://img.shields.io/badge/Platform-Windows%2011-0078D4.svg)](https://microsoft.com/windows)
[![Platform: Android](https://img.shields.io/badge/Platform-Android%2014+-3DDC84.svg)](https://android.com)
[![Security: E2EE X25519](https://img.shields.io/badge/Security-E2EE%20Curve25519-green.svg)]()
[![Transport: gRPC/HTTP2](https://img.shields.io/badge/Transport-gRPC%20v1.59-red.svg)]()

**ProConnect** is an enterprise-grade, zero-configuration local cross-device integration system modeled on the design patterns of Microsoft Phone Link. It operates entirely over local Wi-Fi with **zero cloud dependence**, providing end-to-end encrypted notification mirroring, clipboard synchronization, SMS text messaging, file transfer, and remote device controls.

---

## 🏛️ System Architecture

```
                   +-----------------------------------------------+
                   |              mDNS Local Discovery             |
                   |       (Service: _phonelink._tcp.local)        |
                   +-----------------------+-----------------------+
                                           |
                                  Resolves IP & Port
                                           v
+-----------------------------------+            +-----------------------------------+
|      Android Client (Flutter)     |            |     Windows Desktop Server (Python)|
|                                   |            |                                   |
|  +-----------------------------+  |            |  +-----------------------------+  |
|  | Cryptography (X25519/AES-GCM)|  |            |  | Cryptography (X25519/AES-GCM)|  |
|  | Android Keystore Storage    |  |            |  | Windows Credential Manager     |  |
|  +--------------+--------------+  |            |  +--------------+--------------+  |
|                 |                 |            |                 |                 |
|  +--------------v--------------+  |  gRPC/HTTP2|  +--------------v--------------+  |
|  | Kotlin Foreground Service   |  |<========-->|  | Python gRPC Async Server   |  |
|  | (Continuous, START_STICKY)  |  | Encrypted  |  | (Port 50051)               |  |
|  +--------------+--------------+  |   Stream   |  +--------------+--------------+  |
|                 |                 |            |                 |                 |
|  +--------------v--------------+  |            |  +--------------v--------------+  |
|  | UI: Bento Cards / Fluent UX |  |            |  | UI: Windows 11 Fluent 2    |  |
|  | Dashboard, Clipboard, Hub   |  |            |  | Dashboard, QR Code & PIN   |  |
|  +-----------------------------+  |            |  +-----------------------------+  |
+-----------------------------------+            +-----------------------------------+
```

---

## 🚀 Key Features

* ⚡ **mDNS Zero-Config Discovery**: Automatic peer discovery on UDP 5353 (`_phonelink._tcp.local`).
* 🔒 **End-to-End Encryption (E2EE)**: Curve25519 (X25519) ECDH + AES-256-GCM AEAD encryption backed by hardware-isolated **Android Keystore** and **Windows Credential Manager (DPAPI)**.
* 📷 **Out-of-Band (SiB) QR & PIN Pairing**: Camera viewfinder QR scanner verifying SHA-256 public key hashes + 5-digit PIN comparison.
* ⚙️ **Android Kotlin Foreground Service**: `ConnectionForegroundService` marked with `START_STICKY` for process resurrection under memory pressure.
* 📋 **Universal Clipboard Sync**: Bi-directional copy/paste with Biometric Fingerprint authentication option.
* 🔔 **Notification Hub Mirroring**: Mirrored app notifications (WhatsApp, Gmail, SMS) on desktop.
* 💬 **SMS Text Messaging Hub**: Read SMS threads and send text replies directly from PC.
* 🔊 **Find My Phone Super Alarm**: Trigger 100% volume phone ringer even on silent mode.
* 📷 **Remote Camera Preview & Shutter**: Take photos remotely or preview camera frames on PC.
* ⚡ **Smart Battery Guard**: Full charge (100%) and low battery (15%) alerts.

---

## 📂 Repository Structure

```
d:\proconnect\
├── proto/
│   └── phone_link.proto           # Protobuf gRPC definitions
├── server_windows/
│   ├── requirements.txt           # Python dependencies
│   ├── crypto_manager.py          # X25519, HKDF, AES-256-GCM, Windows Credential Manager
│   ├── mdns_advertiser.py         # Zeroconf mDNS advertisement
│   ├── grpc_server.py             # Async gRPC server implementation
│   ├── clipboard_manager.py       # Win32 clipboard listener
│   ├── server_ui.py               # Windows 11 Glass (PyQt6) GUI
│   ├── build_exe.py               # PyInstaller executable packager
│   └── main.py                    # Windows server entry point
├── client_android/
│   ├── pubspec.yaml               # Flutter dependencies
│   ├── android/app/src/main/kotlin/com/proconnect/app/
│   │   └── ConnectionForegroundService.kt # Kotlin Foreground Service
│   └── lib/                       # Flutter companion app source code
├── website/
│   ├── index.html                 # Landing Web Application
│   ├── styles.css                 # Dark Glassmorphism CSS Design System
│   └── app.js                     # Interactive handlers
└── README.md
```

---

## 🏃 Quick Start Guide

### 1. Windows Desktop Server

```bash
cd server_windows
pip install -r requirements.txt
python codegen.py
python main.py
```

To build a standalone executable (`ProConnect-Server.exe`):
```bash
python build_exe.py
```

### 2. Android Companion Client

```bash
cd client_android
flutter pub get
flutter build apk --release
```

---

## 📦 Pushing to GitHub

To push this codebase to your GitHub repository:

```bash
git init
git add .
git commit -m "Initial release of ProConnect Cross-Device Integration System"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/ProConnect.git
git push -u origin main
```
