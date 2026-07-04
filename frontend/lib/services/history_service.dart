import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import '../config/api_config.dart';

class HistoryService {
  static Future<List<dynamic>> getHistory() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final token = prefs.getString("access");

      if (token == null) {
        throw Exception("NOT_AUTHENTICATED");
      }

      final response = await http.get(
        Uri.parse("${ApiConfig.baseUrl}/history/"),
        headers: {
          "Authorization": "Bearer $token",
        },
      ).timeout(const Duration(seconds: 10));

      if (response.statusCode == 401) {
        throw Exception("SESSION_EXPIRED");
      }

      if (response.statusCode != 200) {
        throw Exception("HISTORY_FAILED");
      }

      return jsonDecode(response.body)["history"] ?? [];
    } on TimeoutException {
      throw Exception("History request timed out.");
    }
  }
}
