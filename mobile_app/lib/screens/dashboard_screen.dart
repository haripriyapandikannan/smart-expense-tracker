import 'package:flutter/material.dart';
import '../services/api_service.dart';
import '../utils/formatters.dart';

class DashboardScreen extends StatefulWidget {
  final ValueChanged<int> onNavigateTab;
  const DashboardScreen({super.key, required this.onNavigateTab});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  late int _month;
  late int _year;
  bool _loading = true;
  String? _error;
  Map<String, dynamic>? _data;

  @override
  void initState() {
    super.initState();
    final now = DateTime.now();
    _month = now.month;
    _year = now.year;
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final res = await ApiService.getDashboard(_month, _year);
      if (mounted) {
        setState(() {
          _data = res;
          _loading = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = e.toString().replaceFirst('Exception: ', '');
          _loading = false;
        });
      }
    }
  }

  Color _badgeColor(String badge) {
    switch (badge) {
      case 'success':
        return const Color(0xFF10B981);
      case 'primary':
        return const Color(0xFF2563EB);
      case 'warning':
        return const Color(0xFFF59E0B);
      default:
        return const Color(0xFFEF4444);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.cloud_off, size: 48, color: Colors.grey),
              const SizedBox(height: 12),
              Text(_error!, textAlign: TextAlign.center),
              const SizedBox(height: 12),
              FilledButton(onPressed: _load, child: const Text('Retry')),
            ],
          ),
        ),
      );
    }

    final summary = (_data?['summary'] ?? {}) as Map<String, dynamic>;
    final health = (_data?['health_score'] ?? {}) as Map<String, dynamic>;
    final forecast = (_data?['forecast'] ?? {}) as Map<String, dynamic>;
    final anomalies = (_data?['anomalies'] ?? []) as List<dynamic>;
    final bills = (_data?['upcoming_bills'] ?? []) as List<dynamic>;
    final recent = (_data?['recent_transactions'] ?? []) as List<dynamic>;
    final unreadCount = (_data?['unread_count'] ?? 0) as int;
    final dims = (health['dimensions'] ?? []) as List<dynamic>;
    final recs = (health['recommendations'] ?? []) as List<dynamic>;

    final healthColor = _badgeColor((health['badge_class'] ?? 'primary').toString());

    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // Period Bar
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                '${monthNames[_month - 1]} $_year',
                style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: Color(0xFF0F172A)),
              ),
              if (unreadCount > 0)
                ActionChip(
                  avatar: const Icon(Icons.notifications_active, size: 16, color: Colors.red),
                  label: Text('$unreadCount Alerts', style: const TextStyle(color: Colors.red, fontWeight: FontWeight.bold)),
                  onPressed: () => widget.onNavigateTab(2),
                ),
            ],
          ),
          const SizedBox(height: 12),

          // 4 KPI Cards Grid
          GridView.count(
            crossAxisCount: 2,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            childAspectRatio: 1.65,
            mainAxisSpacing: 10,
            crossAxisSpacing: 10,
            children: [
              _kpiCard('Total Income', formatINR(summary['total_income'] as num?), const Color(0xFF10B981), Icons.arrow_downward),
              _kpiCard('Total Expenses', formatINR(summary['total_expenses'] as num?), const Color(0xFFEF4444), Icons.arrow_upward),
              _kpiCard('Net Balance', formatINR(summary['balance'] as num?), const Color(0xFF2563EB), Icons.account_balance_wallet),
              _kpiCard('Savings Rate', '${summary['savings_rate'] ?? 0}%', const Color(0xFF7C3AED), Icons.savings),
            ],
          ),
          const SizedBox(height: 14),

          // AI Financial Health Score Card
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text('AI Financial Health Score', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                        decoration: BoxDecoration(color: healthColor.withOpacity(0.15), borderRadius: BorderRadius.circular(20)),
                        child: Text(
                          '${health['score'] ?? 0}/100 • ${health['grade'] ?? ''}',
                          style: TextStyle(color: healthColor, fontWeight: FontWeight.bold, fontSize: 12),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  for (final d in dims) ...[
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(d['label'].toString(), style: const TextStyle(fontSize: 12, color: Color(0xFF475569))),
                        Text('${d['score']}/${d['max']}', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                      ],
                    ),
                    const SizedBox(height: 4),
                    LinearProgressIndicator(
                      value: ((d['pct'] ?? 0) as num).toDouble() / 100.0,
                      minHeight: 6,
                      borderRadius: BorderRadius.circular(4),
                      color: healthColor,
                      backgroundColor: const Color(0xFFE2E8F0),
                    ),
                    const SizedBox(height: 8),
                  ],
                  if (recs.isNotEmpty)
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(color: const Color(0xFFF8FAFC), borderRadius: BorderRadius.circular(8)),
                      child: Row(
                        children: [
                          const Icon(Icons.lightbulb, color: Color(0xFFF59E0B), size: 18),
                          const SizedBox(width: 8),
                          Expanded(child: Text(recs.first.toString(), style: const TextStyle(fontSize: 12))),
                        ],
                      ),
                    ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),

          // Linear Month-End Forecast
          if (forecast['has_sufficient_data'] == true)
            Card(
              color: (forecast['is_over_budget'] == true) ? const Color(0xFFFEF2F2) : const Color(0xFFEFF6FF),
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Icon(
                          forecast['is_over_budget'] == true ? Icons.warning_amber_rounded : Icons.speed,
                          color: forecast['is_over_budget'] == true ? Colors.red : const Color(0xFF2563EB),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            'Month-End Forecast: ${formatINR(forecast['projected_expenses'] as num?)}',
                            style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 4),
                    Text((forecast['confidence_note'] ?? '').toString(), style: const TextStyle(fontSize: 12, color: Color(0xFF475569))),
                  ],
                ),
              ),
            ),

          if (anomalies.isNotEmpty || bills.isNotEmpty) ...[
            const SizedBox(height: 12),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('Smart Radar (Anomalies & Due Bills)', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
                    const SizedBox(height: 8),
                    for (final a in anomalies.take(2))
                      Padding(
                        padding: const EdgeInsets.only(bottom: 6),
                        child: Text('• [${a['severity']}] ${a['message']}', style: const TextStyle(fontSize: 12, color: Colors.red)),
                      ),
                    for (final b in bills.take(2))
                      Padding(
                        padding: const EdgeInsets.only(bottom: 4),
                        child: Text(
                          '• Due Bill: ${b['title']} — ${formatINR(b['amount'] as num?)} (${b['days_until_due']}d)',
                          style: const TextStyle(fontSize: 12, color: Color(0xFFB45309), fontWeight: FontWeight.w500),
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ],

          const SizedBox(height: 12),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text('Recent Transactions', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
              TextButton(onPressed: () => widget.onNavigateTab(1), child: const Text('See All')),
            ],
          ),
          if (recent.isEmpty)
            const Card(child: Padding(padding: EdgeInsets.all(20), child: Text('No transactions this month yet.')))
          else
            Card(
              child: Column(
                children: recent.map((t) {
                  final isInc = t['transaction_type'] == 'INCOME';
                  return ListTile(
                    dense: true,
                    leading: CircleAvatar(
                      backgroundColor: (isInc ? const Color(0xFF10B981) : const Color(0xFFEF4444)).withOpacity(0.12),
                      child: Icon(
                        isInc ? Icons.arrow_downward : Icons.arrow_upward,
                        color: isInc ? const Color(0xFF10B981) : const Color(0xFFEF4444),
                        size: 18,
                      ),
                    ),
                    title: Text('${t['category']} • ${t['payment_method']}', style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13)),
                    subtitle: Text('${t['transaction_date']}  ${t['description'] ?? ''}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11)),
                    trailing: Text(
                      '${isInc ? '+' : '-'}${formatINR(t['amount'] as num?)}',
                      style: TextStyle(fontWeight: FontWeight.bold, color: isInc ? const Color(0xFF10B981) : const Color(0xFFEF4444)),
                    ),
                  );
                }).toList(),
              ),
            ),
        ],
      ),
    );
  }

  Widget _kpiCard(String title, String value, Color accent, IconData icon) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(title, style: const TextStyle(fontSize: 12, color: Color(0xFF64748B), fontWeight: FontWeight.w600)),
                Icon(icon, size: 18, color: accent),
              ],
            ),
            FittedBox(
              fit: BoxFit.scaleDown,
              child: Text(value, style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: accent)),
            ),
          ],
        ),
      ),
    );
  }
}
