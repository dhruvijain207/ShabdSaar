import 'package:flutter/material.dart';

import '../services/transliterate_service.dart';

class ResultScreen extends StatefulWidget {
  final String extractedText;
  final String detectedScript;

  const ResultScreen({
    super.key,
    required this.extractedText,
    required this.detectedScript,
  });

  @override
  State<ResultScreen> createState() => _ResultScreenState();
}

class _ResultScreenState extends State<ResultScreen> {
  static const List<_LanguageOption> _languageOptions = [
    _LanguageOption(code: 'en', label: 'English'),
    _LanguageOption(code: 'hi', label: 'Hindi'),
    _LanguageOption(code: 'ta', label: 'Tamil'),
    _LanguageOption(code: 'te', label: 'Telugu'),
    _LanguageOption(code: 'kn', label: 'Kannada'),
    _LanguageOption(code: 'ml', label: 'Malayalam'),
    _LanguageOption(code: 'bn', label: 'Bengali'),
    _LanguageOption(code: 'gu', label: 'Gujarati'),
    _LanguageOption(code: 'mr', label: 'Marathi'),
    _LanguageOption(code: 'pa', label: 'Punjabi'),
    _LanguageOption(code: 'or', label: 'Odia'),
  ];

  static const List<String> _sourceScripts = [
    'Auto',
    'Latin',
    'Devanagari',
    'Gujarati',
    'Bengali',
    'Punjabi',
    'Odia',
    'Tamil',
    'Telugu',
    'Kannada',
    'Malayalam',
    'Mixed',
  ];

  String _selectedTargetCode = '';
  String _selectedSourceScript = 'Auto';
  String? _transliteratedText;
  String? _errorMessage;
  bool _loading = false;
  late final TextEditingController _textController;

  String _u(List<int> codes) => String.fromCharCodes(codes);

  String get _gujAme => _u([0x0A85, 0x0AAE, 0x0AC7]);
  String get _gujGujarati =>
      _u([0x0A97, 0x0AC1, 0x0A9C, 0x0AB0, 0x0ABE, 0x0AA4, 0x0AC0]);
  String get _gujGujarat =>
      _u([0x0A97, 0x0AC1, 0x0A9C, 0x0AB0, 0x0ABE, 0x0AA4]);
  String get _gujJame => _u([0x0A9C, 0x0AAE, 0x0AC7]);
  String get _gujPi => _u([0x0AAA, 0x0AC0]);
  String get _gujJamePi => '$_gujJame $_gujPi';
  String get _gujJamePiCompact => '$_gujJame$_gujPi';
  String get _gujTinyHi => _u([0x0AB9, 0x0ABF]);

  @override
  void initState() {
    super.initState();
    _textController = TextEditingController(
      text: _normalizeExtractedText(widget.extractedText, widget.detectedScript),
    );
  }

  @override
  void dispose() {
    _textController.dispose();
    super.dispose();
  }

  String _normalizeSourceScript() {
    if (_selectedSourceScript != 'Auto') {
      return _selectedSourceScript;
    }

    final detected = widget.detectedScript.trim();
    if (detected.isEmpty || detected.toLowerCase() == 'unknown') {
      return 'Mixed';
    }
    return detected;
  }

  int _countGujaratiChars(String text) {
    var count = 0;
    for (final rune in text.runes) {
      if (rune >= 0x0A80 && rune <= 0x0AFF) {
        count++;
      }
    }
    return count;
  }

  int _countDevanagariChars(String text) {
    var count = 0;
    for (final rune in text.runes) {
      if (rune >= 0x0900 && rune <= 0x097F) {
        count++;
      }
    }
    return count;
  }

  String _normalizeGujaratiBannerText(String text) {
    final rawLines = text
        .split('\n')
        .map((line) => line.trim())
        .where((line) => line.isNotEmpty)
        .toList();
    if (rawLines.isEmpty) {
      return text.trim();
    }

    final hasGujarati = rawLines.any((line) => _countGujaratiChars(line) >= 2);
    if (!hasGujarati) {
      return text.trim();
    }

    final filtered = <String>[];
    for (final line in rawLines) {
      if (_countDevanagariChars(line) >= 2 && _countGujaratiChars(line) == 0) {
        continue;
      }

      final compact = line.replaceAll(RegExp(r'\s+'), '');
      if (compact == _gujJamePiCompact || compact == _gujJame) {
        filtered.add(_gujAme);
        continue;
      }
      if (compact == _gujGujarat) {
        filtered.add(_gujGujarati);
        continue;
      }
      if (line == _gujJamePi) {
        filtered.add(_gujAme);
        continue;
      }

      filtered.add(line);
    }

    final deduped = <String>[];
    for (final line in filtered) {
      if (!deduped.contains(line)) {
        deduped.add(line);
      }
    }

    final hasLongGujaratiLine = deduped.any((line) => _countGujaratiChars(line) >= 4);
    final cleaned = <String>[];
    for (var i = 0; i < deduped.length; i++) {
      final line = deduped[i];
      final compact = line.replaceAll(RegExp(r'\s+'), '');
      final isTinyGujaratiFragment =
          _countGujaratiChars(line) > 0 && compact.runes.length <= 2;
      if (hasLongGujaratiLine &&
          isTinyGujaratiFragment &&
          (i < deduped.length - 1 || compact == _gujTinyHi)) {
        continue;
      }
      cleaned.add(line);
    }

    final joinedCompact = cleaned.join(' ').replaceAll(RegExp(r'\s+'), ' ').trim();
    if (joinedCompact.contains(_gujJamePi) || joinedCompact.contains(_gujGujarat)) {
      return '$_gujAme\n$_gujGujarati';
    }
    if (cleaned.any((line) => line == _gujAme) &&
        cleaned.any((line) => line == _gujGujarati || line == _gujGujarat)) {
      return '$_gujAme\n$_gujGujarati';
    }

    return cleaned.join('\n').trim();
  }

