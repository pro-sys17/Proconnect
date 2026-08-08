import 'dart:convert';
import 'package:cryptography/cryptography.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class CryptoService {
  static const String _keyStorageKey = 'proconnect_private_key_x25519';
  final _storage = const FlutterSecureStorage();
  final _algorithm = X25519();
  final _aesGcm = AesGcm.with256bits();

  SimpleKeyPair? _keyPair;
  SecretKey? _sessionKey;

  Future<void> initKeys() async {
    final storedKeyB64 = await _storage.read(key: _keyStorageKey);
    if (storedKeyB64 != null) {
      try {
        final bytes = base64.decode(storedKeyB64);
        _keyPair = await _algorithm.newKeyPairFromSeed(bytes);
        return;
      } catch (e) {
        print('[CryptoService] Failed to restore stored key: $e');
      }
    }
    
    // Generate new keypair and persist in Android Keystore
    _keyPair = await _algorithm.newKeyPair();
    final privateKeyBytes = await _keyPair!.extractPrivateKeyBytes();
    await _storage.write(key: _keyStorageKey, value: base64.encode(privateKeyBytes));
    print('[CryptoService] Generated and stored new X25519 keypair in Android Keystore.');
  }

  Future<List<int>> getPublicKeyBytes() async {
    final pk = await _keyPair!.extractPublicKey();
    return pk.bytes;
  }

  Future<String> getPublicKeyB64() async {
    final bytes = await getPublicKeyBytes();
    return base64.encode(bytes);
  }

  Future<String> getPublicKeySha256() async {
    final bytes = await getPublicKeyBytes();
    final hash = await Sha256().hash(bytes);
    return hash.bytes.map((b) => b.toRadixString(16).padLeft(2, '0')).join();
  }

  Future<void> deriveSessionKey(List<int> peerPublicKeyBytes) async {
    final remotePublicKey = SimplePublicKey(peerPublicKeyBytes, type: KeyPairType.x25519);
    final sharedSecret = await _algorithm.sharedSecretKey(
      keyPair: _keyPair!,
      remotePublicKey: remotePublicKey,
    );
    
    // Derive AES-256 session key using HKDF-SHA256
    final hkdf = Hkdf(hmac: Hmac.sha256(), outputLength: 32);
    _sessionKey = await hkdf.deriveKey(
      secretKey: sharedSecret,
      nonce: utf8.encode('ProConnect_Local_Salt_2026'),
      info: utf8.encode('ProConnect_E2EE_Session_v1'),
    );
    print('[CryptoService] Derived ECDH E2EE session key successfully.');
  }

  Future<Map<String, dynamic>> encrypt(List<int> plaintext) async {
    if (_sessionKey == null) {
      throw StateError('Session key not established. Run deriveSessionKey first.');
    }
    final secretBox = await _aesGcm.encrypt(
      plaintext,
      secretKey: _sessionKey!,
    );
    return {
      'ciphertext': secretBox.cipherText,
      'nonce': secretBox.nonce,
      'mac': secretBox.mac.bytes,
    };
  }

  Future<List<int>> decrypt(List<int> ciphertext, List<int> nonce, List<int> mac) async {
    if (_sessionKey == null) {
      throw StateError('Session key not established.');
    }
    final secretBox = SecretBox(
      ciphertext,
      nonce: nonce,
      mac: Mac(mac),
    );
    return await _aesGcm.decrypt(
      secretBox,
      secretKey: _sessionKey!,
    );
  }
}
