import socket
from zeroconf import Zeroconf, ServiceInfo

SERVICE_TYPE = "_phonelink._tcp.local."
SERVICE_NAME = "PC Link Host._phonelink._tcp.local."

class MDNSAdvertiser:
    """
    Advertises ProConnect Windows Server instance using mDNS / DNS-SD over UDP port 5353 via Zeroconf.
    """
    def __init__(self, port: int = 50051):
        self.port = port
        self.zeroconf = None
        self.info = None
        self.local_ip = self._get_local_ip()

    def _get_local_ip(self) -> str:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            # Connect to non-existent IP to force kernel to pick default route socket IP
            s.connect(("10.255.255.255", 1))
            ip = s.getsockname()[0]
        except Exception:
            ip = "127.0.0.1"
        finally:
            s.close()
        return ip

    def start(self):
        try:
            self.zeroconf = Zeroconf()
            ip_bytes = socket.inet_aton(self.local_ip)
            
            properties = {
                b"version": b"1.0.0",
                b"hostname": socket.gethostname().encode('utf-8'),
                b"status": b"ready"
            }
            
            self.info = ServiceInfo(
                type_=SERVICE_TYPE,
                name=SERVICE_NAME,
                addresses=[ip_bytes],
                port=self.port,
                properties=properties,
                server=f"{socket.gethostname()}.local."
            )
            
            self.zeroconf.register_service(self.info)
            print(f"[MDNSAdvertiser] Service '{SERVICE_NAME}' registered at {self.local_ip}:{self.port}")
        except Exception as e:
            print(f"[MDNSAdvertiser] Error starting mDNS advertisement: {e}")

    def stop(self):
        if self.zeroconf and self.info:
            try:
                self.zeroconf.unregister_service(self.info)
                self.zeroconf.close()
                print("[MDNSAdvertiser] Service unregistered successfully.")
            except Exception as e:
                print(f"[MDNSAdvertiser] Error during unregister: {e}")
            finally:
                self.zeroconf = None
                self.info = None
