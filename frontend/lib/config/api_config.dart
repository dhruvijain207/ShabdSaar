import 'package:flutter/foundation.dart';

class ApiConfig {
  // Optional override via:
  // flutter run --dart-define=API_BASE_URL=http://192.168.1.50:8000/api
  static const String _envBaseUrl =
      String.fromEnvironment("API_BASE_URL", defaultValue: "");

  // Set true only when using: adb reverse tcp:8000 tcp:8000
  static const bool useAdbReverse = false;

  // Update this when your laptop Wi-Fi IP changes.
  static const String _lanBaseUrl = "http://192.168.1.47:8000/api";
  static const String _adbBaseUrl = "http://127.0.0.1:8000/api";
  static const String _androidEmulatorBaseUrl = "http://10.0.2.2:8000/api";
  static const String _webBaseUrl = "http://127.0.0.1:8000/api";

  static String? _activeBaseUrl;

  static String get baseUrl => _activeBaseUrl ?? _defaultBaseUrl;

  static List<String> get candidateBaseUrls {
    final values = <String>[
      if (_envBaseUrl.isNotEmpty) _envBaseUrl,
      if (useAdbReverse) _adbBaseUrl,
      _lanBaseUrl,
      _androidEmulatorBaseUrl,
      _adbBaseUrl,
      if (kIsWeb) _webBaseUrl,
    ];
    return values.toSet().toList(growable: false);
  }

  static void markWorkingBaseUrl(String url) {
    _activeBaseUrl = url;
  }

  static String get _defaultBaseUrl {
    if (_envBaseUrl.isNotEmpty) {
      return _envBaseUrl;
    }
    if (useAdbReverse) {
      return _adbBaseUrl;
    }
    return kIsWeb ? _webBaseUrl : _lanBaseUrl;
  }
}
