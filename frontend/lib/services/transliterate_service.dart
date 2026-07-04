import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import '../config/api_config.dart';
import 'auth_service.dart';

class TransliterateService {
  static Future<String> transliterate({
    required String text,
    required String source,
    required String target,
  }) async {
    if (AuthService.accessToken == null) {
      throw Exception("NOT_AUTHENTICATED");
    }

    try {
      final response = await http.post(
        Uri.parse("${ApiConfig.baseUrl}/transliterate/"),
        headers: {
          "Content-Type": "application/json",
          "Authorization": "Bearer ${AuthService.accessToken}",
        },
        body: jsonEncode({
          "text": text,
          "source": source,
          "target": target,
        }),
      ).timeout(const Duration(seconds: 12));

      if (response.statusCode == 401) {
        throw Exception("SESSION_EXPIRED");
      }

      if (response.statusCode != 200) {
        String? backendError;
        try {
          final data = jsonDecode(response.body);
          backendError = data["error"]?.toString();
        } catch (_) {
          // Ignore JSON parsing issues and use fallback error below.
        }
        throw Exception(
          (backendError != null && backendError.isNotEmpty)
              ? backendError
              : "TRANSLITERATION_FAILED",
        );
      }

      final data = jsonDecode(response.body);
      return data["result"] ?? "";
    } on TimeoutException {
      throw Exception("Transliteration timed out. Please retry.");
    }
  }
}
