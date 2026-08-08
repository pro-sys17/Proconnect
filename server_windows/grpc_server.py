import time
import queue
import threading
from concurrent import futures
import grpc

try:
    import phone_link_pb2
    import phone_link_pb2_grpc
except ImportError:
    from codegen import generate_proto_stubs
    generate_proto_stubs()
    import phone_link_pb2
    import phone_link_pb2_grpc

class PhoneLinkServicer(phone_link_pb2_grpc.PhoneLinkServiceServicer):
    """
    gRPC Server implementation handling real-time bidirectional session streams, clipboard sync,
    file transfer chunks, SMS threads, and remote device actions (Find My Phone, Hotspot, Camera).
    """
    def __init__(self, crypto_manager, ui_callback=None):
        self.crypto_manager = crypto_manager
        self.ui_callback = ui_callback
        self.outgoing_queue = queue.Queue()
        self.is_client_connected = False
        self.connected_client_id = None
        self.sms_threads_cache = []

    def SyncClipboard(self, request, context):
        text = request.content
        print(f"[gRPC Server] Received explicit clipboard payload: '{text[:30]}...'")
        if self.ui_callback:
            self.ui_callback("CLIPBOARD_RECEIVED", text)
        return phone_link_pb2.EmptyResponse(success=True, message="Clipboard synced")

    def EstablishSession(self, request_iterator, context):
        print("[gRPC Server] Client initiating full-duplex session stream...")
        self.is_client_connected = True

        def send_responses():
            while self.is_client_connected and context.is_active():
                try:
                    payload = self.outgoing_queue.get(timeout=0.5)
                    yield payload
                except queue.Empty:
                    pass
                except Exception as e:
                    print(f"[gRPC Server] Stream outgoing loop error: {e}")
                    break

        response_generator = send_responses()

        try:
            for client_payload in request_iterator:
                if not context.is_active():
                    break
                
                self.connected_client_id = client_payload.client_id
                field = client_payload.WhichOneof("payload")

                if field == "encrypted_data":
                    enc = client_payload.encrypted_data
                    if enc.ephemeral_public_key:
                        self.crypto_manager.derive_session_key(enc.ephemeral_public_key)
                        if self.ui_callback:
                            self.ui_callback("SECURITY_STATUS", "Encrypted E2EE Session Established")
                    
                    if enc.ciphertext and self.crypto_manager.session_key:
                        try:
                            decrypted_bytes = self.crypto_manager.decrypt(enc.ciphertext, enc.iv, enc.auth_tag)
                            print("[gRPC Server] Decrypted payload successfully.")
                        except Exception as e:
                            print(f"[gRPC Server] Decryption error: {e}")

                elif field == "pairing":
                    p = client_payload.pairing
                    print(f"[gRPC Server] Received pairing request from device: {p.device_name} ({p.device_id})")
                    if self.ui_callback:
                        self.ui_callback("PAIRING_REQUEST", {
                            "device_id": p.device_id,
                            "device_name": p.device_name,
                            "public_key": p.public_key,
                            "sha256": p.pubkey_sha256,
                            "pin": p.pin_code
                        })

                elif field == "clipboard":
                    cb = client_payload.clipboard
                    print(f"[gRPC Server] Received clipboard stream update: '{cb.content[:30]}...'")
                    if self.ui_callback:
                        self.ui_callback("CLIPBOARD_RECEIVED", cb.content)

                elif field == "notification":
                    notif = client_payload.notification
                    print(f"[gRPC Server] Mirrored Notification: [{notif.app_name}] {notif.title} - {notif.body}")
                    if self.ui_callback:
                        self.ui_callback("NOTIFICATION_RECEIVED", {
                            "app_name": notif.app_name,
                            "title": notif.title,
                            "body": notif.body,
                            "timestamp": notif.timestamp
                        })

                elif field == "device_status":
                    ds = client_payload.device_status
                    if self.ui_callback:
                        self.ui_callback("DEVICE_STATUS", {
                            "battery": ds.battery_level,
                            "charging": ds.is_charging,
                            "latency": ds.network_latency_ms,
                            "ip": ds.local_ip,
                            "hotspot": ds.hotspot_active
                        })
                    
                    if ds.battery_level == 100 and ds.is_charging:
                        if self.ui_callback:
                            self.ui_callback("BATTERY_ALERT", "Phone battery fully charged (100%)!")
                    elif ds.battery_level <= 15 and not ds.is_charging:
                        if self.ui_callback:
                            self.ui_callback("BATTERY_ALERT", f"Low battery warning ({ds.battery_level}%)! Please charge phone.")

                elif field == "sms":
                    sms = client_payload.sms
                    if self.ui_callback:
                        self.ui_callback("SMS_RECEIVED", {
                            "id": sms.message_id,
                            "number": sms.phone_number,
                            "contact": sms.contact_name,
                            "body": sms.body,
                            "timestamp": sms.timestamp
                        })

                for res in response_generator:
                    yield res

        except Exception as e:
            print(f"[gRPC Server] Session stream terminated: {e}")
        finally:
            self.is_client_connected = False
            if self.ui_callback:
                self.ui_callback("CLIENT_DISCONNECTED", self.connected_client_id)

    def TransferFile(self, request_iterator, context):
        received_bytes = 0
        total_bytes = 0
        file_name = "received_file"
        try:
            for chunk in request_iterator:
                received_bytes += len(chunk.data)
                total_bytes = chunk.total_bytes
                file_name = chunk.file_name
                if self.ui_callback:
                    progress = int((received_bytes / total_bytes) * 100) if total_bytes > 0 else 0
                    self.ui_callback("FILE_TRANSFER_PROGRESS", {"file": file_name, "progress": progress})
            
            print(f"[gRPC Server] File transfer complete: {file_name} ({received_bytes} bytes)")
            if self.ui_callback:
                self.ui_callback("FILE_TRANSFER_COMPLETE", file_name)
            return phone_link_pb2.TransferStatus(success=True, file_id=file_name, bytes_received=received_bytes, status_message="Transfer Complete")
        except Exception as e:
            print(f"[gRPC Server] File transfer failed: {e}")
            return phone_link_pb2.TransferStatus(success=False, file_id=file_name, bytes_received=received_bytes, status_message=str(e))

    def GetSMSThreads(self, request, context):
        threads = []
        for t in self.sms_threads_cache:
            threads.append(phone_link_pb2.SMSThread(
                thread_id=t.get("id", ""),
                phone_number=t.get("number", ""),
                contact_name=t.get("contact", ""),
                last_message_body=t.get("last_body", ""),
                last_timestamp=t.get("timestamp", 0)
            ))
        return phone_link_pb2.SMSThreadList(threads=threads)

    def SendSMS(self, request, context):
        print(f"[gRPC Server] Sending outgoing SMS to {request.phone_number}: {request.body}")
        payload = phone_link_pb2.ServerPayload(
            server_id="windows_pc",
            timestamp=int(time.time()),
            remote_action=phone_link_pb2.RemoteActionRequest(
                action=phone_link_pb2.CAMERA_SHUTTER,
                parameters_json=f'{{"type":"SMS", "to":"{request.phone_number}", "body":"{request.body}"}}'
            )
        )
        self.outgoing_queue.put(payload)
        return phone_link_pb2.TransferStatus(success=True, file_id="sms", bytes_received=len(request.body), status_message="SMS Dispatched")

    def TriggerRemoteAction(self, request, context):
        print(f"[gRPC Server] Triggering remote action: {request.action}")
        payload = phone_link_pb2.ServerPayload(
            server_id="windows_pc",
            timestamp=int(time.time()),
            remote_action=request
        )
        self.outgoing_queue.put(payload)
        return phone_link_pb2.RemoteActionResponse(success=True, action=request.action, result_message="Command queued")


