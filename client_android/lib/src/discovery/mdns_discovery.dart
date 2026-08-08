import 'dart:io';
import 'package:multicast_dns/multicast_dns.dart';

class DiscoveredServer {
  final String hostname;
  final String ipAddress;
  final int port;

  DiscoveredServer({
    required this.hostname,
    required this.ipAddress,
    required this.port,
  });

  @override
  String toString() => '$hostname ($ipAddress:$port)';
}

class MDnsDiscoveryService {
  static const String serviceType = '_phonelink._tcp.local';
  MDnsClient? _client;

  Future<List<DiscoveredServer>> discoverServers({Duration timeout = const Duration(seconds: 5)}) async {
    final servers = <DiscoveredServer>[];
    _client = MDnsClient();

    try {
      await _client!.start();
      print('[mDNS Discovery] Scanning for PTR records of $serviceType...');

      await for (final PtrResourceRecord ptr in _client!.lookup<PtrResourceRecord>(
        ResourceRecordQuery.serverPointer(serviceType),
      ).timeout(timeout, onTimeout: (sink) => sink.close())) {
        
        print('[mDNS Discovery] Found service pointer: ${ptr.domainName}');

        await for (final SrvResourceRecord srv in _client!.lookup<SrvResourceRecord>(
          ResourceRecordQuery.service(ptr.domainName),
        )) {
          print('[mDNS Discovery] SRV Target: ${srv.target}:${srv.port}');

          String ipAddress = srv.target;
          await for (final IPAddressResourceRecord ip in _client!.lookup<IPAddressResourceRecord>(
            ResourceRecordQuery.addressOrIPv6(srv.target),
          )) {
            ipAddress = ip.address.address;
            print('[mDNS Discovery] Resolved IP: $ipAddress');
            break;
          }

          servers.add(DiscoveredServer(
            hostname: srv.target,
            ipAddress: ipAddress,
            port: srv.port,
          ));
        }
      }
    } catch (e) {
      print('[mDNS Discovery] Discovery error: $e');
    } finally {
      stop();
    }
    return servers;
  }

  void stop() {
    if (_client != null) {
      _client!.stop();
      _client = null;
      print('[mDNS Discovery] Stopped MDnsClient.');
    }
  }
}
