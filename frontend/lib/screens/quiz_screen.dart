import 'dart:math';

import 'package:flutter/material.dart';

class QuizScreen extends StatefulWidget {
  const QuizScreen({super.key});

  @override
  State<QuizScreen> createState() => _QuizScreenState();
}

class _QuizScreenState extends State<QuizScreen> {
  final Random _random = Random();

  static const List<_QuizMode> _modes = [
    _QuizMode(
      id: 'gu_to_en',
      title: 'Gujarati to English',
      prompt: 'Write the English spelling for this Gujarati letter or word.',
      questionLabel: 'Gujarati Text',
      answerLabel: 'English Spelling',
      direction: _QuizDirection.gujaratiToEnglish,
    ),
    _QuizMode(
      id: 'en_to_gu',
      title: 'English to Gujarati',
      prompt: 'Write the Gujarati form for this English spelling or word.',
      questionLabel: 'English Text',
      answerLabel: 'Gujarati Text',
      direction: _QuizDirection.englishToGujarati,
    ),
  ];

  static const List<_QuizPair> _pairs = [
    _QuizPair(gujarati: 'ક', english: 'ka'),
    _QuizPair(gujarati: 'કા', english: 'kaa'),
    _QuizPair(gujarati: 'કી', english: 'ki'),
    _QuizPair(gujarati: 'કે', english: 'ke'),
    _QuizPair(gujarati: 'કો', english: 'ko'),
    _QuizPair(gujarati: 'ખ', english: 'kha'),
    _QuizPair(gujarati: 'ખી', english: 'khee'),
    _QuizPair(gujarati: 'ખે', english: 'khe'),
    _QuizPair(gujarati: 'ગ', english: 'ga'),
    _QuizPair(gujarati: 'ગી', english: 'gee'),
    _QuizPair(gujarati: 'ગુ', english: 'gu'),
    _QuizPair(gujarati: 'ઘ', english: 'gha'),
    _QuizPair(gujarati: 'ચ', english: 'cha'),
    _QuizPair(gujarati: 'છ', english: 'chha'),
    _QuizPair(gujarati: 'જ', english: 'ja'),
    _QuizPair(gujarati: 'જી', english: 'ji'),
    _QuizPair(gujarati: 'ટ', english: 'ta'),
    _QuizPair(gujarati: 'ટી', english: 'ti'),
    _QuizPair(gujarati: 'અમે', english: 'ame'),
    _QuizPair(gujarati: 'ગુજરાતી', english: 'gujarati'),
    _QuizPair(gujarati: 'ચા', english: 'tea'),
    _QuizPair(gujarati: 'મેટાડેટા', english: 'metadata'),
    _QuizPair(gujarati: 'પ્લેન', english: 'plain'),
  ];

  final TextEditingController _answerController = TextEditingController();

  _QuizMode _selectedMode = _modes.first;
  _QuizPair? _currentPair;
  String? _feedback;
  String? _expectedAnswer;
  bool _answered = false;
  int _score = 0;
  int _attempts = 0;
  int _streak = 0;

  @override
  void initState() {
    super.initState();
    _nextQuestion(resetStats: true);
  }

  @override
  void dispose() {
    _answerController.dispose();
    super.dispose();
  }

  void _nextQuestion({bool resetStats = false}) {
    final nextPair = _pickRandomPair(excluding: _currentPair);
    setState(() {
      if (resetStats) {
        _score = 0;
        _attempts = 0;
        _streak = 0;
      }
      _currentPair = nextPair;
      _feedback = null;
      _expectedAnswer = null;
      _answered = false;
      _answerController.clear();
    });
  }

  _QuizPair _pickRandomPair({_QuizPair? excluding}) {
    if (_pairs.length == 1) {
      return _pairs.first;
    }

    _QuizPair pair;
    do {
      pair = _pairs[_random.nextInt(_pairs.length)];
    } while (excluding != null && pair == excluding);
    return pair;
  }

  String _questionText(_QuizPair pair) {
    switch (_selectedMode.direction) {
      case _QuizDirection.gujaratiToEnglish:
        return pair.gujarati;
      case _QuizDirection.englishToGujarati:
        return _titleCase(pair.english);
    }
  }

  String _answerText(_QuizPair pair) {
    switch (_selectedMode.direction) {
      case _QuizDirection.gujaratiToEnglish:
        return pair.english;
      case _QuizDirection.englishToGujarati:
        return pair.gujarati;
    }
  }

  String _normalizeInput(String value) {
    return value.trim().toLowerCase().replaceAll(RegExp(r'\s+'), ' ');
  }

  String _titleCase(String value) {
    if (value.isEmpty) {
      return value;
    }
    return value[0].toUpperCase() + value.substring(1);
  }

  void _checkAnswer() {
    final pair = _currentPair;
    if (pair == null || _answered) {
      return;
    }

    final userAnswer = _normalizeInput(_answerController.text);
    if (userAnswer.isEmpty) {
      setState(() {
        _feedback = 'Please enter an answer first.';
      });
      return;
    }

    final expectedAnswer = _answerText(pair);
    final expectedNormalized = _normalizeInput(expectedAnswer);
    final isCorrect = userAnswer == expectedNormalized;

    setState(() {
      _answered = true;
      _attempts += 1;
      _expectedAnswer = expectedAnswer;
      if (isCorrect) {
        _score += 1;
        _streak += 1;
        _feedback = 'Correct! Nice work.';
      } else {
        _streak = 0;
        _feedback = 'Not quite. Keep going.';
      }
    });
  }

  void _changeMode(_QuizMode mode) {
    if (_selectedMode.id == mode.id) {
      return;
    }
    setState(() {
      _selectedMode = mode;
    });
    _nextQuestion(resetStats: true);
  }