class GRPCServerManager:
    """
    Manages gRPC Server thread pool lifecycle with fallback port binding.
    """
    def __init__(self, crypto_manager, port: int = 50051, ui_callback=None):
        self.crypto_manager = crypto_manager
        self.port = port
        self.ui_callback = ui_callback
        self.server = None
        self.servicer = None

    def start(self):
        self.server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
        self.servicer = PhoneLinkServicer(self.crypto_manager, self.ui_callback)
        phone_link_pb2_grpc.add_PhoneLinkServiceServicer_to_server(self.servicer, self.server)
        
        # Try primary port 50051, fallback to alternative ports if already in use
        ports_to_try = [self.port, 50052, 50053, 50054]
        bound_port = None
        for p in ports_to_try:
            try:
                listen_addr = f"[::]:{p}"
                res = self.server.add_insecure_port(listen_addr)
                if res != 0:
                    bound_port = p
                    break
            except Exception as e:
                print(f"[GRPCServerManager] Port {p} unavailable: {e}")

        if not bound_port:
            raise RuntimeError(f"Could not bind gRPC server to any port in {ports_to_try}. ProConnect may already be running in the background.")
        
        self.port = bound_port
        self.server.start()
        print(f"[GRPCServerManager] gRPC server running successfully on port {self.port}")

    def stop(self):
        if self.server:
            self.server.stop(grace=1)
            print("[GRPCServerManager] gRPC server stopped.")
            self.server = None
