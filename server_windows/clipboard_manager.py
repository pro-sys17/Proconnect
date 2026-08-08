import time
import threading
from typing import Callable, Optional

try:
    import win32clipboard
    HAS_WIN32 = True
except ImportError:
    HAS_WIN32 = False
    import tkinter as tk

class ClipboardManager:
    """
    Monitors Windows OS clipboard for copy events (CTRL+C) and provides programmatic getter/setter APIs.
    """
    def __init__(self, on_clipboard_changed: Optional[Callable[[str], None]] = None):
        self.on_clipboard_changed = on_clipboard_changed
        self.last_copied_text = ""
        self._running = False
        self._thread = None

    def get_text(self) -> str:
        text = ""
        if HAS_WIN32:
            try:
                win32clipboard.OpenClipboard()
                if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_UNICODETEXT):
                    text = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
                win32clipboard.CloseClipboard()
            except Exception as e:
                try:
                    win32clipboard.CloseClipboard()
                except Exception:
                    pass
        else:
            try:
                root = tk.Tk()
                root.withdraw()
                text = root.clipboard_get()
                root.destroy()
            except Exception:
                pass
        return text or ""

    def set_text(self, text: str):
        if text == self.last_copied_text:
            return
        self.last_copied_text = text
        if HAS_WIN32:
            try:
                win32clipboard.OpenClipboard()
                win32clipboard.EmptyClipboard()
                win32clipboard.SetClipboardText(text, win32clipboard.CF_UNICODETEXT)
                win32clipboard.CloseClipboard()
                print(f"[ClipboardManager] Set Windows clipboard: '{text[:30]}...'")
            except Exception as e:
                print(f"[ClipboardManager] Failed to set win32 clipboard: {e}")
                try:
                    win32clipboard.CloseClipboard()
                except Exception:
                    pass
        else:
            try:
                root = tk.Tk()
                root.withdraw()
                root.clipboard_clear()
                root.clipboard_append(text)
                root.update()
                root.destroy()
            except Exception as e:
                print(f"[ClipboardManager] Failed to set tk clipboard: {e}")

    def start_monitoring(self):
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()

    def stop_monitoring(self):
        self._running = False

    def _monitor_loop(self):
        print("[ClipboardManager] Starting Windows clipboard monitor loop...")
        while self._running:
            try:
                current_text = self.get_text()
                if current_text and current_text != self.last_copied_text:
                    self.last_copied_text = current_text
                    print(f"[ClipboardManager] New local copy detected: '{current_text[:30]}...'")
                    if self.on_clipboard_changed:
                        self.on_clipboard_changed(current_text)
            except Exception as e:
                pass
            time.sleep(1.0)
