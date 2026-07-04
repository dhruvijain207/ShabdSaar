import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

import '../config/api_config.dart';

class OCRService {
  static const Duration _requestTimeout = Duration(seconds: 75);
  static const Duration _responseTimeout = Duration(seconds: 75);

  static Future<Map<String, dynamic>> uploadImage(
    File image, {
    String expectedScript = "Auto",
    String? extractedText,
    String? detectedScript,
  }) async {
    final prefs = await SharedPreferences.getInstance();
    final token = prefs.getString("access");

    if (token == null || token.isEmpty) {
      throw Exception("NOT_AUTHENTICATED");
    }

    try {
      final response = await _sendWithFailover(
        image: image,
        token: token,
        expectedScript: expectedScript,
        extractedText: extractedText,
        detectedScript: detectedScript,
      );
      final body = await response.stream.bytesToString().timeout(
            _responseTimeout,
          );

      if (response.statusCode == 401) {
        throw Exception("SESSION_EXPIRED");
      }

      if (response.statusCode != 200) {
        try {
          final data = jsonDecode(body);
          final error = (data["message"] ?? data["error"])?.toString();
          if (error != null && error.isNotEmpty) {
            throw Exception(error);
          }
        } catch (_) {
          // Fallback error below when backend body is not JSON.
        }
        throw Exception("OCR_FAILED");
      }

      return jsonDecode(body);
    } on SocketException {
      throw Exception(
        "Cannot connect to server. Ensure backend is running and phone/laptop are on same Wi-Fi. "
        "Open in phone browser: http://192.168.1.47:8000/api/health/",
      );
    } on TimeoutException {
      throw Exception(
        "OCR is taking longer than expected. Try a cropped image or choose the OCR script hint before retrying.",
      );
    }
  }

  static Future<http.StreamedResponse> _sendWithFailover({
    required File image,
    required String token,
    required String expectedScript,
    String? extractedText,
    String? detectedScript,
  }) async {
    SocketException? lastSocketError;

    for (final baseUrl in ApiConfig.candidateBaseUrls) {
      final request = http.MultipartRequest(
        "POST",
        Uri.parse("$baseUrl/ocr/"),
      );

      request.headers["Authorization"] = "Bearer $token";
      request.files.add(
        await http.MultipartFile.fromPath("image", image.path),
      );
      request.fields["expected_script"] = expectedScript;
      if (extractedText != null && extractedText.trim().isNotEmpty) {
        request.fields["extracted_text"] = extractedText.trim();
      }
      if (detectedScript != null && detectedScript.trim().isNotEmpty) {
        request.fields["script"] = detectedScript.trim();
      }

      try {
        final response = await request.send().timeout(_requestTimeout);
        ApiConfig.markWorkingBaseUrl(baseUrl);
        return response;
      } on SocketException catch (error) {
        lastSocketError = error;
      } on TimeoutException {
        // Try the next candidate URL before failing the whole upload.
      }
    }

    throw lastSocketError ?? const SocketException("Could not reach backend");
  }
}
