import 'package:flutter/services.dart';
import 'package:local_auth/local_auth.dart';

class BiometricGuardService {
  final LocalAuthentication _auth = LocalAuthentication();

  Future<bool> authenticateForSensitiveData() async {
    try {
      final bool canAuthenticateWithBiometrics = await _auth.canCheckBiometrics;
      final bool canAuthenticate = canAuthenticateWithBiometrics || await _auth.isDeviceSupported();

      if (!canAuthenticate) {
        return true; // Fallback if device lacks biometric hardware
      }

      return await _auth.authenticate(
        localizedReason: 'Please authenticate with Fingerprint / Face ID to sync sensitive data to PC',
        options: const AuthenticationOptions(
          biometricOnly: true,
          stickyAuth: true,
        ),
      );
    } catch (e) {
      print('[BiometricGuardService] Auth error: $e');
      return false;
    }
  }
}

class SystemControlService {
  static const MethodChannel _channel = MethodChannel('com.proconnect.app/foreground_service');

  Future<void> startForegroundService() async {
    try {
      await _channel.invokeMethod('startService');
      print('[SystemControlService] Foreground service started.');
    } catch (e) {
      print('[SystemControlService] Error starting foreground service: $e');
    }
  }

  Future<void> stopForegroundService() async {
    try {
      await _channel.invokeMethod('stopService');
      print('[SystemControlService] Foreground service stopped.');
    } catch (e) {
      print('[SystemControlService] Error stopping foreground service: $e');
    }
  }
}
