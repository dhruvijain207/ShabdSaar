import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import '../config/api_config.dart';

class AuthService {
  static String? accessToken;

  static Future<void> loadToken() async {
    final prefs = await SharedPreferences.getInstance();
    accessToken = prefs.getString("access");
  }

  static bool get isLoggedIn => accessToken != null;

  static Future<String?> login(String username, String password) async {
    try {
      final response = await _postWithFailover(
        path: "token/",
        headers: {"Content-Type": "application/json"},
        body: jsonEncode({
          "username": username,
          "password": password,
        }),
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        await _persistTokens(
          access: data["access"],
          refresh: data["refresh"],
        );
        return null;
      }

      return _extractErrorMessage(response.body) ?? "Invalid credentials";
    } on SocketException {
      return _connectivityHint();
    } on TimeoutException {
      return "Login timed out. Please try again.";
    } catch (_) {
      return "Server not reachable";
    }
  }

  static Future<String?> register({
    required String name,
    required String username,
    required String password,
  }) async {
    try {
      final response = await _postWithFailover(
        path: "register/",
        headers: {"Content-Type": "application/json"},
        body: jsonEncode({
          "name": name,
          "username": username,
          "password": password,
        }),
      );

      if (response.statusCode == 201) {
        final data = jsonDecode(response.body);
        await _persistTokens(
          access: data["access"],
          refresh: data["refresh"],
        );
        return null;
      }

      return _extractErrorMessage(response.body) ?? "Sign up failed";
    } on SocketException {
      return _connectivityHint();
    } on TimeoutException {
      return "Registration timed out. Please try again.";
    } catch (_) {
      return "Server not reachable";
    }
  }

  static Future<void> logout() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.clear();
    accessToken = null;
  }

  static Future<void> _persistTokens({
    required String access,
    required String refresh,
  }) async {
    accessToken = access;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString("access", access);
    await prefs.setString("refresh", refresh);
  }

  static String? _extractErrorMessage(String body) {
    try {
      final decoded = jsonDecode(body);
      if (decoded is Map<String, dynamic>) {
        for (final key in ["detail", "error", "username", "password", "non_field_errors"]) {
          final value = decoded[key];
          if (value == null) continue;
          if (value is String && value.trim().isNotEmpty) return value;
          if (value is List && value.isNotEmpty) {
            final first = value.first;
            if (first is String && first.trim().isNotEmpty) return first;
          }
        }
      }
    } catch (_) {
      // Best-effort parsing only.
    }
    return null;
  }

  static Future<http.Response> _postWithFailover({
    required String path,
    required Map<String, String> headers,
    required Object body,
  }) async {
    SocketException? lastSocketError;

    for (final baseUrl in ApiConfig.candidateBaseUrls) {
      try {
        final response = await http
            .post(
              Uri.parse("$baseUrl/$path"),
              headers: headers,
              body: body,
            )
            .timeout(const Duration(seconds: 8));
        ApiConfig.markWorkingBaseUrl(baseUrl);
        return response;
      } on SocketException catch (error) {
        lastSocketError = error;
      } on TimeoutException {
        // Treat per-host timeout as connectivity issue and keep trying next host.
      }
    }

    throw lastSocketError ?? const SocketException("Could not reach backend");
  }

  static String _connectivityHint() {
    return "Cannot connect to server. Ensure backend is running and phone/laptop are on same Wi-Fi. "
        "Start backend with: python manage.py runserver 0.0.0.0:8000. "
        "Tried: ${ApiConfig.candidateBaseUrls.join(', ')}";
  }
}
