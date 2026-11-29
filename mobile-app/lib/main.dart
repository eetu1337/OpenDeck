import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;
import 'package:battery_plus/battery_plus.dart';
import 'package:flutter_ringtone_player/flutter_ringtone_player.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() => runApp(const OpenDeckApp());

class OpenDeckApp extends StatelessWidget {
  const OpenDeckApp({super.key});
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'OpenDeck', debugShowCheckedModeBanner: false,
      theme: ThemeData.dark().copyWith(
        scaffoldBackgroundColor: const Color(0xFF090B0F),
        cardColor: const Color(0xFF131720),
        colorScheme: const ColorScheme.dark(primary: Color(0xFF2563EB)),
      ),
      home: const HomeScreen(),
    );
  }
}

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  String baseUrl = '', token = '', pcName = 'PC', statusMsg = 'Ready';
  Map<String, dynamic> telemetry = {};
  int targetFan = 40, tabIndex = 0, scrTick = 0;
  double manualFan = 50, volume = 50;
  bool rgbReady = true, liveScreen = false;
  Timer? syncTimer, scrTimer;
  final ttsCtrl = TextEditingController(), clipCtrl = TextEditingController(), typeCtrl = TextEditingController();
  final Battery battery = Battery();

  @override
  void initState() { super.initState(); _init(); }

  Future<void> _init() async {
    final p = await SharedPreferences.getInstance();
    baseUrl = p.getString('baseUrl') ?? ''; token = p.getString('token') ?? ''; pcName = p.getString('pcName') ?? 'PC';
    if (baseUrl.isEmpty && Uri.base.host.isNotEmpty) {
      try {
        final origin = Uri.base.origin;
        final r = await http.get(Uri.parse('$origin/api/autoconfig'));
        if (r.statusCode == 200) {
          final d = jsonDecode(r.body);
          baseUrl = origin; token = d['token']; pcName = d['name'] ?? 'PC';
          await p.setString('baseUrl', baseUrl); await p.setString('token', token); await p.setString('pcName', pcName);
        }
      } catch (_) {}
    }
    if (mounted) setState(() {});
    if (baseUrl.isNotEmpty) {
      _poll(); syncTimer = Timer.periodic(const Duration(seconds: 3), (_) => _poll()); _checkRgb();
    }
  }

  Future<void> _checkRgb() async {
    try {
      final r = await http.get(Uri.parse('$baseUrl/api/rgb/info?token=$token'));
      if (r.statusCode == 200 && mounted) setState(() => rgbReady = jsonDecode(r.body)['installed'] == true);
    } catch (_) {}
  }

  Future<void> _poll() async {
    try {
      final lvl = await battery.batteryLevel;
      await http.post(Uri.parse('$baseUrl/api/phone/sync?token=$token'), headers: {'Content-Type': 'application/json'}, body: jsonEncode({'battery': '$lvl%', 'device': 'Mobile App'}));
      final r = await http.get(Uri.parse('$baseUrl/api/status?token=$token'));
      if (r.statusCode == 200 && mounted) {
        final d = jsonDecode(r.body);
        setState(() { telemetry = d['telemetry'] ?? {}; targetFan = d['state']?['last_fan'] ?? 40; });
        if (d['state']?['phone']?['ping'] == true) FlutterRingtonePlayer().playAlarm();
      }
    } catch (_) {}
  }

  Future<void> _act(String cmd, [String val = '']) async {
    setState(() => statusMsg = 'Running $cmd...');
    try {
      final r = await http.post(Uri.parse('$baseUrl/api/action/$cmd?val=${Uri.encodeComponent(val)}&token=$token'));
      setState(() => statusMsg = jsonDecode(r.body)['msg'] ?? 'Done');
    } catch (_) { setState(() => statusMsg = 'Error'); }
  }

  Future<void> _rgb(String cmd, [String val = '']) async {
    final r = await http.post(Uri.parse('$baseUrl/api/rgb/$cmd?val=$val&token=$token'));
    setState(() => statusMsg = jsonDecode(r.body)['msg'] ?? 'RGB Updated');
  }

  void _toggleLive(bool v) {
    setState(() { liveScreen = v; scrTick++; });
    scrTimer?.cancel();
    if (v) scrTimer = Timer.periodic(const Duration(milliseconds: 900), (_) { if (mounted) setState(() => scrTick++); });
  }

  Widget _btn(String label, Color color, VoidCallback onTap) => ElevatedButton(
    style: ElevatedButton.styleFrom(backgroundColor: color, foregroundColor: Colors.white,
      padding: const EdgeInsets.symmetric(vertical: 13), shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12))),
    onPressed: onTap, child: Text(label, style: const TextStyle(fontWeight: FontWeight.bold)));
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('⚡ OpenDeck • $pcName')),
      body: ListView(padding: const EdgeInsets.all(14), children: [
        Card(child: Padding(padding: const EdgeInsets.all(12), child: Column(children: [
          Text(telemetry.isEmpty ? 'Connecting...' : 'OS: ${telemetry['os']} | CPU: ${telemetry['cpu']}% | RAM: ${telemetry['ram']} | Fan: $targetFan%', style: const TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(height: 4),
          Text(statusMsg, style: const TextStyle(color: Color(0xFF34D399))),
        ]))),
        const SizedBox(height: 10),
        if (tabIndex == 0) ...[
          _btn('🚨 STEALTH / PANIC MODE', Colors.red.shade700, () => _act('stealth')),
          const SizedBox(height: 8),
          Row(children: [
            Expanded(child: _btn('🔓 Unlock PC', Colors.green.shade700, () => _act('unlock'))),
            const SizedBox(width: 8),
            Expanded(child: _btn('🔒 Lock PC', Colors.amber.shade800, () => _act('lock'))),
          ]),
          const SizedBox(height: 8),
          Row(children: [
            Expanded(child: _btn('🌑 Monitor Off', Colors.grey.shade800, () => _act('display', 'off'))),
            const SizedBox(width: 8),
            Expanded(child: _btn('💡 Monitor On', Colors.cyan.shade700, () => _act('display', 'on'))),
          ]),
          const SizedBox(height: 8),
          Row(children: [
            Expanded(child: _btn('🔥 180W Turbo', Colors.deepOrange.shade700, () => _act('power', 'turbo'))),
            const SizedBox(width: 8),
            Expanded(child: _btn('🍃 90W Eco', Colors.teal.shade700, () => _act('power', 'eco'))),
          ]),
          const SizedBox(height: 14),
          const Text('⏱️ Auto-Shutdown Sleep Timer', style: TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(height: 6),
          Row(children: [
            Expanded(child: _btn('15m', Colors.blueGrey.shade700, () => _act('timer', '15'))),
            const SizedBox(width: 6),
            Expanded(child: _btn('30m', Colors.blueGrey.shade700, () => _act('timer', '30'))),
            const SizedBox(width: 6),
            Expanded(child: _btn('60m', Colors.blueGrey.shade700, () => _act('timer', '60'))),
            const SizedBox(width: 6),
            Expanded(child: _btn('Cancel', Colors.red.shade800, () => _act('timer', '0'))),
          ]),
        ],
        if (tabIndex == 1) ...[
          const Text('🌀 Fan Curve Presets', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
          const SizedBox(height: 8),
          _btn('🍃 Silent Curve', Colors.teal.shade700, () => _act('preset', 'silent')),
          const SizedBox(height: 8),
          _btn('⚖️ Balanced Curve', Colors.blue.shade700, () => _act('preset', 'balanced')),
          const SizedBox(height: 8),
          _btn('🔥 Max Cooling Curve', Colors.red.shade700, () => _act('preset', 'turbo')),
          const SizedBox(height: 14),
          Text('Manual Fan Speed: ${manualFan.round()}%'),
          Slider(min: 20, max: 100, value: manualFan, onChanged: (v) => setState(() => manualFan = v),
            onChangeEnd: (v) => http.post(Uri.parse('$baseUrl/api/fan/manual?pct=${v.round()}&token=$token'))),
          const Divider(height: 24),
          const Text('🌈 PC RGB Lighting', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
          const SizedBox(height: 8),
          if (!rgbReady) _btn('✨ Install Optional RGB Engine', Colors.purple.shade700, () => _rgb('install'))
          else Row(children: [
            Expanded(child: _btn('🌑 Off', Colors.grey.shade800, () => _rgb('off'))),
            const SizedBox(width: 6),
            Expanded(child: _btn('🌈 Rainbow', Colors.pink.shade700, () => _rgb('rainbow'))),
            const SizedBox(width: 6),
            Expanded(child: _btn('🔵 Cyan', Colors.cyan.shade700, () => _rgb('color', '00e5ff'))),
            const SizedBox(width: 6),
            Expanded(child: _btn('🔴 Red', Colors.red.shade700, () => _rgb('color', 'ff1744'))),
          ]),
        ],
        if (tabIndex == 2) ...[
          Row(children: [
            Expanded(child: _btn(liveScreen ? '⏹️ Stop Live View' : '▶️ Start Live View', liveScreen ? Colors.red.shade700 : Colors.green.shade700, () => _toggleLive(!liveScreen))),
            const SizedBox(width: 8),
            Expanded(child: _btn('📸 Snap Now', Colors.blue.shade700, () => setState(() => scrTick++))),
          ]),
          const SizedBox(height: 10),
          if (baseUrl.isNotEmpty) ClipRRect(borderRadius: BorderRadius.circular(12),
            child: Image.network('$baseUrl/api/screen.jpg?token=$token&t=$scrTick', gaplessPlayback: true, fit: BoxFit.contain)),
          const SizedBox(height: 10),
          Row(children: [
            Expanded(child: _btn('🖱️ Left Click', Colors.blueGrey.shade700, () => _act('click', 'left'))),
            const SizedBox(width: 8),
            Expanded(child: _btn('🖱️ Right Click', Colors.blueGrey.shade700, () => _act('click', 'right'))),
          ]),
          const SizedBox(height: 8),
          TextField(controller: typeCtrl, decoration: const InputDecoration(hintText: 'Type text onto PC...', border: OutlineInputBorder())),
          const SizedBox(height: 6),
          _btn('⌨️ Send Keystrokes', Colors.indigo.shade700, () { if (typeCtrl.text.isNotEmpty) { _act('type', typeCtrl.text); typeCtrl.clear(); } }),
        ],
        if (tabIndex == 3) ...[
          Text('🔊 Volume: ${volume.round()}%'),
          Slider(min: 0, max: 100, value: volume, onChanged: (v) => setState(() => volume = v), onChangeEnd: (v) => _act('vol', '${v.round()}')),
          Row(children: [
            Expanded(child: _btn('🔇 Mute', Colors.red.shade700, () => _act('mute'))),
            const SizedBox(width: 8),
            Expanded(child: _btn('⏯️ Play/Pause', Colors.blue.shade700, () => _act('media', 'play-pause'))),
            const SizedBox(width: 8),
            Expanded(child: _btn('⏭️ Next', Colors.indigo.shade700, () => _act('media', 'next'))),
          ]),
          const SizedBox(height: 12),
          TextField(controller: ttsCtrl, decoration: const InputDecoration(hintText: 'Speak text on PC...', border: OutlineInputBorder())),
          const SizedBox(height: 6),
          _btn('🗣️ Speak on PC', Colors.purple.shade700, () { if (ttsCtrl.text.isNotEmpty) { _act('tts', ttsCtrl.text); ttsCtrl.clear(); } }),
          const Divider(height: 24),
          TextField(controller: clipCtrl, decoration: const InputDecoration(hintText: 'Send text/link to PC clipboard...', border: OutlineInputBorder())),
          const SizedBox(height: 6),
          Row(children: [
            Expanded(child: _btn('📲 Push Clipboard', Colors.blue.shade700, () async {
              await http.post(Uri.parse('$baseUrl/api/phone/sync?token=$token'), headers: {'Content-Type': 'application/json'}, body: jsonEncode({'clipboard': clipCtrl.text}));
              setState(() => statusMsg = 'Sent to PC!'); clipCtrl.clear();
            })),
            const SizedBox(width: 8),
            Expanded(child: _btn('📋 Pull Clipboard', Colors.teal.shade700, () async {
              final r = await http.post(Uri.parse('$baseUrl/api/phone/sync?token=$token'), headers: {'Content-Type': 'application/json'}, body: jsonEncode({}));
              await Clipboard.setData(ClipboardData(text: jsonDecode(r.body)['pc_clipboard'] ?? ''));
              setState(() => statusMsg = 'Copied PC clipboard!');
            })),
          ]),
        ],
      ]),
      bottomNavigationBar: BottomNavigationBar(
        currentIndex: tabIndex, type: BottomNavigationBarType.fixed, onTap: (i) => setState(() => tabIndex = i),
        items: const [
          BottomNavigationBarItem(icon: Icon(Icons.power_settings_new), label: 'Power'),
          BottomNavigationBarItem(icon: Icon(Icons.air), label: 'Fans & RGB'),
          BottomNavigationBarItem(icon: Icon(Icons.desktop_windows), label: 'Screen'),
          BottomNavigationBarItem(icon: Icon(Icons.volume_up), label: 'Audio & Sync'),
        ],
      ),
    );
  }
}
