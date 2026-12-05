import 'package:flutter/material.dart';
import '../services/api_service.dart';
import '../utils/formatters.dart';

class AnalyticsRecurringScreen extends StatefulWidget {
  final VoidCallback onDataChanged;
  const AnalyticsRecurringScreen({super.key, required this.onDataChanged});

  @override
  State<AnalyticsRecurringScreen> createState() => _AnalyticsRecurringScreenState();
}

class _AnalyticsRecurringScreenState extends State<AnalyticsRecurringScreen> {
  bool _loading = true;
  String? _error;
  Map<String, dynamic>? _analytics;
  List<dynamic> _recurring = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    final now = DateTime.now();
    try {
      final aRes = await ApiService.getAnalytics(now.month, now.year);
      final rRes = await ApiService.getRecurring();
      if (mounted) {
        setState(() {
          _analytics = aRes;
          _recurring = (rRes['recurring_items'] ?? []) as List<dynamic>;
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

  Future<void> _logBillNow(int recId) async {
    try {
      await ApiService.logRecurringNow(recId);
      widget.onDataChanged();
      await _load();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Bill logged as transaction & due date updated!')),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString()), backgroundColor: Colors.red));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Center(child: CircularProgressIndicator());
    if (_error != null) return Center(child: Text(_error!));

    final mlForecast = (_analytics?['ml_forecast'] ?? {}) as Map<String, dynamic>;
    final mlMetrics = (_analytics?['ml_metrics'] ?? {}) as Map<String, dynamic>;
    final anomalies = (_analytics?['anomalies'] ?? []) as List<dynamic>;
    final behavior = (_analytics?['behavior'] ?? {}) as Map<String, dynamic>;

    return RefreshIndicator(
      onRefresh: _load,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const Text('Machine Learning & Statistical AI', style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
          const SizedBox(height: 10),

          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('NLP Auto-Categorizer & Linear Regression', style: TextStyle(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 8),
                  Text('Model: ${mlMetrics['algorithm'] ?? 'TF-IDF + MultinomialNB'}', style: const TextStyle(fontSize: 12)),
                  Text('5-Fold Cross-Validation Accuracy: ${mlMetrics['accuracy_pct'] ?? 0}%', style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: Color(0xFF2563EB))),
                  const Divider(height: 18),
                  Text('Next-Month ML Forecast: ${formatINR(mlForecast['predicted_next_month'] as num?)}', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
                  Text('Weighted Moving Avg: ${formatINR(mlForecast['weighted_moving_avg'] as num?)}', style: const TextStyle(fontSize: 12, color: Color(0xFF64748B))),
                ],
              ),
            ),
          ),
          const SizedBox(height: 10),

          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      children: [
                        const Text('Weekday Spend', style: TextStyle(fontSize: 12, color: Color(0xFF64748B))),
                        const SizedBox(height: 4),
                        Text(formatINR(behavior['weekday_total'] as num?), style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
                      ],
                    ),
                  ),
                  Container(width: 1, height: 34, color: const Color(0xFFE2E8F0)),
                  Expanded(
                    child: Column(
                      children: [
                        const Text('Weekend Spend', style: TextStyle(fontSize: 12, color: Color(0xFF64748B))),
                        const SizedBox(height: 4),
                        Text(formatINR(behavior['weekend_total'] as num?), style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15, color: Color(0xFF2563EB))),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),

          Text('Z-Score Spending Anomalies (${anomalies.length})', style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          if (anomalies.isEmpty)
            const Card(child: Padding(padding: EdgeInsets.all(16), child: Text('No unusual spending spikes detected this month.')))
          else
            ...anomalies.map((a) => Card(
                  color: const Color(0xFFFEF2F2),
                  margin: const EdgeInsets.only(bottom: 8),
                  child: ListTile(
                    leading: const Icon(Icons.shield_outlined, color: Colors.red),
                    title: Text('${a['category']} • ${formatINR(a['amount'] as num?)}', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
                    subtitle: Text('${a['message']} (Z=${a['z_score']})', style: const TextStyle(fontSize: 12)),
                  ),
                )),

          const SizedBox(height: 16),
          Text('Recurring Bills & EMIs (${_recurring.length})', style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          if (_recurring.isEmpty)
            const Card(child: Padding(padding: EdgeInsets.all(16), child: Text('No recurring bills configured.')))
          else
            ..._recurring.map((r) => Card(
                  margin: const EdgeInsets.only(bottom: 8),
                  child: ListTile(
                    title: Text(r['title'].toString(), style: const TextStyle(fontWeight: FontWeight.bold)),
                    subtitle: Text('${r['category']} • ${r['frequency']} • Due ${r['next_due_date']}'),
                    trailing: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      crossAxisAlignment: CrossAxisAlignment.end,
                      children: [
                        Text(formatINR(r['amount'] as num?), style: const TextStyle(fontWeight: FontWeight.bold, color: Color(0xFFEF4444))),
                        const SizedBox(height: 2),
                        InkWell(
                          onTap: () => _logBillNow(r['id'] as int),
                          child: const Text('Mark Paid', style: TextStyle(fontSize: 12, color: Color(0xFF2563EB), fontWeight: FontWeight.bold)),
                        ),
                      ],
                    ),
                  ),
                )),
        ],
      ),
    );
  }
}
