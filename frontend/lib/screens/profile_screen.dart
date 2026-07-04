import 'package:flutter/material.dart';

import '../services/profile_service.dart';

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key});

  String _formatJoinedDateTime(String raw) {
    final parsed = DateTime.tryParse(raw);
    if (parsed == null) return "-";

    final local = parsed.toLocal();
    final dd = local.day.toString().padLeft(2, "0");
    final mm = local.month.toString().padLeft(2, "0");
    final yyyy = local.year.toString();
    final hh = (local.hour % 12 == 0 ? 12 : local.hour % 12).toString().padLeft(2, "0");
    final min = local.minute.toString().padLeft(2, "0");
    final ampm = local.hour >= 12 ? "PM" : "AM";
    return "$dd-$mm-$yyyy  $hh:$min $ampm";
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("Profile")),
      body: FutureBuilder<Map<String, dynamic>>(
        future: ProfileService.getProfile(),
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }

          if (snapshot.hasError) {
            return Center(
              child: Text(
                snapshot.error.toString().replaceFirst("Exception: ", ""),
                style: const TextStyle(color: Colors.red),
              ),
            );
          }

          final profile = snapshot.data ?? <String, dynamic>{};
          final username = profile["username"]?.toString() ?? "-";
          final fullName = profile["full_name"]?.toString() ?? "";
          final joined = _formatJoinedDateTime(profile["joined_at"]?.toString() ?? "");

          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Container(
                padding: const EdgeInsets.all(18),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(color: const Color(0xFFCFD8DC)),
                  boxShadow: [
                    BoxShadow(
                      color: Colors.black.withValues(alpha: 0.05),
                      blurRadius: 12,
                      offset: const Offset(0, 4),
                    ),
                  ],
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      "Account Details",
                      style: TextStyle(
                        fontSize: 22,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                    const SizedBox(height: 14),
                    _infoTile(
                      icon: Icons.person_rounded,
                      title: "Username",
                      value: username,
                    ),
                    const SizedBox(height: 10),
                    _infoTile(
                      icon: Icons.badge_rounded,
                      title: "Full Name",
                      value: fullName.isEmpty ? "-" : fullName,
                    ),
                    const SizedBox(height: 10),
                    _infoTile(
                      icon: Icons.access_time_rounded,
                      title: "Joined",
                      value: joined,
                    ),
                  ],
                ),
              ),
            ],
          );
        },
      ),
    );
  }

  Widget _infoTile({
    required IconData icon,
    required String title,
    required String value,
  }) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(
        color: const Color(0xFFF6FAFD),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 20, color: const Color(0xFF0B4F6C)),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(
                    fontSize: 13,
                    color: Color(0xFF607D8B),
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  value,
                  style: const TextStyle(
                    fontSize: 17,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
