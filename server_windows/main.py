import sys
import os
import signal
from PyQt6.QtCore import QLockFile, QDir
from PyQt6.QtWidgets import QApplication, QMessageBox

from crypto_manager import CryptoManager
from mdns_advertiser import MDNSAdvertiser
from grpc_server import GRPCServerManager
from clipboard_manager import ClipboardManager
from server_ui import MainWindow

def main():
    print("==================================================")
    print("      ProConnect - Windows Desktop Server         ")
    print("==================================================")

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # Single-Instance Lock Check
    lock_file_path = os.path.join(QDir.tempPath(), "proconnect_server.lock")
    lock_file = QLockFile(lock_file_path)
    if not lock_file.tryLock(100):
        print("[Main] ProConnect Server is already running in background/tray.")
        msg = QMessageBox()
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setWindowTitle("ProConnect Active")
        msg.setText("ProConnect Desktop Server is already running in your System Tray!")
        msg.setInformativeText("Check the system tray icons next to your Windows clock.")
        msg.exec()
        sys.exit(0)

    # 1. Initialize Cryptographic Identity Vault
    crypto_mgr = CryptoManager()
    print(f"[Main] Server Public Key Fingerprint: {crypto_mgr.get_public_key_sha256()}")

    # 2. Start mDNS Advertisement
    mdns = MDNSAdvertiser(port=50051)
    
    # 3. Initialize Window
    window = None

    def ui_event_callback(event_type, payload):
        if window and hasattr(window, 'bridge'):
            window.bridge.event_signal.emit(event_type, payload)

    # 4. Start gRPC Async Server with Fallback Binding
    try:
        grpc_mgr = GRPCServerManager(crypto_mgr, port=50051, ui_callback=ui_event_callback)
        grpc_mgr.start()
        mdns.port = grpc_mgr.port
        mdns.start()
    except Exception as e:
        print(f"[Main] Error starting server: {e}")
        QMessageBox.critical(None, "Startup Error", f"Could not start ProConnect server:\n{e}")
        lock_file.unlock()
        sys.exit(1)

    # 5. Start Clipboard Watcher
    def on_local_clipboard_changed(text):
        if grpc_mgr.servicer and grpc_mgr.servicer.is_client_connected:
            print(f"[Main] Broadcasting local copy to Android: '{text[:30]}...'")

    clipboard_mgr = ClipboardManager(on_clipboard_changed=on_local_clipboard_changed)
    clipboard_mgr.start_monitoring()

    # 6. Instantiate Main GUI Window
    window = MainWindow(crypto_mgr, mdns, grpc_mgr)
    window.show()

    # Handle graceful exit
    def cleanup():
        print("[Main] Shutting down ProConnect services...")
        clipboard_mgr.stop_monitoring()
        grpc_mgr.stop()
        mdns.stop()
        lock_file.unlock()
        print("[Main] Cleanup complete.")

    app.aboutToQuit.connect(cleanup)
    signal.signal(signal.SIGINT, lambda sig, frame: app.quit())

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
