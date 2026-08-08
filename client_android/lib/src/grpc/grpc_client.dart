import 'dart:async';
import 'package:grpc/grpc.dart';

class GrpcClientManager {
  ClientChannel? _channel;
  StreamController<List<int>>? _outgoingStreamController;
  bool _isConnected = false;

  bool get isConnected => _isConnected;

  Future<void> connect(String host, int port) async {
    print('[GrpcClient] Connecting to PC Server at $host:$port...');
    _channel = ClientChannel(
      host,
      port: port,
      options: const ChannelOptions(
        credentials: ChannelCredentials.insecure(),
        idleTimeout: Duration(minutes: 30),
      ),
    );

    _outgoingStreamController = StreamController<List<int>>();
    _isConnected = true;
    print('[GrpcClient] Channel initialized successfully.');
  }

  void sendPayload(List<int> bytes) {
    if (_outgoingStreamController != null && !_outgoingStreamController!.isClosed) {
      _outgoingStreamController!.add(bytes);
    }
  }

  Future<void> disconnect() async {
    _isConnected = false;
    await _outgoingStreamController?.close();
    await _channel?.shutdown();
    _channel = null;
    print('[GrpcClient] Disconnected gRPC channel.');
  }
}
