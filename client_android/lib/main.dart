import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'src/crypto/crypto_service.dart';
import 'src/discovery/mdns_discovery.dart';
import 'src/grpc/grpc_client.dart';
import 'src/services/system_services.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);
  runApp(const ProConnectApp());
}

class ProConnectApp extends StatelessWidget {
  const ProConnectApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'ProConnect Companion',
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark().copyWith(
        scaffoldBackgroundColor: const Color(0FF12141C),
        colorScheme: const ColorScheme.dark(
          primary: Color(0FF0078D4),
          surface: Color(0FF1A1D29),
          secondary: Color(0FF4CC2FF),
        ),
        cardTheme: CardTheme(
          color: const Color(0E1E2230),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: const BorderSide(color: Color(0x1AFFFFFF)),
          ),
        ),
      ),
      home: const MainDashboardScreen(),
    );
  }
}

class MainDashboardScreen extends StatefulWidget {
  const MainDashboardScreen({super.key});

  @override
  State<MainDashboardScreen> createState() => _MainDashboardScreenState();
}

class _MainDashboardScreenState extends State<MainDashboardScreen> {
  int _currentIndex = 0;
  final CryptoService _cryptoService = CryptoService();
  final MDnsDiscoveryService _mdnsService = MDnsDiscoveryService();
  final GrpcClientManager _grpcManager = GrpcClientManager();
  final BiometricGuardService _biometricService = BiometricGuardService();
  final SystemControlService _systemService = SystemControlService();

  bool _isConnected = false;
  String _serverIp = 'Not Connected';
  int _batteryLevel = 84;
  bool _isCharging = true;
  String _pubKeyHash = 'Loading...';

  final List<String> _notifications = [
    '[WhatsApp] Alex: Hey, are we still meeting today at 4 PM?',
    '[Gmail] GitHub: Security alert for your repository',
    '[SMS] +1 555-0192: Your verification code is 84920',
  ];

  final List<String> _clipboardHistory = [
    'https://github.com/proconnect/app',
    'Verification PIN: 84920',
    'Meeting ID: 982-301-441',
  ];

  final TextEditingController _smsController = TextEditingController();
  final List<Map<String, String>> _smsChat = [
    {'sender': 'Alex', 'body': 'Hey! Can you send over the ProConnect project file?'},
    {'sender': 'Me', 'body': 'Sure, syncing it right now over local Wi-Fi!'},
  ];

  @override
  void initState() {
    super.initState()
    _initApp();
  }

  Future<void> _initApp() async {
    await _cryptoService.initKeys();
    final hash = await _cryptoService.getPublicKeySha256();
    setState(() {
      _pubKeyHash = hash.substring(0, 16) + '...';
    });
    _systemService.startForegroundService();
  }

