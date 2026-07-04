import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

import '../config/api_config.dart';

class ProfileService {
  static Future<Map<String, dynamic>> getProfile() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final token = prefs.getString("access");

      if (token == null || token.isEmpty) {
        throw Exception("NOT_AUTHENTICATED");
      }

      final response = await http.get(
        Uri.parse("${ApiConfig.baseUrl}/profile/"),
        headers: {
          "Authorization": "Bearer $token",
        },
      ).timeout(const Duration(seconds: 10));

      if (response.statusCode == 401) {
        throw Exception("SESSION_EXPIRED");
      }

      if (response.statusCode != 200) {
        throw Exception("PROFILE_FAILED");
      }

      final data = jsonDecode(response.body) as Map<String, dynamic>;
      return (data["profile"] as Map<String, dynamic>? ?? {});
    } on TimeoutException {
      throw Exception("Profile request timed out.");
    }
  }
}
