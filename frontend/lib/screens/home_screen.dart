import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:image_cropper/image_cropper.dart';
import 'package:image_picker/image_picker.dart';

import '../services/ocr_service.dart';
import 'login_screen.dart';
import 'result_screen.dart';
import 'settings_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  bool _loading = false;
  String _expectedScript = "Auto";
  final ImageCropper _cropper = ImageCropper();
  bool _cropPluginUnavailable = false;

  static const List<String> _ocrScriptHints = [
    "Auto",
    "English",
    "Gujarati",
    "Hindi",
  ];

  int _latinCount(String text) {
    var count = 0;
    for (final rune in text.runes) {
      final isUpper = rune >= 65 && rune <= 90;
      final isLower = rune >= 97 && rune <= 122;
      if (isUpper || isLower) count++;
    }
    return count;
  }

  int _indicCount(String text) {
    var count = 0;
    for (final rune in text.runes) {
      final isIndic =
          (rune >= 0x0900 && rune <= 0x0D7F) ||
          (rune >= 0x0A80 && rune <= 0x0AFF);
      if (isIndic) count++;
    }
    return count;
  }

  bool _shouldRetryAsEnglish(Map<String, dynamic> result) {
    if (_expectedScript != "Auto") {
      return false;
    }

    final text = (result["extracted_text"] ?? "").toString().trim();
    final script = (result["script"] ?? "").toString().trim().toLowerCase();
    if (text.isEmpty) {
      return true;
    }

    final latinCount = _latinCount(text);
    final indicCount = _indicCount(text);
    final visibleCount = text.replaceAll(RegExp(r"\s+"), "").length;

    if (script == "latin" && latinCount >= 3) {
      return false;
    }
    if (latinCount >= 3 && latinCount >= indicCount) {
      return false;
    }

    return visibleCount <= 18 && indicCount >= latinCount;
  }

  bool _looksLikeWatermarkText(String text) {
    final upper = text.toUpperCase();
    return upper.contains("PHOTO") ||
        upper.contains("EDIT") ||
        upper.contains("SPHOTO") ||
        (upper == text && _latinCount(text) >= 6 && text.length <= 14);
  }

  bool _shouldRetryAsGujarati(Map<String, dynamic> result) {
    if (_expectedScript != "Auto") {
      return false;
    }

    final text = (result["extracted_text"] ?? "").toString().trim();
    final script = (result["script"] ?? "").toString().trim().toLowerCase();
    if (text.isEmpty) {
      return false;
    }

    return script == "latin" && _looksLikeWatermarkText(text);
  }

  Future<File?> _cropImage(String sourcePath) async {
    try {
      final cropped = await _cropper.cropImage(
        sourcePath: sourcePath,
        compressFormat: ImageCompressFormat.png,
        compressQuality: 100,
        uiSettings: [
          AndroidUiSettings(
            toolbarTitle: "Crop Image",
            toolbarColor: const Color(0xFF0B4F6C),
            toolbarWidgetColor: Colors.white,
            statusBarColor: const Color(0xFF0B4F6C),
            activeControlsWidgetColor: const Color(0xFF0B4F6C),
            backgroundColor: Colors.black,
            dimmedLayerColor: Colors.black54,
            hideBottomControls: false,
            lockAspectRatio: false,
            cropFrameStrokeWidth: 2,
            cropGridStrokeWidth: 1,
            initAspectRatio: CropAspectRatioPreset.original,
          ),
        ],
      );

      if (cropped == null) {
        return null;
      }

      return File(cropped.path);
    } on MissingPluginException {
      _cropPluginUnavailable = true;
      return File(sourcePath);
    }
  }

  Future<void> _pickAndUpload() async {
    final picker = ImagePicker();
    final picked = await picker.pickImage(
      source: ImageSource.gallery,
    );

    if (picked == null || !mounted) return;

    setState(() => _loading = true);

    try {
      final imageFile = await _cropImage(picked.path);
      if (imageFile == null) {
        return;
      }
      if (_cropPluginUnavailable && mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text(
              "Crop option needs a full app reinstall. Uploading original image for now.",
            ),
          ),
        );
      }
      final result = await OCRService.uploadImage(
        imageFile,
        expectedScript: _expectedScript,
      );
      Map<String, dynamic> finalResult = result;
      if (_shouldRetryAsGujarati(result)) {
        finalResult = await OCRService.uploadImage(
          imageFile,
          expectedScript: "Gujarati",
        );
      } else if (_shouldRetryAsEnglish(result)) {
        finalResult = await OCRService.uploadImage(
          imageFile,
          expectedScript: "English",
        );
      }
      if (!mounted) return;

      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => ResultScreen(
            extractedText: finalResult['extracted_text'],
            detectedScript: finalResult['script'],
          ),
        ),
      );
    } catch (e, stack) {
      if (!mounted) return;

      final error = e.toString();
      debugPrint("OCR ERROR: $e");
      debugPrint("STACK TRACE: $stack");

      if (error.contains("SESSION_EXPIRED") || error.contains("NOT_AUTHENTICATED")) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text("Please login to continue.")),
        );

        Navigator.pushAndRemoveUntil(
          context,
          MaterialPageRoute(builder: (_) => const LoginScreen()),
          (route) => false,
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              error.replaceFirst("Exception: ", ""),
            ),
          ),
        );
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Stack(
        children: [
          Container(
            decoration: const BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [
                  Color(0xFFDCEAF7),
                  Color(0xFFF7F5EE),
                  Color(0xFFFFF4DE),
                ],
              ),
            ),
          ),
          SafeArea(
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
              child: Column(
                children: [
                  Row(
                    children: [
                      const Expanded(
                        child: Text(
                          "ShabdSaar",
                          style: TextStyle(
                            fontSize: 32,
                            fontWeight: FontWeight.w800,
                            color: Color(0xFF0D3B66),
                          ),
                        ),
                      ),
                      IconButton(
                        tooltip: "Settings",
                        onPressed: () {
                          Navigator.push(
                            context,
                            MaterialPageRoute(builder: (_) => const SettingsScreen()),
                          );
                        },
                        icon: const Icon(Icons.settings_rounded),
                      ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  Expanded(
                    child: Center(
                      child: AnimatedContainer(
                        duration: const Duration(milliseconds: 320),
                        curve: Curves.easeOutCubic,
                        constraints: const BoxConstraints(maxWidth: 540),
                        padding: const EdgeInsets.all(24),
                        decoration: BoxDecoration(
                          color: Colors.white.withValues(alpha: 0.85),
                          borderRadius: BorderRadius.circular(26),
                          boxShadow: [
                            BoxShadow(
                              color: Colors.black.withValues(alpha: 0.08),
                              blurRadius: 22,
                              offset: const Offset(0, 12),
                            ),
                          ],
                        ),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text(
                              "Scan and Transliterate",
                              style: TextStyle(
                                fontSize: 26,
                                fontWeight: FontWeight.w800,
                                color: Color(0xFF0D3B66),
                              ),
                            ),
                            const SizedBox(height: 8),
                            const Text(
                              "Upload a clean image with visible text. We'll extract text and let you transliterate it into the language you choose.",
                              style: TextStyle(
                                fontSize: 15,
                                height: 1.4,
                                color: Color(0xFF4D5B66),
                              ),
                            ),
                            const SizedBox(height: 22),
                            const Text(
                              "OCR Script Hint",
                              style: TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w700,
                                color: Color(0xFF0D3B66),
                              ),
                            ),
                            const SizedBox(height: 10),
                            Wrap(
                              spacing: 8,
                              runSpacing: 8,
                              children: _ocrScriptHints.map((script) {
                                return ChoiceChip(
                                  label: Text(script),
                                  selected: _expectedScript == script,
                                  onSelected: _loading
                                      ? null
                                      : (_) {
                                          setState(() => _expectedScript = script);
                                        },
                                );
                              }).toList(),
                            ),
                            const SizedBox(height: 18),
                            SizedBox(
                              width: double.infinity,
                              child: FilledButton.icon(
                                onPressed: _loading ? null : _pickAndUpload,
                                style: FilledButton.styleFrom(
                                  backgroundColor: const Color(0xFF0B4F6C),
                                  foregroundColor: Colors.white,
                                  padding: const EdgeInsets.symmetric(vertical: 14),
                                ),
                                icon: _loading
                                    ? const SizedBox(
                                        width: 18,
                                        height: 18,
                                        child: CircularProgressIndicator(
                                          strokeWidth: 2,
                                          color: Colors.white,
                                        ),
                                      )
                                    : const Icon(Icons.file_upload_rounded),
                                label: Text(_loading ? "Processing..." : "Select, Crop & Upload"),
                              ),
                            ),
                            const SizedBox(height: 16),
                            Container(
                              padding: const EdgeInsets.all(14),
                              decoration: BoxDecoration(
                                color: const Color(0xFFEAF4FB),
                                borderRadius: BorderRadius.circular(14),
                              ),
                              child: const Row(
                                children: [
                                  Icon(Icons.tips_and_updates_rounded, color: Color(0xFF0B4F6C)),
                                  SizedBox(width: 10),
                                  Expanded(
                                    child: Text(
                                      "Tip: After selecting an image, crop the exact text area first. Choose English for bold Roman text and Gujarati for Gujarati handwriting.",
                                      style: TextStyle(color: Color(0xFF31556B)),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