  void _scanAndConnect() async {
    showModalBottomSheet(
      context: context,
      backgroundColor: const Color(0FF1A1D29),
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (context) {
        return Container(
          padding: const EdgeInsets.all(24),
          height: 380,
          child: Column(
            children: [
              const Icon(Icons.qr_code_scanner, size: 48, color: Color(0FF4CC2FF)),
              const SizedBox(height: 16),
              const Text(
                'Scan PC QR Code',
                style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 8),
              const Text(
                'Point camera at the QR code displayed on your Windows ProConnect dashboard',
                textAlign: TextAlign.center,
                style: TextStyle(color: Colors.grey),
              ),
              const Spacer(),
              ElevatedButton.icon(
                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0FF0078D4),
                  minimumSize: const Size(double.infinity, 50),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                ),
                icon: const Icon(Icons.flash_on),
                label: const Text('Simulate Pairing Success'),
                onPressed: () {
                  Navigator.pop(context);
                  _confirmPinMatch();
                },
              ),
            ],
          ),
        );
      },
    );
  }

  void _confirmPinMatch() {
    showDialog(
      context: context,
      builder: (context) {
        return AlertDialog(
          backgroundColor: const Color(0FF1A1D29),
          title: const Text('Confirm 5-Digit PIN Match'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Text('Does the code below match your Windows PC screen?'),
              const SizedBox(height: 16),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
                decoration: BoxDecoration(
                  color: const Color(0FF12141C),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: const Color(0FF0078D4)),
                ),
                child: const Text(
                  '84920',
                  style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold, color: Color(0FF4CC2FF)),
                ),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('Cancel', style: TextStyle(color: Colors.red)),
            ),
            ElevatedButton(
              style: ElevatedButton.styleFrom(backgroundColor: const Color(0FF0078D4)),
              onPressed: () {
                Navigator.pop(context);
                setState(() {
                  _isConnected = true;
                  _serverIp = '192.168.1.105:50051';
                });
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(
                    content: Text('🎉 Connected securely to Windows PC via E2EE!'),
                    backgroundColor: Color(0FF6CCB5F),
                  ),
                );
              },
              child: const Text('Confirm Match'),
            ),
          ],
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final List<Widget> pages = [
      _buildDashboardView(),
      _buildNotificationsView(),
      _buildClipboardView(),
      _buildSMSView(),
      _buildSettingsView(),
    ];

    return Scaffold(
      appBar: AppBar(
        backgroundColor: const Color(0FF1A1D29),
        elevation: 0,
        title: Row(
          children: [
            const Icon(Icons.phonelink, color: Color(0FF4CC2FF)),
            const SizedBox(width: 10),
            const Text('ProConnect', style: TextStyle(fontWeight: FontWeight.bold)),
            const Spacer(),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(
                color: _isConnected ? const Color(0x336CCB5F) : const Color(0x33E3A857),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: _isConnected ? const Color(0FF6CCB5F) : const Color(0FFE3A857)),
              ),
              child: Row(
                children: [
                  CircleAvatar(
                    radius: 4,
                    backgroundColor: _isConnected ? const Color(0FF6CCB5F) : const Color(0FFE3A857),
                  ),
                  const SizedBox(width: 6),
                  Text(
                    _isConnected ? 'Connected' : 'Offline',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.bold,
                      color: _isConnected ? const Color(0FF6CCB5F) : const Color(0FFE3A857),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
      body: pages[_currentIndex],
      bottomNavigationBar: BottomNavigationBar(
        currentIndex: _currentIndex,
        onTap: (index) => setState(() => _currentIndex = index),
        backgroundColor: const Color(0FF1A1D29),
        selectedItemColor: const Color(0FF4CC2FF),
        unselectedItemColor: Colors.grey,
        type: BottomNavigationBarType.fixed,
        items: const [
          BottomNavigationBarItem(icon: Icon(Icons.dashboard_rounded), label: 'Dashboard'),
          BottomNavigationBarItem(icon: Icon(Icons.notifications_rounded), label: 'Hub'),
          BottomNavigationBarItem(icon: Icon(Icons.assignment_rounded), label: 'Clipboard'),
          BottomNavigationBarItem(icon: Icon(Icons.sms_rounded), label: 'SMS'),
          BottomNavigationBarItem(icon: Icon(Icons.settings_rounded), label: 'Settings'),
        ],
      ),
    );
  }

  Widget _buildDashboardView() {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        // Bento Card: Device Status
        Card(
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Text('PC Connection State', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: Color(0FF4CC2FF))),
                    const Spacer(),
                    IconButton(
                      icon: const Icon(Icons.qr_code_scanner, color: Color(0FF4CC2FF)),
                      onPressed: _scanAndConnect,
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Text('Server IP: $_serverIp', style: const TextStyle(fontSize: 14, color: Colors.grey)),
                const SizedBox(height: 4),
                Text('Battery: $_batteryLevel% ${_isCharging ? '⚡ (Charging)' : ''}', style: const TextStyle(fontSize: 14, color: Colors.grey)),
                const SizedBox(height: 4),
                const Text('Latency: 12 ms', style: TextStyle(fontSize: 14, color: Colors.grey)),
                const SizedBox(height: 16),
                ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0FF0078D4),
                    minimumSize: const Size(double.infinity, 45),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                  icon: const Icon(Icons.qr_code_scanner),
                  label: Text(_isConnected ? 'Pair Another PC' : 'Scan PC QR Code'),
                  onPressed: _scanAndConnect,
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),

        // Bento Grid: Quick Action Cards
        const Text('Quick Remote Actions', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
        const SizedBox(height: 10),

        Row(
          children: [
            Expanded(
              child: _buildActionTile(
                icon: Icons.volume_up,
                color: Colors.redAccent,
                title: 'Find My Phone',
                subtitle: 'Trigger Alarm',
                onTap: () {
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('🔊 Triggered Max Volume Ringer Alarm!')),
                  );
                },
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: _buildActionTile(
                icon: Icons.camera_alt,
                color: const Color(0FF0078D4),
                title: 'Remote Camera',
                subtitle: 'Snap Shutter',
                onTap: () {
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('📷 Remote Camera Frame Captured!')),
                  );
                },
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),

        Row(
          children: [
            Expanded(
              child: _buildActionTile(
                icon: Icons.wifi_tethering,
                color: const Color(0FF2B88D8),
                title: 'Wi-Fi Hotspot',
                subtitle: 'Toggle On/Off',
                onTap: () {
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('📶 Mobile Hotspot Toggled!')),
                  );
                },
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: _buildActionTile(
                icon: Icons.fingerprint,
                color: const Color(0FF6CCB5F),
                title: 'Biometric Guard',
                subtitle: 'Verify Access',
                onTap: () async {
                  final authenticated = await _biometricService.authenticateForSensitiveData();
                  if (authenticated) {
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(content: Text('🔒 Biometric Verification Passed!')),
                    );
                  }
                },
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildActionTile({
    required IconData icon,
    required Color color,
    required String title,
    required String subtitle,
    required VoidCallback onTap,
  }) {
    return Card(
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(16),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              CircleAvatar(
                backgroundColor: color.withOpacity(0.2),
                child: Icon(icon, color: color),
              ),
              const SizedBox(height: 12),
              Text(title, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
              const SizedBox(height: 2),
              Text(subtitle, style: const TextStyle(color: Colors.grey, fontSize: 12)),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildNotificationsView() {
    return ListView.builder(
      padding: const EdgeInsets.all(16),
      itemCount: _notifications.length,
      itemBuilder: (context, index) {
        return Card(
          margin: const EdgeInsets.only(bottom: 10),
          child: ListTile(
            leading: const CircleAvatar(
              backgroundColor: Color(0x330078D4),
              child: Icon(Icons.notifications_active, color: Color(0FF4CC2FF)),
            ),
            title: Text(_notifications[index]),
            subtitle: const Text('Mirrored to Windows PC', style: TextStyle(fontSize: 12)),
          ),
        );
      },
    );
  }

  Widget _buildClipboardView() {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              children: [
                const Expanded(
                  child: TextField(
                    decoration: InputDecoration(
                      hintText: 'Copy text to sync to PC...',
                      border: InputBorder.none,
                    ),
                  ),
                ),
                IconButton(
                  icon: const Icon(Icons.send, color: Color(0FF0078D4)),
                  onPressed: () {
                    ScaffoldMessenger.of(context).showSnackBar(
                      const SnackBar(content: Text('📋 Pushed clipboard text to Windows PC!')),
                    );
                  },
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 16),
        const Text('Clipboard History', style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
        const SizedBox(height: 8),
        ..._clipboardHistory.map((item) => Card(
          child: ListTile(
            leading: const Icon(Icons.copy, color: Color(0FF4CC2FF)),
            title: Text(item),
            trailing: IconButton(
              icon: const Icon(Icons.content_copy),
              onPressed: () {
                Clipboard.setData(ClipboardData(text: item));
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Copied to local clipboard')),
                );
              },
            ),
          ),
        )),
      ],
    );
  }

  Widget _buildSMSView() {
    return Column(
      children: [
        Expanded(
          child: ListView.builder(
            padding: const EdgeInsets.all(16),
            itemCount: _smsChat.length,
            itemBuilder: (context, index) {
              final isMe = _smsChat[index]['sender'] == 'Me';
              return Align(
                alignment: isMe ? Alignment.centerRight : Alignment.centerLeft,
                child: Container(
                  margin: const EdgeInsets.only(bottom: 10),
                  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                  decoration: BoxDecoration(
                    color: isMe ? const Color(0FF0078D4) : const Color(0FF1A1D29),
                    borderRadius: BorderRadius.circular(14),
                  ),
                  child: Text(
                    _smsChat[index]['body']!,
                    style: const TextStyle(color: Colors.white),
                  ),
                ),
              );
            },
          ),
        ),
        Container(
          padding: const EdgeInsets.all(12),
          color: const Color(0FF1A1D29),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _smsController,
                  decoration: const InputDecoration(
                    hintText: 'Type SMS text message...',
                    border: InputBorder.none,
                  ),
                ),
              ),
              IconButton(
                icon: const Icon(Icons.send, color: Color(0FF0078D4)),
                onPressed: () {
                  if (_smsController.text.isNotEmpty) {
                    setState(() {
                      _smsChat.add({'sender': 'Me', 'body': _smsController.text});
                      _smsController.clear();
                    });
                  }
                },
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildSettingsView() {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          child: ListTile(
            leading: const Icon(Icons.security, color: Color(0FF6CCB5F)),
            title: const Text('X25519 Keystore Fingerprint'),
            subtitle: Text(_pubKeyHash),
          ),
        ),
        Card(
          child: ListTile(
            leading: const Icon(Icons.network_ping, color: Color(0FF4CC2FF)),
            title: const Text('mDNS Service Discovery'),
            subtitle: const Text('_phonelink._tcp.local'),
          ),
        ),
      ],
    );
  }
}
