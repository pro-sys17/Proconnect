import os
import base64
import hashlib
import keyring
from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SERVICE_NAME = "ProConnect_Windows"
KEY_ACCOUNT = "private_key_x25519"

class CryptoManager:
    """
    Manages persistent X25519 Elliptic Curve keypairs stored in Windows Credential Manager (DPAPI),
    ECDH key exchange, HKDF key derivation, and AES-256-GCM AEAD payload encryption.
    """
    def __init__(self):
        self.private_key = self._load_or_generate_private_key()
        self.public_key = self.private_key.public_key()
        self.session_key = None

    def _load_or_generate_private_key(self) -> x25519.X25519PrivateKey:
        stored_b64 = keyring.get_password(SERVICE_NAME, KEY_ACCOUNT)
        if stored_b64:
            try:
                raw_bytes = base64.b64decode(stored_b64)
                return x25519.X25519PrivateKey.from_private_bytes(raw_bytes)
            except Exception as e:
                print(f"[CryptoManager] Failed to load stored private key: {e}. Generating new key.")
        
        # Generate new X25519 private key
        key = x25519.X25519PrivateKey.generate()
        raw_bytes = key.private_bytes_raw()
        b64_str = base64.b64encode(raw_bytes).decode('utf-8')
        try:
            keyring.set_password(SERVICE_NAME, KEY_ACCOUNT, b64_str)
            print("[CryptoManager] New X25519 keypair saved to Windows Credential Manager.")
        except Exception as e:
            print(f"[CryptoManager] Warning: Could not persist key to Credential Manager: {e}")
        return key

    def get_public_key_bytes(self) -> bytes:
        return self.public_key.public_bytes_raw()

    def get_public_key_b64(self) -> str:
        return base64.b64encode(self.get_public_key_bytes()).decode('utf-8')

    def get_public_key_sha256(self) -> str:
        return hashlib.sha256(self.get_public_key_bytes()).hexdigest()

    def derive_session_key(self, peer_public_key_bytes: bytes) -> bytes:
        """
        Executes X25519 ECDH key exchange with peer public key and derives a 256-bit AES key using HKDF-SHA256.
        """
        peer_public_key = x25519.X25519PublicKey.from_public_bytes(peer_public_key_bytes)
        shared_secret = self.private_key.exchange(peer_public_key)
        
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b"ProConnect_Local_Salt_2026",
            info=b"ProConnect_E2EE_Session_v1",
        )
        self.session_key = hkdf.derive(shared_secret)
        print("[CryptoManager] ECDH session key derived successfully.")
        return self.session_key

    def encrypt(self, plaintext: bytes) -> dict:
        """
        Encrypts plaintext using AES-256-GCM.
        Returns dict containing ciphertext, 12-byte IV, and 16-byte auth tag.
        """
        if not self.session_key:
            raise ValueError("Session key not established. Run derive_session_key first.")
        
        iv = os.urandom(12)
        aesgcm = AESGCM(self.session_key)
        ciphertext_and_tag = aesgcm.encrypt(iv, plaintext, associated_data=None)
        
        # AESGCM appends 16-byte tag to the end of ciphertext
        ciphertext = ciphertext_and_tag[:-16]
        auth_tag = ciphertext_and_tag[-16:]
        
        return {
            "ciphertext": ciphertext,
            "iv": iv,
            "auth_tag": auth_tag
        }

    def decrypt(self, ciphertext: bytes, iv: bytes, auth_tag: bytes) -> bytes:
        """
        Decrypts AES-256-GCM ciphertext and validates authentication tag.
        """
        if not self.session_key:
            raise ValueError("Session key not established. Run derive_session_key first.")
        
        aesgcm = AESGCM(self.session_key)
        combined = ciphertext + auth_tag
        return aesgcm.decrypt(iv, combined, associated_data=None)