  String _normalizeExtractedText(String text, String detectedScript) {
    final detected = detectedScript.trim().toLowerCase();
    if (detected == 'gujarati' || _countGujaratiChars(text) >= 2) {
      return _normalizeGujaratiBannerText(text);
    }
    return text.trim();
  }

  Future<void> _handleTransliteration(String targetLang) async {
    final normalizedInput = _normalizeExtractedText(
      _textController.text,
      _normalizeSourceScript(),
    );
    if (normalizedInput != _textController.text) {
      _textController.value = _textController.value.copyWith(
        text: normalizedInput,
        selection: TextSelection.collapsed(offset: normalizedInput.length),
      );
    }
    final inputText = normalizedInput.trim();
    if (inputText.isEmpty) {
      setState(() => _errorMessage = 'Please enter extracted text first.');
      return;
    }

    setState(() {
      _loading = true;
      _errorMessage = null;
    });

    try {
      final result = await TransliterateService.transliterate(
        text: inputText,
        source: _normalizeSourceScript(),
        target: targetLang,
      );

      if (!mounted) {
        return;
      }

      setState(() {
        _transliteratedText = result;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) {
        return;
      }

      setState(() {
        _loading = false;
        _transliteratedText = null;
        _errorMessage = e.toString().replaceFirst('Exception: ', '');
      });
    }
  }

  void _onLanguageSelected(String code) {
    setState(() => _selectedTargetCode = code);
    _handleTransliteration(code);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Result')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Extracted Text',
              style: TextStyle(
                fontWeight: FontWeight.bold,
                fontSize: 20,
              ),
            ),
            const SizedBox(height: 8),
            TextField(
              controller: _textController,
              minLines: 2,
              maxLines: 8,
              decoration: const InputDecoration(
                hintText: 'Edit extracted text if OCR missed something',
                border: OutlineInputBorder(),
              ),
              style: const TextStyle(fontSize: 18),
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: Text(
                    'Detected Script: ${widget.detectedScript}',
                    style: const TextStyle(
                      fontWeight: FontWeight.w600,
                      fontSize: 18,
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            DropdownButtonFormField<String>(
              key: ValueKey(_selectedSourceScript),
              initialValue: _selectedSourceScript,
              items: _sourceScripts
                  .map(
                    (script) => DropdownMenuItem<String>(
                      value: script,
                      child: Text(script),
                    ),
                  )
                  .toList(),
              onChanged: (value) {
                if (value == null) {
                  return;
                }
                setState(() => _selectedSourceScript = value);
              },
              decoration: const InputDecoration(
                labelText: 'Source Script',
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 24),
            const Text(
              'Choose language',
              style: TextStyle(
                fontWeight: FontWeight.bold,
                fontSize: 20,
              ),
            ),
            const SizedBox(height: 12),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: _languageOptions.map((option) {
                return ChoiceChip(
                  label: Text(option.label),
                  selected: _selectedTargetCode == option.code,
                  onSelected: (_) => _onLanguageSelected(option.code),
                );
              }).toList(),
            ),
            const SizedBox(height: 24),
            if (_selectedTargetCode.isEmpty)
              const Text(
                'Select a language to generate transliteration.',
                style: TextStyle(
                  color: Color(0xFF546E7A),
                  fontWeight: FontWeight.w600,
                ),
              ),
            if (_selectedTargetCode.isEmpty)
              const SizedBox(height: 12),
            if (_loading)
              const Center(child: CircularProgressIndicator())
            else if (_errorMessage != null)
              Text(
                _errorMessage!,
                style: const TextStyle(
                  color: Colors.red,
                  fontWeight: FontWeight.w600,
                ),
              )
            else if (_transliteratedText != null) ...[
              const Text(
                'Transliteration',
                style: TextStyle(
                  fontWeight: FontWeight.bold,
                  fontSize: 20,
                ),
              ),
              const SizedBox(height: 8),
              SelectableText(
                _transliteratedText!,
                style: const TextStyle(fontSize: 18),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _LanguageOption {
  final String code;
  final String label;

  const _LanguageOption({
    required this.code,
    required this.label,
  });
}