  @override
  Widget build(BuildContext context) {
    final pair = _currentPair;
    final question = pair == null ? '' : _questionText(pair);
    final accuracy = _attempts == 0 ? 0 : ((_score / _attempts) * 100).round();

    return Scaffold(
      appBar: AppBar(title: const Text('Quiz Mode')),
      body: Container(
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
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Practice Quiz',
                  style: TextStyle(
                    fontSize: 30,
                    fontWeight: FontWeight.w800,
                    color: Color(0xFF0D3B66),
                  ),
                ),
                const SizedBox(height: 8),
                const Text(
                  'Random letter or word aayega, aur aap uska answer type kar sakte ho. Existing OCR flow ko touch kiye bina ye alag practice mode hai.',
                  style: TextStyle(
                    fontSize: 15,
                    height: 1.4,
                    color: Color(0xFF4D5B66),
                  ),
                ),
                const SizedBox(height: 20),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(18),
                  decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: 0.9),
                    borderRadius: BorderRadius.circular(22),
                    boxShadow: [
                      BoxShadow(
                        color: Colors.black.withValues(alpha: 0.06),
                        blurRadius: 20,
                        offset: const Offset(0, 10),
                      ),
                    ],
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Choose Quiz Type',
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
                        children: _modes.map((mode) {
                          return ChoiceChip(
                            label: Text(mode.title),
                            selected: _selectedMode.id == mode.id,
                            onSelected: (_) => _changeMode(mode),
                          );
                        }).toList(),
                      ),
                      const SizedBox(height: 14),
                      Text(
                        _selectedMode.prompt,
                        style: const TextStyle(
                          color: Color(0xFF546E7A),
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 18),
                Row(
                  children: [
                    Expanded(child: _StatCard(label: 'Score', value: '$_score/$_attempts')),
                    const SizedBox(width: 10),
                    Expanded(child: _StatCard(label: 'Accuracy', value: '$accuracy%')),
                    const SizedBox(width: 10),
                    Expanded(child: _StatCard(label: 'Streak', value: '$_streak')),
                  ],
                ),
                const SizedBox(height: 18),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(22),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(22),
                    border: Border.all(color: const Color(0xFFD6E1E8)),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        _selectedMode.questionLabel,
                        style: const TextStyle(
                          fontSize: 15,
                          fontWeight: FontWeight.w700,
                          color: Color(0xFF0D3B66),
                        ),
                      ),
                      const SizedBox(height: 14),
                      Container(
                        width: double.infinity,
                        padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 22),
                        decoration: BoxDecoration(
                          color: const Color(0xFFF8FBFD),
                          borderRadius: BorderRadius.circular(18),
                          border: Border.all(color: const Color(0xFFD6E1E8)),
                        ),
                        child: Text(
                          question,
                          style: const TextStyle(
                            fontSize: 34,
                            fontWeight: FontWeight.w800,
                            color: Color(0xFF102A43),
                          ),
                        ),
                      ),
                      const SizedBox(height: 18),
                      TextField(
                        controller: _answerController,
                        enabled: !_answered,
                        decoration: InputDecoration(
                          labelText: _selectedMode.answerLabel,
                          hintText: _selectedMode.direction == _QuizDirection.gujaratiToEnglish
                              ? 'Type answer जैसे: gujarati'
                              : 'Type answer जैसे: ગુજરાતી',
                        ),
                      ),
                      const SizedBox(height: 16),
                      Row(
                        children: [
                          Expanded(
                            child: FilledButton(
                              onPressed: _answered ? null : _checkAnswer,
                              style: FilledButton.styleFrom(
                                backgroundColor: const Color(0xFF0B4F6C),
                                foregroundColor: Colors.white,
                              ),
                              child: const Text('Check Answer'),
                            ),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: OutlinedButton(
                              onPressed: () => _nextQuestion(),
                              child: const Text('Next Question'),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 16),
                      if (_feedback != null)
                        Container(
                          width: double.infinity,
                          padding: const EdgeInsets.all(14),
                          decoration: BoxDecoration(
                            color: _answered && _feedback!.startsWith('Correct')
                                ? const Color(0xFFE7F7ED)
                                : const Color(0xFFFFF4E5),
                            borderRadius: BorderRadius.circular(14),
                          ),
                          child: Text(
                            _feedback!,
                            style: const TextStyle(
                              fontWeight: FontWeight.w700,
                              color: Color(0xFF243B53),
                            ),
                          ),
                        ),
                      if (_expectedAnswer != null) ...[
                        const SizedBox(height: 12),
                        Text(
                          'Correct Answer: $_expectedAnswer',
                          style: const TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.w700,
                            color: Color(0xFF0D3B66),
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

enum _QuizDirection {
  gujaratiToEnglish,
  englishToGujarati,
}

class _QuizMode {
  final String id;
  final String title;
  final String prompt;
  final String questionLabel;
  final String answerLabel;
  final _QuizDirection direction;

  const _QuizMode({
    required this.id,
    required this.title,
    required this.prompt,
    required this.questionLabel,
    required this.answerLabel,
    required this.direction,
  });
}

class _QuizPair {
  final String gujarati;
  final String english;

  const _QuizPair({
    required this.gujarati,
    required this.english,
  });
}

class _StatCard extends StatelessWidget {
  final String label;
  final String value;

  const _StatCard({
    required this.label,
    required this.value,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 16),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.92),
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: const Color(0xFFD6E1E8)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: const TextStyle(
              color: Color(0xFF546E7A),
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            value,
            style: const TextStyle(
              fontSize: 20,
              fontWeight: FontWeight.w800,
              color: Color(0xFF0D3B66),
            ),
          ),
        ],
      ),
    );
  }
}
