import 'package:flutter/material.dart';

import '../services/history_service.dart';

class HistoryScreen extends StatelessWidget {
  const HistoryScreen({super.key});

  String _formatDate(dynamic value) {
    final raw = value?.toString() ?? "";
    if (raw.isEmpty) return "";
    return raw.replaceFirst("T", " ").split(".").first;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("Search History")),
      body: FutureBuilder<List<dynamic>>(
        future: HistoryService.getHistory(),
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }

          if (snapshot.hasError) {
            return Center(
              child: Text(
                snapshot.error.toString().replaceFirst("Exception: ", ""),
              ),
            );
          }

          final history = snapshot.data ?? [];
          if (history.isEmpty) {
            return const Center(
              child: Text("No history yet."),
            );
          }

          return ListView.separated(
            padding: const EdgeInsets.all(12),
            itemCount: history.length,
            separatorBuilder: (context, index) => const SizedBox(height: 10),
            itemBuilder: (_, i) {
              final item = history[i] as Map<String, dynamic>;
              final extracted = item['extracted_text']?.toString() ?? "";
              final transliteration = item['transliteration']?.toString() ?? "";
              final script = item['script']?.toString() ?? "Unknown";
              final createdAt = _formatDate(item['created_at']);

              return Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: const Color(0xFFCFD8DC)),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                          decoration: BoxDecoration(
                            color: const Color(0xFFEAF4FB),
                            borderRadius: BorderRadius.circular(10),
                          ),
                          child: Text(
                            script,
                            style: const TextStyle(
                              fontWeight: FontWeight.w700,
                              color: Color(0xFF0B4F6C),
                            ),
                          ),
                        ),
                        const Spacer(),
                        Text(
                          createdAt,
                          style: const TextStyle(
                            fontSize: 12,
                            color: Color(0xFF607D8B),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),
                    const Text(
                      "Extracted",
                      style: TextStyle(fontWeight: FontWeight.w700),
                    ),
                    const SizedBox(height: 4),
                    Text(extracted.isEmpty ? "-" : extracted),
                    const SizedBox(height: 10),
                    const Text(
                      "Transliteration",
                      style: TextStyle(fontWeight: FontWeight.w700),
                    ),
                    const SizedBox(height: 4),
                    Text(transliteration.isEmpty ? "Not transliterated yet" : transliteration),
                  ],
                ),
              );
            },
          );
        },
      ),
    );
  }
}
